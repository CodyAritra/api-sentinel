# API Sentinel

**An asynchronous API Monitoring and Incident Management Platform built with Python 3.14, FastAPI, SQLAlchemy 2.x, HTTPX, APScheduler, and Chart.js.**

![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.170-009688?logo=fastapi&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.1-D71F00)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-41%20Passing-10B981)
![Ruff](https://img.shields.io/badge/Lint-Ruff-261230)

API Sentinel enables developers and operations teams to register external HTTP/HTTPS endpoints, run periodic non-blocking health checks, measure response latency, detect consecutive failures to open incidents, track automatic recovery, and analyze historical availability through a dark-themed SaaS dashboard.

![API Sentinel Overview Dashboard](docs/screenshots/dashboard.png)

---

## Table of Contents

- [Main Features](#main-features)
- [Technology Stack](#technology-stack)
- [Application Screenshots](#application-screenshots)
- [Architecture](#architecture)
- [Project Directory Structure](#project-directory-structure)
- [Installation & Setup (Windows 11)](#installation--setup-windows-11)
- [Running the Application](#running-the-application)
- [REST API Overview](#rest-api-overview)
- [Monitoring & Incident Workflows](#monitoring--incident-workflows)
- [Automated Testing](#automated-testing)
- [Security Considerations](#security-considerations)
- [Known Limitations & Future Improvements](#known-limitations--future-improvements)

---

## Main Features

- **Real-Time Overview Dashboard**: Displays live KPIs (total, active, operational, and unavailable endpoints, overall uptime %, average latency, and active incidents), response-time history, endpoint availability distribution, and recent activity derived strictly from stored database records.
- **Endpoint Lifecycle Management**: Register, edit, pause/resume, filter, delete, and trigger immediate on-demand health checks with configurable check intervals (10s–86400s) and timeouts (1s–60s).
- **Asynchronous Monitoring Engine**: Uses `APScheduler` (`AsyncIOScheduler`) and `httpx.AsyncClient` with bounded concurrency (`asyncio.Semaphore`) and per-endpoint overlap locking.
- **Automated Incident Detection & Recovery**: Opens an incident after 3 consecutive failed checks (preventing duplicate active incidents), tracks subsequent failures, resolves the incident on recovery, and records outage duration.
- **In-App Notifications**: Automatically generates `incident_opened` and `incident_resolved` notifications with read/unread state management.
- **Historical Analytics**: Computes 24-hour, 7-day, and 30-day uptime percentages, average response times, failure counts, incident counts, and average recovery durations without fabricating missing history.
- **SSRF Safeguards**: Validates URL schemes, blocks `localhost`, private, loopback, link-local, CGNAT, multicast, and reserved IP ranges, revalidates DNS before requests, disables automatic redirects, and streams responses without buffering full bodies.

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python 3.14.6, FastAPI, Uvicorn, Pydantic v2, Pydantic Settings |
| **Database & Migrations** | SQLAlchemy 2.x, Alembic, SQLite (WAL mode + foreign keys enabled; `psycopg[binary]` installed for future PostgreSQL portability) |
| **Monitoring & Concurrency** | APScheduler 3.x (`AsyncIOScheduler`), HTTPX (`AsyncClient`), `asyncio` |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript, Jinja2, Chart.js 4 |
| **Testing & Quality** | Pytest, `pytest-cov`, FastAPI `TestClient`, HTTPX `MockTransport`, Ruff |

---

## Application Screenshots

### Endpoint Management
Register, edit, pause/resume, delete, and manually check monitored endpoints.

![Endpoint Management](docs/screenshots/endpoints.png)

### Incident Management
Separates active outages from resolved incidents with failure counts and recovery durations.

![Incident Management](docs/screenshots/incidents.png)

### Analytics
Displays 24h / 7d / 30d uptime percentages, response-time trends, and per-endpoint reliability breakdowns.

![Analytics](docs/screenshots/analytics.png)

### Notifications
Tracks incident start and recovery notifications with filtering and read/unread state toggles.

![Notifications](docs/screenshots/notifications.png)

---

## Architecture

API Sentinel follows a layered modular architecture separating presentation, HTTP routing, business logic, asynchronous monitoring, and persistence.

```mermaid
flowchart TB
    subgraph Presentation["Presentation Layer"]
        browser["Web Browser"]
        jinja["Jinja2 Templates (HTML5 / CSS3)"]
        js["Vanilla JS Modules & Chart.js"]
        browser -->|"GET HTML Pages"| jinja
        browser -->|"Fetch JSON & Render Charts"| js
    end

    subgraph Application["Application Layer (FastAPI)"]
        fastapi["FastAPI App & Lifespan (app/main.py)"]
        pages["Page Routes (pages.py)"]
        api_routes["REST API Routes (/api/v1/*)"]
        deps["Dependencies (get_db)"]
        schemas["Pydantic v2 Schemas"]
        fastapi --> pages
        fastapi --> api_routes
        pages --> jinja
        js -->|"HTTP / JSON"| api_routes
        api_routes --> schemas
        api_routes --> deps
    end

    subgraph Business["Business Logic Layer (Services)"]
        ep_svc["Endpoint Service"]
        inc_svc["Incident Service"]
        an_svc["Analytics Service"]
        notif_svc["Notification Service"]
        api_routes --> ep_svc
        api_routes --> inc_svc
        api_routes --> an_svc
        api_routes --> notif_svc
        inc_svc --> notif_svc
    end

    subgraph Monitoring["Monitoring Layer"]
        sched["APScheduler (AsyncIOScheduler)"]
        guard["Overlap Guard & asyncio.Semaphore"]
        checker["Async HTTPX Checker (GET, no redirects)"]
        ssrf["SSRF Security Validator (URL / IP / DNS)"]
        ext["External HTTP/HTTPS Endpoints"]
        fastapi -->|"Startup / Shutdown"| sched
        api_routes -->|"Manual Check Trigger"| sched
        sched --> guard
        guard --> checker
        ep_svc -->|"Validate URL on Create/Update"| ssrf
        checker -->|"Pre-check DNS Revalidation"| ssrf
        checker -->|"HTTP GET Stream"| ext
        checker -->|"Record Outcome"| inc_svc
    end

    subgraph Data["Data Layer"]
        orm["SQLAlchemy 2.x ORM & SessionLocal"]
        m_ep["MonitoredEndpoint"]
        m_chk["CheckResult"]
        m_inc["Incident"]
        m_notif["Notification"]
        alembic["Alembic Migrations"]
        sqlite[("SQLite Database (WAL + FK PRAGMAs)")]
        deps --> orm
        ep_svc --> orm
        inc_svc --> orm
        an_svc --> orm
        notif_svc --> orm
        sched --> orm
        orm --> m_ep
        orm --> m_chk
        orm --> m_inc
        orm --> m_notif
        m_ep --> sqlite
        m_chk --> sqlite
        m_inc --> sqlite
        m_notif --> sqlite
        alembic -->|"Schema Versioning"| sqlite
    end
```

Source diagram: [`docs/architecture.mmd`](docs/architecture.mmd) · Detailed design notes: [`ARCHITECTURE.md`](ARCHITECTURE.md)

### How Components Work Together

1. **Endpoint Registration**: `POST /api/v1/endpoints` validates input with Pydantic, checks SSRF rules (scheme, IP range, DNS resolution) in `app/core/security.py`, prevents duplicate URLs, and persists a `MonitoredEndpoint`.
2. **Scheduled Checks**: `MonitoringScheduler` ticks on a configurable interval (`10s` default), selects active endpoints whose `check_interval` has elapsed, and dispatches checks under an `asyncio.Semaphore` and per-endpoint overlap lock.
3. **HTTPX Health Checks**: `perform_http_check()` revalidates DNS, sends a non-redirecting `GET` stream, measures elapsed latency in milliseconds, and records HTTP status codes or sanitized failure categories (`http_error`, `timeout`, `connection_error`, `dns_error`, `ssrf_blocked`).
4. **Incident & Recovery Processing**: `record_check_outcome()` stores the `CheckResult`, updates endpoint status, opens an `Incident` + `Notification` at 3 consecutive failures, and resolves the active `Incident` + emits a recovery `Notification` on the next `2xx`/`3xx` response.
5. **Dashboard & Analytics**: Frontend JS modules fetch JSON from `/api/v1/analytics/*`, `/api/v1/endpoints`, `/api/v1/incidents`, and `/api/v1/notifications`, rendering Chart.js graphs and live tables.

---

## Project Directory Structure

```text
api-sentinel/
├── app/
│   ├── main.py                  # FastAPI app factory & lifespan scheduler startup/shutdown
│   ├── config.py                # Pydantic Settings loaded from .env
│   ├── dependencies.py          # Request-scoped SQLAlchemy session dependency
│   ├── api/routes/              # REST API (/api/v1/*) & Jinja2 HTML page routes
│   ├── core/                    # Logging, unified exception handlers, SSRF security
│   ├── database/                # DeclarativeBase, UTCDateTime, SQLite/Postgres engine setup
│   ├── models/                  # MonitoredEndpoint, CheckResult, Incident, Notification
│   ├── schemas/                 # Pydantic v2 request/response models
│   ├── services/                # Endpoint, Incident, Notification, and Analytics services
│   ├── monitoring/              # Async HTTPX checker & APScheduler runner
│   ├── templates/               # Dark-themed Jinja2 HTML5 templates
│   └── static/                  # CSS3 styles, Vanilla JS modules, SVG logo
├── docs/
│   ├── architecture.mmd         # Mermaid architecture source
│   └── screenshots/             # Application UI screenshots
├── migrations/                  # Alembic configuration & schema migrations
├── tests/
│   ├── conftest.py              # Isolated SQLite & FastAPI TestClient fixtures
│   ├── unit/                    # SSRF security, HTTPX checker, incident lifecycle tests
│   └── integration/             # Endpoint CRUD, checks, analytics, notifications, pages tests
├── alembic.ini
├── pyproject.toml               # Ruff & Pytest configuration
├── requirements.txt             # Pinned Python dependencies
├── .env.example                 # Environment variable template
├── .gitignore
├── ARCHITECTURE.md              # Detailed architecture & engineering decisions
├── ENVIRONMENT_REPORT.md        # Sanitized development environment summary
└── README.md
```

---

## Installation & Setup (Windows 11)

### Requirements
- Windows 11 (or Windows 10)
- Python 3.12+ (developed and verified on Python 3.14.6)
- Git

### 1. Clone the Repository

```powershell
git clone https://github.com/WuXingZuang/api-sentinel.git
cd api-sentinel
```

### 2. Create and Activate Virtual Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

> **Note:** If PowerShell script execution is restricted on your system, invoke `.\.venv\Scripts\python.exe` directly or activate from Command Prompt (`.\.venv\Scripts\activate.bat`).

### 3. Install Dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 4. Configure Environment Variables

Copy `.env.example` to `.env`:

```powershell
Copy-Item .env.example .env
```

Default `.env` values use SQLite (`DATABASE_URL=sqlite:///./api_sentinel.db`) and bind to `127.0.0.1:8000`. Keep `.env` untracked.

### 5. Run Database Migrations

```powershell
.\.venv\Scripts\alembic.exe upgrade head
```

---

## Running the Application

Start the FastAPI server with Uvicorn (single worker process):

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

- **Dashboard:** `http://127.0.0.1:8000/`
- **Swagger UI (OpenAPI):** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`

---

## REST API Overview

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Application, database, and scheduler health status |
| `GET` | `/api/v1/endpoints` | List endpoints (paginated, filterable by `is_active` / `status`) |
| `POST` | `/api/v1/endpoints` | Register a new endpoint with SSRF validation |
| `GET` | `/api/v1/endpoints/{id}` | Retrieve endpoint details |
| `PATCH` | `/api/v1/endpoints/{id}` | Update endpoint settings or pause/resume monitoring |
| `DELETE` | `/api/v1/endpoints/{id}` | Delete an endpoint and cascade its history |
| `GET` | `/api/v1/endpoints/{id}/checks` | List historical check results for an endpoint |
| `POST` | `/api/v1/endpoints/{id}/check` | Trigger an immediate on-demand health check |
| `GET` | `/api/v1/incidents` | List incidents (filterable by `status` or `endpoint_id`) |
| `GET` | `/api/v1/incidents/{id}` | Retrieve incident details and duration |
| `GET` | `/api/v1/analytics/overview` | Dashboard KPIs (`window_hours`: 24, 168, 720) |
| `GET` | `/api/v1/analytics/uptime` | Per-endpoint and aggregate uptime metrics |
| `GET` | `/api/v1/analytics/response-times` | Chronological latency points for Chart.js |
| `GET` | `/api/v1/notifications` | List incident/recovery notifications |
| `PATCH` | `/api/v1/notifications/{id}` | Mark a notification as read or unread |

---

## Monitoring & Incident Workflows

1. **Monitoring Cycle**: Every `10s` (configurable), `APScheduler` checks active endpoints whose `check_interval` (default `60s`) has elapsed. An in-memory lock prevents overlapping checks for the same endpoint.
2. **Failure & Incident Creation**:
   - Failures 1 and 2 transition the endpoint to `degraded`.
   - Failure 3 transitions the endpoint to `unavailable`, opens a single `active` `Incident`, and creates an `incident_opened` `Notification`.
   - Subsequent failures increment `failure_count` on the existing active incident without creating duplicates.
3. **Recovery**: The first successful check (`200–399`) resets `consecutive_failures` to `0`, marks the endpoint `operational`, sets `resolved_at` on the active incident (`status = resolved`), and creates an `incident_resolved` `Notification`.

---

## Automated Testing

Run linting and the full test suite (all HTTP requests and DNS lookups are mocked; no external network calls required):

```powershell
.\.venv\Scripts\ruff.exe check app tests
.\.venv\Scripts\python.exe -m pytest -v --cov=app --cov-report=term-missing
```

Current suite: **41 passing tests** covering SSRF validation, HTTPX monitoring outcomes, incident detection and recovery, endpoint CRUD, analytics calculations, notifications, and Jinja2 page rendering.

---

## Security Considerations

- **SSRF Defense**: Enforces `http`/`https` only, rejects embedded credentials, blocks `localhost`, loopback, private, link-local, CGNAT, multicast, and reserved IPs, and validates resolved DNS addresses both at registration and before each HTTP check.
- **Safe Request Handling**: Disables automatic redirects (`follow_redirects=False`), streams responses without downloading full bodies, enforces strict request timeouts, and sanitizes stored error messages.
- **Local Binding**: Configured to bind to `127.0.0.1` for local development.

---

## Known Limitations & Future Improvements

### Known Limitations (Version 1)
- **Single-Process Scheduler**: `APScheduler` and overlap locks run in-process; do not run multiple Uvicorn workers (`--workers > 1`).
- **SQLite Concurrency**: Uses SQLite WAL mode for local simplicity; high-concurrency workloads should migrate to PostgreSQL.
- **DNS Rebinding TOCTOU Window**: Pre-request DNS validation leaves a narrow window before `httpx` opens the socket; full mitigation requires transport-layer IP pinning with custom SNI/`Host` handling.
- **No Authentication**: Version 1 does not implement user accounts or RBAC.

### Future Improvements
- PostgreSQL deployment via Docker Compose (using the already-included `psycopg[binary]` driver).
- External alerting channels (Webhook, Slack, Email).
- User authentication and role-based access control.
- Transport-level IP pinning to eliminate DNS rebinding TOCTOU windows.
