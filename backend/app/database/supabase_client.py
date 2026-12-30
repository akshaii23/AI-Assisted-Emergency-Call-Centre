"""
Supabase service-role client — SERVER SIDE ONLY.

⚠️  SECURITY WARNING ⚠️
This module uses the SUPABASE_SERVICE_ROLE_KEY which bypasses all Row Level
Security policies. It MUST:
  - Never be imported from any file in frontend/
  - Never be referenced in any API response serialiser
  - Never appear in logs at INFO level or below
  - Never be committed to version control

The service-role client is used for:
  - Audio file storage (upload / download signed URLs)
  - Writing incidents, transcripts, and ai_analyses (bypasses RLS INSERT block)
  - Writing incident_actions audit rows
  - Admin operations (creating users, updating roles)

All client requests that come from the browser use the anon key via the
Supabase JS SDK and are subject to all RLS policies.
"""
from __future__ import annotations

from supabase import Client, create_client

from app.utils.logging_config import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Lazily initialised singleton
# Set by init_supabase() called from main.py lifespan.
# ---------------------------------------------------------------------------
_supabase_client: Client | None = None


def init_supabase(supabase_url: str, service_role_key: str) -> None:
    """
    Initialise the Supabase service-role client.
    Call once at application startup from main.py lifespan.
    The service_role_key is NEVER logged.
    """
    global _supabase_client
    _supabase_client = create_client(supabase_url, service_role_key)
    logger.info("supabase_client_initialised", url=supabase_url)


def get_supabase() -> Client:
    """
    Return the initialised Supabase service-role client.
    Raises RuntimeError if init_supabase() has not been called.
    """
    if _supabase_client is None:
        raise RuntimeError(
            "Supabase client not initialised. "
            "Call init_supabase() before handling requests."
        )
    return _supabase_client
