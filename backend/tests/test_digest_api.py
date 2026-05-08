"""Tests for digest generation and retrieval endpoints."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import numpy as np
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.embeddings import ClusterMember
from backend.models import Article, Feed, Topic


def _seed_articles(db_session: Session) -> None:
    topic = Topic(name="Finance")
    db_session.add(topic)
    db_session.flush()
    feed = Feed(topic_id=topic.id, url="https://example.com/finance.xml")
    db_session.add(feed)
    db_session.flush()
    now = datetime.now(timezone.utc)
    db_session.add_all(
        [
            Article(
                feed_id=feed.id,
                url="https://example.com/a",
                title="Markets rise on AI optimism",
                summary="Stocks gained after major AI announcements.",
                published_at=now,
            ),
            Article(
                feed_id=feed.id,
                url="https://example.com/b",
                title="Another AI market move",
                summary="Finance desks report increased AI demand.",
                published_at=now - timedelta(minutes=5),
            ),
            Article(
                feed_id=feed.id,
                url="https://example.com/c",
                title="Unrelated sports article",
                summary="A sports update not related to markets.",
                published_at=now - timedelta(minutes=10),
            ),
        ]
    )
    db_session.commit()


def _fake_embed_articles(self, articles):  # noqa: ANN001
    vectors = [
        np.asarray([1.0, 0.0], dtype=np.float32),
        np.asarray([0.99, 0.01], dtype=np.float32),
        np.asarray([0.0, 1.0], dtype=np.float32),
    ]
    members = []
    for index, article in enumerate(articles):
        members.append(
            ClusterMember(
                article=article,
                text=article.title,
                vector=vectors[index],
            )
        )
    return members


def test_latest_digest_returns_404_when_empty(client: TestClient) -> None:
    response = client.get("/api/digest/latest")
    assert response.status_code == 404


def test_generate_digest_and_fetch_latest(
    client: TestClient,
    db_session: Session,
    monkeypatch,
) -> None:
    _seed_articles(db_session)
    monkeypatch.setattr(
        "backend.digest_service.ArticleEmbedder.embed_articles",
        _fake_embed_articles,
    )

    generated = client.post("/api/digest/generate")
    assert generated.status_code == 200
    payload = generated.json()
    assert payload["digest"] is not None
    assert payload["articles_considered"] == 3
    assert payload["clusters_total"] == 2
    assert payload["clusters_summarised"] == 1
    assert payload["summariser_mode"] == "mock"

    latest = client.get("/api/digest/latest")
    assert latest.status_code == 200
    digest = latest.json()
    assert digest["article_count"] == 3
    assert len(digest["items"]) == 1
    assert len(digest["items"][0]["bullets"]) == 3

    history = client.get("/api/digest/history?limit=20&offset=0")
    assert history.status_code == 200
    history_body = history.json()
    assert history_body["total"] == 1
    assert history_body["limit"] == 20
    assert history_body["offset"] == 0
    assert len(history_body["items"]) == 1


def test_digest_history_pagination(
    client: TestClient,
    db_session: Session,
    monkeypatch,
) -> None:
    _seed_articles(db_session)
    monkeypatch.setattr(
        "backend.digest_service.ArticleEmbedder.embed_articles",
        _fake_embed_articles,
    )

    assert client.post("/api/digest/generate").status_code == 200
    assert client.post("/api/digest/generate").status_code == 200

    first_page = client.get("/api/digest/history?limit=1&offset=0")
    assert first_page.status_code == 200
    first_payload = first_page.json()
    assert first_payload["total"] == 2
    assert len(first_payload["items"]) == 1

    second_page = client.get("/api/digest/history?limit=1&offset=1")
    assert second_page.status_code == 200
    second_payload = second_page.json()
    assert second_payload["total"] == 2
    assert len(second_payload["items"]) == 1
    assert first_payload["items"][0]["id"] != second_payload["items"][0]["id"]
