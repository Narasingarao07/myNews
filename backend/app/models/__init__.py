"""Export all ORM models for metadata registration and Alembic discovery."""
from app.models.user import User
from app.models.category import Category
from app.models.source import NewsSource
from app.models.article import Article, ArticleAnalysis
from app.models.preference import UserPreference
from app.models.bookmark import Bookmark
from app.models.reading_history import ReadingHistory
from app.models.feedback import ArticleFeedback
from app.models.notification import Notification

__all__ = [
    "User",
    "Category",
    "NewsSource",
    "Article",
    "ArticleAnalysis",
    "UserPreference",
    "Bookmark",
    "ReadingHistory",
    "ArticleFeedback",
    "Notification",
]
