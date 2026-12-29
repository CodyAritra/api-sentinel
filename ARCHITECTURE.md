# API Sentinel — Architecture & Security Notes

## 1. Layered Modular Architecture

```
app/
├── main.py                  # FastAPI factory, lifespan (APScheduler start/stop), static/router mounts
├── config.py                # Pydantic Settings (.env)
├── dependencies.py          # Request-scoped DB session dependency
├── core/
│   ├── logging.py           # Structured stdout logging
│   ├── exceptions.py        # Domain exceptions + unified JSON error handlers
│   └── security.py          # SSRF URL/IP/DNS validation & error sanitization
├── database/
│   ├── base.py              # DeclarativeBase + UTCDateTime TypeDecorator
│   └── session.py           # Engine builder (SQLite WAL + FK PRAGMAs / Postgres-ready)
├── models/                  # SQLAlchemy 2.x ORM models (MonitoredEndpoint, CheckResult, Incident, Notification)
├── schemas/                 # Pydantic v2 request/response schemas
├── services/                # Business logic (endpoint CRUD, incident lifecycle, notifications, analytics)
├── monitoring/
│   ├── checker.py           # Async HTTPX GET checker (no redirects, streaming, bounded timeout)
│   └── scheduler.py         # APScheduler AsyncIOScheduler + per-endpoint overlap guard + Semaphore
├── api/routes/              # REST API (/api/v1/*) + Jinja2 HTML page routes
├── templates/               # Dark SaaS Jinja2 templates
└── static/                  # CSS, Vanilla JS modules, SVG assets
```

## 2. Database Schema & Migrations

- Managed explicitly via **Alembic** (`migrations/`). Application startup does **not** run `Base.metadata.create_all()`.
- Foreign keys are enforced in SQLite via `PRAGMA foreign_keys=ON;` on every connection, alongside `PRAGMA journal_mode=WAL;` and `PRAGMA busy_timeout=5000;` to minimize lock contention.
- `UTCDateTime` normalizes all timestamps to timezone-aware UTC across both SQLite and PostgreSQL.

## 3. Monitoring & Incident Lifecycle

1. `MonitoringScheduler` ticks every `SCHEDULER_TICK_SECONDS` (default `10s`) and selects active endpoints whose `check_interval` (default `60s`) has elapsed.
2. An in-memory `_in_flight_ids` set guarded by an `asyncio.Lock` prevents overlapping checks for the same endpoint.
3. Concurrency is bounded by `asyncio.Semaphore(MAX_CONCURRENT_CHECKS)` (default `10`).
4. `perform_http_check()` revalidates the target URL and DNS resolution, issues a `GET` request with `follow_redirects=False` and `stream()`, records status code and latency, and closes the stream without downloading the full response body.
5. `record_check_outcome()` persists the `CheckResult`, updates endpoint status (`operational`, `degraded`, `unavailable`), opens an `Incident` + `Notification` at 3 consecutive failures (without duplicating active incidents), and resolves the active `Incident` + emits a recovery `Notification` on the first subsequent success.

### Analytics & Response-Time Calculation Consistency

- **Uptime %:** `round((successful_checks / total_checks) * 100, 2)` within the requested window (`24h`, `7d`, `30d`). Only checks with `is_success = True` count as successful; HTTP 4xx/5xx, timeouts, connection errors, DNS failures, and SSRF blocks are excluded from uptime. When `total_checks == 0`, uptime is `null` (never fabricated as `100%`).
- **Average Response Time (`avg_response_time_ms`):** Arithmetic mean of all non-null `CheckResult.response_time_ms` values in the requested window (rounded to 2 decimal places). This includes both successful HTTP responses and failed/timed-out requests that produced a measured elapsed duration, so latency spikes during outages remain visible across `/analytics/overview`, `/analytics/uptime`, and `/analytics/response-times`.

## 4. Known Limitations (Version 1)

- **Single-Process Scheduler:** Overlap locking (`_in_flight_ids`) and APScheduler run in-process. Running multiple Uvicorn workers (`--workers > 1`) would create duplicate schedulers; v1 must run as a single worker process.
- **SQLite Concurrency:** SQLite uses file-level write locking. While WAL mode and short transactions handle local monitoring well, high-frequency multi-endpoint workloads should migrate to PostgreSQL using the existing `DATABASE_URL` and `psycopg[binary]` driver.
- **DNS Rebinding TOCTOU Window:** `validate_target_url()` resolves and validates DNS immediately before `httpx.AsyncClient.stream()`, which mitigates SSRF against internal IPs. However, because `httpx` performs its own socket connection by hostname, a narrow time-of-check to time-of-use (TOCTOU) window exists for rapid DNS rebinding. Full mitigation in a future version requires pinning the validated IP at the transport layer with custom SNI and `Host` header handling.
- **Authentication:** Version 1 is bound to `127.0.0.1` for local development and does not include user authentication or RBAC.
