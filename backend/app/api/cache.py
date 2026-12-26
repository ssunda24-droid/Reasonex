"""POST /v1/cache/rebuild: refill this region's Valkey from DynamoDB."""

from fastapi import APIRouter, Request

from app.contracts.schemas import RebuildResult

router = APIRouter()


@router.post("/v1/cache/rebuild")
def rebuild_cache(request: Request) -> RebuildResult:
    return request.app.state.cache_rebuilder.rebuild()
