"""Trending topics and popular AI tools computed strictly from collected articles."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

from sqlalchemy.orm import Session, joinedload

from app.models.article import Article
from app.models.user import User
from app.schemas.article import (
    ArticleCardOut,
    TrendingResponseOut,
    TrendingToolOut,
    TrendingTopicOut,
)
from app.services.ranking_engine import _load_user_context, serialize_article_card
from app.services.relevance_engine import IMPORTANCE_WEIGHT


def compute_trending_insights(db: Session, user: Optional[User]) -> TrendingResponseOut:
    """Compute real trending topics, popular tools, important updates, and weekly highlights."""
    cutoff_7d = datetime.now(timezone.utc) - timedelta(days=7)
    cutoff_24h = datetime.now(timezone.utc) - timedelta(hours=24)

    articles = (
        db.query(Article)
        .options(joinedload(Article.source), joinedload(Article.category), joinedload(Article.analysis))
        .filter(Article.processing_status == "analyzed", Article.published_at >= cutoff_7d)
        .order_by(Article.published_at.desc())
        .limit(200)
        .all()
    )
    if not articles:
        articles = (
            db.query(Article)
            .options(joinedload(Article.source), joinedload(Article.category), joinedload(Article.analysis))
            .filter(Article.processing_status == "analyzed")
            .order_by(Article.published_at.desc())
            .limit(80)
            .all()
        )

    topic_counts: Counter[str] = Counter()
    topic_recent_24h: Counter[str] = Counter()
    topic_category: Dict[str, str] = {}

    tool_counts: Counter[str] = Counter()
    tool_latest_article: Dict[str, int] = {}

    for art in articles:
        if not art.analysis:
            continue
        pub = art.published_at.replace(tzinfo=timezone.utc) if art.published_at.tzinfo is None else art.published_at
        cat_name = art.category.name if art.category else "AI News"

        for topic in art.analysis.topics or []:
            clean_t = topic.strip()
            if not clean_t:
                continue
            topic_counts[clean_t] += 1
            topic_category.setdefault(clean_t, cat_name)
            if pub >= cutoff_24h:
                topic_recent_24h[clean_t] += 1

        for tool in art.analysis.mentioned_tools or []:
            clean_tool = tool.strip()
            if not clean_tool:
                continue
            tool_counts[clean_tool] += 1
            tool_latest_article.setdefault(clean_tool, art.id)

    topics_out: List[TrendingTopicOut] = []
    for topic, count in topic_counts.most_common(8):
        recent = topic_recent_24h.get(topic, 0)
        momentum = "Rising fast" if recent >= 2 else ("Active today" if recent == 1 else "Steady this week")
        topics_out.append(
            TrendingTopicOut(
                topic=topic,
                count=count,
                category=topic_category.get(topic, "AI News"),
                momentum=momentum,
            )
        )

    tools_out = [
        TrendingToolOut(
            name=name,
            mentions=cnt,
            latest_article_id=tool_latest_article.get(name),
        )
        for name, cnt in tool_counts.most_common(6)
    ]

    bookmark_ids, read_ids, fb_map, hidden_topics = _load_user_context(db, user)
    serialized: List[ArticleCardOut] = [
        serialize_article_card(a, user, bookmark_ids, read_ids, fb_map, hidden_topics)
        for a in articles
    ]

    important_updates = sorted(
        serialized,
        key=lambda c: (IMPORTANCE_WEIGHT.get(c.importance, 5), c.published_at.timestamp()),
        reverse=True,
    )[:5]

    weekly_highlights = sorted(
        serialized,
        key=lambda c: (c.relevance_score + IMPORTANCE_WEIGHT.get(c.importance, 5), c.published_at.timestamp()),
        reverse=True,
    )[:5]

    return TrendingResponseOut(
        topics=topics_out,
        popular_tools=tools_out,
        important_updates=important_updates,
        weekly_highlights=weekly_highlights,
    )
