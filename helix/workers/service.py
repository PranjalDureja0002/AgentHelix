"""Helix Workers — heavy jobs. Port 8102, health only.

*"No endpoint"* means no **business** endpoint, not no socket. This binds a
health port because a container platform needs a liveness probe, and a portless
worker cannot be distinguished from one wedged on a poisoned message.

Runs derivation, embedding refresh, SLA sweeps, quality snapshots, staleness
sweeps and certification expiry. Work is **leased** with ``SKIP LOCKED`` rather
than pushed, so a worker that dies mid-job releases its lease instead of losing
the work.
"""
from __future__ import annotations

import sys
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))

from fastapi import FastAPI  # noqa: E402
from sqlalchemy import text as sqltext  # noqa: E402

api = FastAPI(title="Context Helix · Workers", version="0.1.0")


@api.get("/health", tags=["ops"])
def health() -> dict:
    return {"status": "ok", "unit": "helix-workers"}


@api.get("/metrics", tags=["ops"])
def metrics() -> dict:
    """Queue depth and **lease age**.

    Lease age is the number that matters. A rising oldest-lease means a worker
    died holding work, and a queue-depth graph alone will not show that — depth
    can look healthy while the same job is stuck being re-leased forever.
    """
    from app.db.session import get_engine

    try:
        with get_engine().connect() as c:
            by_state = c.execute(
                sqltext("SELECT state, count(*) AS n FROM helix_jobs GROUP BY state")
            ).all()
            oldest = c.execute(
                sqltext(
                    "SELECT EXTRACT(EPOCH FROM (now() - MIN(lease_expires_at))) "
                    "FROM helix_jobs WHERE state = 'leased'"
                )
            ).scalar_one_or_none()
        return {
            "jobs": {r.state: r.n for r in by_state},
            "oldest_expired_lease_seconds": int(oldest) if oldest and oldest > 0 else 0,
        }
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)[:200]}
