from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List, Optional

class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    Reads from a .env file in the project root.
    """
    SUPABASE_URL: Optional[str] = None
    SUPABASE_ANON_KEY: Optional[str] = None
    SUPABASE_SERVICE_ROLE_KEY: Optional[str] = None # For admin-level operations, use with caution
    JWT_SECRET: Optional[str] = None
    ALGORITHM: str = "HS256" # Default algorithm
    CORS_ORIGINS: List[str] = ["http://localhost:3000"] # Default for local frontend dev

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra='ignore')

settings = Settings()
