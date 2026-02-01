import os
from supabase import create_client, Client

def get_supabase_client() -> Client:
    """Initializes and returns a Supabase client for anon key."""
    url = os.environ.get("SUPABASE_URL")
    anon_key = os.environ.get("SUPABASE_ANON_KEY")
    if not url or not anon_key:
        raise ValueError("SUPABASE_URL and SUPABASE_ANON_KEY must be set in environment.")
    return create_client(url, anon_key)

def get_supabase_admin_client() -> Client:
    """Initializes and returns a Supabase client for service role key (admin access)."""
    url = os.environ.get("SUPABASE_URL")
    service_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not service_key:
        raise ValueError("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set in environment.")
    return create_client(url, service_key)

def get_supabase_admin_client() -> Client:
    """Initializes and returns a Supabase client for service role key (admin access)."""
    url = os.environ.get("SUPABASE_URL")
    service_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not service_key:
        raise ValueError("SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set in environment.")
    return create_client(url, service_key)
