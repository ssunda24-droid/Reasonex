"""Block regional traffic during a simulated failure."""

import logging
from uuid import uuid4

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app.contracts.interfaces import FailureSwitch
from app.contracts.schemas import ErrorCode, ErrorDetail, ErrorResponse

logger = logging.getLogger(__name__)

EXEMPT_PATHS = {
    "/live",
    "/admin/simulate-failure",
}


def unavailable_response(message: str) -> JSONResponse:
    request_id = str(uuid4())

    logger.warning(
        "Regional request rejected: %s, request_id=%s",
        message,
        request_id,
    )

    body = ErrorResponse(
        error=ErrorDetail(
            code=ErrorCode.UNAVAILABLE,
            message=message,
            request_id=request_id,
        )
    )

    return JSONResponse(
        status_code=503,
        content=body.model_dump(mode="json"),
        headers={"Connection": "close"},
    )


async def regional_failure_middleware(request: Request, call_next):
    if request.url.path in EXEMPT_PATHS:
        return await call_next(request)

    switch: FailureSwitch = request.app.state.failure_switch

    try:
        enabled = await run_in_threadpool(switch.is_enabled)
    except (BotoCoreError, ClientError):
        logger.exception("Could not read regional failure state")
        return unavailable_response(
            "Regional availability could not be verified."
        )

    if enabled:
        return unavailable_response(
            "This region is temporarily unavailable."
        )

    return await call_next(request)