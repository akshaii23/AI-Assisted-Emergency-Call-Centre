"""
Incident endpoints.

GET   /api/incidents          — Paginated, filtered list of incidents.
GET   /api/incidents/{id}     — Full incident detail (transcript + AI analysis + actions).
PATCH /api/incidents/{id}     — Partial update of an incident.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Query
from sqlalchemy import cast, func, or_, select
from sqlalchemy.dialects.postgresql import TEXT

from app.core.dependencies import OperatorUser
from app.database.connection import DbSession
from app.models.database import Incident
from app.schemas.incident import IncidentFull, IncidentPatch, IncidentRead
import app.services.incident_service as incident_service

router = APIRouter(tags=["incidents"])


@router.get("/incidents")
async def list_incidents(
    db: DbSession,
    _user: OperatorUser,
    # --- filter params ---
    status: str | None = Query(default=None),
    incident_type: str | None = Query(default=None),
    priority_suggestion: str | None = Query(default=None),
    coordinates_verified: bool | None = Query(default=None),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    search: str | None = Query(default=None),
    # --- pagination ---
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
) -> dict[str, Any]:
    """
    Return a paginated list of incidents filtered by the supplied query params.

    Filters applied (all optional, combined with AND):
    - ``status``              exact match
    - ``incident_type``       exact match
    - ``priority_suggestion`` exact match
    - ``date_from``           created_at >= date_from
    - ``date_to``             created_at <= date_to
    - ``search``              incident ID prefix (UUID cast to text ILIKE) OR
                              location_text ILIKE %search%

    Results are sorted by ``created_at DESC``.

    Returns::

        {
            "items": [<IncidentRead>, ...],
            "total": <int>,
            "page": <int>,
            "page_size": <int>,
        }
    """
    # Build the base WHERE conditions
    conditions = []

    if status is not None:
        conditions.append(Incident.status == status)

    if incident_type is not None:
        conditions.append(Incident.incident_type == incident_type)

    if priority_suggestion is not None:
        conditions.append(Incident.priority_suggestion == priority_suggestion)

    if coordinates_verified is not None:
        conditions.append(Incident.coordinates_verified == coordinates_verified)

    if date_from is not None:
        conditions.append(Incident.created_at >= date_from)

    if date_to is not None:
        conditions.append(Incident.created_at <= date_to)

    if search is not None:
        pattern = f"{search}%"
        location_pattern = f"%{search}%"
        conditions.append(
            or_(
                cast(Incident.id, TEXT).ilike(pattern),
                Incident.location_text.ilike(location_pattern),
            )
        )

    # --- total count ---
    count_stmt = select(func.count()).select_from(Incident)
    if conditions:
        count_stmt = count_stmt.where(*conditions)
    total: int = (await db.execute(count_stmt)).scalar_one()

    # --- paginated fetch ---
    offset = (page - 1) * page_size
    data_stmt = (
        select(Incident)
        .order_by(Incident.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    if conditions:
        data_stmt = data_stmt.where(*conditions)

    rows = (await db.execute(data_stmt)).scalars().all()
    items = [IncidentRead.model_validate(row) for row in rows]

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/incidents/{id}", response_model=IncidentFull)
async def get_incident(
    id: uuid.UUID,
    db: DbSession,
    _user: OperatorUser,
) -> IncidentFull:
    """
    Return a fully-populated incident by ID.

    Includes the transcript, AI analysis, and action history.
    Returns 404 if no incident with the given ID exists.
    """
    return await incident_service.get_incident(id, db)


@router.patch("/incidents/{id}", response_model=IncidentRead, status_code=200)
async def patch_incident(
    id: uuid.UUID,
    patch: IncidentPatch,
    db: DbSession,
    current_user: OperatorUser,
) -> IncidentRead:
    """
    Partially update an incident.

    Only the fields present in the request body are updated; omitted fields
    are left unchanged.  An ``IncidentAction`` audit row is recorded for the
    change.

    Returns 404 if no incident with the given ID exists.
    """
    updated = await incident_service.patch_incident(
        id=id,
        patch=patch,
        operator_id=current_user.id,
        db=db,
    )
    return IncidentRead.model_validate(updated)
