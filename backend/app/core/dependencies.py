"""
FastAPI dependencies for role-based access control.

Usage in route handlers:
    from app.core.dependencies import require_operator, require_admin

    @router.get("/incidents")
    async def list_incidents(user: OperatorUser) -> ...:
        ...  # user is a verified CurrentUser with role operator or administrator

    @router.get("/admin/users")
    async def list_users(user: AdminUser) -> ...:
        ...  # user is a verified CurrentUser with role administrator only
"""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends, HTTPException, status

from app.core.security import CurrentUser, get_current_user


async def require_operator(
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> CurrentUser:
    """
    Dependency: requires the caller to be authenticated as an operator
    OR an administrator.

    Operators can:
      - View incidents, transcripts, and AI analyses
      - Update incident status and fields
      - Add operator notes and actions
      - View the dashboard, map, analytics, and duplicates pages

    Raises:
        HTTP 403 Forbidden if the user role is not 'operator' or 'administrator'
    """
    if user.role not in ("operator", "administrator"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"Access denied. This endpoint requires the 'operator' role. "
                f"Your current role is '{user.role}'."
            ),
        )
    return user


async def require_admin(
    user: Annotated[CurrentUser, Depends(get_current_user)],
) -> CurrentUser:
    """
    Dependency: requires the caller to be authenticated as an administrator.

    Administrators can:
      - Everything an operator can do, plus:
      - Manage user accounts (create, view, change roles)
      - View audit logs across all operators
      - Access admin-only API endpoints

    Raises:
        HTTP 403 Forbidden if the user role is not 'administrator'
    """
    if user.role != "administrator":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Access denied. This endpoint requires the 'administrator' role. "
                "Contact your system administrator if you need elevated access."
            ),
        )
    return user


# ---------------------------------------------------------------------------
# Type aliases for clean route signatures
# ---------------------------------------------------------------------------
OperatorUser = Annotated[CurrentUser, Depends(require_operator)]
AdminUser    = Annotated[CurrentUser, Depends(require_admin)]
