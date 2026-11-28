import { cn } from "@/lib/utils";
import type { Category } from "@/types/news";

const FALLBACK_CATEGORIES: Array<{ name: string; slug: string }> = [
  { name: "For You", slug: "for-you" },
  { name: "Breaking", slug: "breaking" },
  { name: "AI News", slug: "ai-news" },
  { name: "AI Tools", slug: "ai-tools" },
  { name: "Agentic AI", slug: "agentic-ai" },
  { name: "Product Management", slug: "product-management" },
  { name: "Startups", slug: "startups" },
  { name: "Research", slug: "research" },
  { name: "Technology", slug: "technology" },
  { name: "Business Strategies", slug: "business-strategies" },
];

interface CategoryStripProps {
  categories?: Category[];
  activeSlug: string;
  onSelect: (slug: string) => void;
}

export function CategoryStrip({ categories, activeSlug, onSelect }: CategoryStripProps) {
  const items = categories && categories.length > 0 ? categories : FALLBACK_CATEGORIES;

  return (
    <div className="sticky top-14 z-30 border-b border-border bg-card/95 backdrop-blur">
      <div className="mx-auto max-w-7xl px-3 sm:px-5">
        <nav
          aria-label="News categories"
          className="no-scrollbar flex items-center gap-1.5 overflow-x-auto py-2.5"
        >
          {items.map((cat) => {
            const active = activeSlug === cat.slug;
            const isBreaking = cat.slug === "breaking";
            return (
              <button
                key={cat.slug}
                type="button"
                onClick={() => onSelect(cat.slug)}
                className={cn(
                  "shrink-0 rounded-full px-3.5 py-1.5 text-xs font-semibold transition-all",
                  active
                    ? isBreaking
                      ? "bg-red-600 text-white shadow-sm"
                      : "bg-primary text-primary-foreground shadow-sm"
                    : isBreaking
                      ? "bg-red-500/10 text-red-600 dark:text-red-400 hover:bg-red-500/20"
                      : "bg-secondary/75 text-muted-foreground hover:bg-secondary hover:text-foreground"
                )}
              >
                {cat.name}
              </button>
            );
          })}
        </nav>
      </div>
    </div>
  );
}
