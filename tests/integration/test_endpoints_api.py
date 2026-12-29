"""Integration tests for Endpoint CRUD REST API."""

from fastapi.testclient import TestClient


def test_endpoint_crud_lifecycle(client: TestClient, mock_public_dns: None) -> None:
    # Create
    create_resp = client.post(
        "/api/v1/endpoints",
        json={
            "name": "Auth Service",
            "url": "https://auth.example.com/health",
            "description": "Primary auth healthcheck",
            "check_interval": 30,
            "timeout_seconds": 5.0,
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    ep_id = created["id"]
    assert created["name"] == "Auth Service"
    assert created["status"] == "unknown"

    # Read list & detail
    list_resp = client.get("/api/v1/endpoints")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    get_resp = client.get(f"/api/v1/endpoints/{ep_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["url"] == "https://auth.example.com/health"

    # Update (pause monitoring & change interval)
    patch_resp = client.patch(
        f"/api/v1/endpoints/{ep_id}",
        json={"is_active": False, "check_interval": 120},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["is_active"] is False
    assert patch_resp.json()["check_interval"] == 120

    # Delete
    del_resp = client.delete(f"/api/v1/endpoints/{ep_id}")
    assert del_resp.status_code == 204

    missing_resp = client.get(f"/api/v1/endpoints/{ep_id}")
    assert missing_resp.status_code == 404


def test_endpoint_rejects_invalid_url(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/endpoints",
        json={"name": "Local", "url": "http://127.0.0.1:8000/test"},
    )
    assert resp.status_code == 422


def test_endpoint_rejects_duplicate_url(client: TestClient, mock_public_dns: None) -> None:
    payload = {"name": "Service A", "url": "https://dup.example.com/ping"}
    assert client.post("/api/v1/endpoints", json=payload).status_code == 201
    dup_resp = client.post("/api/v1/endpoints", json=payload)
    assert dup_resp.status_code == 409


def test_endpoint_edit_preserves_monitoring_history(
    client: TestClient, db_session, mock_public_dns: None
) -> None:
    from app.models import MonitoredEndpoint
    from app.services.incident_service import record_check_outcome

    create_resp = client.post(
        "/api/v1/endpoints",
        json={"name": "Original Name", "url": "https://history.example.com/v1"},
    )
    assert create_resp.status_code == 201
    ep_id = create_resp.json()["id"]

    ep = db_session.get(MonitoredEndpoint, ep_id)
    assert ep is not None
    for _ in range(3):
        record_check_outcome(
            db_session,
            endpoint=ep,
            is_success=False,
            status_code=503,
            response_time_ms=250.0,
            error_type="http_error",
            error_message="Unexpected HTTP status 503.",
        )

    patch_resp = client.patch(
        f"/api/v1/endpoints/{ep_id}",
        json={
            "name": "Renamed Service",
            "url": "https://history.example.com/v2",
            "check_interval": 120,
            "timeout_seconds": 15.0,
            "is_active": False,
        },
    )
    assert patch_resp.status_code == 200
    updated = patch_resp.json()
    assert updated["name"] == "Renamed Service"
    assert updated["status"] == "unavailable"
    assert updated["consecutive_failures"] == 3
    assert updated["last_checked_at"] is not None

    checks_resp = client.get(f"/api/v1/endpoints/{ep_id}/checks")
    assert checks_resp.status_code == 200
    assert checks_resp.json()["total"] == 3

    incidents_resp = client.get(f"/api/v1/incidents?endpoint_id={ep_id}")
    assert incidents_resp.status_code == 200
    assert incidents_resp.json()["total"] == 1
