"""Celery tasks and local async background job runner with concurrency protection."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import threading
from typing import Any, Dict
from zoneinfo import ZoneInfo

from celery import Celery
from fastapi import BackgroundTasks

from app.config import get_settings
from app.database import SessionLocal
from app.models.article import Article, ArticleAnalysis
from app.models.notification import Notification
from app.models.user import User
from app.services.email_service import send_breaking_alert_for_user, send_daily_digest_for_user
from app.services.news_collector import collect_and_analyze_news
from app.services.relevance_engine import build_personalized_why_read
from app.utils.logging import logger

settings = get_settings()

celery_app = Celery(
    "mynews_worker",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)
celery_app.conf.timezone = settings.default_timezone
celery_app.conf.task_serializer = "json"
celery_app.conf.result_serializer = "json"

_COLLECTION_LOCK = threading.Lock()
_COLLECTION_STATE: Dict[str, Any] = {
    "running": False,
    "last_run_at": None,
    "last_result": None,
    "last_error": None,
}


def get_collection_status() -> Dict[str, Any]:
    return dict(_COLLECTION_STATE)


async def run_collection_pipeline(max_items_per_source: int = 5, max_total_new: int = 28) -> Dict[str, int]:
    """Run idempotent news ingestion + breaking alert dispatch without concurrent overlap."""
    if not _COLLECTION_LOCK.acquire(blocking=False):
        logger.info("Collection already in progress; skipping overlapping trigger.")
        return {"skipped": 1}

    _COLLECTION_STATE["running"] = True
    _COLLECTION_STATE["last_error"] = None
    db = SessionLocal()
    try:
        result = await collect_and_analyze_news(
            db,
            max_items_per_source=max_items_per_source,
            max_total_new=max_total_new,
            extract_full_text=True,
        )
        # Dispatch breaking news alerts for newly detected breaking articles
        if result.get("breaking", 0) > 0:
            cutoff = datetime.now(timezone.utc) - timedelta(hours=3)
            breaking_articles = (
                db.query(Article)
                .join(Article.analysis)
                .filter(ArticleAnalysis.is_breaking.is_(True), Article.created_at >= cutoff)
                .all()
            )
            users = db.query(User).all()
            for art in breaking_articles:
                for u in users:
                    why = build_personalized_why_read(art, u.preference)
                    await send_breaking_alert_for_user(db, u, art, why)

        _COLLECTION_STATE["last_run_at"] = datetime.now(timezone.utc).isoformat()
        _COLLECTION_STATE["last_result"] = result
        logger.info("Collection pipeline finished: %s", result)
        return result
    except Exception as exc:
        _COLLECTION_STATE["last_error"] = str(exc)
        logger.exception("Collection pipeline error: %s", exc)
        return {"error": 1}
    finally:
        db.close()
        _COLLECTION_STATE["running"] = False
        _COLLECTION_LOCK.release()


def _run_async_in_thread(coro_fn, *args, **kwargs) -> None:  # type: ignore[no-untyped-def]
    asyncio.run(coro_fn(*args, **kwargs))


def trigger_collection_job(background_tasks: BackgroundTasks | None = None) -> Dict[str, Any]:
    if settings.use_celery:
        collect_news_celery_task.delay()
        return {"mode": "celery", "running": True}

    if _COLLECTION_STATE["running"]:
        return {"mode": "background", **get_collection_status()}

    if background_tasks is not None:
        background_tasks.add_task(_run_async_in_thread, run_collection_pipeline)
    else:
        t = threading.Thread(target=_run_async_in_thread, args=(run_collection_pipeline,), daemon=True)
        t.start()
    return {"mode": "background", "running": True}


async def run_due_daily_digests() -> None:
    """Check users whose local digest time matches the current hour/minute window and send daily digests."""
    db = SessionLocal()
    try:
        users = db.query(User).all()
        now_utc = datetime.now(timezone.utc)
        for user in users:
            pref = user.preference
            if not pref:
                continue
            cfg = pref.notification_settings or {}
            if not cfg.get("daily_digest_enabled") or not cfg.get("email_verified") or cfg.get("unsubscribed"):
                continue
            tz_name = cfg.get("timezone") or settings.default_timezone
            try:
                local_now = now_utc.astimezone(ZoneInfo(tz_name))
            except Exception:
                local_now = now_utc.astimezone(ZoneInfo(settings.default_timezone))

            freq = cfg.get("frequency", "daily")
            if freq == "weekdays" and local_now.weekday() >= 5:
                continue
            if freq == "weekly" and local_now.weekday() != 0:
                continue

            digest_time = cfg.get("digest_time", "08:00")
            try:
                target_h, target_m = [int(x) for x in digest_time.split(":")]
            except Exception:
                target_h, target_m = 8, 0

            if local_now.hour == target_h and abs(local_now.minute - target_m) <= 15:
                await send_daily_digest_for_user(db, user)
    finally:
        db.close()


def cleanup_old_notifications(days: int = 45) -> int:
    """Purge old notification logs beyond retention period."""
    db = SessionLocal()
    try:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        deleted = db.query(Notification).filter(Notification.created_at < cutoff).delete()
        db.commit()
        return int(deleted)
    finally:
        db.close()


@celery_app.task(name="mynews.collect_news")
def collect_news_celery_task() -> Dict[str, int]:
    return asyncio.run(run_collection_pipeline())


@celery_app.task(name="mynews.daily_digests")
def daily_digests_celery_task() -> str:
    asyncio.run(run_due_daily_digests())
    return "ok"
