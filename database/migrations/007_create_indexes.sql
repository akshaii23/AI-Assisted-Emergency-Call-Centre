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
