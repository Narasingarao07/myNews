import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Bell, LogOut, Moon, RefreshCw, Search, Settings, Sparkles, Sun, User as UserIcon } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

interface TopNavProps {
  searchQuery?: string;
  onSearchSubmit?: (query: string) => void;
  onRefreshNews?: () => void;
  isRefreshing?: boolean;
}

export function TopNav({ searchQuery = "", onSearchSubmit, onRefreshNews, isRefreshing }: TopNavProps) {
  const { user, logout, toggleTheme } = useAuth();
  const [query, setQuery] = useState(searchQuery);
  const [isDark, setIsDark] = useState(() => document.documentElement.classList.contains("dark"));
  const navigate = useNavigate();

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (onSearchSubmit) {
      onSearchSubmit(query);
    } else {
      navigate(`/explore?q=${encodeURIComponent(query)}`);
    }
  };

  const handleTheme = async () => {
    await toggleTheme();
    setIsDark(document.documentElement.classList.contains("dark"));
  };

  return (
    <header className="sticky top-0 z-40 border-b border-border bg-card/95 backdrop-blur supports-[backdrop-filter]:bg-card/85">
      <div className="mx-auto flex h-14 max-w-7xl items-center justify-between gap-3 px-3 sm:px-5">
        <Link to="/" className="flex shrink-0 items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-sm">
            <Sparkles className="h-4 w-4" />
          </div>
          <div className="leading-tight">
            <span className="text-lg font-extrabold tracking-tight text-foreground">
              My<span className="text-primary">News</span>
            </span>
            <span className="hidden text-[10px] font-medium uppercase tracking-wider text-muted-foreground sm:block">
              AI News Hub
            </span>
          </div>
        </Link>

        <form onSubmit={handleSubmit} className="relative flex-1 max-w-md">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            type="search"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              if (onSearchSubmit && e.target.value === "") onSearchSubmit("");
            }}
            placeholder="Search AI tools, models, companies, PM..."
            aria-label="Search news"
            className="h-9 pl-9 pr-3 rounded-full bg-secondary/70 border-transparent focus-visible:bg-background focus-visible:border-input"
          />
        </form>

        <div className="flex shrink-0 items-center gap-1 sm:gap-2">
          {user && onRefreshNews && (
            <Button
              variant="outline"
              size="sm"
              onClick={onRefreshNews}
              disabled={isRefreshing}
              title="Collect latest news from RSS, arXiv, GitHub & HN"
              className="hidden sm:inline-flex rounded-full"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${isRefreshing ? "animate-spin" : ""}`} />
              <span>{isRefreshing ? "Syncing..." : "Sync Now"}</span>
            </Button>
          )}

          <Button
            variant="ghost"
            size="icon"
            onClick={handleTheme}
            aria-label="Toggle theme"
            title="Toggle light/dark mode"
            className="rounded-full"
          >
            {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </Button>

          {user ? (
            <>
              <Button
                variant="ghost"
                size="icon"
                asChild
                aria-label="Notifications"
                className="rounded-full"
              >
                <Link to="/settings?tab=notifications">
                  <Bell className="h-4 w-4" />
                </Link>
              </Button>

              <Link
                to="/settings"
                className="hidden sm:flex items-center gap-2 rounded-full border border-border bg-secondary/60 px-2.5 py-1 text-xs font-medium hover:bg-secondary"
              >
                <span className="flex h-6 w-6 items-center justify-center rounded-full bg-primary text-[11px] font-bold text-primary-foreground">
                  {user.name.slice(0, 1).toUpperCase()}
                </span>
                <span className="max-w-[90px] truncate">{user.name}</span>
              </Link>

              <Button
                variant="ghost"
                size="icon"
                onClick={logout}
                aria-label="Logout"
                title="Sign out"
                className="hidden sm:inline-flex rounded-full text-muted-foreground hover:text-destructive"
              >
                <LogOut className="h-4 w-4" />
              </Button>
            </>
          ) : (
            <div className="flex items-center gap-2">
              <Button variant="ghost" size="sm" asChild>
                <Link to="/login">Sign in</Link>
              </Button>
              <Button size="sm" asChild className="rounded-full">
                <Link to="/register">
                  <UserIcon className="h-3.5 w-3.5" />
                  <span>Join</span>
                </Link>
              </Button>
            </div>
          )}

          <Button variant="ghost" size="icon" asChild className="sm:hidden rounded-full" aria-label="Settings">
            <Link to="/settings">
              <Settings className="h-4 w-4" />
            </Link>
          </Button>
        </div>
      </div>
    </header>
  );
}
