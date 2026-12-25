"""Starts the API. Run it from backend with: uv run uvicorn app.main:app"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import metrics
from app.core.config import get_settings
from app.core.exceptions import add_exception_handlers
from app.persistence.dynamodb import create_client
from app.persistence.repository import DynamoMetricsReader


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Runs once at startup. Tests skip it and put fakes in app.state instead."""
    settings = get_settings()
    dynamodb = create_client(settings.aws_region, settings.dynamodb_endpoint_url)
    app.state.metrics_reader = DynamoMetricsReader(
        dynamodb, settings.dynamodb_table_name
    )
    yield


app = FastAPI(title="Reasonex", lifespan=lifespan)
add_exception_handlers(app)
app.include_router(metrics.router)
