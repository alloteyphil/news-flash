# Prompting notes (Phase 2+)

The summariser is the only LLM call in the pipeline. The whole rest of
the system depends on its output being parseable, so the prompt is
worth designing carefully.

## Goal

Given a cluster of related articles, return:

```json
{
  "headline": "Short editorial headline",
  "bullets": [
    "First key fact.",
    "Second key fact.",
    "Third key fact."
  ]
}
```

Three bullets, max ~140 characters each. No extra fields. No
commentary.

## Prompt sketch

```
You are an editor for a daily news digest.

You will be given several related articles about the same story.
Return a single JSON object with exactly two keys:
- "headline": a short, neutral, editorial-style headline.
- "bullets": an array of EXACTLY 3 strings, each a single sentence.

Rules:
- Output JSON only.
- No markdown, no code fences, no preamble, no explanation.
- Do not invent facts. If only one article has a fact, treat it as
  uncertain and omit it.
```

Followed by the article titles + summaries, separated by `---`.

## Why this shape

### "JSON only", "no markdown fences", "no preamble"

LLMs love to wrap JSON in ```` ```json ```` fences or prefix it with
"Here is the JSON you requested:". Either makes the response a
parsing puzzle. The most reliable mitigation is a flat, explicit
constraint repeated in the prompt — and validation on the receiving
end that fails loudly if the model still misbehaves.

### "Do not invent facts"

LLMs will happily smooth over gaps. We tell the model up front that
unverified facts must be dropped, which usually nudges it toward more
grounded bullets.

### Exact bullet count

Variable bullet counts make the UI inconsistent. Demanding exactly
three keeps the digest cards uniform.

### `claude-haiku-4-5`

Cheapest fast Claude model in the family. Summarisation does not need
the heavy reasoning of Sonnet/Opus, and Haiku makes the daily
generation latency and cost trivial.

## Validation

The response is parsed with Pydantic:

```python
class DigestItemResponse(BaseModel):
    headline: str
    bullets: list[str]

    @field_validator("bullets")
    @classmethod
    def _exactly_three(cls, value: list[str]) -> list[str]:
        if len(value) != 3:
            raise ValueError("expected exactly 3 bullets")
        return value
```

If parsing fails, the cluster is logged and skipped. Bad LLM output
must never leak into the digest UI.

## Phase 2+ extensions

### Prompt chaining

Phase 2 will use a single prompt per cluster. A more robust approach is
**prompt chaining**:

1. Summarise each article individually into a one-sentence digest.
2. Feed those summaries into a synthesis prompt that picks the
   headline and the three best bullets.

This is more tokens but tends to produce sharper, less hallucinated
bullets because the second prompt only sees pre-distilled material.

### Tool use

Once we add per-article embeddings storage, the summariser could be
allowed to call a tool that retrieves the original article body.
That is a Phase 3+ exploration.
