"""Client for the undocumented JSON endpoints behind www.cse.lk.

The CSE does not publish an API. The site's own pages call form-encoded POST endpoints under
https://www.cse.lk/api/ and serve documents from https://cdn.cse.lk/. Field names below were
taken from those responses; parsing is deliberately tolerant (several aliases per field,
unknown fields ignored) and every endpoint is covered by the `cse-smoke` workflow so a change
on their side shows up as a failed smoke run rather than as bad data.

Politeness rules (docs/decisions.md #6): one request at a time, a minimum gap between
requests, backoff on 429/5xx with Retry-After respected, and an honest User-Agent.
"""

from __future__ import annotations

import logging
import random
import re
import time
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any
from urllib.parse import urljoin

import httpx

from cse_lens.config import Settings
from cse_lens.datasource.base import DataSourceError
from cse_lens.datasource.models import (
    Announcement,
    FinancialReport,
    IndexCode,
    IndexValue,
    MarketSummary,
    PeriodType,
    PriceBar,
    Quote,
)
from cse_lens.datasource.ratelimit import MinIntervalLimiter

log = logging.getLogger(__name__)

SLT = timezone(timedelta(hours=5, minutes=30), "SLT")
RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})

# Endpoint names, kept in one place so the smoke test can iterate over them.
EP_TRADE_SUMMARY = "tradeSummary"
EP_MARKET_SUMMARY = "marketSummery"  # sic: the site's spelling
EP_ASPI = "aspiData"
EP_SNP = "snpData"
EP_COMPANY_INFO = "companyInfoSummery"  # sic
EP_CHART = "companyChartDataByStock"
EP_ANNOUNCEMENTS = "approvedAnnouncement"
EP_FINANCIALS = "financials"

JsonObj = Mapping[str, Any]


class CseWebSource:
    name = "cse_web"

    def __init__(
        self,
        base_url: str = "https://www.cse.lk/api/",
        cdn_url: str = "https://cdn.cse.lk/",
        *,
        min_interval: float = 1.5,
        timeout: float = 20.0,
        max_retries: int = 3,
        user_agent: str = "CSE-Lens/0.1",
        client: httpx.Client | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.base_url = base_url if base_url.endswith("/") else base_url + "/"
        self.cdn_url = cdn_url if cdn_url.endswith("/") else cdn_url + "/"
        self.max_retries = max_retries
        self._sleep = sleep
        self._limiter = MinIntervalLimiter(min_interval, sleep=sleep)
        self._client = client or httpx.Client(
            timeout=timeout,
            headers={
                "User-Agent": user_agent,
                "Accept": "application/json, text/plain, */*",
                "Origin": "https://www.cse.lk",
                "Referer": "https://www.cse.lk/",
            },
            follow_redirects=True,
        )
        self._stock_ids: dict[str, int] = {}

    @classmethod
    def from_settings(cls, s: Settings) -> CseWebSource:
        return cls(
            s.cse_base_url,
            s.cse_cdn_url,
            min_interval=s.cse_min_interval_s,
            timeout=s.cse_timeout_s,
            max_retries=s.cse_max_retries,
            user_agent=s.cse_user_agent,
        )

    def close(self) -> None:
        self._client.close()

    # ------------------------------------------------------------------ transport

    def _request(
        self, method: str, url: str, data: Mapping[str, Any] | None = None
    ) -> httpx.Response:
        attempt = 0
        while True:
            self._limiter.wait()
            try:
                resp = self._client.request(method, url, data=data)
            except httpx.TransportError as exc:
                if attempt >= self.max_retries:
                    raise DataSourceError(f"{url}: {exc}") from exc
                self._backoff(attempt, None)
                attempt += 1
                continue
            if resp.status_code in RETRY_STATUSES and attempt < self.max_retries:
                self._backoff(attempt, resp.headers.get("Retry-After"))
                attempt += 1
                continue
            if resp.status_code >= 400:
                raise DataSourceError(f"{url}: HTTP {resp.status_code}")
            return resp

    def _backoff(self, attempt: int, retry_after: str | None) -> None:
        delay = 2.0**attempt + random.uniform(0, 0.5)  # noqa: S311 - jitter, not crypto
        if retry_after and retry_after.isdigit():
            delay = max(delay, float(retry_after))
            self._limiter.push_back(delay)
        log.warning("cse.lk backoff %.1fs (attempt %d)", delay, attempt + 1)
        self._sleep(delay)

    def _post(self, endpoint: str, data: Mapping[str, Any] | None = None) -> Any:
        resp = self._request("POST", urljoin(self.base_url, endpoint), data or {})
        try:
            return resp.json()
        except ValueError as exc:
            raise DataSourceError(f"{endpoint}: response was not JSON") from exc

    def download(self, url: str) -> bytes:
        return self._request("GET", self.document_url(url)).content

    def document_url(self, path: str) -> str:
        if path.startswith(("http://", "https://")):
            return path
        return urljoin(self.cdn_url, path.lstrip("/"))

    # ------------------------------------------------------------------ endpoints

    def quotes(self) -> list[Quote]:
        payload = self._post(EP_TRADE_SUMMARY)
        rows = _list(payload, "reqTradeSummery", "reqTradeSummary")
        out: list[Quote] = []
        for r in rows:
            symbol = _str(r, "symbol")
            if not symbol:
                continue
            if (sid := _int(r, "id")) is not None:
                self._stock_ids[symbol] = sid
            out.append(
                Quote(
                    symbol=symbol,
                    name=_str(r, "name") or symbol,
                    price=_dec(r, "price", "lastTradedPrice", "closingPrice"),
                    change=_dec(r, "change"),
                    change_pct=_dec(r, "percentageChange", "changePercentage"),
                    open=_dec(r, "open"),
                    high=_dec(r, "high"),
                    low=_dec(r, "low"),
                    previous_close=_dec(r, "previousClose"),
                    share_volume=_int(r, "sharevolume", "shareVolume"),
                    trade_count=_int(r, "tradevolume", "tradeVolume"),
                    turnover=_dec(r, "turnover"),
                    market_cap=_dec(r, "marketCap"),
                    last_traded_at=_ts(r, "lastTradedTime"),
                )
            )
        return out

    def market_summary(self) -> MarketSummary:
        summary = _obj(self._post(EP_MARKET_SUMMARY))
        indices = [
            _index(IndexCode.ASPI, _obj(self._post(EP_ASPI))),
            _index(IndexCode.SPSL20, _obj(self._post(EP_SNP))),
        ]
        return MarketSummary(
            as_of=_ts(summary, "tradeDate", "date"),
            turnover=_dec(summary, "tradeVolume", "turnover"),
            share_volume=_int(summary, "shareVolume"),
            trade_count=_int(summary, "trades", "noOfTrades"),
            indices=[i for i in indices if i is not None],
        )

    def stock_id(self, symbol: str) -> int:
        """The site's numeric id for a symbol, needed by the chart endpoint."""
        if symbol not in self._stock_ids:
            info = _obj(_obj(self._post(EP_COMPANY_INFO, {"symbol": symbol})).get("reqSymbolInfo"))
            sid = _int(info, "id")
            if sid is None:
                raise DataSourceError(f"{EP_COMPANY_INFO}: no id for {symbol}")
            self._stock_ids[symbol] = sid
        return self._stock_ids[symbol]

    def price_history(self, symbol: str, period: int = 5) -> list[PriceBar]:
        """Daily bars. `period` is the site's range selector; 5 is the longest it offers."""
        payload = self._post(EP_CHART, {"stockId": self.stock_id(symbol), "period": period})
        rows = _list(payload, "chartData", "reqChartData")
        bars: dict[date, PriceBar] = {}
        for r in rows:
            ts = _ts(r, "t", "trade_date", "tradeDate", "date")
            close = _dec(r, "c", "p", "close", "price")
            if ts is None or close is None:
                continue
            d = ts.astimezone(SLT).date()
            bars[d] = PriceBar(
                date=d,
                open=_dec(r, "o", "open"),
                high=_dec(r, "h", "high"),
                low=_dec(r, "l", "low"),
                close=close,
                volume=_int(r, "q", "v", "volume", "qty"),
                turnover=_dec(r, "turnover"),
            )
        return [bars[d] for d in sorted(bars)]

    def announcements(self) -> list[Announcement]:
        payload = self._post(EP_ANNOUNCEMENTS)
        rows = _list(payload, "approvedAnnouncements", "reqAnnouncements")
        out: list[Announcement] = []
        for r in rows:
            sid = _str(r, "announcementId", "id")
            title = _str(r, "title", "announcementCategory", "fileText", "remarks")
            if not sid or not title:
                continue
            path = _str(r, "path", "filePath", "url")
            out.append(
                Announcement(
                    source_id=sid,
                    symbol=_str(r, "symbol"),
                    company_name=_str(r, "company", "name", "companyName"),
                    category=_str(r, "announcementCategory", "category"),
                    title=title,
                    published_at=_ts(r, "dateOfAnnouncement", "createdDate", "uploadedDate"),
                    document_url=self.document_url(path) if path else None,
                )
            )
        return out

    def financial_reports(self, symbol: str) -> list[FinancialReport]:
        payload = _obj(self._post(EP_FINANCIALS, {"symbol": symbol}))
        out: list[FinancialReport] = []
        for key, ptype in (
            ("infoAnnualData", PeriodType.ANNUAL),
            ("infoQuarterlyData", PeriodType.QUARTERLY),
        ):
            for r in _list(payload, key):
                path = _str(r, "path")
                sid = _str(r, "id")
                if not path or not sid:
                    continue
                out.append(
                    FinancialReport(
                        source_id=sid,
                        symbol=symbol,
                        title=_str(r, "fileText", "title", "name") or path.rsplit("/", 1)[-1],
                        period_type=ptype,
                        uploaded_at=_ts(r, "uploadedDate", "createdDate"),
                        document_url=self.document_url(path),
                    )
                )
        return out


# ---------------------------------------------------------------------- parsing helpers


def _obj(v: Any) -> JsonObj:
    return v if isinstance(v, Mapping) else {}


def _list(payload: Any, *keys: str) -> Sequence[JsonObj]:
    if isinstance(payload, list):
        return [r for r in payload if isinstance(r, Mapping)]
    obj = _obj(payload)
    for k in keys:
        v = obj.get(k)
        if isinstance(v, list):
            return [r for r in v if isinstance(r, Mapping)]
    return []


def _pick(r: JsonObj, keys: Sequence[str]) -> Any:
    for k in keys:
        v = r.get(k)
        if v is not None and v != "":
            return v
    return None


def _str(r: JsonObj, *keys: str) -> str | None:
    v = _pick(r, keys)
    if v is None:
        return None
    return str(v).strip() or None


def _dec(r: JsonObj, *keys: str) -> Decimal | None:
    v = _pick(r, keys)
    if v is None or isinstance(v, bool):
        return None
    try:
        d = Decimal(str(v).replace(",", "").strip())
    except InvalidOperation:
        return None
    return d if d.is_finite() else None


def _int(r: JsonObj, *keys: str) -> int | None:
    d = _dec(r, *keys)
    return int(d) if d is not None else None


_DATE_FORMATS = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d",
    "%d %b %Y",
    "%d-%b-%Y",
    "%b %d, %Y",
    "%d/%m/%Y",
)


def _ts(r: JsonObj, *keys: str) -> datetime | None:
    """Epoch milliseconds/seconds or one of the site's date strings, read as Sri Lanka time."""
    v = _pick(r, keys)
    if v is None:
        return None
    if isinstance(v, int | float) or (isinstance(v, str) and re.fullmatch(r"\d{10,13}", v)):
        n = float(v)
        return datetime.fromtimestamp(n / 1000 if n > 1e11 else n, tz=UTC)
    s = str(v).strip()
    try:
        dt = datetime.fromisoformat(s)
        return dt if dt.tzinfo else dt.replace(tzinfo=SLT)
    except ValueError:
        pass
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).replace(tzinfo=SLT)
        except ValueError:
            continue
    log.debug("unparsed date %r", v)
    return None


def _index(code: IndexCode, r: JsonObj) -> IndexValue | None:
    value = _dec(r, "value", "indexValue")
    if value is None:
        return None
    return IndexValue(
        code=code,
        value=value,
        change=_dec(r, "change"),
        change_pct=_dec(r, "percentage", "changePercentage"),
        high=_dec(r, "highValue", "high"),
        low=_dec(r, "lowValue", "low"),
    )
