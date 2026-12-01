import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { Change } from "@/components/change";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { api } from "@/lib/api";
import { formatCount, formatLkr, formatPrice, formatSlt } from "@/lib/format";

type Props = { params: Promise<{ ticker: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { ticker } = await params;
  return { title: decodeURIComponent(ticker).toUpperCase() };
}

export default async function CompanyPage({ params }: Props) {
  const { ticker } = await params;
  const company = await api.company(decodeURIComponent(ticker));
  if (!company) notFound();
  const q = company.quote;

  const stats: [string, string][] = [
    ["Open", formatPrice(q?.open)],
    ["High", formatPrice(q?.high)],
    ["Low", formatPrice(q?.low)],
    ["Previous close", formatPrice(q?.previous_close)],
    ["Volume", formatCount(q?.share_volume)],
    ["Turnover", formatLkr(q?.turnover)],
    ["Market cap", formatLkr(q?.market_cap)],
    ["Last trade", formatSlt(q?.last_traded_at)],
  ];

  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <span className="eyebrow">{company.sector ?? "Colombo Stock Exchange"}</span>
          <h1 className="text-[1.6rem] font-semibold">{company.name}</h1>
          <p className="num mt-1 text-muted">{company.ticker}</p>
        </div>
        <div className="text-right">
          <div className="num text-[1.8rem] font-medium">
            <span className="mr-1 text-sm text-muted">LKR</span>
            {formatPrice(q?.price)}
          </div>
          <Change value={q?.change_pct} />
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Today</CardTitle>
        </CardHeader>
        <dl className="grid grid-cols-2 gap-px overflow-hidden rounded-lg border border-line bg-line sm:grid-cols-4">
          {stats.map(([k, v]) => (
            <div key={k} className="flex flex-col gap-1 bg-surface p-3">
              <dt className="text-xs text-muted">{k}</dt>
              <dd className="num text-[1.05rem]">{v}</dd>
            </div>
          ))}
        </dl>
      </Card>

      <Card className="border-dashed">
        <CardTitle>AI verdict</CardTitle>
        <p className="text-muted">
          Financial statement extraction and the research signal arrive in milestones 2 and 3.
        </p>
      </Card>
    </>
  );
}
