"""Tests for regional availability and failure simulation."""

import pytest
from fastapi.testclient import TestClient
from botocore.exceptions import EndpointConnectionError

from app.core.config import Settings, get_settings
from app.main import app


@pytest.fixture
def client(monkeypatch):
    settings = Settings(
        _env_file=None,
        aws_region="us-east-1",
        text_model_id="model-1",
        admin_key="test-key",
    )

    monkeypatch.setattr(
        "app.api.health.get_settings",
        lambda: settings,
    )

    monkeypatch.setitem(
        app.dependency_overrides,
        get_settings,
        lambda: settings,
    )

    return TestClient(app)


ADMIN_HEADERS = {"X-Admin-Key": "test-key"}


def test_region_is_healthy_by_default(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "region": "us-east-1",
    }


def test_enable_regional_failure(client):
    response = client.post(
        "/admin/simulate-failure",
        json={"enabled": True},
        headers=ADMIN_HEADERS,
    )

    assert response.status_code == 200
    assert response.json() == {
        "region": "us-east-1",
        "enabled": True,
    }

    assert client.get("/health").status_code == 503


def test_live_remains_healthy_during_failure(
    client, fake_failure_switch
):
    fake_failure_switch.set_enabled(True)

    assert client.get("/live").status_code == 200
    assert client.get("/health").status_code == 503


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/health"),
        ("GET", "/v1/metrics"),
        ("POST", "/v1/chat/completions"),
        ("POST", "/v1/cache/rebuild"),
    ],
)
def test_failure_blocks_application_requests(
    client, fake_failure_switch, method, path
):
    fake_failure_switch.set_enabled(True)

    response = client.request(method, path)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "unavailable"
    assert response.headers["connection"] == "close"


def test_disable_failure_restores_health(
    client, fake_failure_switch
):
    fake_failure_switch.set_enabled(True)

    response = client.post(
        "/admin/simulate-failure",
        json={"enabled": False},
        headers=ADMIN_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["enabled"] is False
    assert client.get("/health").status_code == 200


@pytest.mark.parametrize("key", ["", "wrong"])
def test_unauthorized_failure_simulation(
    client, fake_failure_switch, key
):
    response = client.post(
        "/admin/simulate-failure",
        json={"enabled": True},
        headers={"X-Admin-Key": key},
    )

    assert response.status_code == 401
    assert fake_failure_switch.is_enabled() is False


def test_invalid_failure_switch_value(client):
    response = client.post(
        "/admin/simulate-failure",
        json={"enabled": "yes"},
        headers=ADMIN_HEADERS,
    )

    assert response.status_code == 422


def test_dynamodb_unavailable(
    client, fake_failure_switch, monkeypatch
):
    def unavailable():
        raise EndpointConnectionError(
            endpoint_url="http://localhost:8001"
        )

    monkeypatch.setattr(
        fake_failure_switch,
        "is_enabled",
        unavailable,
    )

    assert client.get("/health").status_code == 200
    assert client.get("/live").status_code == 200


def test_browser_can_read_failure_response(
    client, fake_failure_switch
):
    fake_failure_switch.set_enabled(True)

    response = client.get(
        "/health",
        headers={"Origin": "http://localhost:5173"},
    )

    assert response.status_code == 503
    assert (
        response.headers["access-control-allow-origin"]
        == "http://localhost:5173"
    )