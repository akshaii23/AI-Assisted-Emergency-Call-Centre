-- =============================================================================
-- Migration 003: Create incidents table
-- =============================================================================
-- The incidents table is the central record for each emergency report.
-- It links to call_sessions (source), profiles (assigned operator), and
-- itself (possible_duplicate_of — self-referential).
--
-- incident_type values:
--   road_accident | medical_emergency | fire | natural_disaster |
--   crime_security | other_unknown
--
-- priority_suggestion values (AI-generated labels — demonstration only):
--   critical_review | urgent_review | routine_review | uncertain_incomplete
--
-- status values:
--   new | reviewing | verified | resolved | closed
-- =============================================================================

-- ---------------------------------------------------------------------------
-- updated_at trigger function (shared across tables)
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$;

-- ---------------------------------------------------------------------------
-- Table
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.incidents (
    id                   UUID        PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Source call session (1:1 — one incident per call session)
    call_session_id      UUID        REFERENCES public.call_sessions(id) ON DELETE SET NULL,

    -- Caller details (null if not stated — NEVER invent values)
    caller_name          TEXT,
    caller_phone         TEXT,

    -- Incident classification
    incident_type        TEXT        CHECK (incident_type IN (
                                         'road_accident', 'medical_emergency', 'fire',
                                         'natural_disaster', 'crime_security', 'other_unknown'
                                     )),

    -- Location
    location_text        TEXT,                        -- free-text description from AI
    latitude             DOUBLE PRECISION,            -- set only after operator verification
    longitude            DOUBLE PRECISION,            -- set only after operator verification
    coordinates_verified BOOLEAN     NOT NULL DEFAULT FALSE,

    -- Narrative
    description          TEXT,
    people_involved      TEXT,

    -- AI priority suggestion (demonstration labels — NOT official classifications)
    priority_suggestion  TEXT        CHECK (priority_suggestion IN (
                                         'critical_review', 'urgent_review',
                                         'routine_review', 'uncertain_incomplete'
                                     )),

    -- Workflow status
    status               TEXT        NOT NULL DEFAULT 'new'
                                     CHECK (status IN (
                                         'new', 'reviewing', 'verified', 'resolved', 'closed'
                                     )),

    -- Human review flag — set when AI detects possible threat to life
    -- or when processing is incomplete
    needs_human_review   BOOLEAN     NOT NULL DEFAULT FALSE,

    -- Assignment
    assigned_to          UUID        REFERENCES public.profiles(id) ON DELETE SET NULL,

    -- Duplicate detection (self-referential — newer incident points to older)
    possible_duplicate_of UUID       REFERENCES public.incidents(id) ON DELETE SET NULL,

    -- Timestamps (all UTC)
    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at           TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE  public.incidents                       IS 'Central emergency incident record. One row per processed call session.';
COMMENT ON COLUMN public.incidents.caller_name           IS 'NULL if caller did not provide their name. NEVER invent this value.';
COMMENT ON COLUMN public.incidents.caller_phone          IS 'NULL if caller did not provide a phone number. NEVER invent this value.';
COMMENT ON COLUMN public.incidents.coordinates_verified  IS 'TRUE only after an operator explicitly confirms lat/lon coordinates.';
COMMENT ON COLUMN public.incidents.priority_suggestion   IS 'AI suggestion only — demonstration labels. Never triggers automatic dispatch.';
COMMENT ON COLUMN public.incidents.needs_human_review    IS 'TRUE when AI detects threat to life, missing critical info, or processing errors.';
COMMENT ON COLUMN public.incidents.possible_duplicate_of IS 'Set by duplicate_service when similarity score >= threshold. Neither incident is deleted.';

-- ---------------------------------------------------------------------------
-- updated_at trigger
-- ---------------------------------------------------------------------------
DROP TRIGGER IF EXISTS incidents_set_updated_at ON public.incidents;

CREATE TRIGGER incidents_set_updated_at
    BEFORE UPDATE ON public.incidents
    FOR EACH ROW
    EXECUTE FUNCTION public.set_updated_at();

-- ---------------------------------------------------------------------------
-- Row Level Security
-- ---------------------------------------------------------------------------
ALTER TABLE public.incidents ENABLE ROW LEVEL SECURITY;

-- All authenticated users (operators + admins) can read incidents
CREATE POLICY incidents_select_auth
    ON public.incidents
    FOR SELECT
    USING (auth.role() = 'authenticated');

-- Only the backend service-role client may INSERT incidents
-- (enforced by not creating an INSERT policy for anon/authenticated)

-- Authenticated operators/admins may update incidents (status, fields, assignment)
-- Fine-grained field protection is enforced at the API layer (IncidentPatch schema)
CREATE POLICY incidents_update_auth
    ON public.incidents
    FOR UPDATE
    USING (auth.role() = 'authenticated');
