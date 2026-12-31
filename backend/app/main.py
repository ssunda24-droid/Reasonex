"""Starts the API. Run it from backend with: uv run uvicorn app.main:app"""

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from valkey.exceptions import ValkeyError
from starlette.middleware.base import BaseHTTPMiddleware

from app.analytics.popular import get_approved_questions
from app.api import cache, chat, health, metrics, admin
from app.cache.client import ValkeyCacheStore, connect
from app.cache.locking import ValkeyLockManager
from app.core.config import WebSettings, get_settings
from app.core.exceptions import add_exception_handlers
from app.core.rate_limit import RateLimiter
from app.core.security import require_admin_key
from app.inference.bedrock import BedrockAnswerGenerator, create_bedrock_client
from app.inference.embeddings import BedrockEmbedder
from app.inference.gateway import ChatGateway
from app.persistence.dynamodb import create_client
from app.persistence.repository import (
    DynamoCacheRepository,
    DynamoMetricsReader,
    DynamoMetricsRecorder,
    DynamoFailureSwitch,
)
from app.recovery.rebuild import ValkeyCacheRebuilder
from app.availability.failure import regional_failure_middleware
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Runs once at startup. Tests skip it and put fakes in app.state instead."""
    settings = get_settings()

    # The parts that both the chat and the rebuild use.
    dynamodb = create_client(settings.aws_region, settings.dynamodb_endpoint_url)
    repository = DynamoCacheRepository(dynamodb, settings.dynamodb_table_name)
    valkey = connect(settings)
    locks = ValkeyLockManager(valkey)
    store = ValkeyCacheStore(
        valkey, settings.embedding_model_id, settings.embedding_dimensions
    )
    try:
        store.create_index()
    except ValkeyError:
        # The app must still start. The first search creates the index later.
        logger.exception("Could not create the search index at startup")

    app.state.failure_switch = DynamoFailureSwitch(
        dynamodb,
        settings.dynamodb_table_name,
        settings.aws_region,
    )
    app.state.metrics_reader = DynamoMetricsReader(
        dynamodb, settings.dynamodb_table_name, get_approved_questions(settings)
    )
    app.state.cache_rebuilder = ValkeyCacheRebuilder(
        repository=repository,
        store=store,
        locks=locks,
        region=settings.aws_region,
        embedding_model=settings.embedding_model_id,
        embedding_dimensions=settings.embedding_dimensions,
    )
    app.state.rate_limiter = RateLimiter(valkey, settings)
    bedrock = create_bedrock_client(settings.aws_region)
    app.state.chat_gateway = ChatGateway(
        settings=settings,
        store=store,
        locks=locks,
        embedder=BedrockEmbedder(
            bedrock, settings.embedding_model_id, settings.embedding_dimensions
        ),
        generator=BedrockAnswerGenerator(bedrock, settings.text_model_id),
        repository=repository,
        recorder=DynamoMetricsRecorder(dynamodb, settings.dynamodb_table_name),
    )
    yield


app = FastAPI(title="Reasonex", lifespan=lifespan)
add_exception_handlers(app)  # keep this above CORS, see core/exceptions.py
# Lets our web page call the API from the browser. Other websites are refused.
app.add_middleware(
    BaseHTTPMiddleware,
    dispatch=regional_failure_middleware,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=WebSettings().allowed_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
app.include_router(health.router)
app.include_router(admin.router)
app.include_router(chat.router)
app.include_router(metrics.router)
app.include_router(cache.router, dependencies=[Depends(require_admin_key)])
