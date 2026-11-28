"""Categories, sources, and real-data trending endpoints."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_optional_user
from app.models.category import Category
from app.models.source import NewsSource
from app.models.user import User
from app.schemas.article import CategoryOut, SourceOut, TrendingResponseOut
from app.services.news_collector import ensure_seed_categories_and_sources
from app.services.trending_engine import compute_trending_insights

router = APIRouter(tags=["Categories & Trending"])


@router.get("/categories", response_model=List[CategoryOut])
def list_categories(db: Session = Depends(get_db)) -> List[CategoryOut]:
    ensure_seed_categories_and_sources(db)
    cats = db.query(Category).order_by(Category.display_order.asc()).all()
    return [CategoryOut.model_validate(c) for c in cats]


@router.get("/sources", response_model=List[SourceOut])
def list_sources(db: Session = Depends(get_db)) -> List[SourceOut]:
    ensure_seed_categories_and_sources(db)
    sources = db.query(NewsSource).filter(NewsSource.enabled.is_(True)).order_by(NewsSource.name.asc()).all()
    return [SourceOut.model_validate(s) for s in sources]


@router.get("/trending", response_model=TrendingResponseOut)
def get_trending(
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> TrendingResponseOut:
    return compute_trending_insights(db, current_user)
