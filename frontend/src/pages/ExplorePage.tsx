import React, { useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Filter, Search } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import type { ArticleCard as ArticleCardType, Category, PaginatedArticles } from "@/types/news";
import { TopNav } from "@/components/layout/TopNav";
import { MobileBottomNav } from "@/components/layout/MobileBottomNav";
import { ArticleCard } from "@/components/news/ArticleCard";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export function ExplorePage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const [q, setQ] = useState(searchParams.get("q") || "");
  const [category, setCategory] = useState(searchParams.get("category") || "");
  const [timeframe, setTimeframe] = useState(searchParams.get("timeframe") || "");
  const [importance, setImportance] = useState("");
  const [minRelevance, setMinRelevance] = useState("");
  const [breakingOnly, setBreakingOnly] = useState(false);
  const [savedOnly, setSavedOnly] = useState(false);
  const [sort, setSort] = useState<"relevance" | "latest" | "importance">("relevance");

  const { data: categories } = useQuery({
    queryKey: ["categories"],
    queryFn: async () => (await api.get<Category[]>("/categories")).data,
  });

  const { data, isLoading, refetch } = useQuery({
    queryKey: ["explore", q, category, timeframe, importance, minRelevance, breakingOnly, savedOnly, sort, user?.id],
    queryFn: async () => {
      const { data } = await api.get<PaginatedArticles>("/articles/search", {
        params: {
          q: q || undefined,
          category: category || undefined,
          timeframe: timeframe || undefined,
          importance: importance || undefined,
          min_relevance: minRelevance ? Number(minRelevance) : undefined,
          breaking_only: breakingOnly,
          saved_only: savedOnly,
          sort,
          page: 1,
          page_size: 25,
        },
      });
      return data;
    },
  });

  const handleToggleBookmark = async (article: ArticleCardType) => {
    if (!user) return navigate("/login");
    if (article.is_bookmarked) await api.delete(`/bookmarks/${article.id}`);
    else await api.post(`/bookmarks/${article.id}`);
    refetch();
  };

  const handleMarkRead = async (article: ArticleCardType) => {
    if (!user) return;
    await api.post(`/reading-history/${article.id}`);
    refetch();
  };

  const handleFeedback = async (
    article: ArticleCardType,
    feedbackType: "relevant" | "not_relevant" | "already_known" | "hide_topic",
    topic?: string
  ) => {
    if (!user) return navigate("/login");
    await api.post(`/articles/${article.id}/feedback`, { feedback_type: feedbackType, topic });
    refetch();
  };

  return (
    <div className="min-h-screen bg-background pb-20 lg:pb-10">
      <TopNav searchQuery={q} onSearchSubmit={(val) => setQ(val)} />

      <main className="mx-auto max-w-5xl px-3 pt-5 sm:px-5 space-y-5">
        <Card className="p-4 space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold">
            <Filter className="h-4 w-4 text-primary" />
            <span>Search &amp; Filter Intelligence</span>
          </div>

          <div className="grid gap-2.5 sm:grid-cols-2 md:grid-cols-4">
            <div className="relative sm:col-span-2">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Search title, AI tool, company, topic, publisher..."
                className="pl-9"
              />
            </div>

            <select
              aria-label="Filter by category"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="h-9 rounded-lg border border-input bg-background px-3 text-sm"
            >
              <option value="">All Categories</option>
              {(categories || []).map((c) => (
                <option key={c.slug} value={c.slug}>
                  {c.name}
                </option>
              ))}
            </select>

            <select
              aria-label="Filter by date"
              value={timeframe}
              onChange={(e) => setTimeframe(e.target.value)}
              className="h-9 rounded-lg border border-input bg-background px-3 text-sm"
            >
              <option value="">Any Date</option>
              <option value="today">Today</option>
              <option value="24h">Last 24 hours</option>
              <option value="7d">Last 7 days</option>
            </select>

            <select
              aria-label="Filter by importance"
              value={importance}
              onChange={(e) => setImportance(e.target.value)}
              className="h-9 rounded-lg border border-input bg-background px-3 text-sm"
            >
              <option value="">All Importance</option>
              <option value="Critical">Critical</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>

            <select
              aria-label="Filter by relevance"
              value={minRelevance}
              onChange={(e) => setMinRelevance(e.target.value)}
              className="h-9 rounded-lg border border-input bg-background px-3 text-sm"
            >
              <option value="">Any Relevance</option>
              <option value="75">75%+ Match</option>
              <option value="60">60%+ Match</option>
              <option value="40">40%+ Match</option>
            </select>

            <select
              aria-label="Sort results"
              value={sort}
              onChange={(e) => setSort(e.target.value as "relevance" | "latest" | "importance")}
              className="h-9 rounded-lg border border-input bg-background px-3 text-sm"
            >
              <option value="relevance">Most Relevant</option>
              <option value="latest">Latest First</option>
              <option value="importance">Most Important</option>
            </select>

            <div className="flex items-center gap-3 text-xs font-medium">
              <label className="flex items-center gap-1.5 cursor-pointer">
                <input
                  type="checkbox"
                  checked={breakingOnly}
                  onChange={(e) => setBreakingOnly(e.target.checked)}
                />
                <span>Breaking</span>
              </label>
              <label className="flex items-center gap-1.5 cursor-pointer">
                <input
                  type="checkbox"
                  checked={savedOnly}
                  onChange={(e) => setSavedOnly(e.target.checked)}
                />
                <span>Saved</span>
              </label>
            </div>
          </div>
        </Card>

        {isLoading ? (
          <div className="h-44 animate-pulse rounded-xl border border-border bg-card" />
        ) : !data || data.items.length === 0 ? (
          <Card className="p-8 text-center">
            <p className="text-sm font-bold">No matching articles</p>
            <Button
              size="sm"
              variant="outline"
              className="mt-3"
              onClick={() => {
                setQ("");
                setCategory("");
                setTimeframe("");
                setImportance("");
                setMinRelevance("");
                setBreakingOnly(false);
                setSavedOnly(false);
              }}
            >
              Clear filters
            </Button>
          </Card>
        ) : (
          <div className="space-y-3.5">
            <div className="text-xs text-muted-foreground">{data.total} matching stories</div>
            {data.items.map((art) => (
              <ArticleCard
                key={art.id}
                article={art}
                onToggleBookmark={handleToggleBookmark}
                onMarkRead={handleMarkRead}
                onFeedback={handleFeedback}
              />
            ))}
          </div>
        )}
      </main>

      <MobileBottomNav />
    </div>
  );
}
