"""GET /v1/metrics: totals for the web page."""

from fastapi import APIRouter, Request

from app.contracts.schemas import MetricsTotals

router = APIRouter()


@router.get("/v1/metrics")
def get_metrics(request: Request) -> MetricsTotals:
    return request.app.state.metrics_reader.totals()
