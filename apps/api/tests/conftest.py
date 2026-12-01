"""Shared fixtures. Tests marked `db` need Postgres at TEST_DATABASE_URL (CI provides one)."""

import os
from collections.abc import Iterator
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from cse_lens.datasource import models as dm

API_DIR = Path(__file__).resolve().parents[1]
TEST_DB = os.environ.get("TEST_DATABASE_URL")


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    if not TEST_DB:
        pytest.skip("TEST_DATABASE_URL not set")
    os.environ["DATABASE_URL"] = TEST_DB
    from cse_lens.config import get_settings

    get_settings.cache_clear()
    cfg = Config(str(API_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(API_DIR / "migrations"))
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    eng = create_engine(TEST_DB)
    yield eng
    eng.dispose()


TABLES = (
    "usage_events, ai_credentials, users, analyses, metrics, filing_chunks, statement_lines, "
    "filings, announcements, market_snapshots, quotes_latest, prices_daily, companies, sectors, "
    "ingest_runs, audit_log"
)


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    with engine.begin() as conn:
        conn.execute(text(f"truncate {TABLES} restart identity cascade"))
    with sessionmaker(engine, expire_on_commit=False)() as s:
        yield s


@pytest.fixture
def client(session: Session) -> Iterator[TestClient]:
    from cse_lens.api.main import create_app
    from cse_lens.db.session import get_db

    app = create_app()
    app.dependency_overrides[get_db] = lambda: session
    with TestClient(app) as c:
        yield c


T = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)  # 14:30 SLT


class FakeSource:
    """In-memory MarketDataSource for ingestion tests."""

    name = "fake"

    def __init__(self) -> None:
        self.downloads: dict[str, bytes] = {}

    def quotes(self) -> list[dm.Quote]:
        return [
            dm.Quote(
                symbol="JKH.N0000",
                name="JOHN KEELLS HOLDINGS PLC",
                price=Decimal("201.5"),
                change_pct=Decimal("1.87"),
                open=Decimal(198),
                high=Decimal(203),
                low=Decimal(198),
                share_volume=2_000_000,
                turnover=Decimal("4.1e8"),
                last_traded_at=T,
            ),
            dm.Quote(
                symbol="COMB.N0000",
                name="COMMERCIAL BANK OF CEYLON PLC",
                price=Decimal("134.75"),
                change_pct=Decimal("-0.92"),
                last_traded_at=T,
            ),
            dm.Quote(symbol="NTP.N0000", name="NO TRADES PLC", price=None),
        ]

    def market_summary(self) -> dm.MarketSummary:
        return dm.MarketSummary(
            as_of=T,
            turnover=Decimal("3.4e9"),
            share_volume=98_000_000,
            trade_count=15_234,
            indices=[
                dm.IndexValue(
                    code=dm.IndexCode.ASPI, value=Decimal("21543.21"), change_pct=Decimal("0.56")
                ),
                dm.IndexValue(
                    code=dm.IndexCode.SPSL20, value=Decimal("6231.4"), change_pct=Decimal("-0.2")
                ),
            ],
        )

    def price_history(self, symbol: str) -> list[dm.PriceBar]:
        return [
            dm.PriceBar(
                date=date(2026, 11, d),
                open=None,
                high=None,
                low=None,
                close=Decimal(190 + d),
                volume=1000 * d,
            )
            for d in (27, 28, 30)
        ]

    def announcements(self) -> list[dm.Announcement]:
        return [
            dm.Announcement(
                source_id="1",
                symbol="JKH.N0000",
                company_name="JKH",
                category="FINANCIAL STATEMENTS",
                title="Interim statements Q2",
                published_at=T,
                document_url="https://cdn.example/a.pdf",
            ),
            dm.Announcement(
                source_id="2",
                symbol="UNKNOWN.N0000",
                company_name=None,
                category=None,
                title="Other",
                published_at=None,
                document_url=None,
            ),
        ]

    def financial_reports(self, symbol: str) -> list[dm.FinancialReport]:
        return [
            dm.FinancialReport(
                source_id="q1",
                symbol=symbol,
                title="Q2 2026/27",
                period_type=dm.PeriodType.QUARTERLY,
                uploaded_at=T,
                document_url="https://cdn.example/q1.pdf",
            ),
            dm.FinancialReport(
                source_id="a1",
                symbol=symbol,
                title="Annual report",
                period_type=dm.PeriodType.ANNUAL,
                uploaded_at=None,
                document_url="https://cdn.example/bad.pdf",
            ),
        ]

    def download(self, url: str) -> bytes:
        return b"<html>not found</html>" if "bad" in url else b"%PDF-1.7 " + url.encode()

    def close(self) -> None:
        pass


@pytest.fixture
def fake_source() -> FakeSource:
    return FakeSource()
