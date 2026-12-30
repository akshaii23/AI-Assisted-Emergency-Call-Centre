-- =============================================================================
-- CallDesk AI — Complete Database Schema
-- =============================================================================
-- This file is the consolidated reference schema for the entire database.
-- It is generated from the individual migration files in database/migrations/.
--
-- HOW TO USE:
--   Option A (Supabase SQL Editor):
--     Paste this entire file into the Supabase SQL Editor and run it.
--
--   Option B (psql):
--     psql $DATABASE_URL -f database/schema.sql
--
--   Option C (migration files, recommended for production):
--     Run each file in database/migrations/ in numbered order:
--     001_create_profiles.sql
--     002_create_call_sessions.sql
--     003_create_incidents.sql
--     004_create_transcripts.sql
--     005_create_ai_analyses.sql
--     006_create_incident_actions.sql
--     007_create_indexes.sql
--     008_create_rls_policies.sql
--
-- IMPORTANT:
--   - All migrations are idempotent (use IF NOT EXISTS / OR REPLACE).
--   - Run against a fresh Supabase project before starting the backend.
--   - The service-role key bypasses RLS — keep it server-side only.
-- =============================================================================

-- ============================================================
-- BEGIN: 001_create_profiles.sql
-- ============================================================

-- =============================================================================
-- Migration 001: Create profiles table
-- =============================================================================
-- The profiles table extends Supabase auth.users with application-level
-- fields: display name, email copy, and role (operator | administrator).
--
-- A trigger auto-creates a profiles row whenever a new user is added to
-- auth.users, so every authenticated user always has a profile row.
--
-- Run this migration in the Supabase SQL Editor or via the CLI.
-- =============================================================================

-- ---------------------------------------------------------------------------
-- Table
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.profiles (
    id          UUID        PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    full_name   TEXT,
    email       TEXT        UNIQUE NOT NULL,
    role        TEXT        NOT NULL DEFAULT 'operator'
                            CHECK (role IN ('operator', 'administrator')),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE  public.profiles           IS 'Application user profiles linked to Supabase auth.users.';
COMMENT ON COLUMN public.profiles.id        IS 'Matches auth.users.id — one profile per auth user.';
COMMENT ON COLUMN public.profiles.role      IS 'operator | administrator — controls dashboard access and RLS.';

-- ---------------------------------------------------------------------------
-- Auto-create profile on new auth user
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.handle_new_user()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER                 -- runs with elevated privileges to INSERT into profiles
SET search_path = public
AS $$
BEGIN
    INSERT INTO public.profiles (id, email, full_name, role)
    VALUES (
        NEW.id,
        NEW.email,
        COALESCE(NEW.raw_user_meta_data->>'full_name', NEW.email),
        COALESCE(NEW.raw_user_meta_data->>'role', 'operator')
    )
    ON CONFLICT (id) DO NOTHING;  -- idempotent: ignore if profile already exists
    RETURN NEW;
END;
$$;

-- Drop existing trigger before recreating (safe re-run)
DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;

CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW
    EXECUTE FUNCTION public.handle_new_user();

-- ---------------------------------------------------------------------------
-- Row Level Security
-- ---------------------------------------------------------------------------
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;

-- Users can read their own profile row
CREATE POLICY profiles_select_own
    ON public.profiles
    FOR SELECT
    USING (auth.uid() = id);

-- Administrators can read all profile rows
CREATE POLICY profiles_select_admin
    ON public.profiles
    FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM public.profiles
            WHERE id = auth.uid() AND role = 'administrator'
        )
    );

-- Administrators can update any profile (e.g. change roles)
CREATE POLICY profiles_update_admin
    ON public.profiles
    FOR UPDATE
    USING (
        EXISTS (
            SELECT 1 FROM public.profiles
            WHERE id = auth.uid() AND role = 'administrator'
        )
    );

-- Users can update their own full_name (but not role — enforced at API layer)
CREATE POLICY profiles_update_own
    ON public.profiles
    FOR UPDATE
    USING (auth.uid() = id)
    WITH CHECK (auth.uid() = id);

-- INSERT is handled exclusively by the handle_new_user trigger (SECURITY DEFINER)
-- and the backend service-role client. No direct INSERT from anon/user key.

-- ============================================================
-- BEGIN: 002_create_call_sessions.sql
-- ============================================================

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

-- ============================================================
-- BEGIN: 003_create_incidents.sql
-- ============================================================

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

-- ============================================================
-- BEGIN: 004_create_transcripts.sql
-- ============================================================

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

-- ============================================================
-- BEGIN: 005_create_ai_analyses.sql
-- ============================================================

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

-- ============================================================
-- BEGIN: 006_create_incident_actions.sql
-- ============================================================

-- =============================================================================
-- Migration 006: Create incident_actions table
-- =============================================================================
-- Append-only audit log of every operator change made to an incident.
-- Rows are NEVER updated or deleted — this table is the system's audit trail.
--
-- action_type values:
--   status_change     → operator changed incident status
--   field_edit        → operator corrected one or more incident fields
--   note_added        → operator added a free-text note
--   assignment        → incident assigned to / reassigned to an operator
--   priority_override → operator overrode the AI priority suggestion
--   duplicate_flagged → system (duplicate_service) flagged a possible duplicate
--   coordinates_verified → operator confirmed lat/lon coordinates
-- =============================================================================

-- ---------------------------------------------------------------------------
-- Table
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.incident_actions (
    id           UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    incident_id  UUID        NOT NULL REFERENCES public.incidents(id) ON DELETE CASCADE,
    operator_id  UUID        REFERENCES public.profiles(id) ON DELETE SET NULL,
                             -- NULL allowed: system-generated actions (e.g. duplicate_flagged)
                             -- have no human operator

    -- What happened
    action_type  TEXT        NOT NULL
                             CHECK (action_type IN (
                                 'status_change', 'field_edit', 'note_added',
                                 'assignment', 'priority_override',
                                 'duplicate_flagged', 'coordinates_verified'
                             )),

    -- Free-text context (required for note_added; optional for others)
    notes        TEXT,

    -- Status transition (populated for status_change actions)
    old_status   TEXT,
    new_status   TEXT,

    -- When the action occurred (UTC)
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE  public.incident_actions             IS 'Append-only audit log. Rows are never updated or deleted.';
COMMENT ON COLUMN public.incident_actions.operator_id IS 'NULL for system-generated actions (e.g. duplicate detection). Set to auth user UUID for all operator actions.';
COMMENT ON COLUMN public.incident_actions.action_type IS 'Categorises the type of change for filtering and reporting.';
COMMENT ON COLUMN public.incident_actions.notes       IS 'Free-text context. Required for note_added; optional for other action types.';
COMMENT ON COLUMN public.incident_actions.old_status  IS 'Populated only for status_change actions.';
COMMENT ON COLUMN public.incident_actions.new_status  IS 'Populated only for status_change actions.';

-- ---------------------------------------------------------------------------
-- Row Level Security
-- ---------------------------------------------------------------------------
ALTER TABLE public.incident_actions ENABLE ROW LEVEL SECURITY;

-- All authenticated users can read the action history
CREATE POLICY actions_select_auth
    ON public.incident_actions
    FOR SELECT
    USING (auth.role() = 'authenticated');

-- Only the backend service-role client may INSERT action records.
-- Direct INSERT from the frontend is not permitted — all mutations
-- must pass through the FastAPI backend which injects the operator_id
-- from the validated JWT claims.

-- ============================================================
-- BEGIN: 007_create_indexes.sql
-- ============================================================

-- =============================================================================
-- Migration 007: Create performance indexes
-- =============================================================================
-- All nine indexes from the design document.
-- Run after all table migrations (001–006) have been applied.
--
-- Index strategy:
--   - incidents table: queried heavily by status, type, priority, and date
--   - Partial indexes for boolean columns (only index true rows — sparse)
--   - FK join columns on child tables
-- =============================================================================

-- ---------------------------------------------------------------------------
-- incidents indexes
-- ---------------------------------------------------------------------------

-- Dashboard queue sorts by priority_suggestion then created_at
CREATE INDEX IF NOT EXISTS idx_incidents_priority
    ON public.incidents (priority_suggestion);

-- Incident list filter by status
CREATE INDEX IF NOT EXISTS idx_incidents_status
    ON public.incidents (status);

-- Incident list filter by type
CREATE INDEX IF NOT EXISTS idx_incidents_incident_type
    ON public.incidents (incident_type);

-- Default sort: newest first
CREATE INDEX IF NOT EXISTS idx_incidents_created_at
    ON public.incidents (created_at DESC);

-- Partial index: only rows requiring human review (sparse — typically <20% of incidents)
CREATE INDEX IF NOT EXISTS idx_incidents_needs_review
    ON public.incidents (needs_human_review)
    WHERE needs_human_review = TRUE;

-- Partial index: only rows with a confirmed duplicate link (very sparse)
CREATE INDEX IF NOT EXISTS idx_incidents_duplicate
    ON public.incidents (possible_duplicate_of)
    WHERE possible_duplicate_of IS NOT NULL;

-- Map page filter: only verified coordinate rows
CREATE INDEX IF NOT EXISTS idx_incidents_coordinates_verified
    ON public.incidents (coordinates_verified)
    WHERE coordinates_verified = TRUE;

-- ---------------------------------------------------------------------------
-- Child table FK join indexes
-- ---------------------------------------------------------------------------

-- incident_actions → incidents join (most common: load action history for one incident)
CREATE INDEX IF NOT EXISTS idx_actions_incident_id
    ON public.incident_actions (incident_id);

-- incident_actions → profiles join (load actions by operator)
CREATE INDEX IF NOT EXISTS idx_actions_operator_id
    ON public.incident_actions (operator_id);

-- transcripts → incidents join
CREATE INDEX IF NOT EXISTS idx_transcripts_incident_id
    ON public.transcripts (incident_id);

-- ai_analyses → incidents join
CREATE INDEX IF NOT EXISTS idx_ai_analyses_incident_id
    ON public.ai_analyses (incident_id);

-- call_sessions: processing_status filter (dashboard pending queue)
CREATE INDEX IF NOT EXISTS idx_call_sessions_processing_status
    ON public.call_sessions (processing_status);

-- ============================================================
-- BEGIN: 008_create_rls_policies.sql
-- ============================================================

-- =============================================================================
-- Migration 008: RLS policy summary and service-role documentation
-- =============================================================================
-- RLS is already ENABLED on all six tables in migrations 001–006.
-- Core policies are also defined in those individual migrations.
--
-- This file serves two purposes:
--   1. Adds any supplementary policies not in the per-table migrations.
--   2. Documents the SERVICE-ROLE bypass contract clearly.
--
-- SERVICE-ROLE BYPASS CONTRACT
-- ============================================================
-- The Supabase service-role key is used ONLY by the FastAPI backend.
-- Service-role clients bypass ALL RLS policies.
--
-- This key MUST:
--   - Live in backend/.env as SUPABASE_SERVICE_ROLE_KEY
--   - Never appear in frontend source code or frontend .env files
--   - Never be returned in any API response
--   - Never be committed to version control
--
-- All INSERT, UPDATE, and DELETE operations on protected tables are
-- performed exclusively through the FastAPI backend using the service-role
-- client. The frontend Supabase JS client uses the ANON key only and
-- is subject to all RLS policies below.
-- ============================================================

-- ---------------------------------------------------------------------------
-- Verify RLS is enabled on all tables (idempotent — safe to re-run)
-- ---------------------------------------------------------------------------
ALTER TABLE public.profiles          ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.call_sessions     ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.incidents         ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.transcripts       ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ai_analyses       ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.incident_actions  ENABLE ROW LEVEL SECURITY;

-- ---------------------------------------------------------------------------
-- profiles — supplementary policies
-- (Core SELECT policies defined in 001_create_profiles.sql)
-- ---------------------------------------------------------------------------

-- Administrators can INSERT new profiles (e.g. admin creates operator account)
CREATE POLICY IF NOT EXISTS profiles_insert_admin
    ON public.profiles
    FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.profiles
            WHERE id = auth.uid() AND role = 'administrator'
        )
    );

-- ---------------------------------------------------------------------------
-- incidents — supplementary DELETE policy
-- Only administrators may delete incidents (soft-close is preferred)
-- ---------------------------------------------------------------------------
CREATE POLICY IF NOT EXISTS incidents_delete_admin
    ON public.incidents
    FOR DELETE
    USING (
        EXISTS (
            SELECT 1 FROM public.profiles
            WHERE id = auth.uid() AND role = 'administrator'
        )
    );

-- ---------------------------------------------------------------------------
-- Policy inventory (for documentation / verification)
-- ---------------------------------------------------------------------------
-- profiles:
--   profiles_select_own        → user reads own row
--   profiles_select_admin      → admin reads all rows
--   profiles_update_own        → user updates own full_name
--   profiles_update_admin      → admin updates any row (e.g. role change)
--   profiles_insert_admin      → admin inserts new profile [added here]
--
-- call_sessions:
--   call_sessions_select_auth  → authenticated users read sessions
--
-- incidents:
--   incidents_select_auth      → authenticated users read incidents
--   incidents_update_auth      → authenticated users update incidents
--   incidents_delete_admin     → admin deletes incidents [added here]
--
-- transcripts:
--   transcripts_select_auth    → authenticated users read transcripts
--
-- ai_analyses:
--   ai_analyses_select_auth    → authenticated users read AI analyses
--
-- incident_actions:
--   actions_select_auth        → authenticated users read action history
--
-- All INSERT/UPDATE on transcripts, ai_analyses, incident_actions:
--   → Service-role only (backend FastAPI). No client-facing policy.
-- ---------------------------------------------------------------------------

-- ============================================================
-- NOTE: Storage Bucket (009_create_storage_bucket.sql)
-- ============================================================
-- Run database/migrations/009_create_storage_bucket.sql
-- separately in the Supabase SQL Editor to create the
-- 'audio' private storage bucket and its RLS policies.
-- This migration uses storage.buckets and storage.objects
-- which are Supabase-managed system tables.
-- ============================================================
