"""
Analytics aggregation service for CallDesk AI.

All queries return zero-filled results so the frontend never receives
empty arrays for periods/categories that have no data.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import Incident

# Canonical allowed values — used for zero-filling
_INCIDENT_TYPES = [
    "road_accident",
    "medical_emergency",
    "fire",
    "natural_disaster",
    "crime_security",
    "other_unknown",
]

_PRIORITY_SUGGESTIONS = [
    "critical_review",
    "urgent_review",
    "routine_review",
    "uncertain_incomplete",
]

_STATUSES = [
    "new",
    "reviewing",
    "verified",
    "resolved",
    "closed",
]


async def by_category(db: AsyncSession) -> list[dict]:
    """
    Return incident counts grouped by incident_type.

    Returns
    -------
    list[dict]
        [{"incident_type": str, "count": int}, ...]
        Zero-filled for every canonical incident type.
    """
    stmt = (
        select(Incident.incident_type, func.count().label("count"))
        .where(Incident.incident_type.isnot(None))
        .group_by(Incident.incident_type)
    )
    rows = (await db.execute(stmt)).all()
    db_map = {row.incident_type: row.count for row in rows}
    return [
        {"incident_type": t, "count": db_map.get(t, 0)}
        for t in _INCIDENT_TYPES
    ]


async def by_priority(db: AsyncSession) -> list[dict]:
    """
    Return incident counts grouped by priority_suggestion.

    Returns
    -------
    list[dict]
        [{"priority_suggestion": str, "count": int}, ...]
        Zero-filled for every canonical priority.
    """
    stmt = (
        select(Incident.priority_suggestion, func.count().label("count"))
        .where(Incident.priority_suggestion.isnot(None))
        .group_by(Incident.priority_suggestion)
    )
    rows = (await db.execute(stmt)).all()
    db_map = {row.priority_suggestion: row.count for row in rows}
    return [
        {"priority_suggestion": p, "count": db_map.get(p, 0)}
        for p in _PRIORITY_SUGGESTIONS
    ]


async def by_status(db: AsyncSession) -> list[dict]:
    """
    Return incident counts grouped by status.

    Returns
    -------
    list[dict]
        [{"status": str, "count": int}, ...]
        Zero-filled for every canonical status.
    """
    stmt = (
        select(Incident.status, func.count().label("count"))
        .group_by(Incident.status)
    )
    rows = (await db.execute(stmt)).all()
    db_map = {row.status: row.count for row in rows}
    return [
        {"status": s, "count": db_map.get(s, 0)}
        for s in _STATUSES
    ]


async def trends(period: str, n: int, db: AsyncSession) -> list[dict]:
    """
    Return incident volume over time, bucketed by period.

    Parameters
    ----------
    period:
        One of ``'day'``, ``'week'``, ``'month'``.
    n:
        Number of past periods to return (e.g. 30 for 30 days).
    db:
        Async SQLAlchemy session.

    Returns
    -------
    list[dict]
        [{"period": str, "count": int}, ...]
        Zero-filled for every period in the range even when no incidents exist.
    """
    # Map period name to PostgreSQL date_trunc argument and timedelta
    _period_map = {
        "day":   ("day",   timedelta(days=1)),
        "week":  ("week",  timedelta(weeks=1)),
        "month": ("month", timedelta(days=30)),
    }
    if period not in _period_map:
        period = "day"

    trunc_key, delta = _period_map[period]
    now = datetime.now(timezone.utc)
    start = now - delta * n

    # Use date_trunc to bucket created_at
    stmt = (
        select(
            func.date_trunc(trunc_key, Incident.created_at).label("bucket"),
            func.count().label("count"),
        )
        .where(Incident.created_at >= start)
        .group_by(text("bucket"))
        .order_by(text("bucket"))
    )
    rows = (await db.execute(stmt)).all()
    db_map = {row.bucket.isoformat(): row.count for row in rows}

    # Generate the full list of period labels and zero-fill
    result = []
    cursor = start
    while cursor <= now:
        # Truncate the cursor to the period boundary for a consistent label
        if trunc_key == "day":
            label = cursor.strftime("%Y-%m-%d")
            bucket_key = cursor.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
        elif trunc_key == "week":
            # Align to Monday
            aligned = cursor - timedelta(days=cursor.weekday())
            label = aligned.strftime("%Y-%m-%d")
            bucket_key = aligned.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
        else:  # month
            label = cursor.strftime("%Y-%m")
            bucket_key = cursor.replace(day=1, hour=0, minute=0, second=0, microsecond=0).isoformat()

        result.append({"period": label, "count": db_map.get(bucket_key, 0)})
        cursor += delta

    # Deduplicate labels (week/month alignment can produce duplicates)
    seen: set[str] = set()
    deduped = []
    for item in result:
        if item["period"] not in seen:
            seen.add(item["period"])
            deduped.append(item)

    return deduped
