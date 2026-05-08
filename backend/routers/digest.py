"""Digest generation and retrieval endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.digest_service import (
    generate_digest,
    get_digest_history,
    get_latest_digest,
    parse_bullets,
)
from backend.models import Digest
from backend.schemas import (
    DigestGenerateResponse,
    DigestHistoryResponse,
    DigestItemRead,
    DigestRead,
)

router = APIRouter(prefix="/api/digest", tags=["digest"])


@router.post("/generate", response_model=DigestGenerateResponse)
def trigger_digest_generation(db: Session = Depends(get_db)) -> DigestGenerateResponse:
    """Generate and persist a digest from recent articles."""
    try:
        result = generate_digest(db)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return DigestGenerateResponse(
        digest=_digest_to_read(result.digest) if result.digest is not None else None,
        articles_considered=result.articles_considered,
        clusters_total=result.clusters_total,
        clusters_summarised=result.clusters_summarised,
        summariser_mode=result.summariser_mode,
    )


@router.get("/latest", response_model=DigestRead)
def latest_digest(db: Session = Depends(get_db)) -> DigestRead:
    """Return the most recently generated digest."""
    digest = get_latest_digest(db)
    if digest is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No digest found")
    return _digest_to_read(digest)


@router.get("/history", response_model=DigestHistoryResponse)
def digest_history(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> DigestHistoryResponse:
    """Return paginated digest history, newest first."""
    digests, total = get_digest_history(db, limit=limit, offset=offset)
    return DigestHistoryResponse(
        items=[_digest_to_read(digest) for digest in digests],
        total=total,
        limit=limit,
        offset=offset,
    )


def _digest_to_read(digest: Digest) -> DigestRead:
    items = [
        DigestItemRead(
            id=item.id,
            topic_id=item.topic_id,
            headline=item.headline,
            bullets=parse_bullets(item.bullets),
            cluster_size=item.cluster_size,
        )
        for item in sorted(digest.items, key=lambda digest_item: digest_item.id)
    ]
    return DigestRead(
        id=digest.id,
        generated_at=digest.generated_at,
        article_count=digest.article_count,
        items=items,
    )
