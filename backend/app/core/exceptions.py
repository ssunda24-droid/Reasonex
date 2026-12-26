"""Turns every error into the shape agreed in docs/API_CONTRACT.md."""

import logging
from uuid import uuid4

from botocore.exceptions import (
    BotoCoreError,
    ClientError,
    ConnectTimeoutError,
    ReadTimeoutError,
)
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.middleware.exceptions import ExceptionMiddleware
from valkey.exceptions import ValkeyError

from app.contracts.schemas import ErrorCode, ErrorDetail, ErrorResponse
from app.core.rate_limit import TooManyRequestsError
from app.core.security import UnauthorizedError
from app.inference.bedrock import AiError, AiTimeoutError
from app.inference.gateway import QuestionTooLongError
from app.recovery.rebuild import RebuildAlreadyRunningError

logger = logging.getLogger(__name__)

BAD_REQUEST = (400, ErrorCode.BAD_REQUEST, "We could not read this request.")
UNAUTHORIZED = (401, ErrorCode.UNAUTHORIZED, "The admin key is missing or wrong.")
INVALID_INPUT = (
    422,
    ErrorCode.INVALID_INPUT,
    "Something in the request is missing or not valid.",
)
REBUILD_RUNNING = (
    409,
    ErrorCode.REBUILD_RUNNING,
    "A cache rebuild is already running. Please wait for it to finish.",
)
NOT_FOUND = (404, ErrorCode.NOT_FOUND, "This address does not exist.")
QUESTION_TOO_LONG = (
    413,
    ErrorCode.QUESTION_TOO_LONG,
    "Your question is too long. Please make it shorter.",
)
TOO_MANY_REQUESTS = (
    429,
    ErrorCode.TOO_MANY_REQUESTS,
    "There have been too many questions. Please try again later.",
)
AI_ERROR = (
    502,
    ErrorCode.AI_ERROR,
    "The AI could not answer this. Please try again.",
)
TIMEOUT = (504, ErrorCode.TIMEOUT, "This took too long. Please try again.")
UNAVAILABLE = (
    503,
    ErrorCode.UNAVAILABLE,
    "A service we need is not available. Please try again soon.",
)
INTERNAL_ERROR = (500, ErrorCode.INTERNAL_ERROR, "Something went wrong on our side.")

# What went wrong -> what the user sees. The most specific match is used.
ERRORS = {
    400: BAD_REQUEST,
    404: NOT_FOUND,
    405: NOT_FOUND,  # right address, but for example POST instead of GET
    UnauthorizedError: UNAUTHORIZED,
    RebuildAlreadyRunningError: REBUILD_RUNNING,
    QuestionTooLongError: QUESTION_TOO_LONG,
    TooManyRequestsError: TOO_MANY_REQUESTS,
    AiError: AI_ERROR,
    AiTimeoutError: TIMEOUT,
    ConnectTimeoutError: TIMEOUT,
    ReadTimeoutError: TIMEOUT,
    BotoCoreError: UNAVAILABLE,  # we could not reach AWS
    ClientError: UNAVAILABLE,  # AWS refused the request
    ValkeyError: UNAVAILABLE,
    Exception: INTERNAL_ERROR,
}


def add_exception_handlers(app: FastAPI) -> None:
    for problem, (status, code, message) in ERRORS.items():
        app.add_exception_handler(problem, _make_handler(status, code, message))
    app.add_exception_handler(RequestValidationError, _handle_invalid_input)
    # FastAPI answers unexpected errors outside the CORS step, so the browser would
    # hide our message. This answers them inside it. main.py must add CORS after this.
    app.add_middleware(
        ExceptionMiddleware, handlers={Exception: _make_handler(*INTERNAL_ERROR)}
    )


async def _handle_invalid_input(
    request: Request, error: RequestValidationError
) -> JSONResponse:
    # FastAPI uses one error for both, but broken JSON must be 400, not 422.
    broken_json = any(problem["type"] == "json_invalid" for problem in error.errors())
    handle = _make_handler(*(BAD_REQUEST if broken_json else INVALID_INPUT))
    return await handle(request, error)


def _make_handler(status: int, code: ErrorCode, message: str):
    async def handle(request: Request, error: Exception) -> JSONResponse:
        request_id = str(uuid4())
        if status >= 500:
            # The full error goes only to our logs, never to the user.
            logger.error(
                "Request %s to %s failed", request_id, request.url.path, exc_info=error
            )
        body = ErrorResponse(
            error=ErrorDetail(code=code, message=message, request_id=request_id)
        )
        # Tells the caller how many seconds to wait. Only a 429 has this.
        wait = getattr(error, "retry_after", None)
        return JSONResponse(
            body.model_dump(mode="json"),
            status_code=status,
            headers={"Retry-After": str(wait)} if wait else None,
        )

    return handle
