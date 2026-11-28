"""Notification history, settings, email verification, unsubscribe, and test email endpoints."""
from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.notification import Notification
from app.models.preference import UserPreference, default_notification_settings
from app.models.user import User
from app.schemas.notification import NotificationOut, VerifyEmailRequest
from app.schemas.preference import NotificationSettingsSchema
from app.services.email_service import send_test_email_for_user

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=List[NotificationOut])
def list_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[NotificationOut]:
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(40)
        .all()
    )
    return [NotificationOut.model_validate(r) for r in rows]


@router.put("/settings", response_model=NotificationSettingsSchema)
def update_notification_settings(
    payload: NotificationSettingsSchema,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationSettingsSchema:
    pref = current_user.preference
    if not pref:
        pref = UserPreference(user_id=current_user.id)
        db.add(pref)
        db.flush()

    existing_cfg = dict(pref.notification_settings or default_notification_settings())
    new_cfg = payload.model_dump()
    if new_cfg.get("notification_email") != existing_cfg.get("notification_email"):
        new_cfg["email_verified"] = False
    else:
        new_cfg["email_verified"] = existing_cfg.get("email_verified", False)

    pref.notification_settings = new_cfg
    db.add(pref)
    db.commit()
    return NotificationSettingsSchema(**new_cfg)


@router.post("/verify-email", response_model=NotificationSettingsSchema)
def verify_notification_email(
    payload: VerifyEmailRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationSettingsSchema:
    pref = current_user.preference
    if not pref:
        pref = UserPreference(user_id=current_user.id)
        db.add(pref)
        db.flush()

    cfg = dict(pref.notification_settings or default_notification_settings())
    cfg["notification_email"] = payload.email.strip().lower()
    cfg["email_verified"] = True
    cfg["unsubscribed"] = False
    pref.notification_settings = cfg
    db.add(pref)
    db.commit()
    return NotificationSettingsSchema(**cfg)


@router.post("/unsubscribe", response_model=NotificationSettingsSchema)
def unsubscribe_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationSettingsSchema:
    pref = current_user.preference
    if not pref:
        pref = UserPreference(user_id=current_user.id)
    cfg = dict(pref.notification_settings or default_notification_settings())
    cfg["unsubscribed"] = True
    cfg["daily_digest_enabled"] = False
    cfg["breaking_alerts_enabled"] = False
    pref.notification_settings = cfg
    db.add(pref)
    db.commit()
    return NotificationSettingsSchema(**cfg)


@router.post("/test-email", response_model=NotificationOut)
async def send_test_email(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationOut:
    try:
        record = await send_test_email_for_user(db, current_user)
        return NotificationOut.model_validate(record)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
