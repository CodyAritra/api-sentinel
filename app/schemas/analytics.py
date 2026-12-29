"""Pydantic schemas for analytics endpoints."""

from datetime import datetime

from pydantic import BaseModel


class OverviewAnalytics(BaseModel):
    """High-level platform KPIs derived from actual database records."""

    total_endpoints: int
    active_endpoints: int
    paused_endpoints: int
    operational_endpoints: int
    unavailable_endpoints: int
    unknown_endpoints: int
    active_incidents: int
    resolved_incidents: int
    unread_notifications: int
    overall_uptime_pct: float | None
    avg_response_time_ms: float | None
    total_checks_in_window: int
    window_hours: int


class EndpointUptimeItem(BaseModel):
    """Per-endpoint uptime and incident statistics."""

    endpoint_id: int
    endpoint_name: str
    endpoint_url: str
    status: str
    total_checks: int
    successful_checks: int
    failed_checks: int
    uptime_pct: float | None
    avg_response_time_ms: float | None
    incident_count: int
    avg_recovery_seconds: float | None


class UptimeAnalyticsResponse(BaseModel):
    """Uptime breakdown across all endpoints."""

    window_hours: int
    overall_uptime_pct: float | None
    total_checks: int
    total_failures: int
    endpoints: list[EndpointUptimeItem]


class ResponseTimePoint(BaseModel):
    """Time-series point for response-time and availability charts."""

    timestamp: datetime
    endpoint_id: int
    endpoint_name: str
    response_time_ms: float | None
    is_success: bool
    status_code: int | None


class ResponseTimeAnalyticsResponse(BaseModel):
    """Historical response-time points for charting."""

    window_hours: int
    endpoint_id: int | None
    avg_response_time_ms: float | None
    points: list[ResponseTimePoint]
