"""Health endpoints for ALB and Route 53."""
"""GET /live: tells the load balancer that the app is running."""

from fastapi import APIRouter

from app.contracts.schemas import HealthResponse
from app.core.config import get_settings

router = APIRouter()


# "async" matters: a normal "def" waits for a free thread, so many slow AI answers
# would make a healthy app look dead.
@router.get("/live")
async def live() -> HealthResponse:
    return HealthResponse(region=get_settings().aws_region)

@router.get("/health")
async def health() -> HealthResponse:
    """Report regional availability for Route 53."""
    return HealthResponse(region=get_settings().aws_region)