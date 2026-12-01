"""The data-source contract."""

from collections.abc import Sequence
from typing import Protocol, runtime_checkable

from cse_lens.datasource.models import (
    Announcement,
    FinancialReport,
    MarketSummary,
    PriceBar,
    Quote,
)


class DataSourceError(RuntimeError):
    """The source failed or returned something we could not parse."""


@runtime_checkable
class MarketDataSource(Protocol):
    """Everything CSE Lens needs from a market data provider.

    Implementations must be polite to their upstream: rate limiting and retries are
    their responsibility, not the caller's.
    """

    name: str

    def quotes(self) -> Sequence[Quote]:
        """Latest quote for every listed security (also serves as the symbol list)."""
        ...

    def market_summary(self) -> MarketSummary:
        """Index levels and market-wide turnover for the current or last session."""
        ...

    def price_history(self, symbol: str) -> Sequence[PriceBar]:
        """Daily bars for one security, oldest first, as far back as the source allows."""
        ...

    def announcements(self) -> Sequence[Announcement]:
        """Recent company announcements, newest first."""
        ...

    def financial_reports(self, symbol: str) -> Sequence[FinancialReport]:
        """Interim and annual financial statement documents for one security."""
        ...

    def download(self, url: str) -> bytes:
        """Fetch a document (statement PDF) previously returned by this source."""
        ...

    def close(self) -> None: ...
