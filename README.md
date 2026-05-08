# News Flash

A personal AI-powered news digest. RSS feeds are scraped on a schedule,
articles are converted to vector embeddings, similar items are clustered,
and each cluster is summarised by an LLM into a headline plus three bullet
points. The result is a focused daily digest you can read in a couple of
minutes.

This is a learning project for AI engineering: embeddings, cosine
similarity, prompt chaining, structured outputs, and scheduled pipelines.
Code in the AI modules is commented heavily so you can understand *why*,
not just *what*.

## Status

| Phase | Scope | State |
|-------|-------|-------|
| 1 | Backend foundation, CRUD, scraper | In progress (this commit) |
| 2 | Embeddings, clustering, summariser, digest API | In progress |
| 3 | React + TanStack frontend | In progress |
| 4 | Scheduler, history, deploy | Planned |

## Quickstart

```bash
git clone <repo>
cd news-flash

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# edit .env to point DATABASE_URL at a local Postgres instance

alembic upgrade head
python -m backend.seed_feeds
uvicorn backend.main:app --reload
```

Frontend + full-stack dev (pnpm):

```bash
pnpm install
pnpm dev
```

Visit:

- `http://localhost:8000/docs` for the auto-generated OpenAPI UI.
- `http://localhost:8000/api/health` for a liveness probe.
- `http://localhost:5173` for the frontend dashboard.

Run the test suite (uses an in-memory SQLite — no Postgres required):

```bash
pytest
```

## Documentation

- [Domain glossary](CONTEXT.md) — vocabulary used across code and docs.
- [Architecture](docs/architecture.md) — system overview and data flow.
- [API reference](docs/api.md) — endpoint contracts with examples.
- [Development guide](docs/development.md) — local setup, conventions, testing.
- [AI pipeline](docs/ai-pipeline.md) — embeddings, clustering, summarisation (Phase 2+).
- [Prompting](docs/prompting.md) — structured-output prompt design notes (Phase 2+).
- [Frontend](docs/frontend.md) — routes, data flow, query patterns (Phase 3+).
- [Deploy](docs/deploy.md) — production deployment guide (Phase 4+).
- [Runbook](docs/runbook.md) — operations and incident playbook (Phase 4+).
- [Quality gates](docs/quality-gates.md) — skill-driven review log per phase.
- [ADRs](docs/adr) — architectural decision records.

## Tech stack

**Backend** — Python 3.11+, FastAPI, SQLAlchemy 2.0, PostgreSQL, Alembic,
`feedparser`, `httpx`, `BeautifulSoup4`, Anthropic Python SDK,
`sentence-transformers`, `scikit-learn`, APScheduler.

**Frontend** — React 19 (Vite), TanStack Router, TanStack Query,
TypeScript strict mode, hand-written CSS for an editorial visual identity.
