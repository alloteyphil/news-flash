# ADR-0001: Lazy database engine initialisation

## Status

Accepted (Phase 1).

## Context

`backend/database.py` originally created the SQLAlchemy engine at import
time. Importing the package — including in tests — therefore required
the production database driver (`psycopg2`) to be installed and the
configured `DATABASE_URL` to be reachable. This made the test suite
hostile to portability: any test runner had to install Postgres
dependencies even when the test itself used SQLite.

## Decision

Initialise the engine lazily via `get_engine()` and the session factory
via `get_session_factory()`. The first call to `SessionLocal()` (or to
`get_db()` as a FastAPI dependency) materialises the engine; until then
the module is import-safe with no driver dependencies.

## Consequences

- Tests can run on an in-memory SQLite engine without `psycopg2`
  installed.
- Migrations and the production app behave exactly as before; the
  engine is created on the first session request.
- The cost is a small amount of indirection in `database.py`. The
  shared engine remains a true singleton.

## Alternatives considered

- **Always require Postgres in tests.** Simple but slow and brittle;
  rejected because Phase 1 should be runnable on a fresh laptop with
  no Postgres install.
- **Use SQLite in production.** Removes the problem but loses
  Postgres-specific features (JSON, full-text, pgvector later). Not
  acceptable.
