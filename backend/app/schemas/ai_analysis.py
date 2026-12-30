"""
Pydantic schemas for AI analysis artefacts.

AIAnalysisExtraction — the structured payload the Ollama service must return.
AIAnalysisRead       — the full ai_analyses row returned by the API.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


IncidentType = Literal[
    "road_accident",
    "medical_emergency",
    "fire",
    "natural_disaster",
    "crime_security",
    "other_unknown",
]

PrioritySuggestion = Literal[
    "critical_review",
    "urgent_review",
    "routine_review",
    "uncertain_incomplete",
]


class AIAnalysisExtraction(BaseModel):
    """
    Structured output the Ollama service extracts from a call transcript.

    Both ``incident_type`` and ``priority_suggestion`` are constrained to the
    closed sets defined in the database CHECK constraints.
    """

    incident_type: IncidentType
    location_text: str | None = None
    caller_name: str | None = None
    caller_phone: str | None = None
    people_involved: str | None = None
    injuries_reported: str | None = None
    summary: str
    priority_suggestion: PrioritySuggestion
    needs_human_review: bool
    missing_information: list[str] = []
    uncertainties: list[str] = []


class AIAnalysisRead(BaseModel):
    """Full representation of an ai_analyses row returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    incident_id: uuid.UUID
    model_name: str | None = None
    summary: str | None = None
    extracted_json: dict | None = None
    category_suggestion: str | None = None
    priority_suggestion: str | None = None
    needs_human_review: bool
    missing_information: list[str] = []
    uncertainties: list[str] = []
    created_at: datetime
