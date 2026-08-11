"""The read surface the platform UI is built on.

Every screen in the eight navigation areas reads from here. Nothing in this
module invents a number: where the platform has no data yet, the endpoint
returns an empty collection and the screen says so, rather than returning a
plausible figure that would quietly falsify the product's central claim —
that every number is traceable to a governed source.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import text as sqltext

from ..db.session import Principal, TenantSession
from ..graph import api as graph_api
from ..graph.asof import TemporalCoordinate, coordinate_from_request
from ..okf import trust
from .deps import CapabilitiesClient, get_capabilities, get_principal, get_scoped

router = APIRouter(prefix="/helix/api/v1")


# --------------------------------------------------------------------------- #
#  Identity — what the shell renders its navigation from
# --------------------------------------------------------------------------- #
@router.get("/me", tags=["identity"])
def me(
    principal: Principal = Depends(get_principal),
    caps: CapabilitiesClient = Depends(get_capabilities),
) -> dict[str, Any]:
    """The acting binding, and what it may reach.

    **The UI never enforces — it reflects.** It renders from this response and
    shows a disabled control with its reason rather than hiding it, because a
    missing button reads as a broken product while a disabled one teaches the
    rule. Enforcement lives in the API, which is why every route re-checks
    rather than trusting that the screen did.
    """
    resolved = caps.capabilities_for(principal)
    role = resolved.get("role", "consumer")
    return {
        "user_id": str(principal.user_id) if principal.user_id else None,
        "org_id": str(principal.org_id),
        "role": role,
        "actions": resolved.get("actions", []),
        "scope_paths": list(principal.scope_paths),
        "areas": _areas_for(role),
        "note": (
            "Breadth comes from the scope a binding sits at, never from stacking "
            "roles — a person holds exactly one live binding."
        ),
    }


#: The eight navigation areas, and how each narrows per persona.
#: `full` · `scoped` · `none` — a `none` area is genuinely absent from that
#: persona's sidebar rather than greyed, because existence never leaks.
_AREA_MATRIX: dict[str, dict[str, str]] = {
    #                dash     work     lakes    ops      obs      cat      admin    copilot
    "super_admin":   {"dashboard": "full", "work": "full", "lakes": "full", "operations": "full", "observability": "full", "catalogue": "full", "administration": "full", "copilot": "full"},
    "domain_admin":  {"dashboard": "scoped", "work": "scoped", "lakes": "scoped", "operations": "scoped", "observability": "scoped", "catalogue": "scoped", "administration": "scoped", "copilot": "none"},
    "workspace_admin": {"dashboard": "full", "work": "full", "lakes": "full", "operations": "full", "observability": "full", "catalogue": "full", "administration": "scoped", "copilot": "scoped"},
    "creator":       {"dashboard": "scoped", "work": "full", "lakes": "full", "operations": "scoped", "observability": "scoped", "catalogue": "scoped", "administration": "none", "copilot": "full"},
    "reviewer":      {"dashboard": "scoped", "work": "full", "lakes": "full", "operations": "scoped", "observability": "full", "catalogue": "scoped", "administration": "none", "copilot": "scoped"},
    # Almost entirely closed. A Consumer reaches the Copilot, the reading
    # glossary and their own answers; the seven building areas are ABSENT.
    "consumer":      {"dashboard": "none", "work": "none", "lakes": "none", "operations": "none", "observability": "scoped", "catalogue": "none", "administration": "none", "copilot": "full"},
}


def _areas_for(role: str) -> dict[str, str]:
    return _AREA_MATRIX.get(role, _AREA_MATRIX["consumer"])


# --------------------------------------------------------------------------- #
#  Lakes — the portfolio and the cockpit
# --------------------------------------------------------------------------- #
@router.get("/lakes", tags=["lakes"])
def list_lakes(scoped: TenantSession = Depends(get_scoped)) -> dict[str, Any]:
    """The Lake Portfolio — what a Creator lands on."""
    rows = scoped.session.execute(
        sqltext(
            """
            SELECT l.id, l.key, l.name, l.description, l.status,
                   l.scope_path::text AS scope_path, l.created_at,
                   (SELECT count(*) FROM helix_concepts c
                     WHERE c.lake_id = l.id AND c.recorded_to IS NULL
                       AND c.lifecycle <> 'retired') AS concepts,
                   (SELECT count(*) FROM helix_edges e
                     WHERE e.lake_id = l.id AND e.recorded_to IS NULL
                       AND e.proposal_state = 'accepted') AS edges,
                   (SELECT count(*) FROM helix_context_products p
                     WHERE p.lake_id = l.id) AS products,
                   (SELECT count(*) FROM helix_review_queue_items q
                     WHERE q.lake_id = l.id AND q.state IN ('open','claimed')) AS open_items
            FROM helix_lakes l
            ORDER BY l.name
            """
        )
    ).all()

    return {
        "lakes": [
            {
                "id": str(r.id),
                "key": r.key,
                "name": r.name,
                "description": r.description,
                "status": r.status,
                "scope_path": r.scope_path,
                "concepts": r.concepts,
                "edges": r.edges,
                "products": r.products,
                "open_items": r.open_items,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    }


@router.get("/lakes/{lake_id}/overview", tags=["lakes"])
def lake_overview(lake_id: uuid.UUID, scoped: TenantSession = Depends(get_scoped)) -> dict[str, Any]:
    """One lake's health, sources and products in a single glance."""
    lake = scoped.session.execute(
        sqltext(
            "SELECT id, key, name, description, status, workspace_id, "
            "scope_path::text AS scope_path FROM helix_lakes WHERE id = :l"
        ),
        {"l": lake_id},
    ).first()
    if lake is None:
        from ..errors import not_found

        raise not_found(message="No such lake.")

    by_type = scoped.session.execute(
        sqltext(
            """
            SELECT nt.key AS node_type, count(*) AS n
            FROM helix_concepts c
            JOIN helix_node_type_registry nt ON nt.id = c.node_type_id
            WHERE c.lake_id = :l AND c.recorded_to IS NULL AND c.lifecycle <> 'retired'
              AND c.product_id IS NULL
            GROUP BY nt.key ORDER BY n DESC
            """
        ),
        {"l": lake_id},
    ).all()

    by_family = scoped.session.execute(
        sqltext(
            """
            SELECT family, count(*) AS n FROM helix_edges
            WHERE lake_id = :l AND recorded_to IS NULL AND proposal_state = 'accepted'
            GROUP BY family ORDER BY n DESC
            """
        ),
        {"l": lake_id},
    ).all()

    certification = scoped.session.execute(
        sqltext(
            """
            SELECT certification, count(*) AS n FROM helix_concepts
            WHERE lake_id = :l AND recorded_to IS NULL AND lifecycle <> 'retired'
            GROUP BY certification
            """
        ),
        {"l": lake_id},
    ).all()

    # Scoped through the resolver, not selected raw. This query used to be
    # `FROM helix_connections ORDER BY name` with no filter of any kind, so a
    # brand-new lake reported "BOUND SOURCES 3" for three sources nobody had
    # bound to it — and the number looked deliberate because the panel was
    # titled "Bound sources".
    from .product_routes import resolve_sources  # noqa: PLC0415

    connections, source_selection = resolve_sources(scoped, lake_id=lake_id)

    proposals = scoped.session.execute(
        sqltext(
            "SELECT count(*) FROM helix_graph_proposals "
            "WHERE lake_id = :l AND state = 'proposed'"
        ),
        {"l": lake_id},
    ).scalar_one()

    inferred = scoped.session.execute(
        sqltext(
            "SELECT count(*) FROM helix_edges "
            "WHERE lake_id = :l AND proposal_state = 'proposed'"
        ),
        {"l": lake_id},
    ).scalar_one()

    return {
        "lake": {
            "id": str(lake.id), "key": lake.key, "name": lake.name,
            "description": lake.description, "status": lake.status,
            # The workspace belongs to the lake. Every caller that needs it
            # reads it here rather than being asked to supply it.
            "workspace_id": str(lake.workspace_id),
            "scope_path": lake.scope_path,
        },
        "concepts_by_type": [{"type": r.node_type, "count": r.n} for r in by_type],
        "edges_by_family": [{"family": r.family, "count": r.n} for r in by_family],
        "certification": {r.certification: r.n for r in certification},
        "connections": [
            {
                "id": str(r.id), "name": r.name, "kind": r.connector_kind,
                "status": r.status, "capture_tier": r.capture_tier,
                "read_only_verified": r.read_only_verified,
                "capabilities": r.capabilities or {},
                "objects": r.objects,
                "bound": r.id in source_selection["bound_ids"],
            }
            for r in connections
        ],
        "source_selection": {
            **source_selection,
            "bound_ids": [str(c) for c in source_selection["bound_ids"]],
        },
        "open_reconciliation_proposals": proposals,
        "proposed_edges": inferred,
    }


@router.get("/lakes/{lake_id}/concepts", tags=["lakes"])
def list_concepts(
    lake_id: uuid.UUID,
    q: str | None = None,
    node_type: str | None = None,
    certification: str | None = None,
    limit: int = Query(default=200, le=500),
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """The Atlas Workbench list — every concept, filterable."""
    # The LAKE's Atlas is the SHARED layer only. Product-owned overrides live
    # in that product's own Atlas — showing them here made one path appear
    # twice with no way to tell which was which, and made the shared layer
    # look forked when it is not.
    #
    # `lifecycle <> 'retired'` matters as much as the rest: retiring a concept
    # is the only way to withdraw one (there is no DELETE — the ledger and the
    # record-time history depend on the row surviving), so an Atlas that keeps
    # listing retired concepts makes retirement do nothing a person can see.
    # The overview counts already excluded them, which meant the header and the
    # list disagreed about how much meaning the lake held.
    clauses = [
        "c.lake_id = :l",
        "c.recorded_to IS NULL",
        "c.product_id IS NULL",
        "c.lifecycle <> 'retired'",
    ]
    params: dict[str, Any] = {"l": lake_id, "lim": limit}

    if q:
        clauses.append("(c.title ILIKE :q OR c.path ILIKE :q OR c.description ILIKE :q)")
        params["q"] = f"%{q}%"
    if node_type:
        clauses.append("nt.key = :nt")
        params["nt"] = node_type
    if certification:
        clauses.append("c.certification = :cert")
        params["cert"] = certification

    rows = scoped.session.execute(
        sqltext(
            f"""
            SELECT c.id, c.path, c.title, c.description, c.namespace, c.lifecycle,
                   c.sensitivity, c.certification, c.frontmatter, c.via_autopilot,
                   c.not_definitions, c.updated_at, nt.key AS node_type,
                   -- Which products have forked this path. A steward editing
                   -- a shared concept needs to know it no longer reaches all.
                   (SELECT count(*) FROM helix_concepts o
                     WHERE o.lake_id = c.lake_id AND o.path = c.path
                       AND o.product_id IS NOT NULL AND o.recorded_to IS NULL) AS forked_by,
                   (SELECT count(*) FROM helix_edges e
                     WHERE (e.from_concept_id = c.id OR e.to_concept_id = c.id)
                       AND e.recorded_to IS NULL AND e.proposal_state = 'accepted') AS degree
            FROM helix_concepts c
            JOIN helix_node_type_registry nt ON nt.id = c.node_type_id
            WHERE {' AND '.join(clauses)}
            ORDER BY nt.key, c.path
            LIMIT :lim
            """
        ),
        params,
    ).all()

    return {
        "concepts": [
            {
                "id": str(r.id), "path": r.path, "title": r.title,
                "description": r.description, "namespace": r.namespace,
                "type": r.node_type, "lifecycle": r.lifecycle,
                "sensitivity": r.sensitivity, "certification": r.certification,
                "via_autopilot": r.via_autopilot,
                "has_anti_definition": bool(r.not_definitions),
                "degree": r.degree,
                "layer": "lake",
                # >0 means this shared definition no longer reaches every
                # product — the ones that forked it have their own.
                "forked_by_products": r.forked_by,
                # The derived trust tier — computed at read time, stored in no
                # column, so it can never drift from the evidence behind it.
                "trust_tier": trust.trust_tier(r.frontmatter or {}),
                "okf_status": trust.okf_status(r.frontmatter or {}),
                "is_stale": trust.is_stale(r.frontmatter or {}),
                "updated_at": r.updated_at.isoformat() if r.updated_at else None,
            }
            for r in rows
        ]
    }


@router.get("/lakes/{lake_id}/concepts/detail", tags=["lakes"])
def concept_detail(
    lake_id: uuid.UUID, path: str, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """One concept, with its full trust surface, edges and revisions."""
    from ..errors import not_found

    row = scoped.session.execute(
        sqltext(
            """
            SELECT c.id, c.path, c.title, c.description, c.body_md, c.ai_summary,
                   c.frontmatter, c.namespace, c.lifecycle, c.sensitivity,
                   c.certification, c.not_definitions, c.via_autopilot,
                   c.effective_from, c.effective_to, c.recorded_from,
                   c.content_hash, nt.key AS node_type
            FROM helix_concepts c
            JOIN helix_node_type_registry nt ON nt.id = c.node_type_id
            WHERE c.lake_id = :l AND c.path = :p AND c.recorded_to IS NULL
            """
        ),
        {"l": lake_id, "p": path},
    ).first()
    if row is None:
        raise not_found(message="No such concept in this lake.")

    edges = scoped.session.execute(
        sqltext(
            """
            SELECT et.key AS edge_type, e.family, e.provenance, e.proposal_state,
                   e.confidence, e.inferred_by_rule, e.properties,
                   'out' AS direction, t.path AS other_path, t.title AS other_title
            FROM helix_edges e
            JOIN helix_edge_type_registry et ON et.id = e.edge_type_id
            JOIN helix_concepts t ON t.id = e.to_concept_id AND t.recorded_to IS NULL
            WHERE e.from_concept_id = :cid AND e.recorded_to IS NULL
            UNION ALL
            SELECT et.key, e.family, e.provenance, e.proposal_state,
                   e.confidence, e.inferred_by_rule, e.properties,
                   'in', f.path, f.title
            FROM helix_edges e
            JOIN helix_edge_type_registry et ON et.id = e.edge_type_id
            JOIN helix_concepts f ON f.id = e.from_concept_id AND f.recorded_to IS NULL
            WHERE e.to_concept_id = :cid AND e.recorded_to IS NULL
            """
        ),
        {"cid": row.id},
    ).all()

    revisions = scoped.session.execute(
        sqltext(
            """
            SELECT revision_no, content_hash, via_autopilot, created_at
            FROM helix_concept_revisions WHERE concept_path = :p
            ORDER BY revision_no DESC LIMIT 20
            """
        ),
        {"p": path},
    ).all()

    return {
        "id": str(row.id), "path": row.path, "title": row.title,
        "type": row.node_type, "description": row.description,
        "summary": row.ai_summary, "body": row.body_md,
        "namespace": row.namespace, "lifecycle": row.lifecycle,
        "sensitivity": row.sensitivity, "certification": row.certification,
        "via_autopilot": row.via_autopilot,
        # Anti-definitions travel with the concept, always. "Attrition is not
        # turnover" is exactly the correction similarity search discards.
        "not": row.not_definitions or [],
        "trust": trust.summarise(row.frontmatter or {}, row.body_md or ""),
        "valid_from": row.effective_from.isoformat() if row.effective_from else None,
        "valid_to": row.effective_to.isoformat() if row.effective_to else None,
        "recorded_from": row.recorded_from.isoformat() if row.recorded_from else None,
        "edges": [
            {
                "edge_type": e.edge_type, "family": e.family,
                "direction": e.direction, "other_path": e.other_path,
                "other_title": e.other_title, "provenance": e.provenance,
                "state": e.proposal_state,
                "confidence": float(e.confidence) if e.confidence is not None else None,
                "inferred_by_rule": e.inferred_by_rule,
                "explanation": (e.properties or {}).get("explanation"),
            }
            for e in edges
        ],
        "revisions": [
            {
                "revision_no": r.revision_no, "content_hash": r.content_hash[:12],
                "via_autopilot": r.via_autopilot,
                "at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in revisions
        ],
    }


@router.get("/lakes/{lake_id}/graph", tags=["lakes"])
def graph_snapshot(
    lake_id: uuid.UUID,
    valid_at: date | None = None,
    recorded_at: datetime | None = None,
    limit: int = Query(default=400, le=1200),
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """The Graph Explorer's data.

    Neighbourhood-first by design: this returns a bounded slice, never fifty
    thousand nodes. Rendering everything is how a graph view becomes an
    unreadable hairball that people stop opening.
    """
    coord = coordinate_from_request(scoped, valid_at=valid_at, recorded_at=recorded_at)
    from ..graph.asof import temporal_sql

    temporal, tparams = temporal_sql("c", coord)

    nodes = scoped.session.execute(
        sqltext(
            f"""
            SELECT c.id, c.path, c.title, c.namespace, c.certification,
                   c.sensitivity, c.lifecycle, nt.key AS node_type
            FROM helix_concepts c
            JOIN helix_node_type_registry nt ON nt.id = c.node_type_id
            WHERE c.lake_id = :l AND c.lifecycle <> 'retired' AND {temporal}
            ORDER BY nt.key, c.path LIMIT :lim
            """
        ),
        {"l": lake_id, "lim": limit, **tparams},
    ).all()

    ids = [n.id for n in nodes]
    etemporal, etparams = temporal_sql("e", coord)
    edges = (
        scoped.session.execute(
            sqltext(
                f"""
                SELECT e.from_concept_id, e.to_concept_id, et.key AS edge_type,
                       e.family, e.proposal_state, e.provenance
                FROM helix_edges e
                JOIN helix_edge_type_registry et ON et.id = e.edge_type_id
                WHERE e.lake_id = :l AND e.from_concept_id = ANY(:ids)
                  AND e.to_concept_id = ANY(:ids) AND {etemporal}
                """
            ),
            {"l": lake_id, "ids": ids, **etparams},
        ).all()
        if ids
        else []
    )

    return {
        "nodes": [
            {
                "id": str(n.id), "path": n.path, "title": n.title,
                "type": n.node_type, "namespace": n.namespace,
                "certification": n.certification, "sensitivity": n.sensitivity,
            }
            for n in nodes
        ],
        "edges": [
            {
                "from": str(e.from_concept_id), "to": str(e.to_concept_id),
                "edge_type": e.edge_type, "family": e.family,
                "state": e.proposal_state, "provenance": e.provenance,
            }
            for e in edges
        ],
        "resolved_at": coord.echo(),
        "truncated": len(nodes) >= limit,
    }


# --------------------------------------------------------------------------- #
#  My Work — the unified inbox
# --------------------------------------------------------------------------- #
@router.get("/work/inbox", tags=["work"])
def inbox(
    lake_id: uuid.UUID | None = None,
    state: str = "open",
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """One inbox, ten origins, sorted by what breaches first."""
    from ..atlas import queue as atlas_queue

    result = atlas_queue.inbox(scoped, lake_id=lake_id, state=state)

    proposals = scoped.session.execute(
        sqltext(
            """
            SELECT p.id, p.title, p.state, p.requires_four_eyes, p.author_id,
                   p.load_bearing_versions, p.created_at,
                   (SELECT count(*) FROM helix_proposal_changes ch
                     WHERE ch.proposal_id = p.id) AS change_count
            FROM helix_proposals p
            WHERE p.state IN ('open','changes_requested')
            ORDER BY p.created_at DESC LIMIT 50
            """
        )
    ).all()

    reconciliation = scoped.session.execute(
        sqltext(
            """
            SELECT id, conflict_type, left_ref, right_ref, measured_pct,
                   confidence, proposed_action, evidence, exceptions
            FROM helix_graph_proposals
            WHERE state = 'proposed' ORDER BY confidence DESC NULLS LAST LIMIT 50
            """
        )
    ).all()

    drift = scoped.session.execute(
        sqltext(
            """
            SELECT id, kind, attribute, authoritative_value, other_value,
                   disagreement_pct, sample_count, state
            FROM helix_drift_items WHERE state = 'open' LIMIT 50
            """
        )
    ).all()

    return {
        **result,
        "proposals": [
            {
                "id": str(p.id), "title": p.title, "state": p.state,
                "requires_four_eyes": p.requires_four_eyes,
                "author_id": str(p.author_id),
                "load_bearing": p.load_bearing_versions or [],
                "changes": p.change_count,
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
            for p in proposals
        ],
        "reconciliation": [
            {
                "id": str(r.id), "conflict_type": r.conflict_type,
                "left": r.left_ref, "right": r.right_ref,
                "measured_pct": float(r.measured_pct) if r.measured_pct is not None else None,
                "confidence": float(r.confidence) if r.confidence is not None else None,
                "proposed_action": r.proposed_action,
                "evidence": r.evidence or {},
                "exceptions": (r.exceptions or {}).get("items", []),
            }
            for r in reconciliation
        ],
        "drift": [
            {
                "id": str(d.id), "kind": d.kind, "attribute": d.attribute,
                "authoritative_value": d.authoritative_value,
                "other_value": d.other_value,
                "disagreement_pct": float(d.disagreement_pct) if d.disagreement_pct is not None else None,
                "sample_count": d.sample_count, "state": d.state,
            }
            for d in drift
        ],
    }


# --------------------------------------------------------------------------- #
#  Operations · Catalogue · Observability
# --------------------------------------------------------------------------- #
@router.get("/operations/products", tags=["operations"])
def products(scoped: TenantSession = Depends(get_scoped)) -> dict[str, Any]:
    """Products and their versions. **The Lake has no stages — versions do.**"""
    rows = scoped.session.execute(
        sqltext(
            """
            SELECT p.id, p.key, p.name, p.listing_state, p.lake_id, p.owns_meaning_layer,
                   l.name AS lake_name, p.current_prod_version_id
            FROM helix_context_products p
            JOIN helix_lakes l ON l.id = p.lake_id
            ORDER BY p.name
            """
        )
    ).all()

    versions = scoped.session.execute(
        sqltext(
            """
            SELECT id, product_id, version, stage, frozen_at, promoted_at
            FROM helix_product_versions ORDER BY created_at DESC
            """
        )
    ).all()

    by_product: dict[str, list[dict[str, Any]]] = {}
    for v in versions:
        by_product.setdefault(str(v.product_id), []).append(
            {
                "id": str(v.id), "version": v.version, "stage": v.stage,
                "frozen_at": v.frozen_at.isoformat() if v.frozen_at else None,
                "promoted_at": v.promoted_at.isoformat() if v.promoted_at else None,
            }
        )

    return {
        "products": [
            {
                "id": str(r.id), "key": r.key, "name": r.name,
                "lifecycle": r.listing_state, "lake": r.lake_name,
                "lake_id": str(r.lake_id),
                "owns_meaning_layer": r.owns_meaning_layer,
                "current_prod_version_id": str(r.current_prod_version_id) if r.current_prod_version_id else None,
                "versions": by_product.get(str(r.id), []),
            }
            for r in rows
        ]
    }


@router.get("/catalogue", tags=["catalogue"])
def catalogue(scoped: TenantSession = Depends(get_scoped)) -> dict[str, Any]:
    """The approved shelf — connections, type registry, task slots."""
    connections = scoped.session.execute(
        sqltext(
            """
            SELECT c.id, c.name, c.connector_kind, c.connector_version, c.status,
                   c.capture_tier, c.read_only_verified, c.capabilities,
                   c.auth_method, c.last_tested_at
            FROM helix_connections c ORDER BY c.name
            """
        )
    ).all()

    node_types = scoped.session.execute(
        sqltext(
            """
            SELECT nt.key, nt.label, nt.description, nt.builtin, nt.version,
                   (SELECT count(*) FROM helix_concepts c
                     WHERE c.node_type_id = nt.id AND c.recorded_to IS NULL) AS in_use,
                   (SELECT count(*) FROM helix_type_constraints tc
                     WHERE tc.node_type_id = nt.id) AS constraints
            FROM helix_node_type_registry nt ORDER BY nt.key
            """
        )
    ).all()

    edge_types = scoped.session.execute(
        sqltext(
            """
            SELECT et.key, et.family, et.label, et.description, et.propose_only,
                   et.inferable, et.allowed_source_types, et.allowed_target_types,
                   (SELECT count(*) FROM helix_edges e
                     WHERE e.edge_type_id = et.id AND e.recorded_to IS NULL) AS in_use
            FROM helix_edge_type_registry et ORDER BY et.family, et.key
            """
        )
    ).all()

    slots = scoped.session.execute(
        sqltext(
            """
            SELECT slot_key, model_family, workload_class, fallback_order
            FROM helix_task_slot_mappings ORDER BY slot_key, fallback_order
            """
        )
    ).all()

    return {
        "connections": [
            {
                "id": str(c.id), "name": c.name, "kind": c.connector_kind,
                "version": c.connector_version, "status": c.status,
                "capture_tier": c.capture_tier,
                "read_only_verified": c.read_only_verified,
                "capabilities": c.capabilities or {},
                "auth_method": c.auth_method,
                "last_tested_at": c.last_tested_at.isoformat() if c.last_tested_at else None,
            }
            for c in connections
        ],
        "node_types": [
            {
                "key": t.key, "label": t.label, "description": t.description,
                "builtin": t.builtin, "version": t.version,
                "in_use": t.in_use, "constraints": t.constraints,
            }
            for t in node_types
        ],
        "edge_types": [
            {
                "key": t.key, "family": t.family, "label": t.label,
                "description": t.description, "propose_only": t.propose_only,
                "inferable": t.inferable, "in_use": t.in_use,
                "allowed_source_types": t.allowed_source_types,
                "allowed_target_types": t.allowed_target_types,
            }
            for t in edge_types
        ],
        "task_slots": [
            {
                "slot_key": s.slot_key, "model_family": s.model_family,
                "workload_class": s.workload_class, "fallback_order": s.fallback_order,
            }
            for s in slots
        ],
    }


@router.get("/ledger/entries", tags=["observability"])
def ledger_entries(
    limit: int = Query(default=100, le=500),
    event_type: str | None = None,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """The Decision Ledger — every governed act, in order."""
    clauses = ["1=1"]
    params: dict[str, Any] = {"lim": limit}
    if event_type:
        clauses.append("event_type LIKE :et")
        params["et"] = f"{event_type}%"

    rows = scoped.session.execute(
        sqltext(
            f"""
            SELECT id, seq, event_type, actor_type, actor_id, on_behalf_of_user_id,
                   subject_kind, subject_id, payload, created_at,
                   encode(entry_hash, 'hex') AS entry_hash
            FROM helix_ledger_entries
            WHERE {' AND '.join(clauses)}
            ORDER BY seq DESC LIMIT :lim
            """
        ),
        params,
    ).all()

    return {
        "entries": [
            {
                "id": str(r.id), "seq": r.seq, "event_type": r.event_type,
                "actor_type": r.actor_type, "actor_id": r.actor_id,
                # Dual attribution: "Maya (via Autopilot)" — one human, one
                # delegate, never anonymous.
                "on_behalf_of": str(r.on_behalf_of_user_id) if r.on_behalf_of_user_id else None,
                "subject_kind": r.subject_kind,
                "subject_id": str(r.subject_id) if r.subject_id else None,
                "payload": r.payload or {},
                "hash": r.entry_hash[:16],
                "at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    }


@router.get("/observability/summary", tags=["observability"])
def observability_summary(
    lake_id: uuid.UUID | None = None, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """Readiness, retrieval traces and the constraint report in one payload."""
    from ..graph import constraints as constraint_service
    from ..learn import engine as learn_engine

    traces = scoped.session.execute(
        sqltext(
            """
            SELECT seeder, node_count, truncated, pinned_count, hop_ms, created_at
            FROM helix_retrieval_traces
            WHERE (CAST(:l AS uuid) IS NULL OR lake_id = CAST(:l AS uuid))
            ORDER BY created_at DESC LIMIT 40
            """
        ),
        {"l": str(lake_id) if lake_id else None},
    ).all()

    verdicts = scoped.session.execute(
        sqltext(
            """
            SELECT ok, count(*) AS n FROM helix_attestation_verdicts GROUP BY ok
            """
        )
    ).all()

    constraints = (
        constraint_service.evaluate_lake(scoped, lake_id=lake_id, persist=False)
        if lake_id
        else None
    )

    return {
        "traces": [
            {
                "seeder": t.seeder, "nodes": t.node_count,
                "truncated": t.truncated, "pinned": t.pinned_count,
                "hop_ms": t.hop_ms or {},
                "at": t.created_at.isoformat() if t.created_at else None,
            }
            for t in traces
        ],
        "attestation": {("passed" if v.ok else "refused"): v.n for v in verdicts},
        "constraints": constraints,
        "learn": learn_engine.health(scoped, lake_id=lake_id),
    }


@router.get("/dashboard", tags=["dashboard"])
def dashboard(scoped: TenantSession = Depends(get_scoped)) -> dict[str, Any]:
    """The Command Center.

    The attention band is ordered by **blast radius then age, never recency** —
    and its empty state is one quiet line. This is a safety surface, not a
    place for celebration.
    """
    counts = scoped.session.execute(
        sqltext(
            """
            SELECT
              (SELECT count(*) FROM helix_lakes) AS lakes,
              (SELECT count(*) FROM helix_context_products) AS products,
              (SELECT count(*) FROM helix_concepts
                WHERE recorded_to IS NULL AND lifecycle <> 'retired') AS concepts,
              (SELECT count(*) FROM helix_edges
                WHERE recorded_to IS NULL AND proposal_state = 'accepted') AS edges,
              (SELECT count(*) FROM helix_connections WHERE status = 'active') AS connections,
              (SELECT count(*) FROM helix_consumers) AS consumers,
              (SELECT count(*) FROM helix_review_queue_items
                WHERE state IN ('open','claimed')) AS open_items,
              (SELECT count(*) FROM helix_review_queue_items
                WHERE breached_at IS NOT NULL AND state IN ('open','claimed')) AS breached,
              (SELECT count(*) FROM helix_graph_proposals WHERE state = 'proposed') AS reconciliation,
              (SELECT count(*) FROM helix_edges WHERE proposal_state = 'proposed') AS proposed_edges,
              (SELECT count(*) FROM helix_ledger_entries) AS ledger_entries
            """
        )
    ).first()

    attention = scoped.session.execute(
        sqltext(
            """
            SELECT id, kind, title, summary, sla_due_at, breached_at, created_at,
                   confidence, lake_id
            FROM helix_review_queue_items
            WHERE state IN ('open','claimed')
            ORDER BY (breached_at IS NOT NULL) DESC, sla_due_at NULLS LAST, created_at
            LIMIT 8
            """
        )
    ).all()

    recent = scoped.session.execute(
        sqltext(
            """
            SELECT event_type, actor_type, created_at, payload
            FROM helix_ledger_entries ORDER BY seq DESC LIMIT 8
            """
        )
    ).all()

    return {
        "counts": dict(counts._mapping) if counts else {},
        "attention": [
            {
                "id": str(a.id), "kind": a.kind, "title": a.title,
                "summary": a.summary,
                "lake_id": str(a.lake_id) if a.lake_id else None,
                "sla_due_at": a.sla_due_at.isoformat() if a.sla_due_at else None,
                "breached": a.breached_at is not None,
                "confidence": float(a.confidence) if a.confidence is not None else None,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in attention
        ],
        "recent": [
            {
                "event_type": r.event_type, "actor_type": r.actor_type,
                "at": r.created_at.isoformat() if r.created_at else None,
                "payload": r.payload or {},
            }
            for r in recent
        ],
    }
