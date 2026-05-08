"""Tests for embedding clustering helpers."""

from __future__ import annotations

from datetime import datetime, timezone

import numpy as np

from backend.embeddings import ArticleCluster, ClusterMember, greedy_cluster
from backend.models import Article


def _member(article_id: int, vector: list[float]) -> ClusterMember:
    article = Article(
        id=article_id,
        feed_id=1,
        url=f"https://example.com/{article_id}",
        title=f"Article {article_id}",
        summary="Summary",
        fetched_at=datetime.now(timezone.utc),
    )
    return ClusterMember(
        article=article,
        text=article.title,
        vector=np.asarray(vector, dtype=np.float32),
    )


def test_greedy_cluster_groups_similar_members() -> None:
    members = [
        _member(1, [1.0, 0.0, 0.0]),
        _member(2, [0.99, 0.01, 0.0]),
        _member(3, [0.0, 1.0, 0.0]),
    ]
    clusters = greedy_cluster(members, similarity_threshold=0.8)
    sizes = sorted(cluster.size for cluster in clusters)
    assert sizes == [1, 2]


def test_greedy_cluster_is_deterministic() -> None:
    members = [
        _member(1, [1.0, 0.0]),
        _member(2, [1.0, 0.0]),
        _member(3, [0.0, 1.0]),
    ]
    first = greedy_cluster(members, similarity_threshold=0.9)
    second = greedy_cluster(members, similarity_threshold=0.9)
    assert [[m.article.id for m in c.members] for c in first] == [
        [m.article.id for m in c.members] for c in second
    ]


def test_cluster_updates_centroid_when_member_added() -> None:
    one = _member(1, [1.0, 0.0, 0.0])
    two = _member(2, [0.0, 1.0, 0.0])
    cluster = ArticleCluster(members=[one], centroid=one.vector.copy())
    cluster.add(two)
    assert cluster.size == 2
    assert np.isclose(np.linalg.norm(cluster.centroid), 1.0)
