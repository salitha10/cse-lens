# CSE Lens

AI-assisted research for companies listed on the Colombo Stock Exchange. Filings in; a
Buy / Hold / Sell research signal with a confidence score and a plain-language, cited
explanation out. Numbers come from deterministic code; Claude reads filings and explains.

- Design plan: <https://claude.ai/artifact/WCyPc21WMpkym49672WnS6>
- UI prototype: <https://claude.ai/artifact/B5G6vMPE24eW3YgHm98Ktj>
- Decisions: [docs/decisions.md](docs/decisions.md)

> General information, not personal investment advice. The MVP runs as an invite-only private beta.

## Repository

| Path | What |
|------|------|
| `apps/web` | Next.js 16, TypeScript, Tailwind 4, shadcn/ui components |
| `apps/api` | Python package `cse_lens`: FastAPI app, Celery tasks, ingestion, data sources, schema, Alembic migrations |
| `apps/worker` | Worker image and run notes (code lives in `apps/api/src/cse_lens/worker`) |
| `packages/schema` | TypeScript types generated from the API's OpenAPI document |
| `prompts/` | Versioned prompts for the AI pipeline |
| `infra/` | Hosting notes and, later, deployment config |

## Run it locally

Needs Docker, or Python 3.12+ with [uv](https://docs.astral.sh/uv/) and Node 22 with pnpm.

```bash
cp .env.example .env
docker compose up --build          # db, redis, migrate, api :8000, worker, beat, web :3000
```

Fill the database once (the beat schedule keeps it fresh after that):

```bash
docker compose exec worker celery -A cse_lens.worker.celery_app call cse_lens.worker.tasks.ingest_quotes
docker compose exec worker celery -A cse_lens.worker.celery_app call cse_lens.worker.tasks.ingest_announcements
docker compose exec worker celery -A cse_lens.worker.celery_app call cse_lens.worker.tasks.ingest_backfill_all_prices
```

Without Docker for the apps:

```bash
docker compose up -d db redis
cd apps/api && uv sync && uv run alembic upgrade head && uv run uvicorn cse_lens.api.main:app --reload
pnpm install && pnpm dev            # from the repo root
```

## Checks

```bash
cd apps/api && uv run ruff check . && uv run mypy && TEST_DATABASE_URL=... uv run pytest
pnpm typecheck && pnpm lint && pnpm test
pnpm schema                         # regenerate API types after changing an API model
```

CI runs all of these on every pull request, plus `alembic check` and Docker image builds.

## Data source

The CSE publishes no official API. `CseWebSource` reads the JSON endpoints behind www.cse.lk
politely (one request at a time, 1.5 s apart, backoff on 429/5xx) and downloads statement PDFs
from cdn.cse.lk. Everything else depends only on the `MarketDataSource` protocol, so a licensed
feed can replace it. The `cse-smoke` workflow checks the live endpoints every weekday after close.
