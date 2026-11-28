import { Link } from "react-router-dom";
import { ArrowUpRight, Clock, Moon, Sparkles, TrendingUp, Wrench, Zap } from "lucide-react";
import type { TrendingInsights } from "@/types/news";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

/** Returns the number of whole hours until 22:00 IST from "now" (browser local time) */
function hoursUntilNightly(): { hours: number; label: string } {
  // IST = UTC+5:30. Approximate using offset.
  const nowUtcMs = Date.now();
  const istOffsetMs = 5.5 * 60 * 60 * 1000;
  const nowIst = new Date(nowUtcMs + istOffsetMs);
  const target = new Date(nowIst);
  target.setHours(22, 0, 0, 0);
  if (target <= nowIst) target.setDate(target.getDate() + 1); // already past 10 PM → tomorrow
  const diffMs = target.getTime() - nowIst.getTime();
  const hours = Math.floor(diffMs / (1000 * 60 * 60));
  const mins = Math.floor((diffMs % (1000 * 60 * 60)) / (1000 * 60));
  if (hours === 0) return { hours: 0, label: `in ${mins}m` };
  return { hours, label: hours === 1 ? `in ~1 hr` : `in ~${hours} hrs` };
}

interface RightSidebarProps {
  trending?: TrendingInsights;
  onSelectTopic?: (topic: string) => void;
}

export function RightSidebar({ trending, onSelectTopic }: RightSidebarProps) {
  const nextRefresh = hoursUntilNightly();

  return (
    <aside className="hidden xl:block w-80 shrink-0">
      <div className="sticky top-[7.5rem] space-y-4">

        {/* ── Daily Digest schedule card ─────────────────────────────── */}
        <Card className="p-4 border-primary/30 bg-primary/5">
          <div className="flex items-center gap-2 mb-2">
            <Moon className="h-4 w-4 text-primary" />
            <h3 className="text-sm font-bold">Tonight's Digest</h3>
          </div>
          <p className="text-xs text-muted-foreground leading-relaxed">
            Your daily AI &amp; PM news is refreshed every night at <span className="font-semibold text-foreground">10:00 PM IST</span>. Browse today's stories any time — the feed is yours until tomorrow night.
          </p>
          <div className="mt-2.5 flex items-center gap-1.5 text-xs font-semibold text-primary">
            <Clock className="h-3.5 w-3.5" />
            <span>Next refresh {nextRefresh.label}</span>
          </div>
        </Card>
        <Card className="p-4">
          <div className="flex items-center justify-between mb-3">
            <h3 className="flex items-center gap-1.5 text-sm font-bold">
              <TrendingUp className="h-4 w-4 text-primary" />
              <span>Trending Topics</span>
            </h3>
            <span className="text-[11px] text-muted-foreground">From real articles</span>
          </div>
          {trending && trending.topics.length > 0 ? (
            <div className="space-y-2.5">
              {trending.topics.slice(0, 6).map((t, idx) => (
                <button
                  key={t.topic}
                  type="button"
                  onClick={() => onSelectTopic?.(t.topic)}
                  className="flex w-full items-center justify-between rounded-lg px-2 py-1.5 text-left transition hover:bg-secondary/80"
                >
                  <div className="min-w-0 pr-2">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold text-muted-foreground">#{idx + 1}</span>
                      <span className="truncate text-sm font-semibold text-foreground">{t.topic}</span>
                    </div>
                    <div className="ml-5 text-[11px] text-muted-foreground">
                      {t.category} &bull; {t.momentum}
                    </div>
                  </div>
                  <Badge variant="outline" className="shrink-0">
                    {t.count} {t.count === 1 ? "story" : "stories"}
                  </Badge>
                </button>
              ))}
            </div>
          ) : (
            <p className="text-xs text-muted-foreground">Topics appear once news articles are collected.</p>
          )}
        </Card>

        <Card className="p-4">
          <h3 className="flex items-center gap-1.5 text-sm font-bold mb-3">
            <Wrench className="h-4 w-4 text-primary" />
            <span>Popular AI Tools</span>
          </h3>
          {trending && trending.popular_tools.length > 0 ? (
            <div className="flex flex-wrap gap-2">
              {trending.popular_tools.map((tool) => (
                <button
                  key={tool.name}
                  type="button"
                  onClick={() => onSelectTopic?.(tool.name)}
                  className="inline-flex items-center gap-1.5 rounded-full border border-border bg-secondary/60 px-3 py-1 text-xs font-medium hover:bg-secondary"
                >
                  <span>{tool.name}</span>
                  <span className="text-[10px] text-muted-foreground">({tool.mentions})</span>
                </button>
              ))}
            </div>
          ) : (
            <p className="text-xs text-muted-foreground">No AI tools extracted yet.</p>
          )}
        </Card>

        <Card className="p-4">
          <h3 className="flex items-center gap-1.5 text-sm font-bold mb-3">
            <Zap className="h-4 w-4 text-amber-500" />
            <span>Most Important Updates</span>
          </h3>
          <div className="space-y-3">
            {(trending?.important_updates || []).slice(0, 4).map((art) => (
              <Link key={art.id} to={`/article/${art.id}`} className="group block">
                <div className="flex items-start justify-between gap-2">
                  <p className="line-clamp-2 text-xs font-semibold leading-snug group-hover:text-primary">
                    {art.title}
                  </p>
                  <ArrowUpRight className="h-3.5 w-3.5 shrink-0 text-muted-foreground group-hover:text-primary" />
                </div>
                <div className="mt-1 text-[11px] text-muted-foreground">
                  {art.source.name} &bull; {art.importance}
                </div>
              </Link>
            ))}
          </div>
        </Card>

        <Card className="p-4">
          <h3 className="flex items-center gap-1.5 text-sm font-bold mb-3">
            <Sparkles className="h-4 w-4 text-primary" />
            <span>Weekly Highlights</span>
          </h3>
          <div className="space-y-2.5">
            {(trending?.weekly_highlights || []).slice(0, 3).map((art) => (
              <Link key={art.id} to={`/article/${art.id}`} className="block rounded-lg p-1.5 -mx-1.5 hover:bg-secondary/70">
                <p className="line-clamp-2 text-xs font-medium leading-snug">{art.title}</p>
                <span className="mt-0.5 block text-[11px] text-primary font-medium">
                  {art.relevance_score}% relevant for you
                </span>
              </Link>
            ))}
          </div>
        </Card>
      </div>
    </aside>
  );
}
