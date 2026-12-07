# Todo List API

Starter project for the [roadmap.sh Todo List API](https://roadmap.sh/projects/todo-list-api).
Application routes, business logic, and data models are intentionally not implemented.

## Setup

This project uses `uv` and SQLite. The default database URL is
`sqlite:///./todo_list.db`; set `DATABASE_URL` to override it.

```powershell
uv sync
uv run pytest
```

The `app/main.py` file only creates an empty FastAPI application. The test suite
is intentionally expected to fail until the API endpoints are implemented.

## Test contract

The tests cover registration and login, authenticated todo CRUD and ownership,
input validation, and pagination. Bonus tests use these API conventions:

- `GET /todos?completed=true|false&search=<text>` filters a user's todos.
- `GET /todos?sort_by=title&order=asc|desc` sorts the filtered results.
- The sixth failed login within one minute is rate-limited with `429` after the
  first five attempts return `401`.
- Registration and login return `token` and `refresh_token`; `POST /refresh`
  accepts `{"refresh_token": "..."}` and returns a rotated pair under the same
  keys.

`tests/` contains the executable API contract. `app/database.py` configures the
SQLite SQLAlchemy engine and session factory without defining models or creating
tables.
