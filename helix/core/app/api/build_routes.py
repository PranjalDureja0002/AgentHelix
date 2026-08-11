"""The write surface — creating a connection, a lake and a context product.

The previous build shipped 25 read endpoints and 6 writes, none of which could
create anything. That is the whole reason the product read as hard-coded: it was
a viewer over one seeded fixture, so every screen was necessarily a screen about
the same imaginary lake.

This module is the other half. It carries the create-and-inspect path of the
core flow:

    connector catalogue -> create connection -> test -> discover
      -> create lake -> bind sources -> create product

Two rules hold throughout, and both are the point rather than decoration:

* **Read-only is measured, never asserted.** `test` attempts a write inside a
  transaction it then rolls back, and records what the source actually said. A
  checkbox labelled "read only" that nobody verified is worse than no checkbox,
  because it is believed.
* **Classification proposes; it never applies.** Discovery routes columns
  through `app.connect.classify`, whose output lands as a *suggestion* on the
  discovered object for a steward to confirm. Nothing here writes a sensitivity
  onto a concept.
"""
from __future__ import annotations

import re
import uuid
from typing import Any

from fastapi import APIRouter, Depends, Header, Request
from pydantic import BaseModel, Field
from sqlalchemy import text as sqltext

from ..connect import classify
from ..db.session import TenantSession
from ..errors import connector_unknown, key_taken, not_found, workspace_absent
from .deps import get_scoped

router = APIRouter(prefix="/helix/api/v1", tags=["build"])


# --------------------------------------------------------------------------- #
#  Helpers
# --------------------------------------------------------------------------- #
_KEY_RE = re.compile(r"[^a-z0-9]+")


def _slug(name: str) -> str:
    """A stable key from a display name.

    Keys are how a lake is referenced in a scope path and a git tree, so they
    are derived once at creation and never re-derived from a renamed label.
    """
    return _KEY_RE.sub("_", name.strip().lower()).strip("_")[:60] or "untitled"


def _one(scoped: TenantSession, sql: str, **params: Any):
    return scoped.session.execute(sqltext(sql), params).first()


#: The org's own workspace, when nothing else can name one.
#:
#: Derived rather than random, and the difference matters: the same org always
#: yields the same id, so two environments bootstrapped from the same org agree,
#: and a real control plane can reconcile against a value it can recompute
#: rather than one it has to be told.
_WORKSPACE_NS = uuid.UUID("6f1b6a2e-0d3a-5a9f-9c1e-3b7d5a2f4c88")


def bootstrap_workspace(org_id: uuid.UUID) -> uuid.UUID:
    """The workspace a fresh estate starts in."""
    return uuid.uuid5(_WORKSPACE_NS, f"helix:workspace:{org_id}")


def _resolve_workspace(scoped: TenantSession, explicit: uuid.UUID | None) -> uuid.UUID:
    """The workspace this object is created into.

    **A workspace is a control-plane entity, not a Helix table.** Helix stores
    `workspace_id` as a reference and never owns the record, which is why there
    is no `helix_workspaces` to query — organisations, domains and workspaces
    live behind `/platform/v1` on the control plane.

    Resolved in three steps, most authoritative first:

    1. An explicit value on the request, when the caller holds bindings in more
       than one workspace and has chosen.
    2. The workspace of an object already in the caller's scope. This is the
       ordinary case — a second lake goes beside the first.
    3. **A deterministic workspace derived from the org.**

    Step 3 used to be a refusal, on the reasoning that inventing an id creates a
    row the control plane has never heard of. That reasoning is right when a
    control plane exists to be asked, and wrong here: there is none, nothing in
    this product creates a workspace, and the refusal's own remediation —
    *"an administrator creates the first workspace"* — named an action that does
    not exist anywhere. The result was an estate with no lakes and no
    connections that could never acquire either. A first run and a wiped estate
    look identical to this function, and both were bricked.

    So the fallback derives instead of refusing. It is deterministic, so it is
    reproducible and reconcilable; every later object still copies it through
    step 2, so an estate never ends up with two.
    """
    if explicit is not None:
        return explicit

    row = _one(
        scoped,
        """
        SELECT workspace_id FROM helix_lakes
        UNION ALL SELECT workspace_id FROM helix_connections
        LIMIT 1
        """,
    )
    if row is not None and row.workspace_id:
        return row.workspace_id
    return bootstrap_workspace(scoped.org_id)


# --------------------------------------------------------------------------- #
#  Connectors — the registry, never a frontend constant
# --------------------------------------------------------------------------- #
@router.get("/connectors")
def list_connectors() -> dict[str, Any]:
    """What this deployment can actually connect to.

    The list is served rather than hardcoded in the UI, so a connector that is
    registered but not installed cannot be offered in a wizard that will then
    fail at the test step.
    """
    from ..connect import registry_entries

    return {"connectors": registry_entries()}


# --------------------------------------------------------------------------- #
#  Connections
# --------------------------------------------------------------------------- #
class ConnectionIn(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    connector_kind: str
    config: dict[str, Any] = Field(default_factory=dict)
    auth_method: str | None = None
    #: Secret material. Held only long enough to reach the vault seam; never
    #: stored on the connection row and never returned by any endpoint.
    secret: dict[str, Any] | None = None
    usage_scopes: list[str] | None = None
    #: Control-plane workspace. Required only when the caller holds bindings in
    #: more than one and must choose.
    workspace_id: uuid.UUID | None = None


@router.post("/connections", status_code=201)
def create_connection(
    body: ConnectionIn, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """Register a source. Creation does not imply it works — `:test` decides."""
    from ..connect import get_connector

    connector = get_connector(body.connector_kind)
    if connector is None:
        raise connector_unknown(requested=body.connector_kind)

    ws = _resolve_workspace(scoped, body.workspace_id)
    key = _slug(body.name)

    if _one(scoped, "SELECT 1 FROM helix_connections WHERE key = :k", k=key):
        raise key_taken(kind="connection", key=key)

    _caps = connector.capabilities().as_dict()

    # The secret goes to the vault seam and the row keeps only a reference.
    credential_ref = None
    if body.secret:
        from ..connect import vault

        credential_ref = vault.put(scoped, scope=f"connection:{key}", material=body.secret)

    row = _one(
        scoped,
        """
        INSERT INTO helix_connections
            (org_id, workspace_id, key, name, connector_kind, connector_version,
             auth_method, credential_ref, config, usage_scopes, capabilities,
             capture_tier, status)
        VALUES
            (helix_current_org(), :ws, :key, :name, :kind, :ver,
             :auth, :cref, CAST(:cfg AS jsonb), CAST(:scopes AS jsonb),
             CAST(:caps AS jsonb), :tier, 'draft')
        RETURNING id, key, name, connector_kind, status
        """,
        ws=ws,
        key=key,
        name=body.name,
        kind=body.connector_kind,
        ver=getattr(connector, "version", "1.0.0"),
        auth=body.auth_method,
        cref=credential_ref,
        cfg=_json(body.config),
        scopes=_json(body.usage_scopes or []),
        caps=_json(_caps),
        # The TIER CODE (T1..T6), not the human label. The label is for the UI;
        # the column is a controlled vocabulary the schema enforces.
        tier=_caps.get("capture_tier", "T5"),
    )
    scoped.session.commit()

    return {
        "id": str(row.id),
        "key": row.key,
        "name": row.name,
        "connector_kind": row.connector_kind,
        "status": row.status,
        "next": "POST /connections/{id}:test",
    }


@router.post("/connections/{connection_id}:test")
def test_connection(
    connection_id: uuid.UUID, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """Reach the source and report what it said.

    `read_only_verified` is **measured**: the connector attempts a write inside
    a transaction it rolls back, and records the refusal. A failure names its
    class and carries a copy-ready least-privilege grant script, because "could
    not connect" with no next step is a dead end rather than a diagnosis.
    """
    from ..connect import get_connector, vault

    conn = _one(
        scoped,
        "SELECT id, key, name, connector_kind, config, credential_ref "
        "FROM helix_connections WHERE id = :i",
        i=connection_id,
    )
    if conn is None:
        raise not_found(message="No such connection.")

    connector = get_connector(conn.connector_kind)
    if connector is None:
        raise connector_unknown(requested=conn.connector_kind)

    config = dict(conn.config or {})
    if conn.credential_ref:
        config |= vault.get(scoped, conn.credential_ref)

    result = connector.test(config)

    # The test row carries the full refusal envelope, not just a boolean:
    # "could not connect" with no reason_code and no remediation is a dead end
    # rather than a diagnosis, and this row is what the failure ROUTE renders.
    started = _now()
    grant_script = result.grant_script or connector.generate_grant_script(config)
    _one(
        scoped,
        """
        INSERT INTO helix_connection_tests
            (org_id, connection_id, ok, read_only_verified, failure_class,
             failure_detail, reason_code, remediation, grant_script,
             tested_by, started_at, finished_at)
        VALUES (helix_current_org(), :c, :ok, :ro, :fc,
                :detail, :rc, :rem, :gs,
                :by, :started, now())
        RETURNING id
        """,
        c=connection_id,
        ok=result.ok,
        ro=result.read_only_verified,
        fc=None if result.ok else _failure_class(result.detail),
        detail=result.detail or None,
        rc=None if result.ok else _failure_class(result.detail).upper(),
        rem=None if result.ok else _remediation_for(_failure_class(result.detail), result.detail),
        gs=None if result.ok else grant_script,
        by=scoped.principal.user_id,
        started=started,
    )
    if result.ok:
        scoped.session.execute(
            sqltext(
                "UPDATE helix_connections SET status = 'active', activated_at = now(), "
                "read_only_verified = :ro WHERE id = :i"
            ),
            {"i": connection_id, "ro": getattr(result, "read_only_verified", False)},
        )
    scoped.session.commit()

    return {
        "ok": result.ok,
        "read_only_verified": result.read_only_verified,
        "permitted_operations": result.permitted_operations,
        "detail": result.detail,
        "failure_class": None if result.ok else _failure_class(result.detail),
        "remediation": None if result.ok else _remediation_for(_failure_class(result.detail), result.detail),
        # The grant script rides on a FAILURE so the fix is one copy away.
        "grant_script": None if result.ok else grant_script,
    }


@router.post("/connections/{connection_id}:discover")
def discover_connection(
    connection_id: uuid.UUID, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """Read the source's STRUCTURE — not its rows.

    Discovery is control-plane: names, types and keys. Row counts and sampled
    values are `profile`, a separate call requiring the same elevation as
    reading a concept, because *a table named `layoff_candidates_2026` is a
    disclosure with zero rows attached*.

    Zero objects is reported as a **silent-failure warning**, never as
    "connected successfully" — an empty discovery almost always means missing
    metadata grants rather than an empty database.
    """
    from ..connect import get_connector, spi, vault

    conn = _one(
        scoped,
        "SELECT id, key, name, connector_kind, config, credential_ref "
        "FROM helix_connections WHERE id = :i",
        i=connection_id,
    )
    if conn is None:
        raise not_found(message="No such connection.")

    connector = get_connector(conn.connector_kind)
    if connector is None:
        raise connector_unknown(requested=conn.connector_kind)

    config = dict(conn.config or {})
    if conn.credential_ref:
        config |= vault.get(scoped, conn.credential_ref)

    objects = connector.discover(config)

    warning: str | None = None
    try:
        spi.check_discovery_result(objects, source_name=conn.name)
    except spi.SilentFailure as exc:
        warning = str(exc)

    # Classification is tenant-owned and PROPOSES. The rules carry no domain
    # vocabulary of their own — a shipped default domain list would be exactly
    # the hardcoding this engine exists to remove.
    # Pass the connection's own scope: a caller supplying none gets org-wide
    # rules ONLY, which is the fail-safe reading — applying a workspace's naming
    # convention to an object whose position is unknown is exactly the
    # cross-scope bleed the predicate exists to stop, and RLS will not catch it
    # because both rows belong to the same tenant.
    # A connection belongs to a WORKSPACE, not to a lake -- one source can feed
    # several lakes. The change event routes to the lake that actually derived
    # meaning from this connection, which is the lake holding a sub-ontology for
    # it. Where no lake has read this source yet there is nothing to re-derive,
    # so no event is raised: a queue entry with nothing downstream of it is
    # noise that makes the real ones harder to see.
    lakes_for_events = [
        r.lake_id for r in scoped.session.execute(
            sqltext("SELECT DISTINCT lake_id FROM helix_sub_ontologies "
                    " WHERE connection_id = :c AND lake_id IS NOT NULL"),
            {"c": connection_id},
        ).all()
    ]

    rules = classify.load_rules(scoped, scope_path=(scoped.principal.scope_paths or (None,))[0])
    names = [o.object_name for o in objects]
    prefixes = classify.configured_prefixes(rules) or classify.infer_prefixes(names)

    # What we knew BEFORE this discovery, so a structural change can be
    # detected rather than silently overwritten. Read first, because the upsert
    # below is what destroys the evidence.
    #
    # This closes a real gap: Pulse's whole gated-derivation machinery keys off
    # `helix_change_events`, and nothing on the discovery path ever emitted one.
    # A column appearing in a source therefore updated the catalogue and raised
    # NOTHING -- no drift event, no review item, no gate. The rule this platform
    # states is "data flows; meaning waits for a human", and a schema change is
    # meaning-level. It was flowing.
    previous = {
        (r.schema_name or "", r.object_name): set(
            (c or {}).get("name") for c in (r.columns or []))
        for r in scoped.session.execute(
            sqltext("SELECT schema_name, object_name, columns "
                    "  FROM helix_discovered_objects "
                    " WHERE connection_id = :c AND disappeared_at IS NULL"),
            {"c": connection_id},
        ).all()
    }
    drift: list[dict[str, Any]] = []

    stored: list[dict[str, Any]] = []
    for obj in objects:
        # Structure only. `samples` stays empty because sampled VALUES are data
        # plane and discovery is control plane — profiling them is a separate
        # call at a separate elevation.
        proposal = classify.classify_object(
            columns=obj.columns or [],
            rules=rules,
            object_name=obj.object_name,
            schema_name=getattr(obj, "schema_name", None),
        )

        key = (getattr(obj, "schema_name", None) or "", obj.object_name)
        now_cols = {(c or {}).get("name") for c in (obj.columns or [])}
        if key not in previous:
            drift.append({"entity": obj.object_name, "change": "object_added",
                          "detail": {"columns": sorted(n for n in now_cols if n)}})
        else:
            added = sorted(n for n in now_cols - previous[key] if n)
            removed = sorted(n for n in previous[key] - now_cols if n)
            if added or removed:
                drift.append({
                    "entity": obj.object_name, "change": "columns_changed",
                    "detail": {"added": added, "removed": removed},
                })

        row = _one(
            scoped,
            """
            INSERT INTO helix_discovered_objects
                (org_id, connection_id, object_kind, schema_name, object_name,
                 columns, declared_foreign_keys, first_seen_at, last_seen_at)
            VALUES
                (helix_current_org(), :c, :kind, :schema, :name,
                 CAST(:cols AS jsonb), CAST(:fks AS jsonb), now(), now())
            -- Re-discovery is CONSTANTLY re-run: on a schedule, after a drift
            -- alert, and whenever a steward re-tests. It must be idempotent, and
            -- `first_seen_at` must survive so "when did this table appear?" stays
            -- answerable. A vanished object is revived rather than duplicated.
            ON CONFLICT ON CONSTRAINT uq_helix_discovered_objects
            DO UPDATE SET last_seen_at = now(),
                          object_kind = EXCLUDED.object_kind,
                          columns = EXCLUDED.columns,
                          declared_foreign_keys = EXCLUDED.declared_foreign_keys,
                          disappeared_at = NULL
            RETURNING id
            """,
            c=connection_id,
            kind=obj.object_kind,
            schema=getattr(obj, "schema_name", None),
            name=obj.object_name,
            cols=_json(obj.columns or []),
            fks=_json(getattr(obj, "declared_foreign_keys", []) or []),
        )

        # The proposal is attached through the classification module's own
        # writer, which touches exactly two columns and nothing else. Writing
        # the suggestion inline here would put a second author on the waiting
        # room and let the two drift.
        classify.record_proposal(scoped, discovered_object_id=row.id, proposal=proposal)

        stored.append(
            {
                "id": str(row.id),
                "kind": obj.object_kind,
                "schema": getattr(obj, "schema_name", None),
                "name": obj.object_name,
                "title": classify.title_for(obj.object_name, prefixes=prefixes),
                "columns": len(obj.columns or []),
                "suggested_sensitivity": proposal.sensitivity,
                "confidence": proposal.confidence,
                "evidence": proposal.evidence[:6],
                "rules_evaluated": proposal.rules_evaluated,
            }
        )

    # Emitted BEFORE the commit, in the same transaction as the catalogue
    # update: a change event that survives while the row it describes rolls
    # back is worse than no event at all. `schema_change` is in MEANING_LEVEL,
    # so Pulse queues the derivation as `gated` and opens a review item rather
    # than running it -- data flows, meaning waits for a human.
    raised = 0
    if drift and lakes_for_events:
        from ..pulse.events import ChangeEvent, emit  # noqa: PLC0415

        raised = emit(scoped, [
            ChangeEvent(
                connection_id=connection_id,
                lake_id=lake_id,
                kind="schema_change",
                entity=d["entity"],
                op=d["change"],
                # Snapshot diff: it needs no change signal from the source at
                # all, which is why it works against every connector we have.
                capture_tier="T5",
                detail=d["detail"],
            )
            for lake_id in lakes_for_events
            for d in drift
        ])

    scoped.session.commit()

    return {
        "discovered": len(stored),
        "objects": stored,
        "inferred_prefixes": prefixes,
        "warning": warning,
        "schema_drift": drift,
        "drift_events_raised": raised,
        "note": (
            "Sensitivity here is a PROPOSAL from tenant-owned rules, awaiting a "
            "steward. Nothing has been written to a concept."
        ),
        "drift_note": (
            "A structural change is MEANING-level: it lands on the change queue "
            "and Pulse gates the derivation behind a human. The catalogue row "
            "updates either way -- what waits is the meaning, not the metadata."
            if drift else
            "No structural change since the last discovery."
        ),
    }


# --------------------------------------------------------------------------- #
#  Lakes
# --------------------------------------------------------------------------- #
class LakeIn(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str | None = None
    domain_tags: list[str] = Field(default_factory=list)
    workspace_id: uuid.UUID | None = None


@router.post("/lakes", status_code=201)
def create_lake(body: LakeIn, scoped: TenantSession = Depends(get_scoped)) -> dict[str, Any]:
    """Create a Context Lake — a project container, not an environment.

    A Lake has no stages. It is continuously curated and always current; the
    *products* built inside it are what compile, version and promote.
    """
    ws = _resolve_workspace(scoped, body.workspace_id)
    key = _slug(body.name)

    if _one(scoped, "SELECT 1 FROM helix_lakes WHERE key = :k", k=key):
        raise key_taken(kind="lake", key=key)

    # The lake hangs off the caller's own scope prefix — the binding is the
    # authority on where they may create, so it is also the right parent.
    parent = (scoped.principal.scope_paths or ("org",))[0]
    row = _one(
        scoped,
        """
        INSERT INTO helix_lakes
            (org_id, workspace_id, key, name, description, scope_path,
             domain_tags, status)
        VALUES (helix_current_org(), :ws, :key, :name, :desc,
                CAST(:scope AS ltree), CAST(:tags AS jsonb), 'active')
        RETURNING id, key, name, description, status, scope_path::text AS scope_path
        """,
        ws=ws,
        key=key,
        name=body.name,
        desc=body.description,
        scope=f"{parent}.{key}",
        tags=_json(body.domain_tags),
    )
    scoped.session.commit()

    return {
        "id": str(row.id),
        "key": row.key,
        "name": row.name,
        "description": row.description,
        "status": row.status,
        "scope_path": row.scope_path,
    }


# --------------------------------------------------------------------------- #
#  Context products
# --------------------------------------------------------------------------- #
class ProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str | None = None
    #: Which of the lake's concepts this product exposes. Empty means "all",
    #: which is a legitimate starting point for a first product.
    concept_selector: dict[str, Any] = Field(default_factory=dict)
    #: True when this product compiles meaning of its own, overlaying the
    #: lake-shared layer rather than inheriting it wholesale.
    owns_meaning_layer: bool = False


@router.post("/lakes/{lake_id}/products", status_code=201)
def create_product(
    lake_id: uuid.UUID, body: ProductIn, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """Create a Context Product inside a Lake — the curated, servable slice.

    **A product begins with no version at all.** `helix_product_versions` only
    admits `test` and `prod`, because a version starts life as a frozen Test
    candidate; Dev is the Lake itself. So "this product in Dev" is the lake's
    live meaning plus this product's selector, recorded on the product row as
    a dev manifest — never as a version row with a third stage.
    """
    lake = _one(scoped, "SELECT id, workspace_id, name FROM helix_lakes WHERE id = :l", l=lake_id)
    if lake is None:
        raise not_found(message="No such lake.")

    key = _slug(body.name)
    if _one(scoped, "SELECT 1 FROM helix_context_products WHERE key = :k", k=key):
        raise key_taken(kind="context_product", key=key)

    row = _one(
        scoped,
        """
        INSERT INTO helix_context_products
            (org_id, lake_id, workspace_id, key, name, description,
             concept_selector, owns_meaning_layer, listing_state)
        VALUES (helix_current_org(), :l, :ws, :key, :name, :desc,
                CAST(:sel AS jsonb), :owns, 'draft')
        RETURNING id, key, name, description, listing_state, owns_meaning_layer
        """,
        l=lake_id,
        ws=lake.workspace_id,
        key=key,
        name=body.name,
        desc=body.description,
        sel=_json(body.concept_selector),
        owns=body.owns_meaning_layer,
    )
    scoped.session.commit()

    return {
        "id": str(row.id),
        "key": row.key,
        "name": row.name,
        "description": row.description,
        "listing_state": row.listing_state,
        "owns_meaning_layer": row.owns_meaning_layer,
        "lake": {"id": str(lake.id), "name": lake.name},
        "stage": "dev",
        "note": (
            "Dev is the Lake itself — this product has no frozen version yet. "
            "A version is cut at the Dev→Test freeze."
        ),
    }


def _now():
    from datetime import datetime, timezone

    return datetime.now(timezone.utc)


#: Classify a connection failure into the schema's own vocabulary
#: (``FAILURE_CLASSES``: network · auth · permission · tls · quota · timeout ·
#: unknown). Every class names a DIFFERENT fix — an auth failure and a
#: permission failure look identical in a red toast and need opposite
#: responses, which is the whole reason the failure gets a route of its own
#: rather than a dismissible notification.
def _failure_class(detail: str) -> str:
    d = (detail or "").lower()
    if "password" in d or "authentication failed" in d or "role" in d and "does not exist" in d:
        return "auth"
    if "permission denied" in d or "must be owner" in d or "privilege" in d:
        return "permission"
    if "ssl" in d or "certificate" in d or "tls" in d:
        return "tls"
    if "timeout" in d or "timed out" in d:
        return "timeout"
    if "too many" in d or "quota" in d or "connection limit" in d:
        return "quota"
    if (
        "could not translate host" in d
        or "name or service not known" in d
        or "connection refused" in d
        or "connection failed" in d
        or "unsupported startup parameter" in d
    ):
        return "network"
    return "unknown"


def _remediation_for(failure_class: str, detail: str = "") -> str:
    if "unsupported startup parameter" in (detail or "").lower():
        return (
            "This server is behind a connection pooler that rejects startup "
            "parameters. Connect to the direct (non-pooled) endpoint, or remove "
            "options from the URL."
        )
    return {
        "auth": "Check the username and password. The credential is stored write-only, so re-enter it rather than trying to read it back.",
        "permission": "Run the least-privilege grant script below as a database owner, then test again.",
        "network": "The server could not be reached. Check the host, the port, and whether this deployment's egress addresses are allow-listed.",
        "timeout": "The source did not answer in time. Check firewall rules and whether the server is under load.",
        "tls": "The TLS handshake failed. Confirm the sslmode this source requires.",
        "quota": "The server refused a new connection because a limit was reached. Retry, or raise the connection limit for this user.",
        "unknown": "The source refused the connection without a recognised reason. The detail line carries exactly what it said.",
    }.get(failure_class, "See the detail line for what the source reported.")


def _json(value: Any) -> str:
    import json

    return json.dumps(value)


# --------------------------------------------------------------------------- #
#  Reads the Catalogue renders from
# --------------------------------------------------------------------------- #
@router.get("/connections", tags=["build"])
def list_connections(
    status: str | None = None,
    connector_kind: str | None = None,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """Every bound source, with its LAST TEST beside it.

    The test result rides on the row rather than sitting a click away, because
    the two questions an operator opens this board to ask — *is it reachable*
    and *is it genuinely read-only* — are both answers from the last test, and
    a board that makes you open each row to find out is a list, not a board.
    """
    clauses, params = ["1=1"], {}
    if status:
        clauses.append("c.status = :st")
        params["st"] = status
    if connector_kind:
        clauses.append("c.connector_kind = :ck")
        params["ck"] = connector_kind

    rows = scoped.session.execute(
        sqltext(
            f"""
            SELECT c.id, c.key, c.name, c.connector_kind, c.connector_version,
                   c.status, c.capture_tier, c.read_only_verified, c.auth_method,
                   c.capabilities, c.config, c.activated_at, c.paused_at,
                   c.paused_reason, c.credential_ref IS NOT NULL AS has_credential,
                   (SELECT count(*) FROM helix_discovered_objects o
                     WHERE o.connection_id = c.id AND o.disappeared_at IS NULL) AS objects,
                   t.ok            AS last_test_ok,
                   t.read_only_verified AS last_test_read_only,
                   t.failure_class AS last_test_failure_class,
                   t.remediation   AS last_test_remediation,
                   t.finished_at   AS last_tested_at
            FROM helix_connections c
            LEFT JOIN LATERAL (
                SELECT ok, read_only_verified, failure_class, remediation, finished_at
                FROM helix_connection_tests
                WHERE connection_id = c.id
                ORDER BY created_at DESC LIMIT 1
            ) t ON TRUE
            WHERE {' AND '.join(clauses)}
            ORDER BY c.name
            """
        ),
        params,
    ).all()

    return {
        "connections": [
            {
                "id": str(r.id),
                "key": r.key,
                "name": r.name,
                "connector_kind": r.connector_kind,
                "connector_version": r.connector_version,
                "status": r.status,
                "capture_tier": r.capture_tier,
                "read_only_verified": r.read_only_verified,
                "auth_method": r.auth_method,
                "capabilities": r.capabilities or {},
                "schemas": (r.config or {}).get("schemas", []),
                "has_credential": r.has_credential,
                "objects": r.objects,
                "activated_at": r.activated_at.isoformat() if r.activated_at else None,
                "paused_at": r.paused_at.isoformat() if r.paused_at else None,
                "paused_reason": r.paused_reason,
                "last_test": (
                    None
                    if r.last_test_ok is None
                    else {
                        "ok": r.last_test_ok,
                        "read_only_verified": r.last_test_read_only,
                        "failure_class": r.last_test_failure_class,
                        "remediation": r.last_test_remediation,
                        "at": r.last_tested_at.isoformat() if r.last_tested_at else None,
                    }
                ),
            }
            for r in rows
        ]
    }


@router.get("/connections/{connection_id}", tags=["build"])
def get_connection(
    connection_id: uuid.UUID,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """One source, with its full test history and its non-secret configuration.

    The board answers *is it up*. This answers the two questions that follow —
    *what does it hold* and *has it been reliable* — and the second one needs
    history rather than a latest row: a source that has failed four times this
    week and passed once is not the same source as one that has always passed,
    and the board cannot tell them apart.

    **The configuration is filtered, not trusted to be clean.** Connection
    config is a free-form JSON column that connectors write, so anything
    key-shaped is dropped on the way out rather than on the way in — a
    connector added later cannot leak a secret through this route by storing it
    under a name nobody thought to exclude here.
    """
    row = _one(
        scoped,
        """
        SELECT c.id, c.key, c.name, c.connector_kind, c.connector_version,
               c.status, c.capture_tier, c.read_only_verified, c.auth_method,
               c.capabilities, c.config, c.activated_at, c.paused_at,
               c.paused_reason, c.created_at,
               c.credential_ref IS NOT NULL AS has_credential,
               (SELECT count(*) FROM helix_discovered_objects o
                 WHERE o.connection_id = c.id AND o.disappeared_at IS NULL) AS objects
        FROM helix_connections c
        WHERE c.id = :i
        """,
        i=connection_id,
    )
    if row is None:
        raise not_found(message="No such connection.")

    tests = scoped.session.execute(
        sqltext(
            """
            SELECT id, ok, read_only_verified, failure_class, failure_detail,
                   reason_code, remediation, grant_script, latency_ms,
                   server_version, started_at, finished_at
            FROM helix_connection_tests
            WHERE connection_id = :c
            ORDER BY created_at DESC
            LIMIT 20
            """
        ),
        {"c": connection_id},
    ).all()

    # What a compile made of this source. Shown here because it is the honest
    # answer to "can I delete this?" — and the delete button lives on this page.
    derived = scoped.session.execute(
        sqltext(
            """
            SELECT s.namespace, l.name AS lake, l.id AS lake_id
              FROM helix_sub_ontologies s
              JOIN helix_lakes l ON l.org_id = s.org_id AND l.id = s.lake_id
             WHERE s.org_id = helix_current_org() AND s.connection_id = :c
             ORDER BY l.name, s.namespace
            """
        ),
        {"c": connection_id},
    ).mappings().all()

    return {
        "id": str(row.id),
        "key": row.key,
        "name": row.name,
        "connector_kind": row.connector_kind,
        "connector_version": row.connector_version,
        "status": row.status,
        "capture_tier": row.capture_tier,
        "read_only_verified": row.read_only_verified,
        "auth_method": row.auth_method,
        "capabilities": row.capabilities or {},
        "config": _public_config(row.config),
        "has_credential": row.has_credential,
        "objects": row.objects,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "activated_at": row.activated_at.isoformat() if row.activated_at else None,
        "paused_at": row.paused_at.isoformat() if row.paused_at else None,
        "paused_reason": row.paused_reason,
        "compiled_into": [
            {"namespace": d["namespace"], "lake": d["lake"], "lake_id": str(d["lake_id"])}
            for d in derived
        ],
        "tests": [
            {
                "id": str(t.id),
                "ok": t.ok,
                "read_only_verified": t.read_only_verified,
                "failure_class": t.failure_class,
                "failure_detail": t.failure_detail,
                "reason_code": t.reason_code,
                "remediation": t.remediation,
                # The single most useful artefact a failed permission test can
                # produce, so it rides on the row rather than a second fetch.
                "grant_script": t.grant_script,
                "latency_ms": t.latency_ms,
                "server_version": t.server_version,
                "at": t.finished_at.isoformat() if t.finished_at else None,
            }
            for t in tests
        ],
    }


#: Config keys whose VALUE is a secret. Matched as substrings on a lowercased
#: key, so `aws_secret_access_key` and `sasl_password` are both caught.
_SECRETISH = ("password", "secret", "token", "key", "credential", "passphrase", "sas", "dsn")


def _public_config(config: dict[str, Any] | None) -> dict[str, Any]:
    """Configuration with anything secret-shaped removed.

    An **allow-nothing-that-looks-like-a-secret** filter rather than a list of
    known-safe keys, because the failure modes are not symmetrical: omitting a
    harmless field from a display is a cosmetic bug, and including a credential
    is a disclosure. Secrets are supposed to live in the vault and be referenced
    by `credential_ref` — this exists for the connector that ignores that.
    """
    out: dict[str, Any] = {}
    for k, v in (config or {}).items():
        low = str(k).lower()
        if any(s in low for s in _SECRETISH):
            continue
        # A connection string carries its own password inline, so the whole
        # value goes rather than an attempt to rewrite it.
        if isinstance(v, str) and "://" in v and "@" in v:
            continue
        out[k] = v
    return out


@router.get("/connections/{connection_id}/objects", tags=["build"])
def list_discovered_objects(
    connection_id: uuid.UUID,
    limit: int = 500,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """What discovery found, with each classification PROPOSAL and its evidence.

    `suggested_sensitivity` is rendered as a suggestion awaiting a steward, never
    as a fact. The evidence travels with it so the steward can see *which rule
    fired on which column and why* rather than being asked to trust a label.
    """
    rows = scoped.session.execute(
        sqltext(
            """
            SELECT id, object_kind, schema_name, object_name, columns,
                   declared_foreign_keys, suggested_sensitivity,
                   classification_evidence, first_seen_at, last_seen_at,
                   disappeared_at
            FROM helix_discovered_objects
            WHERE connection_id = :c AND disappeared_at IS NULL
            ORDER BY schema_name NULLS FIRST, object_name
            LIMIT :lim
            """
        ),
        {"c": connection_id, "lim": limit},
    ).all()

    return {
        "objects": [
            {
                "id": str(r.id),
                "kind": r.object_kind,
                "schema": r.schema_name,
                "name": r.object_name,
                "columns": r.columns or [],
                "foreign_keys": r.declared_foreign_keys or [],
                "suggested_sensitivity": r.suggested_sensitivity,
                "evidence": (r.classification_evidence or {}).get("evidence", []),
                "confidence": (r.classification_evidence or {}).get("confidence"),
                "first_seen_at": r.first_seen_at.isoformat() if r.first_seen_at else None,
            }
            for r in rows
        ],
        "note": (
            "Sensitivity is a proposal from tenant-owned rules. A steward "
            "confirms it in Atlas; nothing here has been written to a concept."
        ),
    }


# --------------------------------------------------------------------------- #
#  Autopilot — drafting a plan from the real discovered schema
# --------------------------------------------------------------------------- #
class DraftPlanIn(BaseModel):
    thread_id: uuid.UUID
    #: Which bound sources this compile reads. Empty means every source bound
    #: to the lake's workspace — the ordinary case for a first plan.
    connection_ids: list[uuid.UUID] | None = None
    #: `lake` writes the shared meaning layer; `product` writes a product-owned
    #: overlay that wins over the shared layer on the same path.
    compile_scope: str = "lake"
    target_product_id: uuid.UUID | None = None


@router.post("/lakes/{lake_id}/autopilot/plan:draft", tags=["autopilot"])
def draft_plan(
    lake_id: uuid.UUID,
    body: DraftPlanIn,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """Draft a Composition Plan grounded in what discovery actually found.

    **Nothing here is generic.** The items come from the customer's own object
    names, declared foreign keys and classification proposals, so the same code
    produces a lending plan, a claims plan or a clinical plan without knowing
    which it is looking at.

    The plan is an artefact, not a chat message: versioned, diffable, and
    approvable. Nothing executes until a human approves it.
    """
    from .. import ledger
    from ..autopilot import compose, plan as plan_service

    lake = _one(scoped, "SELECT id, name FROM helix_lakes WHERE id = :l", l=lake_id)
    if lake is None:
        raise not_found(message="No such lake.")

    # Same precedence as the compile itself — caller, then the product's own
    # selection, then every active source. A plan drafted from a wider set than
    # the compile will read produces items for objects that never arrive, and
    # the mismatch surfaces as a plan whose promises quietly go unmet.
    from .product_routes import scope_connection_ids  # noqa: PLC0415

    connection_ids = body.connection_ids or scope_connection_ids(
        scoped,
        lake_id=lake_id,
        product_id=body.target_product_id if body.compile_scope == "product" else None,
    )

    drafted = compose.draft_plan_items(
        scoped,
        lake_id=lake_id,
        connection_ids=connection_ids,
        brief=_latest_brief(scoped, body.thread_id),
        # So the naming pass sees the vocabulary THIS product adopted, rather
        # than the lake's — the whole point of a product-owned meaning layer.
        product_id=body.target_product_id if body.compile_scope == "product" else None,
    )

    if not drafted["items"]:
        # Compiling nothing successfully is the worst available outcome,
        # because it looks like a pass. Refuse loudly instead.
        from ..errors import plan_empty

        raise plan_empty(
            details={
                "connections_considered": len(connection_ids),
                "hint": (
                    "Run discovery on at least one active connection first — a plan is derived "
                    "from discovered structure, and there is none yet."
                ),
            }
        )

    result = plan_service.draft(
        scoped,
        thread_id=body.thread_id,
        lake_id=lake_id,
        items=drafted["items"],
        actor=ledger.Actor(actor_type="user", actor_id=str(scoped.principal.user_id)),
        will_not_do=drafted["will_not_do"],
        open_questions=drafted["open_questions"],
        reconciliation_findings=drafted["reconciliation_findings"],
        compile_scope=body.compile_scope,
        target_product_id=body.target_product_id,
        summary=drafted["summary"],
    )
    scoped.session.commit()
    return result


def _latest_brief(scoped: TenantSession, thread_id: uuid.UUID) -> dict[str, Any] | None:
    row = _one(
        scoped,
        """
        SELECT intent_summary, synonyms, exclusions, sensitivity_directives
        FROM helix_autopilot_briefs WHERE thread_id = :t
        ORDER BY version DESC LIMIT 1
        """,
        t=thread_id,
    )
    if row is None:
        return None
    return {
        "prose": row.intent_summary,
        "structured": {
            "synonyms": row.synonyms or [],
            "exclusions": row.exclusions or [],
            "sensitivity_directives": row.sensitivity_directives or [],
        },
    }


#: Everything that hangs off a connection, in an order that respects the keys.
#: Written out rather than relying on ON DELETE CASCADE, because these FKs
#: deliberately do not cascade — a source disappearing must not silently take
#: its discovery history with it unless somebody asked for that.
_CONNECTION_CHILDREN = (
    "helix_schema_drift_events",
    "helix_freshness_slos",
    "helix_capture_watermarks",
    "helix_change_events",
    "helix_connection_tests",
    "helix_discovered_objects",
)


@router.delete("/connections/{connection_id}")
def delete_connection(
    connection_id: uuid.UUID,
    force: bool = False,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """Remove a source, its discovery history, and its stored credential.

    **Refused by default once a compile has read it.** A source that produced
    concepts is the answer to *"which system said this?"*, and that question is
    asked precisely when somebody is disputing a number. Deleting the connection
    leaves the concepts in place with their provenance pointing at nothing —
    they still look grounded, and the grounding is gone.

    So the refusal names what was derived, and `force=true` is the deliberate
    override for the case the operator actually means: tearing down a fixture,
    or removing a source connected in error.

    **The credential is destroyed either way**, through the vault seam. A key
    whose connection no longer exists is a secret nobody is managing.
    """
    from .. import ledger  # noqa: PLC0415
    from ..connect import vault  # noqa: PLC0415
    from ..errors import invalid_action  # noqa: PLC0415

    conn = _one(
        scoped,
        "SELECT id, key, name, connector_kind, credential_ref "
        "FROM helix_connections WHERE id = :i",
        i=connection_id,
    )
    if conn is None:
        raise not_found(message="No such connection.")

    derived = scoped.session.execute(
        sqltext(
            """
            SELECT s.namespace, l.name AS lake
              FROM helix_sub_ontologies s
              JOIN helix_lakes l ON l.org_id = s.org_id AND l.id = s.lake_id
             WHERE s.org_id = helix_current_org() AND s.connection_id = :c
             ORDER BY l.name, s.namespace
            """
        ),
        {"c": connection_id},
    ).mappings().all()

    if derived and not force:
        raise invalid_action(
            message=(
                f"{conn.name} has been compiled into "
                f"{len(derived)} namespace{'' if len(derived) == 1 else 's'}. "
                f"Deleting it would leave those concepts grounded in a source "
                f"that no longer exists."
            ),
            details={
                "namespaces": [
                    {"lake": d["lake"], "namespace": d["namespace"]} for d in derived
                ],
                "why": (
                    "'Which system said this?' is asked exactly when somebody is "
                    "disputing a number. Concepts whose source is gone still look "
                    "grounded, and are not."
                ),
                "remediation": "Delete the lake first, or repeat with force=true.",
            },
        )

    counts: dict[str, int] = {}
    for table in _CONNECTION_CHILDREN:
        counts[table] = scoped.session.execute(
            sqltext(f"DELETE FROM {table} WHERE connection_id = :c"),
            {"c": connection_id},
        ).rowcount

    # The sub-ontology is MEANING and survives its source: the namespace still
    # explains where those concepts came from even once the connection is gone.
    # Only the pointer is cleared, so nothing dangles.
    if derived:
        counts["helix_sub_ontologies (unlinked)"] = scoped.session.execute(
            sqltext(
                "UPDATE helix_sub_ontologies SET connection_id = NULL "
                " WHERE connection_id = :c"
            ),
            {"c": connection_id},
        ).rowcount

    key_removed = False
    if conn.credential_ref:
        key_removed = vault.forget(
            scoped, conn.credential_ref, reason=f"connection {conn.name!r} deleted"
        )

    scoped.session.execute(
        sqltext("DELETE FROM helix_connections WHERE id = :i"), {"i": connection_id}
    )

    ledger.write(
        scoped,
        event_type="connection.deleted",
        actor=ledger.Actor(actor_type="user", actor_id=str(scoped.principal.user_id)),
        subject_kind="connection",
        subject_id=connection_id,
        payload={
            "key": conn.key,
            "name": conn.name,
            "connector_kind": conn.connector_kind,
            "forced": bool(force and derived),
            "namespaces_orphaned": [d["namespace"] for d in derived],
            "removed": {k: v for k, v in counts.items() if v},
        },
    )
    scoped.session.commit()

    return {
        "deleted": True,
        "name": conn.name,
        "key_removed": key_removed,
        "removed": {k: v for k, v in counts.items() if v},
        "namespaces_orphaned": [d["namespace"] for d in derived],
        "note": (
            "The connection, its discovery history and its stored key are gone. "
            "Any sub-ontology it produced survives — the namespace is still how a "
            "reader knows where those concepts came from."
        ),
    }


# --------------------------------------------------------------------------- #
#  Deletion — lakes and products
# --------------------------------------------------------------------------- #
#: Consequences worth naming individually in a refusal. Everything else is
#: rolled into "and N other rows", because a refusal listing fifty table names
#: is a wall the operator scrolls past rather than a warning they read.
_HEADLINE = {
    "helix_concepts": "concept",
    "helix_edges": "typed edge",
    "helix_context_products": "context product",
    "helix_product_versions": "frozen version",
    "helix_sub_ontologies": "source namespace",
    "helix_decision_rules": "decision rule",
    "helix_consumption_grants": "consumer grant",
    "helix_certifications": "certification",
    "helix_autopilot_threads": "Autopilot thread",
    "helix_proposals": "open proposal",
}


def _consequences(counts: dict[str, int]) -> dict[str, Any]:
    """What deletion costs, in the reader's words rather than table names."""
    named = [
        {"what": label, "count": counts[table]}
        for table, label in _HEADLINE.items()
        if counts.get(table)
    ]
    other = sum(n for t, n in counts.items() if t not in _HEADLINE)
    return {"named": named, "other_rows": other, "total_rows": sum(counts.values())}


def _delete_object(
    scoped: TenantSession,
    *,
    table: str,
    row_id: uuid.UUID,
    name: str,
    kind: str,
    force: bool,
    lake_id: uuid.UUID | None,
) -> dict[str, Any]:
    """Refuse, or delete the whole tree. One implementation for both kinds.

    **Refused by default whenever anything hangs off it.** A lake that has been
    compiled is somebody's answer to *"where did this number come from?"*, and
    that question gets asked precisely when it is being disputed. `force=true`
    is the deliberate override for what an operator usually means: tearing down
    a fixture, or removing something created in error.

    The ledger entry is written **before** the delete, carrying the counts, so
    the record of what was destroyed survives the destruction. Writing it
    afterwards would mean a failure between the two leaves a deletion nobody
    can see.
    """
    from .. import ledger  # noqa: PLC0415
    from ..errors import invalid_action  # noqa: PLC0415
    from ..graph import teardown  # noqa: PLC0415

    where, params = "id = :rid", {"rid": row_id}
    counts = teardown.count_dependents(scoped, table, where=where, params=params)
    cost = _consequences(counts)

    if counts and not force:
        detail = ", ".join(f"{c['count']} {c['what']}{'' if c['count'] == 1 else 's'}"
                           for c in cost["named"]) or f"{cost['total_rows']} rows"
        raise invalid_action(
            message=(
                f"{name} still holds {detail}. Deleting it destroys them, and the "
                f"provenance of anything that cited them goes with it."
            ),
            details={**cost, "hint": "Re-send with ?force=true to delete anyway."},
        )

    ledger.write(
        scoped,
        event_type=f"{kind}.deleted",
        subject_kind=kind,
        subject_id=row_id,
        lake_id=lake_id,
        actor=ledger.Actor.user(scoped.principal.user_id),
        payload={"name": name, "destroyed": counts, "forced": bool(counts)},
    )

    try:
        removed = teardown.delete_tree(scoped, table, where=where, params=params)
    except PermissionError as exc:
        # Not a crash — a retention rule doing its job. `helix_app_rw` has no
        # DELETE on the bitemporal tables, deliberately: retention enforced by
        # GRANT survives a careless statement in a way convention does not.
        # Surfacing it as a 500 made a designed refusal look like an outage.
        from ..errors import retained_by_privilege  # noqa: PLC0415

        scoped.session.rollback()
        raise retained_by_privilege(
            message=str(exc).split(". Refusing")[0] + ".",
            details={"object": name, "kind": kind, **cost},
        ) from exc

    scoped.session.commit()
    return {
        "deleted": kind,
        "id": str(row_id),
        "name": name,
        "rows_removed": removed,
        "total_rows": sum(removed.values()),
    }


@router.delete("/lakes/{lake_id}", tags=["build"])
def delete_lake(
    lake_id: uuid.UUID,
    force: bool = False,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """Delete a Context Lake and everything inside it.

    Its products go with it — a product is a slice of one lake and cannot
    outlive it. The **connections do not**: they belong to the workspace, and a
    lake reading them was a choice this lake made, not ownership.
    """
    lake = _one(scoped, "SELECT id, name FROM helix_lakes WHERE id = :l", l=lake_id)
    if lake is None:
        raise not_found(message="No such lake.")
    return _delete_object(
        scoped, table="helix_lakes", row_id=lake_id, name=lake.name,
        kind="lake", force=force, lake_id=lake_id,
    )


@router.delete("/products/{product_id}", tags=["build"])
def delete_product(
    product_id: uuid.UUID,
    force: bool = False,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """Delete a Context Product.

    **Its own meaning layer goes; the lake's shared layer stays.** That is the
    overlay working as designed — concepts this product owned were only ever
    visible to it, and concepts it inherited were never its to destroy.
    """
    p = _one(
        scoped,
        "SELECT id, name, lake_id FROM helix_context_products WHERE id = :p",
        p=product_id,
    )
    if p is None:
        raise not_found(message="No such product.")
    return _delete_object(
        scoped, table="helix_context_products", row_id=product_id, name=p.name,
        kind="context_product", force=force, lake_id=p.lake_id,
    )
