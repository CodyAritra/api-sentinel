"""Integration tests for analytics, notifications, health, and HTML pages."""

from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database.base import utc_now
from app.models import CheckResult, MonitoredEndpoint, Notification, NotificationEventType


def test_health_and_pages_render(client: TestClient) -> None:
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["database"] == "connected"

    for path in ["/", "/endpoints", "/incidents", "/analytics", "/notifications"]:
        resp = client.get(path)
        assert resp.status_code == 200


def test_analytics_empty_history_does_not_fake_uptime(client: TestClient) -> None:
    overview = client.get("/api/v1/analytics/overview?window_hours=24").json()
    assert overview["overall_uptime_pct"] is None
    assert overview["avg_response_time_ms"] is None
    assert overview["total_checks_in_window"] == 0


def test_analytics_calculations_and_date_filtering(
    client: TestClient, db_session: Session
) -> None:
    ep = MonitoredEndpoint(name="Catalog API", url="https://catalog.example.com/v1")
    db_session.add(ep)
    db_session.commit()
    db_session.refresh(ep)

    now = utc_now()
    # 2 recent checks (within 24h): 1 success (100ms), 1 failure (300ms) -> 50% uptime, 200ms avg
    db_session.add_all(
        [
            CheckResult(
                endpoint_id=ep.id,
                is_success=True,
                status_code=200,
                response_time_ms=100.0,
                checked_at=now - timedelta(hours=2),
            ),
            CheckResult(
                endpoint_id=ep.id,
                is_success=False,
                status_code=500,
                response_time_ms=300.0,
                error_type="http_error",
                checked_at=now - timedelta(hours=1),
            ),
            # 1 older check (3 days ago): included in 7d (168h), excluded from 24h
            CheckResult(
                endpoint_id=ep.id,
                is_success=True,
                status_code=200,
                response_time_ms=200.0,
                checked_at=now - timedelta(days=3),
            ),
        ]
    )
    db_session.commit()

    uptime_24h = client.get("/api/v1/analytics/uptime?window_hours=24").json()
    assert uptime_24h["total_checks"] == 2
    assert uptime_24h["overall_uptime_pct"] == 50.0

    uptime_7d = client.get("/api/v1/analytics/uptime?window_hours=168").json()
    assert uptime_7d["total_checks"] == 3
    assert uptime_7d["overall_uptime_pct"] == 66.67

    rt_24h = client.get(
        f"/api/v1/analytics/response-times?window_hours=24&endpoint_id={ep.id}"
    ).json()
    assert len(rt_24h["points"]) == 2
    assert rt_24h["avg_response_time_ms"] == 200.0


def test_notifications_list_and_mark_read(client: TestClient, db_session: Session) -> None:
    ep = MonitoredEndpoint(name="Orders API", url="https://orders.example.com/health")
    db_session.add(ep)
    db_session.commit()
    db_session.refresh(ep)

    notif = Notification(
        endpoint_id=ep.id,
        event_type=NotificationEventType.INCIDENT_OPENED.value,
        title="Incident Started: Orders API",
        message="3 consecutive failures",
    )
    db_session.add(notif)
    db_session.commit()
    db_session.refresh(notif)

    list_resp = client.get("/api/v1/notifications?is_read=false")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    patch_resp = client.patch(f"/api/v1/notifications/{notif.id}", json={"is_read": True})
    assert patch_resp.status_code == 200
    assert patch_resp.json()["is_read"] is True

    unread_resp = client.patch(f"/api/v1/notifications/{notif.id}", json={"is_read": False})
    assert unread_resp.status_code == 200
    assert unread_resp.json()["is_read"] is False
