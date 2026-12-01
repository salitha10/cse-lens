import "server-only";

import type { components } from "@cse-lens/schema";

export type Schemas = components["schemas"];
export type MarketSummary = Schemas["MarketSummaryOut"];
export type CompanyDetail = Schemas["CompanyDetail"];
export type CompanyPage = Schemas["CompanyPage"];

const API_URL = process.env.API_URL ?? "http://localhost:8000";

/**
 * Server-side GET against the CSE Lens API. Returns null when the API is unreachable or
 * answers with an error, so pages can render an empty state instead of crashing.
 */
async function get<T>(path: string, revalidate = 60): Promise<T | null> {
  try {
    const res = await fetch(`${API_URL}${path}`, { next: { revalidate } });
    if (!res.ok) return null;
    return (await res.json()) as T;
  } catch {
    return null;
  }
}

export const api = {
  marketSummary: () => get<MarketSummary>("/v1/market/summary"),
  companies: (q?: string, cursor?: string) => {
    const p = new URLSearchParams({ limit: "100" });
    if (q) p.set("q", q);
    if (cursor) p.set("cursor", cursor);
    return get<CompanyPage>(`/v1/companies?${p}`);
  },
  company: (ticker: string) => get<CompanyDetail>(`/v1/companies/${encodeURIComponent(ticker)}`),
};
