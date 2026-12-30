"""
Audio service — validation, upload to Supabase storage, and TTS delivery.

Public interface
----------------
validate(file)                           → None
upload(session_id, file, db)             → str  (storage path)
upload_tts(session_id, wav_bytes)        → str  (signed URL, 1 h)
"""
from __future__ import annotations

import os
import tempfile
import uuid

from fastapi import UploadFile
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import AudioValidationError, DatabaseError  # noqa: F401 (re-exported)
from app.database.supabase_client import get_supabase
from app.models.database import CallSession
from app.utils.audio_utils import validate_audio
from app.utils.logging_config import get_logger

logger = get_logger(__name__)

_BUCKET = "audio"


# ---------------------------------------------------------------------------
# Validate
# ---------------------------------------------------------------------------

async def validate(file: UploadFile) -> None:
    """Validate *file* against size and MIME-type constraints.

    Delegates to :func:`audio_utils.validate_audio`.
    Raises :class:`AudioValidationError` on failure.
    """
    await validate_audio(file, settings.MAX_AUDIO_SIZE_MB, settings.ALLOWED_AUDIO_MIME)


# ---------------------------------------------------------------------------
# Upload caller audio
# ---------------------------------------------------------------------------

async def upload(
    session_id: uuid.UUID,
    file: UploadFile,
    db: AsyncSession,
) -> str:
    """Save *file* to Supabase storage and record the path in *call_sessions*.

    Steps
    -----
    1. Read the file bytes.
    2. Write them to a temporary file on disk (required by some SDK versions).
    3. Upload to the ``audio`` bucket under ``sessions/{session_id}/{filename}``.
    4. Update ``call_sessions.audio_path`` for the given *session_id*.
    5. Return the storage path string.

    Raises
    ------
    DatabaseError
        On any Supabase storage or database failure.
    """
    file_bytes = await file.read()
    await file.seek(0)

    filename = file.filename or "audio"
    storage_path = f"sessions/{session_id}/{filename}"

    # Write to a temporary file so we have a path on disk
    fd, tmp_path = tempfile.mkstemp(suffix=os.path.splitext(filename)[1] or ".bin")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(file_bytes)

        # Upload to Supabase storage
        try:
            supabase = get_supabase()
            supabase.storage.from_(_BUCKET).upload(storage_path, file_bytes)
        except Exception as exc:
            logger.error("supabase_upload_failed", path=storage_path, error=str(exc))
            raise DatabaseError(
                "Failed to upload audio to storage",
                detail=str(exc),
            ) from exc
    finally:
        # Always clean up the temp file
        try:
            os.unlink(tmp_path)
        except OSError:
            pass

    # Persist the path to call_sessions
    try:
        stmt = (
            update(CallSession)
            .where(CallSession.id == session_id)
            .values(audio_path=storage_path)
        )
        await db.execute(stmt)
        await db.commit()
    except Exception as exc:
        logger.error("audio_path_update_failed", session_id=str(session_id), error=str(exc))
        raise DatabaseError(
            "Failed to update call_sessions.audio_path",
            detail=str(exc),
        ) from exc

    logger.info("audio_uploaded", session_id=str(session_id), path=storage_path)
    return storage_path


# ---------------------------------------------------------------------------
# Upload TTS audio and return a signed URL
# ---------------------------------------------------------------------------

async def upload_tts(session_id: uuid.UUID, wav_bytes: bytes) -> str:
    """Upload *wav_bytes* to Supabase and return a signed URL valid for 1 hour.

    Storage path: ``tts/{session_id}/response.wav``

    Raises
    ------
    DatabaseError
        On any Supabase storage failure.
    """
    storage_path = f"tts/{session_id}/response.wav"

    try:
        supabase = get_supabase()
        supabase.storage.from_(_BUCKET).upload(storage_path, wav_bytes)
        result = supabase.storage.from_(_BUCKET).create_signed_url(storage_path, 3600)
        signed_url: str = result["signedURL"]
    except Exception as exc:
        logger.error("tts_upload_failed", session_id=str(session_id), error=str(exc))
        raise DatabaseError(
            "Failed to upload TTS audio to storage",
            detail=str(exc),
        ) from exc

    logger.info("tts_uploaded", session_id=str(session_id), path=storage_path)
    return signed_url
