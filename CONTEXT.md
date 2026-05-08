# Domain glossary

Shared vocabulary for News Flash. Use these terms exactly in code, docs,
commit messages, and conversation. Drift dilutes the model and makes the
codebase harder to read.

## Core concepts

- **Topic** — a user-defined interest area such as "AI" or "Web Dev".
  Owns one or more feeds. Topics are the unit the user thinks in.
- **Feed** — an RSS or Atom feed URL belonging to exactly one topic.
  Feeds are the unit the scraper consumes.
- **Article** — a single normalised entry ingested from a feed. Unique
  by URL across the system. Articles do not know about topics directly;
  their feed does.
- **Cluster** — a set of articles that the embedding/clustering step
  considers to be about the same story. Clusters are transient: they
  exist during a digest run and are not persisted independently.
- **Digest** — the output of one full pipeline run. A digest is a
  collection of digest items, generated at a single point in time.
- **Digest item** — one cluster's editorial output: a headline plus
  three bullets. The unit a user reads.

## Pipeline steps

- **Ingest** — fetch and persist articles from feeds. Idempotent on URL.
- **Embed** — turn an article into a vector. Phase 2.
- **Cluster** — group similar embeddings under a centroid using cosine
  similarity. Phase 2.
- **Summarise** — call the LLM to turn a cluster into a digest item.
  Phase 2.
- **Persist** — write the digest and its items to Postgres.

## Architectural vocabulary

We use the [Improve Codebase Architecture skill][skill] vocabulary
when discussing structure:

- **Module**, **Interface**, **Implementation**, **Depth**, **Seam**,
  **Adapter**, **Leverage**, **Locality**.

Avoid generic synonyms like "component", "service", "API layer", or
"boundary" when those terms apply.

[skill]: https://github.com/anthropics/claude-skills

## Naming conventions

- "scrape" is the verb for ingestion; never "fetch" or "pull" in user-
  facing copy.
- "digest" is the user-facing word for the daily output; never "report"
  or "summary" (an item has a summary; a digest has items).
- "feed" refers only to RSS/Atom sources; never to a UI list.
