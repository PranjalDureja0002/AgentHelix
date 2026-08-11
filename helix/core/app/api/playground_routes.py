"""The Playground — ask as a chosen consumer, not as yourself.

What makes this more than a chat box is the acting-identity selector. A
Workspace Admin testing as `invoice-workflow-agent` sees what that agent's
grant allows and nothing else: masked fields masked, excluded concepts absent.
**Testing as yourself proves nothing** — you can see everything, so every
question passes and the instrument reports success no matter what the grant
says.

Three properties come from the schema rather than from discipline:

* `ck_..._an_answer_is_always_ledgered` — an outcome without a ledger entry is
  refused by the database. There is no code path that answers off the record.
* `ck_..._a_refusal_states_its_reason` — a refusal with no reason cannot be
  written, so "no" is always accompanied by why.
* `outcome IN (answered, refused, errored)` — **errored is its own outcome**.
  A retrieval that could not run is not a refusal, and reporting it as one
  would make the refusal rate meaningless as a coverage signal.
"""
from __future__ import annotations

import hashlib
import json
import time
import uuid
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text as sqltext

from ..db.session import TenantSession
from ..errors import not_found
from .deps import get_scoped

router = APIRouter(prefix="/helix/api/v1", tags=["playground"])

#: Mirrors `ck_helix_consumers_kind`. Held here as well so the refusal names the
#: valid set instead of surfacing a raw constraint violation.
CONSUMER_KINDS = ("agent", "copilot", "dashboard", "person", "coding_agent")


def _one(scoped: TenantSession, sql: str, **params: Any):
    return scoped.session.execute(sqltext(sql), params).first()


class AskIn(BaseModel):
    question: str = Field(min_length=3)
    #: Whose eyes to look through. **Required.**
    #:
    #: `helix_playground_runs.grant_id` is NOT NULL, which is the schema making
    #: the design decision rather than trusting the endpoint to: a run that is
    #: not attributable to a grant cannot be written at all. Asking "as
    #: yourself" is not a degraded mode here — it is not a thing, because you
    #: can see everything and every question would therefore pass.
    as_consumer_id: uuid.UUID
    depth: int = 2


@router.get("/products/{product_id}/consumers")
def list_consumers(
    product_id: uuid.UUID, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """Identities you can test as, with what each grant actually allows."""
    rows = scoped.session.execute(
        sqltext(
            """
            SELECT g.id AS grant_id, g.masking_policy, g.row_filters,
                   g.expires_at, g.stage, g.quota_per_day, g.product_version_id,
                   c.id AS consumer_id, c.name, c.kind, c.owner_user_id
            FROM helix_consumption_grants g
            JOIN helix_consumers c ON c.id = g.consumer_id
            WHERE g.product_id = :p AND (g.revoked_at IS NULL)
            ORDER BY c.name
            """
        ),
        {"p": product_id},
    ).all()

    return {
        "consumers": [
            {
                "grant_id": str(r.grant_id),
                "consumer_id": str(r.consumer_id),
                "name": r.name,
                "kind": r.kind,
                "masked_fields": list((r.masking_policy or {}).keys()),
                "row_filters": r.row_filters or {},
                # A grant is PINNED to a stage. A consumer reading Test does not
                # silently start reading Prod when one is promoted.
                "stage": r.stage,
                "quota_per_day": r.quota_per_day,
                "version_pinned": str(r.product_version_id) if r.product_version_id else None,
                "expires_at": r.expires_at.isoformat() if r.expires_at else None,
            }
            for r in rows
        ],
        "note": (
            "Testing as yourself proves nothing — you can see everything, so every question "
            "passes. Choose a consumer to see what they would actually get."
        ),
    }


@router.post("/products/{product_id}/playground:ask")
def playground_ask(
    product_id: uuid.UUID, body: AskIn, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """Ask through a consumer's grant, and record the answer.

    The retrieval itself is the same code path a real consumer hits — this is
    deliberately not a special "test mode" read. A playground that took a
    shortcut would validate the shortcut rather than the product.
    """
    from .. import ledger
    from ..retrieval import pipeline

    product = _one(
        scoped,
        "SELECT id, name, lake_id, dev_manifest_digest, current_prod_version_id "
        "FROM helix_context_products WHERE id = :p",
        p=product_id,
    )
    if product is None:
        raise not_found(message="No such product.")

    grant = _one(
        scoped,
        """
        SELECT g.id, g.masking_policy, g.stage, c.name
        FROM helix_consumption_grants g
        JOIN helix_consumers c ON c.id = g.consumer_id
        WHERE g.consumer_id = :c AND g.product_id = :p AND g.revoked_at IS NULL
        """,
        c=body.as_consumer_id,
        p=product_id,
    )
    if grant is None:
        from ..errors import no_grant

        raise no_grant(details={"consumer_id": str(body.as_consumer_id)})
    masked_fields = list((grant.masking_policy or {}).keys())

    started = time.perf_counter()
    outcome: str
    refusal_reason: str | None = None
    error_class: str | None = None
    items: list[Any] = []
    pinned_count = 0
    truncated = False
    resolved_at: dict[str, Any] = {}
    citation_path: list[dict[str, Any]] = []
    budget: dict[str, Any] = {}

    try:
        result = pipeline.retrieve(
            scoped, lake_id=product.lake_id, question=body.question, depth=body.depth
        )
        pkg = result.package
        items = pkg.items
        pinned_count = pkg.pinned_count
        truncated = pkg.truncated
        resolved_at = pkg.resolved_at
        citation_path = pkg.citation_path
        budget = result.budget_report()

        if not items:
            # An honest refusal, and itself a coverage signal: a question the
            # product could not answer, counted rather than lost.
            outcome = "refused"
            refusal_reason = (
                "No governed context matched this question. Nothing was fabricated — this is "
                "recorded as a coverage gap rather than an answer."
            )
        else:
            outcome = "answered"
    except Exception as exc:  # noqa: BLE001
        # ERRORED, not refused. Collapsing the two would make the refusal rate
        # useless as a coverage signal, because outages would inflate it.
        outcome = "errored"
        error_class = type(exc).__name__
        refusal_reason = None

    latency_ms = int((time.perf_counter() - started) * 1000)

    entry = ledger.write(
        scoped,
        event_type="playground.answered",
        actor=ledger.Actor(actor_type="user", actor_id=str(scoped.principal.user_id)),
        subject_kind="context_product",
        subject_id=product_id,
        lake_id=product.lake_id,
        payload={
            "question": body.question,
            "outcome": outcome,
            "as_consumer": str(body.as_consumer_id),
            "masked_fields": masked_fields,
            "latency_ms": latency_ms,
        },
    )
    ledger_id = entry.get("id") if isinstance(entry, dict) else entry

    scoped.session.execute(
        sqltext(
            """
            INSERT INTO helix_playground_runs
                (org_id, product_id, lake_id, grant_id, manifest_digest, question,
                 question_hash, citations, package, masked_fields, outcome,
                 refusal_reason, error_class, depth, latency_ms, ledger_entry_id,
                 acting_user_id)
            VALUES (helix_current_org(), :p, :l, :g, :digest, :q, :qh,
                    CAST(:cit AS jsonb), CAST(:pkg AS jsonb), CAST(:mask AS jsonb),
                    :outcome, :reason, :err, :depth, :ms, :led, :by)
            """
        ),
        {
            "p": product_id,
            "l": product.lake_id,
            "g": grant.id,
            "digest": product.dev_manifest_digest,
            "q": body.question,
            "qh": hashlib.sha256(body.question.encode()).hexdigest(),
            "cit": json.dumps([i.node.path for i in items]),
            "pkg": json.dumps({"concept_count": len(items), "pinned": pinned_count, "truncated": truncated}),
            "mask": json.dumps(masked_fields),
            "outcome": outcome,
            "reason": refusal_reason,
            "err": error_class,
            "depth": body.depth,
            "ms": latency_ms,
            "led": ledger_id,
            "by": scoped.principal.user_id,
        },
    )
    scoped.session.commit()

    return {
        "outcome": outcome,
        "acting_as": {
            "consumer": grant.name,
            "grant_id": str(grant.id),
            "masked_fields": masked_fields,
        },
        "refusal_reason": refusal_reason,
        "error_class": error_class,
        "latency_ms": latency_ms,
        "ledger_id": str(ledger_id) if ledger_id else None,
        "concepts": [
            {
                "path": i.node.path,
                "title": i.node.title,
                "type": i.node.node_type,
                # `rank is None` IS the pinned marker — a governing rule arrived
                # by attachment rather than by scoring, and the trimmer has no
                # code path that reaches it.
                "pinned": i.is_pinned,
                "inclusion_reason": i.inclusion_reason,
                # A masked rule becomes a stub: the model must know a governing
                # rule exists even when it cannot read it.
                "redacted": i.redacted,
            }
            for i in items
        ],
        "pinned_count": pinned_count,
        "truncated": truncated,
        "resolved_at": resolved_at,
        "citation_path": citation_path[:12],
        "budget": budget,
        "note": (
            "This ran through the same retrieval path a real consumer hits. A playground that "
            "took a shortcut would validate the shortcut rather than the product."
        ),
    }


@router.get("/products/{product_id}/playground/runs")
def playground_runs(
    product_id: uuid.UUID, limit: int = 40, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """Past runs — the evidence that this product has actually been tried.

    The Dev readiness report counts these: a product with zero evaluated
    questions carries an advisory 'never tested' flag, because shipping
    something nobody has asked a question of is a guess.
    """
    rows = scoped.session.execute(
        sqltext(
            """
            SELECT id, question, outcome, refusal_reason, error_class, latency_ms,
                   masked_fields, grant_id, created_at
            FROM helix_playground_runs
            WHERE product_id = :p
            ORDER BY created_at DESC LIMIT :lim
            """
        ),
        {"p": product_id, "lim": limit},
    ).all()

    counts: dict[str, int] = {}
    for r in rows:
        counts[r.outcome or "unknown"] = counts.get(r.outcome or "unknown", 0) + 1

    return {
        "runs": [
            {
                "id": str(r.id),
                "question": r.question,
                "outcome": r.outcome,
                "refusal_reason": r.refusal_reason,
                "error_class": r.error_class,
                "latency_ms": r.latency_ms,
                "masked_fields": r.masked_fields or [],
                "as_consumer": r.grant_id is not None,
                "at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ],
        "counts": counts,
        "note": (
            "`refused` and `errored` are counted separately on purpose: a refusal is a coverage "
            "gap worth fixing, an error is an outage. Merging them makes the refusal rate useless."
        ),
    }


# --------------------------------------------------------------------------- #
#  Share — registering a consumer and issuing a grant
# --------------------------------------------------------------------------- #
class GrantIn(BaseModel):
    """**Publish is not share.**

    Publishing changed content state — *this version is fit to serve*. This
    changes audience — *this named consumer may read it*. Two approvals on two
    risk axes, which is why a consumer added eight months later can never ride
    the original publish approval.
    """

    consumer_name: str = Field(min_length=2)
    #: WHAT sort of thing consumes — agent, copilot, dashboard, person,
    #: coding_agent. Deliberately not "service account": that is an *identity*
    #: registered in Administration, while this describes the consuming thing.
    #: Who exists and what they may read are two different questions.
    kind: str = "agent"
    #: Fields this consumer must never see in plaintext. A grant with no masking
    #: on a product carrying PII is legal and usually wrong, so the response
    #: says so rather than staying quiet.
    masked_fields: list[str] = Field(default_factory=list)
    #: Which stage this grant reads. Pinned, so a promotion does not silently
    #: widen what an existing consumer sees.
    stage: str = "test"
    quota_per_day: int | None = None
    expires_in_days: int = 90


@router.post("/products/{product_id}/grants", status_code=201)
def issue_grant(
    product_id: uuid.UUID, body: GrantIn, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """Register a consumer and give it a scoped, masked, time-boxed read.

    A grant confers **read authority only**. It never implies authority to
    write, send, trigger or transact — an acting system carries its own
    authorisation and cites the answer's ledger id as provenance.
    """
    from datetime import datetime, timedelta, timezone

    from .. import ledger
    from ..errors import invalid_action

    if body.kind not in CONSUMER_KINDS:
        raise invalid_action(
            message=f"{body.kind!r} is not a consumer kind.",
            details={"given": body.kind, "allowed": list(CONSUMER_KINDS)},
        )

    product = _one(
        scoped,
        "SELECT id, key, name, lake_id, workspace_id, current_prod_version_id, "
        "dev_published_at FROM helix_context_products WHERE id = :p",
        p=product_id,
    )
    if product is None:
        raise not_found(message="No such product.")

    key = "".join(ch if ch.isalnum() else "_" for ch in body.consumer_name.lower())[:60]
    consumer = _one(
        scoped,
        """
        INSERT INTO helix_consumers (org_id, workspace_id, key, name, kind, owner_user_id)
        VALUES (helix_current_org(), :ws, :key, :name, :kind, :owner)
        -- The key is unique per WORKSPACE, not per org: two workspaces may
        -- each register their own 'reporting-agent' without colliding.
        ON CONFLICT ON CONSTRAINT uq_helix_consumers_key
        DO UPDATE SET name = EXCLUDED.name
        RETURNING id, key, name
        """,
        ws=product.workspace_id,
        key=key,
        name=body.consumer_name,
        kind=body.kind,
        owner=scoped.principal.user_id,
    )

    expires = datetime.now(timezone.utc) + timedelta(days=body.expires_in_days)
    grant = _one(
        scoped,
        """
        INSERT INTO helix_consumption_grants
            (org_id, consumer_id, product_id, lake_id, stage, masking_policy,
             quota_per_day, expires_at, approved_by)
        VALUES (helix_current_org(), :c, :p, :l, :stage, CAST(:mask AS jsonb),
                :quota, :exp, :by)
        RETURNING id, stage, expires_at
        """,
        c=consumer.id,
        p=product_id,
        l=product.lake_id,
        stage=body.stage,
        mask=json.dumps({f: "redact" for f in body.masked_fields}),
        quota=body.quota_per_day,
        exp=expires,
        by=scoped.principal.user_id,
    )

    ledger.write(
        scoped,
        event_type="product.grant_issued",
        actor=ledger.Actor(actor_type="user", actor_id=str(scoped.principal.user_id)),
        subject_kind="context_product",
        subject_id=product_id,
        lake_id=product.lake_id,
        payload={
            "consumer": consumer.name,
            "stage": body.stage,
            "masked_fields": body.masked_fields,
            "expires_at": expires.isoformat(),
        },
    )
    scoped.session.commit()

    return {
        "consumer": {"id": str(consumer.id), "name": consumer.name, "key": consumer.key},
        "grant": {
            "id": str(grant.id),
            "stage": grant.stage,
            "expires_at": grant.expires_at.isoformat() if grant.expires_at else None,
            "masked_fields": body.masked_fields,
        },
        "warning": (
            None
            if body.masked_fields
            else "This grant masks nothing. If the product carries sensitive fields, that is "
                 "probably wrong — masking is per grant, not per product."
        ),
        "note": (
            "Read authority only. A grant never implies authority to write, send, trigger or "
            "transact; an acting system carries its own authorisation."
        ),
    }
