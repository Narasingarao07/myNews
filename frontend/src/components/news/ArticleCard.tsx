import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Bookmark,
  CheckCircle2,
  ExternalLink,
  EyeOff,
  Flame,
  Lightbulb,
  ThumbsDown,
  ThumbsUp,
} from "lucide-react";
import type { ArticleCard as ArticleCardType } from "@/types/news";
import { Badge } from "@/components/ui/badge";
import { cn, formatRelativeTime } from "@/lib/utils";

export type CardVariant = "featured" | "standard" | "compact" | "breaking" | "recommended";

interface ArticleCardProps {
  article: ArticleCardType;
  variant?: CardVariant;
  onToggleBookmark: (article: ArticleCardType) => void;
  onMarkRead: (article: ArticleCardType) => void;
  onFeedback: (article: ArticleCardType, feedbackType: "relevant" | "not_relevant" | "already_known" | "hide_topic", topic?: string) => void;
}

function ArticleThumbnail({ article, className }: { article: ArticleCardType; className?: string }) {
  const [failed, setFailed] = useState(false);

  if (!article.image_url || failed) {
    return (
      <div
        className={cn(
          "flex flex-col items-center justify-center rounded-lg bg-gradient-to-br from-secondary to-muted p-3 text-center border border-border/60",
          className
        )}
      >
        <span className="text-[11px] font-bold uppercase tracking-wider text-primary">
          {article.category?.name || "MyNews"}
        </span>
        <span className="mt-0.5 text-[10px] text-muted-foreground line-clamp-1">{article.source.name}</span>
      </div>
    );
  }

  return (
    <img
      src={article.image_url}
      alt={article.title}
      loading="lazy"
      onError={() => setFailed(true)}
      className={cn("rounded-lg object-cover bg-muted", className)}
    />
  );
}

export function ArticleCard({
  article,
  variant = "standard",
  onToggleBookmark,
  onMarkRead,
  onFeedback,
}: ArticleCardProps) {
  const importanceVariant =
    article.importance === "Critical" ? "breaking" : article.importance === "High" ? "high" : "outline";

  if (variant === "compact") {
    return (
      <article className="flex gap-3 rounded-xl border border-border bg-card p-3 transition hover:border-primary/40">
        <ArticleThumbnail article={article} className="h-20 w-24 shrink-0" />
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-muted-foreground">
            <span className="font-semibold text-foreground">{article.source.name}</span>
            <span>&bull;</span>
            <span>{formatRelativeTime(article.published_at)}</span>
            <Badge variant="default" className="ml-auto text-[10px] px-2 py-0">
              {article.relevance_score}% match
            </Badge>
          </div>
          <Link to={`/article/${article.id}`} className="mt-1 block">
            <h3 className="line-clamp-2 text-sm font-bold leading-snug hover:text-primary">{article.title}</h3>
          </Link>
          <p className="mt-1 line-clamp-1 text-xs text-muted-foreground">{article.why_read}</p>
          <div className="mt-2 flex items-center justify-between text-xs">
            <Badge variant={importanceVariant} className="text-[10px]">
              {article.importance}
            </Badge>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => onToggleBookmark(article)}
                aria-label="Bookmark article"
                className={cn("p-1 rounded hover:bg-secondary", article.is_bookmarked && "text-primary")}
              >
                <Bookmark className={cn("h-3.5 w-3.5", article.is_bookmarked && "fill-current")} />
              </button>
              <a
                href={article.url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-[11px] font-medium text-primary hover:underline"
              >
                <span>Read</span>
                <ExternalLink className="h-3 w-3" />
              </a>
            </div>
          </div>
        </div>
      </article>
    );
  }

  const isFeatured = variant === "featured";
  const isBreakingCard = variant === "breaking" || article.is_breaking;

  return (
    <article
      className={cn(
        "rounded-xl border bg-card p-4 shadow-sm transition hover:shadow-md",
        isBreakingCard ? "border-red-300 dark:border-red-900/60" : "border-border",
        article.is_read && "opacity-85"
      )}
    >
      <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground mb-2.5">
        {isBreakingCard && (
          <Badge variant="breaking" className="gap-1">
            <Flame className="h-3 w-3" />
            <span>Breaking</span>
          </Badge>
        )}
        {article.category && <Badge variant="secondary">{article.category.name}</Badge>}
        <span className="font-semibold text-foreground">{article.source.name}</span>
        <span>&bull;</span>
        <span>{formatRelativeTime(article.published_at)}</span>

        <div className="ml-auto flex items-center gap-1.5">
          <Badge variant={importanceVariant}>{article.importance}</Badge>
          <Badge variant="default" title={article.relevance_reasons.join(" • ")}>
            {article.relevance_score}% relevant
          </Badge>
        </div>
      </div>

      <div className={cn("flex gap-4", isFeatured ? "flex-col sm:flex-row" : "flex-col sm:flex-row")}>
        <div className="min-w-0 flex-1">
          <Link to={`/article/${article.id}`} className="group block">
            <h2
              className={cn(
                "font-bold leading-snug text-foreground group-hover:text-primary transition-colors",
                isFeatured ? "text-lg sm:text-xl" : "text-base sm:text-[17px]"
              )}
            >
              {article.title}
            </h2>
          </Link>
          <p className="mt-2 line-clamp-2 text-sm leading-relaxed text-muted-foreground">{article.summary}</p>
        </div>

        <Link to={`/article/${article.id}`} className="shrink-0">
          <ArticleThumbnail
            article={article}
            className={cn(isFeatured ? "h-44 w-full sm:h-32 sm:w-48" : "h-40 w-full sm:h-28 sm:w-40")}
          />
        </Link>
      </div>

      {/* Core Differentiator: Why Should You Read This? */}
      <div className="mt-3 rounded-lg border border-primary/15 bg-accent/55 px-3 py-2">
        <div className="flex items-start gap-2">
          <Lightbulb className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
          <div className="text-xs leading-relaxed text-foreground">
            <span className="font-bold text-primary">Why should you read this? </span>
            <span>{article.why_read}</span>
          </div>
        </div>
      </div>

      {/* Actions & Learning Feedback */}
      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-border/70">
        <div className="flex flex-wrap items-center gap-1">
          <button
            type="button"
            onClick={() => onFeedback(article, "relevant")}
            className={cn(
              "inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs font-medium hover:bg-secondary",
              article.user_feedback === "relevant" && "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300"
            )}
            title="Mark as relevant"
          >
            <ThumbsUp className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Relevant</span>
          </button>
          <button
            type="button"
            onClick={() => onFeedback(article, "not_relevant")}
            className={cn(
              "inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs font-medium hover:bg-secondary",
              article.user_feedback === "not_relevant" && "bg-red-500/15 text-red-600"
            )}
            title="Not relevant"
          >
            <ThumbsDown className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={() => onFeedback(article, "already_known")}
            className={cn(
              "inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs font-medium text-muted-foreground hover:bg-secondary",
              article.user_feedback === "already_known" && "text-foreground bg-secondary"
            )}
          >
            <span>Already Known</span>
          </button>
          {article.topics[0] && (
            <button
              type="button"
              onClick={() => onFeedback(article, "hide_topic", article.topics[0])}
              className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs text-muted-foreground hover:bg-secondary"
              title={`Hide topic: ${article.topics[0]}`}
            >
              <EyeOff className="h-3.5 w-3.5" />
              <span className="hidden md:inline">Hide {article.topics[0]}</span>
            </button>
          )}
        </div>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => onMarkRead(article)}
            className={cn(
              "inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs font-medium hover:bg-secondary",
              article.is_read ? "text-emerald-600 dark:text-emerald-400" : "text-muted-foreground"
            )}
            title="Mark as read"
          >
            <CheckCircle2 className="h-3.5 w-3.5" />
            <span>{article.is_read ? "Read" : "Mark read"}</span>
          </button>

          <button
            type="button"
            onClick={() => onToggleBookmark(article)}
            className={cn(
              "inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs font-medium hover:bg-secondary",
              article.is_bookmarked ? "text-primary" : "text-muted-foreground"
            )}
            aria-label="Save article"
          >
            <Bookmark className={cn("h-3.5 w-3.5", article.is_bookmarked && "fill-current")} />
            <span>{article.is_bookmarked ? "Saved" : "Save"}</span>
          </button>

          <a
            href={article.url}
            target="_blank"
            rel="noopener noreferrer"
            onClick={() => onMarkRead(article)}
            className="inline-flex items-center gap-1 rounded-md bg-secondary px-2.5 py-1 text-xs font-semibold text-foreground hover:bg-secondary/80"
          >
            <span>Full Story</span>
            <ExternalLink className="h-3 w-3" />
          </a>
        </div>
      </div>
    </article>
  );
}
