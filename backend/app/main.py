"""MyNews FastAPI application entry point."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.api import (
    ai_chat,
    articles,
    auth,
    bookmarks,
    categories,
    cron,
    feedback,
    notifications,
    preferences,
    search,
    users,
)
from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.models.article import Article
from app.services.news_collector import ensure_seed_categories_and_sources
from app.utils.logging import logger, setup_logging
from app.workers.scheduler import start_scheduler, stop_scheduler
from app.workers.tasks import trigger_collection_job

settings = get_settings()
setup_logging(settings.debug)
limiter = Limiter(key_func=get_remote_address, default_limits=["180/minute"])


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure tables & seed categories/sources exist on startup
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        ensure_seed_categories_and_sources(db)
        article_count = db.query(Article.id).count()
    finally:
        db.close()

    if article_count == 0 and settings.environment != "test":
        logger.info("Database has 0 articles; triggering initial real news collection in background.")
        trigger_collection_job()

    if settings.environment != "test":
        start_scheduler()

    yield

    if settings.environment != "test":
        stop_scheduler()


app = FastAPI(
    title="MyNews – A Personalized AI News Hub API",
    version="1.0.0",
    description="AI-powered news aggregation, relevance scoring, breaking news detection, and personalized digest API.",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s: %s", request.url.path, exc)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/health", tags=["System"])
def health_check() -> dict:
    return {"status": "ok", "app": settings.app_name, "environment": settings.environment}


app.include_router(auth.router, prefix="/api")
app.include_router(users.router, prefix="/api")
app.include_router(categories.router, prefix="/api")
app.include_router(articles.router, prefix="/api")
app.include_router(preferences.router, prefix="/api")
app.include_router(bookmarks.router, prefix="/api")
app.include_router(feedback.router, prefix="/api")
app.include_router(search.router, prefix="/api")
app.include_router(notifications.router, prefix="/api")
app.include_router(ai_chat.router, prefix="/api")
app.include_router(cron.router, prefix="/api")
