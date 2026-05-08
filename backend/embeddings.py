"""Embedding and clustering utilities for digest generation.

Phase 2 uses a lightweight semantic pipeline:

1. Convert each article into one text payload.
2. Embed payloads with ``sentence-transformers``.
3. L2-normalize vectors so cosine similarity reduces to dot product.
4. Greedily assign each article to the best matching centroid cluster.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, Sequence

import numpy as np
from numpy.typing import NDArray

from backend.models import Article

Vector = NDArray[np.float32]

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer


def article_text(article: Article) -> str:
    """Build the semantic text payload used for embeddings."""
    summary_or_content = article.summary or article.content or ""
    if summary_or_content:
        return f"{article.title}\n\n{summary_or_content}"
    return article.title


def normalize_rows(vectors: NDArray[np.float32]) -> NDArray[np.float32]:
    """Return row-normalized vectors (unit length), preserving row count."""
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms = np.clip(norms, a_min=1e-12, a_max=None)
    return vectors / norms


@dataclass(frozen=True)
class ClusterMember:
    """Article plus its prepared text and normalized embedding vector."""

    article: Article
    text: str
    vector: Vector


@dataclass
class ArticleCluster:
    """Mutable cluster state used by greedy centroid assignment."""

    members: list[ClusterMember]
    centroid: Vector

    def add(self, member: ClusterMember) -> None:
        """Add one member and update centroid to the member mean."""
        self.members.append(member)
        stacked = np.stack([item.vector for item in self.members]).astype(np.float32)
        centroid = np.mean(stacked, axis=0, dtype=np.float32)
        centroid_norm = np.linalg.norm(centroid)
        if centroid_norm > 0:
            centroid = centroid / centroid_norm
        self.centroid = centroid.astype(np.float32)

    @property
    def size(self) -> int:
        """Number of members in the cluster."""
        return len(self.members)

    @property
    def representative_article(self) -> Article:
        """Most recent article used for deterministic display ordering."""
        def sort_key(member: ClusterMember) -> tuple[datetime, datetime]:
            published = member.article.published_at or datetime.min.replace(
                tzinfo=timezone.utc
            )
            fetched = member.article.fetched_at
            return (published, fetched)

        return max(self.members, key=sort_key).article


class ArticleEmbedder:
    """Lazy sentence-transformer wrapper for article embeddings."""

    def __init__(self, model_name: str) -> None:
        self._model_name = model_name
        self._model: Any | None = None

    def _get_model(self) -> SentenceTransformer:
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self._model_name)
        return self._model

    def embed_articles(self, articles: Sequence[Article]) -> list[ClusterMember]:
        """Return normalized embeddings for articles in input order."""
        if not articles:
            return []

        texts = [article_text(article) for article in articles]
        model = self._get_model()
        tensor_embeddings = model.encode(
            texts,
            convert_to_tensor=True,
        )
        vectors = np.asarray(
            [embedding.detach().cpu().tolist() for embedding in tensor_embeddings],
            dtype=np.float32,
        )
        normalized = normalize_rows(vectors)
        members: list[ClusterMember] = []
        for index, article in enumerate(articles):
            members.append(ClusterMember(article=article, text=texts[index], vector=normalized[index]))
        return members


def greedy_cluster(
    members: Sequence[ClusterMember],
    similarity_threshold: float,
) -> list[ArticleCluster]:
    """Cluster members by best-centroid cosine similarity."""
    clusters: list[ArticleCluster] = []
    for member in members:
        best_cluster: ArticleCluster | None = None
        best_score = -1.0
        for cluster in clusters:
            score = float(np.dot(member.vector, cluster.centroid))
            if score > best_score:
                best_cluster = cluster
                best_score = score
        if best_cluster is not None and best_score >= similarity_threshold:
            best_cluster.add(member)
        else:
            clusters.append(
                ArticleCluster(members=[member], centroid=member.vector.copy())
            )
    return clusters
