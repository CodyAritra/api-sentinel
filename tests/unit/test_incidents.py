"""Unit tests for incident detection, duplicate prevention, recovery, and notifications."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    EndpointStatus,
    Incident,
    IncidentStatus,
    MonitoredEndpoint,
    Notification,
    NotificationEventType,
)
from app.services.incident_service import record_check_outcome


def _create_endpoint(db: Session) -> MonitoredEndpoint:
    ep = MonitoredEndpoint(
        name="Payments API",
        url="https://payments.example.com/health",
        check_interval=60,
        timeout_seconds=10.0,
    )
    db.add(ep)
    db.commit()
    db.refresh(ep)
    return ep


def test_incident_lifecycle_and_notifications(db_session: Session) -> None:
    ep = _create_endpoint(db_session)

    # 1st and 2nd failure -> degraded, no incident yet
    for _ in range(2):
        record_check_outcome(
            db_session,
            endpoint=ep,
            is_success=False,
            status_code=503,
            response_time_ms=120.0,
            error_type="http_error",
            error_message="Unexpected HTTP status 503.",
        )
        assert ep.status == EndpointStatus.DEGRADED.value

    assert list(db_session.scalars(select(Incident)).all()) == []

    # 3rd consecutive failure -> unavailable + 1 active incident + opened notification
    record_check_outcome(
        db_session,
        endpoint=ep,
        is_success=False,
        status_code=503,
        response_time_ms=150.0,
        error_type="http_error",
        error_message="Unexpected HTTP status 503.",
    )
    assert ep.status == EndpointStatus.UNAVAILABLE.value
    assert ep.consecutive_failures == 3

    incidents = list(db_session.scalars(select(Incident)).all())
    assert len(incidents) == 1
    assert incidents[0].status == IncidentStatus.ACTIVE.value
    assert incidents[0].failure_count == 3

    # 4th failure -> no duplicate active incident, increments failure_count
    record_check_outcome(
        db_session,
        endpoint=ep,
        is_success=False,
        status_code=500,
        response_time_ms=140.0,
        error_type="http_error",
        error_message="Unexpected HTTP status 500.",
    )
    incidents = list(db_session.scalars(select(Incident)).all())
    assert len(incidents) == 1
    assert incidents[0].failure_count == 4

    # Recovery -> operational, incident resolved with resolved_at, recovery notification created
    record_check_outcome(
        db_session,
        endpoint=ep,
        is_success=True,
        status_code=200,
        response_time_ms=45.0,
    )
    assert ep.status == EndpointStatus.OPERATIONAL.value
    assert ep.consecutive_failures == 0

    db_session.refresh(incidents[0])
    assert incidents[0].status == IncidentStatus.RESOLVED.value
    assert incidents[0].resolved_at is not None

    notifications = list(
        db_session.scalars(select(Notification).order_by(Notification.id.asc())).all()
    )
    assert [n.event_type for n in notifications] == [
        NotificationEventType.INCIDENT_OPENED.value,
        NotificationEventType.INCIDENT_RESOLVED.value,
    ]
