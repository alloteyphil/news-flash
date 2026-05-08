# AI pipeline (Phase 2+)

This document is a learning-first walkthrough of how News Flash turns
raw articles into a digest. Phase 2 foundations now exist in code
(`backend/embeddings.py`, `backend/summariser.py`,
`backend/digest_service.py`, `backend/routers/digest.py`) with a
mock/Anthropic summariser toggle. The sections below describe the
current approach plus future extensions.

## End-to-end flow

```mermaid
flowchart LR
  ingest[IngestArticles] --> embed[EmbedArticles]
  embed --> cluster[ClusterArticles]
  cluster --> summarise[SummariseClusters]
  summarise --> persist[PersistDigest]
```

## 1. Embeddings

> An **embedding** is a list of floats that encodes the meaning of a
> piece of text. Texts with similar meaning end up near each other in
> the vector space; unrelated texts end up far apart.

We use `sentence-transformers` with the `all-MiniLM-L6-v2` model.

Why this model:

- **Small** — ~80 MB, no GPU required.
- **Fast** — inference is milliseconds per sentence on CPU.
- **Battle-tested** — strong baseline for general semantic similarity.

Embeddings will be **normalised to unit length** before similarity is
computed, so cosine similarity reduces to a dot product. This avoids
issues where the magnitude of an embedding vector accidentally biases
similarity scores.

## 2. Cosine similarity

> Two vectors pointing in the same direction are similar, regardless of
> their length. Cosine similarity measures the cosine of the angle
> between them: `1.0` is identical direction, `0.0` is orthogonal,
> `-1.0` is opposite.

Once embeddings are normalised, similarity between two articles `a` and
`b` is just `numpy.dot(a, b)`. We then compare to a threshold (target:
~`0.6`) to decide whether two articles belong in the same cluster.

## 3. Greedy clustering

The Phase 2 algorithm is a small, hand-written greedy clustering pass:

```
clusters = []
for article in articles_sorted_by_published_at:
    best_cluster, best_score = None, 0
    for cluster in clusters:
        score = cosine(article.embedding, cluster.centroid)
        if score > best_score:
            best_cluster, best_score = cluster, score
    if best_score >= THRESHOLD:
        best_cluster.add(article)
        best_cluster.centroid = mean(member.embedding for member in best_cluster.members)
    else:
        clusters.append(new_cluster(article))
```

Why update the centroid as new members join: the centroid represents
the cluster's "centre of gravity". As more articles arrive, the
centroid drifts toward the conceptual middle of the cluster, which
makes future similarity comparisons more accurate.

Alternatives worth exploring later:

- **k-means** — fixes cluster count up front, but requires guessing `k`.
- **DBSCAN** — finds clusters of varying density, no `k` needed, but
  slower and trickier to tune.
- **Agglomerative clustering** — bottom-up merges with a similarity
  threshold; a natural extension if the greedy approach gets noisy.

## 4. Summarisation (Anthropic)

Each cluster is fed to Claude (`claude-haiku-4-5`) with a prompt that
demands strict JSON output. See [prompting.md](prompting.md) for the
specific prompt and the tradeoffs that drove its design.

The summariser returns:

```json
{
  "headline": "Short editorial headline",
  "bullets": ["First key fact.", "Second key fact.", "Third key fact."]
}
```

The output is validated with a Pydantic model. If parsing fails, the
cluster is logged and skipped — the digest never silently emits
malformed data.

## 5. Persistence

Each successful summary becomes a `DigestItem` row tied to the run's
`Digest`. The article-cluster mapping is intentionally not stored yet
(Phase 2 keeps storage minimal); revisit if attribution UX requires it.

## Failure modes

| Symptom | Cause | Recovery |
|---------|-------|----------|
| Empty digest | No articles scraped recently | Run `POST /api/articles/scrape` first. |
| Many tiny clusters | Threshold too high | Lower the cosine threshold and re-run. |
| One giant cluster | Threshold too low | Raise the threshold. |
| Summariser returns prose | Model ignored "JSON only" instruction | Tighten prompt; see [prompting.md](prompting.md). |

## Phase 2+ improvements

- **Prompt chaining**: summarise each article first, then synthesise
  the cluster. More tokens, but tends to produce more grounded bullets.
- **Embedding cache**: never re-embed an article; persist its vector
  alongside the row.
- **Vector index**: store embeddings in `pgvector` so similarity search
  scales beyond an in-memory loop.
