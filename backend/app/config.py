"""Application configuration loaded from environment variables."""
from __future__ import annotations

from functools import lru_cache
from typing import List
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

    enable_scheduler: bool = True
    # Nightly collection settings (replaces old 30-min interval)
    daily_collection_time: str = "22:00"   # HH:MM in default_timezone (10 PM IST)
    nightly_items_per_source: int = 12     # articles pulled per RSS/API source
    nightly_max_articles: int = 100        # hard cap on new articles per night
    # Legacy – kept for backward compat but no longer used by scheduler
    collection_interval_minutes: int = 30
    default_timezone: str = "Asia/Kolkata"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()
