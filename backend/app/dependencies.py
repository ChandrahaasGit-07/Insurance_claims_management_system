"""Authentication integration boundary.

For independent Module 2 development, set DEV_AUTH_BYPASS=true and send:
    X-User-Id: USR-CLAIMANT-001

During team integration, Member 1 should replace the bypass branch with the shared
JWT dependency while preserving the returned user dictionary shape.
"""
from typing import Annotated

from fastapi import Header

from app.config import settings
from app.constants import UserRole
from app.exceptions import access_denied
from app.services import json_db


async def get_current_claimant(
    x_user_id: Annotated[str | None, Header(alias="X-User-Id")] = None,
) -> dict:
    if not settings.dev_auth_bypass:
        raise access_denied(
            "JWT integration is not enabled in the Module 2 branch. Integrate Member 1's dependency."
        )

    if not x_user_id:
        raise access_denied("X-User-Id header is required in development mode.")

    user = json_db.find_by_id("users", "user_id", x_user_id)
    if not user or not user.get("is_active", False):
        raise access_denied("The development user is missing or inactive.")
    if user.get("role") != UserRole.CLAIMANT.value:
        raise access_denied("This endpoint requires the CLAIMANT role.")
    return user
