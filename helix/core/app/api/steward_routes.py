"""Atlas verification and the Dev release — HITL gates 3 and 4.

Two gates, and the reason they are different shapes:

**Gate 3 — verification** is per concept and continuous. Every AI-authored
concept lands `uncertified`, and a steward moves it up the ladder. The rule
worth stating is the one that makes the ladder mean anything: **editing a
verified concept's content resets it to unverified**. A certificate that
survives an edit certifies the *name* of a thing rather than the thing.

**Gate 4 — Dev release** is per product and episodic. It compiles the briefing
pack, runs the readiness checks, and refuses on anything blocking. Two
distinctions carry the design:

* **Blocking checks cannot be acknowledged away.** Advisory ones can, but only
  with an explicit reason that is written to the ledger — an acknowledgement
  with no reason is a click, not a decision.
* **ERRORED is not FAILED.** A check that *could not run* is reported as its own
  state, never as a quality verdict. Letting an outage read as a failed quality
  gate teaches people to override gates.
"""
from __future__ import annotations

import hashlib
import json
import uuid
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text as sqltext

from ..db.session import TenantSession
from ..errors import not_found, self_verification_refused
from .deps import get_scoped

router = APIRouter(prefix="/helix/api/v1", tags=["steward"])


def _one(scoped: TenantSession, sql: str, **params: Any):
    return scoped.session.execute(sqltext(sql), params).first()


# --------------------------------------------------------------------------- #
#  Gate 3 — verification and certification
# --------------------------------------------------------------------------- #
class VerifyIn(BaseModel):
    concept_ids: list[uuid.UUID]
    #: `steward_verified` — a person has read it and it is right.
    #: `certified` — it has been through the fuller review the org requires.
    level: str = "steward_verified"
    note: str | None = None


@router.post("/lakes/{lake_id}/concepts:verify")
def verify_concepts(
    lake_id: uuid.UUID, body: VerifyIn, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """A steward moves concepts up the certification ladder.

    **Self-verification is structurally refused** on one's own authored change.
    This is not a preference the UI expresses — it is checked here, because the
    whole value of the ladder is that a second pair of eyes looked.
    """
    if body.level not in ("steward_verified", "certified"):
        from ..errors import invalid_action

        raise invalid_action(
            message="Certification level must be steward_verified or certified.",
            details={"given": body.level},
        )

    actor = scoped.principal.user_id
    verified: list[dict[str, Any]] = []
    refused: list[dict[str, Any]] = []

    for cid in body.concept_ids:
        row = _one(
            scoped,
            """
            SELECT id, path, title, certification, authored_by_user_id, via_autopilot
            FROM helix_concepts
            WHERE id = :c AND lake_id = :l AND recorded_to IS NULL
            """,
            c=cid,
            l=lake_id,
        )
        if row is None:
            refused.append({"id": str(cid), "reason": "not_found"})
            continue

        # The floor. A concept the acting person authored themselves cannot be
        # verified by them — and `via_autopilot` does not launder it, because an
        # Autopilot act carries the human it acted for.
        if row.authored_by_user_id and row.authored_by_user_id == actor:
            refused.append(
                {
                    "id": str(cid),
                    "path": row.path,
                    "reason": "self_verification",
                    "explanation": (
                        "You authored this concept. Verification exists so a second person "
                        "has read it; verifying your own work would make the ladder decorative."
                    ),
                }
            )
            continue

        scoped.session.execute(
            sqltext(
                """
                UPDATE helix_concepts
                   SET certification = CAST(:level AS text),
                       steward_user_id = :by,
                       -- The expiry is computed here rather than passed in, so a
                       -- caller cannot mint a certificate that never expires.
                       -- CAST is required: without it Postgres sees :level in two
                       -- different type contexts and refuses to deduce one type.
                       certification_expires_at = CASE
                           WHEN CAST(:level AS text) = 'certified'
                                THEN now() + interval '12 months'
                           ELSE certification_expires_at
                       END,
                       updated_at = now()
                 WHERE id = :c AND recorded_to IS NULL
                """
            ),
            {"c": cid, "level": body.level, "by": actor},
        )
        verified.append({"id": str(cid), "path": row.path, "certification": body.level})

    from .. import ledger

    if verified:
        ledger.write(
            scoped,
            event_type="concept.verified",
            actor=ledger.Actor(actor_type="user", actor_id=str(actor)),
            subject_kind="lake",
            subject_id=lake_id,
            lake_id=lake_id,
            payload={"level": body.level, "count": len(verified), "note": body.note},
        )
    scoped.session.commit()

    return {
        "verified": verified,
        "refused": refused,
        "note": (
            "An expired certificate drops a concept to steward_verified — it does not vanish, "
            "because the audit question is 'was this certified in March?'"
        ),
    }


class EditIn(BaseModel):
    description: str | None = None
    body_md: str | None = None
    title: str | None = None


@router.patch("/lakes/{lake_id}/concepts/{concept_id}")
def edit_concept(
    lake_id: uuid.UUID,
    concept_id: uuid.UUID,
    body: EditIn,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """Edit a concept's meaning.

    **Editing content resets certification.** This is the integrity property the
    whole ladder rests on: a certificate that survives an edit certifies the
    name of a thing rather than the thing, and the person who relied on the
    badge is then relying on a review of text that no longer exists.

    Renaming the *title* alone does not reset it — the title is a label, and
    resetting on a typo fix would train stewards to avoid tidying.
    """
    row = _one(
        scoped,
        """
        SELECT id, path, title, description, body_md, certification
        FROM helix_concepts
        WHERE id = :c AND lake_id = :l AND recorded_to IS NULL
        """,
        c=concept_id,
        l=lake_id,
    )
    if row is None:
        raise not_found(message="No such concept in this lake.")

    content_changed = (
        (body.description is not None and body.description != row.description)
        or (body.body_md is not None and body.body_md != row.body_md)
    )

    new_cert = "uncertified" if (content_changed and row.certification != "uncertified") else row.certification

    scoped.session.execute(
        sqltext(
            """
            UPDATE helix_concepts
               SET title = COALESCE(:title, title),
                   description = COALESCE(:desc, description),
                   body_md = COALESCE(:body, body_md),
                   certification = :cert,
                   authored_by_user_id = :by,
                   updated_at = now()
             WHERE id = :c AND recorded_to IS NULL
            """
        ),
        {
            "c": concept_id,
            "title": body.title,
            "desc": body.description,
            "body": body.body_md,
            "cert": new_cert,
            "by": scoped.principal.user_id,
        },
    )
    scoped.session.commit()

    return {
        "id": str(concept_id),
        "path": row.path,
        "certification": new_cert,
        "certification_reset": content_changed and row.certification != "uncertified",
        "explanation": (
            "Content changed, so certification reset to uncertified and this concept "
            "re-enters the review queue."
            if content_changed and row.certification != "uncertified"
            else "Certification unchanged."
        ),
    }


# --------------------------------------------------------------------------- #
#  Gate 4 — the Dev release
# --------------------------------------------------------------------------- #
def _readiness(scoped: TenantSession, *, lake_id: uuid.UUID, concepts: list[dict[str, Any]]) -> dict[str, Any]:
    """Run the readiness checks.

    Each check reports one of three states, and the third is the one people
    forget: `pass`, `fail` (**it ran and refused**) and `errored` (**it could not
    run**). Collapsing the last two lets an outage read as a quality verdict,
    which is how teams learn to click through gates.
    """
    checks: list[dict[str, Any]] = []

    total = len(concepts)
    described = sum(1 for c in concepts if (c.get("description") or "").strip())
    coverage = (described / total) if total else 0.0

    checks.append(
        {
            "key": "coverage.description",
            "label": "Description coverage",
            "state": "pass" if coverage >= 0.80 else "fail",
            "blocking": True,
            "measured": round(coverage, 3),
            "threshold": 0.80,
            "detail": f"{described} of {total} concepts carry a description.",
            "remediation": "Describe the remaining concepts in Atlas. A concept with no description cannot be cited usefully.",
        }
    )

    unverified = [c for c in concepts if c.get("certification") == "uncertified"]
    checks.append(
        {
            "key": "review.unverified",
            "label": "Unverified concepts",
            # Advisory at Dev: the Lake is where you build, and blocking here
            # would mean nothing could ever be tested before it was reviewed.
            "state": "pass" if not unverified else "advisory",
            "blocking": False,
            "measured": len(unverified),
            "detail": f"{len(unverified)} concept(s) have not been verified by a steward.",
            "remediation": "Verify them in Atlas. This blocks the Test freeze, not the Dev pack.",
        }
    )

    try:
        from ..graph import constraints as constraint_service

        report = constraint_service.evaluate_lake(scoped, lake_id=lake_id, persist=False)
        errors = report.get("error_count", 0)
        checks.append(
            {
                "key": "constraints",
                "label": "Type constraints",
                "state": "pass" if errors == 0 else "fail",
                "blocking": True,
                "measured": errors,
                "detail": f"{errors} constraint error(s), {report.get('warning_count', 0)} warning(s).",
                "remediation": "Fix the violating concepts — the report lists each one.",
            }
        )
    except Exception as exc:  # noqa: BLE001
        # ERRORED, not FAILED. The check could not run; that is an operational
        # fact about the platform, not a quality verdict about the product.
        checks.append(
            {
                "key": "constraints",
                "label": "Type constraints",
                "state": "errored",
                "blocking": True,
                "detail": f"The check could not run: {type(exc).__name__}.",
                "remediation": "This is a platform fault, not a quality result. Retry; if it persists, escalate to Platform Ops.",
            }
        )

    checks.append(
        {
            "key": "content.nonempty",
            "label": "Product has content",
            "state": "pass" if total > 0 else "fail",
            "blocking": True,
            "measured": total,
            "detail": f"{total} concept(s) resolved by the selector.",
            "remediation": "Compile the lake, or widen the concept selector. Publishing an empty pack succeeds and serves nothing.",
        }
    )

    blocking_failures = [c for c in checks if c["blocking"] and c["state"] in ("fail", "errored")]
    advisories = [c for c in checks if c["state"] == "advisory"]

    return {
        "checks": checks,
        "can_publish": not blocking_failures,
        "blocking_failures": [c["key"] for c in blocking_failures],
        "advisories": [c["key"] for c in advisories],
    }


@router.post("/products/{product_id}/dev-pack:compile")
def compile_dev_pack(
    product_id: uuid.UUID, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """Compile the Dev briefing pack and evaluate readiness.

    **Dev is the Lake.** This writes no version row — it resolves the product's
    selector against the lake's live meaning, hashes the result into a manifest
    digest, and records it on the product. A version is cut later, at the Test
    freeze, which is the first moment anything is frozen.
    """
    product = _one(
        scoped,
        "SELECT id, key, name, lake_id, concept_selector FROM helix_context_products WHERE id = :p",
        p=product_id,
    )
    if product is None:
        raise not_found(message="No such product.")

    rows = scoped.session.execute(
        sqltext(
            """
            SELECT c.id, c.path, c.title, c.description, c.certification, c.sensitivity,
                   nt.key AS node_type
            FROM helix_concepts c
            JOIN helix_node_type_registry nt ON nt.id = c.node_type_id
            WHERE c.lake_id = :l AND c.recorded_to IS NULL AND c.lifecycle <> 'retired'
            ORDER BY c.path
            """
        ),
        {"l": product.lake_id},
    ).all()

    concepts = [
        {
            "id": str(r.id),
            "path": r.path,
            "title": r.title,
            "description": r.description,
            "certification": r.certification,
            "sensitivity": r.sensitivity,
            "type": r.node_type,
        }
        for r in rows
    ]

    # Confidential material is excluded from the pack rather than masked into
    # it: a briefing pack is a file that gets copied, and masking travels less
    # reliably than exclusion does.
    excluded = [c for c in concepts if c["sensitivity"] in ("confidential", "pii")]
    resolved = [c for c in concepts if c["sensitivity"] not in ("confidential", "pii")]

    manifest = {
        "product": product.key,
        "lake_id": str(product.lake_id),
        "concepts": [c["path"] for c in resolved],
        "excluded": [c["path"] for c in excluded],
    }
    digest = hashlib.sha256(
        json.dumps(manifest, sort_keys=True).encode("utf-8")
    ).hexdigest()

    readiness = _readiness(scoped, lake_id=product.lake_id, concepts=resolved)
    token_estimate = sum(
        len((c.get("description") or "")) + len(c.get("title") or "") for c in resolved
    ) // 4

    scoped.session.execute(
        sqltext(
            """
            INSERT INTO helix_product_dev_packs
                (org_id, product_id, lake_id, manifest_digest, manifest, pack,
                 resolved_concept_ids, excluded_by_sensitivity, token_estimate,
                 concept_count, readiness, readiness_evaluated_at, compiled_at, compiled_by)
            VALUES (helix_current_org(), :p, :l, :d, CAST(:m AS jsonb), CAST(:pack AS jsonb),
                    CAST(:ids AS jsonb), CAST(:ex AS jsonb), :tok, :n,
                    CAST(:rd AS jsonb), now(), now(), :by)
            ON CONFLICT (org_id, product_id, manifest_digest)
            DO UPDATE SET readiness = EXCLUDED.readiness,
                          readiness_evaluated_at = now(),
                          compiled_at = now()
            """
        ),
        {
            "p": product_id,
            "l": product.lake_id,
            "d": digest,
            "m": json.dumps(manifest),
            "pack": json.dumps({"concepts": resolved}),
            "ids": json.dumps([c["id"] for c in resolved]),
            "ex": json.dumps([c["path"] for c in excluded]),
            "tok": token_estimate,
            "n": len(resolved),
            "rd": json.dumps(readiness),
            "by": scoped.principal.user_id,
        },
    )
    scoped.session.execute(
        sqltext(
            "UPDATE helix_context_products "
            "SET dev_manifest_digest = :d, dev_compiled_at = now() WHERE id = :p"
        ),
        {"p": product_id, "d": digest},
    )
    scoped.session.commit()

    return {
        "product": {"id": str(product.id), "name": product.name},
        "manifest_digest": digest[:16],
        "concept_count": len(resolved),
        "excluded_by_sensitivity": [c["path"] for c in excluded],
        "token_estimate": token_estimate,
        "readiness": readiness,
        "stage": "dev",
        "note": (
            "No version row was written. Dev is the Lake itself — a version is cut at the "
            "Test freeze, which is the first moment anything is frozen."
        ),
    }


class DevPublishIn(BaseModel):
    reason: str = Field(min_length=8)
    #: Advisory checks the operator has read and accepted. Blocking ones are
    #: absent from this contract on purpose — they cannot be acknowledged away.
    acknowledged: list[str] = Field(default_factory=list)


@router.post("/products/{product_id}:dev-publish")
def dev_publish(
    product_id: uuid.UUID, body: DevPublishIn, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """HITL gate 4 — make the Dev pack available for evaluation.

    Refuses on any blocking failure, and refuses on an unacknowledged advisory.
    The reason is mandatory and lands verbatim on the ledger entry, because an
    acknowledgement with no reason is a click rather than a decision.
    """
    product = _one(
        scoped,
        "SELECT id, key, name, lake_id, dev_manifest_digest FROM helix_context_products WHERE id = :p",
        p=product_id,
    )
    if product is None:
        raise not_found(message="No such product.")

    if not product.dev_manifest_digest:
        from ..errors import dev_pack_absent

        raise dev_pack_absent()

    pack = _one(
        scoped,
        "SELECT readiness, concept_count FROM helix_product_dev_packs "
        "WHERE product_id = :p AND manifest_digest = :d",
        p=product_id,
        d=product.dev_manifest_digest,
    )
    readiness = (pack.readiness if pack else {}) or {}
    blocking = readiness.get("blocking_failures") or []
    advisories = readiness.get("advisories") or []

    if blocking:
        from ..errors import readiness_blocked

        raise readiness_blocked(
            details={
                "blocking_failures": blocking,
                "checks": [c for c in readiness.get("checks", []) if c["key"] in blocking],
            }
        )

    unacknowledged = [a for a in advisories if a not in body.acknowledged]
    if unacknowledged:
        from ..errors import advisory_unacknowledged

        raise advisory_unacknowledged(details={"unacknowledged": unacknowledged})

    scoped.session.execute(
        sqltext(
            """
            UPDATE helix_context_products
               SET dev_published_at = now(),
                   dev_published_by = :by,
                   dev_publish_reason = :why,
                   dev_publish_acknowledged = CAST(:ack AS jsonb),
                   listing_state = 'published'
             WHERE id = :p
            """
        ),
        {
            "p": product_id,
            "by": scoped.principal.user_id,
            "why": body.reason,
            "ack": json.dumps(body.acknowledged),
        },
    )

    from .. import ledger

    ledger.write(
        scoped,
        event_type="product.dev_published",
        actor=ledger.Actor(actor_type="user", actor_id=str(scoped.principal.user_id)),
        subject_kind="context_product",
        subject_id=product_id,
        lake_id=product.lake_id,
        payload={
            "manifest_digest": product.dev_manifest_digest,
            "reason": body.reason,
            "acknowledged": body.acknowledged,
            "concept_count": pack.concept_count if pack else 0,
        },
    )
    scoped.session.commit()

    return {
        "product": {"id": str(product.id), "name": product.name},
        "stage": "dev",
        "listing_state": "published",
        "manifest_digest": product.dev_manifest_digest[:16],
        "next": "Freeze a Test candidate when this has been evaluated — that is the first version row.",
    }


@router.get("/products/{product_id}/readiness")
def get_readiness(
    product_id: uuid.UUID, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """The last evaluated readiness report for this product's Dev pack."""
    row = _one(
        scoped,
        """
        SELECT p.name, p.dev_manifest_digest, p.dev_compiled_at, p.dev_published_at,
               d.readiness, d.concept_count, d.token_estimate, d.excluded_by_sensitivity
        FROM helix_context_products p
        LEFT JOIN helix_product_dev_packs d
               ON d.product_id = p.id AND d.manifest_digest = p.dev_manifest_digest
        WHERE p.id = :p
        """,
        p=product_id,
    )
    if row is None:
        raise not_found(message="No such product.")

    return {
        "product": row.name,
        "manifest_digest": (row.dev_manifest_digest or "")[:16] or None,
        "compiled_at": row.dev_compiled_at.isoformat() if row.dev_compiled_at else None,
        "published_at": row.dev_published_at.isoformat() if row.dev_published_at else None,
        "concept_count": row.concept_count,
        "token_estimate": row.token_estimate,
        "excluded_by_sensitivity": row.excluded_by_sensitivity or [],
        "readiness": row.readiness,
    }
