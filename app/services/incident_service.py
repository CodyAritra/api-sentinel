"""Incident detection, recovery tracking, and check outcome persistence."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import NotFoundError
from app.database.base import utc_now
from app.models import (
    CheckResult,
    EndpointStatus,
    Incident,
    IncidentStatus,
    MonitoredEndpoint,
    NotificationEventType,
)
from app.schemas.incident import IncidentRead
from app.services.notification_service import create_notification


def _serialize_incident(incident: Incident) -> IncidentRead:
    duration: float | None = None
    if incident.resolved_at is not None:
        duration = round((incident.resolved_at - incident.started_at).total_seconds(), 2)
    return IncidentRead(
        id=incident.id,
        endpoint_id=incident.endpoint_id,
        endpoint_name=incident.endpoint.name if incident.endpoint else None,
        endpoint_url=incident.endpoint.url if incident.endpoint else None,
        status=incident.status,
        failure_count=incident.failure_count,
        summary=incident.summary,
        started_at=incident.started_at,
        resolved_at=incident.resolved_at,
        duration_seconds=duration,
    )


def get_incident(db: Session, incident_id: int) -> IncidentRead:
    """Fetch a single Incident by ID with endpoint metadata."""
    stmt = (
        select(Incident)
        .options(joinedload(Incident.endpoint))
        .where(Incident.id == incident_id)
    )
    incident = db.scalar(stmt)
    if incident is None:
        raise NotFoundError(f"Incident {incident_id} not found.")
    return _serialize_incident(incident)


def list_incidents(
    db: Session,
    *,
    limit: int = 50,
    offset: int = 0,
    status: str | None = None,
    endpoint_id: int | None = None,
) -> tuple[list[IncidentRead], int]:
    """Return paginated incidents ordered by start time descending."""
    filters = []
    if status is not None:
        filters.append(Incident.status == status)
    if endpoint_id is not None:
        filters.append(Incident.endpoint_id == endpoint_id)

    total = db.scalar(select(func.count(Incident.id)).where(*filters)) or 0
    stmt = (
        select(Incident)
        .options(joinedload(Incident.endpoint))
        .where(*filters)
        .order_by(Incident.started_at.desc(), Incident.id.desc())
        .limit(limit)
        .offset(offset)
    )
    rows = list(db.scalars(stmt).all())
    return [_serialize_incident(row) for row in rows], total


def record_check_outcome(
    db: Session,
    *,
    endpoint: MonitoredEndpoint,
    is_success: bool,
    status_code: int | None,
    response_time_ms: float | None,
    error_type: str | None = None,
    error_message: str | None = None,
    failure_threshold: int = 3,
) -> CheckResult:
    """Persist a CheckResult, update endpoint state, and manage incidents/notifications."""
    now = utc_now()
    check_result = CheckResult(
        endpoint_id=endpoint.id,
        is_success=is_success,
        status_code=status_code,
        response_time_ms=response_time_ms,
        error_type=error_type,
        error_message=error_message,
        checked_at=now,
    )
    db.add(check_result)
    endpoint.last_checked_at = now

    active_incident = db.scalar(
        select(Incident).where(
            Incident.endpoint_id == endpoint.id,
            Incident.status == IncidentStatus.ACTIVE.value,
        )
    )

    if is_success:
        endpoint.consecutive_failures = 0
        endpoint.status = EndpointStatus.OPERATIONAL.value

        if active_incident is not None:
            active_incident.status = IncidentStatus.RESOLVED.value
            active_incident.resolved_at = now
            duration_s = int((now - active_incident.started_at).total_seconds())
            create_notification(
                db,
                endpoint_id=endpoint.id,
                incident_id=active_incident.id,
                event_type=NotificationEventType.INCIDENT_RESOLVED.value,
                title=f"Recovered: {endpoint.name}",
                message=(
                    f"{endpoint.name} ({endpoint.url}) recovered with HTTP {status_code} "
                    f"after {duration_s}s."
                ),
            )
    else:
        endpoint.consecutive_failures += 1

        if active_incident is not None:
            active_incident.failure_count += 1
            endpoint.status = EndpointStatus.UNAVAILABLE.value
        elif endpoint.consecutive_failures >= failure_threshold:
            endpoint.status = EndpointStatus.UNAVAILABLE.value
            reason = error_message or (
                f"HTTP status {status_code}" if status_code is not None else "Check failed"
            )
            incident = Incident(
                endpoint_id=endpoint.id,
                status=IncidentStatus.ACTIVE.value,
                failure_count=endpoint.consecutive_failures,
                summary=f"{endpoint.consecutive_failures} consecutive failed checks: {reason}",
                started_at=now,
            )
            db.add(incident)
            db.flush()
            create_notification(
                db,
                endpoint_id=endpoint.id,
                incident_id=incident.id,
                event_type=NotificationEventType.INCIDENT_OPENED.value,
                title=f"Incident Started: {endpoint.name}",
                message=(
                    f"{endpoint.name} ({endpoint.url}) is unavailable after "
                    f"{endpoint.consecutive_failures} consecutive failures. Last error: {reason}"
                ),
            )
        else:
            endpoint.status = EndpointStatus.DEGRADED.value

    db.commit()
    db.refresh(check_result)
    db.refresh(endpoint)
    return check_result
