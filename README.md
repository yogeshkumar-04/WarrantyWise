# WarrantyWise
Smart warranty and product service management (FastAPI, SQLite, HTML/CSS/JS, Chart.js, ReportLab).

## Run in VS Code (Python 3.9 or newer)
Open this folder, then Terminal > New Terminal.

Windows (PowerShell):

    python -m venv .venv
    .\.venv\Scripts\python -m pip install -r requirements.txt
    .\.venv\Scripts\python -m uvicorn backend.main:app --reload

macOS / Linux:

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python -m uvicorn backend.main:app --reload

Open http://127.0.0.1:8000 and create an account. Stop with Ctrl+C.

## Tests
    .\.venv\Scripts\python -m pytest          (Windows)
    .venv/bin/python -m pytest                (macOS / Linux)

## Database
Created automatically at `database/warrantywise.db` on first run. Delete that file and
the contents of `uploads/` to start again. API documentation: http://127.0.0.1:8000/docs
