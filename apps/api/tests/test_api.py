import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from cse_lens import ingest
from tests.conftest import FakeSource

pytestmark = pytest.mark.db


@pytest.fixture
def seeded(session: Session, fake_source: FakeSource) -> None:
    ingest.sync_quotes(session, fake_source)
    ingest.sync_market_summary(session, fake_source)
    ingest.sync_announcements(session, fake_source)
    ingest.backfill_prices(session, fake_source, "JKH.N0000")


def test_healthz(client: TestClient) -> None:
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json()["database"] is True


def test_market_summary_empty_db(client: TestClient) -> None:
    body = client.get("/v1/market/summary").json()
    assert body["indices"][0] == {"code": "ASPI", "value": None, "change_pct": None}
    assert body["gainers"] == [] and body["latest_announcements"] == []


@pytest.mark.usefixtures("seeded")
def test_market_summary(client: TestClient) -> None:
    r = client.get("/v1/market/summary")
    assert r.status_code == 200
    assert r.headers["cache-control"] == "public, max-age=60"
    body = r.json()
    assert body["currency"] == "LKR"
    assert body["indices"][0]["value"] == "21543.2100"  # decimals as strings
    assert [m["ticker"] for m in body["gainers"]] == ["JKH.N0000"]
    assert [m["ticker"] for m in body["losers"]] == ["COMB.N0000"]
    assert body["latest_announcements"][0]["ticker"] == "JKH.N0000"


@pytest.mark.usefixtures("seeded")
def test_company_list_search_and_cursor(client: TestClient) -> None:
    page = client.get("/v1/companies", params={"limit": 2}).json()
    assert [c["ticker"] for c in page["items"]] == ["COMB.N0000", "JKH.N0000"]
    assert page["next_cursor"] == "JKH.N0000"
    page2 = client.get("/v1/companies", params={"limit": 2, "cursor": page["next_cursor"]}).json()
    assert [c["ticker"] for c in page2["items"]] == ["NTP.N0000"]
    assert page2["next_cursor"] is None
    found = client.get("/v1/companies", params={"q": "keells"}).json()
    assert [c["ticker"] for c in found["items"]] == ["JKH.N0000"]


@pytest.mark.usefixtures("seeded")
def test_company_detail_and_prices(client: TestClient) -> None:
    c = client.get("/v1/companies/jkh.n0000").json()
    assert c["ticker"] == "JKH.N0000" and c["quote"]["price"] == "201.5000"
    p = client.get("/v1/companies/JKH.N0000/prices", params={"from": "2026-11-28"}).json()
    assert [b["date"] for b in p["bars"]] == ["2026-11-28", "2026-11-30"]


def test_unknown_company_is_problem_json(client: TestClient) -> None:
    r = client.get("/v1/companies/NOPE.N0000")
    assert r.status_code == 404
    assert r.headers["content-type"] == "application/problem+json"
    assert r.json()["status"] == 404


def test_validation_error_is_problem_json(client: TestClient) -> None:
    r = client.get("/v1/companies", params={"limit": 0})
    assert r.status_code == 422 and r.json()["type"] == "validation_error"


def test_openapi_lists_v1_routes(client: TestClient) -> None:
    paths = client.get("/openapi.json").json()["paths"]
    assert {"/v1/market/summary", "/v1/companies", "/v1/companies/{ticker}"} <= set(paths)
