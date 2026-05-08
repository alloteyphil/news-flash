"""Tests for the topics CRUD endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_create_and_list_topic(client: TestClient) -> None:
    response = client.post("/api/topics", json={"name": "AI"})
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "AI"
    assert "id" in body and "created_at" in body

    listing = client.get("/api/topics")
    assert listing.status_code == 200
    assert [t["name"] for t in listing.json()] == ["AI"]


def test_duplicate_topic_returns_conflict(client: TestClient) -> None:
    assert client.post("/api/topics", json={"name": "AI"}).status_code == 201
    duplicate = client.post("/api/topics", json={"name": "AI"})
    assert duplicate.status_code == 409
    assert "detail" in duplicate.json()


def test_delete_topic(client: TestClient) -> None:
    created = client.post("/api/topics", json={"name": "AI"}).json()
    deleted = client.delete(f"/api/topics/{created['id']}")
    assert deleted.status_code == 204
    assert client.get("/api/topics").json() == []


def test_delete_missing_topic_returns_404(client: TestClient) -> None:
    response = client.delete("/api/topics/9999")
    assert response.status_code == 404
    assert "detail" in response.json()
