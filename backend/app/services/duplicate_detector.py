"""Duplicate detection using canonical URLs and title similarity."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import re
from typing import Optional

from sqlalchemy.orm import Session

from app.models.article import Article
from app.utils.helpers import canonicalize_url, normalize_title, title_similarity


def is_duplicate_article(db: Session, url: str, title: str, similarity_threshold: float = 0.80) -> bool:
    """Return True if an article already exists by canonical URL or close recent headline."""
    canonical = canonicalize_url(url)
    if not canonical:
        return True

    existing = db.query(Article.id).filter(Article.canonical_url == canonical).first()
    if existing:
        return True

    cutoff = datetime.now(timezone.utc) - timedelta(days=7)
    recent_titles = (
        db.query(Article.title)
        .filter(Article.published_at >= cutoff)
        .order_by(Article.published_at.desc())
        .limit(250)
        .all()
    )
    for (other_title,) in recent_titles:
        if title_similarity(title, other_title) >= similarity_threshold:
            return True
    return False


def compute_breaking_cluster_key(title: str, mentioned_companies: list[str] | None = None) -> str:
    """Generate a normalized key to group developing stories on the same breaking event."""
    norm = normalize_title(title)
    stopwords = {
        "the", "a", "an", "and", "or", "for", "to", "of", "in", "on", "with", "by",
        "is", "are", "new", "announces", "launches", "releases", "introduces", "update",
    }
    tokens = [t for t in norm.split() if t not in stopwords and len(t) > 2]
    prefix = "-".join(tokens[:5])
    if mentioned_companies:
        comp = re.sub(r"[^a-z0-9]+", "", mentioned_companies[0].lower())
        if comp and comp not in prefix:
            prefix = f"{comp}-{prefix}"
    return prefix[:150] or "breaking-story"
