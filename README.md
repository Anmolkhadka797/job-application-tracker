# Job Application Tracker

[![CI](https://github.com/Anmolkhadka797/job-application-tracker/actions/workflows/ci.yml/badge.svg)](https://github.com/Anmolkhadka797/job-application-tracker/actions/workflows/ci.yml)

A small full-stack web app for tracking job applications from wishlist to offer. It has a Flask REST API backed by SQLite, a responsive single-page interface, and an automated test suite that runs in CI.

## Features

- Add, edit, and delete applications (company, role, status, link, notes, applied date)
- Seven pipeline statuses: wishlist, applied, phone screen, interview, offer, rejected, withdrawn
- Search by company or role, filter by status, and sort by date or company
- Stats dashboard with totals, interviews, offers, and an overall response rate
- Input validation with clear error messages on every write endpoint
- Light and dark theme that follows the system setting

## Tech stack

Python 3 · Flask · SQLite (`sqlite3`) · vanilla JavaScript · pytest · GitHub Actions

## Run it locally

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

Open <http://127.0.0.1:5000>. The database file (`tracker.db`) is created automatically on first run.

## Try a sample workflow

1. Add a fictional company and role with the status **Applied**.
2. Use the status filter to find the application and update it to **Interview**.
3. Review the dashboard totals, then try searching by the company name.

This is a local, single-user application. It does not provide authentication, authorization, or a production deployment configuration. Keep the SQLite database private; it is excluded from Git.

## Run the tests

```bash
pytest -q
```

The suite uses a temporary database per test and covers creation, validation, filtering, sorting, partial updates, deletion, and the stats calculation.

## API

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/applications` | List applications. Optional `status`, `q` (search), `sort` (`newest`, `oldest`, `company`) |
| POST | `/api/applications` | Create one. `company` and `role` are required |
| GET | `/api/applications/<id>` | Fetch one |
| PATCH/PUT | `/api/applications/<id>` | Update any subset of fields |
| DELETE | `/api/applications/<id>` | Delete one |
| GET | `/api/stats` | Counts by status and response rate |

Example:

```bash
curl -X POST http://127.0.0.1:5000/api/applications \
  -H "Content-Type: application/json" \
  -d '{"company": "Acme", "role": "Junior Developer", "status": "applied"}'
```

Validation errors return HTTP 422 with a `details` object naming each invalid field.

## Project structure

```text
app/
  __init__.py      application factory
  db.py            SQLite connection and schema
  routes.py        REST endpoints and stats
  validation.py    input validation
  static/          HTML, CSS, and JavaScript front end
tests/test_api.py  pytest suite
run.py             local entry point
```

## Design notes

- The app uses an application factory so tests can run against an isolated database.
- All SQL uses bound parameters, and the only interpolated fragments (sort order, updated columns) come from fixed allow-lists.
- The front end builds the DOM with `textContent`, so user-entered text is never inserted as HTML.

## Possible next steps

- User accounts, so each person has a private list
- Follow-up reminders and a calendar view
- CSV export and import
