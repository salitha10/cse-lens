import Link from "next/link";

import { BrandMark } from "@/components/brand-mark";
import { RailNav, TabBar } from "@/components/nav";
import { Badge } from "@/components/ui/badge";

/** Left rail on desktop, bottom tab bar on phones (prototype layout). */
export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="grid min-h-full md:grid-cols-[220px_minmax(0,1fr)]">
      <aside className="sticky top-0 hidden h-screen flex-col gap-1 border-r border-line bg-surface px-3 py-[18px] md:flex">
        <Link href="/" className="flex items-center gap-2.5 px-2 pt-1 pb-[18px] font-display text-[1.05rem] font-bold no-underline">
          <BrandMark className="size-7" />
          CSE Lens
        </Link>
        <RailNav />
        <p className="mt-auto border-t border-line p-2.5 text-xs text-muted">
          General information, not personal investment advice. Prices are delayed.
        </p>
      </aside>
      <div className="flex min-w-0 flex-col pb-16 md:pb-0">
        <header className="sticky top-0 z-20 flex items-center gap-3 border-b border-line bg-surface px-5 py-2.5">
          <Link href="/" className="flex items-center gap-2 font-display font-bold no-underline md:hidden">
            <BrandMark className="size-6" />
            CSE Lens
          </Link>
          <form action="/screener" className="flex max-w-[460px] flex-1 items-center gap-2 rounded-lg border border-line bg-surface-2 px-2.5 py-[7px] text-muted">
            <label htmlFor="q" className="sr-only">Search companies</label>
            <input
              id="q"
              name="q"
              placeholder="Search ticker or company"
              className="min-w-0 flex-1 border-0 bg-transparent text-fg outline-0"
            />
          </form>
          <Badge variant="notice" className="ml-auto hidden sm:inline-flex">Private beta</Badge>
        </header>
        <main className="mx-auto flex w-full max-w-[1320px] flex-col gap-[18px] px-5 pt-[22px] pb-10">
          {children}
        </main>
      </div>
      <TabBar />
    </div>
  );
}
