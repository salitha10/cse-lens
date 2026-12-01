"use client";

import { BarChart3, Filter, LayoutGrid, type LucideIcon } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";

import { cn } from "@/lib/utils";

type Route = { href: string; label: string; short: string; icon: LucideIcon; match: (p: string) => boolean };

export const ROUTES: Route[] = [
  { href: "/", label: "Market", short: "Market", icon: LayoutGrid, match: (p) => p === "/" || p.startsWith("/c/") },
  { href: "/screener", label: "Screener", short: "Screener", icon: Filter, match: (p) => p.startsWith("/screener") },
  { href: "/portfolio", label: "Portfolio", short: "Portfolio", icon: BarChart3, match: (p) => p.startsWith("/portfolio") },
];

export function RailNav() {
  const pathname = usePathname();
  return (
    <nav aria-label="Main" className="flex flex-col gap-1">
      {ROUTES.map(({ href, label, icon: Icon, match }) => (
        <Link
          key={href}
          href={href}
          aria-current={match(pathname) ? "page" : undefined}
          className={cn(
            "flex items-center gap-2.5 rounded-md px-2.5 py-[9px] font-medium text-muted no-underline",
            "hover:bg-surface-2 hover:text-fg",
            "aria-[current=page]:bg-accent-soft aria-[current=page]:text-accent",
          )}
        >
          <Icon className="size-[18px] flex-none" aria-hidden />
          {label}
        </Link>
      ))}
    </nav>
  );
}

export function TabBar() {
  const pathname = usePathname();
  return (
    <nav
      aria-label="Main"
      className="fixed inset-x-0 bottom-0 z-25 flex border-t border-line bg-surface pb-[env(safe-area-inset-bottom)] md:hidden"
    >
      {ROUTES.map(({ href, short, icon: Icon, match }) => (
        <Link
          key={href}
          href={href}
          aria-current={match(pathname) ? "page" : undefined}
          className="flex flex-1 flex-col items-center gap-0.5 px-0.5 py-2 text-[0.65rem] text-muted no-underline aria-[current=page]:text-accent"
        >
          <Icon className="size-5" aria-hidden />
          {short}
        </Link>
      ))}
    </nav>
  );
}
