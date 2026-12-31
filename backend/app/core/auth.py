from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated

import httpx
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


@lru_cache(maxsize=64)
def _fetch_clerk_user_profile(clerk_user_id: str, secret_key: str) -> tuple[str, str]:
    """Fetch verified primary email and name when Clerk default JWT omits email claim."""
    r = httpx.get(
        f"https://api.clerk.com/v1/users/{clerk_user_id}",
        headers={"Authorization": f"Bearer {secret_key}"},
        timeout=8.0,
    )
    r.raise_for_status()
    data = r.json()
    primary_id = data.get("primary_email_address_id")
    emails = data.get("email_addresses") or []
    email = next(
        (e.get("email_address", "") for e in emails if e.get("id") == primary_id),
        emails[0].get("email_address", "") if emails else "",
    )
    name = " ".join(p for p in [data.get("first_name"), data.get("last_name")] if p).strip()
    return email, name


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
    sub = claims.get("sub", "")
    email = claims.get("email") or ""
    name = claims.get("name") or ""
    if not email and sub and s.clerk_secret_key:
        try:
            email, fetched_name = _fetch_clerk_user_profile(sub, s.clerk_secret_key)
            name = name or fetched_name
        except Exception as exc:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Could not verify Clerk user profile: {exc}") from exc
    return _authorize(sub, email, name)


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
