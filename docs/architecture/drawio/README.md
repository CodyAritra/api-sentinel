# API Sentinel — Draw.io Architecture Gallery

This directory contains editable **Draw.io** (`.drawio`) source files and GitHub-previewable **SVG** (`.svg`) exports for **API Sentinel (Version 1)**, aligned with the implemented Python codebase.

> Existing Mermaid technical diagrams in [`../README.md`](../README.md) (`docs/architecture/*.mmd`) are preserved alongside these visual assets.

---

## Diagram Index

| Diagram | SVG Preview | Editable Source | What It Shows |
| :--- | :--- | :--- | :--- |
| **1. System Context & Runtime Architecture** | [api-sentinel-architecture.svg](api-sentinel-architecture.svg) | [api-sentinel-architecture.drawio](api-sentinel-architecture.drawio) | Distinct Browser Environment, FastAPI Server Process (API + In-Process APScheduler/HTTPX + Internal SSRF Security), SQLite (`WAL` + `FK`), Alembic CLI, Chart.js CDN, and External Target APIs |
| **2. Monitoring & Incident Lifecycle** | [monitoring-incident-lifecycle.svg](monitoring-incident-lifecycle.svg) | [monitoring-incident-lifecycle.drawio](monitoring-incident-lifecycle.drawio) | `10s` polling tick vs. `60s` endpoint interval, `_in_flight_ids` overlap guard, `asyncio.Semaphore`, SSRF/DNS check, HTTPX non-redirecting `GET` stream, and 1st/2nd/3rd/4th+ failure & recovery branches |
| **3. Database Entity Relationship Diagram** | [database-erd.svg](database-erd.svg) | [database-erd.drawio](database-erd.drawio) | `monitored_endpoints` (parent), `check_results`, `incidents`, and `notifications` with exact column types, nullability, PK/FK/UK markers, and `ON DELETE CASCADE` `1 : 0..*` cardinalities |

---

## Previews

### 1. System Context & Runtime Architecture (Version 1)
![API Sentinel System Context & Runtime Architecture](api-sentinel-architecture.svg)

### 2. Monitoring & Incident Lifecycle
![API Sentinel Monitoring & Incident Lifecycle](monitoring-incident-lifecycle.svg)

### 3. Database Entity Relationship Diagram
![API Sentinel Database Entity Relationship Diagram](database-erd.svg)
