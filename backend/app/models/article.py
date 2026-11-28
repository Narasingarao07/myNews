"""Article and ArticleAnalysis ORM models."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, List, Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Article(Base):
    __tablename__ = "articles"
    __table_args__ = (
        Index("ix_articles_published_status", "published_at", "processing_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    url: Mapped[str] = mapped_column(String(1000), nullable=False)
    canonical_url: Mapped[str] = mapped_column(String(1000), unique=True, index=True, nullable=False)
    source_id: Mapped[int] = mapped_column(ForeignKey("news_sources.id", ondelete="CASCADE"), nullable=False, index=True)
    author: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    image_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True, nullable=False)
    content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    excerpt: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_limited_content: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    category_id: Mapped[Optional[int]] = mapped_column(ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True)
    processing_status: Mapped[str] = mapped_column(String(32), default="pending", index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    source = relationship("NewsSource", back_populates="articles")
    category = relationship("Category", back_populates="articles")
    analysis = relationship("ArticleAnalysis", back_populates="article", uselist=False, cascade="all, delete-orphan")
    bookmarks = relationship("Bookmark", back_populates="article", cascade="all, delete-orphan")
    reading_history = relationship("ReadingHistory", back_populates="article", cascade="all, delete-orphan")
    feedbacks = relationship("ArticleFeedback", back_populates="article", cascade="all, delete-orphan")


class ArticleAnalysis(Base):
    __tablename__ = "article_analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    article_id: Mapped[int] = mapped_column(ForeignKey("articles.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    why_read: Mapped[str] = mapped_column(Text, nullable=False)
    importance: Mapped[str] = mapped_column(String(32), default="Medium", index=True, nullable=False)
    novelty: Mapped[str] = mapped_column(String(64), default="Industry Update", nullable=False)
    subcategories: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    key_takeaways: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    important_facts: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    mentioned_tools: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    mentioned_companies: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    topics: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    is_breaking: Mapped[bool] = mapped_column(Boolean, default=False, index=True, nullable=False)
    breaking_reason: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    breaking_cluster_key: Mapped[Optional[str]] = mapped_column(String(160), index=True, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.75, nullable=False)
    model_version: Mapped[str] = mapped_column(String(80), default="heuristic-v1", nullable=False)
    analyzed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    article = relationship("Article", back_populates="analysis")
