"""
Pydantic schemas for the Dashboard API.

DashboardSummary — aggregate statistics plus a prioritised incident queue.
"""
from __future__ import annotations

from pydantic import BaseModel

from app.schemas.incident import IncidentRead


class DashboardSummary(BaseModel):
    """
    Top-level payload returned by GET /api/dashboard.

    Counts reflect the current state of the incidents table.
    ``incident_queue`` contains incidents sorted by priority then created_at,
    populated and sorted by the dashboard service layer.
    """

    total_incidents: int
    new_incidents: int
    critical_review_count: int
    urgent_review_count: int
    resolved_incidents: int
    needs_human_review_count: int
    incident_queue: list[IncidentRead] = []
