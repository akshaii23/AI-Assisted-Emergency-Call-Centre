-- =============================================================================
-- Migration 002: Create call_sessions table
-- =============================================================================
-- A call_session represents one end-to-end caller interaction.
-- It is created when the caller hits POST /api/test-calls and updated
-- as processing moves through each stage.
--
-- processing_status values:
--   pending      → session created, no audio yet
--   transcribing → audio uploaded, Whisper running
--   analysing    → transcript complete, Ollama running
--   completed    → full pipeline succeeded
--   failed       → Whisper failed; incident created but transcript is empty
--   partial      → Ollama returned malformed JSON; incident created with
--                  needs_human_review=true and best-effort fields
--   pending_ai   → Ollama unavailable; transcript stored, no analysis yet
-- =============================================================================

-- ---------------------------------------------------------------------------
-- Table
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.call_sessions (
    id                 UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    started_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ended_at           TIMESTAMPTZ,
    audio_path         TEXT,                          -- Supabase Storage path
    consent            BOOLEAN     NOT NULL DEFAULT FALSE,
    processing_status  TEXT        NOT NULL DEFAULT 'pending'
                                   CHECK (processing_status IN (
                                       'pending', 'transcribing', 'analysing',
                                       'completed', 'failed', 'partial', 'pending_ai'
                                   )),
    language           TEXT                           -- detected by Whisper (e.g. 'en')
);

COMMENT ON TABLE  public.call_sessions                    IS 'One row per simulated caller submission.';
COMMENT ON COLUMN public.call_sessions.audio_path         IS 'Supabase Storage object path: sessions/{session_id}/{filename}';
COMMENT ON COLUMN public.call_sessions.processing_status  IS 'Tracks pipeline progress: pending → transcribing → analysing → completed | failed | partial | pending_ai';
COMMENT ON COLUMN public.call_sessions.consent            IS 'Caller consent flag — must be true before audio is stored.';

-- ---------------------------------------------------------------------------
-- Row Level Security
-- ---------------------------------------------------------------------------
-- call_sessions rows are written exclusively by the backend service-role client.
-- Authenticated operators/admins can read sessions (needed to review incidents).
-- The caller interface does NOT require authentication (simulated public caller).
-- Backend service-role bypasses all RLS policies.

ALTER TABLE public.call_sessions ENABLE ROW LEVEL SECURITY;

CREATE POLICY call_sessions_select_auth
    ON public.call_sessions
    FOR SELECT
    USING (auth.role() = 'authenticated');
