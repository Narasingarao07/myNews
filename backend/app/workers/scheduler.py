"""APScheduler configuration for nightly news collection, daily digests, and cleanup.

News is collected once per night at the configured DAILY_COLLECTION_HOUR (default 22:00 IST).
The full day's articles are persisted so the user can browse them any time until the next
night's refresh. A manual /api/articles/refresh endpoint remains available for on-demand runs.
"""
from __future__ import annotations

import asyncio
from apscheduler.schedulers.background import BackgroundScheduler

from app.config import get_settings
from app.utils.logging import logger
from app.workers.tasks import cleanup_old_notifications, run_collection_pipeline, run_due_daily_digests

settings = get_settings()
_scheduler: BackgroundScheduler | None = None


def _job_collect_news() -> None:
    asyncio.run(run_collection_pipeline(
        max_items_per_source=settings.nightly_items_per_source,
        max_total_new=settings.nightly_max_articles,
    ))


def _job_daily_digests() -> None:
    asyncio.run(run_due_daily_digests())


def start_scheduler() -> None:
    global _scheduler
    if not settings.enable_scheduler or settings.use_celery:
        return
    if _scheduler and _scheduler.running:
        return

    _scheduler = BackgroundScheduler(timezone=settings.default_timezone)

    # ── Nightly collection (once per night at configured hour, IST) ──────────
    collection_hour, collection_minute = _parse_hhmm(settings.daily_collection_time)
    _scheduler.add_job(
        _job_collect_news,
        "cron",
        hour=collection_hour,
        minute=collection_minute,
        id="collect_news_nightly",
        replace_existing=True,
        misfire_grace_time=3600,  # allow up to 1h late start (e.g. if PC was asleep)
    )

    # ── Send digest emails (check every 20 min; each user has their own time) ─
    _scheduler.add_job(
        _job_daily_digests,
        "interval",
        minutes=20,
        id="daily_digest_check",
        replace_existing=True,
    )

    # ── Cleanup old notifications (daily at 3 AM) ───────────────────────────
    _scheduler.add_job(
        cleanup_old_notifications,
        "cron",
        hour=3,
        minute=0,
        id="cleanup_notifications",
        replace_existing=True,
    )

    _scheduler.start()
    logger.info(
        "APScheduler started – nightly collection at %s %s",
        settings.daily_collection_time,
        settings.default_timezone,
    )


def _parse_hhmm(hhmm: str) -> tuple[int, int]:
    """Parse 'HH:MM' string into (hour, minute) ints; fall back to (22, 0) on error."""
    try:
        h, m = hhmm.split(":")
        return int(h), int(m)
    except Exception:
        return 22, 0


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        _scheduler = None
