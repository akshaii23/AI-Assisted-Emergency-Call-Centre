"""
Pydantic schemas for Incident.

IncidentRead  — summary row used in list views and the dashboard queue.
IncidentFull  — complete incident with nested transcript, analysis, and actions.
IncidentPatch — partial-update payload (all fields optional).
"""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.ai_analysis import AIAnalysisRead
from app.schemas.incident_action import IncidentActionRead
from app.schemas.transcript import TranscriptRead


class IncidentRead(BaseModel):
    """Flat incident summary returned in list responses and the dashboard queue."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    call_session_id: uuid.UUID | None = None
    caller_name: str | None = None
    caller_phone: str | None = None
    incident_type: str | None = None
    location_text: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    coordinates_verified: bool
    description: str | None = None
    people_involved: str | None = None
    priority_suggestion: str | None = None
    status: str
    needs_human_review: bool
    assigned_to: uuid.UUID | None = None
    possible_duplicate_of: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime


class IncidentFull(IncidentRead):
    """
    Complete incident record including nested related objects.

    Extends ``IncidentRead`` with the most recent transcript, the most recent
    AI analysis, and the full action history.  Also embeds a brief summary of
    the matched duplicate incident when ``possible_duplicate_of`` is set.
    """

    transcripts: list[TranscriptRead] = []
    ai_analyses: list[AIAnalysisRead] = []
    actions: list[IncidentActionRead] = []
    # Embedded duplicate summary — populated by the incident service when
    # possible_duplicate_of is not null (task 7.6)
    possible_duplicate: "PossibleDuplicateSummary | None" = None


class PossibleDuplicateSummary(BaseModel):
    """Brief summary of the original incident that this one may duplicate."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    incident_type: str | None = None
    location_text: str | None = None
    created_at: datetime


class IncidentPatch(BaseModel):
    """Partial-update payload — every field is optional."""

    incident_type: str | None = None
    location_text: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    coordinates_verified: bool | None = None
    description: str | None = None
    people_involved: str | None = None
    priority_suggestion: str | None = None
    status: str | None = None
    assigned_to: uuid.UUID | None = None
    needs_human_review: bool | None = None
