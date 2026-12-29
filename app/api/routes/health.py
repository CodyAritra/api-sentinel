"""Health check endpoint."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.base import utc_now
from app.dependencies import get_db
from app.schemas.common import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/api/v1/health", response_model=HealthResponse)
def health_check(request: Request, db: Session = Depends(get_db)) -> HealthResponse:
    """Verify application liveness, database connectivity, and scheduler state."""
    settings = get_settings()
    db.execute(text("SELECT 1"))
    scheduler = getattr(request.app.state, "scheduler", None)
    scheduler_running = bool(scheduler and scheduler.is_running)
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        database="connected",
        scheduler_running=scheduler_running,
        timestamp=utc_now(),
    )
