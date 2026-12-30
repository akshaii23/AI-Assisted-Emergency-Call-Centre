"""
Call session endpoints.

POST /api/test-calls              — Start a new call session (no auth required).
GET  /api/test-calls/{id}         — Retrieve a call session by ID (no auth required).
POST /api/test-calls/{id}/audio   — Upload audio for a call session (no auth required).
POST /api/test-calls/{id}/process — Run the full AI processing pipeline (no auth required).
"""
from __future__ import annotations

import asyncio
import os
import tempfile
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload

from app.ai.json_parser import build_partial_analysis, extract_json
from app.core.exceptions import OllamaUnavailableError, PiperUnavailableError, WhisperUnavailableError
from app.core.rate_limit import limiter
from app.database.connection import DbSession
from app.database.supabase_client import get_supabase
from app.models.database import CallSession
from app.schemas.ai_analysis import AIAnalysisExtraction
from app.services import audio_service
from app.services import duplicate_service
from app.services import incident_service
from app.services import ollama_service as _ollama_module
from app.services import piper_service as _piper_module
from app.services import whisper_service as _whisper_module
from app.utils.logging_config import get_logger

logger = get_logger(__name__)

router = APIRouter(tags=["calls"])

# ---------------------------------------------------------------------------
# Module-level service singletons
# ---------------------------------------------------------------------------
_ollama = _ollama_module.ollama_service
_piper = _piper_module.piper_service
_whisper = _whisper_module.whisper_service


# ---------------------------------------------------------------------------
# Response model
# ---------------------------------------------------------------------------

class ProcessResult(BaseModel):
    """Full result of POST /api/test-calls/{id}/process."""

    incident_id: uuid.UUID | None = None
    transcript: str | None = None
    ai_analysis: dict | None = None
    followup_text: str | None = None
    tts_audio_url: str | None = None
    status: str
    processing_status: str


# ---------------------------------------------------------------------------
# Helper: update call_sessions.processing_status
# ---------------------------------------------------------------------------

async def _update_status(session_id: uuid.UUID, status: str, db) -> None:
    await db.execute(
        update(CallSession)
        .where(CallSession.id == session_id)
        .values(processing_status=status)
    )
    # We do NOT commit here — the get_db dependency commits the outer transaction
    # unless an exception is raised.  Callers that need an immediate commit
    # (before raising HTTPException) must flush and commit themselves.


# ---------------------------------------------------------------------------
# POST /test-calls
# ---------------------------------------------------------------------------

@router.post("/test-calls", status_code=201)
async def create_test_call(db: DbSession) -> JSONResponse:
    """
    Insert a new call_sessions row with processing_status='pending' and
    return the session_id and started_at timestamp.

    No authentication required — this endpoint simulates an incoming caller.
    """
    session = CallSession(
        processing_status="pending",
        started_at=datetime.now(timezone.utc),
    )
    db.add(session)
    await db.flush()   # populate session.id and session.started_at without committing yet

    return JSONResponse(
        status_code=201,
        content={
            "session_id": str(session.id),
            "started_at": session.started_at.isoformat(),
        },
    )


# ---------------------------------------------------------------------------
# GET /test-calls/{id}
# ---------------------------------------------------------------------------

@router.get("/test-calls/{id}", status_code=200)
async def get_test_call(
    id: uuid.UUID,
    db: DbSession,
) -> JSONResponse:
    """
    Retrieve a call session by ID.

    Returns session_id, processing_status, started_at, audio_path, and
    the linked incident_id (if one has been created).

    Raises 404 if the call session does not exist.
    """
    result = await db.execute(
        select(CallSession)
        .where(CallSession.id == id)
        .options(selectinload(CallSession.incident))
    )
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=404, detail="Call session not found")

    incident_id: str | None = None
    if session.incident is not None:
        incident_id = str(session.incident.id)

    return JSONResponse(
        status_code=200,
        content={
            "session_id": str(session.id),
            "processing_status": session.processing_status,
            "started_at": session.started_at.isoformat() if session.started_at else None,
            "ended_at": session.ended_at.isoformat() if session.ended_at else None,
            "audio_path": session.audio_path,
            "incident_id": incident_id,
        },
    )


# ---------------------------------------------------------------------------
# POST /test-calls/{id}/audio
# ---------------------------------------------------------------------------

@router.post("/test-calls/{id}/audio", status_code=200)
@limiter.limit("10/minute")
async def upload_call_audio(
    id: uuid.UUID,
    request: Request,
    db: DbSession,
    file: UploadFile = File(...),
) -> JSONResponse:
    """
    Accept an audio file for an existing call session, validate it, upload it
    to storage, then advance the session's processing_status to 'transcribing'.

    No authentication required — this endpoint simulates an incoming caller.

    Raises 404 if the call session does not exist.
    Raises 400 (via AppException handler) if the audio file is invalid.
    """
    # Confirm the session exists
    result = await db.execute(select(CallSession).where(CallSession.id == id))
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=404, detail="Call session not found")

    # Validate then upload
    await audio_service.validate(file)
    storage_path = await audio_service.upload(session_id=id, file=file, db=db)

    # Advance processing status to 'transcribing'
    await db.execute(
        update(CallSession)
        .where(CallSession.id == id)
        .values(processing_status="transcribing")
    )
    await db.commit()

    return JSONResponse(
        status_code=200,
        content={"audio_path": storage_path},
    )


# ---------------------------------------------------------------------------
# POST /test-calls/{id}/process
# ---------------------------------------------------------------------------

@router.post("/test-calls/{id}/process", response_model=ProcessResult)
async def process_call(
    id: uuid.UUID,
    db: DbSession,
) -> ProcessResult:
    """
    Run the full AI processing pipeline for a call session.

    Pipeline:
      1. Load call session and validate audio_path is set.
      2. Download audio bytes from Supabase storage.
      3. Write audio to a temp file; run Whisper transcription.
         → On WhisperUnavailableError: set status='failed', raise 503.
      4. Run Ollama analysis on the transcript text.
         → On OllamaUnavailableError: set status='pending_ai', return early.
         → On ValidationError / JSONParseError: build partial analysis,
           set needs_human_review=True.
      5. Persist Incident + Transcript + AIAnalysis via incident_service.
         → Set status='partial' when needs_human_review=True, else 'completed'.
      6. Fire-and-forget async duplicate check.
      7. If analysis.missing_information is non-empty: generate follow-up text
         via Ollama and attempt TTS synthesis via Piper.
         → On PiperUnavailableError: return followup_text with tts_audio_url=None.
      8. Return ProcessResult.

    No authentication required.
    """
    # ------------------------------------------------------------------
    # 1. Load call session
    # ------------------------------------------------------------------
    result = await db.execute(
        select(CallSession).where(CallSession.id == id)
    )
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=404, detail="Call session not found")

    if not session.audio_path:
        raise HTTPException(
            status_code=400,
            detail="No audio file uploaded for this session. "
                   "POST /api/test-calls/{id}/audio first.",
        )

    # ------------------------------------------------------------------
    # 2. Download audio bytes from Supabase storage
    # ------------------------------------------------------------------
    try:
        supabase = get_supabase()
        audio_bytes: bytes = supabase.storage.from_("audio").download(session.audio_path)
    except Exception as exc:
        logger.error(
            "audio_download_failed",
            extra={"session_id": str(id), "path": session.audio_path, "error": str(exc)},
        )
        raise HTTPException(
            status_code=503,
            detail="Failed to download audio from storage.",
        ) from exc

    # ------------------------------------------------------------------
    # 3. Whisper transcription
    # ------------------------------------------------------------------
    # Status is already 'transcribing' (set by /audio endpoint).
    # We re-assert it here in case process is called without going through
    # the /audio endpoint (defensive).
    await _update_status(id, "transcribing", db)

    tmp_path: str | None = None
    transcript_result: incident_service.TranscriptResult

    try:
        # Write audio to a temporary file — faster-whisper requires a file path.
        suffix = os.path.splitext(session.audio_path)[1] or ".bin"
        fd, tmp_path = tempfile.mkstemp(suffix=suffix)
        with os.fdopen(fd, "wb") as fh:
            fh.write(audio_bytes)

        transcript_result = await _whisper.transcribe(tmp_path)
    except WhisperUnavailableError:
        # Commit the 'failed' status before raising so the status is durable.
        await _update_status(id, "failed", db)
        await db.commit()
        logger.warning("whisper_unavailable", extra={"session_id": str(id)})
        raise HTTPException(
            status_code=503,
            detail="Transcription service unavailable.",
        )
    finally:
        if tmp_path is not None:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

    # ------------------------------------------------------------------
    # 4. Ollama analysis
    # ------------------------------------------------------------------
    await _update_status(id, "analysing", db)

    analysis: AIAnalysisExtraction
    _raw_json: str = ""  # captured for partial analysis fallback

    try:
        _raw_json = await _ollama.analyse(transcript_result.text)
        parsed_dict = extract_json(_raw_json)
        analysis = AIAnalysisExtraction.model_validate(parsed_dict)
    except OllamaUnavailableError:
        await _update_status(id, "pending_ai", db)
        await db.commit()
        logger.warning("ollama_unavailable", extra={"session_id": str(id)})
        return ProcessResult(
            incident_id=None,
            transcript=transcript_result.text,
            ai_analysis=None,
            followup_text=None,
            tts_audio_url=None,
            status="pending_ai",
            processing_status="pending_ai",
        )
    except Exception as exc:
        # JSONParseError or Pydantic ValidationError — build a partial analysis.
        logger.warning(
            "ollama_analysis_parse_failed",
            extra={"session_id": str(id), "error": str(exc)},
        )
        analysis = build_partial_analysis(_raw_json, exc)
        analysis.needs_human_review = True

    # Enforce: missing location always requires human review (req 4.9 / 5.4).
    if not analysis.location_text:
        analysis.needs_human_review = True
        if "location_text" not in analysis.missing_information:
            analysis.missing_information = list(analysis.missing_information) + ["location_text"]

    # ------------------------------------------------------------------
    # 5. Persist incident + analysis
    # ------------------------------------------------------------------
    incident = await incident_service.create_from_analysis(
        session, transcript_result, analysis, db
    )

    final_status = "partial" if analysis.needs_human_review else "completed"
    await _update_status(id, final_status, db)

    # Commit the transaction now — everything up to this point is durable.
    await db.commit()

    # ------------------------------------------------------------------
    # 6. Async duplicate check (non-blocking, fire-and-forget)
    # ------------------------------------------------------------------
    asyncio.create_task(
        duplicate_service.check_and_flag(incident.id, db)
    )

    # ------------------------------------------------------------------
    # 7. TTS follow-up for missing fields
    # ------------------------------------------------------------------
    followup_text: str | None = None
    tts_audio_url: str | None = None

    if analysis.missing_information:
        try:
            followup_text = await _ollama.generate_followup(analysis.missing_information)
        except OllamaUnavailableError:
            logger.warning(
                "ollama_followup_unavailable",
                extra={"session_id": str(id)},
            )
            # No follow-up text available; skip TTS as well.
            followup_text = None

        if followup_text:
            try:
                wav_bytes = await _piper.synthesise(followup_text)
                tts_audio_url = await audio_service.upload_tts(id, wav_bytes)
            except PiperUnavailableError:
                logger.info(
                    "piper_unavailable_text_fallback",
                    extra={"session_id": str(id)},
                )
                # Soft failure — return text, tts_audio_url stays None.

    # ------------------------------------------------------------------
    # 8. Return result
    # ------------------------------------------------------------------
    return ProcessResult(
        incident_id=incident.id,
        transcript=transcript_result.text,
        ai_analysis=analysis.model_dump(),
        followup_text=followup_text,
        tts_audio_url=tts_audio_url,
        status="ok",
        processing_status=final_status,
    )
