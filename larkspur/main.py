"""FastAPI application entry point."""
from fastapi import FastAPI

from larkspur import __version__
from larkspur.accounts.router import router as accounts_router
from larkspur.auth.router import router as auth_router
from larkspur.config import get_settings
from larkspur.core.errors import register_error_handlers
from larkspur.logging_config import configure_logging
from larkspur.payments.router import router as payments_router
from larkspur.reports.router import router as reports_router
from larkspur.transfers.router import router as transfers_router


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging("INFO" if settings.is_production else "DEBUG")
    app = FastAPI(
        title="Larkspur Core Banking API",
        version=__version__,
        docs_url=None if settings.is_production else "/docs",
    )
    register_error_handlers(app)
    for router in (auth_router, accounts_router, transfers_router, payments_router, reports_router):
        app.include_router(router, prefix="/v1")

    @app.get("/health", include_in_schema=False)
    def health() -> dict:
        return {"status": "ok", "version": __version__}

    return app


app = create_app()
