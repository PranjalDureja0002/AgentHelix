"""Managing the estate of robots — service accounts, grants, tokens, usage.

The consumer-facing door is `/v2`. This is the *other* side of it: where a
workspace admin registers an agent, approves it, issues a grant, and revokes
either in one click.

**Publish is not share.** Publishing changes content state — *this version is fit
to serve*. Sharing changes audience — *this named consumer may now read it*.
They are approved separately because a publish approval says nothing about who
outside may consume, and grants keep arriving over a product's whole life: a
consumer added months later cannot ride the original publish approval.

**Registration is itself approved.** The estate of robots is a governed list,
not a side effect of integration work. An agent nobody owns is an agent nobody
switches off, so the owner is verified at registration rather than at first use.

Two things this surface must never do, and does not:

* **Show a secret twice.** It is returned once, at mint. There is no endpoint
  that reads it back, because there is no stored plaintext to read.
* **Let a requester approve their own grant.** Enforced by CHECK in the
  database as well as here, because the layer that can be bypassed is always
  the one written in Python.
"""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text as sqltext

from ..db.session import Principal, TenantSession
from ..errors import HelixError, not_found
from ..gateway import identity
from .deps import get_principal, get_scoped

router = APIRouter(prefix="/helix/api/v1", tags=["consumers"])


#: Default grant lifetime by stage.
#:
#: Test is short and auto-expires at promotion: a UAT credential that outlives
#: the candidate it was testing becomes a standing key nobody remembers issuing.
#: Prod is long and renewable, because a production integration re-authenticating
#: every fortnight is an integration that will be given a longer-lived
#: workaround by whoever is on call.
DEFAULT_TTL_DAYS = {"dev": 30, "test": 14, "prod": 365}


@router.get("/consumers/scopes")
def available_scopes() -> dict[str, Any]:
    """The scope vocabulary, served so the grant form offers exactly what the
    door enforces. A frontend holding its own list drifts, and the drift shows
    up as a grant that saves cleanly and is refused at call time."""
    return {
        "scopes": [
            {"key": "answer:read", "label": "Ask questions (Mode 1)",
             "detail": "The full pipeline runs server-side and returns a cited answer."},
            {"key": "search:read", "label": "Search concepts (Mode 2)",
             "detail": "Semantic search over the product's concepts."},
            {"key": "concept:read", "label": "Read a concept (Mode 2)",
             "detail": "Fetch one concept by path."},
            {"key": "index:read", "label": "Read the index (Mode 2)",
             "detail": "The product's table of contents."},
            {"key": "traverse:read", "label": "Walk the graph (Mode 2)",
             "detail": "Follow typed relationships from a concept."},
            {"key": "data:query", "label": "Run governed SQL",
             "detail": "Read-only queries against the bound source. Deliberately "
                       "separate from asking questions — an agent that may ask is "
                       "not thereby allowed to query a customer's warehouse."},
            {"key": "feedback:write", "label": "Vote on answers",
             "detail": "The only write a consumer has. A signal, never an edit."},
        ],
        "masking_actions": [
            {"key": "allow", "detail": "Returned as-is."},
            {"key": "mask", "detail": "Partially hidden; last four characters kept."},
            {"key": "redact", "detail": "Removed entirely."},
            {"key": "generalize",
             "detail": "Reported as a band. Still answers 'is this within "
                       "policy?' without disclosing the figure — which is why "
                       "it exists separately from redact."},
            {"key": "deny", "detail": "The field is not available at all."},
        ],
        "default_ttl_days": DEFAULT_TTL_DAYS,
    }


# --------------------------------------------------------------------------- #
#  Service accounts
# --------------------------------------------------------------------------- #
@router.get("/consumers")
def list_consumers(scoped: TenantSession = Depends(get_scoped)) -> dict[str, Any]:
    """The estate of robots, with what each one may reach."""
    rows = scoped.session.execute(
        sqltext(
            """
            SELECT a.id, a.client_id, a.name, a.description, a.kind, a.status,
                   a.owner_user_id, a.approved_by, a.last_seen_at,
                   a.secret_last_four, a.created_at, a.disabled_reason,
                   (SELECT count(*) FROM helix_consumption_grants g
                     WHERE g.org_id = a.org_id AND g.service_account_id = a.id
                       AND g.state = 'active') AS grants,
                   (SELECT count(*) FROM helix_access_tokens t
                     WHERE t.org_id = a.org_id AND t.service_account_id = a.id
                       AND t.revoked_at IS NULL AND t.expires_at > now()) AS live_tokens,
                   (SELECT count(*) FROM helix_consumption_calls c
                     WHERE c.org_id = a.org_id AND c.service_account_id = a.id
                       AND c.created_at >= now() - interval '7 days') AS calls_7d
              FROM helix_service_accounts a
             WHERE a.org_id = :org
             ORDER BY a.created_at DESC
            """
        ),
        {"org": scoped.org_id},
    ).all()
    return {
        "consumers": [
            {
                "id": str(r.id), "client_id": r.client_id, "name": r.name,
                "description": r.description, "kind": r.kind, "status": r.status,
                "owner_user_id": str(r.owner_user_id) if r.owner_user_id else None,
                "approved": r.approved_by is not None,
                "secret_hint": f"…{r.secret_last_four}" if r.secret_last_four else None,
                "grants": r.grants, "live_tokens": r.live_tokens,
                "calls_7d": r.calls_7d,
                "disabled_reason": r.disabled_reason,
                "last_seen_at": r.last_seen_at.isoformat() if r.last_seen_at else None,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    }


class RegisterConsumer(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    kind: str = Field(default="agent")
    description: str | None = Field(default=None, max_length=2000)


@router.post("/consumers")
def register_consumer(
    body: RegisterConsumer,
    scoped: TenantSession = Depends(get_scoped),
    principal: Principal = Depends(get_principal),
) -> dict[str, Any]:
    """Register a robot. **The secret is returned once and never again.**"""
    account_id, client_id, secret = identity.create_service_account(
        scoped, name=body.name, owner_user_id=principal.user_id,
        kind=body.kind, description=body.description,
    )
    return {
        "id": str(account_id),
        "client_id": client_id,
        "client_secret": secret,
        "status": "pending_approval",
        # Said plainly at the only moment it can be acted on.
        "warning": (
            "This secret is shown once and is not recoverable. Store it now. "
            "If it is lost, rotate it — there is no endpoint that can read it "
            "back, because no plaintext is stored."
        ),
        "next": (
            "A workspace admin other than you must approve this account before "
            "it can obtain a token, and it needs at least one grant before a "
            "token carries any scope."
        ),
    }


@router.post("/consumers/{account_id}:approve")
def approve_consumer(
    account_id: uuid.UUID,
    scoped: TenantSession = Depends(get_scoped),
    principal: Principal = Depends(get_principal),
) -> dict[str, Any]:
    try:
        identity.approve_service_account(
            scoped, account_id=account_id, approved_by=principal.user_id)
    except identity.ConsumerDenied as exc:
        raise HelixError(code=exc.code, status=403, message=exc.message,
                         remediation=exc.remediation) from exc
    return {"id": str(account_id), "status": "active"}


class RevokeBody(BaseModel):
    reason: str = Field(min_length=1, max_length=500)


@router.post("/consumers/{account_id}:revoke")
def revoke_consumer(
    account_id: uuid.UUID, body: RevokeBody,
    scoped: TenantSession = Depends(get_scoped),
    principal: Principal = Depends(get_principal),
) -> dict[str, Any]:
    """Kill the card and every live wristband, in one transaction."""
    killed = identity.revoke_service_account(
        scoped, account_id=account_id, reason=body.reason,
        revoked_by=principal.user_id)
    return {
        "id": str(account_id), "status": "revoked",
        "tokens_invalidated": killed,
        "effect": (
            f"{killed} live token(s) were invalidated in the same transaction. "
            f"A revoke that left valid tokens behind would be a revoke in the "
            f"marketing sense only."
        ),
    }


@router.post("/consumers/{account_id}:rotate")
def rotate_secret(
    account_id: uuid.UUID,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """Issue a new secret. Live tokens keep working until they expire.

    Deliberately NOT a revocation: rotation is routine hygiene, and killing
    every token on a routine rotation teaches teams to avoid rotating. Use
    `:revoke` when the secret is believed compromised.
    """
    import secrets as _secrets

    row = scoped.session.execute(
        sqltext("SELECT id FROM helix_service_accounts "
                " WHERE org_id = :org AND id = :id"),
        {"org": scoped.org_id, "id": account_id},
    ).first()
    if row is None:
        raise not_found(message="No such service account.")

    new_secret = f"hlx_cs_{_secrets.token_urlsafe(36)}"
    scoped.session.execute(
        sqltext("UPDATE helix_service_accounts "
                "   SET secret_hash = :h, secret_last_four = :l4, "
                "       secret_rotated_at = now(), updated_at = now() "
                " WHERE org_id = :org AND id = :id"),
        {"h": identity._hash(new_secret), "l4": new_secret[-4:],
         "org": scoped.org_id, "id": account_id},
    )
    return {
        "client_secret": new_secret,
        "warning": "Shown once. Live tokens keep working until they expire — "
                   "rotation is hygiene, not revocation. Use :revoke if this "
                   "secret is believed compromised.",
    }


# --------------------------------------------------------------------------- #
#  Grants
# --------------------------------------------------------------------------- #
@router.get("/consumers/{account_id}/grants")
def list_grants(
    account_id: uuid.UUID, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    rows = scoped.session.execute(
        sqltext(
            """
            SELECT g.id, g.product_id, g.stage, g.scopes, g.masking_policy,
                   g.row_filters, g.quota_per_day, g.state, g.expires_at,
                   g.approved_by, g.requested_by, g.revoked_at,
                   g.revoked_reason, p.name AS product_name
              FROM helix_consumption_grants g
              LEFT JOIN helix_context_products p
                ON p.id = g.product_id AND p.org_id = g.org_id
             WHERE g.org_id = :org AND g.service_account_id = :sa
             ORDER BY g.created_at DESC
            """
        ),
        {"org": scoped.org_id, "sa": account_id},
    ).all()
    return {
        "grants": [
            {
                "id": str(r.id), "product_id": str(r.product_id),
                "product_name": r.product_name, "stage": r.stage,
                "scopes": r.scopes or [], "masking_policy": r.masking_policy or {},
                "row_filters": r.row_filters or [], "quota_per_day": r.quota_per_day,
                "state": r.state,
                "expires_at": r.expires_at.isoformat() if r.expires_at else None,
                "approved": r.approved_by is not None,
                "revoked_reason": r.revoked_reason,
            }
            for r in rows
        ]
    }


class GrantBody(BaseModel):
    product_id: uuid.UUID
    stage: str = Field(default="prod", pattern="^(dev|test|prod)$")
    scopes: list[str] = Field(default_factory=lambda: ["answer:read", "search:read"])
    masking_policy: dict[str, Any] = Field(default_factory=dict)
    row_filters: list[dict[str, Any]] = Field(default_factory=list)
    quota_per_day: int | None = Field(default=1000, ge=1, le=10_000_000)
    ttl_days: int | None = None


@router.post("/consumers/{account_id}/grants")
def request_grant(
    account_id: uuid.UUID, body: GrantBody,
    scoped: TenantSession = Depends(get_scoped),
    principal: Principal = Depends(get_principal),
) -> dict[str, Any]:
    """Raise a grant. Lands `pending_approval` — sharing is its own gate."""
    unknown = set(body.scopes) - identity.SCOPES
    if unknown:
        raise HelixError(
            code="consumption.unknown_scope", status=400,
            message=f"Unknown scope(s): {', '.join(sorted(unknown))}.",
            remediation=f"Valid scopes: {', '.join(sorted(identity.SCOPES))}.",
            details={"valid_scopes": sorted(identity.SCOPES)},
        )

    product = scoped.session.execute(
        sqltext("SELECT lake_id FROM helix_context_products "
                " WHERE org_id = :org AND id = :id"),
        {"org": scoped.org_id, "id": body.product_id},
    ).first()
    if product is None:
        raise not_found(message="No such context product.")

    # The grant references the REGISTRY row as well as the credential: the
    # schema pack keys grants on `consumer_id`, and the service account is the
    # credential half of that same consumer.
    consumer_id = identity.consumer_id_for(scoped, account_id)
    if consumer_id is None:
        raise not_found(
            message="That service account has no registry entry.",
            remediation="Re-register the consumer; registration writes both "
                        "the credential and the registry row.",
        )

    ttl = body.ttl_days or DEFAULT_TTL_DAYS[body.stage]
    grant_id = uuid.uuid4()
    scoped.session.execute(
        sqltext(
            """
            INSERT INTO helix_consumption_grants
                (id, org_id, service_account_id, consumer_id, product_id,
                 lake_id, stage, scopes, masking_policy, row_filters,
                 quota_per_day, state, requested_by, expires_at)
            VALUES (:id, :org, :sa, :consumer, :product, :lake, :stage,
                    CAST(:scopes AS jsonb), CAST(:mask AS jsonb),
                    CAST(:filters AS jsonb), :quota, 'pending_approval',
                    :by, :expires)
            """
        ),
        {"id": grant_id, "org": scoped.org_id, "sa": account_id,
         "consumer": consumer_id,
         "product": body.product_id, "lake": product.lake_id, "stage": body.stage,
         "scopes": json.dumps(body.scopes),
         "mask": json.dumps(body.masking_policy),
         "filters": json.dumps(body.row_filters),
         "quota": body.quota_per_day, "by": principal.user_id,
         "expires": datetime.now(UTC) + timedelta(days=ttl)},
    )
    return {
        "id": str(grant_id), "state": "pending_approval",
        "expires_at": (datetime.now(UTC) + timedelta(days=ttl)).isoformat(),
        "note": (
            "Publishing put the product on the shelf; this decides who may read "
            "it. Somebody other than you must approve it."
        ),
    }


@router.post("/grants/{grant_id}:approve")
def approve_grant(
    grant_id: uuid.UUID,
    scoped: TenantSession = Depends(get_scoped),
    principal: Principal = Depends(get_principal),
) -> dict[str, Any]:
    row = scoped.session.execute(
        sqltext("SELECT requested_by, state FROM helix_consumption_grants "
                " WHERE org_id = :org AND id = :id"),
        {"org": scoped.org_id, "id": grant_id},
    ).first()
    if row is None:
        raise not_found(message="No such grant.")
    if row.requested_by == principal.user_id:
        raise HelixError(
            code="consumption.self_approval", status=403,
            message="You cannot approve a grant you requested.",
            remediation="Sharing changes who may read a product. The first "
                        "grant to a new consumer is an approval, and a grant "
                        "that approved itself is the whole gate defeated.",
        )
    scoped.session.execute(
        sqltext("UPDATE helix_consumption_grants "
                "   SET state = 'active', approved_by = :by, approved_at = now(),"
                "       updated_at = now() "
                " WHERE org_id = :org AND id = :id"),
        {"by": principal.user_id, "org": scoped.org_id, "id": grant_id},
    )
    return {"id": str(grant_id), "state": "active"}


@router.post("/grants/{grant_id}:revoke")
def revoke_grant(
    grant_id: uuid.UUID, body: RevokeBody,
    scoped: TenantSession = Depends(get_scoped),
    principal: Principal = Depends(get_principal),
) -> dict[str, Any]:
    """Instant per-grant revoke. Live tokens narrow immediately.

    A token's scopes are frozen at mint, but its GRANTS are re-read on every
    call — so revocation takes effect on the next request rather than at the
    next token refresh. Narrowing may happen live; widening may not.
    """
    scoped.session.execute(
        sqltext("UPDATE helix_consumption_grants "
                "   SET state = 'revoked', revoked_at = now(), revoked_by = :by,"
                "       revoked_reason = :why, updated_at = now() "
                " WHERE org_id = :org AND id = :id"),
        {"by": principal.user_id, "why": body.reason,
         "org": scoped.org_id, "id": grant_id},
    )
    return {
        "id": str(grant_id), "state": "revoked",
        "effect": "Takes effect on the consumer's next call. A token's grants "
                  "are re-read every request, so revocation narrows live — "
                  "only widening waits for a new token.",
    }


# --------------------------------------------------------------------------- #
#  Usage
# --------------------------------------------------------------------------- #
@router.get("/consumers/{account_id}/usage")
def consumer_usage(
    account_id: uuid.UUID, days: int = 7,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """What this consumer actually did.

    Because every call is identified, scoped and metered, usage dashboards,
    anomaly alerts and billing fall out of data already captured rather than
    needing new instrumentation.
    """
    rows = scoped.session.execute(
        sqltext(
            """
            SELECT operation, outcome, count(*) AS n,
                   avg(latency_ms)::int AS avg_ms,
                   count(*) FILTER (WHERE feedback_vote = 'up') AS up,
                   count(*) FILTER (WHERE feedback_vote = 'down') AS down
              FROM helix_consumption_calls
             WHERE org_id = :org AND service_account_id = :sa
               AND created_at >= now() - make_interval(days => :days)
             GROUP BY operation, outcome
             ORDER BY n DESC
            """
        ),
        {"org": scoped.org_id, "sa": account_id, "days": min(days, 90)},
    ).all()

    recent = scoped.session.execute(
        sqltext(
            """
            SELECT operation, outcome, latency_ms, policy_actions,
                   feedback_vote, created_at
              FROM helix_consumption_calls
             WHERE org_id = :org AND service_account_id = :sa
             ORDER BY created_at DESC LIMIT 25
            """
        ),
        {"org": scoped.org_id, "sa": account_id},
    ).all()

    return {
        "summary": [
            {"operation": r.operation, "outcome": r.outcome, "count": r.n,
             "avg_latency_ms": r.avg_ms, "up": r.up, "down": r.down}
            for r in rows
        ],
        "recent": [
            {"operation": r.operation, "outcome": r.outcome,
             "latency_ms": r.latency_ms,
             "policy_actions": r.policy_actions or [],
             "vote": r.feedback_vote,
             "at": r.created_at.isoformat() if r.created_at else None}
            for r in recent
        ],
        "window_days": min(days, 90),
    }
