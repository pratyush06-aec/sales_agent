from dataclasses import dataclass
from typing import Annotated

from fastapi import Header, HTTPException, status

from app.core.config import get_settings


@dataclass(frozen=True)
class AuthenticatedUser:
    clerk_user_id: str
    email: str
    name: str
    role: str = "SALES_REP"


def _authorize(user_id: str, email: str, name: str) -> AuthenticatedUser:
    norm = email.strip().lower()
    allowlist = get_settings().sales_email_allowlist
    if norm not in allowlist:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "User is not authorized for the PropertyConnect sales dashboard.")
    return AuthenticatedUser(user_id, norm, name or norm, "ADMIN")


def get_current_sales_user(
    x_dev_user_email: Annotated[str | None, Header()] = None,
) -> AuthenticatedUser:
    s = get_settings()
    if s.dev_auth_bypass and s.app_env != "production" and x_dev_user_email:
        return _authorize(f"dev_{x_dev_user_email.strip().lower()}", x_dev_user_email, "Sales User")
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required. Provide an authorized X-Dev-User-Email header.")
