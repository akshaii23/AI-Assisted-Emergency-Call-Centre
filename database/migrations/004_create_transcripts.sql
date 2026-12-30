-- =============================================================================
-- Migration 004: Create transcripts table
-- =============================================================================
-- Stores the verbatim speech-to-text output from faster-whisper.
-- The original transcript is NEVER modified after creation — corrections
-- made by operators are stored in the incidents table and incident_actions.
--
-- One transcript per incident (the initial Whisper output).
-- If reprocessing is needed, a new transcript row is inserted rather than
-- overwriting the original, preserving the full audit trail.
-- =============================================================================

-- ---------------------------------------------------------------------------
-- Table
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.transcripts (
    id              UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    incident_id     UUID        NOT NULL REFERENCES public.incidents(id) ON DELETE CASCADE,
    transcript_text TEXT        NOT NULL DEFAULT '',  -- empty string if Whisper returned nothing
    speech_model    TEXT,                             -- e.g. 'faster-whisper/base'
    language        TEXT,                             -- ISO 639-1 code detected by Whisper (e.g. 'en')
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE  public.transcripts                 IS 'Verbatim Whisper speech-to-text output. Never modified after creation.';
COMMENT ON COLUMN public.transcripts.transcript_text IS 'Raw Whisper output — preserved exactly as returned by the model.';
COMMENT ON COLUMN public.transcripts.speech_model    IS 'Model identifier, e.g. faster-whisper/base or faster-whisper/small.';
COMMENT ON COLUMN public.transcripts.language        IS 'Language code detected by Whisper. NULL if detection failed.';

-- ---------------------------------------------------------------------------
-- Row Level Security
-- ---------------------------------------------------------------------------
ALTER TABLE public.transcripts ENABLE ROW LEVEL SECURITY;

-- All authenticated users can read transcripts
CREATE POLICY transcripts_select_auth
    ON public.transcripts
    FOR SELECT
    USING (auth.role() = 'authenticated');

-- Only the backend service-role client may INSERT transcripts
-- (no INSERT policy for anon/authenticated role)
