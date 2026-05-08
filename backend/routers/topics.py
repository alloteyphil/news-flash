"""Topic CRUD endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from backend import crud
from backend.database import get_db
from backend.schemas import TopicCreate, TopicRead

router = APIRouter(prefix="/api/topics", tags=["topics"])


@router.get("", response_model=list[TopicRead])
def list_topics(db: Session = Depends(get_db)) -> list[TopicRead]:
    """Return every topic ordered by name."""
    return [TopicRead.model_validate(topic) for topic in crud.list_topics(db)]


@router.post("", response_model=TopicRead, status_code=status.HTTP_201_CREATED)
def create_topic(payload: TopicCreate, db: Session = Depends(get_db)) -> TopicRead:
    """Create a new topic."""
    try:
        topic = crud.create_topic(db, name=payload.name)
    except crud.ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return TopicRead.model_validate(topic)


@router.delete(
    "/{topic_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def delete_topic(topic_id: int, db: Session = Depends(get_db)) -> Response:
    """Delete a topic and cascade delete feeds + articles."""
    try:
        crud.delete_topic(db, topic_id)
    except crud.NotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
