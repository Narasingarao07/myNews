"""Email notification service powered by Resend with HTML templates & deduplication."""
from __future__ import annotations

from datetime import datetime, timezone
import html
from typing import List, Optional

import httpx
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.article import Article
from app.models.notification import Notification
from app.models.user import User
from app.schemas.article import ArticleCardOut
from app.services.ranking_engine import query_ranked_articles
from app.utils.logging import logger

settings = get_settings()


def render_daily_digest_html(user_name: str, articles: List[ArticleCardOut], breaking: List[ArticleCardOut]) -> str:
    today_str = datetime.now(timezone.utc).strftime("%B %d, %Y")
    breaking_block = ""
    if breaking:
        b = breaking[0]
        breaking_block = f"""
        <div style="background:#fef2f2;border-left:4px solid #dc2626;padding:14px 16px;border-radius:8px;margin-bottom:20px;">
          <div style="color:#dc2626;font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:0.05em;">Breaking Update</div>
          <h3 style="margin:6px 0 4px;font-size:16px;color:#111827;">{html.escape(b.title)}</h3>
          <p style="margin:0 0 8px;color:#374151;font-size:14px;">{html.escape(b.summary)}</p>
          <a href="{html.escape(b.url)}" style="color:#dc2626;font-size:13px;font-weight:600;text-decoration:none;">Read full announcement &rarr;</a>
        </div>
        """

    cards_html = ""
    for item in articles:
        cards_html += f"""
        <div style="border:1px solid #e5e7eb;border-radius:10px;padding:16px;margin-bottom:14px;background:#ffffff;">
          <div style="font-size:12px;color:#6b7280;margin-bottom:6px;">
            <strong style="color:#111827;">{html.escape(item.source.name)}</strong> &bull;
            {html.escape(item.category.name if item.category else 'AI News')} &bull;
            Relevance {item.relevance_score}% &bull; {html.escape(item.importance)} Importance
          </div>
          <h3 style="margin:0 0 8px;font-size:16px;line-height:1.35;color:#111827;">{html.escape(item.title)}</h3>
          <p style="margin:0 0 10px;font-size:14px;line-height:1.5;color:#374151;">{html.escape(item.summary)}</p>
          <div style="background:#f8fafc;border-left:3px solid #e11d48;padding:8px 12px;border-radius:6px;margin-bottom:10px;">
            <div style="font-size:11px;font-weight:700;color:#be123c;text-transform:uppercase;">Why you should read this</div>
            <div style="font-size:13px;color:#1f2937;margin-top:2px;">{html.escape(item.why_read)}</div>
          </div>
          <a href="{html.escape(item.url)}" style="color:#e11d48;font-size:13px;font-weight:600;text-decoration:none;">Read original article &rarr;</a>
        </div>
        """

    unsub_url = f"{settings.frontend_url}/settings"
    return f"""
    <html>
      <body style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#f3f4f6;padding:24px;margin:0;">
        <div style="max-width:640px;margin:0 auto;background:#ffffff;border-radius:14px;padding:24px;border:1px solid #e5e7eb;">
          <div style="display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #f3f4f6;padding-bottom:14px;margin-bottom:18px;">
            <div>
              <span style="font-size:20px;font-weight:800;color:#e11d48;">MyNews</span>
              <span style="font-size:13px;color:#6b7280;margin-left:8px;">Personalized AI News Digest</span>
            </div>
            <div style="font-size:12px;color:#6b7280;">{today_str}</div>
          </div>
          <p style="font-size:15px;color:#111827;margin:0 0 16px;">Hi {html.escape(user_name)}, here are today's highest-signal AI &amp; Product Management stories selected for you.</p>
          {breaking_block}
          {cards_html}
          <div style="margin-top:20px;padding-top:14px;border-top:1px solid #e5e7eb;font-size:12px;color:#6b7280;text-align:center;">
            Sent by MyNews &bull; <a href="{html.escape(unsub_url)}" style="color:#6b7280;">Manage email preferences or unsubscribe</a>
          </div>
        </div>
      </body>
    </html>
    """


def render_breaking_alert_html(article: Article, why_read: str) -> str:
    analysis = article.analysis
    summary = analysis.summary if analysis else (article.excerpt or article.title)
    impact = analysis.breaking_reason if (analysis and analysis.breaking_reason) else "High-impact industry announcement."
    return f"""
    <html>
      <body style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#f3f4f6;padding:24px;margin:0;">
        <div style="max-width:600px;margin:0 auto;background:#ffffff;border-radius:14px;padding:24px;border:1px solid #fecaca;">
          <div style="color:#dc2626;font-size:12px;font-weight:800;text-transform:uppercase;letter-spacing:0.06em;">MyNews Breaking Alert</div>
          <h2 style="margin:8px 0 14px;color:#111827;font-size:20px;line-height:1.3;">{html.escape(article.title)}</h2>
          <h4 style="margin:12px 0 4px;color:#111827;font-size:14px;">What happened?</h4>
          <p style="margin:0 0 12px;color:#374151;font-size:14px;line-height:1.5;">{html.escape(summary)}</p>
          <h4 style="margin:12px 0 4px;color:#111827;font-size:14px;">Why does it matter?</h4>
          <p style="margin:0 0 12px;color:#374151;font-size:14px;line-height:1.5;">{html.escape(impact)}</p>
          <h4 style="margin:12px 0 4px;color:#111827;font-size:14px;">Why should you read it?</h4>
          <p style="margin:0 0 18px;color:#374151;font-size:14px;line-height:1.5;">{html.escape(why_read)}</p>
          <a href="{html.escape(article.url)}" style="display:inline-block;background:#dc2626;color:#ffffff;padding:10px 18px;border-radius:8px;text-decoration:none;font-weight:600;font-size:14px;">Read the original announcement</a>
        </div>
      </body>
    </html>
    """


async def _deliver_via_resend(to_email: str, subject: str, html_body: str) -> tuple[bool, Optional[str]]:
    api_key = settings.resend_api_key.strip()
    if not api_key:
        return False, "RESEND_API_KEY not configured; logged notification locally."

    payload = {
        "from": settings.email_from,
        "to": [to_email],
        "subject": subject,
        "html": html_body,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    for attempt in range(2):
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                resp = await client.post("https://api.resend.com/emails", json=payload, headers=headers)
                if resp.status_code in (200, 201):
                    return True, None
                if resp.status_code >= 500 and attempt == 0:
                    continue
                return False, f"Resend HTTP {resp.status_code}: {resp.text[:200]}"
        except Exception as exc:
            if attempt == 0:
                continue
            return False, str(exc)
    return False, "Unknown delivery error"


async def send_daily_digest_for_user(db: Session, user: User, force: bool = False) -> Notification:
    pref = user.preference
    notif_cfg = (pref.notification_settings if pref else {}) or {}
    to_email = (notif_cfg.get("notification_email") or "").strip()
    verified = bool(notif_cfg.get("email_verified"))
    unsubscribed = bool(notif_cfg.get("unsubscribed"))

    today_key = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    dedup_key = f"digest:{user.id}:{today_key}"

    existing = db.query(Notification).filter(Notification.dedup_key == dedup_key).first()
    if existing and not force:
        return existing

    if not to_email or not verified or unsubscribed:
        status_msg = "Notification email not verified or user unsubscribed."
        record = Notification(
            user_id=user.id,
            notification_type="daily_digest",
            subject="MyNews Daily AI Digest",
            dedup_key=f"{dedup_key}:{int(datetime.now(timezone.utc).timestamp())}" if existing else dedup_key,
            delivery_status="skipped",
            error_message=status_msg,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    max_articles = int(notif_cfg.get("max_articles", 8))
    feed = query_ranked_articles(db, user, page=1, page_size=max_articles)
    breaking = [a for a in feed.items if a.is_breaking]
    subject = f"MyNews Daily Digest – {datetime.now(timezone.utc).strftime('%b %d')}"
    html_body = render_daily_digest_html(user.name, feed.items, breaking)

    ok, err = await _deliver_via_resend(to_email, subject, html_body)
    record = Notification(
        user_id=user.id,
        notification_type="daily_digest",
        subject=subject,
        dedup_key=f"{dedup_key}:{int(datetime.now(timezone.utc).timestamp())}" if existing else dedup_key,
        delivery_status="sent" if ok else "failed",
        error_message=err,
        sent_at=datetime.now(timezone.utc) if ok else None,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


async def send_breaking_alert_for_user(db: Session, user: User, article: Article, why_read: str) -> Optional[Notification]:
    pref = user.preference
    notif_cfg = (pref.notification_settings if pref else {}) or {}
    to_email = (notif_cfg.get("notification_email") or "").strip()
    if not to_email or not notif_cfg.get("email_verified") or not notif_cfg.get("breaking_alerts_enabled") or notif_cfg.get("unsubscribed"):
        return None

    dedup_key = f"breaking:{user.id}:{article.id}"
    if db.query(Notification.id).filter(Notification.dedup_key == dedup_key).first():
        return None

    subject = "MyNews Alert – Important AI Development"
    html_body = render_breaking_alert_html(article, why_read)
    ok, err = await _deliver_via_resend(to_email, subject, html_body)
    record = Notification(
        user_id=user.id,
        article_id=article.id,
        notification_type="breaking_alert",
        subject=subject,
        dedup_key=dedup_key,
        delivery_status="sent" if ok else "failed",
        error_message=err,
        sent_at=datetime.now(timezone.utc) if ok else None,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


async def send_test_email_for_user(db: Session, user: User) -> Notification:
    pref = user.preference
    notif_cfg = (pref.notification_settings if pref else {}) or {}
    to_email = (notif_cfg.get("notification_email") or "").strip()
    if not to_email or not notif_cfg.get("email_verified"):
        raise ValueError("Please configure and verify your notification email before sending a test email.")

    feed = query_ranked_articles(db, user, page=1, page_size=5)
    html_body = render_daily_digest_html(user.name, feed.items, [a for a in feed.items if a.is_breaking])
    subject = "MyNews Test Digest – Preview"
    ok, err = await _deliver_via_resend(to_email, subject, html_body)
    record = Notification(
        user_id=user.id,
        notification_type="test_email",
        subject=subject,
        dedup_key=f"test:{user.id}:{int(datetime.now(timezone.utc).timestamp() * 1000)}",
        delivery_status="sent" if ok else "failed",
        error_message=err,
        sent_at=datetime.now(timezone.utc) if ok else None,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    logger.info("Test email status for user %s: %s (%s)", user.id, record.delivery_status, err)
    return record
