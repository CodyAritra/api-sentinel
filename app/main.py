"""FastAPI application factory and lifespan management."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.routes import (
    analytics,
    checks,
    endpoints,
    health,
    incidents,
    notifications,
    pages,
)
from app.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.monitoring.scheduler import monitoring_scheduler

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage graceful startup and shutdown of the monitoring scheduler."""
    settings = get_settings()
    app.state.scheduler = monitoring_scheduler
    if settings.enable_scheduler:
        monitoring_scheduler.start()
    try:
        yield
    finally:
        await monitoring_scheduler.shutdown()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description="API Monitoring and Incident Management Platform",
        lifespan=lifespan,
    )

    register_exception_handlers(app)
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    app.include_router(health.router)
    app.include_router(endpoints.router)
    app.include_router(checks.router)
    app.include_router(incidents.router)
    app.include_router(analytics.router)
    app.include_router(notifications.router)
    app.include_router(pages.router)

    return app


app = create_app()
