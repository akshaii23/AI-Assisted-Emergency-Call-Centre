"""
Dashboard summary endpoint.

GET /api/dashboard/summary — Aggregate statistics + prioritised incident queue.
"""
from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import func, select

from app.core.dependencies import OperatorUser
from app.database.connection import DbSession
from app.models.database import Incident
from app.schemas.dashboard import DashboardSummary
from app.schemas.incident import IncidentRead

router = APIRouter(tags=["dashboard"])

# Priority sort order: lower number = higher priority
_PRIORITY_ORDER = {
    "critical_review":      0,
    "urgent_review":        1,
    "routine_review":       2,
    "uncertain_incomplete": 3,
}


@router.get("/dashboard/summary", response_model=DashboardSummary)
async def get_dashboard_summary(
    db: DbSession,
    _user: OperatorUser,
) -> DashboardSummary:
    """
    Return aggregate incident statistics and the top 20 prioritised incidents.

    All counts come from live database queries — no hardcoded values.

    Returns
    -------
    DashboardSummary
        Aggregate counts and a prioritised incident queue (up to 20 rows),
        sorted by priority label then created_at ascending (oldest first within
        a priority band).
    """
    # ------------------------------------------------------------------
    # Aggregate counts — single round-trip using conditional SUM
    # ------------------------------------------------------------------
    stmt = select(
        func.count().label("total"),
        func.sum(
            func.cast(Incident.status == "new", func.Integer)
        ).label("new_count"),
        func.sum(
            func.cast(Incident.priority_suggestion == "critical_review", func.Integer)
        ).label("critical_count"),
        func.sum(
            func.cast(Incident.priority_suggestion == "urgent_review", func.Integer)
        ).label("urgent_count"),
        func.sum(
            func.cast(Incident.status == "resolved", func.Integer)
        ).label("resolved_count"),
        func.sum(
            func.cast(Incident.needs_human_review == True, func.Integer)  # noqa: E712
        ).label("review_count"),
    ).select_from(Incident)

    row = (await db.execute(stmt)).one()

    total                 = int(row.total or 0)
    new_incidents         = int(row.new_count or 0)
    critical_review_count = int(row.critical_count or 0)
    urgent_review_count   = int(row.urgent_count or 0)
    resolved_incidents    = int(row.resolved_count or 0)
    needs_human_review_count = int(row.review_count or 0)

    # ------------------------------------------------------------------
    # Incident queue — top 20, open statuses, sorted by priority then age
    # ------------------------------------------------------------------
    queue_stmt = (
        select(Incident)
        .where(Incident.status.in_(["new", "reviewing", "verified"]))
        .order_by(Incident.created_at.asc())
        .limit(100)                 # fetch up to 100 then sort in Python by priority
    )
    queue_rows = (await db.execute(queue_stmt)).scalars().all()

    # Sort by priority order first, then by created_at (already sorted asc)
    sorted_rows = sorted(
        queue_rows,
        key=lambda i: (
            _PRIORITY_ORDER.get(i.priority_suggestion or "uncertain_incomplete", 9),
            i.created_at,
        ),
    )[:20]

    incident_queue = [IncidentRead.model_validate(r) for r in sorted_rows]

    return DashboardSummary(
        total_incidents=total,
        new_incidents=new_incidents,
        critical_review_count=critical_review_count,
        urgent_review_count=urgent_review_count,
        resolved_incidents=resolved_incidents,
        needs_human_review_count=needs_human_review_count,
        incident_queue=incident_queue,
    )
