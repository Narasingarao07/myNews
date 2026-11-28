"""Permitted web article content extractor respecting robots.txt and paywalls."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

from bs4 import BeautifulSoup
import httpx

from app.utils.logging import logger

_ROBOTS_CACHE: Dict[str, RobotFileParser] = {}
USER_AGENT = "MyNewsBot/1.0"
PAYWALL_MARKERS = (
    "subscribe to continue reading",
    "already a subscriber",
    "create a free account to read",
    "members-only story",
    "this article is for subscribers",
)


@dataclass
class ExtractedContent:
    text: str
    image_url: Optional[str]
    author: Optional[str]
    is_limited: bool


async def _is_allowed_by_robots(url: str) -> bool:
    parsed = urlparse(url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    if base in _ROBOTS_CACHE:
        return _ROBOTS_CACHE[base].can_fetch(USER_AGENT, url)

    rp = RobotFileParser()
    robots_url = urljoin(base, "/robots.txt")
    try:
        async with httpx.AsyncClient(timeout=4.0, follow_redirects=True) as client:
            resp = await client.get(robots_url, headers={"User-Agent": USER_AGENT})
            if resp.status_code == 200:
                rp.parse(resp.text.splitlines())
            else:
                rp.allow_all = True
    except Exception:
        rp.allow_all = True

    _ROBOTS_CACHE[base] = rp
    return rp.can_fetch(USER_AGENT, url)


async def extract_article_content(url: str, fallback_text: str = "") -> ExtractedContent:
    """Fetch accessible article body text and metadata; degrade gracefully if restricted."""
    if not url or not url.startswith(("http://", "https://")):
        return ExtractedContent(text=fallback_text, image_url=None, author=None, is_limited=True)

    # Skip HTML extraction for binary/API URLs like GitHub repos or arXiv PDFs
    parsed = urlparse(url)
    if parsed.netloc.endswith("github.com") or url.endswith(".pdf"):
        return ExtractedContent(text=fallback_text, image_url=None, author=None, is_limited=False)

    allowed = await _is_allowed_by_robots(url)
    if not allowed:
        return ExtractedContent(text=fallback_text, image_url=None, author=None, is_limited=True)

    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; MyNewsBot/1.0; +https://mynews.local)",
        "Accept": "text/html,application/xhtml+xml",
    }
    try:
        async with httpx.AsyncClient(timeout=6.0, follow_redirects=True) as client:
            resp = await client.get(url, headers=headers)
            if resp.status_code in (401, 402, 403, 429) or resp.status_code >= 400:
                return ExtractedContent(text=fallback_text, image_url=None, author=None, is_limited=True)
            content_type = resp.headers.get("content-type", "")
            if "html" not in content_type.lower():
                return ExtractedContent(text=fallback_text, image_url=None, author=None, is_limited=True)
            html_body = resp.text
    except Exception as exc:
        logger.debug("Content extraction skipped for %s: %s", url, exc)
        return ExtractedContent(text=fallback_text, image_url=None, author=None, is_limited=bool(not fallback_text))

    soup = BeautifulSoup(html_body, "lxml")

    og_image = None
    og_tag = soup.find("meta", property="og:image") or soup.find("meta", attrs={"name": "twitter:image"})
    if og_tag and og_tag.get("content"):
        candidate = str(og_tag["content"]).strip()
        if candidate.startswith(("http://", "https://")):
            og_image = candidate

    author = None
    author_tag = soup.find("meta", attrs={"name": "author"})
    if author_tag and author_tag.get("content"):
        author = str(author_tag["content"]).strip()[:180]

    for tag in soup(["script", "style", "nav", "footer", "header", "aside", "noscript"]):
        tag.decompose()

    container = soup.find("article") or soup.find("main") or soup.body
    paragraphs = []
    if container:
        for p in container.find_all("p"):
            txt = " ".join(p.get_text(" ", strip=True).split())
            if len(txt) >= 45:
                paragraphs.append(txt)

    extracted = "\n\n".join(paragraphs[:25]).strip()
    lowered = extracted.lower()
    has_paywall = any(marker in lowered for marker in PAYWALL_MARKERS)

    if not extracted or len(extracted) < 180 or has_paywall:
        best_text = extracted if len(extracted) > len(fallback_text) else fallback_text
        return ExtractedContent(
            text=best_text,
            image_url=og_image,
            author=author,
            is_limited=True,
        )

    return ExtractedContent(
        text=extracted[:12000],
        image_url=og_image,
        author=author,
        is_limited=False,
    )
