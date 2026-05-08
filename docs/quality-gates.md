# Quality gates

A log of the skill-driven reviews that gate phase completions. Each
phase records which skills were applied, what they found, and what was
done in response.

## Phase 1 — Backend foundation

Date: 2026-05-08.

### Skills applied

- `improve-codebase-architecture` — depth/seam review of the backend.
- `tdd` (mindset, not strict red-green) — confirmed tests cover the
  behaviour the API contract promises.
- `diagnose` (light) — used during local test runs when the engine
  was eagerly initialised; produced ADR-0001.

### Architecture review (deepening pass)

Modules walked: [`backend/main.py`](../backend/main.py),
[`backend/routers/*`](../backend/routers),
[`backend/crud.py`](../backend/crud.py),
[`backend/scraper.py`](../backend/scraper.py),
[`backend/database.py`](../backend/database.py),
[`backend/models.py`](../backend/models.py),
[`backend/schemas.py`](../backend/schemas.py).

Findings:

1. **Routers are appropriately shallow as adapters; `crud` is the deep
   module.** The seam is `crud.NotFoundError` / `crud.ConflictError`.
   Deletion test: removing `crud` would force every router to repeat
   query construction and error translation across N callers.
   Recorded as [ADR-0002](adr/0002-thin-routers-deep-services.md).

2. **`scraper` is a small but real seam.** `fetch_feed_bytes`,
   `parse_feed_bytes`, and `persist_entries` are independently
   testable. `scrape_feed` orchestrates them. The interface (single
   call, returns `(ingested, skipped)`) is much smaller than the
   implementation — this is depth.

3. **`database.py` engine creation needed deepening.** Eager engine
   construction leaked the production driver requirement into tests.
   Resolved by lazy initialisation; recorded as
   [ADR-0001](adr/0001-lazy-database-engine.md).

4. **`models.py` already declares Phase 2 tables.** This is a
   deliberate choice: keeping the migration history monotonic costs a
   few unused tables in Phase 1 but avoids an awkward "rename
   migration zero" later.

No deepening opportunities deferred — Phase 1 surface area is small
enough that the current shape is appropriate.

### Test coverage

Acceptance checks from the project plan:

- [x] FastAPI app starts successfully (verified via `python -c
      "from backend.main import app"`).
- [x] DB tables created via Alembic migration (`alembic upgrade head`
      against the in-test SQLite engine, plus the SQL emitted by the
      generated migration).
- [x] CRUD endpoints pass tests (`backend/tests/test_topics_api.py`,
      `backend/tests/test_feeds_api.py`).
- [x] Scraper ingests feeds and stores articles (`test_scraper.py`
      covers parse + persist deduplication).
- [x] Documentation exists for setup, architecture, and API.

Test run: `pytest` -> `10 passed`.

### Outstanding items

- No live Postgres run on CI yet — covered by SQLite tests in Phase 1
  and revisited in Phase 4 deploy work.
- No frontend yet — Phase 3 will introduce a separate set of
  quality-gate skills (`frontend-design`,
  `vercel-react-best-practices`, `web-design-guidelines`).

### Verdict

Phase 1 is **merge-ready**. Proceed to Phase 2 when explicitly
authorised.

## Phase 2 — Foundations (embedding, clustering, digest API)

Date: 2026-05-08.

### Scope delivered

- Added embedding + greedy clustering foundation in
  [`backend/embeddings.py`](../backend/embeddings.py).
- Added summariser abstraction with `mock` / `anthropic` providers in
  [`backend/summariser.py`](../backend/summariser.py).
- Added digest orchestration + persistence in
  [`backend/digest_service.py`](../backend/digest_service.py).
- Added digest endpoints:
  - `POST /api/digest/generate`
  - `GET /api/digest/latest`
  via [`backend/routers/digest.py`](../backend/routers/digest.py).

### Test coverage

- Clustering behavior and determinism:
  [`backend/tests/test_embeddings.py`](../backend/tests/test_embeddings.py)
- Summariser mode/validation behavior:
  [`backend/tests/test_summariser.py`](../backend/tests/test_summariser.py)
- Digest API happy path and empty path:
  [`backend/tests/test_digest_api.py`](../backend/tests/test_digest_api.py)

### Notes

- Default summariser mode is `mock` for safe local development.
- Anthropic mode is available behind configuration and fails fast when
  `ANTHROPIC_API_KEY` is missing.

## Phase 4 — Operations hardening

Date: 2026-05-08.

### Scope delivered

- Added in-process APScheduler integration:
  [`backend/scheduler.py`](../backend/scheduler.py).
- Wired scheduler startup/shutdown through FastAPI lifespan:
  [`backend/main.py`](../backend/main.py).
- Added digest history API:
  `GET /api/digest/history` via
  [`backend/routers/digest.py`](../backend/routers/digest.py) and
  [`backend/digest_service.py`](../backend/digest_service.py).
- Added scheduler runtime settings in
  [`backend/config.py`](../backend/config.py) and [`.env.example`](../.env.example).

### Test coverage

- Digest history pagination and edge cases:
  [`backend/tests/test_digest_api.py`](../backend/tests/test_digest_api.py).
- Scheduler startup controls and scheduled run behavior:
  [`backend/tests/test_scheduler.py`](../backend/tests/test_scheduler.py).

### Acceptance checks

- [x] Scheduler can be disabled/enabled via configuration.
- [x] Scheduler registers exactly one daily digest job per process.
- [x] Digest history endpoint returns paginated results (`limit`, `offset`, `total`).
- [x] Existing digest generation/latest endpoints remain functional.
