"""Ingestion: copy data from a `MarketDataSource` into Postgres.

Plain functions over a Session so they are easy to test; `cse_lens.worker.tasks` wraps them
in Celery tasks and schedules them.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from cse_lens.datasource import MarketDataSource
from cse_lens.datasource import models as dm
from cse_lens.datasource.cse_web import SLT
from cse_lens.db import models as db
from cse_lens.storage import ObjectStore, content_key

log = logging.getLogger(__name__)


def _company_ids(session: Session) -> dict[str, int]:
    return {t: i for t, i in session.execute(select(db.Company.ticker, db.Company.id))}


def upsert_companies(session: Session, quotes: Iterable[dm.Quote]) -> dict[str, int]:
    rows = [{"ticker": q.symbol, "name": q.name} for q in quotes]
    if rows:
        stmt = insert(db.Company).values(rows)
        session.execute(
            stmt.on_conflict_do_update(
                index_elements=[db.Company.ticker],
                set_={"name": stmt.excluded.name, "updated_at": datetime.now(UTC)},
            )
        )
    return _company_ids(session)


def sync_quotes(session: Session, source: MarketDataSource) -> int:
    """Refresh the company list and the latest quote for each company."""
    quotes = list(source.quotes())
    ids = upsert_companies(session, quotes)
    rows: list[dict[str, Any]] = []
    for q in quotes:
        rows.append(
            {
                "company_id": ids[q.symbol],
                **q.model_dump(exclude={"symbol", "name"}),
                "fetched_at": datetime.now(UTC),
            }
        )
    if rows:
        stmt = insert(db.QuoteLatest).values(rows)
        session.execute(
            stmt.on_conflict_do_update(
                index_elements=[db.QuoteLatest.company_id],
                set_={c: stmt.excluded[c] for c in rows[0] if c != "company_id"},
            )
        )
    session.commit()
    return len(rows)


def sync_market_summary(session: Session, source: MarketDataSource) -> None:
    s = source.market_summary()
    idx = {i.code: i for i in s.indices}
    aspi, snp = idx.get(dm.IndexCode.ASPI), idx.get(dm.IndexCode.SPSL20)
    session.add(
        db.MarketSnapshot(
            as_of=s.as_of,
            aspi=aspi.value if aspi else None,
            aspi_change_pct=aspi.change_pct if aspi else None,
            spsl20=snp.value if snp else None,
            spsl20_change_pct=snp.change_pct if snp else None,
            turnover=s.turnover,
            share_volume=s.share_volume,
            trade_count=s.trade_count,
        )
    )
    session.commit()


def upsert_prices(session: Session, company_id: int, bars: Iterable[dm.PriceBar]) -> int:
    rows = [{"company_id": company_id, **b.model_dump()} for b in bars]
    if not rows:
        return 0
    for i in range(0, len(rows), 1000):
        stmt = insert(db.PriceDaily).values(rows[i : i + 1000])
        session.execute(
            stmt.on_conflict_do_update(
                index_elements=[db.PriceDaily.company_id, db.PriceDaily.date],
                set_={
                    c: stmt.excluded[c]
                    for c in ("open", "high", "low", "close", "volume", "turnover")
                },
            )
        )
    session.commit()
    return len(rows)


def record_close(session: Session, source: MarketDataSource) -> int:
    """After the session closes, turn each traded security's quote into a daily bar.

    One request for the whole market instead of one chart request per company.
    """
    quotes = list(source.quotes())
    ids = upsert_companies(session, quotes)
    today = datetime.now(SLT).date()
    n = 0
    for q in quotes:
        if q.price is None or q.last_traded_at is None:
            continue
        traded_on: date = q.last_traded_at.astimezone(SLT).date()
        if traded_on != today:
            continue
        bar = dm.PriceBar(
            date=traded_on,
            open=q.open,
            high=q.high,
            low=q.low,
            close=q.price,
            volume=q.share_volume,
            turnover=q.turnover,
        )
        n += upsert_prices(session, ids[q.symbol], [bar])
    return n


def backfill_prices(session: Session, source: MarketDataSource, ticker: str) -> int:
    company_id = session.scalar(select(db.Company.id).where(db.Company.ticker == ticker))
    if company_id is None:
        raise LookupError(f"unknown ticker {ticker}")
    return upsert_prices(session, company_id, source.price_history(ticker))


def sync_announcements(session: Session, source: MarketDataSource) -> int:
    items = list(source.announcements())
    ids = _company_ids(session)
    rows = [
        {
            "source": source.name,
            "source_id": a.source_id,
            "company_id": ids.get(a.symbol) if a.symbol else None,
            "published_at": a.published_at,
            "category": a.category,
            "title": a.title,
            "url": a.document_url,
        }
        for a in items
    ]
    if not rows:
        return 0
    stmt = (
        insert(db.Announcement)
        .values(rows)
        .on_conflict_do_nothing(index_elements=[db.Announcement.source, db.Announcement.source_id])
        .returning(db.Announcement.id)
    )
    added = len(session.execute(stmt).all())
    session.commit()
    return added


def sync_financial_reports(session: Session, source: MarketDataSource, ticker: str) -> int:
    company_id = session.scalar(select(db.Company.id).where(db.Company.ticker == ticker))
    if company_id is None:
        raise LookupError(f"unknown ticker {ticker}")
    rows = [
        {
            "source": source.name,
            "source_id": r.source_id,
            "company_id": company_id,
            "title": r.title,
            "url": r.document_url,
            "uploaded_at": r.uploaded_at,
            "period_type": db.PeriodType(r.period_type.value),
        }
        for r in source.financial_reports(ticker)
    ]
    if not rows:
        return 0
    stmt = (
        insert(db.Filing)
        .values(rows)
        .on_conflict_do_nothing(index_elements=[db.Filing.source, db.Filing.source_id])
        .returning(db.Filing.id)
    )
    added = len(session.execute(stmt).all())
    session.commit()
    return added


def download_pending_filings(
    session: Session, source: MarketDataSource, store: ObjectStore, limit: int = 20
) -> int:
    """Fetch statement PDFs not yet stored. PDFs are kept forever as the source of truth."""
    filings = session.scalars(
        select(db.Filing)
        .where(db.Filing.extraction_status == db.ExtractionStatus.PENDING)
        .order_by(db.Filing.uploaded_at.desc().nulls_last())
        .limit(limit)
    ).all()
    done = 0
    for f in filings:
        try:
            data = source.download(f.url)
        except Exception:
            log.exception("download failed for filing %s", f.id)
            continue
        if not data.startswith(b"%PDF"):
            log.warning("filing %s is not a PDF (%d bytes)", f.id, len(data))
            f.extraction_status = db.ExtractionStatus.FAILED
            session.commit()
            continue
        key, digest = content_key("filings", data, "pdf")
        if not store.exists(key):
            store.put(key, data, "application/pdf")
        f.pdf_object_key, f.pdf_sha256 = key, digest
        f.extraction_status = db.ExtractionStatus.DOWNLOADED
        session.commit()
        done += 1
    return done
