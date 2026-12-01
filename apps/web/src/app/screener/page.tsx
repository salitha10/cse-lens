import type { Metadata } from "next";
import Link from "next/link";

import { Change } from "@/components/change";
import { EmptyState } from "@/components/empty-state";
import { Card } from "@/components/ui/card";
import { api } from "@/lib/api";
import { formatPrice } from "@/lib/format";

export const metadata: Metadata = { title: "Screener" };

type Props = { searchParams: Promise<{ q?: string; cursor?: string }> };

export default async function ScreenerPage({ searchParams }: Props) {
  const { q, cursor } = await searchParams;
  const page = await api.companies(q, cursor);

  return (
    <>
      <div>
        <h1 className="text-[1.6rem] font-semibold">Screener</h1>
        <p className="mt-1 text-muted">
          {q ? `Companies matching “${q}”` : "All listed companies"}. Metric filters arrive with the
          ratio engine.
        </p>
      </div>
      {!page ? (
        <EmptyState title="Company list is not available yet">The API could not be reached.</EmptyState>
      ) : page.items.length === 0 ? (
        <EmptyState title="No companies found" />
      ) : (
        <Card>
          <div className="-mx-1 overflow-x-auto">
            <table className="w-full border-collapse text-[0.85rem]">
              <thead>
                <tr className="text-left text-[0.7rem] tracking-[0.06em] text-muted uppercase">
                  <th className="border-b border-line p-2 font-semibold">Company</th>
                  <th className="border-b border-line p-2 font-semibold">Sector</th>
                  <th className="border-b border-line p-2 text-right font-semibold">Price (LKR)</th>
                  <th className="border-b border-line p-2 text-right font-semibold">Change</th>
                </tr>
              </thead>
              <tbody>
                {page.items.map((c) => (
                  <tr key={c.ticker} className="hover:bg-surface-2">
                    <td className="border-b border-line p-2">
                      <Link href={`/c/${c.ticker}`} className="flex flex-col leading-tight no-underline">
                        <span className="num font-medium">{c.ticker}</span>
                        <small className="text-xs text-muted">{c.name}</small>
                      </Link>
                    </td>
                    <td className="border-b border-line p-2 text-muted">{c.sector ?? "–"}</td>
                    <td className="num border-b border-line p-2 text-right">{formatPrice(c.price)}</td>
                    <td className="border-b border-line p-2 text-right">
                      <Change value={c.change_pct} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {page.next_cursor ? (
            <Link
              className="self-end font-medium text-accent no-underline"
              href={`/screener?${new URLSearchParams({ ...(q ? { q } : {}), cursor: page.next_cursor })}`}
            >
              Next page
            </Link>
          ) : null}
        </Card>
      )}
    </>
  );
}
