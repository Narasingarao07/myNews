import { Link } from "react-router-dom";
import { Flame, Lightbulb } from "lucide-react";
import type { ArticleCard } from "@/types/news";
import { formatRelativeTime } from "@/lib/utils";

interface BreakingSectionProps {
  articles: ArticleCard[];
}

export function BreakingSection({ articles }: BreakingSectionProps) {
  if (!articles || articles.length === 0) return null;

  const lead = articles[0];
  const rest = articles.slice(1, 3);

  return (
    <section
      aria-label="Breaking News"
      className="rounded-xl border border-red-200 dark:border-red-900/60 bg-gradient-to-br from-red-50/90 via-card to-card dark:from-red-950/30 dark:via-card dark:to-card p-4 shadow-sm"
    >
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <span className="inline-flex h-2.5 w-2.5 rounded-full bg-red-600 animate-pulse" />
          <h2 className="flex items-center gap-1.5 text-sm font-extrabold uppercase tracking-wide text-red-700 dark:text-red-400">
            <Flame className="h-4 w-4" />
            <span>Breaking News</span>
          </h2>
        </div>
        <Link to="/?category=breaking" className="text-xs font-semibold text-red-600 hover:underline">
          View all
        </Link>
      </div>

      <div className="grid gap-3 md:grid-cols-3">
        <Link
          to={`/article/${lead.id}`}
          className="md:col-span-2 group rounded-lg border border-red-200/70 dark:border-red-900/40 bg-card p-3.5 transition hover:border-red-400"
        >
          <div className="flex flex-col sm:flex-row gap-3">
            {lead.image_url && (
              <img
                src={lead.image_url}
                alt={lead.title}
                className="h-32 w-full sm:w-40 shrink-0 rounded-md object-cover bg-muted"
              />
            )}
            <div className="min-w-0 flex-1">
              <div className="text-[11px] font-medium text-muted-foreground">
                <span className="font-semibold text-red-600 dark:text-red-400">{lead.source.name}</span> &bull;{" "}
                {formatRelativeTime(lead.published_at)}
              </div>
              <h3 className="mt-1 text-base font-bold leading-snug group-hover:text-red-600">{lead.title}</h3>
              <p className="mt-1.5 line-clamp-2 text-xs text-muted-foreground">{lead.summary}</p>
              <div className="mt-2 flex items-start gap-1.5 text-xs text-foreground">
                <Lightbulb className="mt-0.5 h-3.5 w-3.5 shrink-0 text-red-600" />
                <span className="line-clamp-2">
                  <strong>Why it matters:</strong> {lead.why_read}
                </span>
              </div>
            </div>
          </div>
        </Link>

        {rest.length > 0 && (
          <div className="flex flex-col gap-2.5">
            {rest.map((item) => (
              <Link
                key={item.id}
                to={`/article/${item.id}`}
                className="flex-1 rounded-lg border border-border bg-card p-3 transition hover:border-red-400"
              >
                <div className="text-[11px] text-muted-foreground">
                  {item.source.name} &bull; {formatRelativeTime(item.published_at)}
                </div>
                <h4 className="mt-1 line-clamp-2 text-xs font-bold leading-snug hover:text-red-600">{item.title}</h4>
                <p className="mt-1 line-clamp-1 text-[11px] text-muted-foreground">{item.why_read}</p>
              </Link>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
