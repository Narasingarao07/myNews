"""Personalized feed serialization, filtering, and ranking engine."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Set, Tuple

from sqlalchemy.orm import Session, joinedload

from app.models.article import Article, ArticleAnalysis
from app.models.bookmark import Bookmark
from app.models.category import Category
from app.models.feedback import ArticleFeedback
from app.models.reading_history import ReadingHistory
from app.models.user import User
from app.schemas.article import ArticleCardOut, CategoryOut, PaginatedArticlesOut, SourceOut
from app.services.relevance_engine import (
    IMPORTANCE_WEIGHT,
    build_personalized_why_read,
    calculate_relevance_score,
)


def _ensure_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def _load_user_context(db: Session, user: Optional[User]) -> Tuple[Set[int], Set[int], Dict[int, str], Set[str]]:
    if not user:
        return set(), set(), {}, set()

    bookmark_ids = {row[0] for row in db.query(Bookmark.article_id).filter(Bookmark.user_id == user.id).all()}
    read_ids = {row[0] for row in db.query(ReadingHistory.article_id).filter(ReadingHistory.user_id == user.id).all()}
    fb_rows = db.query(ArticleFeedback).filter(ArticleFeedback.user_id == user.id).all()
    fb_map: Dict[int, str] = {}
    hidden_topics: Set[str] = set()
    for fb in fb_rows:
        fb_map[fb.article_id] = fb.feedback_type
        if fb.feedback_type == "hide_topic" and fb.topic:
            hidden_topics.add(fb.topic.lower())
    return bookmark_ids, read_ids, fb_map, hidden_topics


def serialize_article_card(
    article: Article,
    user: Optional[User],
    bookmark_ids: Set[int],
    read_ids: Set[int],
    fb_map: Dict[int, str],
    hidden_topics: Set[str],
) -> ArticleCardOut:
    pref = user.preference if user else None
    rel_score, rel_reasons = calculate_relevance_score(article, pref, fb_map, hidden_topics)
    analysis = article.analysis
    return ArticleCardOut(
        id=article.id,
        title=article.title,
        url=article.url,
        author=article.author,
        image_url=article.image_url,
        published_at=_ensure_utc(article.published_at),
        excerpt=article.excerpt,
        is_limited_content=article.is_limited_content,
        category=CategoryOut.model_validate(article.category) if article.category else None,
        source=SourceOut.model_validate(article.source),
        summary=analysis.summary if analysis else (article.excerpt or article.title),
        why_read=build_personalized_why_read(article, pref),
        importance=analysis.importance if analysis else "Medium",
        novelty=analysis.novelty if analysis else "Industry Update",
        is_breaking=analysis.is_breaking if analysis else False,
        breaking_reason=analysis.breaking_reason if analysis else None,
        relevance_score=rel_score,
        relevance_reasons=rel_reasons,
        subcategories=analysis.subcategories if analysis else [],
        key_takeaways=analysis.key_takeaways if analysis else [],
        important_facts=analysis.important_facts if analysis else [],
        mentioned_tools=analysis.mentioned_tools if analysis else [],
        mentioned_companies=analysis.mentioned_companies if analysis else [],
        topics=analysis.topics if analysis else [],
        is_bookmarked=article.id in bookmark_ids,
        is_read=article.id in read_ids,
        user_feedback=fb_map.get(article.id),
    )


def query_ranked_articles(
    db: Session,
    user: Optional[User],
    *,
    category_slug: Optional[str] = None,
    search_query: Optional[str] = None,
    timeframe: Optional[str] = None,  # today | 24h | 7d
    importance: Optional[str] = None,
    min_relevance: Optional[int] = None,
    breaking_only: bool = False,
    saved_only: bool = False,
    sort_by: str = "relevance",  # relevance | latest | importance
    page: int = 1,
    page_size: int = 15,
) -> PaginatedArticlesOut:
    """Query, filter, personalize, and rank articles with pagination."""
    bookmark_ids, read_ids, fb_map, hidden_topics = _load_user_context(db, user)

    query = (
        db.query(Article)
        .options(
            joinedload(Article.source),
            joinedload(Article.category),
            joinedload(Article.analysis),
        )
        .filter(Article.processing_status == "analyzed")
    )

    if category_slug and category_slug not in ("for-you", "all", "home", "latest", "recommended"):
        if category_slug == "breaking":
            query = query.join(Article.analysis).filter(ArticleAnalysis.is_breaking.is_(True))
        else:
            query = query.join(Article.category).filter(Category.slug == category_slug)

    if breaking_only:
        query = query.join(Article.analysis, isouter=True).filter(ArticleAnalysis.is_breaking.is_(True))

    if saved_only:
        if not bookmark_ids:
            return PaginatedArticlesOut(items=[], total=0, page=page, page_size=page_size, has_more=False)
        query = query.filter(Article.id.in_(bookmark_ids))

    now = datetime.now(timezone.utc)
    if timeframe == "today":
        start_today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        query = query.filter(Article.published_at >= start_today)
    elif timeframe == "24h":
        query = query.filter(Article.published_at >= now - timedelta(hours=24))
    elif timeframe == "7d":
        query = query.filter(Article.published_at >= now - timedelta(days=7))

    candidates = query.order_by(Article.published_at.desc()).limit(250).all()

    cards: List[ArticleCardOut] = []
    q_low = (search_query or "").strip().lower()
    imp_filter = (importance or "").strip().lower()

    for art in candidates:
        if fb_map.get(art.id) == "hide_topic":
            continue

        card = serialize_article_card(art, user, bookmark_ids, read_ids, fb_map, hidden_topics)
        if card.relevance_score == 0:
            continue

        if imp_filter and card.importance.lower() != imp_filter:
            continue

        if min_relevance is not None and card.relevance_score < min_relevance:
            continue

        if q_low:
            haystack = " ".join(
                [
                    card.title,
                    card.summary,
                    card.source.name,
                    card.category.name if card.category else "",
                    " ".join(card.mentioned_tools),
                    " ".join(card.mentioned_companies),
                    " ".join(card.topics),
                    card.why_read,
                ]
            ).lower()
            if q_low not in haystack:
                continue

        cards.append(card)

    def sort_key(c: ArticleCardOut) -> tuple:
        imp_score = IMPORTANCE_WEIGHT.get(c.importance, 5)
        recency_ts = c.published_at.timestamp()
        if sort_by == "latest":
            return (recency_ts, c.relevance_score)
        if sort_by == "importance":
            return (imp_score, c.relevance_score, recency_ts)
        # Hybrid personalized ranking: relevance + importance + freshness boost
        age_h = max(0.0, (now - c.published_at).total_seconds() / 3600.0)
        freshness_bonus = max(0.0, 18.0 - age_h * 0.45)
        combined = c.relevance_score + imp_score * 1.1 + freshness_bonus + (6.0 if c.is_breaking else 0.0)
        return (combined, recency_ts)

    cards.sort(key=sort_key, reverse=True)

    total = len(cards)
    start = max(0, (page - 1) * page_size)
    end = start + page_size
    sliced = cards[start:end]
    return PaginatedArticlesOut(
        items=sliced,
        total=total,
        page=page,
        page_size=page_size,
        has_more=end < total,
    )
