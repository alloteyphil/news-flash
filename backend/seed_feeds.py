"""Seed default topics and feeds for local development.

Run with::

    python -m backend.seed_feeds

Idempotent: existing topics/feeds are kept as-is.
"""

from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from backend import crud
from backend.database import SessionLocal

logger = logging.getLogger(__name__)


DEFAULT_FEEDS: dict[str, list[tuple[str, str]]] = {
    "AI": [
        ("https://hnrss.org/newest?q=AI", "Hacker News — AI"),
        ("https://openai.com/blog/rss.xml", "OpenAI Blog"),
    ],
    "Web Dev": [
        ("https://hnrss.org/newest?q=web+development", "Hacker News — Web Dev"),
        ("https://css-tricks.com/feed/", "CSS-Tricks"),
    ],
    "Finance": [
        ("https://hnrss.org/newest?q=finance", "Hacker News — Finance"),
    ],
}


def seed(db: Session) -> None:
    """Insert default topics and feeds, skipping anything that already exists."""
    for topic_name, feed_specs in DEFAULT_FEEDS.items():
        try:
            topic = crud.create_topic(db, name=topic_name)
            logger.info("Seeded topic %s", topic_name)
        except crud.ConflictError:
            existing = next(
                (t for t in crud.list_topics(db) if t.name == topic_name),
                None,
            )
            if existing is None:
                continue
            topic = existing

        for url, title in feed_specs:
            try:
                crud.create_feed(db, topic_id=topic.id, url=url, title=title)
                logger.info("Seeded feed %s under %s", url, topic_name)
            except crud.ConflictError:
                logger.info("Feed %s already exists; skipping", url)


def main() -> None:
    """Entrypoint when run as ``python -m backend.seed_feeds``."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    db = SessionLocal()
    try:
        seed(db)
    finally:
        db.close()


if __name__ == "__main__":
    main()
