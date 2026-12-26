"""Uses a fake metrics reader, so nothing needs to be running."""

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

from app.api import cache
from app.contracts.schemas import (
    ChatRequest,
    ErrorResponse,
    MetricsTotals,
    RebuildResult,
)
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


def call_rebuild(result):
    # The real app adds this route together with the admin key check.
    small_app = FastAPI()
    add_exception_handlers(small_app)
    small_app.include_router(cache.router)
    small_app.state.cache_rebuilder = FakeRebuilder(result)
    return TestClient(small_app).post("/v1/cache/rebuild")


def test_rebuild_returns_the_summary():
    result = RebuildResult(
        region="us-west-2", restored=40, skipped=3, failed=0, duration_ms=910.4
    )
    response = call_rebuild(result)
    assert response.status_code == 200
    assert response.json() == result.model_dump()


def test_rebuild_already_running_returns_409():
    response = call_rebuild(RebuildAlreadyRunningError())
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
