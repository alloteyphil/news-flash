"""Article read endpoints + manual scrape trigger.

Article ingestion runs through :mod:`backend.scraper`. Phase 1 exposes a
manual ``POST /api/articles/scrape`` endpoint for development; Phase 4
adds a scheduler that calls the same code path.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend import crud
from backend.database import get_db
from backend.schemas import ArticleRead, ScrapeResult
from backend.scraper import scrape_all_feeds

router = APIRouter(prefix="/api/articles", tags=["articles"])


@router.get("", response_model=list[ArticleRead])
def list_articles(
    feed_id: int | None = Query(default=None, ge=1),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[ArticleRead]:
    """List articles, optionally filtered by feed."""
    return [
        ArticleRead.model_validate(article)
        for article in crud.list_articles(db, feed_id=feed_id, limit=limit)
    ]


@router.post("/scrape", response_model=ScrapeResult)
def trigger_scrape(db: Session = Depends(get_db)) -> ScrapeResult:
    """Manually trigger ingestion across all configured feeds."""
    return scrape_all_feeds(db)
