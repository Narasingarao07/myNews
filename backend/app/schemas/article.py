"""Article, Category, Trending, Feedback, and AI chat schemas."""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class CategoryOut(BaseModel):
    id: int
    name: str
    slug: str
    description: str
    display_order: int

    model_config = {"from_attributes": True}


class SourceOut(BaseModel):
    id: int
    name: str
    source_url: str
    source_type: str
    credibility_score: float

    model_config = {"from_attributes": True}


class ArticleAnalysisOut(BaseModel):
    summary: str
    why_read: str
    importance: str
    novelty: str
    subcategories: List[str] = Field(default_factory=list)
    key_takeaways: List[str] = Field(default_factory=list)
    important_facts: List[str] = Field(default_factory=list)
    mentioned_tools: List[str] = Field(default_factory=list)
    mentioned_companies: List[str] = Field(default_factory=list)
    topics: List[str] = Field(default_factory=list)
    is_breaking: bool = False
    breaking_reason: Optional[str] = None
    confidence: float = 0.75
    model_version: str = "heuristic-v1"


class ArticleCardOut(BaseModel):
    id: int
    title: str
    url: str
    author: Optional[str] = None
    image_url: Optional[str] = None
    published_at: datetime
    excerpt: Optional[str] = None
    is_limited_content: bool = False
    category: Optional[CategoryOut] = None
    source: SourceOut
    summary: str
    why_read: str
    importance: str
    novelty: str
    is_breaking: bool
    breaking_reason: Optional[str] = None
    relevance_score: int
    relevance_reasons: List[str] = Field(default_factory=list)
    subcategories: List[str] = Field(default_factory=list)
    key_takeaways: List[str] = Field(default_factory=list)
    important_facts: List[str] = Field(default_factory=list)
    mentioned_tools: List[str] = Field(default_factory=list)
    mentioned_companies: List[str] = Field(default_factory=list)
    topics: List[str] = Field(default_factory=list)
    is_bookmarked: bool = False
    is_read: bool = False
    user_feedback: Optional[str] = None


class ArticleDetailOut(ArticleCardOut):
    content: Optional[str] = None
    confidence: float = 0.75
    model_version: str = "heuristic-v1"
    related_articles: List[ArticleCardOut] = Field(default_factory=list)


class PaginatedArticlesOut(BaseModel):
    items: List[ArticleCardOut]
    total: int
    page: int
    page_size: int
    has_more: bool


class FeedbackCreate(BaseModel):
    feedback_type: str = Field(pattern="^(relevant|not_relevant|already_known|hide_topic)$")
    topic: Optional[str] = None


class TrendingTopicOut(BaseModel):
    topic: str
    count: int
    category: str
    momentum: str


class TrendingToolOut(BaseModel):
    name: str
    mentions: int
    latest_article_id: Optional[int] = None


class TrendingResponseOut(BaseModel):
    topics: List[TrendingTopicOut]
    popular_tools: List[TrendingToolOut]
    important_updates: List[ArticleCardOut]
    weekly_highlights: List[ArticleCardOut]


class AIExplainRequest(BaseModel):
    question: Optional[str] = Field(default=None, max_length=1000)


class AIChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    article_id: Optional[int] = None


class AIExplainResponse(BaseModel):
    answer: str
    used_sources: List[str] = Field(default_factory=list)
    provider: str = "extractive"
    is_limited: bool = False
