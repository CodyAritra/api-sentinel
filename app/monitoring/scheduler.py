"""APScheduler-based periodic monitoring runner.

Architecture note (v1):
    Designed for a single-process FastAPI deployment. Overlapping checks for the
    same endpoint are prevented via an in-memory per-endpoint lock set, and total
    in-flight HTTP requests are bounded by an asyncio.Semaphore.
"""

import asyncio
import logging

import httpx
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.config import Settings, get_settings
from app.database.base import utc_now
from app.database.session import SessionLocal
from app.models import CheckResult, MonitoredEndpoint
from app.monitoring.checker import perform_http_check
from app.services.incident_service import record_check_outcome

logger = logging.getLogger(__name__)


class MonitoringScheduler:
    """Coordinates periodic and on-demand endpoint checks with bounded concurrency."""

    def __init__(
        self,
        *,
        session_factory: sessionmaker = SessionLocal,
        settings: Settings | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._settings = settings or get_settings()
        self._scheduler: AsyncIOScheduler | None = None
        self._semaphore: asyncio.Semaphore | None = None
        self._in_flight_ids: set[int] = set()
        self._state_lock: asyncio.Lock | None = None
        self._http_client: httpx.AsyncClient | None = None

    @property
    def is_running(self) -> bool:
        """Return True if the underlying APScheduler instance is running."""
        return self._scheduler is not None and self._scheduler.running

    def _ensure_async_primitives(self) -> None:
        if self._semaphore is None:
            self._semaphore = asyncio.Semaphore(self._settings.max_concurrent_checks)
        if self._state_lock is None:
            self._state_lock = asyncio.Lock()
        if self._http_client is None:
            self._http_client = httpx.AsyncClient(
                follow_redirects=False,
                headers={"User-Agent": "API-Sentinel/1.0 (+health-monitor)"},
            )

    def start(self) -> None:
        """Start the single APScheduler instance if not already running."""
        if self._scheduler is not None and self._scheduler.running:
            return

        self._ensure_async_primitives()
        self._scheduler = AsyncIOScheduler(timezone="UTC")
        self._scheduler.add_job(
            self.run_due_checks,
            trigger="interval",
            seconds=self._settings.scheduler_tick_seconds,
            id="api_sentinel_due_checks",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )
        self._scheduler.start()
        logger.info(
            "Monitoring scheduler started (tick=%ss, max_concurrency=%s).",
            self._settings.scheduler_tick_seconds,
            self._settings.max_concurrent_checks,
        )

    async def shutdown(self) -> None:
        """Gracefully stop the scheduler and close the shared HTTPX client."""
        if self._scheduler is not None:
            if self._scheduler.running:
                self._scheduler.shutdown(wait=False)
            self._scheduler = None
            logger.info("Monitoring scheduler stopped.")

        if self._http_client is not None:
            await self._http_client.aclose()
            self._http_client = None

    async def run_due_checks(self) -> int:
        """Find active endpoints whose check interval has elapsed and check them."""
        now = utc_now()
        due_ids: list[int] = []

        with self._session_factory() as db:
            endpoints = list(
                db.scalars(
                    select(MonitoredEndpoint).where(MonitoredEndpoint.is_active.is_(True))
                ).all()
            )
            for ep in endpoints:
                if ep.last_checked_at is None:
                    due_ids.append(ep.id)
                else:
                    elapsed = (now - ep.last_checked_at).total_seconds()
                    if elapsed >= ep.check_interval:
                        due_ids.append(ep.id)

        if not due_ids:
            return 0

        results = await asyncio.gather(
            *(self.check_endpoint_by_id(ep_id) for ep_id in due_ids),
            return_exceptions=True,
        )
        executed = sum(1 for item in results if isinstance(item, CheckResult))
        return executed

    async def check_endpoint_by_id(self, endpoint_id: int) -> CheckResult | None:
        """Execute and persist a single endpoint check, preventing overlap."""
        self._ensure_async_primitives()
        assert self._state_lock is not None
        assert self._semaphore is not None

        async with self._state_lock:
            if endpoint_id in self._in_flight_ids:
                logger.debug("Skipping overlapping check for endpoint_id=%s.", endpoint_id)
                return None
            self._in_flight_ids.add(endpoint_id)

        try:
            with self._session_factory() as db:
                endpoint = db.get(MonitoredEndpoint, endpoint_id)
                if endpoint is None:
                    return None
                target_url = endpoint.url
                timeout_seconds = endpoint.timeout_seconds

            async with self._semaphore:
                outcome = await perform_http_check(
                    target_url,
                    timeout_seconds,
                    client=self._http_client,
                )

            with self._session_factory() as db:
                endpoint = db.get(MonitoredEndpoint, endpoint_id)
                if endpoint is None:
                    return None
                return record_check_outcome(
                    db,
                    endpoint=endpoint,
                    is_success=outcome.is_success,
                    status_code=outcome.status_code,
                    response_time_ms=outcome.response_time_ms,
                    error_type=outcome.error_type,
                    error_message=outcome.error_message,
                    failure_threshold=self._settings.incident_failure_threshold,
                )
        finally:
            async with self._state_lock:
                self._in_flight_ids.discard(endpoint_id)


monitoring_scheduler = MonitoringScheduler()
