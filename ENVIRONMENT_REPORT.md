# API Sentinel — Development Environment Summary

**Target Runtime:** Windows 11 · Python 3.14.6 · SQLite (v1 local default)

---

## 1. Runtime & Tooling Summary

| Component | Configuration | Notes |
| :--- | :--- | :--- |
| **Python** | `Python 3.14.6` | Isolated inside project `.venv/` |
| **Package Manager** | `pip 26.3.1` | Dependencies pinned in `requirements.txt` |
| **Database (v1)** | SQLite (`sqlite:///./api_sentinel.db`) | WAL mode + `PRAGMA foreign_keys=ON`; managed via Alembic |
| **PostgreSQL Driver** | `psycopg[binary]==3.3.11` | Installed for seamless migration to PostgreSQL when needed |
| **Linter** | `ruff==0.17.8` | Configured in `pyproject.toml` |
| **Test Runner** | `pytest==9.2.0` + `pytest-cov==7.1.0` | Isolated `tmp_path` SQLite DB + mocked HTTPX/DNS |

---

## 2. Installed Direct Dependencies (`requirements.txt`)

- **Backend:** `fastapi==0.170.1`, `uvicorn==0.58.0`, `pydantic==2.14.4`, `pydantic-settings==2.16.4`
- **Database:** `SQLAlchemy==2.1.10`, `alembic==1.20.1`, `psycopg[binary]==3.3.11`
- **Monitoring:** `httpx==0.29.0`, `APScheduler==3.11.4`
- **Templates:** `Jinja2==3.1.6`
- **Testing & Quality:** `pytest==9.2.0`, `pytest-cov==7.1.0`, `ruff==0.17.8`

---

## 3. Environment & Security Notes

- Actual runtime settings live in an untracked `.env` file (excluded by `.gitignore`); `.env.example` provides a safe template without credentials.
- Application binds to `127.0.0.1:8000` for local development.
- Frontend uses Jinja2, HTML5, CSS3, Vanilla JS, and Chart.js (via CDN); no Node.js build pipeline is required.
