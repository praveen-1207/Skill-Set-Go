"""
Supabase client factory.

Two clients are exposed:
- `get_anon_client()` — safe for auth flows (signup/login), respects RLS.
- `get_service_client()` — service-role key, bypasses RLS. Use ONLY for
  trusted server-side operations (e.g. background jobs). Never derive
  student-facing responses from this client without re-checking ownership.

For per-request, user-scoped operations (profile reads/writes etc.), we
attach the caller's JWT to a fresh client so RLS applies as that user.
"""

from functools import lru_cache
from supabase import create_client, Client

from app.config import get_settings

settings = get_settings()


@lru_cache
def get_anon_client() -> Client:
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)


@lru_cache
def get_service_client() -> Client:
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)


def get_user_scoped_client(access_token: str) -> Client:
    """Returns a client that acts as the authenticated user (RLS applies)."""
    client = create_client(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)
    client.postgrest.auth(access_token)
    return client
