"""Database schema (design plan section 4). Alembic migrations are generated from these models.

Statements are long-format line items keyed to canonical account codes, so ratios are plain
SQL or pandas over one table. Derived rows carry an `inputs_hash` so every verdict can be
traced back to the filing pages it came from.
"""

from __future__ import annotations

import enum
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

EMBEDDING_DIM = 1024
PRICE = Numeric(18, 4)
MONEY = Numeric(24, 4)


class Base(DeclarativeBase):
    pass


def _enum(e: type[enum.Enum], name: str) -> Enum:
    return Enum(e, name=name, values_callable=lambda x: [m.value for m in x])


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


# ----------------------------------------------------------------------------- market data


class CompanyStatus(enum.StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    DELISTED = "delisted"


class Sector(Base):
    __tablename__ = "sectors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    gics_like_code: Mapped[str | None] = mapped_column(String(16))


class Company(TimestampMixin, Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ticker: Mapped[str] = mapped_column(String(24), unique=True, comment="e.g. JKH.N0000")
    name: Mapped[str] = mapped_column(String(200))
    sector_id: Mapped[int | None] = mapped_column(ForeignKey("sectors.id"))
    isin: Mapped[str | None] = mapped_column(String(12), unique=True)
    listed_on: Mapped[date | None] = mapped_column(Date)
    fiscal_year_end: Mapped[int | None] = mapped_column(
        SmallInteger, comment="Month number, e.g. 3 for 31 March"
    )
    status: Mapped[CompanyStatus] = mapped_column(
        _enum(CompanyStatus, "company_status"), default=CompanyStatus.ACTIVE
    )
    source_ref: Mapped[str | None] = mapped_column(
        String(64), comment="The data source's own id for this security"
    )

    sector: Mapped[Sector | None] = relationship()
    latest_quote: Mapped[QuoteLatest | None] = relationship(back_populates="company", uselist=False)


class PriceDaily(Base):
    """One row per company per trading day. A TimescaleDB hypertable where available."""

    __tablename__ = "prices_daily"

    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), primary_key=True
    )
    date: Mapped[date] = mapped_column(Date, primary_key=True)
    open: Mapped[Decimal | None] = mapped_column(PRICE)
    high: Mapped[Decimal | None] = mapped_column(PRICE)
    low: Mapped[Decimal | None] = mapped_column(PRICE)
    close: Mapped[Decimal] = mapped_column(PRICE)
    volume: Mapped[int | None] = mapped_column(BigInteger)
    turnover: Mapped[Decimal | None] = mapped_column(MONEY)


class QuoteLatest(Base):
    """Latest intraday snapshot per company, overwritten on every poll."""

    __tablename__ = "quotes_latest"

    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), primary_key=True
    )
    price: Mapped[Decimal | None] = mapped_column(PRICE)
    change: Mapped[Decimal | None] = mapped_column(PRICE)
    change_pct: Mapped[Decimal | None] = mapped_column(Numeric(9, 4))
    open: Mapped[Decimal | None] = mapped_column(PRICE)
    high: Mapped[Decimal | None] = mapped_column(PRICE)
    low: Mapped[Decimal | None] = mapped_column(PRICE)
    previous_close: Mapped[Decimal | None] = mapped_column(PRICE)
    share_volume: Mapped[int | None] = mapped_column(BigInteger)
    trade_count: Mapped[int | None] = mapped_column(Integer)
    turnover: Mapped[Decimal | None] = mapped_column(MONEY)
    market_cap: Mapped[Decimal | None] = mapped_column(MONEY)
    last_traded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    company: Mapped[Company] = relationship(back_populates="latest_quote")


class MarketSnapshot(Base):
    """Index levels and market totals, one row per poll."""

    __tablename__ = "market_snapshots"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    as_of: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    aspi: Mapped[Decimal | None] = mapped_column(PRICE)
    aspi_change_pct: Mapped[Decimal | None] = mapped_column(Numeric(9, 4))
    spsl20: Mapped[Decimal | None] = mapped_column(PRICE)
    spsl20_change_pct: Mapped[Decimal | None] = mapped_column(Numeric(9, 4))
    turnover: Mapped[Decimal | None] = mapped_column(MONEY)
    share_volume: Mapped[int | None] = mapped_column(BigInteger)
    trade_count: Mapped[int | None] = mapped_column(Integer)


class Announcement(TimestampMixin, Base):
    __tablename__ = "announcements"
    __table_args__ = (UniqueConstraint("source", "source_id"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    source: Mapped[str] = mapped_column(String(32))
    source_id: Mapped[str] = mapped_column(String(64))
    company_id: Mapped[int | None] = mapped_column(
        ForeignKey("companies.id", ondelete="SET NULL"), index=True
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    category: Mapped[str | None] = mapped_column(String(120))
    title: Mapped[str] = mapped_column(Text)
    url: Mapped[str | None] = mapped_column(Text)
    pdf_object_key: Mapped[str | None] = mapped_column(Text)
    summary_en: Mapped[str | None] = mapped_column(Text)


class PeriodType(enum.StrEnum):
    QUARTERLY = "Q"
    ANNUAL = "A"


class ExtractionStatus(enum.StrEnum):
    PENDING = "pending"
    DOWNLOADED = "downloaded"
    EXTRACTED = "extracted"
    VALIDATED = "validated"
    NEEDS_REVIEW = "needs_review"
    FAILED = "failed"


class Filing(TimestampMixin, Base):
    """One row per financial statement PDF."""

    __tablename__ = "filings"
    __table_args__ = (UniqueConstraint("source", "source_id"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    source: Mapped[str] = mapped_column(String(32))
    source_id: Mapped[str] = mapped_column(String(64))
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(Text)
    url: Mapped[str] = mapped_column(Text)
    uploaded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    period_end: Mapped[date | None] = mapped_column(Date)
    period_type: Mapped[PeriodType] = mapped_column(_enum(PeriodType, "period_type"))
    consolidated: Mapped[bool | None] = mapped_column(Boolean)
    currency: Mapped[str | None] = mapped_column(String(3))
    pdf_object_key: Mapped[str | None] = mapped_column(Text)
    pdf_sha256: Mapped[str | None] = mapped_column(String(64))
    page_count: Mapped[int | None] = mapped_column(Integer)
    extraction_status: Mapped[ExtractionStatus] = mapped_column(
        _enum(ExtractionStatus, "extraction_status"), default=ExtractionStatus.PENDING, index=True
    )


class StatementKind(enum.StrEnum):
    INCOME = "IS"
    BALANCE = "BS"
    CASH_FLOW = "CF"


class StatementLine(Base):
    __tablename__ = "statement_lines"

    filing_id: Mapped[int] = mapped_column(
        ForeignKey("filings.id", ondelete="CASCADE"), primary_key=True
    )
    statement: Mapped[StatementKind] = mapped_column(
        _enum(StatementKind, "statement_kind"), primary_key=True
    )
    account_code: Mapped[str] = mapped_column(String(48), primary_key=True)
    value: Mapped[Decimal] = mapped_column(MONEY)
    unit: Mapped[str] = mapped_column(String(16), comment="LKR, LKR '000, LKR Mn")
    source_page: Mapped[int | None] = mapped_column(Integer)
    confidence: Mapped[Decimal | None] = mapped_column(Numeric(4, 3))


class FilingChunk(Base):
    __tablename__ = "filing_chunks"

    filing_id: Mapped[int] = mapped_column(
        ForeignKey("filings.id", ondelete="CASCADE"), primary_key=True
    )
    page: Mapped[int] = mapped_column(Integer, primary_key=True)
    chunk: Mapped[int] = mapped_column(SmallInteger, primary_key=True, default=0)
    text: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(EMBEDDING_DIM))


class Metric(Base):
    __tablename__ = "metrics"

    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), primary_key=True
    )
    as_of: Mapped[date] = mapped_column(Date, primary_key=True)
    metric_code: Mapped[str] = mapped_column(String(48), primary_key=True)
    value: Mapped[Decimal | None] = mapped_column(Numeric(24, 8))
    inputs_hash: Mapped[str] = mapped_column(String(64))


class Verdict(enum.StrEnum):
    BUY = "BUY"
    HOLD = "HOLD"
    SELL = "SELL"


class Analysis(Base):
    __tablename__ = "analyses"
    __table_args__ = (Index("ix_analyses_company_as_of", "company_id", "as_of"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"))
    as_of: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    verdict: Mapped[Verdict] = mapped_column(_enum(Verdict, "verdict"))
    confidence: Mapped[int] = mapped_column(SmallInteger)
    explanation: Mapped[dict[str, Any]] = mapped_column(
        JSONB, comment="Keyed by locale: en, si, ta"
    )
    evidence: Mapped[dict[str, Any]] = mapped_column(JSONB)
    model: Mapped[str] = mapped_column(String(64))
    prompt_version: Mapped[str] = mapped_column(String(32))
    inputs_hash: Mapped[str] = mapped_column(String(64))
    cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(10, 6))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# ----------------------------------------------------------------------------- users


class Plan(enum.StrEnum):
    FREE = "free"
    PLUS = "plus"


class User(Base):
    """Profile row for a Supabase auth user; `id` equals auth.users.id."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    display_name: Mapped[str | None] = mapped_column(String(120))
    locale: Mapped[str] = mapped_column(String(8), default="en")
    plan: Mapped[Plan] = mapped_column(_enum(Plan, "plan"), default=Plan.FREE)
    invited: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CredentialStatus(enum.StrEnum):
    UNTESTED = "untested"
    VALID = "valid"
    INVALID = "invalid"


class AiCredential(TimestampMixin, Base):
    """A bring-your-own API key, envelope encrypted. Never returned in full."""

    __tablename__ = "ai_credentials"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    provider: Mapped[str] = mapped_column(String(32), primary_key=True, default="anthropic")
    ciphertext: Mapped[bytes] = mapped_column(LargeBinary)
    wrapped_data_key: Mapped[bytes] = mapped_column(LargeBinary)
    key_last4: Mapped[str] = mapped_column(String(4))
    monthly_cap_usd: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    status: Mapped[CredentialStatus] = mapped_column(
        _enum(CredentialStatus, "credential_status"), default=CredentialStatus.UNTESTED
    )
    last_tested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class BilledTo(enum.StrEnum):
    FREE = "free"
    PLUS = "plus"
    BYO = "byo"


class UsageEvent(Base):
    __tablename__ = "usage_events"
    __table_args__ = (Index("ix_usage_events_user_created", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(32), comment="analysis | chat | key_test")
    analysis_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("analyses.id", ondelete="SET NULL")
    )
    tokens_in: Mapped[int] = mapped_column(Integer, default=0)
    tokens_out: Mapped[int] = mapped_column(Integer, default=0)
    cost_usd: Mapped[Decimal] = mapped_column(Numeric(10, 6), default=Decimal(0))
    billed_to: Mapped[BilledTo] = mapped_column(_enum(BilledTo, "billed_to"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    actor: Mapped[str] = mapped_column(String(64))
    action: Mapped[str] = mapped_column(String(64))
    target: Mapped[str | None] = mapped_column(String(200))
    detail: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class IngestRun(Base):
    """One row per ingestion task run, for the 'ingestion lagging' alert."""

    __tablename__ = "ingest_runs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    task: Mapped[str] = mapped_column(String(64), index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ok: Mapped[bool | None] = mapped_column(Boolean)
    rows: Mapped[int | None] = mapped_column(Integer)
    error: Mapped[str | None] = mapped_column(Text)
