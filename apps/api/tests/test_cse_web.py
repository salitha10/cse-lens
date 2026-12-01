import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import httpx
import pytest
import respx

from cse_lens.datasource import DataSourceError, MarketDataSource
from cse_lens.datasource.cse_web import SLT, CseWebSource
from cse_lens.datasource.models import IndexCode, PeriodType

API = "https://www.cse.lk/api/"
FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name: str) -> object:
    return json.loads((FIXTURES / f"{name}.json").read_text())


@pytest.fixture
def slept() -> list[float]:
    return []


@pytest.fixture
def src(slept: list[float]) -> CseWebSource:
    return CseWebSource(min_interval=0, max_retries=2, sleep=slept.append)


def mock(name: str, endpoint: str | None = None) -> respx.Route:
    return respx.post(API + (endpoint or name)).mock(
        return_value=httpx.Response(200, json=fixture(name))
    )


def test_satisfies_protocol(src: CseWebSource) -> None:
    assert isinstance(src, MarketDataSource)


@respx.mock
def test_quotes_parse_numbers_strings_and_skip_bad_rows(src: CseWebSource) -> None:
    route = mock("tradeSummary")
    quotes = src.quotes()
    assert [q.symbol for q in quotes] == ["JKH.N0000", "COMB.N0000", "NTP.N0000"]
    jkh, comb, ntp = quotes
    assert jkh.price == Decimal("201.5") and jkh.change_pct == Decimal("1.87")
    assert jkh.share_volume == 2049321 and jkh.trade_count == 1520
    assert jkh.last_traded_at is not None and jkh.last_traded_at.astimezone(SLT).date() == date(
        2025, 12, 1
    )
    assert comb.turnover == Decimal("98765432.00") and comb.change == Decimal("-1.25")
    assert ntp.price is None and ntp.last_traded_at is None
    sent = route.calls.last.request
    assert sent.headers["User-Agent"].startswith("CSE-Lens/")


@respx.mock
def test_market_summary_combines_three_endpoints(src: CseWebSource) -> None:
    mock("marketSummery")
    mock("aspiData")
    mock("snpData")
    s = src.market_summary()
    assert s.turnover == Decimal("3456789012.25") and s.trade_count == 15234
    by_code = {i.code: i for i in s.indices}
    assert by_code[IndexCode.ASPI].value == Decimal("21543.21")
    assert by_code[IndexCode.SPSL20].change_pct == Decimal("-0.2")


@respx.mock
def test_price_history_sorted_deduped_by_day(src: CseWebSource) -> None:
    mock("companyInfoSummery")
    chart = mock("companyChartDataByStock")
    bars = src.price_history("JKH.N0000")
    assert [b.date for b in bars] == sorted(b.date for b in bars)
    assert len(bars) == 3
    assert bars[-1].close == Decimal("201.75")  # later point on the same day wins
    assert b"stockId=204" in chart.calls.last.request.content


@respx.mock
def test_stock_id_comes_from_trade_summary_when_known(src: CseWebSource) -> None:
    mock("tradeSummary")
    info = mock("companyInfoSummery")
    src.quotes()
    assert src.stock_id("JKH.N0000") == 204
    assert not info.called


@respx.mock
def test_announcements(src: CseWebSource) -> None:
    mock("approvedAnnouncement")
    items = src.announcements()
    assert [a.source_id for a in items] == ["88231", "88230"]
    assert items[0].document_url == "https://cdn.cse.lk/upload_report_file/771_1764327730000.pdf"
    assert items[0].published_at is not None and items[0].published_at.tzinfo is not None
    assert items[1].document_url is None and items[1].published_at is not None


@respx.mock
def test_financial_reports(src: CseWebSource) -> None:
    mock("financials")
    reports = src.financial_reports("JKH.N0000")
    assert [(r.source_id, r.period_type) for r in reports] == [
        ("5501", PeriodType.ANNUAL),
        ("6602", PeriodType.QUARTERLY),
    ]
    assert reports[1].document_url == "https://cdn.cse.lk/upload_report_file/771_1762000000000.pdf"


@respx.mock
def test_retries_on_429_and_honours_retry_after(src: CseWebSource, slept: list[float]) -> None:
    respx.post(API + "aspiData").mock(
        side_effect=[
            httpx.Response(429, headers={"Retry-After": "7"}),
            httpx.Response(503),
            httpx.Response(200, json=fixture("aspiData")),
        ]
    )
    respx.post(API + "snpData").mock(return_value=httpx.Response(200, json=fixture("snpData")))
    respx.post(API + "marketSummery").mock(return_value=httpx.Response(200, json={}))
    s = src.market_summary()
    assert len(s.indices) == 2
    assert slept[0] >= 7


@respx.mock
def test_gives_up_after_max_retries(src: CseWebSource) -> None:
    respx.post(API + "tradeSummary").mock(return_value=httpx.Response(502))
    with pytest.raises(DataSourceError, match="HTTP 502"):
        src.quotes()


@respx.mock
def test_client_errors_are_not_retried(src: CseWebSource, slept: list[float]) -> None:
    route = respx.post(API + "tradeSummary").mock(return_value=httpx.Response(403))
    with pytest.raises(DataSourceError):
        src.quotes()
    assert route.call_count == 1 and slept == []


@respx.mock
def test_non_json_is_an_error(src: CseWebSource) -> None:
    respx.post(API + "tradeSummary").mock(return_value=httpx.Response(200, text="<html>"))
    with pytest.raises(DataSourceError, match="not JSON"):
        src.quotes()


@respx.mock
def test_download_resolves_relative_paths(src: CseWebSource) -> None:
    respx.get("https://cdn.cse.lk/upload_report_file/a.pdf").mock(
        return_value=httpx.Response(200, content=b"%PDF-1.7")
    )
    assert src.download("upload_report_file/a.pdf") == b"%PDF-1.7"
