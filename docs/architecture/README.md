# API Sentinel — Technical Mermaid Diagrams

This directory contains supplementary **Mermaid** diagrams that provide code-level and sequence-level detail beyond the primary Draw.io architecture suite in [`drawio/README.md`](drawio/README.md).

> **Primary Architecture Diagrams (Draw.io & SVG):**
> - [System Context & Runtime Architecture](drawio/api-sentinel-architecture.svg) ([`.drawio`](drawio/api-sentinel-architecture.drawio))
> - [Monitoring & Incident Lifecycle](drawio/monitoring-incident-lifecycle.svg) ([`.drawio`](drawio/monitoring-incident-lifecycle.drawio))
> - [Database Entity Relationship Diagram](drawio/database-erd.svg) ([`.drawio`](drawio/database-erd.drawio))

---

## Supplementary Mermaid Diagrams

| View | File | Purpose |
| :--- | :--- | :--- |
| **Component Wiring** | [`component.mmd`](component.mmd) | Module-to-module dependencies across routes, services, monitoring, security, and SQLAlchemy ORM |
| **Monitoring Sequence** | [`monitoring-sequence.mmd`](monitoring-sequence.mmd) | Participant-level async execution order, `_in_flight_ids` lock, `Semaphore`, DNS revalidation, and persistence |

---

## 1. Component Diagram (Module Wiring)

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

## 2. Monitoring Workflow Sequence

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
