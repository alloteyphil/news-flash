"""ORM models for News Flash.

The schema is intentionally flat and relational:

- ``Topic``    — a user-defined interest area ("AI", "Web Dev", ...).
- ``Feed``     — an RSS feed URL belonging to a single topic.
- ``Article``  — a normalised article ingested from a feed.
- ``Digest``   — a generated daily digest (Phase 2 onwards).
- ``DigestItem`` — a clustered headline + bullets inside a digest.

Phase 1 only writes ``Topic``, ``Feed``, and ``Article``. The digest
tables are declared now so the migration history is stable later.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


def _utcnow() -> datetime:
    """Return a timezone-aware UTC ``datetime``."""
    return datetime.now(timezone.utc)


class Topic(Base):
    """A user-defined topic of interest grouping related feeds."""

    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    feeds: Mapped[list["Feed"]] = relationship(
        back_populates="topic",
        cascade="all, delete-orphan",
    )


class Feed(Base):
    """An RSS feed associated with one topic."""

    __tablename__ = "feeds"
    __table_args__ = (
        UniqueConstraint("topic_id", "url", name="uq_feed_topic_url"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    topic_id: Mapped[int] = mapped_column(
        ForeignKey("topics.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    last_fetched_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    topic: Mapped[Topic] = relationship(back_populates="feeds")
    articles: Mapped[list["Article"]] = relationship(
        back_populates="feed",
        cascade="all, delete-orphan",
    )


class Article(Base):
    """A normalised article ingested from a feed.

    ``url`` is unique to deduplicate ingestion across runs.
    ``published_at`` may be ``None`` if the source feed lacks a date.
    """

    __tablename__ = "articles"
    __table_args__ = (
        Index("ix_articles_feed_published", "feed_id", "published_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    feed_id: Mapped[int] = mapped_column(
        ForeignKey("feeds.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    url: Mapped[str] = mapped_column(String(2048), nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    author: Mapped[str | None] = mapped_column(String(255), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    feed: Mapped[Feed] = relationship(back_populates="articles")


class Digest(Base):
    """A generated digest run, grouping clustered headlines.

    Populated in Phase 2; defined now to keep migration history stable.
    """

    __tablename__ = "digests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    article_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    items: Mapped[list["DigestItem"]] = relationship(
        back_populates="digest",
        cascade="all, delete-orphan",
    )


class DigestItem(Base):
    """A clustered headline inside a digest, with bullet summaries."""

    __tablename__ = "digest_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    digest_id: Mapped[int] = mapped_column(
        ForeignKey("digests.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    headline: Mapped[str] = mapped_column(String(512), nullable=False)
    bullets: Mapped[str] = mapped_column(Text, nullable=False)
    topic_id: Mapped[int | None] = mapped_column(
        ForeignKey("topics.id", ondelete="SET NULL"),
        nullable=True,
    )
    cluster_size: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    digest: Mapped[Digest] = relationship(back_populates="items")
