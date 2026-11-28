"""Article feed, breaking news, today's stories, recommendations, details, and refresh endpoints."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies import get_current_user, get_optional_user
from app.models.article import Article
from app.models.user import User
from app.schemas.article import ArticleCardOut, ArticleDetailOut, PaginatedArticlesOut
from app.services.ranking_engine import (
    _load_user_context,
    query_ranked_articles,
    serialize_article_card,
)
from app.workers.tasks import get_collection_status, trigger_collection_job

router = APIRouter(prefix="/articles", tags=["Articles"])


@router.get("", response_model=PaginatedArticlesOut)
def get_articles(
    category: Optional[str] = Query(default="for-you"),
    q: Optional[str] = Query(default=None),
    timeframe: Optional[str] = Query(default=None, pattern="^(today|24h|7d)$"),
    importance: Optional[str] = Query(default=None),
    min_relevance: Optional[int] = Query(default=None, ge=0, le=100),
    breaking_only: bool = Query(default=False),
    saved_only: bool = Query(default=False),
    sort: str = Query(default="relevance", pattern="^(relevance|latest|importance)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> PaginatedArticlesOut:
    return query_ranked_articles(
        db,
        current_user,
        category_slug=category,
        search_query=q,
        timeframe=timeframe,
        importance=importance,
        min_relevance=min_relevance,
        breaking_only=breaking_only,
        saved_only=saved_only,
        sort_by=sort,
        page=page,
        page_size=page_size,
    )


@router.get("/breaking", response_model=List[ArticleCardOut])
def get_breaking_news(
    limit: int = Query(default=6, ge=1, le=20),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> List[ArticleCardOut]:
    res = query_ranked_articles(
        db,
        current_user,
        breaking_only=True,
        sort_by="latest",
        page=1,
        page_size=limit,
    )
    return res.items


@router.get("/today", response_model=List[ArticleCardOut])
def get_todays_top_stories(
    limit: int = Query(default=10, ge=1, le=30),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> List[ArticleCardOut]:
    res = query_ranked_articles(
        db,
        current_user,
        timeframe="today",
        sort_by="relevance",
        page=1,
        page_size=limit,
    )
    if not res.items:
        # Fall back to last 24h if UTC day just rolled over
        res = query_ranked_articles(
            db,
            current_user,
            timeframe="24h",
            sort_by="relevance",
            page=1,
            page_size=limit,
        )
    return res.items


@router.get("/recommended", response_model=List[ArticleCardOut])
def get_recommended_articles(
    limit: int = Query(default=8, ge=1, le=25),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> List[ArticleCardOut]:
    res = query_ranked_articles(
        db,
        current_user,
        category_slug="for-you",
        sort_by="relevance",
        page=1,
        page_size=limit,
    )
    return res.items


@router.get("/category/{slug}", response_model=PaginatedArticlesOut)
def get_articles_by_category(
    slug: str,
    sort: str = Query(default="relevance", pattern="^(relevance|latest|importance)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> PaginatedArticlesOut:
    return query_ranked_articles(
        db,
        current_user,
        category_slug=slug,
        sort_by=sort,
        page=page,
        page_size=page_size,
    )


@router.get("/search", response_model=PaginatedArticlesOut)
def search_articles(
    q: str = Query(default="", max_length=200),
    category: Optional[str] = Query(default=None),
    timeframe: Optional[str] = Query(default=None, pattern="^(today|24h|7d)$"),
    importance: Optional[str] = Query(default=None),
    min_relevance: Optional[int] = Query(default=None, ge=0, le=100),
    breaking_only: bool = Query(default=False),
    saved_only: bool = Query(default=False),
    sort: str = Query(default="relevance", pattern="^(relevance|latest|importance)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> PaginatedArticlesOut:
    return query_ranked_articles(
        db,
        current_user,
        category_slug=category,
        search_query=q,
        timeframe=timeframe,
        importance=importance,
        min_relevance=min_relevance,
        breaking_only=breaking_only,
        saved_only=saved_only,
        sort_by=sort,
        page=page,
        page_size=page_size,
    )


@router.get("/refresh-status")
def refresh_status() -> dict:
    return get_collection_status()


@router.post("/refresh")
def trigger_manual_refresh(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
) -> dict:
    """Queue an asynchronous background news collection + AI analysis job."""
    status_info = trigger_collection_job(background_tasks)
    return {"message": "News collection started in background", **status_info}


@router.get("/{article_id}", response_model=ArticleDetailOut)
def get_article_detail(
    article_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> ArticleDetailOut:
    article = (
        db.query(Article)
        .options(joinedload(Article.source), joinedload(Article.category), joinedload(Article.analysis))
        .filter(Article.id == article_id)
        .first()
    )
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found")

    bookmark_ids, read_ids, fb_map, hidden_topics = _load_user_context(db, current_user)
    card = serialize_article_card(article, current_user, bookmark_ids, read_ids, fb_map, hidden_topics)

    related_cat_slug = article.category.slug if article.category else "ai-news"
    related_feed = query_ranked_articles(
        db,
        current_user,
        category_slug=related_cat_slug,
        sort_by="relevance",
        page=1,
        page_size=6,
    )
    related = [item for item in related_feed.items if item.id != article.id][:4]

    return ArticleDetailOut(
        **card.model_dump(),
        content=article.content or article.excerpt,
        confidence=article.analysis.confidence if article.analysis else 0.75,
        model_version=article.analysis.model_version if article.analysis else "extractive-v1",
        related_articles=related,
    )
