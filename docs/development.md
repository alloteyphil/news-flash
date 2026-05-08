# Development guide

## Prerequisites

- Python 3.11 or newer
- PostgreSQL 14+ (for running the API against a real database)
- Node.js 20+ (Phase 3, frontend)
- pnpm 10+ (workspace scripts + frontend package management)

## Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env`:

- `DATABASE_URL` — your local Postgres connection string.
- `ANTHROPIC_API_KEY` — only required from Phase 2 onwards.

Apply migrations and seed data:

```bash
alembic upgrade head
python -m backend.seed_feeds
```

Run the API:

```bash
uvicorn backend.main:app --reload
```

## Frontend setup (Phase 3)

Install workspace dependencies and run both apps:

```bash
pnpm install
pnpm dev
```

This starts:

- backend on `http://127.0.0.1:8000`
- frontend (Vite) on `http://localhost:5173`

Frontend-only commands:

```bash
pnpm --filter frontend dev
pnpm --filter frontend lint
pnpm --filter frontend build
```

## Running tests

The backend test suite uses an in-memory SQLite database, so it works
without Postgres or any AI dependencies installed.

```bash
pytest
```

Tests live under [`backend/tests/`](../backend/tests). Cover at minimum:

- Topic and feed CRUD happy paths plus 404/409 cases.
- RSS parsing of HTML-laden summaries.
- Article persistence deduplication.

## Conventions

### Python

- Follow PEP 8.
- Type hints on every function signature.
- Docstrings on every public function and class.
- Use the `logging` module — never leave `print` in committed code.
- Keep route handlers thin: they translate HTTP <-> service calls and
  do nothing else. Persistence logic belongs in `crud.py`.
- Errors raised from services use named exceptions
  (`NotFoundError`, `ConflictError`). Routers translate these to HTTP
  responses with a `detail` field.

### Migrations

- Schema changes always go through Alembic.
- Create a new revision with `alembic revision -m "describe change"`,
  edit the generated file, then `alembic upgrade head`.
- Migrations must round-trip: `downgrade` should reverse `upgrade`.

### Tests

- Test through the public API, not internal helpers, when feasible.
- Use the `client` fixture for HTTP-level tests and the `db_session`
  fixture for service-level tests.
- One assertion theme per test — keep them small and named for the
  behaviour they describe.

## Tooling

- `ruff` / `black` are not yet wired up; if added, configure them via
  `pyproject.toml`.
- VS Code / Cursor users: select the `.venv` interpreter so imports
  resolve correctly.
- Frontend uses pnpm workspace scripts from repo root (`pnpm dev`,
  `pnpm --filter frontend ...`).
