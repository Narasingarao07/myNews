import { Link, useLocation } from "react-router-dom";
import { Bookmark, Compass, Flame, Home, User } from "lucide-react";
import { cn } from "@/lib/utils";

export function MobileBottomNav() {
  const location = useLocation();
  const params = new URLSearchParams(location.search);
  const category = params.get("category");

  const items = [
    { label: "Home", to: "/", icon: Home, active: location.pathname === "/" && category !== "breaking" },
    { label: "Explore", to: "/explore", icon: Compass, active: location.pathname === "/explore" },
    { label: "Breaking", to: "/?category=breaking", icon: Flame, active: location.pathname === "/" && category === "breaking" },
    { label: "Saved", to: "/saved", icon: Bookmark, active: location.pathname === "/saved" },
    { label: "Profile", to: "/settings", icon: User, active: location.pathname === "/settings" || location.pathname === "/onboarding" },
  ];

  return (
    <nav
      aria-label="Mobile bottom navigation"
      className="fixed bottom-0 left-0 right-0 z-40 border-t border-border bg-card/95 backdrop-blur lg:hidden"
    >
      <div className="grid grid-cols-5 h-14">
        {items.map((item) => {
          const Icon = item.icon;
          return (
            <Link
              key={item.label}
              to={item.to}
              className={cn(
                "flex flex-col items-center justify-center gap-0.5 text-[11px] font-medium transition-colors",
                item.active ? "text-primary font-semibold" : "text-muted-foreground"
              )}
            >
              <Icon className={cn("h-4 w-4", item.label === "Breaking" && item.active && "text-red-600")} />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </div>
    </nav>
  );
}
