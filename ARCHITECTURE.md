# API Sentinel — Architecture & Engineering Design

This document describes the architecture of **API Sentinel (Version 1)** based on the implemented Python codebase.

- **Editable Draw.io Diagrams & SVG Previews:** [`docs/architecture/drawio/README.md`](docs/architecture/drawio/README.md)
- **Mermaid Technical Diagrams:** [`docs/architecture/README.md`](docs/architecture/README.md)

---

## 1. Overall Architecture (C4 Overview)

API Sentinel is a single-process, layered **FastAPI** application running on `127.0.0.1:8000` with an in-process **APScheduler** monitoring engine, internal **SSRF** validation, and a **SQLite** database (`api_sentinel.db`).

- **System Context & Runtime Architecture** ([`api-sentinel-architecture.svg`](docs/architecture/drawio/api-sentinel-architecture.svg) · [`.drawio`](docs/architecture/drawio/api-sentinel-architecture.drawio)): Separates the Browser Execution Environment (Jinja2 HTML5, CSS3, Vanilla JS, Chart.js), the FastAPI Server Process (API/HTML routes, in-process APScheduler + HTTPX, internal SSRF security), the persistent SQLite store, and external tooling/targets (External Target APIs, Chart.js CDN, Alembic CLI).
- **Components & Behavior** ([`component.mmd`](docs/architecture/component.mmd) · [`monitoring-incident-lifecycle.svg`](docs/architecture/drawio/monitoring-incident-lifecycle.svg)): Layered separation across Presentation/Routing, Domain Services, Monitoring/Security, and SQLAlchemy 2.x Persistence.

---

## 2. Component Responsibilities

| Layer | Component | Module(s) | Responsibility |
| :--- | :--- | :--- | :--- |
| **Application** | App Factory & Lifespan | `app/main.py` | Mounts static files/routers, registers JSON error handlers, starts/stops `MonitoringScheduler`. |
| **Application** | Configuration | `app/config.py` | Loads `.env` via `pydantic-settings` with typed bounds for intervals, timeouts, and concurrency. |
| **Application** | Routes & Schemas | `app/api/routes/*`, `app/schemas/*` | Exposes Jinja2 HTML pages and `/api/v1/*` REST endpoints with Pydantic v2 validation. |
| **Security** | SSRF Validator | `app/core/security.py` | Validates URL schemes/hosts, blocks private/reserved IPs, resolves DNS, sanitizes errors. |
| **Business** | Endpoint Service | `app/services/endpoint_service.py` | CRUD, URL normalization, duplicate URL detection (`409 Conflict`), paginated check history. |
| **Business** | Incident Service | `app/services/incident_service.py` | Persists `CheckResult`, updates endpoint status, opens/resolves `Incident` rows, triggers notifications. |
| **Business** | Analytics Service | `app/services/analytics_service.py` | Computes overview KPIs, uptime %, latency averages, and recovery durations over `24h`/`7d`/`30d`. |
| **Business** | Notification Service | `app/services/notification_service.py` | Persists and lists notifications; toggles `is_read`. |
| **Monitoring** | HTTPX Checker | `app/monitoring/checker.py` | Executes non-redirecting `GET` streams, measures latency, classifies errors. |
| **Monitoring** | Scheduler | `app/monitoring/scheduler.py` | Runs `AsyncIOScheduler`, selects due endpoints, enforces `asyncio.Semaphore` & overlap lock. |
| **Data** | ORM & Engine | `app/database/*`, `app/models/*` | SQLAlchemy 2.x models, `UTCDateTime` normalization, SQLite `WAL` + `foreign_keys=ON` PRAGMAs. |

---

## 3. Data Flow & Database Relationships

Detailed ERD: [`docs/architecture/drawio/database-erd.svg`](docs/architecture/drawio/database-erd.svg) ([`.drawio`](docs/architecture/drawio/database-erd.drawio))

All tables use integer primary keys, UTC-aware timestamps (`UTCDateTime`), and `ON DELETE CASCADE` foreign keys:

- **`monitored_endpoints` (1) → (N) `check_results`**: Stores every health check (`is_success`, `status_code`, `response_time_ms`, `error_type`, `error_message`, `checked_at`). Indexed on `(endpoint_id, checked_at)`.
- **`monitored_endpoints` (1) → (N) `incidents`**: Tracks outage intervals (`status`: `active` | `resolved`, `failure_count`, `summary`, `started_at`, `resolved_at`). Indexed on `(endpoint_id, status)`.
- **`monitored_endpoints` (1) → (N) `notifications`** and **`incidents` (1) → (N) `notifications`**: Records `incident_opened` and `incident_resolved` events with `is_read` state.

Schema changes are managed strictly through **Alembic** (`alembic upgrade head`); application startup never runs `Base.metadata.create_all()`.

---

## 4. Monitoring & Scheduling Lifecycle

Detailed sequence: [`docs/architecture/monitoring-sequence.mmd`](docs/architecture/monitoring-sequence.mmd) · Lifecycle diagram: [`monitoring-incident-lifecycle.svg`](docs/architecture/drawio/monitoring-incident-lifecycle.svg)

1. **Startup**: FastAPI `lifespan` starts a single `AsyncIOScheduler` instance (`id="api_sentinel_due_checks"`, `max_instances=1`, `coalesce=True`).
2. **Due Selection**: Every `scheduler_tick_seconds` (default `10s`), `run_due_checks()` queries active endpoints where `last_checked_at` is `None` or `(now - last_checked_at) >= check_interval`.
3. **Overlap Prevention**: `check_endpoint_by_id()` checks an in-memory `_in_flight_ids` set guarded by `asyncio.Lock`. If a scheduled or manual check is already running for that `endpoint_id`, the duplicate call is skipped (manual API returns `409 Conflict`).
4. **Bounded Concurrency**: In-flight HTTPX requests are bounded by `asyncio.Semaphore(max_concurrent_checks)` (default `10`).
5. **Check Execution**: `perform_http_check()` revalidates DNS, opens `client.stream("GET", url, follow_redirects=False)`, reads `status_code` without buffering the response body, and records elapsed time via `time.perf_counter()`.

---

## 5. Incident Lifecycle

Detailed lifecycle: [`docs/architecture/drawio/monitoring-incident-lifecycle.svg`](docs/architecture/drawio/monitoring-incident-lifecycle.svg) ([`.drawio`](docs/architecture/drawio/monitoring-incident-lifecycle.drawio))

- **Healthy (`200 <= status_code < 400`)**: Resets `consecutive_failures = 0`, sets endpoint status to `operational`. If an `active` incident exists, marks it `resolved`, sets `resolved_at`, and creates an `incident_resolved` notification.
- **Failure (`>= 400`, timeout, connection/DNS error, or SSRF block)**: Increments `consecutive_failures`.
  - Below threshold (`< 3`): sets endpoint status to `degraded`.
  - Reaches threshold (`>= 3`) with no active incident: sets endpoint status to `unavailable`, creates one `active` `Incident`, and creates an `incident_opened` notification.
  - Subsequent failures while an active incident exists: increments `Incident.failure_count` without creating duplicate active incidents.

---

## 6. Analytics & Response-Time Calculation Consistency

- **Uptime %**: `round((successful_checks / total_checks) * 100, 2)` within the requested window (`24h`, `7d`, `30d`). Only checks with `is_success = True` count as successful. When `total_checks == 0`, uptime is `null` (never fabricated as `100%`).
- **Average Response Time (`avg_response_time_ms`)**: Arithmetic mean of all non-null `CheckResult.response_time_ms` values in the window (rounded to 2 decimal places). Both successful responses and failed/timed-out requests with measured elapsed durations are included so latency spikes during outages remain visible across `/analytics/overview`, `/analytics/uptime`, and `/analytics/response-times`.

---

## 7. Security Implementation

- **SSRF Controls (`app/core/security.py`)**:
  - Allows `http` and `https` schemes only; rejects embedded `user:pass@` URLs.
  - Rejects `localhost`, `.localhost`, loopback, private, link-local, CGNAT (`100.64.0.0/10`), multicast, unspecified, and reserved IP ranges.
  - Resolves hostnames via `socket.getaddrinfo` and verifies every returned IP is globally routable.
- **HTTP Client Hardening**: Disables redirects (`follow_redirects=False`), avoids downloading response bodies, enforces per-endpoint timeouts, and truncates/sanitizes error messages before persistence.

---

## 8. Key Engineering Decisions & Known Limitations (Version 1)

- **Single-Process Scheduler**: `APScheduler` and `_in_flight_ids` live in-process. Multi-worker deployments (`--workers > 1`) would duplicate scheduled jobs; v1 is intended to run as a single process.
- **SQLite with PostgreSQL Portability**: SQLite WAL mode enables concurrent reads during writes for local development, while `UTCDateTime` and `psycopg[binary]` (installed as a dependency) keep the SQLAlchemy layer portable to PostgreSQL in a future version.
- **DNS Rebinding TOCTOU Window**: Pre-request DNS validation mitigates SSRF against internal IPs, but because `httpx` performs its own socket connection by hostname, a narrow TOCTOU window remains for rapid DNS rebinding. Transport-level IP pinning with custom SNI/`Host` handling is planned for a future version.
- **No Authentication**: Version 1 binds to `127.0.0.1` for local use and omits user authentication/RBAC.
