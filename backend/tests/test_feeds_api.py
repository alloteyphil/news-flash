"""Tests for the feeds CRUD endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _create_topic(client: TestClient, name: str = "AI") -> int:
    response = client.post("/api/topics", json={"name": name})
    assert response.status_code == 201
    return response.json()["id"]


def test_create_and_list_feed(client: TestClient) -> None:
    topic_id = _create_topic(client)
    response = client.post(
        "/api/feeds",
        json={
            "topic_id": topic_id,
            "url": "https://example.com/rss.xml",
            "title": "Example",
        },
    )
    assert response.status_code == 201
    feed = response.json()
    assert feed["topic_id"] == topic_id
    assert feed["url"].startswith("https://example.com")

    listing = client.get(f"/api/feeds?topic_id={topic_id}")
    assert listing.status_code == 200
    assert len(listing.json()) == 1


def test_duplicate_feed_returns_conflict(client: TestClient) -> None:
    topic_id = _create_topic(client)
    payload = {"topic_id": topic_id, "url": "https://example.com/rss.xml"}
    assert client.post("/api/feeds", json=payload).status_code == 201
    duplicate = client.post("/api/feeds", json=payload)
    assert duplicate.status_code == 409


def test_create_feed_with_missing_topic_returns_404(client: TestClient) -> None:
    response = client.post(
        "/api/feeds",
        json={"topic_id": 9999, "url": "https://example.com/rss.xml"},
    )
    assert response.status_code == 404


def test_delete_feed(client: TestClient) -> None:
    topic_id = _create_topic(client)
    feed = client.post(
        "/api/feeds",
        json={"topic_id": topic_id, "url": "https://example.com/rss.xml"},
    ).json()
    deleted = client.delete(f"/api/feeds/{feed['id']}")
    assert deleted.status_code == 204
    assert client.get("/api/feeds").json() == []
