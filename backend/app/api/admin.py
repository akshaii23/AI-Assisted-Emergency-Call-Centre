"""
Admin user management endpoints.

GET   /api/admin/users       — List all user profiles.
POST  /api/admin/users       — Create a new operator account via Supabase Auth.
PATCH /api/admin/users/{id}  — Update full_name or role for an existing user.

All endpoints require the administrator role.
"""
from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import select

from app.core.dependencies import AdminUser
from app.database.connection import DbSession
from app.models.database import Profile

router = APIRouter(tags=["admin"])


# ---------------------------------------------------------------------------
# Request schemas
# ---------------------------------------------------------------------------

class UserCreate(BaseModel):
    full_name: str | None = None
    email: EmailStr
    password: str
    role: str = "operator"


class UserUpdate(BaseModel):
    full_name: str | None = None
    role: str | None = None


# ---------------------------------------------------------------------------
# GET /admin/users
# ---------------------------------------------------------------------------

@router.get("/admin/users")
async def list_users(
    db: DbSession,
    _user: AdminUser,
) -> list[dict[str, Any]]:
    """
    Return all user profiles sorted by created_at ascending.
    Requires administrator role.
    """
    rows = (await db.execute(
        select(Profile).order_by(Profile.created_at.asc())
    )).scalars().all()

    return [
        {
            "id":         str(p.id),
            "full_name":  p.full_name,
            "email":      p.email,
            "role":       p.role,
            "created_at": p.created_at.isoformat(),
        }
        for p in rows
    ]


# ---------------------------------------------------------------------------
# POST /admin/users
# ---------------------------------------------------------------------------

@router.post("/admin/users", status_code=status.HTTP_201_CREATED)
async def create_user(
    body: UserCreate,
    db: DbSession,
    _user: AdminUser,
) -> dict[str, Any]:
    """
    Create a new Supabase Auth user and insert a matching profiles row.

    Requires administrator role.
    Returns the created profile.
    """
    if body.role not in ("operator", "administrator"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="role must be 'operator' or 'administrator'.",
        )

    # Create the Supabase Auth user via the service-role admin API
    try:
        from app.database.supabase_client import get_supabase
        supabase = get_supabase()
        auth_response = supabase.auth.admin.create_user({
            "email":    body.email,
            "password": body.password,
            "email_confirm": True,
        })
        auth_user = auth_response.user
        if auth_user is None:
            raise ValueError("Supabase returned no user object")
        new_id = uuid.UUID(auth_user.id)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Failed to create auth user: {exc}",
        ) from exc

    # Upsert a profiles row (the trigger may have already created one)
    result = await db.execute(select(Profile).where(Profile.id == new_id))
    profile = result.scalar_one_or_none()

    if profile is None:
        profile = Profile(
            id=new_id,
            email=body.email,
            full_name=body.full_name,
            role=body.role,
        )
        db.add(profile)
    else:
        profile.full_name = body.full_name
        profile.role = body.role

    await db.flush()

    return {
        "id":         str(profile.id),
        "full_name":  profile.full_name,
        "email":      profile.email,
        "role":       profile.role,
        "created_at": profile.created_at.isoformat() if profile.created_at else None,
    }


# ---------------------------------------------------------------------------
# PATCH /admin/users/{id}
# ---------------------------------------------------------------------------

@router.patch("/admin/users/{id}")
async def update_user(
    id: uuid.UUID,
    body: UserUpdate,
    db: DbSession,
    _user: AdminUser,
) -> dict[str, Any]:
    """
    Update full_name and/or role for an existing user.

    Requires administrator role.
    Returns 404 if no profile with the given ID exists.
    """
    result = await db.execute(select(Profile).where(Profile.id == id))
    profile = result.scalar_one_or_none()
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {id} not found.",
        )

    if body.full_name is not None:
        profile.full_name = body.full_name

    if body.role is not None:
        if body.role not in ("operator", "administrator"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="role must be 'operator' or 'administrator'.",
            )
        profile.role = body.role

    await db.flush()

    return {
        "id":         str(profile.id),
        "full_name":  profile.full_name,
        "email":      profile.email,
        "role":       profile.role,
        "created_at": profile.created_at.isoformat() if profile.created_at else None,
    }
