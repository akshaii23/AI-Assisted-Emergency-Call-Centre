"""
Incident action endpoints.

POST /api/incidents/{id}/actions — Record an operator action against an incident.
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.core.dependencies import OperatorUser
from app.database.connection import DbSession
from app.models.database import Incident, IncidentAction
from app.schemas.incident_action import IncidentActionCreate, IncidentActionRead

router = APIRouter(tags=["actions"])


@router.post(
    "/incidents/{id}/actions",
    response_model=IncidentActionRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_incident_action(
    id: uuid.UUID,
    body: IncidentActionCreate,
    db: DbSession,
    current_user: OperatorUser,
) -> IncidentActionRead:
    """
    Record an operator action against an incident.

    - Requires operator or administrator role.
    - Returns 404 if no incident with the given ID exists.
    - Inserts an ``incident_actions`` row and returns the created record.
    """
    # Verify the incident exists
    result = await db.execute(select(Incident).where(Incident.id == id))
    incident = result.scalar_one_or_none()
    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident {id} not found.",
        )

    action = IncidentAction(
        incident_id=id,
        operator_id=current_user.id,
        action_type=body.action_type,
        notes=body.notes,
        old_status=body.old_status,
        new_status=body.new_status,
    )
    db.add(action)
    await db.flush()  # populate server-side defaults (id, created_at) before returning
    await db.refresh(action)

    return IncidentActionRead.model_validate(action)
