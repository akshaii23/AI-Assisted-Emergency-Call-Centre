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
