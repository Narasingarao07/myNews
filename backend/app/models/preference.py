"""UserPreference ORM model."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def default_notification_settings() -> Dict[str, Any]:
    return {
        "notification_email": "",
        "email_verified": False,
        "daily_digest_enabled": True,
        "digest_time": "08:00",
        "timezone": "Asia/Kolkata",
        "breaking_alerts_enabled": True,
        "preferred_categories": ["ai-news", "ai-tools", "agentic-ai", "product-management"],
        "max_articles": 8,
        "frequency": "daily",
        "unsubscribed": False,
    }


def default_interests() -> List[str]:
    return [
        "AI Tools",
        "Generative AI",
        "Agentic AI",
        "AI Development",
        "New AI Models",
        "Product Strategy",
        "Product Discovery",
        "AI-powered Product Management",
        "Product Launches",
    ]


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(150), default="Student interested in AI and Product Management", nullable=False)
    experience_level: Mapped[str] = mapped_column(String(60), default="Early Career / Student", nullable=False)
    career_interests: Mapped[List[str]] = mapped_column(JSON, default=lambda: ["AI Product Management", "AI Engineering"], nullable=False)
    selected_categories: Mapped[List[str]] = mapped_column(
        JSON,
        default=lambda: ["for-you", "ai-news", "ai-tools", "agentic-ai", "product-management"],
        nullable=False,
    )
    interests: Mapped[List[str]] = mapped_column(JSON, default=default_interests, nullable=False)
    followed_companies: Mapped[List[str]] = mapped_column(
        JSON,
        default=lambda: ["OpenAI", "Anthropic", "Google DeepMind", "Hugging Face"],
        nullable=False,
    )
    followed_tools: Mapped[List[str]] = mapped_column(
        JSON,
        default=lambda: ["Cursor", "Claude Code", "LangGraph", "ChatGPT"],
        nullable=False,
    )
    custom_keywords: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    excluded_topics: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    notification_settings: Mapped[Dict[str, Any]] = mapped_column(JSON, default=default_notification_settings, nullable=False)
    topic_weights: Mapped[Dict[str, float]] = mapped_column(JSON, default=dict, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="preference")
