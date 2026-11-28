import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarDays, Clock, MessageSquareText, Moon, RefreshCw, Sparkles, Star } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import type {
  ArticleCard as ArticleCardType,
  Category,
  PaginatedArticles,
  TrendingInsights,
} from "@/types/news";
import { TopNav } from "@/components/layout/TopNav";
import { CategoryStrip } from "@/components/layout/CategoryStrip";
import { LeftSidebar } from "@/components/layout/LeftSidebar";
import { RightSidebar } from "@/components/layout/RightSidebar";
import { MobileBottomNav } from "@/components/layout/MobileBottomNav";
import { ArticleCard } from "@/components/news/ArticleCard";
import { BreakingSection } from "@/components/news/BreakingSection";
import { AskYourNewsModal } from "@/components/news/AskYourNewsModal";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

export function HomePage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();
  const initialCat = searchParams.get("category") || "for-you";

  const [activeCategory, setActiveCategory] = useState(initialCat);
  const [searchQuery, setSearchQuery] = useState("");
  const [page, setPage] = useState(1);
  const [allItems, setAllItems] = useState<ArticleCardType[]>([]);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [askOpen, setAskOpen] = useState(false);
  const [statusBanner, setStatusBanner] = useState<string | null>(null);

  useEffect(() => {
    const paramCat = searchParams.get("category") || "for-you";
    setActiveCategory(paramCat);
    setPage(1);
  }, [searchParams]);

  const { data: categories } = useQuery({
    queryKey: ["categories"],
    queryFn: async () => (await api.get<Category[]>("/categories")).data,
  });

  const {
    data: feedData,
    isLoading,
    isError,
    refetch,
  } = useQuery({
    queryKey: ["feed", activeCategory, searchQuery, page, user?.id],
    queryFn: async () => {
      const { data } = await api.get<PaginatedArticles>("/articles", {
        params: {
          category: activeCategory,
          q: searchQuery || undefined,
          page,
          page_size: 12,
          sort: activeCategory === "breaking" ? "latest" : "relevance",
        },
      });
      return data;
    },
  });

  useEffect(() => {
    if (!feedData) return;
    if (page === 1) {
      setAllItems(feedData.items);
    } else {
      setAllItems((prev) => {
        const ids = new Set(prev.map((a) => a.id));
        return [...prev, ...feedData.items.filter((a) => !ids.has(a.id))];
      });
    }
  }, [feedData, page]);

  const { data: breakingNews } = useQuery({
    queryKey: ["breaking", user?.id],
    queryFn: async () => (await api.get<ArticleCardType[]>("/articles/breaking", { params: { limit: 4 } })).data,
  });

  const { data: todayTop } = useQuery({
    queryKey: ["today", user?.id],
    queryFn: async () => (await api.get<ArticleCardType[]>("/articles/today", { params: { limit: 4 } })).data,
  });

  const { data: recommended } = useQuery({
    queryKey: ["recommended", user?.id],
    queryFn: async () => (await api.get<ArticleCardType[]>("/articles/recommended", { params: { limit: 4 } })).data,
  });

  const { data: trending } = useQuery({
    queryKey: ["trending", user?.id],
    queryFn: async () => (await api.get<TrendingInsights>("/trending")).data,
  });

  const handleCategoryChange = (slug: string) => {
    setActiveCategory(slug);
    setPage(1);
    setSearchParams({ category: slug });
  };

  const handleRefreshNews = async () => {
    if (!user) {
      navigate("/login");
      return;
    }
    setIsRefreshing(true);
    setStatusBanner("Fetching latest articles from AI, Tech, Product Management, arXiv & GitHub...");
    try {
      await api.post("/articles/refresh");
      setTimeout(async () => {
        await queryClient.invalidateQueries({ queryKey: ["feed"] });
        await queryClient.invalidateQueries({ queryKey: ["breaking"] });
        await queryClient.invalidateQueries({ queryKey: ["today"] });
        await queryClient.invalidateQueries({ queryKey: ["trending"] });
        setIsRefreshing(false);
        setStatusBanner("Feed updated with latest stories.");
        setTimeout(() => setStatusBanner(null), 4000);
      }, 3000);
    } catch {
      setIsRefreshing(false);
      setStatusBanner("Could not trigger refresh. Please try again.");
    }
  };

  const handleToggleBookmark = async (article: ArticleCardType) => {
    if (!user) return navigate("/login");
    if (article.is_bookmarked) {
      await api.delete(`/bookmarks/${article.id}`);
    } else {
      await api.post(`/bookmarks/${article.id}`);
    }
    setAllItems((prev) =>
      prev.map((a) => (a.id === article.id ? { ...a, is_bookmarked: !a.is_bookmarked } : a))
    );
    queryClient.invalidateQueries({ queryKey: ["bookmarks"] });
  };

  const handleMarkRead = async (article: ArticleCardType) => {
    if (!user) return;
    await api.post(`/reading-history/${article.id}`);
    setAllItems((prev) => prev.map((a) => (a.id === article.id ? { ...a, is_read: true } : a)));
  };

  const handleFeedback = async (
    article: ArticleCardType,
    feedbackType: "relevant" | "not_relevant" | "already_known" | "hide_topic",
    topic?: string
  ) => {
    if (!user) return navigate("/login");
    await api.post(`/articles/${article.id}/feedback`, { feedback_type: feedbackType, topic });
    if (feedbackType === "hide_topic") {
      setAllItems((prev) => prev.filter((a) => a.id !== article.id));
    } else {
      setAllItems((prev) =>
        prev.map((a) => (a.id === article.id ? { ...a, user_feedback: feedbackType } : a))
      );
    }
  };

  return (
    <div className="min-h-screen bg-background pb-20 lg:pb-8">
      <TopNav
        searchQuery={searchQuery}
        onSearchSubmit={(q) => {
          setSearchQuery(q);
          setPage(1);
        }}
        onRefreshNews={handleRefreshNews}
        isRefreshing={isRefreshing}
      />

      <CategoryStrip
        categories={categories}
        activeSlug={activeCategory}
        onSelect={handleCategoryChange}
      />

      <main className="mx-auto flex max-w-7xl gap-6 px-3 pt-4 sm:px-5">
        <LeftSidebar
          activeCategory={activeCategory}
          onSelectCategory={handleCategoryChange}
          onOpenAskNews={() => (user ? setAskOpen(true) : navigate("/login"))}
        />

        <div className="min-w-0 flex-1 space-y-5">
          {!user && (
            <Card className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-primary/25 bg-accent/50 p-4">
              <div>
                <h1 className="text-sm font-bold text-foreground">
                  Welcome to MyNews – Your Personalized AI News Hub
                </h1>
                <p className="text-xs text-muted-foreground">
                  Sign in or complete quick onboarding to get personalized relevance scores, bookmarks, and daily digests.
                </p>
              </div>
              <div className="flex shrink-0 gap-2">
                <Button size="sm" variant="outline" asChild>
                  <Link to="/login">Sign in</Link>
                </Button>
                <Button size="sm" asChild>
                  <Link to="/register">Personalize Feed</Link>
                </Button>
              </div>
            </Card>
          )}

          {statusBanner && (
            <div className="rounded-lg border border-primary/25 bg-accent px-3.5 py-2 text-xs font-medium text-accent-foreground">
              {statusBanner}
            </div>
          )}

          {/* Daily digest info strip — shown on "For You" with no search */}
          {activeCategory === "for-you" && !searchQuery && (
            <div className="flex items-center gap-2 rounded-lg border border-border bg-secondary/40 px-3.5 py-2 text-xs text-muted-foreground">
              <Moon className="h-3.5 w-3.5 shrink-0 text-primary" />
              <span>
                Your news refreshes every night at{" "}
                <span className="font-semibold text-foreground">10:00 PM IST</span>.
                Browse today's stories anytime — the feed stays until tomorrow's digest.
              </span>
              <Clock className="h-3.5 w-3.5 shrink-0 ml-auto text-muted-foreground/60" />
            </div>
          )}

          {/* Breaking News Section near top of homepage */}
          {activeCategory === "for-you" && !searchQuery && breakingNews && breakingNews.length > 0 && (
            <BreakingSection articles={breakingNews} />
          )}

          {/* Today's Top Stories & Recommended strips */}
          {activeCategory === "for-you" && !searchQuery && todayTop && todayTop.length > 0 && (
            <section aria-label="Today's Top Stories" className="space-y-2.5">
              <div className="flex items-center justify-between">
                <h2 className="flex items-center gap-1.5 text-sm font-bold">
                  <CalendarDays className="h-4 w-4 text-primary" />
                  <span>Today&apos;s Top Stories</span>
                </h2>
                <Link to="/explore?timeframe=today" className="text-xs font-semibold text-primary hover:underline">
                  Explore today
                </Link>
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                {todayTop.slice(0, 2).map((art) => (
                  <ArticleCard
                    key={`today-${art.id}`}
                    article={art}
                    variant="compact"
                    onToggleBookmark={handleToggleBookmark}
                    onMarkRead={handleMarkRead}
                    onFeedback={handleFeedback}
                  />
                ))}
              </div>
            </section>
          )}

          {/* Main Personalized News Feed */}
          <section aria-label="Main news feed" className="space-y-3.5">
            <div className="flex items-center justify-between">
              <h2 className="flex items-center gap-1.5 text-base font-extrabold tracking-tight">
                <Sparkles className="h-4 w-4 text-primary" />
                <span>
                  {searchQuery
                    ? `Results for "${searchQuery}"`
                    : categories?.find((c) => c.slug === activeCategory)?.name || "For You"}
                </span>
              </h2>
              <div className="flex items-center gap-2">
                {user && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setAskOpen(true)}
                    className="lg:hidden h-8 text-xs rounded-full"
                  >
                    <MessageSquareText className="h-3.5 w-3.5" />
                    <span>Ask News</span>
                  </Button>
                )}
                {feedData && (
                  <span className="text-xs text-muted-foreground">{feedData.total} stories</span>
                )}
              </div>
            </div>

            {isLoading && page === 1 ? (
              <div className="space-y-3">
                {[1, 2, 3].map((n) => (
                  <div key={n} className="h-44 animate-pulse rounded-xl border border-border bg-card p-4" />
                ))}
              </div>
            ) : isError ? (
              <Card className="p-6 text-center">
                <p className="text-sm font-semibold">Unable to load news feed.</p>
                <p className="mt-1 text-xs text-muted-foreground">Make sure the backend API server is running.</p>
                <Button size="sm" onClick={() => refetch()} className="mt-3">
                  Retry
                </Button>
              </Card>
            ) : allItems.length === 0 ? (
              <Card className="p-8 text-center">
                <p className="text-sm font-bold">No stories collected yet.</p>
                <p className="mt-1 text-xs text-muted-foreground">
                  Your first nightly digest runs tonight at <strong>10:00 PM IST</strong>.
                  You can also trigger an immediate collection below.
                </p>
                {user && (
                  <Button size="sm" onClick={handleRefreshNews} disabled={isRefreshing} className="mt-4 gap-1.5">
                    <RefreshCw className={`h-3.5 w-3.5 ${isRefreshing ? "animate-spin" : ""}`} />
                    <span>Collect Now</span>
                  </Button>
                )}
              </Card>
            ) : (
              <div className="space-y-3.5">
                {allItems.map((article, idx) => (
                  <ArticleCard
                    key={article.id}
                    article={article}
                    variant={idx === 0 ? "featured" : idx % 5 === 4 ? "compact" : "standard"}
                    onToggleBookmark={handleToggleBookmark}
                    onMarkRead={handleMarkRead}
                    onFeedback={handleFeedback}
                  />
                ))}

                {feedData?.has_more && (
                  <div className="pt-2 text-center">
                    <Button variant="outline" onClick={() => setPage((p) => p + 1)} className="rounded-full px-6">
                      Load more stories
                    </Button>
                  </div>
                )}
              </div>
            )}
          </section>

          {/* Recommended For You */}
          {activeCategory === "for-you" && recommended && recommended.length > 0 && (
            <section aria-label="Recommended For You" className="space-y-2.5 pt-2">
              <h2 className="flex items-center gap-1.5 text-sm font-bold">
                <Star className="h-4 w-4 text-amber-500" />
                <span>Recommended For You</span>
              </h2>
              <div className="grid gap-3 sm:grid-cols-2">
                {recommended.slice(0, 4).map((art) => (
                  <ArticleCard
                    key={`rec-${art.id}`}
                    article={art}
                    variant="recommended"
                    onToggleBookmark={handleToggleBookmark}
                    onMarkRead={handleMarkRead}
                    onFeedback={handleFeedback}
                  />
                ))}
              </div>
            </section>
          )}
        </div>

        <RightSidebar
          trending={trending}
          onSelectTopic={(topic) => {
            setSearchQuery(topic);
            setPage(1);
          }}
        />
      </main>

      <MobileBottomNav />
      <AskYourNewsModal open={askOpen} onClose={() => setAskOpen(false)} />
    </div>
  );
}
