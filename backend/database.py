"""SQLAlchemy engine, session, and declarative base.

Centralises database wiring so models, migrations, and request handlers
all share the same engine configuration. The ``get_db`` generator is the
canonical way to obtain a session inside FastAPI dependencies — it
guarantees the session is closed even when a request raises.

The engine is initialised lazily so importing this module does not
require the production database driver (e.g. ``psycopg2``) to be
installed at test time.
"""

from __future__ import annotations

import logging
from collections.abc import Generator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from backend.config import settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Declarative base class for all ORM models."""


_engine: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None


def get_engine() -> Engine:
    """Return the shared SQLAlchemy engine, creating it on first use."""
    global _engine
    if _engine is None:
        logger.debug("Creating SQLAlchemy engine")
        _engine = create_engine(
            settings.database_url,
            pool_pre_ping=True,
            future=True,
        )
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    """Return the shared session factory, creating it on first use."""
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(
            bind=get_engine(),
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
            future=True,
        )
    return _SessionLocal


def SessionLocal() -> Session:  # noqa: N802 — keep familiar SQLAlchemy name
    """Return a new database session.

    Kept as a callable for backwards compatibility with code that
    already imports ``SessionLocal()``.
    """
    return get_session_factory()()


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and ensure it is closed on teardown.

    Designed to be used as a FastAPI dependency::

        def endpoint(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
