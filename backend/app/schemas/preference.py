"""User preferences and onboarding schemas."""
from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, Field


class NotificationSettingsSchema(BaseModel):
    notification_email: str = ""
    email_verified: bool = False
    daily_digest_enabled: bool = True
    digest_time: str = Field(default="08:00", pattern="^([01]\\d|2[0-3]):[0-5]\\d$")
    timezone: str = "Asia/Kolkata"
    breaking_alerts_enabled: bool = True
    preferred_categories: List[str] = Field(default_factory=lambda: ["ai-news", "ai-tools", "agentic-ai", "product-management"])
    max_articles: int = Field(default=8, ge=3, le=15)
    frequency: str = Field(default="daily", pattern="^(daily|weekdays|weekly)$")
    unsubscribed: bool = False


class PreferenceOut(BaseModel):
    role: str
    experience_level: str
    career_interests: List[str]
    selected_categories: List[str]
    interests: List[str]
    followed_companies: List[str]
    followed_tools: List[str]
    custom_keywords: List[str]
    excluded_topics: List[str]
    notification_settings: NotificationSettingsSchema
    onboarding_completed: bool = False


class PreferenceUpdate(BaseModel):
    role: Optional[str] = Field(default=None, max_length=150)
    experience_level: Optional[str] = Field(default=None, max_length=60)
    career_interests: Optional[List[str]] = None
    selected_categories: Optional[List[str]] = None
    interests: Optional[List[str]] = None
    followed_companies: Optional[List[str]] = None
    followed_tools: Optional[List[str]] = None
    custom_keywords: Optional[List[str]] = None
    excluded_topics: Optional[List[str]] = None
    notification_settings: Optional[NotificationSettingsSchema] = None
    complete_onboarding: Optional[bool] = None
