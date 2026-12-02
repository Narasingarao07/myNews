"""Application configuration loaded from environment variables."""
from __future__ import annotations

from functools import lru_cache
from typing import List
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "MyNews"
    environment: str = "development"
    debug: bool = True
    secret_key: str = "mynews-dev-secret-change-in-production-9f8a7b6c5d4e3f2a"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 14

    database_url: str = "sqlite:///./mynews.db"

    @field_validator("database_url", mode="before")
    @classmethod
    def _normalize_database_url(cls, value: str) -> str:
        """Ensure PostgreSQL URLs use the installed psycopg (v3) SQLAlchemy driver."""
        if not isinstance(value, str):
            return value
        url = value.strip()
        if url.startswith("postgres://"):
            return "postgresql+psycopg://" + url[len("postgres://"):]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg://" + url[len("postgresql://"):]
        if url.startswith("postgresql+psycopg2://"):
            return "postgresql+psycopg://" + url[len("postgresql+psycopg2://"):]
        return url

    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"
    use_celery: bool = False

    llm_provider: str = "auto"  # gemini | openai | auto
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3-flash-preview"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    resend_api_key: str = ""
    email_from: str = "MyNews <onboarding@resend.dev>"
    frontend_url: str = "http://localhost:5173"

    # Scheduler – disabled in production (cron-job.org calls /api/cron/* instead)
    enable_scheduler: bool = True          # set False in prod via ENABLE_SCHEDULER=false
    daily_collection_time: str = "22:00"   # used only when APScheduler is enabled (local dev)
    nightly_items_per_source: int = 12
    nightly_max_articles: int = 100
    collection_interval_minutes: int = 30  # legacy, unused
    default_timezone: str = "Asia/Kolkata"

    # cron-job.org security – set a long random string in .env / Render dashboard
    cron_secret: str = ""
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        origins = [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]
        frontend = self.frontend_url.strip().rstrip("/")
        if frontend and frontend not in origins:
            origins.append(frontend)
        return origins

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()
