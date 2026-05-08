"""FastAPI application entrypoint for News Flash.

Run locally with::

    uvicorn backend.main:app --reload

Phase 1 wires topic, feed, and article endpoints. Phase 2 will attach
the digest router; Phase 4 will start the APScheduler instance during
the lifespan hook.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import settings
from backend.routers import articles, digest, feeds, topics
from backend.scheduler import start_scheduler, stop_scheduler

logging.basicConfig(
    level=settings.log_level.upper(),
    format="%(asctime)s %(levelname)s %(name)s :: %(message)s",
)
logger = logging.getLogger("news_flash")


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Startup/shutdown hook. Logs lifecycle events for now."""
    logger.info("News Flash backend starting up")
    start_scheduler()
    yield
    stop_scheduler()
    logger.info("News Flash backend shutting down")


app = FastAPI(
    title="News Flash API",
    description="Personal AI-powered news digest backend.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", tags=["health"])
def health() -> dict[str, str]:
    """Lightweight liveness probe."""
    return {"status": "ok"}


app.include_router(topics.router)
app.include_router(feeds.router)
app.include_router(articles.router)
app.include_router(digest.router)
