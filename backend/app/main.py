"""Starts the API. Run it from backend with: uv run uvicorn app.main:app"""

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI

from app.api import cache, metrics
from app.cache.client import ValkeyCacheStore, connect
from app.cache.locking import ValkeyLockManager
from app.core.config import get_settings
from app.core.exceptions import add_exception_handlers
from app.core.security import require_admin_key
from app.persistence.dynamodb import create_client
from app.persistence.repository import DynamoCacheRepository, DynamoMetricsReader
from app.recovery.rebuild import ValkeyCacheRebuilder


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Runs once at startup. Tests skip it and put fakes in app.state instead."""
    settings = get_settings()
    dynamodb = create_client(settings.aws_region, settings.dynamodb_endpoint_url)
    app.state.metrics_reader = DynamoMetricsReader(
        dynamodb, settings.dynamodb_table_name
    )
    valkey = connect(settings)
    app.state.cache_rebuilder = ValkeyCacheRebuilder(
        repository=DynamoCacheRepository(dynamodb, settings.dynamodb_table_name),
        store=ValkeyCacheStore(
            valkey, settings.embedding_model_id, settings.embedding_dimensions
        ),
        locks=ValkeyLockManager(valkey),
        region=settings.aws_region,
        embedding_model=settings.embedding_model_id,
        embedding_dimensions=settings.embedding_dimensions,
    )
    yield


app = FastAPI(title="Reasonex", lifespan=lifespan)
add_exception_handlers(app)
app.include_router(metrics.router)
app.include_router(cache.router, dependencies=[Depends(require_admin_key)])
