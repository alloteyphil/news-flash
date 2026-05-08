"""Database access functions used by the API routers.

Keeping persistence logic here lets route handlers stay thin
(``router -> crud -> session``) and makes the rules around uniqueness,
ordering, and error mapping easier to test in one place.
"""

from __future__ import annotations

import logging
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.models import Article, Feed, Topic

logger = logging.getLogger(__name__)


class NotFoundError(Exception):
    """Raised when a requested entity does not exist."""


class ConflictError(Exception):
    """Raised when a uniqueness constraint would be violated."""


# ---------------------------------------------------------------------------
# Topic operations
# ---------------------------------------------------------------------------


def list_topics(db: Session) -> Sequence[Topic]:
    """Return every topic, ordered by name for stable UI rendering."""
    stmt = select(Topic).order_by(Topic.name.asc())
    return db.scalars(stmt).all()


def create_topic(db: Session, name: str) -> Topic:
    """Create a topic. Raises :class:`ConflictError` if name exists."""
    topic = Topic(name=name.strip())
    db.add(topic)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(f"Topic '{name}' already exists") from exc
    db.refresh(topic)
    logger.info("Created topic id=%s name=%s", topic.id, topic.name)
    return topic


def delete_topic(db: Session, topic_id: int) -> None:
    """Delete a topic and all related feeds/articles. Raises NotFoundError."""
    topic = db.get(Topic, topic_id)
    if topic is None:
        raise NotFoundError(f"Topic {topic_id} not found")
    db.delete(topic)
    db.commit()
    logger.info("Deleted topic id=%s", topic_id)


def get_topic(db: Session, topic_id: int) -> Topic:
    """Return a topic or raise :class:`NotFoundError`."""
    topic = db.get(Topic, topic_id)
    if topic is None:
        raise NotFoundError(f"Topic {topic_id} not found")
    return topic


# ---------------------------------------------------------------------------
# Feed operations
# ---------------------------------------------------------------------------


def list_feeds(db: Session, topic_id: int | None = None) -> Sequence[Feed]:
    """List feeds, optionally filtered to a single topic."""
    stmt = select(Feed).order_by(Feed.created_at.asc())
    if topic_id is not None:
        stmt = stmt.where(Feed.topic_id == topic_id)
    return db.scalars(stmt).all()


def create_feed(
    db: Session,
    topic_id: int,
    url: str,
    title: str | None = None,
) -> Feed:
    """Add a feed under an existing topic.

    Raises :class:`NotFoundError` if the topic is missing, and
    :class:`ConflictError` if the same URL is already attached to that topic.
    """
    if db.get(Topic, topic_id) is None:
        raise NotFoundError(f"Topic {topic_id} not found")

    feed = Feed(topic_id=topic_id, url=url, title=title)
    db.add(feed)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError(
            f"Feed '{url}' already exists for topic {topic_id}"
        ) from exc
    db.refresh(feed)
    logger.info("Created feed id=%s url=%s topic=%s", feed.id, feed.url, topic_id)
    return feed


def delete_feed(db: Session, feed_id: int) -> None:
    """Delete a feed (and its articles). Raises NotFoundError."""
    feed = db.get(Feed, feed_id)
    if feed is None:
        raise NotFoundError(f"Feed {feed_id} not found")
    db.delete(feed)
    db.commit()
    logger.info("Deleted feed id=%s", feed_id)


def get_feed(db: Session, feed_id: int) -> Feed:
    """Return a feed or raise :class:`NotFoundError`."""
    feed = db.get(Feed, feed_id)
    if feed is None:
        raise NotFoundError(f"Feed {feed_id} not found")
    return feed


# ---------------------------------------------------------------------------
# Article operations
# ---------------------------------------------------------------------------


def list_articles(
    db: Session,
    feed_id: int | None = None,
    limit: int = 100,
) -> Sequence[Article]:
    """List articles, newest first, optionally filtered by feed."""
    stmt = (
        select(Article)
        .order_by(Article.published_at.desc().nullslast(), Article.fetched_at.desc())
        .limit(limit)
    )
    if feed_id is not None:
        stmt = stmt.where(Article.feed_id == feed_id)
    return db.scalars(stmt).all()


def article_exists(db: Session, url: str) -> bool:
    """Return ``True`` if an article with ``url`` is already stored."""
    stmt = select(Article.id).where(Article.url == url)
    return db.scalars(stmt).first() is not None
