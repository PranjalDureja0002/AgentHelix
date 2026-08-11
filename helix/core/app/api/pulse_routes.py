"""Pulse — freshness, and the line between data and meaning.

The tab this serves has one job: make *"data flows; meaning waits for a human"*
something an operator can watch happen, rather than a slogan in a doc.

So the numbers it returns are deliberately paired. **Flowed** and **gated** sit
next to each other, because either one alone is misleading: a high flowed count
with nothing gated looks like the platform is asleep, and a high gated count
with nothing flowing looks like it is blocking everything.

**Capture tier is reported as it is, never as `live`.** A connector polling a
watermark every five minutes is T4, and badging it `live` because the word tests
better is how a team stops trusting every other badge on the screen.
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text as sqltext

from ..db.session import Principal, TenantSession
from ..pulse import derive
from .deps import get_principal, get_scoped

router = APIRouter(prefix="/helix/api/v1", tags=["pulse"])


#: What each tier actually does, in an operator's words. Served rather than
#: hardcoded in the frontend so the honesty lives in one place.
TIERS: dict[str, dict[str, str]] = {
    "T1": {"label": "Log-based CDC", "detail": "Reads the database's own change log.",
           "latency": "seconds", "honest": "genuinely live"},
    "T2": {"label": "Trigger", "detail": "A database trigger the DBA installed and can read.",
           "latency": "seconds", "honest": "live, at the cost of a trigger on your table"},
    "T4": {"label": "Watermark polling", "detail": "Polls for rows newer than the last high-water mark.",
           "latency": "minutes", "honest": "NOT live — changes are seen at the next poll"},
    "T5": {"label": "Snapshot diff", "detail": "Compares a fresh listing against the last one.",
           "latency": "hours", "honest": "NOT live, and deletes may be invisible"},
    "T6": {"label": "Object events", "detail": "The object store notifies on write.",
           "latency": "seconds", "honest": "live for files, silent for their contents"},
}


@router.get("/lakes/{lake_id}/pulse")
def pulse_overview(
    lake_id: uuid.UUID,
    product_id: uuid.UUID | None = None,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """Freshness, capture tiers, and what the derivation loop has gated.

    **Product-scoped as a lens, not as a second capture.** A change event is one
    physical fact about a source; three products reading that source do not each
    get their own copy of it. What differs is *which* sources are in view and
    which gated items belong to whose meaning — so `product_id` filters, and the
    underlying events stay single-writer.

    The connection list used to be `WHERE k.org_id = :org` — every source in the
    organisation, on a screen titled with one lake's name. It now resolves
    through the same ladder the compile uses, so Pulse shows exactly what this
    scope actually reads.
    """
    from .product_routes import resolve_sources  # noqa: PLC0415

    rows, selection = resolve_sources(scoped, lake_id=lake_id, product_id=product_id)
    bound = selection["bound_ids"]

    connections = scoped.session.execute(
        sqltext(
            """
            SELECT k.id, k.name, k.connector_kind, k.capture_tier, k.status,
                   k.capabilities, k.last_tested_at,
                   (SELECT count(*) FROM helix_discovered_objects o
                     WHERE o.org_id = k.org_id AND o.connection_id = k.id) AS objects
              FROM helix_connections k
             WHERE k.org_id = :org AND k.id = ANY(:ids)
             ORDER BY k.name
            """
        ),
        {"org": scoped.org_id, "ids": list(bound) or [None]},
    ).all() if bound else []

    gated = scoped.session.execute(
        sqltext(
            """
            SELECT id, title, summary, state, created_at, evidence_refs
              FROM helix_review_queue_items
             WHERE org_id = :org AND lake_id = :lake AND channel = 'pulse'
               AND product_id IS NOT DISTINCT FROM :pid
             ORDER BY created_at DESC
             LIMIT 25
            """
        ),
        {"org": scoped.org_id, "lake": lake_id, "pid": product_id},
    ).all()

    return {
        "connections": [
            {
                "id": str(c.id), "name": c.name, "kind": c.connector_kind,
                "capture_tier": c.capture_tier, "status": c.status,
                "objects": c.objects,
                "capabilities": c.capabilities or {},
                # The flag teams forget, surfaced by name. A source whose
                # deletes are invisible will silently accumulate concepts
                # grounded in rows that no longer exist.
                "deletes_detectable": bool((c.capabilities or {}).get("deletes_detectable")),
                "tier_meaning": TIERS.get(c.capture_tier or "", {}),
                "last_tested_at": c.last_tested_at.isoformat() if c.last_tested_at else None,
            }
            for c in connections
        ],
        "gated": [
            {
                "id": str(g.id), "title": g.title, "summary": g.summary,
                "state": g.state,
                "created_at": g.created_at.isoformat() if g.created_at else None,
                # Named, not counted. "3 concepts affected" is a notification;
                # the list is a task somebody can act on.
                "concepts": (g.evidence_refs or {}).get("concepts", []),
                "kinds": (g.evidence_refs or {}).get("kinds", []),
                "event_count": (g.evidence_refs or {}).get("event_count"),
            }
            for g in gated
        ],
        "tiers": TIERS,
        "scope": {
            "kind": "product" if product_id else "lake",
            "sources_watched": len(bound),
            "sources_available": len(rows),
            "note": selection["note"],
        },
    }


class DeriveBody(BaseModel):
    """A batch of change events to run the loop over.

    Accepting events on the request rather than only draining a queue is what
    makes this testable and demonstrable: an operator can show a colleague the
    difference between a row change and a column change without waiting for one
    to happen.
    """

    events: list[dict[str, Any]] = Field(default_factory=list)
    dry_run: bool = True


@router.post("/lakes/{lake_id}/pulse:derive")
def run_derivation(
    lake_id: uuid.UUID,
    body: DeriveBody,
    scoped: TenantSession = Depends(get_scoped),
    principal: Principal = Depends(get_principal),
) -> dict[str, Any]:
    """Run one derivation pass. Data flows; meaning is gated to review."""
    result = derive.derive(scoped, lake_id=lake_id, events=body.events,
                           dry_run=body.dry_run)
    out = result.as_dict()
    out["dry_run"] = body.dry_run
    out["rule"] = "data flows; meaning waits for a human"
    return out


@router.get("/pulse/meaning-level-kinds")
def meaning_level_kinds() -> dict[str, Any]:
    """Which change kinds stop and ask, and why.

    Exposed because it is the platform's most consequential single decision and
    an operator is entitled to audit it — not to discover it by watching which
    changes happen to raise a task.
    """
    return {
        "meaning_level": derive.MEANING_LEVEL,
        "data_level_note": (
            "Anything not listed flows silently. A changed row is the source "
            "being the source — the graph never held that value, so nothing in "
            "it can now be wrong."
        ),
        "debounce_seconds": derive.DEBOUNCE_SECONDS,
        "max_depth": derive.MAX_DEPTH,
    }
