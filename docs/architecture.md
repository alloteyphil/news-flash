# Architecture

News Flash is a small, opinionated pipeline: scrape -> embed -> cluster ->
summarise -> serve. Each step is a small module with a clear interface,
which keeps the system easy to learn and easy to test.

## Pipeline overview

```mermaid
flowchart LR
  rssFeeds[RSSFeeds] --> scraper[ScraperPipeline]
  scraper --> articleStore[PostgresArticles]
  articleStore --> embedder[EmbeddingStep]
  embedder --> clusterer[ClusteringStep]
  clusterer --> summariser[ClaudeSummariser]
  summariser --> digestStore[PostgresDigests]
  digestStore --> api[FastAPIEndpoints]
  api --> ui[ReactDashboard]
  scheduler[APScheduler] --> scraper
```

## Backend module layout

| Module | Responsibility |
|--------|----------------|
| [`backend/config.py`](../backend/config.py) | Typed settings via `pydantic-settings`. |
| [`backend/database.py`](../backend/database.py) | Lazy SQLAlchemy engine + `get_db` dependency. |
| [`backend/models.py`](../backend/models.py) | ORM models: `Topic`, `Feed`, `Article`, `Digest`, `DigestItem`. |
| [`backend/schemas.py`](../backend/schemas.py) | Pydantic request/response shapes. |
| [`backend/crud.py`](../backend/crud.py) | Database access functions; raises `NotFoundError` / `ConflictError`. |
| [`backend/scraper.py`](../backend/scraper.py) | RSS fetch -> parse -> persist pipeline. |
| [`backend/seed_feeds.py`](../backend/seed_feeds.py) | Idempotent local seed data. |
| [`backend/routers/`](../backend/routers) | Thin FastAPI route handlers. |
| [`backend/main.py`](../backend/main.py) | App entrypoint, CORS, router wiring, lifespan. |
| [`backend/embeddings.py`](../backend/embeddings.py) | Phase 2 — vector embeddings + greedy clustering. |
| [`backend/summariser.py`](../backend/summariser.py) | Phase 2 — mock/Anthropic structured-output summariser. |
| [`backend/scheduler.py`](../backend/scheduler.py) | Phase 4 — APScheduler daily job. |

## Why this shape

- **Thin handlers, deep services.** Each router file maps URLs to a
  single call into `crud` or `scraper`. The interesting logic lives in
  service modules, which keeps tests focused on behaviour rather than
  HTTP plumbing.
- **Lazy database engine.** `database.py` defers engine creation until
  first use so importing the package does not require the production
  driver. This makes the test suite portable and fast.
- **Errors as exceptions, not magic strings.** `crud` raises
  `NotFoundError` / `ConflictError`; routers translate these into HTTP
  status codes. The persistence layer never imports FastAPI.
- **Migrations from day one.** Even tiny schema changes go through
  Alembic so production migrations are predictable.

## Schema

```mermaid
erDiagram
  TOPIC ||--o{ FEED : has
  FEED ||--o{ ARTICLE : produces
  DIGEST ||--o{ DIGESTITEM : contains
  TOPIC ||--o{ DIGESTITEM : "may tag"

  TOPIC {
    int id PK
    string name UK
    datetime created_at
  }
  FEED {
    int id PK
    int topic_id FK
    string url
    string title
    datetime created_at
    datetime last_fetched_at
  }
  ARTICLE {
    int id PK
    int feed_id FK
    string url UK
    string title
    text summary
    text content
    string author
    datetime published_at
    datetime fetched_at
  }
  DIGEST {
    int id PK
    datetime generated_at
    int article_count
  }
  DIGESTITEM {
    int id PK
    int digest_id FK
    int topic_id FK
    string headline
    text bullets
    int cluster_size
  }
```

## Phase boundaries

The codebase is built phase-by-phase. Each phase has explicit acceptance
checks documented in the project plan. Phase 1 — covered by this
document and the API reference — produces a working backend with topics,
feeds, articles, and a manual scrape endpoint. Phase 2 turns articles
into a digest. Phase 3 puts a frontend in front of it. Phase 4 hardens
operations.
