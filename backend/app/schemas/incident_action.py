"""
Pydantic schemas for IncidentAction.

IncidentActionCreate — fields accepted when recording an operator action.
IncidentActionRead   — full incident_actions row returned by the API.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


ActionType = Literal[
    "status_change",
    "field_edit",
    "note_added",
    "assignment",
    "priority_override",
    "duplicate_flagged",
    "coordinates_verified",
]


class IncidentActionCreate(BaseModel):
    """Fields required (or optional) when creating an incident action."""

    action_type: ActionType
    notes: str | None = None
    old_status: str | None = None
    new_status: str | None = None


class IncidentActionRead(BaseModel):
    """Full representation of an incident_actions row returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    incident_id: uuid.UUID
    operator_id: uuid.UUID | None = None
    action_type: ActionType
    notes: str | None = None
    old_status: str | None = None
    new_status: str | None = None
    created_at: datetime
