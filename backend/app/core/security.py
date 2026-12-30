"""
JWT authentication for CallDesk AI.

Validates Supabase-issued JWTs on every protected request.
Extracts the user UUID and role from the token and returns a CurrentUser.

Supabase JWTs are RS256 signed. The public key is fetched from:
  {SUPABASE_URL}/auth/v1/.well-known/jwks.json

The token is passed as:
  Authorization: Bearer <supabase_jwt>
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

import httpx
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy import select

from app.core.exceptions import UnauthorisedError
from app.utils.logging_config import get_logger

logger = get_logger(__name__)

# HTTP Bearer scheme — extracts token from Authorization header
bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class CurrentUser:
    """Authenticated user extracted from a valid Supabase JWT."""
    id: str          # UUID string matching profiles.id
    email: str
    role: str        # 'operator' | 'administrator'


# ---------------------------------------------------------------------------
# JWKS cache (simple in-memory — refreshed when verification fails)
# ---------------------------------------------------------------------------
_jwks_cache: dict | None = None


async def _get_jwks(supabase_url: str) -> dict:
    """Fetch and cache the Supabase JWKS public keys."""
    global _jwks_cache
    if _jwks_cache is not None:
        return _jwks_cache
    jwks_url = f"{supabase_url}/auth/v1/.well-known/jwks.json"
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(jwks_url)
        resp.raise_for_status()
        _jwks_cache = resp.json()
        logger.info("jwks_fetched", url=jwks_url, key_count=len(_jwks_cache.get("keys", [])))
        return _jwks_cache


async def _decode_token(token: str, supabase_url: str, supabase_anon_key: str) -> dict:
    """
    Decode and verify a Supabase JWT.

    Tries RS256 (JWKS) first. Falls back to HS256 with the anon key for
    development environments where RS256 is not configured.
    """
    global _jwks_cache

    # Attempt RS256 with JWKS
    try:
        jwks = await _get_jwks(supabase_url)
        payload = jwt.decode(
            token,
            jwks,
            algorithms=["RS256"],
            options={"verify_aud": False},
        )
        return payload
    except JWTError:
        # Clear cache in case keys rotated
        _jwks_cache = None

    # Fall back to HS256 with anon key (local/dev Supabase)
    try:
        payload = jwt.decode(
            token,
            supabase_anon_key,
            algorithms=["HS256"],
            options={"verify_aud": False},
        )
        return payload
    except JWTError as exc:
        raise UnauthorisedError(f"Invalid or expired token: {exc}") from exc


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> CurrentUser:
    """
    FastAPI dependency: validates the Bearer token and returns a CurrentUser.

    Raises:
        UnauthorisedError (-> HTTP 403) if:
          - No Authorization header is present
          - Token is expired or malformed
          - User profile row does not exist in the database
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Provide a valid Bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    from app.core.config import settings
    from app.database.connection import _AsyncSessionLocal
    from app.models.database import Profile

    token = credentials.credentials

    try:
        payload = await _decode_token(token, settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)
    except UnauthorisedError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id: str | None = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing subject claim.",
        )

    # Look up the profile to get the role
    if _AsyncSessionLocal is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database not ready.",
        )

    async with _AsyncSessionLocal() as db:
        result = await db.execute(select(Profile).where(Profile.id == user_id))
        profile = result.scalar_one_or_none()

    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User profile not found. Contact your administrator.",
        )

    return CurrentUser(
        id=str(profile.id),
        email=profile.email,
        role=profile.role,
    )


# Type alias for use in route signatures
AuthUser = Annotated[CurrentUser, Depends(get_current_user)]