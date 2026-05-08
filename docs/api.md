# API reference

All endpoints live under the `/api` prefix. The OpenAPI UI at
`http://localhost:8000/docs` is the canonical, always up-to-date
reference; this document is a curated walkthrough.

Errors always include a `detail` field, e.g.:

```json
{ "detail": "Topic 9999 not found" }
```

## Health

```http
GET /api/health
```

```json
{ "status": "ok" }
```

## Topics

### List topics

```http
GET /api/topics
```

```json
[
  { "id": 1, "name": "AI", "created_at": "2026-05-08T12:00:00Z" }
]
```

### Create topic

```http
POST /api/topics
Content-Type: application/json

{ "name": "AI" }
```

- `201 Created` returns the new topic.
- `409 Conflict` if the name already exists.

### Delete topic

```http
DELETE /api/topics/{id}
```

- `204 No Content` on success.
- `404 Not Found` if the topic does not exist.
- Cascade: deletes feeds and their articles.

## Feeds

### List feeds

```http
GET /api/feeds?topic_id=1
```

`topic_id` is optional; omit to list every feed.

### Create feed

```http
POST /api/feeds
Content-Type: application/json

{
  "topic_id": 1,
  "url": "https://example.com/rss.xml",
  "title": "Example"
}
```

- `201 Created` returns the new feed.
- `404 Not Found` if the topic does not exist.
- `409 Conflict` if the same URL already exists for that topic.

### Delete feed

```http
DELETE /api/feeds/{id}
```

- `204 No Content` on success.
- `404 Not Found` if the feed does not exist.

## Articles

### List articles

```http
GET /api/articles?feed_id=1&limit=50
```

Both query params are optional. Articles are returned newest first by
`published_at` (with `fetched_at` as the tiebreaker).

### Manual scrape

```http
POST /api/articles/scrape
```

Triggers ingestion across every configured feed. Returns:

```json
{
  "feeds_processed": 4,
  "articles_ingested": 12,
  "articles_skipped": 88
}
```

`articles_skipped` counts duplicates that were already stored by URL.

## Digest (Phase 2)

### Generate digest

```http
POST /api/digest/generate
```

Generates a digest from recent articles using the configured summariser
mode (`mock` or `anthropic`). Returns generation stats plus the persisted
digest when successful:

```json
{
  "digest": {
    "id": 1,
    "generated_at": "2026-05-08T14:20:00Z",
    "article_count": 120,
    "items": [
      {
        "id": 1,
        "topic_id": 1,
        "headline": "AI infrastructure spend accelerates across cloud providers",
        "bullets": [
          "Cloud providers reported strong AI-related capex guidance.",
          "Enterprise demand focused on inference workloads in production.",
          "Analysts flagged power constraints as a medium-term bottleneck."
        ],
        "cluster_size": 8
      }
    ]
  },
  "articles_considered": 120,
  "clusters_total": 24,
  "clusters_summarised": 9,
  "summariser_mode": "mock"
}
```

- `400 Bad Request` when summariser mode is `anthropic` but API key is missing.

### Latest digest

```http
GET /api/digest/latest
```

Returns the most recent persisted digest.

- `404 Not Found` if no digest has been generated yet.

### Digest history

```http
GET /api/digest/history?limit=20&offset=0
```

Returns paginated digests, newest first:

```json
{
  "items": [
    {
      "id": 2,
      "generated_at": "2026-05-09T07:00:00Z",
      "article_count": 95,
      "items": []
    }
  ],
  "total": 8,
  "limit": 20,
  "offset": 0
}
```
