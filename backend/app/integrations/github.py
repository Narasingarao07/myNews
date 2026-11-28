"""GitHub AI & Agentic repositories collector."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List

import httpx

from app.integrations.rss import RawArticleItem
from app.utils.logging import logger


async def fetch_github_trending_ai(max_items: int = 10) -> List[RawArticleItem]:
    """Fetch active, high-star AI and agentic repositories via GitHub Search API."""
    url = "https://api.github.com/search/repositories"
    params = {
        "q": "topic:ai-agents OR topic:llm OR topic:generative-ai stars:>500",
        "sort": "updated",
        "order": "desc",
        "per_page": max_items,
    }
    headers = {
        "User-Agent": "MyNewsBot/1.0",
        "Accept": "application/vnd.github+json",
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, params=params, headers=headers)
            resp.raise_for_status()
            data = resp.json()
    except Exception as exc:
        logger.warning("GitHub API fetch failed: %s", exc)
        return []

    items: List[RawArticleItem] = []
    for repo in (data.get("items") or [])[:max_items]:
        full_name = repo.get("full_name", "")
        html_url = repo.get("html_url", "")
        desc = (repo.get("description") or "Open-source AI repository update.").strip()
        stars = repo.get("stargazers_count", 0)
        lang = repo.get("language") or "Multi-language"
        topics = ", ".join((repo.get("topics") or [])[:6])
        updated_raw = repo.get("pushed_at") or repo.get("updated_at")
        published_at = datetime.now(timezone.utc)
        if updated_raw:
            try:
                published_at = datetime.fromisoformat(updated_raw.replace("Z", "+00:00"))
            except Exception:
                pass
        owner = (repo.get("owner") or {}).get("login")
        avatar = (repo.get("owner") or {}).get("avatar_url")
        summary_text = (
            f"{full_name} ({lang}, {stars:,} stars on GitHub): {desc}"
            + (f" Topics: {topics}." if topics else "")
        )
        items.append(
            RawArticleItem(
                title=f"{full_name}: {desc[:110]}" if desc else full_name,
                url=html_url,
                author=owner,
                published_at=published_at,
                image_url=avatar,
                excerpt=summary_text[:380],
                raw_content=summary_text,
            )
        )
    return items
