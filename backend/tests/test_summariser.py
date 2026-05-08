"""Tests for summariser provider selection and validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from backend.summariser import DigestSummary, MockSummariser, build_summariser


def test_build_summariser_returns_mock_provider() -> None:
    summariser = build_summariser(
        mode="mock",
        anthropic_api_key="",
        anthropic_model="claude-haiku-4-5",
    )
    assert isinstance(summariser, MockSummariser)


def test_build_summariser_requires_api_key_for_anthropic() -> None:
    with pytest.raises(ValueError):
        build_summariser(
            mode="anthropic",
            anthropic_api_key="",
            anthropic_model="claude-haiku-4-5",
        )


def test_digest_summary_requires_exactly_three_bullets() -> None:
    with pytest.raises(ValidationError):
        DigestSummary.model_validate(
            {
                "headline": "Headline",
                "bullets": ["one", "two"],
            }
        )
