# API Sentinel — Editable Draw.io Architecture Diagrams

This directory contains editable **Draw.io** (`.drawio`) source diagrams and GitHub-previewable **SVG** (`.svg`) exports for **API Sentinel (Version 1)**, generated directly from the verified Python codebase.

> Existing Mermaid diagrams in [`../README.md`](../README.md) (`docs/architecture/*.mmd`) are preserved alongside these Draw.io sources.

---

## Diagrams

| Diagram | SVG Preview | Editable Draw.io Source | Scope |
| :--- | :--- | :--- | :--- |
| **System Context & Container Architecture** | [api-sentinel-architecture.svg](api-sentinel-architecture.svg) | [api-sentinel-architecture.drawio](api-sentinel-architecture.drawio) | C4-style boundary (`127.0.0.1:8000`), Browser UI, FastAPI, APScheduler + HTTPX, SSRF Validator, SQLite, Alembic, Chart.js CDN, and external targets |
| **Monitoring & Incident Lifecycle** | [monitoring-incident-lifecycle.svg](monitoring-incident-lifecycle.svg) | [monitoring-incident-lifecycle.drawio](monitoring-incident-lifecycle.drawio) | `10s` tick / manual check, `_in_flight_ids` + `Semaphore`, DNS revalidation, HTTPX `GET` stream, 3-failure incident threshold, recovery, and notifications |
| **Database Entity Relationship Diagram** | [database-erd.svg](database-erd.svg) | [database-erd.drawio](database-erd.drawio) | `monitored_endpoints`, `check_results`, `incidents`, and `notifications` with PKs, FKs, unique keys, and `1 : N` `CASCADE` cardinalities |

---

## Previews

### 1. System Context & Container Architecture
![API Sentinel Architecture](api-sentinel-architecture.svg)

### 2. Monitoring & Incident Lifecycle
![Monitoring & Incident Lifecycle](monitoring-incident-lifecycle.svg)

### 3. Database Entity Relationship Diagram
![Database ERD](database-erd.svg)
