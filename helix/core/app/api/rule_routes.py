"""Decision rules — asking a Business Rule what it says about *these* values.

Two questions, and the second is the one that matters:

* *"What does the room-rent policy say?"* — retrieval already answers this, and
  the caller then does the arithmetic, which means a model does the arithmetic.
* *"Evaluate this rule against these values"* — answered here, in Python, with
  the action, the band that matched, every exception checked and the authority
  chain. No model is involved and there is no code path by which one could be.

`:preview` and `:evaluate` are separate routes for one reason: the preview does
not write an evaluation row. A rule builder that recorded a receipt on every
keystroke would fill the audit log with drafts and make the real evaluations
impossible to find.
"""

from __future__ import annotations

import json
import uuid
from datetime import date
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text as sqltext

from ..db.session import Principal, TenantSession
from ..errors import not_found
from ..graph import decision_rules
from .deps import get_principal, get_scoped

router = APIRouter(prefix="/helix/api/v1", tags=["rules"])


@router.get("/rules/operators")
def operators() -> dict[str, Any]:
    """The comparisons a condition may use.

    Served so the rule builder offers exactly what the evaluator implements. A
    frontend holding its own list drifts, and the drift shows up as a rule that
    saves cleanly and refuses at evaluation.
    """
    return {
        "operators": sorted(decision_rules.OPS),
        "input_reference_prefix": decision_rules.INPUT_REF,
        "note": (
            f"A condition's value may be a literal, or "
            f"'{decision_rules.INPUT_REF}other_input' to compare against another "
            f"supplied value — which is what real rules do: room rent against "
            f"the cap, not against a constant."
        ),
    }


@router.get("/lakes/{lake_id}/rules")
def list_rules(
    lake_id: uuid.UUID,
    product_id: uuid.UUID | None = None,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """Decision rules, resolved as the same two-layer overlay as concepts.

    `helix_decision_rules` has carried `product_id` since the overlay landed;
    only this route never accepted one, so Rules was reachable at lake level
    alone. A creator who had chosen product-scoped meaning was still sent to the
    lake to author a rule, and the rule they wrote applied to every product in
    it — the opposite of what product-owned meaning means.

    **Without `product_id` this returns the shared layer only.** Returning
    every product's rules to a lake-level caller would show a Finance override
    to an HR steward as though the lake had adopted it.
    """
    rows = scoped.session.execute(
        sqltext(
            """
            SELECT r.id, r.key, r.title, r.description, r.state,
                   r.effective_from, r.effective_to, r.product_id,
                   jsonb_array_length(r.tiers) AS tier_count,
                   jsonb_array_length(r.exceptions) AS exception_count,
                   r.authority, c.path AS concept_path,
                   (SELECT count(*) FROM helix_decision_evaluations e
                     WHERE e.org_id = r.org_id AND e.rule_id = r.id) AS evaluations
              FROM helix_decision_rules r
              LEFT JOIN helix_concepts c
                ON c.id = r.concept_id AND c.org_id = r.org_id
               AND c.recorded_to IS NULL
             WHERE r.org_id = :org AND r.lake_id = :lake
               AND (r.product_id IS NULL OR r.product_id = :pid)
             ORDER BY r.state, r.title
            """
        ),
        {"org": scoped.org_id, "lake": lake_id, "pid": product_id},
    ).all()

    # Product wins over shared on the same key — the same resolution concepts
    # use, applied here so a product that deliberately disagrees about a
    # threshold sees ONE rule rather than its own beside the lake's.
    resolved: dict[str, Any] = {}
    for r in rows:
        seen = resolved.get(r.key)
        if seen is None or (r.product_id is not None and seen.product_id is None):
            resolved[r.key] = r

    return {
        "rules": [
            {
                "id": str(r.id), "key": r.key, "title": r.title,
                "description": r.description, "state": r.state,
                "effective_from": r.effective_from.isoformat(),
                "effective_to": r.effective_to.isoformat() if r.effective_to else None,
                "tier_count": r.tier_count, "exception_count": r.exception_count,
                "authority": r.authority or {}, "concept_path": r.concept_path,
                "evaluations": r.evaluations,
                # Which layer this came from, so a steward can tell an inherited
                # rule from one this product owns before they edit it.
                "scope": "product" if r.product_id else "lake",
            }
            for r in sorted(resolved.values(), key=lambda x: (x.state, x.title))
        ],
        "overlay": {
            "product_id": str(product_id) if product_id else None,
            "owned": sum(1 for r in resolved.values() if r.product_id is not None),
            "inherited": sum(1 for r in resolved.values() if r.product_id is None),
        },
    }


class RuleBody(BaseModel):
    key: str = Field(min_length=1, max_length=120)
    title: str = Field(min_length=1, max_length=300)
    concept_path: str = Field(min_length=1)
    description: str | None = None
    trigger: dict[str, Any] = Field(default_factory=dict)
    tiers: list[dict[str, Any]] = Field(default_factory=list)
    exceptions: list[dict[str, Any]] = Field(default_factory=list)
    authority: dict[str, Any] = Field(default_factory=dict)
    invokes: list[Any] = Field(default_factory=list)
    overridden_by: list[Any] = Field(default_factory=list)
    effective_from: date | None = None
    effective_to: date | None = None
    #: Draft by default. A rule that goes live on save is a rule nobody read.
    state: str = "draft"


@router.put("/lakes/{lake_id}/rules/{key}")
def upsert_rule(
    lake_id: uuid.UUID,
    key: str,
    body: RuleBody,
    product_id: uuid.UUID | None = None,
    scoped: TenantSession = Depends(get_scoped),
    principal: Principal = Depends(get_principal),
) -> dict[str, Any]:
    """Create or replace a rule. Draft unless explicitly activated.

    With `product_id`, the rule is written into that product's own layer and
    overrides the lake's rule of the same key for that product alone. Without
    it, the rule is shared and every product inherits it.
    """
    # The rule's concept resolves through the overlay too — a product-scoped
    # rule may attach to a concept the product owns and the lake has never seen.
    concept_id = scoped.session.execute(
        sqltext(
            "SELECT id FROM helix_concepts WHERE org_id = :org AND lake_id = :lake "
            "  AND path = :p AND recorded_to IS NULL "
            "  AND (product_id IS NULL OR product_id = :pid) "
            # Product layer first, so an overridden concept binds to the
            # product's own version rather than the lake's.
            "ORDER BY product_id NULLS LAST LIMIT 1"
        ),
        {"org": scoped.org_id, "lake": lake_id, "p": body.concept_path, "pid": product_id},
    ).scalar()
    if concept_id is None:
        # A rule with no concept is an orphan calculation nobody can find,
        # cite or certify — so it is refused rather than stored unattached.
        raise not_found(
            message=f"No concept at {body.concept_path!r} in this lake. A "
                    f"decision rule must make a Business Rule concept executable."
        )

    rule_id = scoped.session.execute(
        sqltext("SELECT id FROM helix_decision_rules "
                " WHERE org_id = :org AND lake_id = :lake AND key = :k"
                "   AND product_id IS NOT DISTINCT FROM :pid"),
        {"org": scoped.org_id, "lake": lake_id, "k": key, "pid": product_id},
    ).scalar() or uuid.uuid4()

    params = {
        "id": rule_id, "org": scoped.org_id, "lake": lake_id, "c": concept_id,
        "pid": product_id,
        "k": key, "t": body.title, "d": body.description,
        "tr": json.dumps(body.trigger), "ti": json.dumps(body.tiers),
        "ex": json.dumps(body.exceptions), "au": json.dumps(body.authority),
        "iv": json.dumps(body.invokes), "ob": json.dumps(body.overridden_by),
        "ef": body.effective_from or date.today(), "et": body.effective_to,
        "st": body.state, "by": principal.user_id,
    }
    scoped.session.execute(
        sqltext(
            """
            INSERT INTO helix_decision_rules
                (id, org_id, lake_id, product_id, concept_id, key, title, description,
                 trigger, tiers, exceptions, authority, invokes, overridden_by,
                 effective_from, effective_to, state, created_by)
            VALUES (:id, :org, :lake, :pid, :c, :k, :t, :d,
                    CAST(:tr AS jsonb), CAST(:ti AS jsonb), CAST(:ex AS jsonb),
                    CAST(:au AS jsonb), CAST(:iv AS jsonb), CAST(:ob AS jsonb),
                    :ef, :et, :st, :by)
            -- Matches uq_helix_decision_rules_key, which is NULLS NOT DISTINCT
            -- so a lake-level upsert still collides with itself rather than
            -- inserting a second shared rule at the same key.
            ON CONFLICT (org_id, lake_id, product_id, key) DO UPDATE SET
                title = EXCLUDED.title, description = EXCLUDED.description,
                trigger = EXCLUDED.trigger, tiers = EXCLUDED.tiers,
                exceptions = EXCLUDED.exceptions, authority = EXCLUDED.authority,
                invokes = EXCLUDED.invokes, overridden_by = EXCLUDED.overridden_by,
                effective_from = EXCLUDED.effective_from,
                effective_to = EXCLUDED.effective_to,
                state = EXCLUDED.state, updated_at = now()
            """
        ),
        params,
    )
    return {
        "id": str(rule_id),
        "key": key,
        "state": body.state,
        "scope": "product" if product_id else "lake",
    }


class EvaluateBody(BaseModel):
    inputs: dict[str, Any] = Field(default_factory=dict)
    valid_at: date | None = None


@router.post("/rules/{rule_id}:evaluate")
def evaluate_rule(
    rule_id: uuid.UUID,
    body: EvaluateBody,
    scoped: TenantSession = Depends(get_scoped),
    principal: Principal = Depends(get_principal),
) -> dict[str, Any]:
    """Evaluate and record. The result is citable and re-checkable."""
    ev = decision_rules.evaluate(
        scoped, rule_id=rule_id, inputs=body.inputs, valid_at=body.valid_at,
        record=True, evaluated_by=principal.user_id,
    )
    return ev.as_dict()


@router.post("/rules/{rule_id}:preview")
def preview_rule(
    rule_id: uuid.UUID,
    body: EvaluateBody,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """Evaluate WITHOUT recording — for the builder's live preview."""
    ev = decision_rules.evaluate(
        scoped, rule_id=rule_id, inputs=body.inputs, valid_at=body.valid_at,
        record=False,
    )
    out = ev.as_dict()
    out["recorded"] = False
    return out


@router.get("/rules/{rule_id}/evaluations")
def rule_evaluations(
    rule_id: uuid.UUID, limit: int = 25, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """The history, with the inputs each evaluation actually read.

    Stored values rather than references: a source row changes and a receipt
    must not, or *"why did it say that in March?"* becomes unanswerable.
    """
    rows = scoped.session.execute(
        sqltext(
            """
            SELECT id, inputs, valid_at, matched_tier, action, outcome,
                   exceptions_checked, explanation, created_at
              FROM helix_decision_evaluations
             WHERE org_id = :org AND rule_id = :r
             ORDER BY created_at DESC
             LIMIT :lim
            """
        ),
        {"org": scoped.org_id, "r": rule_id, "lim": min(limit, 200)},
    ).all()
    return {
        "evaluations": [
            {
                "id": str(r.id), "inputs": r.inputs, "valid_at": r.valid_at.isoformat(),
                "matched_tier": r.matched_tier, "action": r.action,
                "outcome": r.outcome, "explanation": r.explanation,
                "exceptions_checked": r.exceptions_checked,
                "at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    }
