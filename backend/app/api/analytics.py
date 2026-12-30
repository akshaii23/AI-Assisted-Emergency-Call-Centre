"""
Analytics endpoints.

GET /api/analytics/categories — Incidents grouped by incident_type.
GET /api/analytics/priorities — Incidents grouped by priority_suggestion.
GET /api/analytics/statuses   — Incidents grouped by status.
GET /api/analytics/trends     — Incident volume over time (day|week|month).
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query

from app.core.dependencies import OperatorUser
from app.database.connection import DbSession
import app.services.analytics_service as analytics_service

router = APIRouter(tags=["analytics"])


@router.get("/analytics/categories")
async def get_categories(
    db: DbSession,
    _user: OperatorUser,
) -> list[dict[str, Any]]:
    """
    Return incident counts grouped by category (incident_type).

    Zero-filled for all six canonical categories so the chart always has
    a complete dataset.
    """
    return await analytics_service.by_category(db)


@router.get("/analytics/priorities")
async def get_priorities(
    db: DbSession,
    _user: OperatorUser,
) -> list[dict[str, Any]]:
    """
    Return incident counts grouped by priority_suggestion.

    Zero-filled for all four canonical priorities.
    """
    return await analytics_service.by_priority(db)


@router.get("/analytics/statuses")
async def get_statuses(
    db: DbSession,
    _user: OperatorUser,
) -> list[dict[str, Any]]:
    """
    Return incident counts grouped by status.

    Zero-filled for all five canonical statuses.
    """
    return await analytics_service.by_status(db)


@router.get("/analytics/trends")
async def get_trends(
    db: DbSession,
    _user: OperatorUser,
    period: str = Query(default="day", pattern="^(day|week|month)$"),
    n: int = Query(default=30, ge=1, le=365),
) -> list[dict[str, Any]]:
    """
    Return incident volume bucketed by time period.

    Parameters
    ----------
    period:
        ``day`` | ``week`` | ``month`` — the bucketing interval.
    n:
        Number of past periods to include (default 30).

    Returns zero-filled results for every period in the range.
    """
    return await analytics_service.trends(period=period, n=n, db=db)
