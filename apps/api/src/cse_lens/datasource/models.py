"""Source-neutral market data models.

These are the only shapes the rest of the app sees, so a licensed feed can replace the
cse.lk client without touching ingestion, storage or the API.
"""

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True)


class Quote(_Model):
    symbol: str
    name: str
    price: Decimal | None
    change: Decimal | None = None
    change_pct: Decimal | None = None
    open: Decimal | None = None
    high: Decimal | None = None
    low: Decimal | None = None
    previous_close: Decimal | None = None
    share_volume: int | None = None
    trade_count: int | None = None
    turnover: Decimal | None = None
    market_cap: Decimal | None = None
    last_traded_at: datetime | None = None


class IndexCode(StrEnum):
    ASPI = "ASPI"
    SPSL20 = "SPSL20"


class IndexValue(_Model):
    code: IndexCode
    value: Decimal
    change: Decimal | None = None
    change_pct: Decimal | None = None
    high: Decimal | None = None
    low: Decimal | None = None


class MarketSummary(_Model):
    as_of: datetime | None
    turnover: Decimal | None
    share_volume: int | None
    trade_count: int | None
    indices: list[IndexValue]


class PriceBar(_Model):
    date: date
    open: Decimal | None
    high: Decimal | None
    low: Decimal | None
    close: Decimal
    volume: int | None = None
    turnover: Decimal | None = None


class Announcement(_Model):
    source_id: str
    symbol: str | None
    company_name: str | None
    category: str | None
    title: str
    published_at: datetime | None
    document_url: str | None


class PeriodType(StrEnum):
    QUARTERLY = "Q"
    ANNUAL = "A"


class FinancialReport(_Model):
    source_id: str
    symbol: str
    title: str
    period_type: PeriodType
    uploaded_at: datetime | None
    document_url: str
