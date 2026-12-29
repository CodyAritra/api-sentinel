"""Integration tests for manual/scheduled checks and incident API routes."""

import asyncio

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.models import MonitoredEndpoint
from app.monitoring.checker import CheckOutcome
from app.monitoring.scheduler import MonitoringScheduler


def test_manual_check_and_incident_api_flow(
    client: TestClient,
    db_session: Session,
    mock_public_dns: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session_factory = sessionmaker(
        bind=db_session.get_bind(),
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )
    scheduler = MonitoringScheduler(session_factory=session_factory)
    client.app.state.scheduler = scheduler

    ep_resp = client.post(
        "/api/v1/endpoints",
        json={"name": "Billing API", "url": "https://billing.example.com/health"},
    )
    assert ep_resp.status_code == 201
    ep_id = ep_resp.json()["id"]

    async def _fail_check(*_args, **_kwargs) -> CheckOutcome:
        return CheckOutcome(
            is_success=False,
            status_code=502,
            response_time_ms=88.5,
            error_type="http_error",
            error_message="Unexpected HTTP status 502.",
        )

    monkeypatch.setattr("app.monitoring.scheduler.perform_http_check", _fail_check)

    # Trigger 3 consecutive failing checks via API
    for _ in range(3):
        chk_resp = client.post(f"/api/v1/endpoints/{ep_id}/check")
        assert chk_resp.status_code == 200
        assert chk_resp.json()["is_success"] is False

    checks_resp = client.get(f"/api/v1/endpoints/{ep_id}/checks")
    assert checks_resp.status_code == 200
    assert checks_resp.json()["total"] == 3

    incidents_resp = client.get("/api/v1/incidents?status=active")
    assert incidents_resp.status_code == 200
    assert incidents_resp.json()["total"] == 1
    inc_id = incidents_resp.json()["items"][0]["id"]

    inc_detail = client.get(f"/api/v1/incidents/{inc_id}")
    assert inc_detail.status_code == 200
    assert inc_detail.json()["endpoint_name"] == "Billing API"

    # Now recover
    async def _ok_check(*_args, **_kwargs) -> CheckOutcome:
        return CheckOutcome(is_success=True, status_code=200, response_time_ms=21.0)

    monkeypatch.setattr("app.monitoring.scheduler.perform_http_check", _ok_check)
    rec_resp = client.post(f"/api/v1/endpoints/{ep_id}/check")
    assert rec_resp.status_code == 200
    assert rec_resp.json()["is_success"] is True

    resolved_detail = client.get(f"/api/v1/incidents/{inc_id}")
    assert resolved_detail.status_code == 200
    assert resolved_detail.json()["status"] == "resolved"
    assert resolved_detail.json()["duration_seconds"] is not None


@pytest.mark.anyio
async def test_scheduler_run_due_checks_and_overlap_guard(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ep = MonitoredEndpoint(
        name="Search API",
        url="https://search.example.com/health",
        is_active=True,
        check_interval=60,
    )
    db_session.add(ep)
    db_session.commit()
    db_session.refresh(ep)

    session_factory = sessionmaker(
        bind=db_session.get_bind(),
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )
    scheduler = MonitoringScheduler(session_factory=session_factory)

    async def _slow_ok_check(*_args, **_kwargs) -> CheckOutcome:
        await asyncio.sleep(0.05)
        return CheckOutcome(is_success=True, status_code=200, response_time_ms=50.0)

    monkeypatch.setattr("app.monitoring.scheduler.perform_http_check", _slow_ok_check)

    # Overlapping calls for same endpoint_id: only one should execute
    res1, res2 = await asyncio.gather(
        scheduler.check_endpoint_by_id(ep.id),
        scheduler.check_endpoint_by_id(ep.id),
    )
    executed_count = sum(1 for r in (res1, res2) if r is not None)
    assert executed_count == 1

    # Since last_checked_at was just updated and interval=60s, run_due_checks should find 0 due
    due_executed = await scheduler.run_due_checks()
    assert due_executed == 0
    await scheduler.shutdown()
