"""Pytest fixtures for isolated MyNews backend API and service tests."""
from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

os.environ["ENVIRONMENT"] = "test"
os.environ["ENABLE_SCHEDULER"] = "false"
os.environ["GEMINI_API_KEY"] = ""
os.environ["OPENAI_API_KEY"] = ""
os.environ["RESEND_API_KEY"] = ""

from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.article import Article, ArticleAnalysis  # noqa: E402
from app.models.category import Category  # noqa: E402
from app.models.source import NewsSource  # noqa: E402
from app.services.news_collector import ensure_seed_categories_and_sources  # noqa: E402

TEST_DB_URL = "sqlite:///./test_mynews.db"
test_engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(autouse=True)
def reset_database() -> Generator[None, None, None]:
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    session = TestingSessionLocal()
    try:
        ensure_seed_categories_and_sources(session)
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def seed_sample_articles(db_session: Session) -> list[Article]:
    source = db_session.query(NewsSource).first()
    cat_agentic = db_session.query(Category).filter(Category.slug == "agentic-ai").first()
    cat_pm = db_session.query(Category).filter(Category.slug == "product-management").first()
    assert source is not None and cat_agentic is not None and cat_pm is not None

    a1 = Article(
        title="OpenAI introduces autonomous coding agent workflows in LangGraph",
        url="https://openai.com/news/agentic-coding-workflows",
        canonical_url="https://openai.com/news/agentic-coding-workflows",
        source_id=source.id,
        author="OpenAI Team",
        published_at=datetime.now(timezone.utc),
        content="OpenAI and LangGraph introduced new multi-step tool-calling patterns for autonomous AI agents.",
        excerpt="New multi-step tool-calling patterns for autonomous AI agents.",
        category_id=cat_agentic.id,
        processing_status="analyzed",
    )
    a2 = Article(
        title="Product Discovery Frameworks for Generative AI Teams",
        url="https://www.mindtheproduct.com/ai-product-discovery-frameworks",
        canonical_url="https://mindtheproduct.com/ai-product-discovery-frameworks",
        source_id=source.id,
        author="PM Editorial",
        published_at=datetime.now(timezone.utc),
        content="How product managers run rapid prototypes and evals during AI product discovery.",
        excerpt="Running rapid prototypes and evals during AI product discovery.",
        category_id=cat_pm.id,
        processing_status="analyzed",
    )
    db_session.add_all([a1, a2])
    db_session.flush()

    db_session.add_all(
        [
            ArticleAnalysis(
                article_id=a1.id,
                summary="OpenAI detailed new agentic coding workflows integrating LangGraph.",
                why_read="Helps you design reliable multi-step AI agent pipelines.",
                importance="Critical",
                novelty="New Announcement",
                subcategories=["Agentic AI", "AI Tools"],
                key_takeaways=["Structured tool-use reduces failure rates"],
                important_facts=["Supports multi-agent handoffs"],
                mentioned_tools=["LangGraph", "ChatGPT"],
                mentioned_companies=["OpenAI"],
                topics=["Agentic AI", "AI Agents", "LangGraph"],
                is_breaking=True,
                breaking_reason="Major release announcement",
                breaking_cluster_key="openai-agentic-coding-workflows",
                confidence=0.91,
                model_version="extractive-v1",
            ),
            ArticleAnalysis(
                article_id=a2.id,
                summary="A practical guide to AI product discovery and user evaluation loops.",
                why_read="Sharpen your AI Product Management discovery process.",
                importance="High",
                novelty="Industry Guide",
                subcategories=["Product Management"],
                key_takeaways=["Pair user interviews with prompt evals"],
                important_facts=["Covers 5 discovery metrics"],
                mentioned_tools=["Cursor"],
                mentioned_companies=[],
                topics=["Product Discovery", "Product Strategy"],
                is_breaking=False,
                confidence=0.84,
                model_version="extractive-v1",
            ),
        ]
    )
    db_session.commit()
    return [a1, a2]
