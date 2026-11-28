"""
Cron job HTTP endpoints – called by cron-job.org (free external scheduler).

Schedule on cron-job.org pointing at your Render backend URL:

  Job 1  08:00 IST  POST /api/cron/collect   (morning collection)
  Job 2  12:00 IST  POST /api/cron/collect   (noon collection)
  Job 3  16:00 IST  POST /api/cron/collect   (afternoon collection)
  Job 4  20:30 IST  POST /api/cron/collect   (final evening collection)
  Job 5  21:00 IST  POST /api/cron/digest    (generate & publish digest)

Each request must include the header:
  X-Cron-Secret: <your CRON_SECRET value from .env>
"""
from __future__ import annotations

import asyncio
import threading
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, status

from app.config import get_settings
from app.utils.logging import logger
from app.workers.tasks import (
    _run_async_in_thread,
    get_collection_status,
    run_collection_pipeline,
    run_due_daily_digests,
)

router = APIRouter(prefix="/cron", tags=["Cron"])
settings = get_settings()


def _verify_cron_secret(x_cron_secret: str = Header(default="")) -> None:
    """Reject requests that don't carry the correct secret header."""
    if not settings.cron_secret:
        # No secret configured → open (useful for local dev; set in prod!)
        return
    if x_cron_secret != settings.cron_secret:
        logger.warning("Cron request rejected – invalid secret")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid cron secret.",
        )


# ── POST /api/cron/collect ────────────────────────────────────────────────────

@router.post(
    "/collect",
    summary="Trigger news collection (called by cron-job.org)",
    dependencies=[Depends(_verify_cron_secret)],
)
async def cron_collect():
    """
    Collect and analyse news from all configured sources.
    Called 4× per day by cron-job.org at 8 AM, 12 PM, 4 PM and 8:30 PM IST.
    Returns immediately after kicking off the background job.
    """
    state = get_collection_status()
    if state.get("running"):
        logger.info("cron/collect: collection already running, skipping")
        return {"status": "skipped", "reason": "already_running"}

    t = threading.Thread(
        target=_run_async_in_thread,
        args=(run_collection_pipeline,),
        kwargs={"max_items_per_source": 12, "max_total_new": 100},
        daemon=True,
    )
    t.start()
    logger.info("cron/collect: background collection started at %s", datetime.now(timezone.utc).isoformat())
    return {
        "status": "started",
        "triggered_at": datetime.now(timezone.utc).isoformat(),
    }


# ── POST /api/cron/digest ─────────────────────────────────────────────────────

@router.post(
    "/digest",
    summary="Generate & send daily digest emails (called by cron-job.org)",
    dependencies=[Depends(_verify_cron_secret)],
)
async def cron_digest():
    """
    Send daily digest emails to all users whose digest time window matches now.
    Called once at 9 PM IST by cron-job.org (after the 8:30 PM collection finishes).
    """
    await run_due_daily_digests()
    logger.info("cron/digest: digest run completed at %s", datetime.now(timezone.utc).isoformat())
    return {
        "status": "ok",
        "triggered_at": datetime.now(timezone.utc).isoformat(),
    }


# ── GET /api/cron/status ──────────────────────────────────────────────────────

@router.get(
    "/status",
    summary="Check current collection state",
    dependencies=[Depends(_verify_cron_secret)],
)
def cron_status():
    """Returns the last collection run result and whether a job is currently running."""
    return get_collection_status()
