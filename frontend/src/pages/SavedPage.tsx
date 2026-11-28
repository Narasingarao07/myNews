import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bookmark, History } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import type { ArticleCard as ArticleCardType } from "@/types/news";
import { TopNav } from "@/components/layout/TopNav";
import { LeftSidebar } from "@/components/layout/LeftSidebar";
import { MobileBottomNav } from "@/components/layout/MobileBottomNav";
import { ArticleCard } from "@/components/news/ArticleCard";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

export function SavedPage() {
  const { user } = useAuth();
  const location = useLocation();
  const queryClient = useQueryClient();
  const [tab, setTab] = useState<"saved" | "history">(
    location.pathname === "/history" ? "history" : "saved"
  );

  const { data: bookmarks, isLoading: loadingBookmarks } = useQuery({
    queryKey: ["bookmarks", user?.id],
    queryFn: async () => (await api.get<ArticleCardType[]>("/bookmarks")).data,
    enabled: Boolean(user),
  });

  const { data: history, isLoading: loadingHistory } = useQuery({
    queryKey: ["history", user?.id],
    queryFn: async () => (await api.get<ArticleCardType[]>("/reading-history")).data,
    enabled: Boolean(user),
  });

  const handleToggleBookmark = async (article: ArticleCardType) => {
    if (article.is_bookmarked) await api.delete(`/bookmarks/${article.id}`);
    else await api.post(`/bookmarks/${article.id}`);
    queryClient.invalidateQueries({ queryKey: ["bookmarks"] });
    queryClient.invalidateQueries({ queryKey: ["history"] });
  };

  const handleMarkRead = async (article: ArticleCardType) => {
    await api.post(`/reading-history/${article.id}`);
    queryClient.invalidateQueries({ queryKey: ["history"] });
  };

  const handleFeedback = async (
    article: ArticleCardType,
    feedbackType: "relevant" | "not_relevant" | "already_known" | "hide_topic",
    topic?: string
  ) => {
    await api.post(`/articles/${article.id}/feedback`, { feedback_type: feedbackType, topic });
  };

  const list = tab === "saved" ? bookmarks || [] : history || [];
  const loading = tab === "saved" ? loadingBookmarks : loadingHistory;

  return (
    <div className="min-h-screen bg-background pb-20 lg:pb-10">
      <TopNav />
      <main className="mx-auto flex max-w-7xl gap-6 px-3 pt-5 sm:px-5">
        <LeftSidebar />
        <div className="min-w-0 flex-1 space-y-4">
          <div className="flex items-center gap-2">
            <Button
              variant={tab === "saved" ? "default" : "outline"}
              size="sm"
              onClick={() => setTab("saved")}
              className="rounded-full"
            >
              <Bookmark className="h-3.5 w-3.5" />
              <span>Saved Articles ({bookmarks?.length || 0})</span>
            </Button>
            <Button
              variant={tab === "history" ? "default" : "outline"}
              size="sm"
              onClick={() => setTab("history")}
              className="rounded-full"
            >
              <History className="h-3.5 w-3.5" />
              <span>Reading History ({history?.length || 0})</span>
            </Button>
          </div>

          {!user ? (
            <Card className="p-8 text-center">
              <p className="font-bold">Sign in to view your saved articles &amp; reading history</p>
              <Button size="sm" asChild className="mt-3">
                <Link to="/login">Sign in</Link>
              </Button>
            </Card>
          ) : loading ? (
            <div className="h-44 animate-pulse rounded-xl border border-border bg-card" />
          ) : list.length === 0 ? (
            <Card className="p-8 text-center">
              <p className="text-sm font-bold">
                {tab === "saved" ? "No saved articles yet" : "No reading history yet"}
              </p>
              <p className="mt-1 text-xs text-muted-foreground">
                Bookmark or open stories from the feed to revisit them here anytime.
              </p>
              <Button size="sm" asChild className="mt-4">
                <Link to="/">Browse Feed</Link>
              </Button>
            </Card>
          ) : (
            <div className="space-y-3.5">
              {list.map((art) => (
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
        </div>
      </main>
      <MobileBottomNav />
    </div>
  );
}
