"""Notification schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr


class NotificationOut(BaseModel):
    id: int
    article_id: Optional[int] = None
    notification_type: str
    subject: str
    delivery_status: str
    error_message: Optional[str] = None
    sent_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class VerifyEmailRequest(BaseModel):
    email: EmailStr
