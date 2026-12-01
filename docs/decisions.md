# Decisions

Decisions taken before and during the build. Each one records what was decided, when, and what would reopen it.
The source for the first five is the "Decisions needed" list in the design plan
(<https://claude.ai/artifact/WCyPc21WMpkym49672WnS6>). On 2026-12-01 Salitha chose to go with the plan's
recommendation on each.

| # | Decision | Status | Decided |
|---|----------|--------|---------|
| 1 | MVP ships as an invite-only private beta until a legal opinion on SEC Sri Lanka adviser licensing is in | Accepted | 2026-12-01 |
| 2 | Signal labels are Buy / Hold / Sell during the private beta, switchable to Positive / Neutral / Negative by config | Accepted, revisit after legal opinion | 2026-12-01 |
| 3 | Phase 2 billing uses both PayHere (LKR) and one USD provider (Stripe or Paddle) | Accepted, USD provider chosen in Phase 2 | 2026-12-01 |
| 4 | Free tier = 10 fresh analyses a month; CSE Lens Plus = LKR 1,490 a month | Accepted as starting values | 2026-12-01 |
| 5 | Supabase (Postgres, Auth, Storage) over Neon for the MVP | Accepted | 2026-12-01 |
| 6 | Market data comes from cse.lk's public JSON endpoints behind a swappable data-source interface | Accepted, revisit if CSE requires a licence | 2026-12-01 |

## 1. Private beta until the legal opinion

Sign-up is invite-only (`INVITE_ONLY=true`) until a written opinion says a public AI signal does not need an
investment adviser licence, or says what framing is required. Guest pages (prices, charts, screener) can stay public.

**Reopen when:** the legal opinion arrives.

## 2. Signal labels

The verdict is stored as `BUY | HOLD | SELL` in the database. What the UI shows is a presentation choice controlled by
`SIGNAL_LABEL_STYLE` (`action` → Buy / Hold / Sell, `score` → Positive / Neutral / Negative). The beta uses `action`.
If the legal opinion says action words are advice, we flip the flag with no data migration.

## 3. Billing provider (Phase 2)

PayHere for local cards and mobile wallets in LKR, plus one USD provider for diaspora users. Billing sits behind a
`BillingProvider` interface so both feed the same `subscriptions` table. Nothing is built for billing in the MVP.

## 4. Free and Plus limits

Starting values, held in config rather than code so they can change without a deploy:

- `FREE_ANALYSES_PER_MONTH=10`, `FREE_CHAT_MESSAGES_PER_MONTH=20`
- `PLUS_PRICE_LKR=1490`, `PLUS_ANALYSES_PER_MONTH=200`, `PLUS_CHAT_MESSAGES_PER_MONTH=500`

**Reopen when:** week-3 token counts give a real cost per analysis.

## 5. Supabase over Neon

Supabase gives Postgres, Auth (email + Google), Storage with an S3 API and row-level security in one service.
Schema changes still go through Alembic so the database stays portable: Supabase-only pieces (RLS policies on
`auth.uid()`) are applied only when the `auth` schema exists, and TimescaleDB hypertables only when the extension
is available. Local development and CI run plain Postgres with TimescaleDB and pgvector.

## 6. Data source: cse.lk endpoints, swappable

The CSE has no official public API. The website's front end calls undocumented JSON endpoints under
`https://www.cse.lk/api/` (form-encoded POST), and statement PDFs are served from `https://cdn.cse.lk/`.
We use them with:

- one request at a time per worker and a minimum gap between requests (default 1.5 s), with backoff on 429 and 5xx;
- an honest `User-Agent` naming the app;
- caching, so each endpoint is called no more often than the schedule in the plan.

All CSE access goes through the `MarketDataSource` protocol (`cse_lens.datasource.base`). The rest of the code only
sees our own Pydantic models, so a licensed feed can replace `CseWebSource` by adding one class.

**Reopen when:** the CSE replies about data terms (open question 2 in the plan). Endpoint field names were written
from the site's public behaviour and need confirming against live responses; the `cse-smoke` workflow does this.
