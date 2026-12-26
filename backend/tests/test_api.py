"""Uses a fake metrics reader, so nothing needs to be running."""

from inspect import iscoroutinefunction

import pytest
from botocore.exceptions import (
    ClientError,
    ConnectTimeoutError,
    EndpointConnectionError,
    ReadTimeoutError,
)
from fastapi import FastAPI
from fastapi.testclient import TestClient
from valkey.exceptions import ConnectionError as ValkeyConnectionError

from app.api import health
from app.contracts.schemas import (
    ChatRequest,
    ErrorResponse,
    MetricsTotals,
    RebuildResult,
)
from app.core.config import Settings, get_settings
from app.core.exceptions import add_exception_handlers
from app.main import app
from app.recovery.rebuild import RebuildAlreadyRunningError

TOTALS = MetricsTotals(
    total_requests=7,
    exact_hits=2,
    semantic_hits=1,
    misses=3,
    bypasses=1,
    average_response_time_ms=120.5,
    net_cost_saved=0.0012,
)


class FakeReader:
    def __init__(self, error=None):
        self.error = error

    def totals(self):
        if self.error:
            raise self.error
        return TOTALS


# False: return our 500 answer, as a real server does, instead of raising in the test.
client = TestClient(app, raise_server_exceptions=False)


def test_metrics_returns_the_totals():
    app.state.metrics_reader = FakeReader()
    response = client.get("/v1/metrics")
    assert response.status_code == 200
    assert response.json() == TOTALS.model_dump()


@pytest.mark.parametrize(
    ("error", "status", "code"),
    [
        (ConnectTimeoutError(endpoint_url="secret"), 504, "timeout"),
        (ReadTimeoutError(endpoint_url="secret"), 504, "timeout"),
        (EndpointConnectionError(endpoint_url="secret"), 503, "unavailable"),
        (
            ClientError({"Error": {"Code": "X", "Message": "secret"}}, "Query"),
            503,
            "unavailable",
        ),
        (ValkeyConnectionError("secret"), 503, "unavailable"),
        (RuntimeError("secret"), 500, "internal_error"),
    ],
)
def test_errors_are_logged_but_details_stay_private(caplog, error, status, code):
    app.state.metrics_reader = FakeReader(error)
    response = client.get("/v1/metrics")
    assert response.status_code == status
    detail = ErrorResponse.model_validate_json(response.text).error
    assert detail.code == code
    assert "secret" not in response.text
    # The same request_id is in the logs, next to the full error.
    assert detail.request_id in caplog.text
    assert "secret" in caplog.text


@pytest.mark.parametrize(
    ("method", "path"), [("GET", "/nothing-here"), ("POST", "/v1/metrics")]
)
def test_unknown_address_returns_404(method, path):
    response = client.request(method, path)
    assert response.status_code == 404
    assert ErrorResponse.model_validate_json(response.text).error.code == "not_found"


class FakeRebuilder:
    def __init__(self, result):
        self.result = result

    def rebuild(self):
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def test_live_is_always_200(monkeypatch):
    settings = Settings(_env_file=None, text_model_id="model-1", admin_key="right")
    monkeypatch.setattr(health, "get_settings", lambda: settings)
    response = client.get("/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "region": settings.aws_region}
    # A normal "def" would wait behind slow AI answers, and AWS would restart us.
    assert iscoroutinefunction(health.live)


REBUILT = RebuildResult(
    region="us-west-2", restored=40, skipped=3, failed=0, duration_ms=910.4
)


@pytest.fixture
def admin_key():
    settings = Settings(_env_file=None, text_model_id="model-1", admin_key="right")
    app.dependency_overrides[get_settings] = lambda: settings
    yield {"X-Admin-Key": "right"}
    app.dependency_overrides.clear()


def test_rebuild_returns_the_summary(admin_key):
    app.state.cache_rebuilder = FakeRebuilder(REBUILT)
    response = client.post("/v1/cache/rebuild", headers=admin_key)
    assert response.status_code == 200
    assert response.json() == REBUILT.model_dump()


@pytest.mark.parametrize("key", [None, "", "wrong", "Right", "right2", b"\xff\xe9"])
def test_rebuild_without_the_right_key_returns_401(admin_key, key):
    # Reaching the rebuild would give a 500, so a 401 proves that it never started.
    app.state.cache_rebuilder = FakeRebuilder(RuntimeError())
    headers = {} if key is None else {"X-Admin-Key": key}
    response = client.post("/v1/cache/rebuild", headers=headers)
    assert response.status_code == 401
    assert ErrorResponse.model_validate_json(response.text).error.code == "unauthorized"


def test_rebuild_already_running_returns_409(admin_key):
    app.state.cache_rebuilder = FakeRebuilder(RebuildAlreadyRunningError())
    response = client.post("/v1/cache/rebuild", headers=admin_key)
    assert response.status_code == 409
    detail = ErrorResponse.model_validate_json(response.text).error
    assert detail.code == "rebuild_running"


@pytest.mark.parametrize(
    ("body", "status", "code"),
    [
        (b'{"question": ', 400, "bad_request"),  # cut off
        (b'{"question": "\xff"}', 400, "bad_request"),  # not readable text
        (b"{}", 422, "invalid_input"),
        (b'{"question": "  "}', 422, "invalid_input"),
        (b'{"question": 5}', 422, "invalid_input"),
    ],
)
def test_bad_input_uses_the_agreed_error_shape(body, status, code):
    # No real endpoint takes input yet, so use a small one with the same handlers.
    small_app = FastAPI()
    add_exception_handlers(small_app)

    @small_app.post("/ask")
    def ask(question: ChatRequest) -> None: ...

    response = TestClient(small_app).post(
        "/ask", content=body, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == status
    assert ErrorResponse.model_validate_json(response.text).error.code == code


@pytest.mark.parametrize(
    ("website", "allowed"),
    [("http://localhost:5173", True), ("https://someone-else.com", False)],
)
def test_only_our_web_page_may_call_from_a_browser(website, allowed):
    # Browsers send this question first, before the real request.
    response = client.options(
        "/v1/chat/completions",
        headers={
            "Origin": website,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type",
        },
    )
    assert ("access-control-allow-origin" in response.headers) == allowed


def test_web_page_can_read_an_unexpected_error():
    app.state.metrics_reader = FakeReader(RuntimeError("secret"))
    response = client.get("/v1/metrics", headers={"Origin": "http://localhost:5173"})
    assert response.status_code == 500
    # Without this header, the browser hides our message from the page.
    allowed = response.headers.get("access-control-allow-origin")
    assert allowed == "http://localhost:5173"
