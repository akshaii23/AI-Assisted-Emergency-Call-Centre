"""
Shared pytest configuration.

Sets the minimum required environment variables before any module that
imports app.core.config is loaded, so tests that don't need a real database
or Supabase connection can still import app modules without crashing.
"""
import os

# These values are intentionally fake — no real services are contacted in
# the unit test suite.
os.environ.setdefault("SUPABASE_URL", "https://test.supabase.co")
os.environ.setdefault("SUPABASE_ANON_KEY", "test-anon-key")
os.environ.setdefault("SUPABASE_SERVICE_ROLE_KEY", "test-service-role-key")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://user:password@localhost:5432/testdb")
