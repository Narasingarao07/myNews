"""Dedicated search alias endpoint (also supported on /articles/search)."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_optional_user
from app.models.user import User
from app.schemas.article import PaginatedArticlesOut
from app.services.ranking_engine import query_ranked_articles

router = APIRouter(prefix="/search", tags=["Search"])


@router.get("", response_model=PaginatedArticlesOut)
def global_search(
    q: str = Query(default="", max_length=200),
    category: Optional[str] = Query(default=None),
    timeframe: Optional[str] = Query(default=None, pattern="^(today|24h|7d)$"),
    importance: Optional[str] = Query(default=None),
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
        sort_by=sort,
        page=page,
        page_size=page_size,
    )
