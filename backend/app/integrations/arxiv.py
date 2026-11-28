"""arXiv research paper feed collector."""
from __future__ import annotations

from typing import List

from app.integrations.rss import RawArticleItem, fetch_rss_feed


async def fetch_arxiv_papers(
    query: str = "cat:cs.AI+OR+cat:cs.CL+OR+cat:cs.LG",
    max_results: int = 12,
) -> List[RawArticleItem]:
    """Fetch recent AI/ML research papers from the official arXiv Atom API."""
    url = (
        f"https://export.arxiv.org/api/query?search_query={query}"
        f"&sortBy=submittedDate&sortOrder=descending&max_results={max_results}"
    )
    return await fetch_rss_feed(url, max_items=max_results)
