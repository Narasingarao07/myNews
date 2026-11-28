import React, { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  Bookmark,
  CheckCircle2,
  ExternalLink,
  Lightbulb,
  MessageSquareText,
  Send,
  Sparkles,
} from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import type { AIExplainResponse, ArticleDetail } from "@/types/news";
import { TopNav } from "@/components/layout/TopNav";
import { MobileBottomNav } from "@/components/layout/MobileBottomNav";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { formatRelativeTime } from "@/lib/utils";

export function ArticleDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [question, setQuestion] = useState("");
  const [aiLoading, setAiLoading] = useState(false);
  const [qaHistory, setQaHistory] = useState<Array<{ q: string; a: string; provider: string }>>([]);

  const { data: article, isLoading, isError } = useQuery({
    queryKey: ["article", id, user?.id],
    queryFn: async () => (await api.get<ArticleDetail>(`/articles/${id}`)).data,
    enabled: Boolean(id),
  });

  useEffect(() => {
    if (article && user && !article.is_read) {
      api.post(`/reading-history/${article.id}`).catch(() => {});
    }
  }, [article, user]);

  const handleBookmark = async () => {
    if (!article) return;
    if (!user) return navigate("/login");
    if (article.is_bookmarked) {
      await api.delete(`/bookmarks/${article.id}`);
    } else {
      await api.post(`/bookmarks/${article.id}`);
    }
    queryClient.invalidateQueries({ queryKey: ["article", id] });
  };

  const handleExplain = async (promptText?: string) => {
    if (!article) return;
    if (!user) return navigate("/login");
    const q = (promptText ?? question).trim() || "Explain this article in simple terms.";
    setAiLoading(true);
    if (!promptText) setQuestion("");
    try {
      const { data } = await api.post<AIExplainResponse>(`/ai/explain/${article.id}`, {
        question: q,
      });
      setQaHistory((prev) => [...prev, { q, a: data.answer, provider: data.provider }]);
    } catch {
      setQaHistory((prev) => [
        ...prev,
        { q, a: "Failed to generate explanation. Please try again.", provider: "error" },
      ]);
    } finally {
      setAiLoading(false);
    }
  };

  const handleAskSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim() || aiLoading) return;
    handleExplain();
  };

  return (
    <div className="min-h-screen bg-background pb-20 lg:pb-10">
      <TopNav />

      <main className="mx-auto max-w-4xl px-3 pt-5 sm:px-5">
        <Link
          to="/"
          className="mb-4 inline-flex items-center gap-1.5 text-xs font-semibold text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          <span>Back to news feed</span>
        </Link>

        {isLoading ? (
          <div className="h-72 animate-pulse rounded-xl border border-border bg-card p-6" />
        ) : isError || !article ? (
          <Card className="p-8 text-center">
            <p className="font-bold">Article not found</p>
            <Button size="sm" asChild className="mt-3">
              <Link to="/">Return Home</Link>
            </Button>
          </Card>
        ) : (
          <div className="space-y-6">
            <Card className="p-5 sm:p-7">
              <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                {article.is_breaking && <Badge variant="breaking">Breaking</Badge>}
                {article.category && <Badge variant="secondary">{article.category.name}</Badge>}
                <Badge variant="default">{article.relevance_score}% relevant</Badge>
                <Badge variant="outline">{article.importance} importance</Badge>
                <span className="ml-auto">{formatRelativeTime(article.published_at)}</span>
              </div>

              <h1 className="mt-3 text-xl sm:text-2xl font-extrabold leading-tight text-foreground">
                {article.title}
              </h1>

              <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground border-b border-border pb-4">
                <div>
                  Published by <strong className="text-foreground">{article.source.name}</strong>
                  {article.author ? ` • By ${article.author}` : ""}
                  {" • "}
                  {new Date(article.published_at).toLocaleString()}
                </div>
                <div className="flex items-center gap-2">
                  <Button variant="outline" size="sm" onClick={handleBookmark}>
                    <Bookmark className={`h-3.5 w-3.5 ${article.is_bookmarked ? "fill-primary text-primary" : ""}`} />
                    <span>{article.is_bookmarked ? "Saved" : "Save"}</span>
                  </Button>
                  <Button size="sm" asChild>
                    <a href={article.url} target="_blank" rel="noopener noreferrer">
                      <span>Original Article</span>
                      <ExternalLink className="h-3.5 w-3.5" />
                    </a>
                  </Button>
                </div>
              </div>

              {article.image_url && (
                <img
                  src={article.image_url}
                  alt={article.title}
                  className="mt-4 max-h-80 w-full rounded-xl object-cover bg-muted"
                />
              )}

              {/* Why This Matters */}
              <div className="mt-5 rounded-xl border border-primary/20 bg-accent/60 p-4">
                <div className="flex items-start gap-2.5">
                  <Lightbulb className="mt-0.5 h-5 w-5 shrink-0 text-primary" />
                  <div>
                    <h2 className="text-xs font-extrabold uppercase tracking-wider text-primary">
                      Why This Article Matters
                    </h2>
                    <p className="mt-1 text-sm font-medium leading-relaxed text-foreground">
                      {article.why_read}
                    </p>
                  </div>
                </div>
              </div>

              {/* AI-Generated Overview */}
              <div className="mt-5 space-y-4">
                <div>
                  <h2 className="text-sm font-bold text-foreground">AI-Generated Overview</h2>
                  <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">{article.summary}</p>
                  {article.is_limited_content && (
                    <p className="mt-2 text-xs italic text-amber-600 dark:text-amber-400">
                      Limited preview: Full article content was restricted by the publisher; analysis is based on the available headline and excerpt.
                    </p>
                  )}
                </div>

                {article.key_takeaways.length > 0 && (
                  <div>
                    <h3 className="text-sm font-bold text-foreground">Key Takeaways</h3>
                    <ul className="mt-2 space-y-1.5">
                      {article.key_takeaways.map((point, idx) => (
                        <li key={idx} className="flex items-start gap-2 text-sm text-foreground/90">
                          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                          <span>{point}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {article.important_facts.length > 0 && (
                  <div>
                    <h3 className="text-sm font-bold text-foreground">Important Facts</h3>
                    <ul className="mt-1.5 list-disc pl-5 space-y-1 text-sm text-muted-foreground">
                      {article.important_facts.map((fact, idx) => (
                        <li key={idx}>{fact}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {article.content && (
                  <details className="rounded-lg border border-border bg-secondary/35 p-3">
                    <summary className="cursor-pointer text-xs font-semibold text-foreground">
                      Read extracted article excerpt
                    </summary>
                    <p className="mt-2 whitespace-pre-line text-xs leading-relaxed text-muted-foreground">
                      {article.content}
                    </p>
                  </details>
                )}
              </div>
            </Card>

            {/* Explain this article with AI */}
            <Card className="p-5">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                <h2 className="flex items-center gap-2 text-base font-bold">
                  <Sparkles className="h-4 w-4 text-primary" />
                  <span>Explain this article with AI</span>
                </h2>
                <div className="flex flex-wrap gap-1.5">
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={aiLoading}
                    onClick={() => handleExplain("Explain this article in simple terms.")}
                  >
                    Simple explanation
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={aiLoading}
                    onClick={() => handleExplain("What are the key takeaways for a Product Manager?")}
                  >
                    PM angle
                  </Button>
                </div>
              </div>

              {qaHistory.length > 0 && (
                <div className="mb-4 space-y-3">
                  {qaHistory.map((item, idx) => (
                    <div key={idx} className="space-y-2 rounded-xl bg-secondary/55 p-3.5 text-sm">
                      <div className="text-xs font-bold text-primary">Q: {item.q}</div>
                      <div className="whitespace-pre-line text-xs leading-relaxed text-foreground">
                        {item.a}
                      </div>
                    </div>
                  ))}
                </div>
              )}

              <form onSubmit={handleAskSubmit} className="flex gap-2">
                <Input
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="Ask a question about this article..."
                />
                <Button type="submit" disabled={aiLoading || !question.trim()}>
                  {aiLoading ? <MessageSquareText className="h-4 w-4 animate-pulse" /> : <Send className="h-4 w-4" />}
                  <span className="hidden sm:inline ml-1">Ask</span>
                </Button>
              </form>
            </Card>

            {/* Related Articles */}
            {article.related_articles.length > 0 && (
              <section className="space-y-3">
                <h2 className="text-sm font-bold">Related Articles</h2>
                <div className="grid gap-3 sm:grid-cols-2">
                  {article.related_articles.map((rel) => (
                    <Link
                      key={rel.id}
                      to={`/article/${rel.id}`}
                      className="rounded-xl border border-border bg-card p-3.5 hover:border-primary/40"
                    >
                      <div className="text-[11px] text-muted-foreground">
                        {rel.source.name} &bull; {rel.relevance_score}% match
                      </div>
                      <h3 className="mt-1 line-clamp-2 text-sm font-bold">{rel.title}</h3>
                      <p className="mt-1 line-clamp-2 text-xs text-muted-foreground">{rel.why_read}</p>
                    </Link>
                  ))}
                </div>
              </section>
            )}
          </div>
        )}
      </main>

      <MobileBottomNav />
    </div>
  );
}
