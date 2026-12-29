"""REST API routes for platform analytics."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.schemas.analytics import (
    OverviewAnalytics,
    ResponseTimeAnalyticsResponse,
    UptimeAnalyticsResponse,
)
from app.services import analytics_service

router = APIRouter(prefix="/api/v1/analytics", tags=["Analytics"])


@router.get("/overview", response_model=OverviewAnalytics)
def analytics_overview_route(
    window_hours: int = Query(default=24, ge=1, le=720),
    db: Session = Depends(get_db),
) -> OverviewAnalytics:
    """Return high-level KPIs for the overview dashboard."""
    return analytics_service.get_overview_analytics(db, window_hours=window_hours)


@router.get("/uptime", response_model=UptimeAnalyticsResponse)
def analytics_uptime_route(
    window_hours: int = Query(default=24, ge=1, le=720),
    db: Session = Depends(get_db),
) -> UptimeAnalyticsResponse:
    """Return per-endpoint and aggregate uptime metrics."""
    return analytics_service.get_uptime_analytics(db, window_hours=window_hours)


@router.get("/response-times", response_model=ResponseTimeAnalyticsResponse)
def analytics_response_times_route(
    window_hours: int = Query(default=24, ge=1, le=720),
    endpoint_id: int | None = Query(default=None),
    limit: int = Query(default=300, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> ResponseTimeAnalyticsResponse:
    """Return historical response-time points for charting."""
    return analytics_service.get_response_time_analytics(
        db,
        window_hours=window_hours,
        endpoint_id=endpoint_id,
        limit=limit,
    )
