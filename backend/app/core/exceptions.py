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
from fastapi.responses import JSONResponse

from app.contracts.schemas import ErrorCode, ErrorDetail, ErrorResponse

logger = logging.getLogger(__name__)

NOT_FOUND = (404, ErrorCode.NOT_FOUND, "This address does not exist.")
TIMEOUT = (504, ErrorCode.TIMEOUT, "This took too long. Please try again.")
UNAVAILABLE = (
    503,
    ErrorCode.UNAVAILABLE,
    "A service we need is not available. Please try again soon.",
)
INTERNAL_ERROR = (500, ErrorCode.INTERNAL_ERROR, "Something went wrong on our side.")

# What went wrong -> what the user sees. The most specific match is used.
ERRORS = {
    404: NOT_FOUND,
    405: NOT_FOUND,  # right address, but for example POST instead of GET
    ConnectTimeoutError: TIMEOUT,
    ReadTimeoutError: TIMEOUT,
    BotoCoreError: UNAVAILABLE,  # we could not reach AWS
    ClientError: UNAVAILABLE,  # AWS refused the request
    Exception: INTERNAL_ERROR,
}


def add_exception_handlers(app: FastAPI) -> None:
    for problem, (status, code, message) in ERRORS.items():
        app.add_exception_handler(problem, _make_handler(status, code, message))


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
        return JSONResponse(body.model_dump(mode="json"), status_code=status)

    return handle
