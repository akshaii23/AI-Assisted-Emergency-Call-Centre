"""
Incident service for CallDesk AI.

Provides three operations:
  create_from_analysis — atomically inserts Incident, Transcript, and AIAnalysis rows.
  get_incident         — returns a fully joined IncidentFull schema by id.
  patch_incident       — updates allowed fields and records an IncidentAction audit row.

TranscriptResult is defined here as a lightweight dataclass used by the
transcription pipeline to pass speech-to-text output into this service.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.models.database import AIAnalysis, CallSession, Incident, IncidentAction, Transcript
from app.schemas import AIAnalysisExtraction, IncidentFull, IncidentPatch


@dataclass
class TranscriptResult:
    """Lightweight carrier for speech-to-text output."""

    text: str
    language: str
    model: str


# ---------------------------------------------------------------------------
# create_from_analysis
# ---------------------------------------------------------------------------

async def create_from_analysis(
    session: CallSession,
    transcript_result: TranscriptResult,
    analysis: AIAnalysisExtraction,
    db: AsyncSession,
    *,
    analysis_model: str | None = None,
) -> Incident:
    """
    Atomically insert an Incident, a Transcript, and an AIAnalysis row.

    All three rows are written inside a single transaction.  If any insert
    fails the whole unit of work is rolled back and the exception propagates
    to the caller.

    Parameters
    ----------
    session:
        The CallSession ORM object whose id is recorded on the Incident.
    transcript_result:
        Speech-to-text output for the call.
    analysis:
        Structured extraction returned by the Ollama analysis service.
    db:
        Async SQLAlchemy session (injected by FastAPI ``get_db`` dependency).
    analysis_model:
        Name of the LLM used for analysis.  Defaults to ``settings.OLLAMA_MODEL``.

    Returns
    -------
    Incident
        The newly created ORM object (not yet expired — ``expire_on_commit=False``).
    """
    if analysis_model is None:
        analysis_model = settings.OLLAMA_MODEL

    # --- Incident ---------------------------------------------------------
    incident = Incident(
        call_session_id=session.id,
        incident_type=analysis.incident_type,
        location_text=analysis.location_text,
        caller_name=analysis.caller_name,
        caller_phone=analysis.caller_phone,
        people_involved=analysis.people_involved,
        description=analysis.summary,
        priority_suggestion=analysis.priority_suggestion,
        needs_human_review=analysis.needs_human_review,
        status="new",
    )
    db.add(incident)
    # Flush so that incident.id is available for the FK columns below
    await db.flush()

    # --- Transcript -------------------------------------------------------
    transcript = Transcript(
        incident_id=incident.id,
        transcript_text=transcript_result.text,
        speech_model=transcript_result.model,
        language=transcript_result.language,
    )
    db.add(transcript)

    # --- AIAnalysis -------------------------------------------------------
    ai_analysis = AIAnalysis(
        incident_id=incident.id,
        model_name=analysis_model,
        summary=analysis.summary,
        extracted_json=analysis.model_dump(),
        category_suggestion=analysis.incident_type,
        priority_suggestion=analysis.priority_suggestion,
        needs_human_review=analysis.needs_human_review,
        missing_information=analysis.missing_information,
        uncertainties=analysis.uncertainties,
    )
    db.add(ai_analysis)

    # Flush remaining rows; the caller (or get_db) commits the transaction.
    await db.flush()

    return incident


# ---------------------------------------------------------------------------
# get_incident
# ---------------------------------------------------------------------------

async def get_incident(id: uuid.UUID, db: AsyncSession) -> IncidentFull:
    """
    Return a fully-populated IncidentFull schema by primary key.

    Eagerly loads the ``transcripts``, ``ai_analyses``, and ``actions``
    relationships in a single round-trip using ``selectinload``.
    Also populates ``possible_duplicate`` when the incident has a duplicate link.

    Raises
    ------
    HTTPException (404)
        If no Incident with the given *id* exists.
    """
    stmt = (
        select(Incident)
        .where(Incident.id == id)
        .options(
            selectinload(Incident.transcripts),
            selectinload(Incident.ai_analyses),
            selectinload(Incident.actions),
            selectinload(Incident.duplicate_original),
        )
    )
    result = await db.execute(stmt)
    incident = result.scalar_one_or_none()

    if incident is None:
        raise HTTPException(status_code=404, detail=f"Incident {id} not found.")

    full = IncidentFull.model_validate(incident)

    # Populate the embedded duplicate summary (task 7.6)
    if incident.duplicate_original is not None:
        from app.schemas.incident import PossibleDuplicateSummary
        full.possible_duplicate = PossibleDuplicateSummary.model_validate(
            incident.duplicate_original
        )

    return full


# ---------------------------------------------------------------------------
# patch_incident
# ---------------------------------------------------------------------------

async def patch_incident(
    id: uuid.UUID,
    patch: IncidentPatch,
    operator_id: uuid.UUID,
    db: AsyncSession,
) -> Incident:
    """
    Apply a partial update to an Incident and record an audit action.

    Only fields explicitly set to a non-``None`` value in *patch* are written.
    If the ``status`` field changes, an ``IncidentAction`` with
    ``action_type='status_change'`` is inserted; otherwise the action type is
    ``'field_edit'``.

    Parameters
    ----------
    id:
        Primary key of the Incident to update.
    patch:
        ``IncidentPatch`` with the fields to change.
    operator_id:
        UUID of the operator performing the edit (stored on the action row).
    db:
        Async SQLAlchemy session.

    Returns
    -------
    Incident
        The updated ORM object.

    Raises
    ------
    HTTPException (404)
        If no Incident with the given *id* exists.
    """
    result = await db.execute(select(Incident).where(Incident.id == id))
    incident = result.scalar_one_or_none()

    if incident is None:
        raise HTTPException(status_code=404, detail=f"Incident {id} not found.")

    # Collect only the fields the caller wants to change
    updates = patch.model_dump(exclude_none=True)

    old_status: str | None = None
    new_status: str | None = None

    if "status" in updates and updates["status"] != incident.status:
        old_status = incident.status
        new_status = updates["status"]

    # Apply changes to the ORM object
    for field, value in updates.items():
        setattr(incident, field, value)

    # Determine action type
    action_type = "status_change" if old_status is not None else "field_edit"

    action = IncidentAction(
        incident_id=id,
        operator_id=operator_id,
        action_type=action_type,
        old_status=old_status,
        new_status=new_status,
    )
    db.add(action)

    await db.flush()

    return incident
