from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from cse_lens.api.problems import NotFound
from cse_lens.api.schemas import (
    CompanyDetail,
    CompanyPage,
    CompanySummary,
    PriceBarOut,
    PricesOut,
    QuoteOut,
)
from cse_lens.db import models as db
from cse_lens.db.session import get_db

router = APIRouter(prefix="/companies", tags=["companies"])

DB = Annotated[Session, Depends(get_db)]


def _company(session: Session, ticker: str) -> db.Company:
    c = session.scalar(
        select(db.Company)
        .options(joinedload(db.Company.sector), joinedload(db.Company.latest_quote))
        .where(db.Company.ticker == ticker.upper())
    )
    if c is None:
        raise NotFound(f"No company with ticker {ticker}")
    return c


@router.get("", response_model=CompanyPage)
def list_companies(
    session: DB,
    q: Annotated[str | None, Query(max_length=60, description="Ticker or name contains")] = None,
    cursor: Annotated[str | None, Query(description="Ticker to continue after")] = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
) -> CompanyPage:
    stmt = (
        select(db.Company)
        .options(joinedload(db.Company.sector), joinedload(db.Company.latest_quote))
        .order_by(db.Company.ticker)
        .limit(limit + 1)
    )
    if q:
        like = f"%{q.replace('%', '').replace('_', '')}%"
        stmt = stmt.where(or_(db.Company.ticker.ilike(like), db.Company.name.ilike(like)))
    if cursor:
        stmt = stmt.where(db.Company.ticker > cursor)
    rows = list(session.scalars(stmt).unique().all())
    more = len(rows) > limit
    rows = rows[:limit]
    return CompanyPage(
        items=[
            CompanySummary(
                ticker=c.ticker,
                name=c.name,
                sector=c.sector.name if c.sector else None,
                price=c.latest_quote.price if c.latest_quote else None,
                change_pct=c.latest_quote.change_pct if c.latest_quote else None,
            )
            for c in rows
        ],
        next_cursor=rows[-1].ticker if more and rows else None,
    )


@router.get("/{ticker}", response_model=CompanyDetail)
def get_company(ticker: str, session: DB, response: Response) -> CompanyDetail:
    c = _company(session, ticker)
    response.headers["Cache-Control"] = "public, max-age=60"
    return CompanyDetail(
        ticker=c.ticker,
        name=c.name,
        sector=c.sector.name if c.sector else None,
        isin=c.isin,
        status=c.status.value,
        quote=QuoteOut.model_validate(c.latest_quote) if c.latest_quote else None,
    )


@router.get("/{ticker}/prices", response_model=PricesOut)
def get_prices(
    ticker: str,
    session: DB,
    response: Response,
    from_: Annotated[date | None, Query(alias="from")] = None,
    to: date | None = None,
) -> PricesOut:
    c = _company(session, ticker)
    stmt = (
        select(db.PriceDaily).where(db.PriceDaily.company_id == c.id).order_by(db.PriceDaily.date)
    )
    if from_:
        stmt = stmt.where(db.PriceDaily.date >= from_)
    if to:
        stmt = stmt.where(db.PriceDaily.date <= to)
    response.headers["Cache-Control"] = "public, max-age=300"
    return PricesOut(
        ticker=c.ticker,
        bars=[PriceBarOut.model_validate(b) for b in session.scalars(stmt).all()],
    )
