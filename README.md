# Travel Agency Analytics API

Backend service for storing travel booking transactions. This stage covers transaction management and CSV import.

## Tech stack

Python, FastAPI, SQLAlchemy ORM, Pydantic, SQLite, JWT, bcrypt, pytest

## Setup (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API docs: http://127.0.0.1:8000/docs

## Authentication

1. Register with `POST /api/v1/auth/register` (password: at least 8 characters).
2. Click **Authorize** in the docs and enter your username and password.

All transaction endpoints require login. Tokens expire after 60 minutes.

Set the `SECRET_KEY` environment variable on a server.

## Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/v1/auth/register | Register a user |
| POST | /api/v1/auth/login | Get a token |
| POST | /api/v1/transactions | Create a transaction |
| GET | /api/v1/transactions | List and filter |
| GET | /api/v1/transactions/{id} | Get one |
| PUT | /api/v1/transactions/{id} | Update |
| POST | /api/v1/transactions/import | Import from CSV |

## CSV import

Use `sample.csv` as a template. Valid rows are saved. Invalid and duplicate rows are skipped and reported with row numbers.

## Tests

```powershell
python -m pytest
```
