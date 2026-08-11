"""Helix Sandbox — the attester. Port 8103, health only.

**No platform credentials. No outbound network. Hard timeout.**

This is a separate deployable for exactly one reason: the attester is the only
thing between a governed answer and a plausible fabrication, and it must be
*unable* to reach anything. Running it in-process with the core would hand it a
database connection, a model client and an HTTP stack it has no business
holding — and none of those absences can be enforced by intention alone.

It takes a receipt and a sanctioned computation, and returns a verdict.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

CORE = Path(__file__).resolve().parents[1] / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))

from fastapi import FastAPI  # noqa: E402
from pydantic import BaseModel  # noqa: E402

from app.attest.attester import attest  # noqa: E402

api = FastAPI(
    title="Context Helix · Sandbox",
    version="0.1.0",
    description="The attester. Deterministic, credential-less, network-less.",
)


class AttestRequest(BaseModel):
    sanctioned_sql: str
    receipt: dict[str, Any]
    claimed_value: Any = None


@api.post("/attest", tags=["attest"])
def do_attest(body: AttestRequest) -> dict:
    """Judge one receipt. A pure function; no I/O of any kind."""
    return attest(
        sanctioned_sql=body.sanctioned_sql,
        receipt=body.receipt,
        claimed_value=body.claimed_value,
    ).as_dict()


@api.get("/health", tags=["ops"])
def health() -> dict:
    return {"status": "ok", "unit": "helix-sandbox", "network": "none"}
