"""Who is making the request.

For now this is a fake login: the caller says who they are in two headers.
When we move to AWS Cognito, only get_current_user changes (it will check a
Cognito token instead). Every endpoint depends on get_current_user, so the
rest of the app does not change.
"""

import os
from dataclasses import dataclass
from enum import StrEnum

from fastapi import Header, HTTPException, status


class Role(StrEnum):
    CUSTOMER = "customer"
    BUSINESS_OWNER = "business_owner"
    PLATFORM_ADMIN = "platform_admin"


@dataclass(frozen=True)
class CurrentUser:
    id: str
    role: Role


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    x_user_id: str | None = Header(default=None),
    x_user_role: str | None = Header(default=None),
) -> CurrentUser:
    """Return the logged-in user, or raise 401 if there is none."""
    # Anyone can send these headers, so the fake login must never run in production.
    if os.environ.get("APP_ENV") == "production":
        raise _unauthorized("Fake login is disabled in production")

    user_id = (x_user_id or "").strip()
    if not user_id:
        raise _unauthorized("Not logged in: missing X-User-Id header")
    try:
        role = Role(x_user_role)
    except ValueError:
        raise _unauthorized("Not logged in: missing or unknown X-User-Role header")
    return CurrentUser(id=user_id, role=role)
