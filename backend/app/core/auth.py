from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Header, HTTPException, status
from jwt import PyJWKClient

from app.core.config import get_settings


@dataclass(frozen=True)
class AuthenticatedUser:
    clerk_user_id: str
    email: str
    name: str
    role: str = "SALES_REP"


def _authorize(clerk_user_id: str, email: str, name: str) -> AuthenticatedUser:
    norm = email.strip().lower()
    allowlist = get_settings().sales_email_allowlist
    if norm not in allowlist:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "User is not authorized for the PropertyConnect sales dashboard.")
    return AuthenticatedUser(clerk_user_id, norm, name or norm, "ADMIN")


def _verify_clerk_token(token: str) -> AuthenticatedUser:
    s = get_settings()
    if not s.clerk_jwks_url:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Clerk JWKS URL is not configured.")
    try:
        key = PyJWKClient(s.clerk_jwks_url).get_signing_key_from_jwt(token).key
        kw = {"algorithms": ["RS256"], "options": {"verify_aud": False}}
        if s.clerk_issuer_url:
            kw["issuer"] = s.clerk_issuer_url
        claims = jwt.decode(token, key, **kw)
    except jwt.PyJWTError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, f"Invalid Clerk authentication token: {exc}") from exc
    return _authorize(claims.get("sub", ""), claims.get("email") or "", claims.get("name") or "")


def get_current_sales_user(
    authorization: Annotated[str | None, Header()] = None,
    x_dev_user_email: Annotated[str | None, Header()] = None,
) -> AuthenticatedUser:
    s = get_settings()
    if authorization and authorization.startswith("Bearer "):
        token = authorization.removeprefix("Bearer ").strip()
        if s.clerk_jwks_url or not (s.dev_auth_bypass and s.app_env != "production"):
            return _verify_clerk_token(token)
    if s.dev_auth_bypass and s.app_env != "production" and x_dev_user_email:
        return _authorize(f"dev_{x_dev_user_email.strip().lower()}", x_dev_user_email, "Dev Sales User")
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required. Provide a Clerk Bearer token.")
