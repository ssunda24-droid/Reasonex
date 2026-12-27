"""Admin endpoint for regional failure simulation."""

from fastapi import APIRouter, Depends, Request

from app.contracts.interfaces import FailureSwitch
from app.contracts.schemas import (
    FailureSwitchRequest,
    FailureSwitchState,
)
from app.core.security import require_admin_key

router = APIRouter()


@router.post(
    "/admin/simulate-failure",
    dependencies=[Depends(require_admin_key)],
)
def simulate_failure(
    body: FailureSwitchRequest,
    request: Request,
) -> FailureSwitchState:
    """Enable or disable failure in the serving region."""
    switch: FailureSwitch = request.app.state.failure_switch
    return switch.set_enabled(body.enabled)