# API Sentinel — Environment Audit & Setup Report

**Date:** 2026-12-29
**Workspace:** `C:\Python-Development\api-sentinel`
**Status:** Ready for development with SQLite fallback (Docker Desktop / PostgreSQL not yet installed)

---

## 1. Operating System Information

- **OS:** Windows 11 (`Windows-11-10.0.26300-SP0`, build `10.0.26300`, architecture `AMD64`)
- **PowerShell Version:** Windows PowerShell `5.1.26100.10248`
- **PowerShell Execution Policy:** `Undefined` across all scopes (`MachinePolicy`, `UserPolicy`, `Process`, `CurrentUser`, `LocalMachine`) — defaults to `Restricted` on Windows clients. **Not modified** per policy.
- **Disk Space (`C:\`):** ~185.0 GB free / ~475.8 GB total (~290.7 GB used)
- **Administrator Privileges:** `False` (non-elevated shell)

> Note: `Get-CimInstance Win32_OperatingSystem`, `Get-Service`, and `winget.exe` were unavailable or blocked inside the sandboxed command session; OS and disk details were collected via Python `platform` and `shutil.disk_usage`.

---

## 2. Python Version & Executable Path

- **Version:** `Python 3.14.6` (meets and exceeds Python 3.12+ preference; matches workspace rule)
- **System Executable:** `C:\Users\WIN\AppData\Local\Python\bin\python.exe`
- **WindowsApps Stubs (on PATH earlier than Python):**
  - `C:\Users\WIN\AppData\Local\Microsoft\WindowsApps\python.exe`
  - `C:\Users\WIN\AppData\Local\Microsoft\WindowsApps\py.exe`
- **Virtual Environment Python:** `C:\Python-Development\api-sentinel\.venv\Scripts\python.exe`
- **`pip` (in `.venv`):** `26.3.1` (upgraded from `26.1.2`)
- **`venv` module:** Available and verified
- **Compatibility Check:** `pip check` returned `No broken requirements found.` All requested packages installed cleanly with native Python 3.14 wheels (including `pydantic-core`, `SQLAlchemy`, `psycopg-binary`, `coverage`, and `ruff`).

---

## 3. Git Installation Details

- **Installed:** Yes (pre-existing; not reinstalled)
- **Version:** `git version 2.56.1.windows.2`
- **Executable Path:** `C:\Program Files\Git\cmd\git.exe`
- **Basic Functionality:** Verified (`git --version`, `git config --list`, `git status` ran as expected; `api-sentinel/` is not yet initialized as a Git repo).
- **Observation:** Global `user.name` and `user.email` are not currently configured.

---

## 4. Docker & PostgreSQL Availability

| Component | Status | Details |
| :--- | :--- | :--- |
| **Docker Desktop** | Not installed | `docker` not on PATH; `C:\Program Files\Docker\Docker\Docker Desktop.exe` does not exist |
| **Docker Engine** | Unavailable | Depends on Docker Desktop |
| **Docker Compose** | Unavailable | Depends on Docker Desktop |
| **WSL2** | Not installed | `C:\Windows\System32\wsl.exe` exists, but `wsl --status` reports WSL is not installed (`wsl.exe --install` required) |
| **PostgreSQL (local)** | Not installed | `psql` not on PATH; no `PostgreSQL` directory under `C:\Program Files`, `C:\Program Files (x86)`, or `C:\PostgreSQL` |

Installing Docker Desktop and WSL2 requires **administrator privileges** and typically a **system reboot**, so neither was installed automatically. Per the database fallback policy, `docker-compose.yml` was not created yet and **SQLite** is configured as the temporary local development fallback.

---

## 5. Dependencies Already Installed (System / Pre-existing)

- **Python 3.14.6** (`C:\Users\WIN\AppData\Local\Python\bin\python.exe`)
- **Git 2.56.1.windows.2** (`C:\Program Files\Git\cmd\git.exe`)
- **PyCharm 2026.1.3** (`C:\Program Files\JetBrains\PyCharm 2026.1.3\bin` on PATH)
- **Antigravity IDE** (active workspace access, terminal, PowerShell)
- **Node.js** (`C:\Program Files\nodejs\` already installed — not used or needed for API Sentinel's Jinja2/Vanilla JS/Chart.js frontend)
- **Global Python packages:** Left completely untouched (24 packages total, including `pip 26.1.2`).
- **VS Code:** Not detected in standard paths (`C:\Program Files\Microsoft VS Code` or `%LOCALAPPDATA%\Programs\Microsoft VS Code`).

---

## 6. Dependencies Newly Installed

All project packages were installed **strictly inside `C:\Python-Development\api-sentinel\.venv`**:

- **Backend:** `fastapi`, `uvicorn`, `pydantic`, `pydantic-settings`
- **Database:** `SQLAlchemy`, `alembic`, `psycopg[binary]`
- **HTTP Monitoring:** `httpx`, `APScheduler`
- **Templates:** `Jinja2`
- **Testing:** `pytest`, `pytest-cov`
- **Development Quality:** `ruff`
- **Tooling Upgrade:** `pip` upgraded from `26.1.2` to `26.3.1` inside `.venv`

---

## 7. Versions of Installed Python Packages (`.venv`)

### Direct Project Dependencies (`requirements.txt`)

| Category | Package | Version |
| :--- | :--- | :--- |
| Backend | `fastapi` | `0.170.1` |
| Backend | `uvicorn` | `0.58.0` |
| Backend | `pydantic` | `2.14.4` |
| Backend | `pydantic-settings` | `2.16.4` |
| Database | `SQLAlchemy` | `2.1.10` |
| Database | `alembic` | `1.20.1` |
| Database | `psycopg[binary]` | `3.3.11` (`psycopg-binary 3.3.11`) |
| HTTP Monitoring | `httpx` | `0.29.0` |
| HTTP Monitoring | `APScheduler` | `3.11.4` |
| Templates | `Jinja2` | `3.1.6` |
| Testing | `pytest` | `9.2.0` |
| Testing | `pytest-cov` | `7.1.0` |
| Development Quality | `ruff` | `0.17.8` |

### Complete `.venv` Package List (including transitive dependencies)

- `alembic==1.20.1`
- `annotated-doc==0.0.7`
- `annotated-types==0.9.0`
- `anyio==4.16.0`
- `APScheduler==3.11.4`
- `certifi==2026.11.20`
- `click==8.5.1`
- `colorama==0.4.6`
- `coverage==7.18.1`
- `fastapi==0.170.1`
- `h11==0.16.0`
- `httpcore==1.0.9`
- `httpx==0.29.0`
- `idna==3.22`
- `iniconfig==2.3.1`
- `Jinja2==3.1.6`
- `Mako==1.4.3`
- `MarkupSafe==3.0.4`
- `opentelemetry-api==1.46.2`
- `packaging==26.4`
- `pip==26.3.1`
- `pluggy==1.7.0`
- `psycopg==3.3.11`
- `psycopg-binary==3.3.11`
- `pydantic==2.14.4`
- `pydantic_core==2.50.5`
- `pydantic-settings==2.16.4`
- `Pygments==2.21.1`
- `pytest==9.2.0`
- `pytest-cov==7.1.0`
- `python-dotenv==1.2.5`
- `ruff==0.17.8`
- `SQLAlchemy==2.1.10`
- `starlette==1.11.2`
- `typing_extensions==4.16.0`
- `typing-inspection==0.4.5`
- `tzdata==2026.6`
- `tzlocal==5.4.5`
- `uvicorn==0.58.0`

---

## 8. Virtual Environment Location

- **Path:** `C:\Python-Development\api-sentinel\.venv`
- **Direct Python Invocation (recommended while execution policy is Restricted):**
  ```powershell
  C:\Python-Development\api-sentinel\.venv\Scripts\python.exe
  ```
- **CMD Activation (no execution policy issue):**
  ```cmd
  C:\Python-Development\api-sentinel\.venv\Scripts\activate.bat
  ```
- **PowerShell Activation:** `.\.venv\Scripts\Activate.ps1` is currently blocked by Windows PowerShell's default `Restricted` execution policy (`Undefined` across scopes).

---

## 9. Database Configuration

- **Active Development Configuration (`.env`, untracked):**
  ```env
  DATABASE_URL=sqlite:///./api_sentinel.db
  ```
- **PostgreSQL Readiness:** `psycopg[binary]` (`3.3.11`, implementation `binary`) is already installed in `.venv`, and `.env.example` includes the commented `postgresql+psycopg://...` template and container variables.
- **SQLite vs. PostgreSQL Trade-offs (Temporary Fallback):**
  - SQLite requires zero setup, works from a single local file, and is great for fast initial development and unit tests.
  - Limitations compared to PostgreSQL: limited concurrent write throughput (file-level write locking), weaker type enforcement, no native JSONB indexing or full PostgreSQL SQL feature parity, and some Alembic schema-alteration differences (`batch_alter_table` often needed on SQLite).
  - Switch to PostgreSQL before production or concurrency/migration fidelity testing.

---

## 10. Verification Results

| Check | Result | Evidence |
| :--- | :--- | :--- |
| Python version (`.venv`) | PASS | `Python 3.14.6` |
| `pip` check (`.venv`) | PASS | `pip 26.3.1`; `No broken requirements found.` |
| Core package imports | PASS | `fastapi`, `uvicorn`, `pydantic`, `pydantic_settings`, `sqlalchemy`, `alembic`, `psycopg`, `httpx`, `apscheduler`, `jinja2`, `pytest`, `pytest_cov` imported cleanly |
| `ruff` CLI | PASS | `ruff 0.17.8` |
| `psycopg` binary check | PASS | `psycopg version: 3.3.11 pq: binary` |
| SQLite connectivity test | PASS | SQLAlchemy `SELECT 1` returned `1` |
| Git version & command | PASS | `git version 2.56.1.windows.2` |
| `pytest` smoke test | PASS | Temporary `test_environment.py` passed (`1 passed in 0.04s`), then removed |
| Global Python untouched | PASS | Still 24 packages; no global installs performed |

---

## 11. Failed / Blocked Installations

- **WSL2 & Docker Desktop:** **Skipped (requires administrator privileges and likely a Windows reboot).** Not attempted silently per policy.
- **`winget.exe`:** Failed to execute inside the sandboxed terminal (`ResourceUnavailable: The file cannot be accessed by the system`). If you want to install Docker Desktop via `winget`, run it from your own elevated PowerShell/Windows Terminal.
- **`.venv\Scripts\Activate.ps1`:** Blocked by the default Windows PowerShell execution policy (`PSSecurityException`). Policy was **not** changed per instructions. Use `.venv\Scripts\python.exe` directly, CMD's `activate.bat`, or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` manually if you prefer PowerShell script activation.
- **Global `pip` index access in sandbox:** First `pip install` attempt had no network inside the sandbox; re-run with approved network access succeeded cleanly.

---

## 12. Manual Actions Still Required (Optional / When Ready)

1. **Install WSL2 & Docker Desktop (for local PostgreSQL):**
   - Open an **Administrator PowerShell** window:
     ```powershell
     wsl --install
     ```
     Reboot Windows when prompted.
   - Install Docker Desktop from the official website (https://www.docker.com/products/docker-desktop/) or via `winget`:
     ```powershell
     winget install --id Docker.DockerDesktop --source winget
     ```
     Finish setup/license acceptance and reboot if prompted.
   - Once Docker Desktop is running, create `docker-compose.yml` for PostgreSQL, set a real password in `.env`, and switch `DATABASE_URL` in `.env` to `postgresql+psycopg://...`.
2. **(Optional) Configure Git Identity:**
   ```powershell
   git config --global user.name "Your Name"
   git config --global user.email "you@example.com"
   ```
3. **(Optional) Initialize Git Repository inside `api-sentinel/`:**
   ```powershell
   cd C:\Python-Development\api-sentinel
   git init
   ```
4. **(Optional) PowerShell Venv Activation:**
   - Either keep invoking `.\.venv\Scripts\python.exe` directly (recommended if keeping default policy), or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` in your own PowerShell session.
5. **Confirm whether to proceed with `docker-compose.yml` + PostgreSQL later or start building API Sentinel on SQLite first.**

---

## Files Created

- `C:\Python-Development\api-sentinel\requirements.txt` (pinned versions)
- `C:\Python-Development\api-sentinel\.env.example` (template with no real secrets)
- `C:\Python-Development\api-sentinel\.env` (untracked local dev config using SQLite fallback)
- `C:\Python-Development\api-sentinel\.gitignore`
- `C:\Python-Development\api-sentinel\ENVIRONMENT_REPORT.md`
- `C:\Python-Development\api-sentinel\.venv\` (Python 3.14.6 virtual environment)
