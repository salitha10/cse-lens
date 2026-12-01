from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from cse_lens import __version__
from cse_lens.api.schemas import Health
from cse_lens.db.session import get_db

router = APIRouter(tags=["health"])


@router.get("/healthz", response_model=Health)
def healthz(db: Annotated[Session, Depends(get_db)]) -> Health:
    try:
        db.execute(text("select 1"))
        ok = True
    except SQLAlchemyError:
        ok = False
    return Health(status="ok" if ok else "degraded", database=ok, version=__version__)
