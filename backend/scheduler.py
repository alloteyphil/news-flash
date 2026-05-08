"""APScheduler integration for daily digest generation."""

from __future__ import annotations

import logging
from threading import Lock
from typing import Callable

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy.orm import Session

from backend.config import Settings, settings
from backend.database import SessionLocal
from backend.digest_service import generate_digest

logger = logging.getLogger(__name__)

_scheduler: BackgroundScheduler | None = None
_scheduler_lock = Lock()


def run_scheduled_digest_generation(
    app_settings: Settings = settings,
    session_factory: Callable[[], Session] = SessionLocal,
) -> None:
    """Execute one scheduled digest generation run."""
    db = session_factory()
    try:
        result = generate_digest(db, app_settings=app_settings)
    except Exception:
        logger.exception("Scheduled digest generation failed")
        raise
    finally:
        db.close()

    logger.info(
        "Scheduled digest run complete: digest_id=%s articles=%s clusters=%s summarised=%s mode=%s",
        result.digest.id if result.digest is not None else None,
        result.articles_considered,
        result.clusters_total,
        result.clusters_summarised,
        result.summariser_mode,
    )


def start_scheduler(app_settings: Settings = settings) -> BackgroundScheduler | None:
    """Start the scheduler once per process and return it."""
    global _scheduler

    if not app_settings.scheduler_enabled:
        logger.info("Scheduler disabled via config")
        return None

    with _scheduler_lock:
        if _scheduler is not None and _scheduler.running:
            logger.info("Scheduler already running; skipping duplicate start")
            return _scheduler

        scheduler = BackgroundScheduler(timezone=app_settings.scheduler_timezone)
        scheduler.add_job(
            run_scheduled_digest_generation,
            trigger=CronTrigger(
                hour=app_settings.scheduler_hour,
                minute=app_settings.scheduler_minute,
                timezone=app_settings.scheduler_timezone,
            ),
            kwargs={"app_settings": app_settings},
            id="daily_digest_generation",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
            misfire_grace_time=300,
        )
        scheduler.start()
        _scheduler = scheduler

    job = _scheduler.get_job("daily_digest_generation") if _scheduler else None
    logger.info(
        "Scheduler started (timezone=%s, next_run=%s)",
        app_settings.scheduler_timezone,
        job.next_run_time if job else None,
    )
    return _scheduler


def stop_scheduler() -> None:
    """Stop scheduler if running."""
    global _scheduler

    with _scheduler_lock:
        if _scheduler is None:
            return
        if _scheduler.running:
            _scheduler.shutdown(wait=False)
            logger.info("Scheduler stopped")
        _scheduler = None


def get_scheduler() -> BackgroundScheduler | None:
    """Expose scheduler instance for tests/inspection."""
    return _scheduler
