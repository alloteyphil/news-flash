"""Cluster summariser providers for digest generation."""

from __future__ import annotations

import json
from abc import ABC, abstractmethod

from anthropic import Anthropic
from pydantic import BaseModel, Field, ValidationError, field_validator

from backend.embeddings import ArticleCluster


class DigestSummary(BaseModel):
    """Validated digest item payload returned by summariser providers."""

    headline: str = Field(min_length=1, max_length=512)
    bullets: list[str]

    @field_validator("bullets")
    @classmethod
    def _exactly_three_bullets(cls, value: list[str]) -> list[str]:
        if len(value) != 3:
            raise ValueError("expected exactly 3 bullets")
        cleaned = [bullet.strip() for bullet in value if bullet.strip()]
        if len(cleaned) != 3:
            raise ValueError("bullets must be non-empty strings")
        return cleaned


class BaseSummariser(ABC):
    """Interface implemented by all summariser providers."""

    @abstractmethod
    def summarise_cluster(self, cluster: ArticleCluster) -> DigestSummary:
        """Summarise one semantic article cluster."""


class MockSummariser(BaseSummariser):
    """Deterministic local summariser used for development and tests."""

    def summarise_cluster(self, cluster: ArticleCluster) -> DigestSummary:
        lead = cluster.representative_article
        members = sorted(
            cluster.members,
            key=lambda item: item.article.published_at or item.article.fetched_at,
            reverse=True,
        )
        bullets: list[str] = []
        for member in members:
            source = member.article.summary or member.article.content or member.article.title
            snippet = source.strip().replace("\n", " ")
            if len(snippet) > 140:
                snippet = f"{snippet[:137]}..."
            bullets.append(snippet)
            if len(bullets) == 3:
                break
        while len(bullets) < 3:
            bullets.append("Additional coverage in this cluster.")
        return DigestSummary(headline=lead.title[:512], bullets=bullets)


class AnthropicSummariser(BaseSummariser):
    """Anthropic-backed JSON summariser."""

    def __init__(self, api_key: str, model: str) -> None:
        self._client = Anthropic(api_key=api_key)
        self._model = model

    def summarise_cluster(self, cluster: ArticleCluster) -> DigestSummary:
        prompt = _cluster_prompt(cluster)
        response = self._client.messages.create(
            model=self._model,
            max_tokens=450,
            temperature=0,
            messages=[{"role": "user", "content": prompt}],
        )
        text_blocks = [
            block.text for block in response.content if getattr(block, "type", "") == "text"
        ]
        raw = "\n".join(text_blocks).strip()
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError("Anthropic summariser returned non-JSON output") from exc
        try:
            return DigestSummary.model_validate(payload)
        except ValidationError as exc:
            raise ValueError("Anthropic summariser output failed schema validation") from exc


def build_summariser(
    mode: str,
    anthropic_api_key: str,
    anthropic_model: str,
) -> BaseSummariser:
    """Factory selecting summariser provider by runtime mode."""
    if mode == "mock":
        return MockSummariser()
    if mode == "anthropic":
        if not anthropic_api_key.strip():
            raise ValueError("ANTHROPIC_API_KEY must be set when summariser mode is anthropic")
        return AnthropicSummariser(api_key=anthropic_api_key, model=anthropic_model)
    raise ValueError(f"Unsupported summariser mode '{mode}'")


def _cluster_prompt(cluster: ArticleCluster) -> str:
    articles = []
    for member in cluster.members:
        article = member.article
        summary = article.summary or article.content or "No summary available."
        articles.append(
            "\n".join(
                [
                    f"Title: {article.title}",
                    f"URL: {article.url}",
                    f"Summary: {summary}",
                ]
            )
        )
    joined_articles = "\n---\n".join(articles)
    return (
        "You are an editor for a daily news digest.\n\n"
        "You will be given several related articles about the same story.\n"
        "Return a single JSON object with exactly two keys:\n"
        '- "headline": a short, neutral, editorial-style headline.\n'
        '- "bullets": an array of EXACTLY 3 strings, each a single sentence.\n\n'
        "Rules:\n"
        "- Output JSON only.\n"
        "- No markdown, no code fences, no preamble, no explanation.\n"
        "- Do not invent facts. If only one article has a fact, omit it.\n\n"
        f"Articles:\n{joined_articles}\n"
    )
