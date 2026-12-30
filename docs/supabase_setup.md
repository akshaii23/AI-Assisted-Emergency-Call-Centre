# Supabase Project Setup Checklist

Complete these steps in order after creating a new Supabase project.

## 1. Run Database Migrations

In the Supabase Dashboard → SQL Editor, run the full schema:

**Option A — Single file:**
Paste the entire contents of `database/schema.sql` and click Run.

**Option B — Individual migrations (recommended):**
Run each file in `database/migrations/` in numbered order:
1. `001_create_profiles.sql`
2. `002_create_call_sessions.sql`
3. `003_create_incidents.sql`
4. `004_create_transcripts.sql`
5. `005_create_ai_analyses.sql`
6. `006_create_incident_actions.sql`
7. `007_create_indexes.sql`
8. `008_create_rls_policies.sql`
9. `009_create_storage_bucket.sql`

## 2. Verify Tables

In Supabase Dashboard → Table Editor, confirm these tables exist:
- [ ] profiles
- [ ] call_sessions
- [ ] incidents
- [ ] transcripts
- [ ] ai_analyses
- [ ] incident_actions

## 3. Verify Storage Bucket

In Supabase Dashboard → Storage, confirm:
- [ ] Bucket named `audio` exists
- [ ] Bucket is set to **Private** (not public)

## 4. Configure Environment Variables

Copy `backend/.env.example` to `backend/.env` and fill in:
- `SUPABASE_URL` — from Project Settings → API → Project URL
- `SUPABASE_ANON_KEY` — from Project Settings → API → anon public
- `SUPABASE_SERVICE_ROLE_KEY` — from Project Settings → API → service_role (**keep secret**)
- `DATABASE_URL` — from Project Settings → Database → Connection string (URI), change to `postgresql+asyncpg://`

Copy `frontend/.env.example` to `frontend/.env` and fill in:
- `VITE_SUPABASE_URL` — same Project URL
- `VITE_SUPABASE_ANON_KEY` — same anon public key
- `VITE_API_URL=http://localhost:8000`

## 5. Create First Administrator Account

In Supabase Dashboard → Authentication → Users → Add user:
- Email: your admin email
- Password: strong password
- After creation, run this SQL to set the administrator role:

```sql
UPDATE public.profiles
SET role = 'administrator'
WHERE email = 'your-admin-email@example.com';
```

## 6. Verify RLS

Confirm RLS is enabled on all tables:
```sql
SELECT tablename, rowsecurity
FROM pg_tables
WHERE schemaname = 'public';
```
All six tables should show `rowsecurity = true`.
