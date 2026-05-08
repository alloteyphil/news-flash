"""Feed CRUD endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from backend import crud
from backend.database import get_db
from backend.schemas import FeedCreate, FeedRead

router = APIRouter(prefix="/api/feeds", tags=["feeds"])


@router.get("", response_model=list[FeedRead])
def list_feeds(
    topic_id: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
) -> list[FeedRead]:
    """List feeds, optionally filtered by topic."""
    return [FeedRead.model_validate(feed) for feed in crud.list_feeds(db, topic_id)]


@router.post("", response_model=FeedRead, status_code=status.HTTP_201_CREATED)
def create_feed(payload: FeedCreate, db: Session = Depends(get_db)) -> FeedRead:
    """Add a feed under a topic."""
    try:
        feed = crud.create_feed(
            db,
            topic_id=payload.topic_id,
            url=str(payload.url),
            title=payload.title,
        )
    except crud.NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except crud.ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return FeedRead.model_validate(feed)


@router.delete(
    "/{feed_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def delete_feed(feed_id: int, db: Session = Depends(get_db)) -> Response:
    """Delete a feed and its articles."""
    try:
        crud.delete_feed(db, feed_id)
    except crud.NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
