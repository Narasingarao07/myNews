"""Article feedback endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.article import Article
from app.models.feedback import ArticleFeedback
from app.models.user import User
from app.schemas.article import FeedbackCreate
from app.services.relevance_engine import apply_feedback_learning

router = APIRouter(tags=["Feedback"])


@router.post("/articles/{article_id}/feedback")
def submit_feedback(
    article_id: int,
    payload: FeedbackCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    article = db.query(Article).filter(Article.id == article_id).first()
    if not article:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found")

    # Replace any previous feedback on the same article by this user
    db.query(ArticleFeedback).filter(
        ArticleFeedback.user_id == current_user.id,
        ArticleFeedback.article_id == article_id,
    ).delete()

    fb = ArticleFeedback(
        user_id=current_user.id,
        article_id=article_id,
        feedback_type=payload.feedback_type,
        topic=payload.topic,
    )
    db.add(fb)
    apply_feedback_learning(db, current_user, article, payload.feedback_type, payload.topic)
    db.commit()

    return {
        "article_id": article_id,
        "feedback_type": payload.feedback_type,
        "topic": payload.topic,
    }
