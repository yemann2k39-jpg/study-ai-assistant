from supabase import create_client, Client
from app.core.config import get_settings

settings = get_settings()

# Standard client (respects RLS - used for user-specific actions)
supabase: Client = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)

# Admin client (bypasses RLS - used for backend processing)
supabase_admin: Client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_KEY)