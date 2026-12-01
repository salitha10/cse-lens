# Working in this repo

- Python lives in `apps/api` (package `cse_lens`, managed with uv). Run `uv run ruff check . && uv run ruff format . && uv run mypy` before committing.
- DB tests need `TEST_DATABASE_URL` (Postgres with TimescaleDB + pgvector, e.g. the `db` service in docker-compose). Without it they skip.
- Schema changes: edit `cse_lens/db/models.py`, then `uv run alembic revision --autogenerate -m "..."` and review the file; CI runs `alembic check`.
- API model changes: run `pnpm schema` from the repo root and commit `packages/schema`; CI fails if it is stale.
- Never call cse.lk outside `cse_lens.datasource`; never compute ratios with the model. Numbers come from code.
- Product decisions are in `docs/decisions.md`; add a row when a new one is made.
