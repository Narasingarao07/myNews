"""User preferences and personalization reset endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.feedback import ArticleFeedback
from app.models.preference import (
    UserPreference,
    default_interests,
    default_notification_settings,
)
from app.models.user import User
from app.schemas.preference import NotificationSettingsSchema, PreferenceOut, PreferenceUpdate

router = APIRouter(prefix="/preferences", tags=["Preferences"])


def _to_pref_out(user: User, pref: UserPreference) -> PreferenceOut:
    merged_notif = default_notification_settings()
    merged_notif.update(pref.notification_settings or {})
    return PreferenceOut(
        role=pref.role,
        experience_level=pref.experience_level,
        career_interests=pref.career_interests or [],
        selected_categories=pref.selected_categories or [],
        interests=pref.interests or [],
        followed_companies=pref.followed_companies or [],
        followed_tools=pref.followed_tools or [],
        custom_keywords=pref.custom_keywords or [],
        excluded_topics=pref.excluded_topics or [],
        notification_settings=NotificationSettingsSchema(**merged_notif),
        onboarding_completed=user.onboarding_completed,
    )


@router.get("", response_model=PreferenceOut)
def get_preferences(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PreferenceOut:
    pref = current_user.preference
    if not pref:
        pref = UserPreference(user_id=current_user.id)
        db.add(pref)
        db.commit()
        db.refresh(pref)
    return _to_pref_out(current_user, pref)


@router.put("", response_model=PreferenceOut)
def update_preferences(
    payload: PreferenceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PreferenceOut:
    pref = current_user.preference
    if not pref:
        pref = UserPreference(user_id=current_user.id)
        db.add(pref)
        db.flush()

    for field in (
        "role",
        "experience_level",
        "career_interests",
        "selected_categories",
        "interests",
        "followed_companies",
        "followed_tools",
        "custom_keywords",
        "excluded_topics",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(pref, field, val)

    if payload.notification_settings is not None:
        current_notif = dict(pref.notification_settings or default_notification_settings())
        incoming = payload.notification_settings.model_dump()
        # Preserve verification state unless notification_email changed
        if incoming.get("notification_email") != current_notif.get("notification_email"):
            incoming["email_verified"] = False
        else:
            incoming["email_verified"] = current_notif.get("email_verified", False)
        pref.notification_settings = incoming

    if payload.complete_onboarding is True:
        current_user.onboarding_completed = True
        db.add(current_user)

    db.add(pref)
    db.commit()
    db.refresh(pref)
    db.refresh(current_user)
    return _to_pref_out(current_user, pref)


@router.post("/reset", response_model=PreferenceOut)
def reset_personalization(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PreferenceOut:
    """Reset learned weights, hidden topics, and article feedback while keeping account settings."""
    pref = current_user.preference
    if not pref:
        pref = UserPreference(user_id=current_user.id)
        db.add(pref)
    else:
        pref.topic_weights = {}
        pref.excluded_topics = []
        pref.interests = default_interests()
        db.add(pref)

    db.query(ArticleFeedback).filter(ArticleFeedback.user_id == current_user.id).delete()
    db.commit()
    db.refresh(pref)
    return _to_pref_out(current_user, pref)
