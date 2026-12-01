"""Response models for /v1. Money and prices serialize as decimal strings (plan section 5)."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class IndexOut(Out):
    code: Literal["ASPI", "SPSL20"]
    value: Decimal | None
    change_pct: Decimal | None


class Mover(Out):
    ticker: str
    name: str
    price: Decimal | None
    change_pct: Decimal | None


class AnnouncementOut(Out):
    id: int
    ticker: str | None
    published_at: datetime | None
    category: str | None
    title: str
    url: str | None


class MarketSummaryOut(Out):
    currency: Literal["LKR"] = "LKR"
    as_of: datetime | None
    indices: list[IndexOut]
    turnover: Decimal | None
    share_volume: int | None
    trade_count: int | None
    gainers: list[Mover]
    losers: list[Mover]
    latest_announcements: list[AnnouncementOut]


class QuoteOut(Out):
    price: Decimal | None
    change: Decimal | None
    change_pct: Decimal | None
    open: Decimal | None
    high: Decimal | None
    low: Decimal | None
    previous_close: Decimal | None
    share_volume: int | None
    turnover: Decimal | None
    market_cap: Decimal | None
    last_traded_at: datetime | None


class CompanySummary(Out):
    ticker: str
    name: str
    sector: str | None
    price: Decimal | None
    change_pct: Decimal | None


class CompanyPage(Out):
    items: list[CompanySummary]
    next_cursor: str | None


class CompanyDetail(Out):
    ticker: str
    name: str
    sector: str | None
    isin: str | None
    status: str
    currency: Literal["LKR"] = "LKR"
    quote: QuoteOut | None


class PriceBarOut(Out):
    date: date
    open: Decimal | None
    high: Decimal | None
    low: Decimal | None
    close: Decimal
    volume: int | None


class PricesOut(Out):
    ticker: str
    currency: Literal["LKR"] = "LKR"
    bars: list[PriceBarOut]


class Health(Out):
    status: Literal["ok", "degraded"]
    database: bool
    version: str
