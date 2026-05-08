"""Tests for the scraper pipeline.

These exercise parsing and persistence with a synthetic feed payload so
no real network call is required.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from backend import crud, scraper
from backend.models import Feed, Topic

SAMPLE_RSS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Example Feed</title>
    <link>https://example.com</link>
    <description>Tests</description>
    <item>
      <title>Hello World</title>
      <link>https://example.com/posts/hello</link>
      <description>&lt;p&gt;An &lt;b&gt;HTML&lt;/b&gt; summary.&lt;/p&gt;</description>
      <author>jane@example.com (Jane)</author>
      <pubDate>Thu, 07 May 2026 12:00:00 GMT</pubDate>
    </item>
    <item>
      <title>Second Post</title>
      <link>https://example.com/posts/second</link>
      <description>Plain text summary</description>
    </item>
    <item>
      <title>Missing link is skipped</title>
    </item>
  </channel>
</rss>
"""


def test_parse_feed_bytes_extracts_clean_entries() -> None:
    entries = scraper.parse_feed_bytes(SAMPLE_RSS)
    urls = {e.url for e in entries}
    assert urls == {
        "https://example.com/posts/hello",
        "https://example.com/posts/second",
    }
    hello = next(e for e in entries if e.url.endswith("hello"))
    assert hello.title == "Hello World"
    assert hello.summary == "An HTML summary."
    assert hello.published_at is not None


def test_persist_entries_deduplicates(db_session: Session) -> None:
    topic = Topic(name="AI")
    db_session.add(topic)
    db_session.flush()
    feed = Feed(topic_id=topic.id, url="https://example.com/rss.xml")
    db_session.add(feed)
    db_session.commit()

    entries = scraper.parse_feed_bytes(SAMPLE_RSS)
    ingested, skipped = scraper.persist_entries(db_session, feed, entries)
    assert ingested == 2
    assert skipped == 0

    ingested2, skipped2 = scraper.persist_entries(db_session, feed, entries)
    assert ingested2 == 0
    assert skipped2 == 2

    assert len(crud.list_articles(db_session, feed_id=feed.id)) == 2


def test_persist_entries_skips_duplicate_urls_within_same_batch(
    db_session: Session,
) -> None:
    topic = Topic(name="Finance")
    db_session.add(topic)
    db_session.flush()
    feed = Feed(topic_id=topic.id, url="https://example.com/finance.xml")
    db_session.add(feed)
    db_session.commit()

    entries = scraper.parse_feed_bytes(SAMPLE_RSS)
    duplicate_batch = [entries[0], entries[1], entries[0]]

    ingested, skipped = scraper.persist_entries(db_session, feed, duplicate_batch)

    assert ingested == 2
    assert skipped == 1
    assert len(crud.list_articles(db_session, feed_id=feed.id)) == 2
