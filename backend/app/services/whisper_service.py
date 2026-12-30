"""
Whisper transcription service for CallDesk AI.

Wraps faster-whisper's WhisperModel in an async-friendly interface.
Transcription runs in a thread pool via asyncio.to_thread so it does not
block the event loop.

Error handling:
  - Any exception raised by faster-whisper (model load or transcription) is
    caught and re-raised as WhisperUnavailableError.
  - An empty transcript (no segments, or all segments produce only whitespace)
    is not an error — text is returned as "".
"""
from __future__ import annotations

import asyncio
import logging

from faster_whisper import WhisperModel

from app.core.config import settings
from app.core.exceptions import WhisperUnavailableError
from app.services.incident_service import TranscriptResult

logger = logging.getLogger(__name__)


class WhisperService:
    """Async wrapper around a faster-whisper WhisperModel."""

    def __init__(self, model_name: str) -> None:
        try:
            self._model = WhisperModel(
                model_name,
                device="cpu",
                compute_type="int8",
            )
        except Exception as exc:
            raise WhisperUnavailableError(
                f"Failed to initialise Whisper model '{model_name}': {exc}",
                detail=str(exc),
            ) from exc

    async def transcribe(self, audio_path: str) -> TranscriptResult:
        """
        Transcribe *audio_path* and return a TranscriptResult.

        Raises
        ------
        WhisperUnavailableError
            If faster-whisper raises any exception during transcription.
        """
        try:
            segments, info = await asyncio.to_thread(
                self._model.transcribe, audio_path, beam_size=5
            )
            text = " ".join(s.text.strip() for s in segments)
        except Exception as exc:
            raise WhisperUnavailableError(
                f"Whisper transcription failed: {exc}",
                detail=str(exc),
            ) from exc

        return TranscriptResult(
            text=text or "",
            language=info.language,
            model=f"faster-whisper/{self._model.model_size_or_path}",
        )


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

whisper_service = WhisperService(settings.WHISPER_MODEL)
