"""Automated News Collection Engine with seeding of real RSS, arXiv, GitHub, and HN sources."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List

from sqlalchemy.orm import Session

from app.integrations.arxiv import fetch_arxiv_papers
from app.integrations.github import fetch_github_trending_ai
from app.integrations.product_hunt import fetch_hacker_news_ai, fetch_product_hunt_feed
from app.integrations.rss import RawArticleItem, fetch_rss_feed
from app.models.article import Article, ArticleAnalysis
from app.models.category import Category
from app.models.source import NewsSource
from app.services.ai_analyzer import CATEGORY_SLUG_MAP, analyze_article_with_ai
from app.services.content_extractor import extract_article_content
from app.services.duplicate_detector import is_duplicate_article
from app.utils.helpers import canonicalize_url
from app.utils.logging import logger

DEFAULT_CATEGORIES = [
    ("For You", "for-you", "Personalized AI & Product Management intelligence feed", 1),
    ("Breaking", "breaking", "High-impact breaking announcements across AI and tech", 2),
    ("AI News", "ai-news", "Artificial Intelligence and Generative AI announcements", 3),
    ("AI Tools", "ai-tools", "AI developer tools, platforms, and open-source utilities", 4),
    ("Agentic AI", "agentic-ai", "Autonomous AI agents, MCP, and multi-agent frameworks", 5),
    ("Product Management", "product-management", "Product strategy, discovery, and AI product craft", 6),
    ("Startups", "startups", "AI startups, launches, and venture milestones", 7),
    ("Research", "research", "AI research papers, benchmarks, and technical innovations", 8),
    ("Technology", "technology", "Software engineering, cloud, and hardware infrastructure", 9),
    ("Business Strategies", "business-strategies", "Industry strategy, partnerships, and market shifts", 10),
]

DEFAULT_SOURCES = [
    # AI & Tech
    ("OpenAI Blog", "https://openai.com/news", "https://openai.com/news/rss.xml", "rss", "ai-news", 0.96),
    ("Google DeepMind", "https://deepmind.google/discover/blog/", "https://deepmind.google/blog/rss.xml", "rss", "ai-news", 0.96),
    ("Hugging Face Blog", "https://huggingface.co/blog", "https://huggingface.co/blog/feed.xml", "rss", "ai-tools", 0.93),
    ("Microsoft Blog", "https://blogs.microsoft.com/", "https://blogs.microsoft.com/feed/", "rss", "ai-news", 0.92),
    ("NVIDIA Blog", "https://blogs.nvidia.com", "https://blogs.nvidia.com/feed/", "rss", "technology", 0.92),
    ("TechCrunch AI", "https://techcrunch.com/category/artificial-intelligence/", "https://techcrunch.com/category/artificial-intelligence/feed/", "rss", "startups", 0.88),
    ("The Verge AI", "https://www.theverge.com/ai-artificial-intelligence", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml", "rss", "ai-news", 0.86),
    ("MIT Technology Review", "https://www.technologyreview.com", "https://www.technologyreview.com/feed/", "rss", "technology", 0.94),
    ("Hacker News", "https://news.ycombinator.com", "https://hn.algolia.com/api/v1/search?tags=front_page", "hackernews", "technology", 0.82),
    ("GitHub AI Repositories", "https://github.com/trending", "https://api.github.com/search/repositories", "github", "ai-tools", 0.87),
    # Product Management
    ("Mind the Product", "https://www.mindtheproduct.com", "https://www.mindtheproduct.com/feed/", "rss", "product-management", 0.88),
    ("Product Coalition", "https://productcoalition.com", "https://productcoalition.com/feed", "rss", "product-management", 0.82),
    ("First Round Review", "https://review.firstround.com", "https://review.firstround.com/feed.xml", "rss", "product-management", 0.90),
    ("Product School", "https://productschool.com/blog", "https://productschool.com/blog/feed", "rss", "product-management", 0.84),
    # Research & Tools
    ("arXiv AI Research", "https://arxiv.org/list/cs.AI/recent", "https://export.arxiv.org/api/query", "arxiv", "research", 0.95),
    ("Product Hunt", "https://www.producthunt.com", "https://www.producthunt.com/feed", "product_hunt", "ai-tools", 0.80),
]


def ensure_seed_categories_and_sources(db: Session) -> Dict[str, Category]:
    """Ensure standard MyNews categories and real news sources exist in the database."""
    existing_cats = {c.slug: c for c in db.query(Category).all()}
    for name, slug, desc, order in DEFAULT_CATEGORIES:
        if slug not in existing_cats:
            cat = Category(name=name, slug=slug, description=desc, display_order=order)
            db.add(cat)
            db.flush()
            existing_cats[slug] = cat

    existing_sources = {s.name: s for s in db.query(NewsSource).all()}
    for name, src_url, rss_url, src_type, cat_slug, cred in DEFAULT_SOURCES:
        if name not in existing_sources:
            src = NewsSource(
                name=name,
                source_url=src_url,
                rss_url=rss_url,
                source_type=src_type,
                default_category_slug=cat_slug,
                enabled=True,
                credibility_score=cred,
            )
            db.add(src)
    db.commit()
    return {c.slug: c for c in db.query(Category).all()}


async def _fetch_from_source(source: NewsSource, max_items_per_source: int = 8) -> List[RawArticleItem]:
    if source.source_type == "arxiv":
        return await fetch_arxiv_papers(max_results=max_items_per_source)
    if source.source_type == "github":
        return await fetch_github_trending_ai(max_items=max_items_per_source)
    if source.source_type == "hackernews":
        return await fetch_hacker_news_ai(max_items=max_items_per_source)
    if source.source_type == "product_hunt":
        return await fetch_product_hunt_feed(source.rss_url, max_items=max_items_per_source)
    return await fetch_rss_feed(source.rss_url, max_items=max_items_per_source)


async def collect_and_analyze_news(
    db: Session,
    max_items_per_source: int = 6,
    max_total_new: int = 35,
    extract_full_text: bool = True,
) -> Dict[str, int]:
    """Fetch real articles from enabled sources, deduplicate, extract content, and run AI analysis."""
    categories_by_slug = ensure_seed_categories_and_sources(db)
    sources = db.query(NewsSource).filter(NewsSource.enabled.is_(True)).all()

    fetched_count = 0
    stored_count = 0
    skipped_duplicates = 0
    analyzed_count = 0
    breaking_count = 0

    for source in sources:
        if stored_count >= max_total_new:
            break
        raw_items = await _fetch_from_source(source, max_items_per_source=max_items_per_source)
        source.last_fetched_at = datetime.now(timezone.utc)
        db.add(source)

        for item in raw_items:
            if stored_count >= max_total_new:
                break
            fetched_count += 1
            canonical = canonicalize_url(item.url)
            if not canonical or is_duplicate_article(db, canonical, item.title):
                skipped_duplicates += 1
                continue

            full_text = item.raw_content
            image_url = item.image_url
            author = item.author
            is_limited = False

            if extract_full_text:
                extracted = await extract_article_content(item.url, fallback_text=item.raw_content)
                if extracted.text and len(extracted.text) > len(full_text):
                    full_text = extracted.text
                if not image_url and extracted.image_url:
                    image_url = extracted.image_url
                if not author and extracted.author:
                    author = extracted.author
                is_limited = extracted.is_limited
            elif not full_text or len(full_text) < 120:
                is_limited = True

            default_cat = categories_by_slug.get(source.default_category_slug) or categories_by_slug.get("ai-news")
            article = Article(
                title=item.title[:490],
                url=item.url[:990],
                canonical_url=canonical[:990],
                source_id=source.id,
                author=author[:190] if author else None,
                image_url=image_url[:990] if image_url else None,
                published_at=item.published_at,
                content=full_text,
                excerpt=(item.excerpt or full_text[:350])[:1000],
                is_limited_content=is_limited,
                category_id=default_cat.id if default_cat else None,
                processing_status="pending",
            )
            db.add(article)
            db.flush()
            stored_count += 1

            try:
                ai_result = await analyze_article_with_ai(
                    title=article.title,
                    content=article.content or "",
                    excerpt=article.excerpt or "",
                    source_name=source.name,
                    source_credibility=source.credibility_score,
                    default_category_slug=source.default_category_slug,
                    is_limited=is_limited,
                )

                # Prevent duplicate breaking alerts for same developing cluster in last 24h
                is_breaking = ai_result.is_breaking
                if is_breaking and ai_result.breaking_cluster_key:
                    existing_cluster = (
                        db.query(ArticleAnalysis.id)
                        .filter(
                            ArticleAnalysis.is_breaking.is_(True),
                            ArticleAnalysis.breaking_cluster_key == ai_result.breaking_cluster_key,
                        )
                        .first()
                    )
                    if existing_cluster:
                        is_breaking = False

                cat_slug = CATEGORY_SLUG_MAP.get(ai_result.category, source.default_category_slug)
                if cat_slug in categories_by_slug:
                    article.category_id = categories_by_slug[cat_slug].id

                analysis = ArticleAnalysis(
                    article_id=article.id,
                    summary=ai_result.summary,
                    why_read=ai_result.why_read,
                    importance=ai_result.importance,
                    novelty=ai_result.novelty,
                    subcategories=ai_result.subcategories,
                    key_takeaways=ai_result.key_takeaways,
                    important_facts=ai_result.important_facts,
                    mentioned_tools=ai_result.mentioned_tools,
                    mentioned_companies=ai_result.mentioned_companies,
                    topics=ai_result.topics,
                    is_breaking=is_breaking,
                    breaking_reason=ai_result.breaking_reason if is_breaking else None,
                    breaking_cluster_key=ai_result.breaking_cluster_key,
                    confidence=ai_result.confidence,
                    model_version=ai_result.model_version,
                )
                db.add(analysis)
                article.processing_status = "analyzed"
                analyzed_count += 1
                if is_breaking:
                    breaking_count += 1
            except Exception as exc:
                logger.error("Failed AI analysis for article %s: %s", article.id, exc)
                article.processing_status = "failed"

            db.commit()

    db.commit()
    return {
        "fetched": fetched_count,
        "stored": stored_count,
        "skipped_duplicates": skipped_duplicates,
        "analyzed": analyzed_count,
        "breaking": breaking_count,
    }
