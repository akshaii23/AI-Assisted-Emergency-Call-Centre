"""
Application settings loaded from environment variables via pydantic-settings.
All credentials must be provided via a .env file or environment.
Never hard-code secrets in this file.
"""
from functools import lru_cache
from typing import Any

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ------------------------------------------------------------------
    # Supabase
    # ------------------------------------------------------------------
    SUPABASE_URL: str
    SUPABASE_ANON_KEY: str
    # Server-side only — NEVER send to browser or include in API responses
    SUPABASE_SERVICE_ROLE_KEY: str
    # postgresql+asyncpg://user:password@host:port/database
    DATABASE_URL: str

    # ------------------------------------------------------------------
    # AI Services
    # ------------------------------------------------------------------
    # faster-whisper model size: tiny | base | small | medium | large-v3
    WHISPER_MODEL: str = "base"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3"

    # ------------------------------------------------------------------
    # Piper TTS
    # ------------------------------------------------------------------
    PIPER_EXECUTABLE: str = "./piper/piper"
    PIPER_VOICE_MODEL: str = "./piper/voices/en_US-lessac-medium.onnx"

    # ------------------------------------------------------------------
    # Audio Upload
    # ------------------------------------------------------------------
    MAX_AUDIO_SIZE_MB: int = 25
    ALLOWED_AUDIO_MIME: list[str] = [
        "audio/wav",
        "audio/mpeg",
        "audio/webm",
        "audio/ogg",
    ]

    # ------------------------------------------------------------------
    # Application
    # ------------------------------------------------------------------
    FRONTEND_ORIGIN: str = "http://localhost:5173"
    MAX_FOLLOWUP_EXCHANGES: int = 3
    DUPLICATE_TIME_WINDOW_MINUTES: int = 60
    DUPLICATE_SIMILARITY_THRESHOLD: float = 0.65

    # pydantic-settings 2.2.1 reads list[str] from the environment as a
    # JSON array (e.g. '["audio/wav","audio/mpeg"]').  To also accept the
    # friendlier comma-separated format used in .env files, the validator
    # below normalises both representations.
    @field_validator("ALLOWED_AUDIO_MIME", mode="before")
    @classmethod
    def _parse_mime_list(cls, v: Any) -> Any:
        if isinstance(v, str):
            v = v.strip()
            # Strip surrounding brackets so "audio/wav, audio/mpeg" and
            # "[audio/wav, audio/mpeg]" are both accepted.
            if v.startswith("[") and v.endswith("]"):
                v = v[1:-1]
            return [item.strip().strip('"').strip("'") for item in v.split(",") if item.strip()]
        return v

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance. Use as a FastAPI dependency."""
    return Settings()


# Module-level singleton for direct imports
settings = get_settings()
