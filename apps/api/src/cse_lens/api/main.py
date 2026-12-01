from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from cse_lens import __version__
from cse_lens.api import problems
from cse_lens.api.routers import companies, health, market
from cse_lens.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="CSE Lens API",
        version=__version__,
        description="Prices, filings and AI research signals for Colombo Stock Exchange companies.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )
    problems.install(app)
    app.include_router(health.router)
    app.include_router(market.router, prefix="/v1")
    app.include_router(companies.router, prefix="/v1")
    return app


app = create_app()
