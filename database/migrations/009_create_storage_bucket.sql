-- =============================================================================
-- Migration 009: Supabase Storage bucket for audio files
-- =============================================================================
-- Run this in the Supabase SQL Editor AFTER the main schema migrations.
--
-- Creates a private 'audio' storage bucket and RLS policies that:
--   - Allow the service-role backend to upload and download files
--   - Allow authenticated users to download files via signed URLs
--   - Deny all public (unauthenticated) access
--
-- IMPORTANT: The service-role client used by the FastAPI backend bypasses
-- storage RLS automatically. These policies govern the anon/user key only.
-- =============================================================================

-- Create the private audio bucket (idempotent)
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
    'audio',
    'audio',
    FALSE,                           -- private: not publicly accessible
    26214400,                        -- 25 MB in bytes (25 * 1024 * 1024)
    ARRAY[
        'audio/wav',
        'audio/mpeg',
        'audio/webm',
        'audio/ogg',
        'audio/mp4'
    ]
)
ON CONFLICT (id) DO UPDATE SET
    file_size_limit     = EXCLUDED.file_size_limit,
    allowed_mime_types  = EXCLUDED.allowed_mime_types;

-- ---------------------------------------------------------------------------
-- Storage RLS Policies
-- ---------------------------------------------------------------------------

-- Allow authenticated users to read (download via signed URL)
CREATE POLICY IF NOT EXISTS audio_read_authenticated
    ON storage.objects
    FOR SELECT
    USING (
        bucket_id = 'audio'
        AND auth.role() = 'authenticated'
    );

-- Allow authenticated users to upload (the backend validates format/size first)
-- In practice the backend service-role key is used for uploads — this policy
-- allows future direct uploads if needed.
CREATE POLICY IF NOT EXISTS audio_insert_authenticated
    ON storage.objects
    FOR INSERT
    WITH CHECK (
        bucket_id = 'audio'
        AND auth.role() = 'authenticated'
    );

-- Deny all public (unauthenticated) access to audio files
-- (No policy needed — RLS blocks by default without a matching policy)
