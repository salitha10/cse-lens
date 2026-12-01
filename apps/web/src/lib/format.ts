/** Formatting for API values. Money and prices arrive as decimal strings (see /v1 conventions). */

type Num = string | number | null | undefined;

function toNumber(v: Num): number | null {
  if (v === null || v === undefined || v === "") return null;
  const n = typeof v === "number" ? v : Number(v);
  return Number.isFinite(n) ? n : null;
}

const price = new Intl.NumberFormat("en-LK", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export function formatPrice(v: Num): string {
  const n = toNumber(v);
  return n === null ? "–" : price.format(n);
}

export function formatPct(v: Num): string {
  const n = toNumber(v);
  if (n === null) return "–";
  const sign = n > 0 ? "+" : n < 0 ? "−" : "";
  return `${sign}${Math.abs(n).toFixed(2)}%`;
}

/** LKR amounts in the units Sri Lankan readers use: Mn and Bn. */
export function formatLkr(v: Num): string {
  const n = toNumber(v);
  if (n === null) return "–";
  const abs = Math.abs(n);
  if (abs >= 1e9) return `LKR ${(n / 1e9).toFixed(2)} Bn`;
  if (abs >= 1e6) return `LKR ${(n / 1e6).toFixed(1)} Mn`;
  return `LKR ${price.format(n)}`;
}

export function formatCount(v: Num): string {
  const n = toNumber(v);
  return n === null ? "–" : new Intl.NumberFormat("en-LK").format(n);
}

export function direction(v: Num): "up" | "down" | "flat" {
  const n = toNumber(v);
  if (n === null || n === 0) return "flat";
  return n > 0 ? "up" : "down";
}

const sltDateTime = new Intl.DateTimeFormat("en-GB", {
  timeZone: "Asia/Colombo",
  day: "numeric",
  month: "short",
  hour: "2-digit",
  minute: "2-digit",
});

export function formatSlt(iso: string | null | undefined): string {
  if (!iso) return "–";
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? "–" : `${sltDateTime.format(d)} SLT`;
}
