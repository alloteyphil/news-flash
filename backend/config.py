"""Application configuration loaded from environment variables.

Uses ``pydantic-settings`` so values are validated and typed centrally.
Importing :data:`settings` anywhere in the backend gives the same shared
instance, which keeps env access in one place and avoids scattered
``os.getenv`` calls.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Strongly-typed runtime settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    database_url: str = Field(
        default="postgresql+psycopg2://postgres:postgres@localhost:5432/news_flash",
        description="SQLAlchemy database connection string.",
    )
    anthropic_api_key: str = Field(
        default="",
        description="Anthropic API key. Required in Phase 2 (summariser).",
    )
    log_level: str = Field(
        default="INFO",
        description="Backend logging level (DEBUG | INFO | WARNING | ERROR).",
    )
    cors_origins: str = Field(
        default="http://localhost:5173",
        description="Comma-separated CORS origins allowed to call the API.",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        """Return CORS origins as a list of trimmed strings."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached settings instance.

    Cached so repeated imports do not re-parse the environment.
    """
    return Settings()


settings = get_settings()
