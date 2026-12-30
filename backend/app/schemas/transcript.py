"""
Pydantic schemas for Transcript.

TranscriptRead — the full transcripts row returned by the API.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TranscriptRead(BaseModel):
    """Full representation of a transcripts row returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    incident_id: uuid.UUID
    transcript_text: str
    speech_model: str | None = None
    language: str | None = None
    created_at: datetime
