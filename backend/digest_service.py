"""Digest generation orchestration for Phase 2."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from backend.config import Settings, settings
from backend.embeddings import ArticleCluster, ArticleEmbedder, greedy_cluster
from backend.models import Article, Digest, DigestItem
from backend.summariser import BaseSummariser, build_summariser


@dataclass(frozen=True)
class DigestGenerationResult:
    """Runtime stats and persisted digest for one generation attempt."""

    digest: Digest | None
    articles_considered: int
    clusters_total: int
    clusters_summarised: int
    summariser_mode: str


def generate_digest(
    db: Session,
    app_settings: Settings = settings,
) -> DigestGenerationResult:
    """Generate and persist one digest from recent articles."""
    articles = _list_candidate_articles(db, limit=app_settings.digest_article_limit)
    if not articles:
        return DigestGenerationResult(
            digest=None,
            articles_considered=0,
            clusters_total=0,
            clusters_summarised=0,
            summariser_mode=app_settings.summariser_mode,
        )

    embedder = ArticleEmbedder(model_name=app_settings.embedding_model_name)
    members = embedder.embed_articles(articles)
    clusters = greedy_cluster(
        members,
        similarity_threshold=app_settings.clustering_similarity_threshold,
    )
    eligible_clusters = [
        cluster for cluster in clusters if cluster.size >= app_settings.digest_min_cluster_size
    ]
    summariser = _build_summariser(app_settings)

    digest = Digest(article_count=len(articles))
    db.add(digest)
    db.flush()

    clusters_summarised = 0
    for cluster in eligible_clusters:
        summary = summariser.summarise_cluster(cluster)
        digest_item = DigestItem(
            digest_id=digest.id,
            topic_id=_cluster_topic_id(cluster),
            headline=summary.headline,
            bullets=json.dumps(summary.bullets),
            cluster_size=cluster.size,
        )
        db.add(digest_item)
        clusters_summarised += 1

    db.commit()
    db.refresh(digest)
    return DigestGenerationResult(
        digest=digest,
        articles_considered=len(articles),
        clusters_total=len(clusters),
        clusters_summarised=clusters_summarised,
        summariser_mode=app_settings.summariser_mode,
    )


def get_latest_digest(db: Session) -> Digest | None:
    """Return the latest digest by generation timestamp."""
    stmt = (
        select(Digest)
        .options(joinedload(Digest.items))
        .order_by(Digest.generated_at.desc(), Digest.id.desc())
        .limit(1)
    )
    return db.scalars(stmt).first()


def get_digest_history(
    db: Session,
    *,
    limit: int,
    offset: int,
) -> tuple[list[Digest], int]:
    """Return paginated digest history and total row count."""
    total_stmt = select(func.count(Digest.id))
    total = int(db.scalar(total_stmt) or 0)
    history_stmt = (
        select(Digest)
        .options(joinedload(Digest.items))
        .order_by(Digest.generated_at.desc(), Digest.id.desc())
        .offset(offset)
        .limit(limit)
    )
    digests = db.scalars(history_stmt).unique().all()
    return digests, total


def parse_bullets(raw_bullets: str) -> list[str]:
    """Parse stored bullet JSON with a conservative fallback."""
    try:
        value = json.loads(raw_bullets)
        if isinstance(value, list) and all(isinstance(item, str) for item in value):
            return value
    except json.JSONDecodeError:
        pass
    return [line.strip() for line in raw_bullets.splitlines() if line.strip()]


def _list_candidate_articles(db: Session, limit: int) -> list[Article]:
    stmt = (
        select(Article)
        .options(joinedload(Article.feed))
        .order_by(Article.published_at.desc().nullslast(), Article.fetched_at.desc())
        .limit(limit)
    )
    return db.scalars(stmt).all()


def _build_summariser(app_settings: Settings) -> BaseSummariser:
    return build_summariser(
        mode=app_settings.summariser_mode,
        anthropic_api_key=app_settings.anthropic_api_key,
        anthropic_model=app_settings.anthropic_model,
    )


def _cluster_topic_id(cluster: ArticleCluster) -> int | None:
    topic_ids = [
        member.article.feed.topic_id
        for member in cluster.members
        if member.article.feed is not None
    ]
    if not topic_ids:
        return None
    return Counter(topic_ids).most_common(1)[0][0]
