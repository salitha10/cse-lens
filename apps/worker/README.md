# Worker

Celery worker and beat scheduler. The code lives in the shared Python package at
`apps/api/src/cse_lens/worker` (tasks) and `apps/api/src/cse_lens/ingest.py` (ingestion logic),
so the API and the worker always run the same models.

```bash
cd apps/api
uv run celery -A cse_lens.worker.celery_app worker -Q ingest,default --concurrency 1 -l INFO
uv run celery -A cse_lens.worker.celery_app beat -l INFO
```

Schedules (Sri Lanka time, design plan section 11):

| Task | When |
|------|------|
| `ingest_quotes` (quotes + indices) | every 5 min, 09:30 to 14:55, Mon to Fri |
| `ingest_close` (daily bars) | 14:45, Mon to Fri |
| `ingest_announcements` | every 10 min |
| `ingest_all_financial_reports` | 18:00, Mon to Fri |
| `ingest_filing_pdfs` | every 2 hours |

One-off backfill of daily price history for every company:

```bash
uv run celery -A cse_lens.worker.celery_app call cse_lens.worker.tasks.ingest_backfill_all_prices
```

With the default 1.5 s gap, a full backfill of about 290 companies takes roughly 8 minutes.
