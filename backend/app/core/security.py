"""Checks the admin key, so strangers cannot use admin addresses."""

import secrets
from typing import Annotated

from fastapi import Depends, Header

from app.core.config import Settings, get_settings


class UnauthorizedError(Exception):
    """The admin key is missing or wrong. Becomes a 401."""


def require_admin_key(
    settings: Annotated[Settings, Depends(get_settings)],
    x_admin_key: Annotated[str, Header()] = "",
) -> None:
    # Takes the same time for any wrong key, so timing gives no hints.
    if not secrets.compare_digest(x_admin_key.encode(), settings.admin_key.encode()):
        raise UnauthorizedError
