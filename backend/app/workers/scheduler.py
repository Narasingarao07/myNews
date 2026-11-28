"""APScheduler configuration for periodic news collection, daily digests, and cleanup."""
from __future__ import annotations

import asyncio
from apscheduler.schedulers.background import BackgroundScheduler

from app.config import get_settings
from app.utils.logging import logger
from app.workers.tasks import cleanup_old_notifications, run_collection_pipeline, run_due_daily_digests

settings = get_settings()
_scheduler: BackgroundScheduler | None = None


def _job_collect_news() -> None:
    asyncio.run(run_collection_pipeline())


def _job_daily_digests() -> None:
    asyncio.run(run_due_daily_digests())


def start_scheduler() -> None:
    global _scheduler
    if not settings.enable_scheduler or settings.use_celery:
        return
    if _scheduler and _scheduler.running:
        return

    _scheduler = BackgroundScheduler(timezone=settings.default_timezone)
    _scheduler.add_job(
        _job_collect_news,
        "interval",
        minutes=max(5, settings.collection_interval_minutes),
        id="collect_news_interval",
        replace_existing=True,
    )
    _scheduler.add_job(
        _job_daily_digests,
        "interval",
        minutes=15,
        id="daily_digest_check",
        replace_existing=True,
    )
    _scheduler.add_job(
        cleanup_old_notifications,
        "interval",
        hours=24,
        id="cleanup_notifications",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info("APScheduler started (collection every %s min)", settings.collection_interval_minutes)


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        _scheduler = None
