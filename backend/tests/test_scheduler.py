"""Tests for scheduler lifecycle and daily digest job wiring."""

from __future__ import annotations

from types import SimpleNamespace

from backend.config import Settings
from backend.scheduler import (
    get_scheduler,
    run_scheduled_digest_generation,
    start_scheduler,
    stop_scheduler,
)


class _FakeSession:
    def __init__(self) -> None:
        self.closed = False

    def close(self) -> None:
        self.closed = True


def test_start_scheduler_respects_disabled_flag() -> None:
    stop_scheduler()
    scheduler = start_scheduler(
        Settings(
            scheduler_enabled=False,
            scheduler_timezone="UTC",
            scheduler_hour=7,
            scheduler_minute=0,
        )
    )
    assert scheduler is None
    assert get_scheduler() is None


def test_start_scheduler_is_idempotent_per_process() -> None:
    stop_scheduler()
    app_settings = Settings(
        scheduler_enabled=True,
        scheduler_timezone="UTC",
        scheduler_hour=7,
        scheduler_minute=0,
    )
    first = start_scheduler(app_settings)
    second = start_scheduler(app_settings)
    assert first is not None
    assert second is first
    jobs = first.get_jobs()
    assert len(jobs) == 1
    assert jobs[0].id == "daily_digest_generation"
    stop_scheduler()


def test_run_scheduled_digest_generation_closes_session(monkeypatch) -> None:
    fake_session = _FakeSession()

    def fake_generate_digest(db, app_settings):  # noqa: ANN001
        return SimpleNamespace(
            digest=None,
            articles_considered=0,
            clusters_total=0,
            clusters_summarised=0,
            summariser_mode=app_settings.summariser_mode,
        )

    monkeypatch.setattr("backend.scheduler.generate_digest", fake_generate_digest)
    run_scheduled_digest_generation(
        app_settings=Settings(),
        session_factory=lambda: fake_session,
    )
    assert fake_session.closed is True
