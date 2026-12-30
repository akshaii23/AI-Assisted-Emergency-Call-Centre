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
