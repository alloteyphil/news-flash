"""Application configuration loaded from environment variables.

Uses ``pydantic-settings`` so values are validated and typed centrally.
Importing :data:`settings` anywhere in the backend gives the same shared
instance, which keeps env access in one place and avoids scattered
``os.getenv`` calls.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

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
    embedding_model_name: str = Field(
        default="all-MiniLM-L6-v2",
        description="SentenceTransformers model used to embed article text.",
    )
    clustering_similarity_threshold: float = Field(
        default=0.6,
        ge=0.0,
        le=1.0,
        description="Cosine similarity threshold used by greedy clustering.",
    )
    digest_min_cluster_size: int = Field(
        default=2,
        ge=1,
        description="Minimum cluster size required to emit a digest item.",
    )
    digest_article_limit: int = Field(
        default=200,
        ge=1,
        le=1000,
        description="Maximum number of recent articles considered per digest run.",
    )
    summariser_mode: Literal["mock", "anthropic"] = Field(
        default="mock",
        description="Summariser provider mode for digest generation.",
    )
    anthropic_model: str = Field(
        default="claude-haiku-4-5",
        description="Anthropic model used when summariser mode is anthropic.",
    )
    scheduler_enabled: bool = Field(
        default=False,
        description="Enable daily in-process digest generation scheduler.",
    )
    scheduler_timezone: str = Field(
        default="UTC",
        description="IANA timezone name used by APScheduler cron trigger.",
    )
    scheduler_hour: int = Field(
        default=7,
        ge=0,
        le=23,
        description="Hour-of-day for daily digest generation (24h clock).",
    )
    scheduler_minute: int = Field(
        default=0,
        ge=0,
        le=59,
        description="Minute-of-hour for daily digest generation.",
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
