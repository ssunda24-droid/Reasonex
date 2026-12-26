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
