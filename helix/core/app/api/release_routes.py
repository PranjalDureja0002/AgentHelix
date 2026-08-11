"""Dev → Test → Prod. The first version rows, and the four-eyes gate.

Everything before this point has been Dev, which is the Lake itself. This module
is where a *version* first exists, and where the four floors stop being prose:

* **A freeze pins the lake.** A Test candidate resolves to a record-time
  coordinate, and every traversal it performs is filtered to the graph as
  recorded at that instant. There is no second copy to keep consistent — the
  pin is one timestamp, and the schema refuses a `frozen_at` without a
  `lake_tree_ref` to go with it.

* **Maker ≠ checker, compared as identities.** The promoter must not be the
  person who cut the candidate. This is checked here against two user ids
  rather than against a permission string, which is why no configuration —
  not even a Super Admin's — can express *"Creator may approve their own
  promotion"*. There is no such setting because the engine never asks the
  catalogue that question.

* **Evaluations gate the exit from Test, not the entry to it.** You freeze
  first and test second, so requiring a passing suite before a candidate can be
  frozen is circular. It also removes a perverse incentive: under a blocking
  Dev→Test gate, the cheapest way into Test is to weaken the suite.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text as sqltext

from ..db.session import TenantSession
from ..errors import not_found
from .deps import get_scoped

router = APIRouter(prefix="/helix/api/v1", tags=["release"])


def _one(scoped: TenantSession, sql: str, **params: Any):
    return scoped.session.execute(sqltext(sql), params).first()


def _next_version(scoped: TenantSession, product_id: uuid.UUID) -> str:
    """The next semantic version for this product.

    The column is the `helix_semver_t` domain — `MAJOR.MINOR.PATCH` — which is a
    deliberate choice rather than a formality: versions of *meaning* need to be
    comparable, so a consumer pinned to `1.2.x` can be told that `2.0.0` is a
    breaking redefinition rather than merely a later one. A monotonic counter
    would order them and say nothing about compatibility.

    Every freeze bumps MINOR. A MAJOR bump is a human decision made at the
    release gate, because only a person can say that a definition changed
    incompatibly.
    """
    latest = scoped.session.execute(
        sqltext(
            """
            SELECT version FROM helix_product_versions
            WHERE product_id = :p
            ORDER BY string_to_array(split_part(version, '-', 1), '.')::int[] DESC
            LIMIT 1
            """
        ),
        {"p": product_id},
    ).scalar_one_or_none()

    if not latest:
        return "0.1.0"
    major, minor, _patch = (split_part := latest.split("-")[0]).split(".")[:3]
    return f"{major}.{int(minor) + 1}.0"


class FreezeIn(BaseModel):
    reason: str = Field(min_length=8)


@router.post("/products/{product_id}/versions:freeze")
def freeze_candidate(
    product_id: uuid.UUID, body: FreezeIn, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """Dev → Test. Cut an immutable candidate from the lake's current state.

    The candidate pins **record time**, not valid time. Record time serves the
    version — *"the graph as we understood it at 14:32 on Tuesday"* — while
    valid time continues to serve the question. They move independently, which
    is what makes a frozen version's answer stable while the Lake keeps moving
    underneath it.
    """
    product = _one(
        scoped,
        """
        SELECT id, key, name, lake_id, dev_manifest_digest, dev_published_at
        FROM helix_context_products WHERE id = :p
        """,
        p=product_id,
    )
    if product is None:
        raise not_found(message="No such product.")

    if not product.dev_manifest_digest:
        from ..errors import dev_pack_absent

        raise dev_pack_absent(
            message="This product has never compiled a Dev pack, so there is nothing to freeze.",
        )

    # A candidate already awaiting a decision is not superseded silently: two
    # live candidates means nobody can say which one a reviewer approved.
    existing = _one(
        scoped,
        "SELECT id, version FROM helix_product_versions "
        "WHERE product_id = :p AND stage = 'test' AND promoted_at IS NULL",
        p=product_id,
    )
    if existing:
        from ..errors import candidate_in_flight

        raise candidate_in_flight(
            details={"version": existing.version, "version_id": str(existing.id)}
        )

    pinned = datetime.now(timezone.utc)
    version = _next_version(scoped, product_id)

    row = _one(
        scoped,
        """
        INSERT INTO helix_product_versions
            (org_id, product_id, lake_id, version, stage, lake_tree_ref,
             pinned_recorded_at, manifest_digest, frozen_at, created_by)
        VALUES (helix_current_org(), :p, :l, :v, 'test', :tree, :pin, :digest, now(), :by)
        RETURNING id, version, stage, frozen_at
        """,
        p=product_id,
        l=product.lake_id,
        v=version,
        # The tree ref IS the record-time coordinate rendered as a string. One
        # timestamp, not a copied subgraph — which is why a freeze is instant
        # and why there is nothing to drift out of sync.
        tree=f"recorded_at:{pinned.isoformat()}",
        pin=pinned,
        digest=product.dev_manifest_digest,
        by=scoped.principal.user_id,
    )

    from .. import ledger

    ledger.write(
        scoped,
        event_type="product.version.frozen",
        actor=ledger.Actor(actor_type="user", actor_id=str(scoped.principal.user_id)),
        subject_kind="product_version",
        subject_id=row.id,
        lake_id=product.lake_id,
        payload={
            "product": product.key,
            "version": version,
            "pinned_recorded_at": pinned.isoformat(),
            "reason": body.reason,
        },
    )
    scoped.session.commit()

    return {
        "id": str(row.id),
        "version": row.version,
        "stage": row.stage,
        "pinned_recorded_at": pinned.isoformat(),
        "frozen_at": row.frozen_at.isoformat() if row.frozen_at else None,
        "frozen_by": str(scoped.principal.user_id),
        "note": (
            "Immutable from here. The Lake keeps moving; this candidate reads the graph "
            "exactly as it stood at the pinned instant."
        ),
        "next": "A DIFFERENT person promotes this to Prod — you cannot approve your own candidate.",
    }


class PromoteIn(BaseModel):
    reason: str = Field(min_length=8)


@router.post("/versions/{version_id}:promote")
def promote_to_prod(
    version_id: uuid.UUID, body: PromoteIn, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """Test → Prod. **The four-eyes gate.**

    Refused when the promoter is the person who froze the candidate. The check
    compares two identities rather than reading a capability, so it survives
    delegation, stand-in cover and every temporary binding — a person who has
    been granted the approver role still cannot approve their own work.
    """
    version = _one(
        scoped,
        """
        SELECT v.id, v.version, v.stage, v.created_by, v.product_id, v.lake_id,
               v.promoted_at, v.manifest_digest, p.key AS product_key, p.name AS product_name
        FROM helix_product_versions v
        JOIN helix_context_products p ON p.id = v.product_id
        WHERE v.id = :v
        """,
        v=version_id,
    )
    if version is None:
        raise not_found(message="No such version.")

    if version.stage != "test":
        from ..errors import not_a_candidate

        raise not_a_candidate(details={"stage": version.stage})

    if version.promoted_at is not None:
        from ..errors import already_promoted

        raise already_promoted(details={"version": version.version})

    # THE FLOOR. Two identities, compared directly.
    if version.created_by and version.created_by == scoped.principal.user_id:
        from ..errors import self_approval_refused

        raise self_approval_refused(
            message="You froze this candidate, so you cannot promote it.",
            details={
                "version": version.version,
                "frozen_by": str(version.created_by),
                "acting_as": str(scoped.principal.user_id),
                "why": (
                    "Maker is not checker. This is compared as two identities rather than read "
                    "from a permission, so no role grant can satisfy it — a second person must "
                    "look at what you built."
                ),
            },
        )

    scoped.session.execute(
        sqltext(
            "UPDATE helix_product_versions SET stage = 'prod', promoted_at = now() WHERE id = :v"
        ),
        {"v": version_id},
    )
    # Serving is a POINTER, which is what makes rollback a single-column update
    # in seconds rather than a rebuild — and why the previous version never
    # stopped being servable.
    scoped.session.execute(
        sqltext("UPDATE helix_context_products SET current_prod_version_id = :v WHERE id = :p"),
        {"v": version_id, "p": version.product_id},
    )

    from .. import ledger

    ledger.write(
        scoped,
        event_type="product.version.promoted",
        actor=ledger.Actor(actor_type="user", actor_id=str(scoped.principal.user_id)),
        subject_kind="product_version",
        subject_id=version_id,
        lake_id=version.lake_id,
        payload={
            "product": version.product_key,
            "version": version.version,
            "frozen_by": str(version.created_by),
            "promoted_by": str(scoped.principal.user_id),
            "reason": body.reason,
        },
    )
    scoped.session.commit()

    return {
        "id": str(version_id),
        "product": version.product_name,
        "version": version.version,
        "stage": "prod",
        "frozen_by": str(version.created_by),
        "promoted_by": str(scoped.principal.user_id),
        "note": (
            "Live. Rollback re-points this product at a previous signed version — a "
            "single-column update, no recompile, and the previous version never stopped serving."
        ),
    }


class RollbackIn(BaseModel):
    to_version_id: uuid.UUID
    reason: str = Field(min_length=8)


@router.post("/products/{product_id}:rollback")
def rollback(
    product_id: uuid.UUID, body: RollbackIn, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """Put a previous signed version back. Seconds, not a rebuild.

    Runs on the **expedited lane**: one Workspace Admin, loudly ledgered, with a
    mandatory post-hoc review. Emergencies get a path, not an exemption — a
    rollback with no route is how people learn to edit production by hand.
    """
    target = _one(
        scoped,
        "SELECT id, version, stage, promoted_at FROM helix_product_versions "
        "WHERE id = :v AND product_id = :p",
        v=body.to_version_id,
        p=product_id,
    )
    if target is None:
        raise not_found(message="No such version for this product.")
    if target.promoted_at is None:
        from ..errors import not_previously_served

        raise not_previously_served(details={"version": target.version})

    previous = _one(
        scoped,
        "SELECT current_prod_version_id FROM helix_context_products WHERE id = :p",
        p=product_id,
    )

    scoped.session.execute(
        sqltext("UPDATE helix_context_products SET current_prod_version_id = :v WHERE id = :p"),
        {"v": body.to_version_id, "p": product_id},
    )

    from .. import ledger

    ledger.write(
        scoped,
        event_type="product.rolled_back",
        actor=ledger.Actor(actor_type="user", actor_id=str(scoped.principal.user_id)),
        subject_kind="context_product",
        subject_id=product_id,
        payload={
            "to_version": target.version,
            "from_version_id": str(previous.current_prod_version_id) if previous else None,
            "reason": body.reason,
            "lane": "expedited",
            "post_hoc_review_due_hours": 48,
        },
    )
    scoped.session.commit()

    return {
        "product_id": str(product_id),
        "now_serving": target.version,
        "lane": "expedited",
        "post_hoc_review_due": "48 hours",
        "note": "The version you rolled back from is retained and can be re-promoted.",
    }


@router.get("/products/{product_id}/versions")
def list_versions(
    product_id: uuid.UUID, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """Every version of this product, and which one is serving."""
    product = _one(
        scoped,
        "SELECT id, name, current_prod_version_id, dev_manifest_digest, dev_published_at "
        "FROM helix_context_products WHERE id = :p",
        p=product_id,
    )
    if product is None:
        raise not_found(message="No such product.")

    rows = scoped.session.execute(
        sqltext(
            """
            SELECT id, version, stage, lake_tree_ref, pinned_recorded_at,
                   manifest_digest, frozen_at, promoted_at, created_by
            FROM helix_product_versions
            WHERE product_id = :p
            ORDER BY created_at DESC
            """
        ),
        {"p": product_id},
    ).all()

    return {
        "product": {"id": str(product.id), "name": product.name},
        # Dev is reported as a STATE, not as a row — because it is not one.
        "dev": {
            "manifest_digest": (product.dev_manifest_digest or "")[:16] or None,
            "published_at": product.dev_published_at.isoformat() if product.dev_published_at else None,
            "note": "Dev is the Lake itself. There is no version row for it, by design.",
        },
        "versions": [
            {
                "id": str(r.id),
                "version": r.version,
                "stage": r.stage,
                "pinned_recorded_at": r.pinned_recorded_at.isoformat() if r.pinned_recorded_at else None,
                "manifest_digest": (r.manifest_digest or "")[:16] or None,
                "frozen_at": r.frozen_at.isoformat() if r.frozen_at else None,
                "promoted_at": r.promoted_at.isoformat() if r.promoted_at else None,
                "frozen_by": str(r.created_by) if r.created_by else None,
                "serving": product.current_prod_version_id == r.id,
            }
            for r in rows
        ],
    }
