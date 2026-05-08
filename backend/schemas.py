"""Pydantic request/response schemas for the API.

Schemas are split into ``*Create`` / ``*Read`` pairs so that input shape
(only the fields a client may set) and output shape (everything the
client should see, including IDs and timestamps) are explicit.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class TopicCreate(BaseModel):
    """Payload for creating a topic."""

    name: str = Field(min_length=1, max_length=100)


class TopicRead(BaseModel):
    """Topic as returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime


class FeedCreate(BaseModel):
    """Payload for adding an RSS feed to a topic."""

    topic_id: int
    url: HttpUrl
    title: str | None = Field(default=None, max_length=255)


class FeedRead(BaseModel):
    """Feed as returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    topic_id: int
    url: str
    title: str | None
    created_at: datetime
    last_fetched_at: datetime | None


class ArticleRead(BaseModel):
    """Article as returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    feed_id: int
    url: str
    title: str
    summary: str | None
    author: str | None
    published_at: datetime | None
    fetched_at: datetime


class ScrapeResult(BaseModel):
    """Summary of an ingestion run."""

    feeds_processed: int
    articles_ingested: int
    articles_skipped: int
