# API Sentinel

**API Sentinel** is a full-stack API Monitoring and Incident Management Platform built with **Python 3.14**, **FastAPI**, **SQLAlchemy 2.x**, **Alembic**, **HTTPX**, **APScheduler**, **Jinja2**, and **Chart.js**.

It registers external HTTP/HTTPS endpoints, runs periodic asynchronous health checks with SSRF safeguards, measures response times, detects consecutive failures to open incidents, tracks service recovery, generates in-app notifications, and visualizes real-time analytics on a dark-themed SaaS dashboard.

---

## Features

- **Overview Dashboard (`/`)**: Live KPIs (total/active/operational/unavailable endpoints, uptime %, average latency, active incidents), response-time history chart, endpoint availability chart, recent incidents, and recent activity — all computed from actual database records.
- **Endpoint Management (`/endpoints`)**: Register, edit, pause/enable, delete, filter, and trigger immediate on-demand checks.
- **Endpoint Details (`/endpoints/{id}`)**: Per-endpoint response-time trend (24h, 7d, 30d), check history, and incident log.
- **Incident Management (`/incidents`)**: Automatic incident creation after 3 consecutive failed checks, duplicate active incident prevention, automatic recovery detection with duration tracking, and separate Active/Resolved views.
- **Analytics (`/analytics`)**: 24h / 7d / 30d uptime %, average response time, failure counts, incident counts, and average recovery duration. Missing data is never counted as uptime.
- **Notifications (`/notifications`)**: In-app notifications for incident start and recovery events with read/unread state management.
- **SSRF Security Controls**: Scheme allowlist (`http`/`https`), rejection of `localhost`, loopback, private, link-local, CGNAT, multicast, and reserved IPs, pre-flight and pre-check DNS validation, disabled automatic redirects, streaming without full-body download, and sanitized error messages.

---

## Tech Stack

- **Backend:** FastAPI, Pydantic v2, Pydantic Settings, Uvicorn
- **Database:** SQLite (v1 local default with WAL mode & foreign keys enabled), portable to PostgreSQL via SQLAlchemy 2.x + `psycopg[binary]` + Alembic migrations
- **Monitoring:** `httpx.AsyncClient` + `APScheduler` (`AsyncIOScheduler`) + `asyncio.Semaphore` bounded concurrency
- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Jinja2, Chart.js
- **Testing & Quality:** Pytest, `pytest-cov`, HTTPX/FastAPI `TestClient`, Ruff

---

## Quick Start (Windows PowerShell)

1. **Navigate to the project directory:**
   ```powershell
   cd C:\Python-Development\api-sentinel
   ```

2. **Verify `.env` exists** (already configured for local SQLite; copy `.env.example` if setting up fresh):
   ```powershell
   Copy-Item .env.example .env
   ```

3. **Apply database migrations:**
   ```powershell
   .\.venv\Scripts\alembic.exe upgrade head
   ```

4. **Start the application (bound to `127.0.0.1:8000`):**
   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
   ```

5. **Open in your browser:**
   - Dashboard: `http://127.0.0.1:8000/`
   - Interactive OpenAPI Docs: `http://127.0.0.1:8000/docs`

---

## Running Tests & Linting

```powershell
cd C:\Python-Development\api-sentinel
.\.venv\Scripts\ruff.exe check app tests
.\.venv\Scripts\python.exe -m pytest -v --cov=app --cov-report=term-missing
```

---

## Architecture & Known Limitations

See [ARCHITECTURE.md](ARCHITECTURE.md) for the module breakdown, database schema, monitoring lifecycle, security model, and documented v1 limitations (single-process scheduler, SQLite concurrency trade-offs, and DNS rebinding TOCTOU window).
