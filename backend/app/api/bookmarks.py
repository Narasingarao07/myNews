"""Bookmarks and Reading History endpoints."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies import get_current_user
from app.models.article import Article
from app.models.bookmark import Bookmark
from app.models.reading_history import ReadingHistory
from app.models.user import User
from app.schemas.article import ArticleCardOut
from app.services.ranking_engine import _load_user_context, serialize_article_card
from app.services.relevance_engine import apply_feedback_learning

router = APIRouter(tags=["Bookmarks & Reading History"])


@router.get("/bookmarks", response_model=List[ArticleCardOut])
def list_bookmarks(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[ArticleCardOut]:
    rows = (
        db.query(Bookmark)
        .options(
            joinedload(Bookmark.article).joinedload(Article.source),
            joinedload(Bookmark.article).joinedload(Article.category),
            joinedload(Bookmark.article).joinedload(Article.analysis),
        )
        .filter(Bookmark.user_id == current_user.id)
        .order_by(Bookmark.created_at.desc())
        .all()
    )
    bookmark_ids, read_ids, fb_map, hidden_topics = _load_user_context(db, current_user)
    return [
        serialize_article_card(b.article, current_user, bookmark_ids, read_ids, fb_map, hidden_topics)
        for b in rows
        if b.article
    ]


@router.post("/bookmarks/{article_id}", status_code=status.HTTP_201_CREATED)
def add_bookmark(
    article_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found")

    existing = (
        db.query(Bookmark)
        .filter(Bookmark.user_id == current_user.id, Bookmark.article_id == article_id)
        .first()
    )
    if not existing:
        db.add(Bookmark(user_id=current_user.id, article_id=article_id))
        apply_feedback_learning(db, current_user, article, "bookmark")
        db.commit()
    return {"bookmarked": True, "article_id": article_id}


@router.delete("/bookmarks/{article_id}")
def remove_bookmark(
    article_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    db.query(Bookmark).filter(
        Bookmark.user_id == current_user.id,
        Bookmark.article_id == article_id,
    ).delete()
    db.commit()
    return {"bookmarked": False, "article_id": article_id}


@router.get("/reading-history", response_model=List[ArticleCardOut])
def get_reading_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[ArticleCardOut]:
    rows = (
        db.query(ReadingHistory)
        .options(
            joinedload(ReadingHistory.article).joinedload(Article.source),
            joinedload(ReadingHistory.article).joinedload(Article.category),
            joinedload(ReadingHistory.article).joinedload(Article.analysis),
        )
        .filter(ReadingHistory.user_id == current_user.id)
        .order_by(ReadingHistory.read_at.desc())
        .limit(60)
        .all()
    )
    bookmark_ids, read_ids, fb_map, hidden_topics = _load_user_context(db, current_user)
    return [
        serialize_article_card(r.article, current_user, bookmark_ids, read_ids, fb_map, hidden_topics)
        for r in rows
        if r.article
    ]


@router.post("/reading-history/{article_id}")
def mark_article_read(
    article_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found")

    existing = (
        db.query(ReadingHistory)
        .filter(ReadingHistory.user_id == current_user.id, ReadingHistory.article_id == article_id)
        .first()
    )
    if existing:
        existing.read_at = datetime.now(timezone.utc)
        db.add(existing)
    else:
        db.add(ReadingHistory(user_id=current_user.id, article_id=article_id))
        apply_feedback_learning(db, current_user, article, "read")
    db.commit()
    return {"read": True, "article_id": article_id}
