"""Inference rules — the graph starts working for us, **explainably**.

No black-box graph ML anywhere in the trust path. Every rule is a traversal a
human can follow, and every output is a **proposed** edge or flag naming the
rule that produced it.

> **Propose-only is permanent, not a phase.** Explainability is the brand, and
> an inferred edge that goes live unasked is indistinguishable to a reader from
> one a human drew.

The database enforces this as well: an edge with ``provenance='inferred'``
cannot be ``accepted`` without a named ``accepted_by``, so a bug in this module
cannot make the graph assert something nobody agreed to.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any, Callable, Iterable

from sqlalchemy import text as sqltext

from .. import ledger
from ..db.session import TenantSession


@dataclass
class Inference:
    """One proposed fact, with the rule that produced it."""

    rule: str
    kind: str
    subject_id: uuid.UUID
    object_id: uuid.UUID | None
    edge_type: str | None
    explanation: str
    confidence: float
    evidence: dict[str, Any]


RULES: dict[str, str] = {
    "R1_impact_propagation": "Traverse the grounding closure from a change event.",
    "R2_downstream_impact": "Traverse the consumption family to dashboards, agents, products.",
    "R3_sensitivity_inheritance": "A concept derived from pii grounding cannot be public.",
    "R4_contradiction": "Two active rules constrain the same entity incompatibly.",
    "R5_gap_detection": "Entity with no metrics; table with no coverage; rule with no owner.",
    "R6_rollup_consistency": "part_of hierarchies where child metrics should aggregate.",
    "R7_duplicate_candidates": "Two concepts of one type with near-identical definitions.",
}


def detect_contradictions(
    scoped: TenantSession, *, lake_id: uuid.UUID, product_id: uuid.UUID | None = None
) -> list[Inference]:
    """**R4** — the rule that catches Basic-versus-Gross before a dispute.

    Two active Business Rules that ``govern`` or ``constrain`` the same concept
    are candidates. The real-world case this exists for: a Leave Policy that
    encashes earned leave on **Basic** and an F&F Settlement SOP written two
    years earlier by a different team that computes it on **Gross**. That
    inconsistency exists in real companies and normally surfaces only when an
    exiting employee disputes their settlement.

    Here it lands in a reviewer's queue *before* anyone exits.
    """
    rows = scoped.session.execute(
        sqltext(
            """
            SELECT a.id AS a_id, a.title AS a_title, a.body_md AS a_body,
                   b.id AS b_id, b.title AS b_title, b.body_md AS b_body,
                   t.id AS target_id, t.title AS target_title
            FROM helix_edges ea
            JOIN helix_edge_type_registry eta ON eta.id = ea.edge_type_id
            JOIN helix_concepts a ON a.id = ea.from_concept_id AND a.recorded_to IS NULL
            JOIN helix_concepts t ON t.id = ea.to_concept_id AND t.recorded_to IS NULL
            JOIN helix_edges eb ON eb.to_concept_id = ea.to_concept_id AND eb.id <> ea.id
            JOIN helix_edge_type_registry etb ON etb.id = eb.edge_type_id
            JOIN helix_concepts b ON b.id = eb.from_concept_id AND b.recorded_to IS NULL
            JOIN helix_node_type_registry nta ON nta.id = a.node_type_id
            JOIN helix_node_type_registry ntb ON ntb.id = b.node_type_id
            WHERE ea.lake_id = :lake
              AND ea.product_id IS NOT DISTINCT FROM :pid
              AND eta.key IN ('governs','constrains')
              AND etb.key IN ('governs','constrains')
              AND nta.key = 'Business Rule' AND ntb.key = 'Business Rule'
              AND a.lifecycle = 'active' AND b.lifecycle = 'active'
              AND a.id < b.id
              AND ea.recorded_to IS NULL AND eb.recorded_to IS NULL
            """
        ),
        {"lake": lake_id, "pid": product_id},
    ).all()

    out: list[Inference] = []
    for r in rows:
        conflict = _incompatible(r.a_body or "", r.b_body or "")
        if not conflict:
            continue
        out.append(
            Inference(
                rule="R4_contradiction",
                kind="contradiction",
                subject_id=r.a_id,
                object_id=r.b_id,
                edge_type="contradicts",
                explanation=(
                    f"'{r.a_title}' and '{r.b_title}' both govern "
                    f"'{r.target_title}' but appear to disagree on {conflict}."
                ),
                confidence=0.6,
                evidence={
                    "shared_target": str(r.target_id),
                    "basis": conflict,
                    "note": (
                        "Detected from opposing terms in the two rule bodies. "
                        "A human decides whether this is a genuine conflict or "
                        "two rules that apply in different circumstances."
                    ),
                },
            )
        )
    return out


#: Opposing pairs that indicate two rules computing the same thing differently.
#: Deliberately conservative: a false proposal costs a reviewer thirty seconds,
#: and a missed contradiction costs a disputed settlement.
_OPPOSING = [
    ({"basic"}, {"gross"}, "the salary base (Basic vs Gross)"),
    ({"calendar day", "calendar days"}, {"working day", "working days"}, "day counting"),
    ({"including gst", "incl gst", "inclusive of gst"},
     {"excluding gst", "excl gst", "exclusive of gst"}, "GST treatment"),
    ({"voluntary"}, {"all exits", "involuntary"}, "which exits are counted"),
]


def _incompatible(a_body: str, b_body: str) -> str | None:
    a, b = a_body.lower(), b_body.lower()
    for left, right, label in _OPPOSING:
        a_left = any(t in a for t in left)
        a_right = any(t in a for t in right)
        b_left = any(t in b for t in left)
        b_right = any(t in b for t in right)
        if (a_left and b_right and not a_right) or (a_right and b_left and not a_left):
            return label
    return None


def detect_gaps(
    scoped: TenantSession, *, lake_id: uuid.UUID, product_id: uuid.UUID | None = None
) -> list[Inference]:
    """**R5** — coverage gaps, as queue items rather than a dashboard number.

    A scorecard saying "grounding coverage 72%" is a complaint. The list of the
    28% is a tool.
    """
    rows = scoped.session.execute(
        sqltext(
            """
            SELECT c.id, c.title, c.path, nt.key AS node_type,
                   c.owner_user_id,
                   (SELECT count(*) FROM helix_edges e
                    JOIN helix_edge_type_registry et ON et.id = e.edge_type_id
                    WHERE e.from_concept_id = c.id AND e.recorded_to IS NULL
                      AND et.key IN ('grounded_in','derived_from')) AS grounding,
                   (SELECT count(*) FROM helix_edges e
                    JOIN helix_edge_type_registry et ON et.id = e.edge_type_id
                    WHERE e.to_concept_id = c.id AND e.recorded_to IS NULL
                      AND et.key = 'measures') AS measured_by
            FROM helix_concepts c
            JOIN helix_node_type_registry nt ON nt.id = c.node_type_id
            WHERE c.lake_id = :lake AND c.recorded_to IS NULL
              AND c.lifecycle = 'active'
              AND c.product_id IS NOT DISTINCT FROM :pid
            """
        ),
        {"lake": lake_id, "pid": product_id},
    ).all()

    out: list[Inference] = []
    for r in rows:
        if r.node_type == "Entity" and r.measured_by == 0:
            out.append(_gap(r, "no metric measures this entity",
                            "Nothing quantifies it, so no question about it can be answered "
                            "with a number."))
        if r.node_type in ("Metric", "Business Rule") and r.grounding == 0:
            out.append(_gap(r, "no grounding",
                            "It cites nothing, so an answer using it cannot show its source."))
        if r.node_type == "Business Rule" and r.owner_user_id is None:
            out.append(_gap(r, "no owner",
                            "Nobody is accountable for keeping it correct."))
    return out


def _gap(row, basis: str, why: str) -> Inference:
    return Inference(
        rule="R5_gap_detection", kind="gap", subject_id=row.id, object_id=None,
        edge_type=None,
        explanation=f"'{row.title or row.path}' has {basis}. {why}",
        confidence=0.9,
        evidence={"basis": basis, "node_type": row.node_type},
    )


def propose_all(
    scoped: TenantSession,
    *,
    lake_id: uuid.UUID,
    actor: ledger.Actor,
    product_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    """Run the rules and write **proposals**. Nothing here goes live.

    Edge-shaped inferences become ``proposed`` edges naming their rule;
    flag-shaped ones become review-queue items. Both wait for a human.
    """
    from .repository import write_edge

    inferences = [
        *detect_contradictions(scoped, lake_id=lake_id, product_id=product_id),
        *detect_gaps(scoped, lake_id=lake_id, product_id=product_id),
    ]

    edges_proposed = 0
    queue_items = 0

    for inf in inferences:
        if inf.edge_type and inf.object_id:
            write_edge(
                scoped, lake_id=lake_id, product_id=product_id,
                from_id=inf.subject_id, to_id=inf.object_id,
                edge_type=inf.edge_type, actor=actor,
                provenance="inferred",
                # Every inferred fact names the rule that produced it. Without
                # this an accepted edge is unexplainable a year later.
                inferred_by_rule=inf.rule,
                confidence=inf.confidence,
                properties={"explanation": inf.explanation, **inf.evidence},
            )
            edges_proposed += 1
        else:
            _enqueue(scoped, lake_id=lake_id, product_id=product_id, inference=inf)
            queue_items += 1

    ledger.write(
        scoped, event_type="inference.completed", actor=actor,
        subject_kind="lake", subject_id=lake_id, lake_id=lake_id,
        payload={"edges_proposed": edges_proposed, "queue_items": queue_items,
                 "rules": sorted({i.rule for i in inferences})},
    )

    return {
        "edges_proposed": edges_proposed,
        "queue_items": queue_items,
        "inferences": [
            {"rule": i.rule, "kind": i.kind, "explanation": i.explanation,
             "confidence": i.confidence}
            for i in inferences
        ],
        # Stated in the return value because it is the property the whole module
        # exists to preserve, and a caller should be able to assert it.
        "auto_applied": 0,
    }


def _enqueue(scoped, *, lake_id, product_id, inference: Inference) -> None:
    scoped.session.execute(
        sqltext(
            """
            INSERT INTO helix_review_queue_items
              (id, org_id, lake_id, product_id, kind, dedupe_key, subject_kind,
               subject_id, title, summary, origin_signal, channel, evidence_refs,
               confidence, state, data_class)
            VALUES (:id, :org, :lake, :pid, 'inference', :dedupe, 'concept',
                    :sid, :title, :summary, 'contradiction', 'context_edit',
                    CAST(:ev AS jsonb), :conf, 'open', 'operational_metadata')
            ON CONFLICT DO NOTHING
            """
        ),
        {
            "id": uuid.uuid4(), "org": scoped.org_id, "lake": lake_id, "pid": product_id,
            "dedupe": f"{inference.rule}:{inference.subject_id}",
            "sid": inference.subject_id,
            "title": inference.explanation[:200],
            "summary": inference.explanation,
            "ev": __import__("json").dumps(inference.evidence, default=str),
            "conf": inference.confidence,
        },
    )
