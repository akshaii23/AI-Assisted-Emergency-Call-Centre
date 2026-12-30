"""
Pydantic schemas for CallSession.

CallSessionCreate  — fields accepted when starting a new call session.
CallSessionRead    — fields returned to API consumers.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


ProcessingStatus = Literal[
    "pending",
    "transcribing",
    "analysing",
    "completed",
    "failed",
    "partial",
    "pending_ai",
]


class CallSessionCreate(BaseModel):
    """Fields required (or optional) when opening a new call session."""

    consent: bool
    language: str | None = None


class CallSessionRead(BaseModel):
    """Full representation of a call session returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    started_at: datetime
    ended_at: datetime | None = None
    audio_path: str | None = None
    consent: bool
    processing_status: ProcessingStatus
    language: str | None = None
