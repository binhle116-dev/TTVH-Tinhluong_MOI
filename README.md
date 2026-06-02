# New project (webapp)

## Prerequisites (Windows)
- Python 3.11+ (tested with 3.14)
- `sqlcmd` available on PATH, or set `SQLCMD_PATH` in `.env`
- Network access to your SQL Server (VPN/firewall) and valid SQL credentials

## Setup
1. Clone the repo.
2. Create venv and install deps:
   - `python -m venv .venv`
   - `.\.venv\Scripts\python -m pip install -U pip`
   - `.\.venv\Scripts\python -m pip install -r requirements.txt`
3. Create `.env` from `.env.example` and fill `SQL_SERVER`, `SQL_USERNAME`, `SQL_PASSWORD`.
4. Create `webapp\config.json` from `webapp\config.example.json` and set webapp login users.

## Run
- PowerShell:
  - `.\start_webapp_lan.ps1`
- Or directly:
  - `.\.venv\Scripts\python -m uvicorn webapp.main:app --host 0.0.0.0 --port 8501`

Then open `http://localhost:8501/`.

## KHL quality dashboard
- Set env var `KHL_FILE_PATH` to point to the Excel file (sheet `Chi tiet`).
- Open `http://localhost:8501/khl` and login with the same webapp credentials.

## Notes
- Do not commit `.env` or `webapp\config.json` (they contain secrets).
- If `sqlcmd` is not found, install "Microsoft Command Line Utilities for SQL Server" or set `SQLCMD_PATH` to the full `SQLCMD.EXE` path.
