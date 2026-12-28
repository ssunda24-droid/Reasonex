"""Block regional traffic during a simulated failure."""

import logging
from uuid import uuid4

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import Request
from fastapi.responses import JSONResponse
from anyio import CapacityLimiter, to_thread

from app.contracts.interfaces import FailureSwitch
from app.contracts.schemas import ErrorCode, ErrorDetail, ErrorResponse

logger = logging.getLogger(__name__)
SWITCH_THREADS = CapacityLimiter(10)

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
        enabled = await to_thread.run_sync(switch.is_enabled, limiter=SWITCH_THREADS)
    except (BotoCoreError, ClientError):
        logger.exception("Could not read regional failure state")
        enabled = False

    if enabled:
        return unavailable_response(
            "This region is temporarily unavailable."
        )

    return await call_next(request)