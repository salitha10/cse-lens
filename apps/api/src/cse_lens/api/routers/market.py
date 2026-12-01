from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from cse_lens.api.schemas import AnnouncementOut, IndexOut, MarketSummaryOut, Mover
from cse_lens.db import models as db
from cse_lens.db.session import get_db

router = APIRouter(tags=["market"])

MOVERS = 5


def _movers(session: Session, *, gainers: bool) -> list[Mover]:
    order = db.QuoteLatest.change_pct.desc() if gainers else db.QuoteLatest.change_pct.asc()
    rows = session.execute(
        select(db.Company.ticker, db.Company.name, db.QuoteLatest.price, db.QuoteLatest.change_pct)
        .join(db.QuoteLatest)
        .where(
            db.QuoteLatest.change_pct.is_not(None),
            db.QuoteLatest.change_pct > 0 if gainers else db.QuoteLatest.change_pct < 0,
        )
        .order_by(order)
        .limit(MOVERS)
    ).all()
    return [Mover(ticker=r[0], name=r[1], price=r[2], change_pct=r[3]) for r in rows]


@router.get("/market/summary", response_model=MarketSummaryOut)
def market_summary(
    response: Response, session: Annotated[Session, Depends(get_db)]
) -> MarketSummaryOut:
    snap = session.scalar(
        select(db.MarketSnapshot).order_by(db.MarketSnapshot.fetched_at.desc()).limit(1)
    )
    anns = session.execute(
        select(db.Announcement, db.Company.ticker)
        .outerjoin(db.Company, db.Company.id == db.Announcement.company_id)
        .order_by(db.Announcement.published_at.desc().nulls_last())
        .limit(10)
    ).all()
    response.headers["Cache-Control"] = "public, max-age=60"
    return MarketSummaryOut(
        as_of=(snap.as_of or snap.fetched_at) if snap else None,
        indices=[
            IndexOut(
                code="ASPI",
                value=snap.aspi if snap else None,
                change_pct=snap.aspi_change_pct if snap else None,
            ),
            IndexOut(
                code="SPSL20",
                value=snap.spsl20 if snap else None,
                change_pct=snap.spsl20_change_pct if snap else None,
            ),
        ],
        turnover=snap.turnover if snap else None,
        share_volume=snap.share_volume if snap else None,
        trade_count=snap.trade_count if snap else None,
        gainers=_movers(session, gainers=True),
        losers=_movers(session, gainers=False),
        latest_announcements=[
            AnnouncementOut(
                id=a.id,
                ticker=t,
                published_at=a.published_at,
                category=a.category,
                title=a.title,
                url=a.url,
            )
            for a, t in anns
        ],
    )
