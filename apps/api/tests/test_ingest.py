from datetime import date
from pathlib import Path
from unittest.mock import patch

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from cse_lens import ingest
from cse_lens.datasource import MarketDataSource
from cse_lens.datasource.cse_web import SLT
from cse_lens.db import models as db
from cse_lens.storage import LocalStore
from tests.conftest import FakeSource, T

pytestmark = pytest.mark.db


def test_fake_source_satisfies_protocol(fake_source: FakeSource) -> None:
    assert isinstance(fake_source, MarketDataSource)


def test_sync_quotes_is_idempotent(session: Session, fake_source: FakeSource) -> None:
    assert ingest.sync_quotes(session, fake_source) == 3
    assert ingest.sync_quotes(session, fake_source) == 3
    assert session.scalar(select(func.count()).select_from(db.Company)) == 3
    q = session.scalar(
        select(db.QuoteLatest).join(db.Company).where(db.Company.ticker == "JKH.N0000")
    )
    assert q is not None and str(q.price) == "201.5000"


def test_record_close_writes_todays_bar_for_traded_stocks(
    session: Session, fake_source: FakeSource
) -> None:
    with patch("cse_lens.ingest.datetime") as dt:
        dt.now.side_effect = lambda tz=None: T.astimezone(tz)
        assert ingest.record_close(session, fake_source) == 2
    bars = session.scalars(select(db.PriceDaily)).all()
    assert {b.date for b in bars} == {T.astimezone(SLT).date()}


def test_backfill_prices(session: Session, fake_source: FakeSource) -> None:
    ingest.sync_quotes(session, fake_source)
    assert ingest.backfill_prices(session, fake_source, "JKH.N0000") == 3
    assert ingest.backfill_prices(session, fake_source, "JKH.N0000") == 3
    dates = session.scalars(select(db.PriceDaily.date).order_by(db.PriceDaily.date)).all()
    assert dates == [date(2026, 11, 27), date(2026, 11, 28), date(2026, 11, 30)]
    with pytest.raises(LookupError):
        ingest.backfill_prices(session, fake_source, "NOPE")


def test_announcements_dedupe_and_link_companies(session: Session, fake_source: FakeSource) -> None:
    ingest.sync_quotes(session, fake_source)
    assert ingest.sync_announcements(session, fake_source) == 2
    assert ingest.sync_announcements(session, fake_source) == 0
    linked = session.scalars(
        select(db.Announcement).where(db.Announcement.company_id.is_not(None))
    ).all()
    assert [a.source_id for a in linked] == ["1"]


def test_filings_discovered_and_downloaded(
    session: Session, fake_source: FakeSource, tmp_path: Path
) -> None:
    ingest.sync_quotes(session, fake_source)
    assert ingest.sync_financial_reports(session, fake_source, "JKH.N0000") == 2
    store = LocalStore(tmp_path)
    assert ingest.download_pending_filings(session, fake_source, store) == 1
    by_id = {f.source_id: f for f in session.scalars(select(db.Filing)).all()}
    good, bad = by_id["q1"], by_id["a1"]
    assert good.extraction_status == db.ExtractionStatus.DOWNLOADED
    assert good.pdf_object_key and store.exists(good.pdf_object_key)
    assert bad.extraction_status == db.ExtractionStatus.FAILED
    assert ingest.download_pending_filings(session, fake_source, store) == 0
