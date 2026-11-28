"""Explainable personalized relevance scoring and feedback learning engine."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models.article import Article
from app.models.feedback import ArticleFeedback
from app.models.preference import UserPreference
from app.models.user import User


IMPORTANCE_WEIGHT = {
    "Critical": 14,
    "High": 11,
    "Medium": 7,
    "Low": 3,
}


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def calculate_relevance_score(
    article: Article,
    preference: Optional[UserPreference],
    user_feedback_map: Optional[Dict[int, str]] = None,
    hidden_topics: Optional[set[str]] = None,
) -> Tuple[int, List[str]]:
    """Compute an explainable 0-100 personalized relevance score separate from importance."""
    analysis = article.analysis
    category_name = article.category.name if article.category else "AI News"
    category_slug = article.category.slug if article.category else "ai-news"

    text_blob = " ".join(
        [
            article.title or "",
            article.excerpt or "",
            analysis.summary if analysis else "",
            " ".join(analysis.topics if analysis else []),
            " ".join(analysis.mentioned_companies if analysis else []),
            " ".join(analysis.mentioned_tools if analysis else []),
        ]
    ).lower()

    reasons: List[str] = []
    score = 22.0  # Baseline floor for curated tech/AI feed

    if preference:
        # Excluded topics / hidden topics check
        excluded = {t.lower() for t in (preference.excluded_topics or [])} | (hidden_topics or set())
        for ex in excluded:
            if ex and ex in text_blob:
                return 0, [f"Excluded topic: {ex}"]

        # Selected category match (+14)
        if category_slug in (preference.selected_categories or []):
            score += 14
            reasons.append(f"Matches your {category_name} feed")

        # Interest match (+up to 26)
        matched_interests: List[str] = []
        for interest in preference.interests or []:
            tokens = [t for t in interest.lower().split() if len(t) > 2]
            if interest.lower() in text_blob or (tokens and all(tok in text_blob for tok in tokens[:2])):
                matched_interests.append(interest)
        if matched_interests:
            score += min(26, 10 + len(matched_interests) * 6)
            reasons.append(f"Aligns with {', '.join(matched_interests[:2])}")

        # Followed companies (+up to 16)
        matched_companies = [
            c for c in (preference.followed_companies or [])
            if c.lower() in text_blob
        ]
        if matched_companies:
            score += min(16, 8 + len(matched_companies) * 4)
            reasons.append(f"Mentions {', '.join(matched_companies[:2])}")

        # Followed tools (+up to 16)
        matched_tools = [
            t for t in (preference.followed_tools or [])
            if t.lower() in text_blob
        ]
        if matched_tools:
            score += min(16, 8 + len(matched_tools) * 4)
            reasons.append(f"Covers {', '.join(matched_tools[:2])}")

        # Custom keywords (+up to 12)
        matched_kw = [
            kw for kw in (preference.custom_keywords or [])
            if kw.strip() and kw.lower() in text_blob
        ]
        if matched_kw:
            score += min(12, len(matched_kw) * 6)
            reasons.append(f"Keyword match: {', '.join(matched_kw[:2])}")

        # Learned topic weights from past user actions (+up to 12 / -12)
        weights = preference.topic_weights or {}
        learned_delta = 0.0
        for key, weight in weights.items():
            if key.lower() in text_blob or key.lower() == category_slug:
                learned_delta += float(weight)
        if learned_delta != 0:
            clamped = max(-12.0, min(12.0, learned_delta))
            score += clamped
            if clamped >= 3:
                reasons.append("Boosted by your reading & bookmark history")

    # Freshness (+up to 12)
    age_hours = max(0.0, (datetime.now(timezone.utc) - _ensure_utc(article.published_at)).total_seconds() / 3600.0)
    if age_hours <= 6:
        score += 12
        reasons.append("Published in the last 6 hours")
    elif age_hours <= 24:
        score += 9
    elif age_hours <= 72:
        score += 5
    else:
        score += 1

    # Source credibility (+up to 6)
    cred = article.source.credibility_score if article.source else 0.8
    score += cred * 6.0

    # User direct feedback on this article
    if user_feedback_map and article.id in user_feedback_map:
        fb = user_feedback_map[article.id]
        if fb == "relevant":
            score += 10
        elif fb == "not_relevant":
            score -= 25
        elif fb == "already_known":
            score -= 10
        elif fb == "hide_topic":
            return 0, ["Topic hidden by you"]

    final_score = int(round(max(5.0, min(99.0, score))))
    if not reasons:
        reasons.append(f"Curated from {article.source.name if article.source else 'verified source'}")
    return final_score, reasons[:3]


def apply_feedback_learning(
    db: Session,
    user: User,
    article: Article,
    feedback_type: str,
    topic: Optional[str] = None,
) -> None:
    """Gradually adjust user's learned topic_weights from interactions (never drastic single-step swings)."""
    pref = user.preference
    if not pref:
        return

    weights: Dict[str, float] = dict(pref.topic_weights or {})
    delta_map = {
        "relevant": 1.5,
        "bookmark": 1.2,
        "read": 0.6,
        "already_known": -0.5,
        "not_relevant": -1.5,
        "hide_topic": -4.0,
    }
    delta = delta_map.get(feedback_type, 0.0)
    if delta == 0.0:
        return

    keys_to_update: List[str] = []
    if article.category:
        keys_to_update.append(article.category.slug)
    if article.analysis:
        keys_to_update.extend((article.analysis.topics or [])[:3])
        keys_to_update.extend((article.analysis.mentioned_tools or [])[:2])
    if topic:
        keys_to_update.append(topic)

    for key in set(k.strip().lower() for k in keys_to_update if k and k.strip()):
        current = float(weights.get(key, 0.0))
        weights[key] = round(max(-10.0, min(10.0, current + delta)), 2)

    if feedback_type == "hide_topic" and topic:
        excluded = list(pref.excluded_topics or [])
        if topic.lower() not in {t.lower() for t in excluded}:
            excluded.append(topic)
            pref.excluded_topics = excluded

    pref.topic_weights = weights
    db.add(pref)


def build_personalized_why_read(article: Article, preference: Optional[UserPreference]) -> str:
    """Contextualize the article's why_read with user-specific angle if available."""
    base = article.analysis.why_read if article.analysis else f"Important update from {article.source.name}."
    if not preference or not article.analysis:
        return base

    role = (preference.role or "").lower()
    tools = article.analysis.mentioned_tools or []
    companies = article.analysis.mentioned_companies or []
    matched_tools = [t for t in tools if t in (preference.followed_tools or [])]
    matched_companies = [c for c in companies if c in (preference.followed_companies or [])]

    if matched_tools and matched_tools[0].lower() not in base.lower():
        return f"{base} Directly involves {matched_tools[0]}, which you follow."
    if matched_companies and matched_companies[0].lower() not in base.lower():
        return f"{base} Tracks {matched_companies[0]} from your followed organizations."
    if "product" in role and article.category and article.category.slug == "product-management":
        return f"{base} Tailored for your Product Management focus."
    return base
