"""Database engines and session management.

Two logical databases:

* **platform** — the governance/metadata store owned by Cortex (concepts index,
  approvals, decision ledger, ...). Driven by ``DATABASE_URL``.
* **source**   — the client's system-of-record that Cortex *reads* but never
  copies. Driven by ``SOURCE_DATABASE_URL``. Only ever queried read-only.

Both are plain SQLAlchemy engines, so switching SQLite → Postgres is a URL change.
"""
from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import get_settings

settings = get_settings()


class Base(DeclarativeBase):
    """Declarative base for all platform metadata models."""


def _make_engine(url: str) -> Engine:
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args, future=True, pool_pre_ping=True)


engine = _make_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def get_source_engine() -> Engine:
    """Engine for the client's SOURCE database (read-only usage by convention)."""
    return _make_engine(settings.source_database_url)


def get_db() -> Iterator[Session]:
    """FastAPI dependency: a platform DB session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _add_missing_columns() -> None:
    """Tiny idempotent migration: ADD COLUMN for fields introduced after a table
    was first created (SQLAlchemy's create_all never ALTERs). SQLite-only; safe."""
    if not settings.database_url.startswith("sqlite"):
        return
    from sqlalchemy import inspect, text

    wanted = {
        "context_products": {
            "shared": "BOOLEAN DEFAULT 0",
            "share_token": "VARCHAR(64)",
            "shared_at": "DATETIME",
        },
        "golden_tests": {
            "last_answer": "TEXT",
            "last_score": "FLOAT",
        },
    }
    insp = inspect(engine)
    tables = set(insp.get_table_names())
    with engine.begin() as conn:
        for table, cols in wanted.items():
            if table not in tables:
                continue
            have = {c["name"] for c in insp.get_columns(table)}
            for col, ddl in cols.items():
                if col not in have:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}"))


def init_db() -> None:
    """Create all platform tables. Called on startup (idempotent)."""
    from . import models  # noqa: F401  (register mappers)

    Base.metadata.create_all(bind=engine)
    _add_missing_columns()
