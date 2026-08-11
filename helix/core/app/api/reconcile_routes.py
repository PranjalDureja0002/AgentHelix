"""Mediation — the surface where a person settles what two systems disagree about.

The reconciler proposes and measures; nothing here writes meaning until somebody
decides. These routes are the door to that decision, and the drawer they feed is
mounted in **two** places — the Atlas conflict queue and the Autopilot thread —
because the same decision arrives from two directions and building it twice is
how the two drift.

Four things this surface has to show, and they are the four a reviewer actually
needs:

* **The measured number, with the query that produced it.** *"99.4% of CRM phone
  values appear in the HIS patient table"* is checkable. A confidence score
  alone is not, and a reviewer who cannot check is being asked to rubber-stamp.
* **The exceptions.** The 0.6% that did not match is where the real modelling
  question usually lives — a number change, a duplicate, a genuine second person.
* **Both sides, side by side.** Two column lists a person can read, not two ids.
* **`park` at equal weight to the rest.** A steward who cannot say *"I don't know
  yet"* will say something else, and that something else becomes a fact.

`unmeasured` is never rendered as `0%`. Zero means we looked and they share
nothing; unmeasured means we could not look, and collapsing the two turns a
question we failed to answer into a hypothesis we appear to have refuted.
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text as sqltext

from ..db.session import Principal, TenantSession
from ..errors import not_found
from ..graph import reconcile
from ..ledger import Actor
from .deps import get_principal, get_scoped

router = APIRouter(prefix="/helix/api/v1", tags=["reconciliation"])


#: What each decision means, in the words a steward would use. Served with the
#: proposal rather than hardcoded in the frontend, so the vocabulary has exactly
#: one home — the same reason the edge-type registry is a table.
DECISION_HELP: dict[str, dict[str, str]] = {
    "map": {
        "label": "Same thing — merge",
        "detail": "Creates one canonical entity above both. The source records "
                  "survive underneath, so you can still ask which system said what.",
        "weight": "This is the least reversible decision in the product.",
    },
    "keep_distinct": {
        "label": "Different things — keep apart",
        "detail": "Records that these must NOT be merged. A later run will not "
                  "raise this pair again.",
        "weight": "",
    },
    "accept_synonym": {
        "label": "Two names, one meaning",
        "detail": "Links them as synonyms so search finds one by the other. No "
                  "canonical entity is created.",
        "weight": "",
    },
    "set_system_of_record": {
        "label": "Both real — one is authoritative",
        "detail": "Both hold the fact; this one wins for the attributes you "
                  "name. Registers a drift check automatically.",
        "weight": "",
    },
    "add_mapping_rule": {
        "label": "Related by a transformation",
        "detail": "Not identical, but one derives from the other by a rule you "
                  "state.",
        "weight": "",
    },
    "reject": {
        "label": "The hypothesis is wrong",
        "detail": "Records why, so the next compile does not re-raise it.",
        "weight": "",
    },
    "park": {
        "label": "Not decidable yet",
        "detail": "Blocks nothing, guesses nothing, keeps its owner. Leaves the "
                  "active queue and stays findable.",
        "weight": "Parking is a real answer, not a failure to answer.",
    },
}


def _side(scoped: TenantSession, concept_id: uuid.UUID) -> dict[str, Any]:
    """One side of the card: what the source actually says."""
    row = scoped.session.execute(
        sqltext(
            """
            SELECT c.id, c.title, c.namespace, c.path, c.description,
                   c.frontmatter->>'resource' AS resource, c.body_md,
                   c.certification
              FROM helix_concepts c
             WHERE c.org_id = :org AND c.id = :id AND c.recorded_to IS NULL
            """
        ),
        {"org": scoped.org_id, "id": concept_id},
    ).first()
    if row is None:
        return {"id": str(concept_id), "missing": True}

    resource = row.resource or ""
    columns: list[dict[str, str]] = []
    if ":" in resource and "." in resource:
        schema, _, table = resource.split(":", 1)[1].partition(".")
        obj = scoped.session.execute(
            sqltext(
                """
                SELECT o.columns FROM helix_discovered_objects o
                  JOIN helix_connections k
                    ON k.id = o.connection_id AND k.org_id = o.org_id
                 WHERE o.org_id = :org AND o.schema_name = :s
                   AND o.object_name = :t AND k.name = :cn
                 LIMIT 1
                """
            ),
            {"org": scoped.org_id, "s": schema, "t": table,
             "cn": resource.split(":", 1)[0]},
        ).scalar()
        columns = [
            {"name": c.get("name", ""), "type": c.get("type") or c.get("data_type") or "",
             "nullable": bool(c.get("nullable", True))}
            for c in (obj or [])
        ]

    return {
        "id": str(row.id), "title": row.title, "namespace": row.namespace,
        "path": row.path, "description": row.description,
        "resource": row.resource, "certification": row.certification,
        "columns": columns,
    }


@router.get("/lakes/{lake_id}/reconciliation")
def list_proposals(
    lake_id: uuid.UUID,
    state: str | None = None,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """The conflict queue for one lake.

    Sorted by confidence, but the sort is not the point — the counts by state
    are, because a queue whose parked pile is growing faster than its decided
    pile is telling you something a ranked list hides.
    """
    rows = scoped.session.execute(
        sqltext(
            """
            SELECT p.id, p.conflict_type, p.state, p.confidence, p.measured_pct,
                   p.proposed_action, p.left_ref, p.right_ref, p.created_at,
                   p.decided_by, p.decision_reason,
                   p.evidence->>'measurement_error' AS measurement_error,
                   p.evidence->>'name_similarity'   AS name_similarity,
                   p.evidence->>'shape_similarity'  AS shape_similarity
              FROM helix_graph_proposals p
             WHERE p.org_id = :org AND p.lake_id = :lake
               AND (CAST(:state AS text) IS NULL OR p.state = CAST(:state AS text))
             ORDER BY p.state = 'proposed' DESC, p.confidence DESC NULLS LAST
            """
        ),
        {"org": scoped.org_id, "lake": lake_id, "state": state},
    ).all()

    counts = scoped.session.execute(
        sqltext(
            "SELECT state, count(*) FROM helix_graph_proposals "
            " WHERE org_id = :org AND lake_id = :lake GROUP BY state"
        ),
        {"org": scoped.org_id, "lake": lake_id},
    ).all()

    return {
        "proposals": [
            {
                "id": str(r.id), "conflict_type": r.conflict_type, "state": r.state,
                "confidence": float(r.confidence) if r.confidence is not None else None,
                # None, never 0. "We could not look" and "they share nothing"
                # are different answers and must not render the same.
                "measured_pct": float(r.measured_pct) if r.measured_pct is not None else None,
                "proposed_action": r.proposed_action,
                "left_ref": r.left_ref, "right_ref": r.right_ref,
                "created_at": r.created_at.isoformat() if r.created_at else None,
                "decided": r.decided_by is not None,
                "decision_reason": r.decision_reason,
                "measurement_error": r.measurement_error,
                "signals": {"name_similarity": r.name_similarity,
                            "shape_similarity": r.shape_similarity},
            }
            for r in rows
        ],
        "counts": {r.state: r[1] for r in counts},
        "open": sum(r[1] for r in counts if r.state == "proposed"),
    }


@router.get("/reconciliation/{proposal_id}")
def get_proposal(
    proposal_id: uuid.UUID, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """One conflict card: both sides, the evidence, and what may be done."""
    r = scoped.session.execute(
        sqltext(
            """
            SELECT p.id, p.lake_id, p.conflict_type, p.state, p.confidence,
                   p.measured_pct, p.measurement_sql, p.exceptions, p.evidence,
                   p.proposed_action, p.left_ref, p.right_ref,
                   p.left_concept_id, p.right_concept_id,
                   p.decided_by, p.decided_at, p.decision_reason
              FROM helix_graph_proposals p
             WHERE p.org_id = :org AND p.id = :id
            """
        ),
        {"org": scoped.org_id, "id": proposal_id},
    ).first()
    if r is None:
        raise not_found(message="No such reconciliation proposal.")

    evidence = r.evidence or {}
    exceptions = (r.exceptions or {}).get("items", [])

    return {
        "id": str(r.id), "lake_id": str(r.lake_id),
        "conflict_type": r.conflict_type, "state": r.state,
        "confidence": float(r.confidence) if r.confidence is not None else None,
        "measured_pct": float(r.measured_pct) if r.measured_pct is not None else None,
        # Verbatim. A reviewer who cannot re-run the query is trusting us, which
        # is the opposite of what this screen is for.
        "measurement_sql": r.measurement_sql,
        "exceptions": exceptions,
        "measurement_error": evidence.get("measurement_error"),
        "evidence": evidence,
        "proposed_action": r.proposed_action,
        "left": _side(scoped, r.left_concept_id),
        "right": _side(scoped, r.right_concept_id),
        "decided": r.decided_by is not None,
        "decided_at": r.decided_at.isoformat() if r.decided_at else None,
        "decision_reason": r.decision_reason,
        "decisions": [
            {"key": k, **DECISION_HELP[k]}
            for k in sorted(reconcile.DECISIONS, key=lambda x: (x != "park", x))
        ],
    }


class DecideBody(BaseModel):
    decision: str = Field(min_length=1, max_length=40)
    reason: str | None = Field(default=None, max_length=2000)
    #: For `set_system_of_record`: which attributes this side wins.
    attributes: list[str] = Field(default_factory=list)
    surface: str = Field(default="atlas", max_length=32)


@router.post("/reconciliation/{proposal_id}:decide")
def decide_proposal(
    proposal_id: uuid.UUID,
    body: DecideBody,
    scoped: TenantSession = Depends(get_scoped),
    principal: Principal = Depends(get_principal),
) -> dict[str, Any]:
    """Record the decision. Still writes no meaning.

    Deciding and applying are separate on purpose: UNIFY applies, and it refuses
    while any proposal in the lake is still open. That refusal is the one
    safeguard that makes all the others matter, so nothing here reaches past it.
    """
    decision_id = reconcile.decide(
        scoped, proposal_id=proposal_id, decision=body.decision,
        decided_by=principal.user_id, actor=Actor.user(principal.user_id),
        reason=body.reason, surface=body.surface,
        payload={"attributes": body.attributes} if body.attributes else None,
    )
    return {"decision_id": str(decision_id), "state": "decided",
            "concepts_written": 0,
            "note": "Recorded. Run UNIFY to apply approved decisions; it will "
                    "refuse while any proposal in this lake is still open."}


@router.post("/lakes/{lake_id}/reconciliation:unify")
def unify_lake(
    lake_id: uuid.UUID,
    scoped: TenantSession = Depends(get_scoped),
    principal: Principal = Depends(get_principal),
) -> dict[str, Any]:
    """Apply every approved decision. Refuses while anything is unresolved."""
    from ..graph.compile_stages import CompileScope, unify

    return unify(scoped, CompileScope(lake_id=lake_id),
                 actor=Actor.user(principal.user_id))
