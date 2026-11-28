"""Tests for ranking, search, bookmarks, reading history, feedback, AI explain, and email deduplication."""
from __future__ import annotations

import asyncio

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.article import Article
from app.models.user import User
from app.services.email_service import render_daily_digest_html, send_daily_digest_for_user


def _auth_headers(client: TestClient, email: str = "reader@example.com") -> dict:
    res = client.post(
        "/api/auth/register",
        json={"name": "Reader", "email": email, "password": "Password123!"},
    )
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_feed_search_bookmarks_history_feedback_and_ai_explain(
    client: TestClient,
    seed_sample_articles: list[Article],
) -> None:
    headers = _auth_headers(client)

    feed = client.get("/api/articles?category=for-you", headers=headers)
    assert feed.status_code == 200
    assert feed.json()["total"] == 2

    breaking = client.get("/api/articles/breaking", headers=headers)
    assert breaking.status_code == 200
    assert len(breaking.json()) == 1
    assert breaking.json()[0]["is_breaking"] is True

    search = client.get("/api/articles/search?q=LangGraph", headers=headers)
    assert search.status_code == 200
    assert search.json()["total"] == 1

    art_id = seed_sample_articles[0].id
    bm = client.post(f"/api/bookmarks/{art_id}", headers=headers)
    assert bm.status_code == 201
    bms = client.get("/api/bookmarks", headers=headers)
    assert len(bms.json()) == 1

    rd = client.post(f"/api/reading-history/{art_id}", headers=headers)
    assert rd.status_code == 200
    hist = client.get("/api/reading-history", headers=headers)
    assert len(hist.json()) == 1

    fb = client.post(
        f"/api/articles/{art_id}/feedback",
        headers=headers,
        json={"feedback_type": "relevant"},
    )
    assert fb.status_code == 200

    explain = client.post(
        f"/api/ai/explain/{art_id}",
        headers=headers,
        json={"question": "Why should I read this?"},
    )
    assert explain.status_code == 200
    assert "Why this matters" in explain.json()["answer"]


def test_email_rendering_and_deduplication(
    client: TestClient,
    db_session: Session,
    seed_sample_articles: list[Article],
) -> None:
    headers = _auth_headers(client, "digest@example.com")
    verify = client.post(
        "/api/notifications/verify-email",
        headers=headers,
        json={"email": "digest@example.com"},
    )
    assert verify.status_code == 200
    assert verify.json()["email_verified"] is True

    user = db_session.query(User).filter(User.email == "digest@example.com").first()
    assert user is not None

    n1 = asyncio.run(send_daily_digest_for_user(db_session, user))
    n2 = asyncio.run(send_daily_digest_for_user(db_session, user))
    # Same-day deduplication returns the existing Notification row
    assert n1.id == n2.id

    feed_items = client.get("/api/articles?category=for-you", headers=headers).json()["items"]
    assert len(feed_items) >= 1
    from app.schemas.article import ArticleCardOut
    cards = [ArticleCardOut.model_validate(item) for item in feed_items]
    html_out = render_daily_digest_html("Reader", cards, [c for c in cards if c.is_breaking])
    assert "MyNews" in html_out
    assert "Why you should read this" in html_out
