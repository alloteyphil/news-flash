"""RSS ingestion pipeline.

Responsibilities:

* Fetch raw feed XML over HTTP (``httpx``).
* Parse it into structured entries (``feedparser``).
* Strip HTML from summaries (``BeautifulSoup``).
* Persist deduplicated, normalised :class:`~backend.models.Article`
  records.

This module is deliberately small and testable: each step is a function
with a single responsibility, and ``scrape_feed`` orchestrates them
without owning the network or the database directly. The composing
function ``scrape_all_feeds`` is the only place that reads ``Feed``
rows and writes ``Article`` rows.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from time import struct_time
from typing import Iterable

import feedparser
import httpx
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from backend import crud
from backend.models import Article, Feed
from backend.schemas import ScrapeResult

logger = logging.getLogger(__name__)

# Conservative timeout — RSS endpoints can be slow but should not stall
# the whole pipeline indefinitely.
HTTP_TIMEOUT_SECONDS = 15.0
USER_AGENT = "news-flash/0.1 (+https://github.com/news-flash)"


@dataclass(frozen=True)
class ParsedEntry:
    """A normalised feed entry ready to be persisted."""

    url: str
    title: str
    summary: str | None
    content: str | None
    author: str | None
    published_at: datetime | None


def fetch_feed_bytes(url: str, client: httpx.Client) -> bytes:
    """Download raw feed bytes. Raises ``httpx.HTTPError`` on failure."""
    response = client.get(
        url,
        headers={"User-Agent": USER_AGENT},
        timeout=HTTP_TIMEOUT_SECONDS,
        follow_redirects=True,
    )
    response.raise_for_status()
    return response.content


def _struct_time_to_datetime(value: struct_time | None) -> datetime | None:
    """Convert a ``feedparser`` ``struct_time`` (UTC) into a tz-aware datetime."""
    if value is None:
        return None
    return datetime(*value[:6], tzinfo=timezone.utc)


def _strip_html(text: str | None) -> str | None:
    """Return ``text`` with HTML tags removed, or ``None`` if empty."""
    if not text:
        return None
    cleaned = BeautifulSoup(text, "html.parser").get_text(separator=" ", strip=True)
    return cleaned or None


def parse_feed_bytes(raw: bytes) -> list[ParsedEntry]:
    """Parse raw RSS/Atom bytes into :class:`ParsedEntry` records.

    Entries missing a URL or title are skipped — they are unusable
    downstream and would just become noise.
    """
    parsed = feedparser.parse(raw)
    entries: list[ParsedEntry] = []
    for entry in parsed.entries:
        url = (entry.get("link") or "").strip()
        title = (entry.get("title") or "").strip()
        if not url or not title:
            continue

        # ``content`` is a list of dicts in Atom feeds; ``summary`` is a
        # string in RSS. Take the richest available.
        content_value = None
        if entry.get("content"):
            content_value = entry.content[0].get("value")

        entries.append(
            ParsedEntry(
                url=url,
                title=title[:512],
                summary=_strip_html(entry.get("summary")),
                content=_strip_html(content_value),
                author=(entry.get("author") or None),
                published_at=_struct_time_to_datetime(
                    entry.get("published_parsed") or entry.get("updated_parsed")
                ),
            )
        )
    return entries


def persist_entries(
    db: Session,
    feed: Feed,
    entries: Iterable[ParsedEntry],
) -> tuple[int, int]:
    """Persist new entries for ``feed``. Returns ``(ingested, skipped)``."""
    ingested = 0
    skipped = 0
    # Track URLs accepted in this batch so duplicate links inside a single
    # feed payload do not hit the DB unique constraint at commit time.
    seen_urls: set[str] = set()
    for entry in entries:
        if entry.url in seen_urls or crud.article_exists(db, entry.url):
            skipped += 1
            continue
        article = Article(
            feed_id=feed.id,
            url=entry.url,
            title=entry.title,
            summary=entry.summary,
            content=entry.content,
            author=entry.author,
            published_at=entry.published_at,
        )
        db.add(article)
        seen_urls.add(entry.url)
        ingested += 1

    if ingested:
        feed.last_fetched_at = datetime.now(timezone.utc)
        db.commit()
    return ingested, skipped


def scrape_feed(db: Session, feed: Feed, client: httpx.Client) -> tuple[int, int]:
    """Run the full fetch -> parse -> persist pipeline for one feed."""
    logger.info("Scraping feed id=%s url=%s", feed.id, feed.url)
    try:
        raw = fetch_feed_bytes(feed.url, client)
    except httpx.HTTPError as exc:
        logger.warning("Failed to fetch feed id=%s url=%s: %s", feed.id, feed.url, exc)
        return 0, 0

    entries = parse_feed_bytes(raw)
    logger.info("Feed id=%s parsed %s entries", feed.id, len(entries))
    return persist_entries(db, feed, entries)


def scrape_all_feeds(db: Session) -> ScrapeResult:
    """Scrape every configured feed and return aggregated counts."""
    feeds = crud.list_feeds(db)
    feeds_processed = 0
    total_ingested = 0
    total_skipped = 0

    with httpx.Client() as client:
        for feed in feeds:
            ingested, skipped = scrape_feed(db, feed, client)
            feeds_processed += 1
            total_ingested += ingested
            total_skipped += skipped

    logger.info(
        "Scrape complete: feeds=%s ingested=%s skipped=%s",
        feeds_processed,
        total_ingested,
        total_skipped,
    )
    return ScrapeResult(
        feeds_processed=feeds_processed,
        articles_ingested=total_ingested,
        articles_skipped=total_skipped,
    )
