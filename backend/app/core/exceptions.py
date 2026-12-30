"""
Custom exception hierarchy for CallDesk AI.

All service-layer exceptions inherit from AppException so the FastAPI
exception handler in main.py can convert them to HTTP responses with the
correct status codes without try/except blocks scattered across API routes.

Exception → HTTP mapping (enforced in main.py):
  AudioValidationError    → 400 Bad Request
  UnauthorisedError       → 403 Forbidden
  WhisperUnavailableError → 503 Service Unavailable (incident created with status=failed)
  OllamaUnavailableError  → 503 Service Unavailable (incident created with status=pending_ai)
  PiperUnavailableError   → 200 OK with tts_audio_url=null (graceful degradation)
  JSONParseError          → 200 OK with needs_human_review=true (partial incident)
  DatabaseError           → 503 Service Unavailable
"""
from __future__ import annotations


class AppException(Exception):
    """Base class for all CallDesk AI application exceptions."""

    def __init__(self, message: str, detail: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.detail = detail or message

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.message!r})"


# ---------------------------------------------------------------------------
# Client / input errors
# ---------------------------------------------------------------------------

class AudioValidationError(AppException):
    """
    Raised when an uploaded audio file fails validation.

    Causes:
      - MIME type not in the allowed list
      - File size exceeds MAX_AUDIO_SIZE_MB
      - File is empty (zero bytes)
      - File header does not match the declared extension
    """


# ---------------------------------------------------------------------------
# Authentication / authorisation errors
# ---------------------------------------------------------------------------

class UnauthorisedError(AppException):
    """
    Raised when a request lacks valid credentials or the caller's role
    does not permit the requested operation.
    """


# ---------------------------------------------------------------------------
# AI service errors
# ---------------------------------------------------------------------------

class WhisperUnavailableError(AppException):
    """
    Raised when the faster-whisper model cannot be initialised or the
    transcription call fails for any reason.

    When caught by the processing pipeline:
      - The call session processing_status is set to 'failed'.
      - The incident record is created with the transcript field empty.
      - The operator is shown an error and can manually review the session.
    """


class OllamaUnavailableError(AppException):
    """
    Raised when the Ollama REST API is unreachable or returns an error.

    When caught by the processing pipeline:
      - The call session processing_status is set to 'pending_ai'.
      - The transcript is preserved in the database.
      - The incident is created without an AI analysis.
      - The operator can manually review the transcript.
    """


class PiperUnavailableError(AppException):
    """
    Raised when the Piper TTS subprocess fails or times out.

    This is a soft failure — the response still returns HTTP 200 with
    tts_audio_url=null and followup_text set to the generated prompt text
    so the caller interface can display the text fallback.
    """


class JSONParseError(AppException):
    """
    Raised when the LLM response cannot be parsed as valid JSON after
    all extraction attempts (fence-stripping, regex block extraction).

    When caught by the processing pipeline:
      - A partial incident is created with needs_human_review=True.
      - The raw LLM output is stored in the uncertainties field.
    """


# ---------------------------------------------------------------------------
# Infrastructure errors
# ---------------------------------------------------------------------------

class DatabaseError(AppException):
    """
    Raised when a database operation fails (connection error, constraint
    violation, timeout, etc.).

    The original SQLAlchemy exception should be passed as the detail string
    for logging purposes — it must not be surfaced to the client.
    """
