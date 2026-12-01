import Link from "next/link";

import { Change } from "@/components/change";
import type { Schemas } from "@/lib/api";
import { formatPrice } from "@/lib/format";

export function MoversTable({ rows }: { rows: Schemas["Mover"][] }) {
  if (rows.length === 0) return <p className="text-muted">No trades yet today.</p>;
  return (
    <div className="-mx-1 overflow-x-auto">
      <table className="w-full border-collapse text-[0.85rem]">
        <thead>
          <tr className="text-left text-[0.7rem] tracking-[0.06em] text-muted uppercase">
            <th className="border-b border-line p-2 font-semibold">Company</th>
            <th className="border-b border-line p-2 text-right font-semibold">Price (LKR)</th>
            <th className="border-b border-line p-2 text-right font-semibold">Change</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.ticker} className="hover:bg-surface-2 [&:last-child>td]:border-0">
              <td className="border-b border-line p-2">
                <Link href={`/c/${r.ticker}`} className="flex flex-col leading-tight no-underline">
                  <span className="num font-medium">{r.ticker}</span>
                  <small className="text-xs text-muted">{r.name}</small>
                </Link>
              </td>
              <td className="num border-b border-line p-2 text-right">{formatPrice(r.price)}</td>
              <td className="border-b border-line p-2 text-right">
                <Change value={r.change_pct} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
