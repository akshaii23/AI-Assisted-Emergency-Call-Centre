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
