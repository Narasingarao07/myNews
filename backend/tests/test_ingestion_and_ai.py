"""Tests for duplicate detection, URL canonicalization, and AI analysis validation."""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.article import Article
from app.models.source import NewsSource
from app.services.ai_analyzer import StructuredAIAnalysis, analyze_article_with_ai
from app.services.duplicate_detector import is_duplicate_article
from app.utils.helpers import canonicalize_url


def test_canonicalize_url_and_duplicate_detection(db_session: Session) -> None:
    u1 = canonicalize_url("https://www.OpenAI.com/news/model-update/?utm_source=twitter&ref=abc#top")
    u2 = canonicalize_url("https://openai.com/news/model-update")
    assert u1 == u2

    source = db_session.query(NewsSource).first()
    assert source is not None
    art = Article(
        title="OpenAI releases GPT model update for developers",
        url=u1,
        canonical_url=u1,
        source_id=source.id,
        published_at=datetime.now(timezone.utc),
        processing_status="analyzed",
    )
    db_session.add(art)
    db_session.commit()

    # Exact URL match
    assert is_duplicate_article(db_session, "https://openai.com/news/model-update?utm_medium=rss", "Other title") is True
    # Similar headline match
    assert is_duplicate_article(db_session, "https://techcrunch.com/some-other-link", "OpenAI releases GPT model update for developers!") is True
    # Distinct article
    assert is_duplicate_article(db_session, "https://anthropic.com/news/claude-tools", "Anthropic launches new Claude developer evals") is False


def test_ai_analysis_validation_and_limited_content() -> None:
    result = asyncio.run(
        analyze_article_with_ai(
            title="Anthropic introduces autonomous Claude Code agent tools",
            content="Anthropic announces Claude Code upgrades enabling autonomous multi-step debugging and MCP integration.",
            excerpt="Anthropic announces Claude Code upgrades.",
            source_name="Anthropic",
            source_credibility=0.95,
            default_category_slug="agentic-ai",
            is_limited=True,
        )
    )
    assert isinstance(result, StructuredAIAnalysis)
    assert result.category in ("Agentic AI", "AI News", "AI Tools")
    assert len(result.why_read) > 15
    assert result.confidence <= 0.75
    assert "Anthropic" in result.mentioned_companies
