"""Product Hunt & Hacker News collectors."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List

import httpx

from app.integrations.rss import RawArticleItem, fetch_rss_feed
from app.utils.logging import logger


async def fetch_product_hunt_feed(
    rss_url: str = "https://www.producthunt.com/feed",
    max_items: int = 12,
) -> List[RawArticleItem]:
    """Fetch recent launches from Product Hunt RSS feed."""
    return await fetch_rss_feed(rss_url, max_items=max_items)


async def fetch_hacker_news_ai(max_items: int = 15) -> List[RawArticleItem]:
    """Fetch front-page AI/tech discussions from Hacker News Algolia API."""
    url = "https://hn.algolia.com/api/v1/search"
    params = {
        "tags": "front_page",
        "hitsPerPage": max_items,
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            hits = resp.json().get("hits") or []
    except Exception as exc:
        logger.warning("Hacker News fetch failed: %s", exc)
        return []

    items: List[RawArticleItem] = []
    for hit in hits:
        title = (hit.get("title") or "").strip()
        story_url = (hit.get("url") or "").strip()
        object_id = hit.get("objectID")
        if not title:
            continue
        if not story_url and object_id:
            story_url = f"https://news.ycombinator.com/item?id={object_id}"
        if not story_url:
            continue
        created_at = hit.get("created_at")
        published_at = datetime.now(timezone.utc)
        if created_at:
            try:
                published_at = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
            except Exception:
                pass
        points = hit.get("points") or 0
        comments = hit.get("num_comments") or 0
        excerpt = f"Trending on Hacker News with {points} points and {comments} comments."
        items.append(
            RawArticleItem(
                title=title,
                url=story_url,
                author=hit.get("author"),
                published_at=published_at,
                image_url=None,
                excerpt=excerpt,
                raw_content=f"{title}. {excerpt}",
            )
        )
    return items
