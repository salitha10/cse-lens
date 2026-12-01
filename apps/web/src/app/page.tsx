import Link from "next/link";

import { Change } from "@/components/change";
import { EmptyState } from "@/components/empty-state";
import { MoversTable } from "@/components/movers-table";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { api } from "@/lib/api";
import { formatCount, formatLkr, formatSlt } from "@/lib/format";

const INDEX_NAMES = { ASPI: "All Share Price Index", SPSL20: "S&P Sri Lanka 20" } as const;

export default async function MarketPage() {
  const summary = await api.marketSummary();

  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-[1.6rem] font-semibold">Market</h1>
          <p className="mt-1 text-muted">
            Colombo Stock Exchange · as of {formatSlt(summary?.as_of)}
          </p>
        </div>
      </div>

      {!summary ? (
        <EmptyState title="Market data is not available yet">
          The API could not be reached. Start it with <code>docker compose up</code>, then run the
          quotes ingestion task.
        </EmptyState>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {summary.indices.map((i) => (
              <Card key={i.code}>
                <span className="eyebrow">{INDEX_NAMES[i.code]}</span>
                <div className="flex items-end justify-between gap-2">
                  <span className="num text-[1.35rem] font-medium">{formatCount(i.value)}</span>
                  <Change value={i.change_pct} className="text-[0.8rem]" />
                </div>
              </Card>
            ))}
            <Card>
              <span className="eyebrow">Turnover</span>
              <span className="num text-[1.35rem] font-medium">{formatLkr(summary.turnover)}</span>
            </Card>
            <Card>
              <span className="eyebrow">Trades</span>
              <span className="num text-[1.35rem] font-medium">{formatCount(summary.trade_count)}</span>
            </Card>
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
            <Card className="lg:col-span-4">
              <CardHeader>
                <CardTitle>Top gainers</CardTitle>
              </CardHeader>
              <MoversTable rows={summary.gainers} />
            </Card>
            <Card className="lg:col-span-4">
              <CardHeader>
                <CardTitle>Top losers</CardTitle>
              </CardHeader>
              <MoversTable rows={summary.losers} />
            </Card>
            <Card className="lg:col-span-4">
              <CardHeader>
                <CardTitle>Latest announcements</CardTitle>
              </CardHeader>
              {summary.latest_announcements.length === 0 ? (
                <p className="text-muted">No announcements yet.</p>
              ) : (
                <ul className="flex flex-col divide-y divide-line">
                  {summary.latest_announcements.map((a) => (
                    <li key={a.id} className="flex flex-col gap-0.5 py-2 first:pt-0">
                      <span className="text-xs text-muted">
                        {a.ticker ? (
                          <Link href={`/c/${a.ticker}`} className="num font-medium text-accent no-underline">
                            {a.ticker}
                          </Link>
                        ) : (
                          (a.category ?? "Market")
                        )}
                        {a.published_at ? ` · ${formatSlt(a.published_at)}` : null}
                      </span>
                      {a.url ? (
                        <a href={a.url} target="_blank" rel="noreferrer" className="no-underline hover:underline">
                          {a.title}
                        </a>
                      ) : (
                        <span>{a.title}</span>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </div>
        </>
      )}
    </>
  );
}
