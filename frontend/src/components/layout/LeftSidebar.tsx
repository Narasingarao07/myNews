import { Link, useLocation } from "react-router-dom";
import {
  Bookmark,
  Bot,
  Cpu,
  Flame,
  FlaskConical,
  History,
  Home,
  LayoutGrid,
  MessageSquareText,
  Settings,
  SlidersHorizontal,
  Sparkles,
  Wrench,
} from "lucide-react";
import { cn } from "@/lib/utils";

interface LeftSidebarProps {
  activeCategory?: string;
  onSelectCategory?: (slug: string) => void;
  onOpenAskNews?: () => void;
}

export function LeftSidebar({ activeCategory, onSelectCategory, onOpenAskNews }: LeftSidebarProps) {
  const location = useLocation();
  const isHome = location.pathname === "/";

  const categoryLinks = [
    { label: "Home", slug: "for-you", icon: Home },
    { label: "For You", slug: "for-you", icon: Sparkles },
    { label: "Breaking News", slug: "breaking", icon: Flame, accent: true },
    { label: "AI News", slug: "ai-news", icon: Cpu },
    { label: "AI Tools", slug: "ai-tools", icon: Wrench },
    { label: "Agentic AI", slug: "agentic-ai", icon: Bot },
    { label: "Product Management", slug: "product-management", icon: LayoutGrid },
    { label: "Research", slug: "research", icon: FlaskConical },
  ];

  const personalLinks = [
    { label: "Saved Articles", to: "/saved", icon: Bookmark },
    { label: "Reading History", to: "/history", icon: History },
    { label: "Preferences", to: "/onboarding", icon: SlidersHorizontal },
    { label: "Settings", to: "/settings", icon: Settings },
  ];

  return (
    <aside className="hidden lg:block w-56 shrink-0">
      <div className="sticky top-[7.5rem] space-y-5">
        <div className="rounded-xl border border-border bg-card p-2.5 shadow-sm">
          <div className="px-2.5 pb-1.5 text-[11px] font-bold uppercase tracking-wider text-muted-foreground">
            Discover
          </div>
          <nav className="space-y-0.5">
            {categoryLinks.map((item) => {
              const Icon = item.icon;
              const isActive = isHome && activeCategory === item.slug && item.label !== "Home";
              if (onSelectCategory && isHome) {
                return (
                  <button
                    key={item.label}
                    type="button"
                    onClick={() => onSelectCategory(item.slug)}
                    className={cn(
                      "flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm font-medium transition-colors",
                      isActive
                        ? "bg-accent text-accent-foreground font-semibold"
                        : "text-foreground/85 hover:bg-secondary"
                    )}
                  >
                    <Icon className={cn("h-4 w-4", item.accent && "text-red-600 dark:text-red-400")} />
                    <span className="truncate">{item.label}</span>
                  </button>
                );
              }
              return (
                <Link
                  key={item.label}
                  to={`/?category=${item.slug}`}
                  className="flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm font-medium text-foreground/85 hover:bg-secondary"
                >
                  <Icon className={cn("h-4 w-4", item.accent && "text-red-600 dark:text-red-400")} />
                  <span className="truncate">{item.label}</span>
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="rounded-xl border border-border bg-card p-2.5 shadow-sm">
          <div className="px-2.5 pb-1.5 text-[11px] font-bold uppercase tracking-wider text-muted-foreground">
            Your Library
          </div>
          <nav className="space-y-0.5">
            {personalLinks.map((item) => {
              const Icon = item.icon;
              const active = location.pathname === item.to;
              return (
                <Link
                  key={item.to}
                  to={item.to}
                  className={cn(
                    "flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm font-medium transition-colors",
                    active ? "bg-accent text-accent-foreground font-semibold" : "text-foreground/85 hover:bg-secondary"
                  )}
                >
                  <Icon className="h-4 w-4" />
                  <span>{item.label}</span>
                </Link>
              );
            })}
          </nav>
        </div>

        {onOpenAskNews && (
          <button
            type="button"
            onClick={onOpenAskNews}
            className="w-full rounded-xl border border-primary/25 bg-accent/60 p-3.5 text-left transition hover:bg-accent"
          >
            <div className="flex items-center gap-2 text-xs font-bold text-primary">
              <MessageSquareText className="h-4 w-4" />
              <span>Ask Your News</span>
            </div>
            <p className="mt-1 text-xs text-muted-foreground">
              Chat across today&apos;s collected AI &amp; PM stories.
            </p>
          </button>
        )}
      </div>
    </aside>
  );
}
