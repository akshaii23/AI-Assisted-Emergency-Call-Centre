-- =============================================================================
-- Migration 005: Create ai_analyses table
-- =============================================================================
-- Stores the structured JSON output produced by Ollama for each incident.
-- Like transcripts, AI analyses are NEVER overwritten — operator corrections
-- go into the incidents table and incident_actions audit log.
--
-- The extracted_json column stores the complete raw extraction result for
-- auditability. Individual fields are also stored as dedicated columns for
-- efficient querying without JSON parsing.
-- =============================================================================

-- ---------------------------------------------------------------------------
-- Table
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.ai_analyses (
    id                   UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    incident_id          UUID        NOT NULL REFERENCES public.incidents(id) ON DELETE CASCADE,

    -- Model metadata
    model_name           TEXT,                        -- e.g. 'llama3', 'llama3:8b'

    -- Extracted narrative fields
    summary              TEXT,                        -- AI-generated concise summary
    extracted_json       JSONB,                       -- complete raw extraction for audit

    -- Classification suggestions (demonstration labels only)
    category_suggestion  TEXT        CHECK (category_suggestion IN (
                                         'road_accident', 'medical_emergency', 'fire',
                                         'natural_disaster', 'crime_security', 'other_unknown',
                                         NULL
                                     )),
    priority_suggestion  TEXT        CHECK (priority_suggestion IN (
                                         'critical_review', 'urgent_review',
                                         'routine_review', 'uncertain_incomplete',
                                         NULL
                                     )),

    -- Human review flag — true when AI detects missing critical info or
    -- possible threat to life, or when JSON parsing failed (partial analysis)
    needs_human_review   BOOLEAN     NOT NULL DEFAULT FALSE,

    -- Arrays of identified gaps and uncertainties
    missing_information  TEXT[]      NOT NULL DEFAULT '{}',
    uncertainties        TEXT[]      NOT NULL DEFAULT '{}',

    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE  public.ai_analyses                     IS 'Structured Ollama analysis output. Never modified after creation — corrections go in incidents/incident_actions.';
COMMENT ON COLUMN public.ai_analyses.extracted_json      IS 'Complete raw JSON returned by Ollama, preserved for audit. Individual fields are also stored in dedicated columns.';
COMMENT ON COLUMN public.ai_analyses.category_suggestion IS 'AI-suggested incident category. Operator must verify — never auto-applied.';
COMMENT ON COLUMN public.ai_analyses.priority_suggestion IS 'AI-suggested priority label (demonstration only). Operator must confirm — never triggers dispatch.';
COMMENT ON COLUMN public.ai_analyses.missing_information IS 'Fields the AI identified as absent from the caller transcript.';
COMMENT ON COLUMN public.ai_analyses.uncertainties       IS 'Conflicting or unclear information identified in the transcript.';

-- ---------------------------------------------------------------------------
-- Row Level Security
-- ---------------------------------------------------------------------------
ALTER TABLE public.ai_analyses ENABLE ROW LEVEL SECURITY;

-- All authenticated users can read AI analyses
CREATE POLICY ai_analyses_select_auth
    ON public.ai_analyses
    FOR SELECT
    USING (auth.role() = 'authenticated');

-- Only the backend service-role client may INSERT ai_analyses
-- (no INSERT policy for anon/authenticated role)
