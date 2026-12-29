"""Analytics calculations strictly derived from stored CheckResult and Incident records."""

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.base import utc_now
from app.models import (
    CheckResult,
    EndpointStatus,
    Incident,
    IncidentStatus,
    MonitoredEndpoint,
    Notification,
)
from app.schemas.analytics import (
    EndpointUptimeItem,
    OverviewAnalytics,
    ResponseTimeAnalyticsResponse,
    ResponseTimePoint,
    UptimeAnalyticsResponse,
)


def get_overview_analytics(db: Session, *, window_hours: int = 24) -> OverviewAnalytics:
    """Compute dashboard KPIs from actual database rows."""
    endpoints = list(db.scalars(select(MonitoredEndpoint)).all())
    total_endpoints = len(endpoints)
    active_endpoints = sum(1 for ep in endpoints if ep.is_active)
    paused_endpoints = total_endpoints - active_endpoints
    operational_endpoints = sum(
        1 for ep in endpoints if ep.status == EndpointStatus.OPERATIONAL.value
    )
    unavailable_endpoints = sum(
        1 for ep in endpoints if ep.status == EndpointStatus.UNAVAILABLE.value
    )
    unknown_endpoints = sum(1 for ep in endpoints if ep.status == EndpointStatus.UNKNOWN.value)

    incidents = list(db.scalars(select(Incident)).all())
    active_incidents = sum(1 for inc in incidents if inc.status == IncidentStatus.ACTIVE.value)
    resolved_incidents = sum(1 for inc in incidents if inc.status == IncidentStatus.RESOLVED.value)

    unread_notifications = len(
        list(db.scalars(select(Notification).where(Notification.is_read.is_(False))).all())
    )

    cutoff = utc_now() - timedelta(hours=window_hours)
    checks = list(db.scalars(select(CheckResult).where(CheckResult.checked_at >= cutoff)).all())
    total_checks = len(checks)
    if total_checks > 0:
        successful = sum(1 for chk in checks if chk.is_success)
        overall_uptime_pct: float | None = round((successful / total_checks) * 100.0, 2)
    else:
        overall_uptime_pct = None

    latencies = [chk.response_time_ms for chk in checks if chk.response_time_ms is not None]
    avg_response_time_ms = round(sum(latencies) / len(latencies), 2) if latencies else None

    return OverviewAnalytics(
        total_endpoints=total_endpoints,
        active_endpoints=active_endpoints,
        paused_endpoints=paused_endpoints,
        operational_endpoints=operational_endpoints,
        unavailable_endpoints=unavailable_endpoints,
        unknown_endpoints=unknown_endpoints,
        active_incidents=active_incidents,
        resolved_incidents=resolved_incidents,
        unread_notifications=unread_notifications,
        overall_uptime_pct=overall_uptime_pct,
        avg_response_time_ms=avg_response_time_ms,
        total_checks_in_window=total_checks,
        window_hours=window_hours,
    )


def get_uptime_analytics(db: Session, *, window_hours: int = 24) -> UptimeAnalyticsResponse:
    """Compute per-endpoint and aggregate uptime statistics for the requested window."""
    cutoff = utc_now() - timedelta(hours=window_hours)
    endpoints = list(
        db.scalars(select(MonitoredEndpoint).order_by(MonitoredEndpoint.name.asc())).all()
    )
    checks = list(db.scalars(select(CheckResult).where(CheckResult.checked_at >= cutoff)).all())
    incidents = list(db.scalars(select(Incident).where(Incident.started_at >= cutoff)).all())

    checks_by_ep: dict[int, list[CheckResult]] = {}
    for chk in checks:
        checks_by_ep.setdefault(chk.endpoint_id, []).append(chk)

    incidents_by_ep: dict[int, list[Incident]] = {}
    for inc in incidents:
        incidents_by_ep.setdefault(inc.endpoint_id, []).append(inc)

    items: list[EndpointUptimeItem] = []
    for ep in endpoints:
        ep_checks = checks_by_ep.get(ep.id, [])
        ep_incidents = incidents_by_ep.get(ep.id, [])

        total_ep = len(ep_checks)
        succ_ep = sum(1 for c in ep_checks if c.is_success)
        fail_ep = total_ep - succ_ep
        uptime_pct = round((succ_ep / total_ep) * 100.0, 2) if total_ep > 0 else None

        latencies = [c.response_time_ms for c in ep_checks if c.response_time_ms is not None]
        avg_latency = round(sum(latencies) / len(latencies), 2) if latencies else None

        recovery_durations = [
            (inc.resolved_at - inc.started_at).total_seconds()
            for inc in ep_incidents
            if inc.resolved_at is not None
        ]
        avg_recovery = (
            round(sum(recovery_durations) / len(recovery_durations), 2)
            if recovery_durations
            else None
        )

        items.append(
            EndpointUptimeItem(
                endpoint_id=ep.id,
                endpoint_name=ep.name,
                endpoint_url=ep.url,
                status=ep.status,
                total_checks=total_ep,
                successful_checks=succ_ep,
                failed_checks=fail_ep,
                uptime_pct=uptime_pct,
                avg_response_time_ms=avg_latency,
                incident_count=len(ep_incidents),
                avg_recovery_seconds=avg_recovery,
            )
        )

    total_all = len(checks)
    succ_all = sum(1 for c in checks if c.is_success)
    fail_all = total_all - succ_all
    overall_uptime = round((succ_all / total_all) * 100.0, 2) if total_all > 0 else None

    return UptimeAnalyticsResponse(
        window_hours=window_hours,
        overall_uptime_pct=overall_uptime,
        total_checks=total_all,
        total_failures=fail_all,
        endpoints=items,
    )


def get_response_time_analytics(
    db: Session,
    *,
    window_hours: int = 24,
    endpoint_id: int | None = None,
    limit: int = 300,
) -> ResponseTimeAnalyticsResponse:
    """Return chronological response-time points for charting."""
    cutoff = utc_now() - timedelta(hours=window_hours)

    endpoints = {ep.id: ep.name for ep in db.scalars(select(MonitoredEndpoint)).all()}
    filters = [CheckResult.checked_at >= cutoff]
    if endpoint_id is not None:
        filters.append(CheckResult.endpoint_id == endpoint_id)

    stmt = (
        select(CheckResult)
        .where(*filters)
        .order_by(CheckResult.checked_at.desc(), CheckResult.id.desc())
        .limit(limit)
    )
    rows = list(db.scalars(stmt).all())
    rows.reverse()

    points = [
        ResponseTimePoint(
            timestamp=row.checked_at,
            endpoint_id=row.endpoint_id,
            endpoint_name=endpoints.get(row.endpoint_id, f"Endpoint #{row.endpoint_id}"),
            response_time_ms=row.response_time_ms,
            is_success=row.is_success,
            status_code=row.status_code,
        )
        for row in rows
    ]

    latencies = [p.response_time_ms for p in points if p.response_time_ms is not None]
    avg_ms = round(sum(latencies) / len(latencies), 2) if latencies else None

    return ResponseTimeAnalyticsResponse(
        window_hours=window_hours,
        endpoint_id=endpoint_id,
        avg_response_time_ms=avg_ms,
        points=points,
    )
