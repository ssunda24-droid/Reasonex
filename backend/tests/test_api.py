"""Uses a fake metrics reader, so nothing needs to be running."""

import pytest
from botocore.exceptions import (
    ClientError,
    ConnectTimeoutError,
    EndpointConnectionError,
    ReadTimeoutError,
)
from fastapi.testclient import TestClient

from app.contracts.schemas import ErrorResponse, MetricsTotals
from app.main import app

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
