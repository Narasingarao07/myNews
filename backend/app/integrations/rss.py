"""RSS and Atom feed collector."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import re
from typing import List, Optional

import feedparser
import httpx

from app.utils.helpers import clean_html_text
from app.utils.logging import logger


@dataclass
class RawArticleItem:
    title: str
    url: str
    author: Optional[str]
    published_at: datetime
    image_url: Optional[str]
    excerpt: str
    raw_content: str


def _parse_entry_datetime(entry: dict) -> datetime:
    for field in ("published_parsed", "updated_parsed"):
        parsed = entry.get(field)
        if parsed:
            try:
                return datetime(*parsed[:6], tzinfo=timezone.utc)
            except Exception:
                pass
    for field in ("published", "updated"):
        val = entry.get(field)
        if val:
            try:
                dt = parsedate_to_datetime(val)
                return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
            except Exception:
                try:
                    dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
                    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
                except Exception:
                    pass
    return datetime.now(timezone.utc)


def _extract_image_from_entry(entry: dict, html_blob: str) -> Optional[str]:
    media_content = entry.get("media_content") or []
    for media in media_content:
        url = media.get("url")
        if url and str(url).startswith(("http://", "https://")):
            return str(url)

    media_thumb = entry.get("media_thumbnail") or []
    for media in media_thumb:
        url = media.get("url")
        if url and str(url).startswith(("http://", "https://")):
            return str(url)

    for link in entry.get("links") or []:
        if str(link.get("type", "")).startswith("image/") and link.get("href"):
            return str(link["href"])

    for enc in entry.get("enclosures") or []:
        if str(enc.get("type", "")).startswith("image/") and enc.get("href"):
            return str(enc["href"])

    if html_blob:
        m = re.search(r'<img[^>]+src=["\'](https?://[^"\']+)["\']', html_blob, re.IGNORECASE)
        if m:
            return m.group(1)
    return None


async def fetch_rss_feed(rss_url: str, max_items: int = 15) -> List[RawArticleItem]:
    """Fetch and parse an RSS/Atom feed into normalized RawArticleItem records."""
    headers = {
        "User-Agent": "MyNewsBot/1.0 (+https://mynews.local; RSS News Reader)",
        "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*",
    }
    try:
        async with httpx.AsyncClient(timeout=12.0, follow_redirects=True) as client:
            resp = await client.get(rss_url, headers=headers)
            resp.raise_for_status()
            feed = feedparser.parse(resp.text)
    except Exception as exc:
        logger.warning("RSS fetch failed for %s: %s", rss_url, exc)
        return []

    items: List[RawArticleItem] = []
    for entry in (feed.entries or [])[:max_items]:
        title = clean_html_text(entry.get("title", ""), max_chars=450)
        url = (entry.get("link") or "").strip()
        if not title or not url:
            continue

        raw_html = ""
        if entry.get("content"):
            raw_html = " ".join(c.get("value", "") for c in entry.get("content", []) if c.get("value"))
        if not raw_html:
            raw_html = entry.get("summary") or entry.get("description") or ""

        cleaned = clean_html_text(raw_html, max_chars=5000)
        excerpt = cleaned[:400].rsplit(" ", 1)[0] + ("..." if len(cleaned) > 400 else "") if cleaned else ""
        author = entry.get("author") or None
        if author:
            author = clean_html_text(str(author), max_chars=180)

        items.append(
            RawArticleItem(
                title=title,
                url=url,
                author=author,
                published_at=_parse_entry_datetime(entry),
                image_url=_extract_image_from_entry(entry, raw_html),
                excerpt=excerpt,
                raw_content=cleaned,
            )
        )
    return items
