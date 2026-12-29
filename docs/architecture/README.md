# API Sentinel — C4 Architecture Diagrams

This directory contains the C4 Model and behavioral architecture diagrams for **API Sentinel (Version 1)**, derived directly from the repository source code (`app/`, `migrations/`, `pyproject.toml`).

> **Scope & Runtime Truth (Version 1):** Single-process FastAPI + Uvicorn application bound to `127.0.0.1:8000`, using an in-process `APScheduler` (`AsyncIOScheduler`), `httpx.AsyncClient`, and local **SQLite** (`api_sentinel.db`) managed via **Alembic**. No microservices, Redis, Celery, or PostgreSQL server are deployed in v1.

---

## Diagram Index

| Level / View | File | Purpose |
| :--- | :--- | :--- |
| **C4 Level 1 — System Context** | [`system-context.mmd`](system-context.mmd) | System boundaries, local operator, external targets, and Chart.js CDN |
| **C4 Level 2 — Container** | [`container.mmd`](container.mmd) | Runnable units (Browser UI, FastAPI app, APScheduler, SQLite, Alembic) |
| **C4 Level 3 — Component** | [`component.mmd`](component.mmd) | Internal FastAPI routes, domain services, monitoring engine, and ORM |
| **Behavioral — Monitoring** | [`monitoring-sequence.mmd`](monitoring-sequence.mmd) | Scheduled/manual check flow, overlap lock, Semaphore, and SSRF validation |
| **Behavioral — Incidents** | [`incident-sequence.mmd`](incident-sequence.mmd) | 3-failure threshold, duplicate prevention, recovery, and notifications |
| **Data — Entity Relationship** | [`database-erd.mmd`](database-erd.mmd) | SQLite tables, columns, keys, and `ON DELETE CASCADE` relationships |

---

## 1. System Context Diagram (C4 Level 1)

```mermaid
flowchart LR
    user["Developer / Operator<br/>(Local User)"]
    sentinel["API Sentinel<br/>(FastAPI + APScheduler + SQLite)<br/>127.0.0.1:8000"]
    targets["External Target APIs & Websites<br/>(Public HTTP/HTTPS Endpoints)"]
    cdn["Chart.js CDN<br/>(cdn.jsdelivr.net)"]

    user -->|"Registers endpoints, inspects<br/>incidents & analytics (HTTP/UI)"| sentinel
    sentinel -->|"Sends non-redirecting GET<br/>health checks (HTTP/HTTPS)"| targets
    user -->|"Loads Chart.js script<br/>in browser (HTTPS)"| cdn
```

---

## 2. Container Diagram (C4 Level 2)

```mermaid
flowchart TB
    user["Developer / Operator"]

    subgraph Boundary["API Sentinel Host (127.0.0.1, Single Process)"]
        browser["Web Browser UI<br/>(Jinja2 HTML5, CSS3, Vanilla JS, Chart.js)"]
        api["FastAPI Web & API Application<br/>(Uvicorn ASGI, Python 3.14)"]
        sched["In-Process Monitoring Scheduler<br/>(APScheduler AsyncIOScheduler + HTTPX)"]
        db[("SQLite Database<br/>(api_sentinel.db, WAL + FK PRAGMAs)")]
        alembic["Alembic CLI<br/>(Schema Migrations)"]
    end

    targets["External HTTP/HTTPS Endpoints"]
    cdn["Chart.js CDN"]

    user -->|"Uses dashboard & API"| browser
    browser -->|"Fetches HTML & /api/v1/* JSON"| api
    browser -.->|"Loads Chart.js"| cdn
    api <-->|"Lifespan start/stop &<br/>manual check triggers"| sched
    api -->|"Reads/writes via SQLAlchemy 2.x"| db
    sched -->|"Persists checks, incidents &<br/>notifications via SQLAlchemy 2.x"| db
    sched -->|"Async GET streams<br/>(SSRF-validated)"| targets
    alembic -->|"Applies versioned DDL"| db
```

---

## 3. Component Diagram (C4 Level 3)

```mermaid
flowchart TB
    subgraph Presentation["Presentation & Routing"]
        pages["Page Routes<br/>(app/api/routes/pages.py)"]
        rest["REST API Routes<br/>(/api/v1/*)"]
        schemas["Pydantic v2 Schemas<br/>(app/schemas/)"]
        deps["Dependencies<br/>(get_db)"]
        errors["Exception Handlers<br/>(app/core/exceptions.py)"]
    end

    subgraph Services["Business Logic Layer"]
        ep_svc["Endpoint Service<br/>(endpoint_service.py)"]
        inc_svc["Incident Service<br/>(incident_service.py)"]
        an_svc["Analytics Service<br/>(analytics_service.py)"]
        notif_svc["Notification Service<br/>(notification_service.py)"]
    end

    subgraph Monitoring["Monitoring & Security"]
        sched["MonitoringScheduler<br/>(scheduler.py)"]
        checker["Async HTTPX Checker<br/>(checker.py)"]
        ssrf["SSRF Security Validator<br/>(security.py)"]
    end

    subgraph Data["Persistence Layer"]
        orm["SQLAlchemy 2.x SessionLocal<br/>(MonitoredEndpoint, CheckResult,<br/>Incident, Notification)"]
    end

    rest --> schemas
    rest --> deps
    rest --> errors
    rest --> ep_svc
    rest --> inc_svc
    rest --> an_svc
    rest --> notif_svc
    rest -->|"Manual check"| sched

    ep_svc --> ssrf
    inc_svc --> notif_svc

    sched --> checker
    checker --> ssrf
    sched --> inc_svc

    ep_svc --> orm
    inc_svc --> orm
    an_svc --> orm
    notif_svc --> orm
    deps --> orm
```

---

## 4. Monitoring Workflow Sequence

```mermaid
sequenceDiagram
    autonumber
    participant APS as APScheduler (10s tick)
    participant MS as MonitoringScheduler
    participant DB as SQLite (SQLAlchemy)
    participant SEC as SSRF Validator
    participant HTTP as HTTPX AsyncClient
    participant EXT as Target Endpoint
    participant INC as Incident Service

    APS->>MS: run_due_checks()
    MS->>DB: Query active MonitoredEndpoints due for check
    DB-->>MS: Due endpoint IDs

    loop For each due endpoint (bounded by Semaphore)
        MS->>MS: Acquire _state_lock & check _in_flight_ids
        alt Already in-flight
            MS-->>MS: Skip overlapping check
        else Not in-flight
            MS->>DB: Load target_url & timeout_seconds
            MS->>HTTP: Acquire asyncio.Semaphore slot
            HTTP->>SEC: validate_target_url(url, resolve_dns=True)
            alt SSRF or DNS validation fails
                SEC-->>HTTP: SecurityValidationError
                HTTP-->>MS: CheckOutcome(is_success=False, ssrf_blocked/dns_error)
            else URL & DNS valid
                HTTP->>EXT: stream("GET", url, follow_redirects=False)
                EXT-->>HTTP: HTTP status code (body not buffered)
                HTTP-->>MS: CheckOutcome(is_success, status_code, latency_ms)
            end
            MS->>INC: record_check_outcome(db, endpoint, outcome)
            INC->>DB: Insert CheckResult & update MonitoredEndpoint
            MS->>MS: Release _in_flight_ids lock
        end
    end
```

---

## 5. Incident Detection & Recovery Sequence

```mermaid
sequenceDiagram
    autonumber
    participant CHK as HTTPX Checker
    participant INC as Incident Service
    participant NOTIF as Notification Service
    participant DB as SQLite (SQLAlchemy)

    alt Consecutive Failures 1 & 2 (below threshold = 3)
        CHK->>INC: record_check_outcome(is_success=False)
        INC->>DB: Insert CheckResult & increment consecutive_failures
        INC->>DB: Set endpoint.status = "degraded"
    else 3rd Consecutive Failure (no active incident)
        CHK->>INC: record_check_outcome(is_success=False)
        INC->>DB: Insert CheckResult & set consecutive_failures = 3
        INC->>DB: Set endpoint.status = "unavailable"
        INC->>DB: Create Incident (status="active", failure_count=3)
        INC->>NOTIF: create_notification(event="incident_opened")
        NOTIF->>DB: Insert Notification (is_read=False)
    else Subsequent Failure (active incident exists)
        CHK->>INC: record_check_outcome(is_success=False)
        INC->>DB: Insert CheckResult & increment Incident.failure_count
    else Recovery Check (200 <= status_code < 400)
        CHK->>INC: record_check_outcome(is_success=True, status_code=200)
        INC->>DB: Insert CheckResult & reset consecutive_failures = 0
        INC->>DB: Set endpoint.status = "operational"
        INC->>DB: Update active Incident (status="resolved", resolved_at=now)
        INC->>NOTIF: create_notification(event="incident_resolved")
        NOTIF->>DB: Insert Notification (is_read=False)
    end
```

---

## 6. Database Entity Relationship Diagram

```mermaid
erDiagram
    MONITORED_ENDPOINTS {
        int id PK
        string name
        string url UK
        text description
        int check_interval
        float timeout_seconds
        bool is_active
        string status
        int consecutive_failures
        datetime last_checked_at
        datetime created_at
        datetime updated_at
    }

    CHECK_RESULTS {
        int id PK
        int endpoint_id FK
        bool is_success
        int status_code
        float response_time_ms
        string error_type
        text error_message
        datetime checked_at
    }

    INCIDENTS {
        int id PK
        int endpoint_id FK
        string status
        int failure_count
        text summary
        datetime started_at
        datetime resolved_at
    }

    NOTIFICATIONS {
        int id PK
        int endpoint_id FK
        int incident_id FK
        string event_type
        string title
        text message
        bool is_read
        datetime created_at
    }

    MONITORED_ENDPOINTS ||--o{ CHECK_RESULTS : "records"
    MONITORED_ENDPOINTS ||--o{ INCIDENTS : "triggers"
    MONITORED_ENDPOINTS ||--o{ NOTIFICATIONS : "generates"
    INCIDENTS ||--o{ NOTIFICATIONS : "produces"
```
