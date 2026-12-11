# Mini Task/Ticket Tracker

A small full-stack ticket tracker built for Module 1, Class 5:

- **FastAPI** backend (`app/main.py`) with a REST API
- **SQLite** storage (`app/db.py`) using parameterized `?` queries
- **Pydantic** validation (`app/schemas.py`)
- **Streamlit** UI (`ui/streamlit_app.py`) that talks to the API over HTTP
- **pytest** tests (`tests/test_tickets.py`) that use a temporary database

## Project Structure

```
app/
  __init__.py        # makes `app` a Python package
  schemas.py         # Pydantic models: what the API accepts and returns
  db.py              # all SQL lives here
  main.py            # FastAPI routes
ui/
  streamlit_app.py   # browser UI
tests/
  test_tickets.py    # pytest suite
```

## Setup

Requires Python 3.11+.

```bash
python -m venv .venv
```

Activate the virtual environment:

- Windows PowerShell: `.venv\Scripts\Activate.ps1`
- Windows Git Bash: `source .venv/Scripts/activate`
- macOS/Linux: `source .venv/bin/activate`

Then install dependencies and create your `.env`:

```bash
pip install -r requirements.txt
cp .env.example .env        # PowerShell: Copy-Item .env.example .env
```

`.env` holds `DB_PATH` (the SQLite file) and `API_URL` (where the UI finds the API).

## Run the App (two terminals, activate `.venv` in both)

Terminal 1, the API:

```bash
uvicorn app.main:app --reload
```

Swagger docs: http://127.0.0.1:8000/docs

Terminal 2, the UI:

```bash
streamlit run ui/streamlit_app.py
```

Browser UI: http://localhost:8501

## Run Tests

```bash
pytest -v
```

Every test gets its own temporary SQLite file through pytest's `tmp_path` fixture, so tests never touch your real `tickets.db`.

## API Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Returns `{"status": "ok"}` |
| GET | `/tickets` | Lists tickets, newest first. Optional filters: `?status=open&priority=high` |
| POST | `/tickets` | Creates a ticket, returns `201` |
| PATCH | `/tickets/{ticket_id}` | Updates `status` and/or `priority`, returns `404` if the ID does not exist |
| DELETE | `/tickets/{ticket_id}` | Deletes a ticket, returns `204`, or `404` if the ID does not exist |

Allowed values:

- `priority`: `low`, `medium`, `high`
- `status`: `open`, `in_progress`, `done`

Requests with an empty title or an invalid priority/status are rejected with `422`.

## Stretch Goals Completed

- Filter `GET /tickets` by `status` and `priority`, with filter dropdowns in Streamlit
- Formatted `created_at` timestamps in the UI
- `DELETE /tickets/{ticket_id}` with tests, plus a Delete button in Streamlit
