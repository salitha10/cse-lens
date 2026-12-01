"""Celery tasks. Each wraps one function from `cse_lens.ingest` and records an IngestRun."""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from cse_lens import ingest
from cse_lens.datasource import MarketDataSource, get_data_source
from cse_lens.db import models as db
from cse_lens.db.session import get_sessionmaker
from cse_lens.storage import get_store
from cse_lens.worker.celery_app import app

log = logging.getLogger(__name__)

_source: MarketDataSource | None = None


def source() -> MarketDataSource:
    """One data source per worker process, so its rate limiter is shared by all tasks."""
    global _source
    if _source is None:
        _source = get_data_source()
    return _source


@contextmanager
def tracked(task: str) -> Iterator[tuple[Session, Callable[[int], None]]]:
    rows = 0

    def set_rows(n: int) -> None:
        nonlocal rows
        rows = n

    sm = get_sessionmaker()
    with sm() as log_session:
        run = db.IngestRun(task=task)
        log_session.add(run)
        log_session.commit()
        try:
            with sm() as session:
                yield session, set_rows
        except Exception as exc:
            run.ok, run.error = False, repr(exc)[:2000]
            raise
        else:
            run.ok, run.rows = True, rows
        finally:
            run.finished_at = datetime.now(UTC)
            log_session.commit()


@app.task
def ingest_quotes() -> None:
    with tracked("quotes") as (s, rows):
        rows(ingest.sync_quotes(s, source()))
        ingest.sync_market_summary(s, source())


@app.task
def ingest_close() -> None:
    with tracked("close") as (s, rows):
        rows(ingest.record_close(s, source()))
        ingest.sync_market_summary(s, source())


@app.task
def ingest_announcements() -> None:
    with tracked("announcements") as (s, rows):
        rows(ingest.sync_announcements(s, source()))


@app.task
def ingest_price_history(ticker: str) -> None:
    with tracked("price_history") as (s, rows):
        rows(ingest.backfill_prices(s, source(), ticker))


@app.task
def ingest_financial_reports(ticker: str) -> None:
    with tracked("financial_reports") as (s, rows):
        rows(ingest.sync_financial_reports(s, source(), ticker))


@app.task
def ingest_all_financial_reports() -> None:
    with get_sessionmaker()() as s:
        tickers = s.scalars(
            select(db.Company.ticker).where(db.Company.status == db.CompanyStatus.ACTIVE)
        ).all()
    for t in tickers:
        ingest_financial_reports.delay(t)


@app.task
def ingest_filing_pdfs(limit: int = 20) -> None:
    with tracked("filing_pdfs") as (s, rows):
        rows(ingest.download_pending_filings(s, source(), get_store(), limit))


@app.task
def ingest_backfill_all_prices() -> None:
    """One-off: queue a price history backfill for every company."""
    with get_sessionmaker()() as s:
        tickers = s.scalars(select(db.Company.ticker)).all()
    for t in tickers:
        ingest_price_history.delay(t)
