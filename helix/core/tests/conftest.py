"""Shared fixtures.

The database fixtures deliberately **skip** rather than pass when no database is
configured. A conformance suite that silently passes with nothing to check is
worse than no suite at all — it produces a green build that asserts nothing,
which is exactly the failure mode the tenancy suite exists to prevent.
"""
from __future__ import annotations

import os
from uuid import UUID, uuid4

import pytest
from sqlalchemy import Engine, create_engine, text

NO_DB_REASON = (
    "No PostgreSQL configured. Set HELIX_DATABASE_URL / "
    "HELIX_MIGRATION_DATABASE_URL in the repo-root .env. Helix has no "
    "SQLite fallback by design — see app/config.py."
)


def _url(name: str) -> str | None:
    raw = os.environ.get(name)
    if not raw:
        # fall back to the repo .env without importing pydantic-settings, so a
        # broken settings import cannot make the whole suite skip
        from pathlib import Path

        env = Path(__file__).resolve().parents[3] / ".env"
        if env.exists():
            for line in env.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line.startswith(f"{name}=") and not line.startswith("#"):
                    raw = line.split("=", 1)[1].strip().strip('"').strip("'")
                    break
    if not raw:
        return None
    if raw.startswith("postgresql://"):
        raw = raw.replace("postgresql://", "postgresql+psycopg://", 1)
    elif raw.startswith("postgres://"):
        raw = raw.replace("postgres://", "postgresql+psycopg://", 1)
    return raw


@pytest.fixture(scope="session")
def app_url() -> str:
    url = _url("HELIX_DATABASE_URL")
    if not url:
        pytest.skip(NO_DB_REASON)
    return url


@pytest.fixture(scope="session")
def owner_url() -> str:
    url = _url("HELIX_MIGRATION_DATABASE_URL") or _url("HELIX_DATABASE_URL")
    if not url:
        pytest.skip(NO_DB_REASON)
    return url


@pytest.fixture(scope="session")
def app_engine(app_url: str) -> Engine:
    """Engine on the APPLICATION role — the one that must not bypass RLS."""
    eng = create_engine(app_url, future=True, pool_pre_ping=True)
    try:
        with eng.connect() as c:
            c.execute(text("SELECT 1"))
    except Exception as exc:  # pragma: no cover - environment dependent
        pytest.skip(f"cannot reach PostgreSQL: {exc}")
    return eng


@pytest.fixture(scope="session")
def owner_engine(owner_url: str) -> Engine:
    eng = create_engine(owner_url, future=True, pool_pre_ping=True)
    try:
        with eng.connect() as c:
            c.execute(text("SELECT 1"))
    except Exception as exc:  # pragma: no cover
        pytest.skip(f"cannot reach PostgreSQL as owner: {exc}")
    return eng


@pytest.fixture
def org_a() -> UUID:
    return UUID("aaaaaaaa-0000-4000-8000-000000000001")


@pytest.fixture
def org_b() -> UUID:
    return UUID("bbbbbbbb-0000-4000-8000-000000000002")


@pytest.fixture
def new_uuid():
    return uuid4
