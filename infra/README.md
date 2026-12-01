# Infrastructure

MVP hosting (design plan section 11, decisions.md #5):

| Piece | Host | Notes |
|-------|------|-------|
| Web (`apps/web`) | Vercel | Preview deploy per pull request |
| API (`apps/api`) | Railway web service | `uvicorn cse_lens.api.main:app` |
| Worker + beat | Railway worker | Same image as the API, Celery command; ingest queue concurrency 1 |
| Postgres, Auth, Storage | Supabase | Alembic migrations run by CI before deploy |
| Redis | Railway Redis | Celery broker and rate-limit counters |

Deployment config lands here when staging is set up (milestone 2).
