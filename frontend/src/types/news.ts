export interface User {
  id: number;
  name: string;
  email: string;
  theme_preference: "light" | "dark";
  onboarding_completed: boolean;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: User;
}

export interface Category {
  id: number;
  name: string;
  slug: string;
  description: string;
  display_order: number;
}

export interface Source {
  id: number;
  name: string;
  source_url: string;
  source_type: string;
  credibility_score: number;
}

export interface ArticleCard {
  id: number;
  title: string;
  url: string;
  author?: string | null;
  image_url?: string | null;
  published_at: string;
  excerpt?: string | null;
  is_limited_content: boolean;
  category?: Category | null;
  source: Source;
  summary: string;
  why_read: string;
  importance: "Critical" | "High" | "Medium" | "Low" | string;
  novelty: string;
  is_breaking: boolean;
  breaking_reason?: string | null;
  relevance_score: number;
  relevance_reasons: string[];
  subcategories: string[];
  key_takeaways: string[];
  important_facts: string[];
  mentioned_tools: string[];
  mentioned_companies: string[];
  topics: string[];
  is_bookmarked: boolean;
  is_read: boolean;
  user_feedback?: string | null;
}

export interface ArticleDetail extends ArticleCard {
  content?: string | null;
  confidence: number;
  model_version: string;
  related_articles: ArticleCard[];
}

export interface PaginatedArticles {
  items: ArticleCard[];
  total: number;
  page: number;
  page_size: number;
  has_more: boolean;
}

export interface TrendingTopic {
  topic: string;
  count: number;
  category: string;
  momentum: string;
}

export interface TrendingTool {
  name: string;
  mentions: number;
  latest_article_id?: number | null;
}

export interface TrendingInsights {
  topics: TrendingTopic[];
  popular_tools: TrendingTool[];
  important_updates: ArticleCard[];
  weekly_highlights: ArticleCard[];
}

export interface NotificationSettings {
  notification_email: string;
  email_verified: boolean;
  daily_digest_enabled: boolean;
  digest_time: string;
  timezone: string;
  breaking_alerts_enabled: boolean;
  preferred_categories: string[];
  max_articles: number;
  frequency: "daily" | "weekdays" | "weekly";
  unsubscribed: boolean;
}

export interface UserPreference {
  role: string;
  experience_level: string;
  career_interests: string[];
  selected_categories: string[];
  interests: string[];
  followed_companies: string[];
  followed_tools: string[];
  custom_keywords: string[];
  excluded_topics: string[];
  notification_settings: NotificationSettings;
  onboarding_completed: boolean;
}

export interface NotificationRecord {
  id: number;
  article_id?: number | null;
  notification_type: string;
  subject: string;
  delivery_status: string;
  error_message?: string | null;
  sent_at?: string | null;
  created_at: string;
}

export interface AIExplainResponse {
  answer: string;
  used_sources: string[];
  provider: string;
  is_limited: boolean;
}
