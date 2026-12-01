import type { Metadata } from "next";

import { EmptyState } from "@/components/empty-state";

export const metadata: Metadata = { title: "Portfolio" };

export default function PortfolioPage() {
  return (
    <>
      <h1 className="text-[1.6rem] font-semibold">Portfolio</h1>
      <EmptyState title="Coming in Phase 2">
        Holdings, watchlist, alerts and dividends need an account, which lands after the MVP signal.
      </EmptyState>
    </>
  );
}
