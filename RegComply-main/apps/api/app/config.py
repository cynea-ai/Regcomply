from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://regcomply:localdev@localhost:5432/regcomply"
    ANTHROPIC_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    JWT_SECRET: str = "change-this-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRY_HOURS: int = 24
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    CORS_ORIGINS: str = "http://localhost:3000"

    # Monitoring
    SENTRY_DSN: str = ""
    ENVIRONMENT: str = "development"

    # Supabase
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_JWT_SECRET: str = ""

    model_config = {"env_file": ".env", "extra": "ignore"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
