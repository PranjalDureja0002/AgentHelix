"""The Context Product cockpit — the level where work actually happens.

The hierarchy is **Lake → Product**, and the division of labour is:

* A **Lake** is the project container and the *shared* meaning layer. Sources
  bind here, and concepts written at lake scope (`product_id IS NULL`) are
  inherited by every product inside it. Statutory rules, the glossary and
  canonical entities live here once.

* A **Product** is what gets built, versioned and served. It selects its slice
  of the shared layer and may compile **its own** meaning on top —
  `product_id = <this product>` — which **wins over the shared layer on the
  same path**. That overlay is the whole point: two products can disagree about
  what "active customer" means without either duplicating the lake.

The resolution rule, in one line and enforced in one place:

    product layer over shared layer, keyed on (namespace, path)

`helix_concepts_current_uk` is `(org_id, lake_id, product_id, namespace, path)
NULLS NOT DISTINCT` — the `NULLS NOT DISTINCT` is load-bearing, because without
it two lake-level concepts at the same path stop colliding and the shared layer
silently forks.
"""
from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import text as sqltext

from ..db.session import TenantSession
from ..errors import not_found
from ..okf import trust
from .deps import get_scoped

router = APIRouter(prefix="/helix/api/v1", tags=["product"])


def _one(scoped: TenantSession, sql: str, **params: Any):
    return scoped.session.execute(sqltext(sql), params).first()


def _product(scoped: TenantSession, product_id: uuid.UUID):
    row = _one(
        scoped,
        """
        SELECT p.id, p.key, p.name, p.description, p.lake_id, p.workspace_id,
               p.listing_state, p.owns_meaning_layer, p.concept_selector,
               p.dev_manifest_digest, p.dev_compiled_at, p.dev_published_at,
               p.current_prod_version_id, p.compilation_method,
               l.name AS lake_name, l.key AS lake_key
        FROM helix_context_products p
        JOIN helix_lakes l ON l.id = p.lake_id
        WHERE p.id = :p
        """,
        p=product_id,
    )
    if row is None:
        raise not_found(message="No such context product.")
    return row


#: The overlay, as one SQL fragment used everywhere a product reads concepts.
#:
#: `DISTINCT ON (namespace, path)` with product rows sorted first means a
#: product-owned concept shadows the shared one at the same path, and the shared
#: one shows through wherever the product has not overridden it. Written once
#: here rather than repeated per endpoint, because a second copy of this
#: predicate is a second chance to get the precedence backwards.
_OVERLAY = """
    SELECT DISTINCT ON (c.namespace, c.path)
           c.id, c.path, c.title, c.description, c.namespace, c.lifecycle,
           c.sensitivity, c.certification, c.frontmatter, c.via_autopilot,
           c.not_definitions, c.updated_at, c.product_id, nt.key AS node_type
    FROM helix_concepts c
    JOIN helix_node_type_registry nt ON nt.id = c.node_type_id
    WHERE c.lake_id = :lake
      AND c.recorded_to IS NULL
      AND c.lifecycle <> 'retired'
      AND (c.product_id = :prod OR c.product_id IS NULL)
    ORDER BY c.namespace, c.path, (c.product_id IS NULL)
"""


@router.get("/products/{product_id}/overview")
def product_overview(
    product_id: uuid.UUID, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """One product's health — its own meaning, and what it inherits."""
    p = _product(scoped, product_id)

    rows = scoped.session.execute(
        sqltext(_OVERLAY), {"lake": p.lake_id, "prod": product_id}
    ).all()

    owned = sum(1 for r in rows if r.product_id is not None)
    inherited = len(rows) - owned

    # How many owned concepts sit on a path the lake ALSO defines. This is the
    # number that costs money later: every one of them is a place where this
    # product deliberately disagrees with its lake and must be maintained
    # separately when the lake's definition moves. A product owning 40 concepts
    # of which 0 override is additive; one where 40 of 40 override has forked
    # the lake in all but name, and the steward should be able to see which.
    overriding = scoped.session.execute(
        sqltext(
            """
            SELECT count(*) FROM helix_concepts own
            WHERE own.lake_id = :lake AND own.product_id = :prod
              AND own.recorded_to IS NULL AND own.lifecycle <> 'retired'
              AND EXISTS (
                SELECT 1 FROM helix_concepts shared
                 WHERE shared.lake_id = own.lake_id
                   AND shared.product_id IS NULL
                   AND shared.namespace = own.namespace
                   AND shared.path = own.path
                   AND shared.recorded_to IS NULL
                   AND shared.lifecycle <> 'retired')
            """
        ),
        {"lake": p.lake_id, "prod": product_id},
    ).scalar_one()

    by_type: dict[str, int] = {}
    cert: dict[str, int] = {}
    for r in rows:
        by_type[r.node_type] = by_type.get(r.node_type, 0) + 1
        cert[r.certification] = cert.get(r.certification, 0) + 1

    versions = scoped.session.execute(
        sqltext(
            "SELECT id, version, stage, frozen_at, promoted_at FROM helix_product_versions "
            "WHERE product_id = :p ORDER BY created_at DESC"
        ),
        {"p": product_id},
    ).all()

    sources, selection = _resolve_sources(scoped, product_id)

    return {
        "product": {
            "id": str(p.id),
            "key": p.key,
            "name": p.name,
            "description": p.description,
            "listing_state": p.listing_state,
            "owns_meaning_layer": p.owns_meaning_layer,
            # NULL means "has not chosen" — resolved to the platform default at
            # read time rather than backfilled, so a later change of default
            # still reaches products that never expressed a preference.
            "compilation_method": p.compilation_method,
            "lake": {"id": str(p.lake_id), "name": p.lake_name, "key": p.lake_key},
        },
        "meaning": {
            "total": len(rows),
            # The number that explains the model at a glance: most of a
            # product's meaning is usually inherited, and only the parts it
            # genuinely disagrees about are its own.
            "owned_by_product": owned,
            "inherited_from_lake": inherited,
            "overriding_lake": overriding,
            "by_type": [{"type": k, "count": v} for k, v in sorted(by_type.items(), key=lambda x: -x[1])],
            "certification": cert,
        },
        "dev": {
            "manifest_digest": (p.dev_manifest_digest or "")[:16] or None,
            "compiled_at": p.dev_compiled_at.isoformat() if p.dev_compiled_at else None,
            "published_at": p.dev_published_at.isoformat() if p.dev_published_at else None,
            "note": "Dev is the Lake plus this product's selector. There is no version row for it.",
        },
        "versions": [
            {
                "id": str(v.id),
                "version": v.version,
                "stage": v.stage,
                "frozen_at": v.frozen_at.isoformat() if v.frozen_at else None,
                "promoted_at": v.promoted_at.isoformat() if v.promoted_at else None,
                "serving": p.current_prod_version_id == v.id,
            }
            for v in versions
        ],
        "sources": [
            {
                "id": str(s.id),
                "name": s.name,
                "kind": s.connector_kind,
                "capture_tier": s.capture_tier,
                "objects": s.objects,
                # Whether THIS product compiles from it, as opposed to it merely
                # being reachable. Both are shown: a source the product has
                # excluded is still part of the estate, and hiding it would make
                # the exclusion invisible on the screen that owns the decision.
                "bound": s.id in selection["bound_ids"],
            }
            for s in sources
        ],
        "source_selection": selection,
    }


# --------------------------------------------------------------------------- #
#  Which sources this product compiles from
# --------------------------------------------------------------------------- #
def resolve_sources(
    scoped: TenantSession,
    *,
    lake_id: uuid.UUID,
    product_id: uuid.UUID | None = None,
):
    """Every source a compile scope can reach, and which ones it reads.

    **Reachable is a workspace question, not a lake one.** `helix_connections`
    carries `workspace_id` and no `lake_id`, so the honest ceiling is the
    workspace. Both the lake overview and the product overview used to select
    every active connection in the organisation with no filter at all, and then
    a caption told the reader they were bound to the lake — two wrong statements
    that happened to agree, which is why neither looked wrong.

    **The Catalogue is supply; a lake states demand.** The rows this returns as
    `available` are what the Workspace Admin has approved for the workspace —
    the shelf. What the scope *reads* is what somebody picked off that shelf.
    Approving a connector for a department is not the same act as deciding a
    particular lake reads it, and collapsing the two means an admin cannot widen
    the catalogue without silently widening every lake in it.

    **Resolution walks product → lake → nothing.** A product that has chosen
    nothing inherits its lake's selection; a lake that has chosen nothing reads
    **nothing at all**. An unchosen lake is not broken, it is *unconfigured*,
    and the screens say so with a picker rather than a number — which is also
    what makes `autopilot.brief.no_sources` reachable instead of theoretical.
    """
    rows = scoped.session.execute(
        sqltext(
            """
            SELECT c.id, c.name, c.connector_kind, c.capture_tier, c.status,
                   c.read_only_verified, c.capabilities,
                   (SELECT count(*) FROM helix_discovered_objects o
                     WHERE o.connection_id = c.id AND o.disappeared_at IS NULL) AS objects
              FROM helix_connections c
              JOIN helix_lakes l
                ON l.id = :lake AND l.org_id = c.org_id
               AND l.workspace_id = c.workspace_id
             WHERE c.status = 'active'
             ORDER BY c.name
            """
        ),
        {"lake": lake_id},
    ).all()

    def _chosen(pid: uuid.UUID | None) -> set[uuid.UUID]:
        return {
            r[0]
            for r in scoped.session.execute(
                sqltext(
                    "SELECT connection_id FROM helix_source_bindings "
                    " WHERE lake_id = :l AND product_id IS NOT DISTINCT FROM :p "
                    "   AND unbound_at IS NULL"
                ),
                {"l": lake_id, "p": pid},
            ).all()
        }

    at_product = _chosen(product_id) if product_id is not None else set()
    at_lake = _chosen(None)

    if at_product:
        bound_ids, level = at_product, "product"
    elif at_lake:
        bound_ids, level = at_lake, "lake"
    else:
        # Nothing, deliberately. The previous fallback was "every source in the
        # workspace", which meant a Creator making a brand-new lake found six
        # databases already attached to it — auto-attachment wearing a
        # catalogue's clothes.
        bound_ids, level = set(), None

    scope = "product" if product_id is not None else "lake"
    if level is None:
        note = (
            f"No sources chosen yet. Pick from the {len(rows)} approved in your "
            f"Catalogue — a {scope} reads what it is given, never everything by default."
        )
    elif level == scope:
        note = f"This {scope} compiles from the sources it has chosen."
    else:
        note = "Inherited from the lake's selection."

    return rows, {
        # Has THIS scope chosen for itself?
        "explicit": level == scope,
        "inherited_from": None if level in (None, scope) else level,
        # Has anybody chosen at all? The empty state turns on this, not on
        # `explicit` — a product inheriting its lake's choice is configured.
        "chosen": level is not None,
        "bound_ids": bound_ids,
        "bound": len(bound_ids),
        #: What the Catalogue offers this workspace. The shelf, not the basket.
        "available": len(rows),
        # Retained: several callers read `reachable`, and it means the same
        # thing the shelf does.
        "reachable": len(rows),
        "note": note,
    }


def _resolve_sources(scoped: TenantSession, product_id: uuid.UUID):
    """Product-scoped resolution, for callers that only hold a product id."""
    lake_id = scoped.session.execute(
        sqltext("SELECT lake_id FROM helix_context_products WHERE id = :p"),
        {"p": product_id},
    ).scalar()
    return resolve_sources(scoped, lake_id=lake_id, product_id=product_id)


class SourceSelectionIn(BaseModel):
    #: The complete set this product should compile from. An empty list is a
    #: deliberate reset to "all", not a request to compile from nothing —
    #: compiling from nothing succeeds and produces an empty product, which is
    #: the worst available outcome because it looks like a pass.
    connection_ids: list[uuid.UUID]
    reason: str | None = None


@router.put("/products/{product_id}/sources", tags=["product"])
def set_product_sources(
    product_id: uuid.UUID,
    body: SourceSelectionIn,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """Choose which sources this product's own meaning layer is authored from.

    **Unbinding supersedes rather than deletes.** Concepts already authored from
    a source are grounded in it, and *"which system said this?"* is asked
    precisely when somebody is disputing a number. A DELETE here would leave
    those concepts pointing at a decision nobody can see the history of.

    Sending a set is idempotent: rebinding something already bound is a no-op
    rather than a duplicate, which the partial unique index enforces anyway.
    """
    from .. import ledger  # noqa: PLC0415
    from ..errors import invalid_action  # noqa: PLC0415

    p = _product(scoped, product_id)
    return _set_sources(
        scoped,
        lake_id=p.lake_id,
        product_id=product_id,
        subject=p.name,
        body=body,
    )


@router.put("/lakes/{lake_id}/sources", tags=["build"])
def set_lake_sources(
    lake_id: uuid.UUID,
    body: SourceSelectionIn,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """Choose which sources this **lake** compiles its shared layer from.

    The symmetric half of the product route, and the reason a brand-new lake
    stopped claiming three bound sources it was never given: a lake is a compile
    scope too, and a compile scope chooses its sources.

    Products inside the lake inherit this unless they have chosen for
    themselves.
    """
    lake = _one(scoped, "SELECT id, name FROM helix_lakes WHERE id = :l", l=lake_id)
    if lake is None:
        raise not_found(message="No such lake.")
    return _set_sources(
        scoped, lake_id=lake_id, product_id=None, subject=lake.name, body=body
    )


def _set_sources(
    scoped: TenantSession,
    *,
    lake_id: uuid.UUID,
    product_id: uuid.UUID | None,
    subject: str,
    body: SourceSelectionIn,
) -> dict[str, Any]:
    """One implementation for both scopes.

    Two copies of this would be two writers of one rule — the mistake that has
    already cost this codebase a duplicated mediation path.
    """
    from .. import ledger  # noqa: PLC0415
    from ..errors import invalid_action  # noqa: PLC0415

    reachable = {
        r.id for r in resolve_sources(scoped, lake_id=lake_id, product_id=product_id)[0]
    }
    unknown = [str(c) for c in body.connection_ids if c not in reachable]
    if unknown:
        # Naming them beats a generic refusal: the usual cause is a source in a
        # different workspace, which is invisible from this screen.
        raise invalid_action(
            message=(
                f"{len(unknown)} of those sources are not reachable from this product's "
                f"workspace, so it cannot compile from them."
            ),
            details={"unreachable": unknown},
        )

    want = set(body.connection_ids)
    scope_params = {"l": lake_id, "p": product_id}
    live = {
        r[0]
        for r in scoped.session.execute(
            sqltext(
                "SELECT connection_id FROM helix_source_bindings "
                " WHERE lake_id = :l AND product_id IS NOT DISTINCT FROM :p "
                "   AND unbound_at IS NULL"
            ),
            scope_params,
        ).all()
    }

    to_add, to_drop = want - live, live - want

    for cid in to_add:
        scoped.session.execute(
            sqltext(
                """
                INSERT INTO helix_source_bindings
                    (org_id, lake_id, product_id, connection_id, bound_by)
                VALUES (helix_current_org(), :l, :p, :c, :u)
                """
            ),
            {**scope_params, "c": cid, "u": scoped.principal.user_id},
        )

    for cid in to_drop:
        scoped.session.execute(
            sqltext(
                """
                UPDATE helix_source_bindings
                   SET unbound_at = now(), unbound_by = :u, unbound_reason = :r
                 WHERE lake_id = :l AND product_id IS NOT DISTINCT FROM :p
                   AND connection_id = :c AND unbound_at IS NULL
                """
            ),
            {
                **scope_params,
                "c": cid,
                "u": scoped.principal.user_id,
                "r": body.reason or "owner changed the source selection",
            },
        )

    ledger.write(
        scoped,
        event_type="product.sources.set" if product_id else "lake.sources.set",
        subject_kind="context_product" if product_id else "lake",
        subject_id=product_id or lake_id,
        lake_id=lake_id,
        actor=ledger.Actor.user(scoped.principal.user_id),
        payload={
            "subject": subject,
            "scope": "product" if product_id else "lake",
            "bound": [str(c) for c in sorted(want, key=str)],
            "added": [str(c) for c in sorted(to_add, key=str)],
            "dropped": [str(c) for c in sorted(to_drop, key=str)],
            "reason": body.reason,
        },
    )
    scoped.session.commit()
    # `app.org_id` is transaction-local by design, so committing drops it. Any
    # read after this point is a NEW transaction and needs the context set
    # again — without this the write lands, the commit succeeds, and the
    # response 500s, which is the worst available shape: it did the thing and
    # reported failure, so the caller retries an action that already happened.
    scoped.renew_context()

    _, selection = resolve_sources(scoped, lake_id=lake_id, product_id=product_id)
    return {
        "scope": "product" if product_id else "lake",
        "subject_id": str(product_id or lake_id),
        "added": len(to_add),
        "dropped": len(to_drop),
        "selection": {**selection, "bound_ids": [str(c) for c in selection["bound_ids"]]},
    }


def scope_connection_ids(
    scoped: TenantSession,
    *,
    lake_id: uuid.UUID,
    product_id: uuid.UUID | None = None,
) -> list[uuid.UUID]:
    """The source set a compile must read, at either scope.

    Exported so the compile path and the plan drafter resolve this one way. The
    plan drafter already accepted a `connection_ids` argument and threaded it all
    the way to `compose.draft_plan_items()` — nothing ever passed one, so every
    compile read every source in the organisation.
    """
    rows, selection = resolve_sources(scoped, lake_id=lake_id, product_id=product_id)
    chosen = [r.id for r in rows if r.id in selection["bound_ids"]]
    if not chosen:
        # Refuse rather than compile nothing. A run over zero sources succeeds
        # and produces an empty graph, which is the worst available outcome
        # because it looks like a pass.
        from ..errors import sources_unchosen  # noqa: PLC0415

        raise sources_unchosen(
            details={
                "scope": "product" if product_id else "lake",
                "available_in_catalogue": len(rows),
            }
        )
    return chosen


def product_connection_ids(scoped: TenantSession, product_id: uuid.UUID) -> list[uuid.UUID]:
    """Product-scoped source set, for callers that only hold a product id."""
    rows, selection = _resolve_sources(scoped, product_id)
    return [r.id for r in rows if r.id in selection["bound_ids"]]


@router.get("/products/{product_id}/concepts")
def product_concepts(
    product_id: uuid.UUID,
    q: str | None = None,
    node_type: str | None = None,
    layer: str | None = Query(default=None, description="own | inherited | all"),
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """This product's Atlas — **its own meaning over the lake's shared layer**.

    Every concept says which layer it came from, so a steward can see at a
    glance what this product has actually decided for itself versus what it is
    taking from the lake. Hiding that would make an overridden definition look
    like an ordinary one.
    """
    p = _product(scoped, product_id)
    rows = scoped.session.execute(
        sqltext(_OVERLAY), {"lake": p.lake_id, "prod": product_id}
    ).all()

    # Which shared paths this product has shadowed — computed from the same
    # result set rather than a second query, so the two can never disagree.
    owned_paths = {r.path for r in rows if r.product_id is not None}
    shadowed = set()
    if owned_paths:
        others = scoped.session.execute(
            sqltext(
                "SELECT path FROM helix_concepts WHERE lake_id = :l AND product_id IS NULL "
                "AND recorded_to IS NULL AND path = ANY(:paths)"
            ),
            {"l": p.lake_id, "paths": list(owned_paths)},
        ).all()
        shadowed = {o.path for o in others}

    out = []
    for r in rows:
        if q and q.lower() not in f"{r.title or ''} {r.path} {r.description or ''}".lower():
            continue
        if node_type and r.node_type != node_type:
            continue
        is_own = r.product_id is not None
        if layer == "own" and not is_own:
            continue
        if layer == "inherited" and is_own:
            continue
        out.append(
            {
                "id": str(r.id),
                "path": r.path,
                "title": r.title,
                "description": r.description,
                "type": r.node_type,
                "namespace": r.namespace,
                "lifecycle": r.lifecycle,
                "sensitivity": r.sensitivity,
                "certification": r.certification,
                "via_autopilot": r.via_autopilot,
                "not_definitions": r.not_definitions or [],
                "has_anti_definition": bool(r.not_definitions),
                "layer": "product" if is_own else "lake",
                # The interesting case: this product redefined something the
                # lake already says. Marked, because a silent override is how
                # two products drift apart without anyone noticing.
                "overrides_lake": is_own and r.path in shadowed,
                "trust_tier": trust.trust_tier(r.frontmatter or {}),
                "updated_at": r.updated_at.isoformat() if r.updated_at else None,
            }
        )

    return {
        "product": {"id": str(p.id), "name": p.name},
        "concepts": out,
        # Counts describe the OVERLAY, not the current view — they are computed
        # over every resolved row regardless of the caller's filters. A header
        # reading "0 inherited" merely because the user clicked the "Own" filter
        # would be a lie about the product's composition, and the composition is
        # exactly what this number exists to communicate. `shown` carries the
        # filtered count, which is the only thing the filters legitimately move.
        "counts": {
            "total": len(rows),
            "own": len(owned_paths),
            "inherited": len(rows) - len(owned_paths),
            "overriding": sum(1 for r in rows if r.product_id is not None and r.path in shadowed),
            "shown": len(out),
        },
        "note": (
            "Product layer resolves over lake layer on the same path. An inherited concept is "
            "edited in the lake's Atlas and changes for every product; overriding it here forks "
            "it for this product alone."
        ),
    }


@router.get("/products/{product_id}/graph")
def product_graph(
    product_id: uuid.UUID,
    limit: int = Query(default=400, le=1200),
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """This product's graph — **read through the method it compiles with**.

    Dispatching matters here for the same reason it matters on compile: a
    product set to `okf_files` must be drawn from its BUNDLE, following the
    markdown links, because that is the representation's whole claim. Reading
    Postgres regardless would show a correct-looking graph assembled from a
    store the bundle does not contain — and a rendering bug in the bundle would
    be invisible, which is precisely what the OKF method exists to make
    impossible.
    """
    p = _product(scoped, product_id)

    from ..compile import resolve_method  # noqa: PLC0415

    method = resolve_method(p.compilation_method)
    if method.key != "pg_edges":
        view = method.graph(
            scoped, lake_id=p.lake_id, product_id=product_id, limit=limit
        )
        return {
            **view.as_dict(),
            "method": method.key,
            # Stated, never assumed: a projection answers from a snapshot, and
            # a stale one served as current is how two screens disagree.
            "note": (
                f"Read from the {method.label} projection."
                + (" It is STALE — the concepts have moved since it was rendered; "
                   "recompile to refresh." if view.stale else "")
            ),
        }

    rows = scoped.session.execute(
        sqltext(_OVERLAY + " LIMIT :lim"),
        {"lake": p.lake_id, "prod": product_id, "lim": limit},
    ).all()

    ids = [r.id for r in rows]
    edges = (
        scoped.session.execute(
            sqltext(
                """
                SELECT e.from_concept_id, e.to_concept_id, et.key AS edge_type,
                       e.family, e.proposal_state, e.product_id
                FROM helix_edges e
                JOIN helix_edge_type_registry et ON et.id = e.edge_type_id
                WHERE e.lake_id = :l AND e.recorded_to IS NULL
                  AND (e.product_id = :p OR e.product_id IS NULL)
                  AND e.from_concept_id = ANY(:ids) AND e.to_concept_id = ANY(:ids)
                """
            ),
            {"l": p.lake_id, "p": product_id, "ids": ids},
        ).all()
        if ids
        else []
    )

    return {
        "product": {"id": str(p.id), "name": p.name},
        "nodes": [
            {
                "id": str(r.id),
                "path": r.path,
                "title": r.title,
                "type": r.node_type,
                "namespace": r.namespace,
                "certification": r.certification,
                "sensitivity": r.sensitivity,
                "layer": "product" if r.product_id else "lake",
            }
            for r in rows
        ],
        "edges": [
            {
                "from": str(e.from_concept_id),
                "to": str(e.to_concept_id),
                "edge_type": e.edge_type,
                "family": e.family,
                "state": e.proposal_state,
                "layer": "product" if e.product_id else "lake",
            }
            for e in edges
        ],
        "truncated": len(rows) >= limit,
    }


@router.post("/products/{product_id}/concepts/{concept_id}:fork")
def fork_to_product(
    product_id: uuid.UUID, concept_id: uuid.UUID, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """Take a lake concept and give this product its own version of it.

    **This is a deliberate divergence, not a fix.** Afterwards the two say
    different things about the same path, and both are correct for their own
    product. The lake's version keeps serving every other product, and the
    Atlas marks this one as overriding — because a silent fork is how two
    teams end up quoting different numbers from the same platform.
    """
    from .. import ledger

    p = _product(scoped, product_id)
    src = _one(
        scoped,
        """
        SELECT path, title, description, body_md, namespace, node_type_id,
               sensitivity, frontmatter, not_definitions
        FROM helix_concepts
        WHERE id = :c AND lake_id = :l AND product_id IS NULL AND recorded_to IS NULL
        """,
        c=concept_id,
        l=p.lake_id,
    )
    if src is None:
        raise not_found(
            message="No such lake-level concept. Only inherited concepts can be forked — "
            "this product's own concepts are edited directly."
        )

    existing = _one(
        scoped,
        "SELECT id FROM helix_concepts WHERE lake_id = :l AND product_id = :p "
        "AND path = :path AND recorded_to IS NULL",
        l=p.lake_id,
        p=product_id,
        path=src.path,
    )
    if existing:
        from ..errors import key_taken

        raise key_taken(
            message="This product already has its own version of that concept.",
            details={"path": src.path},
        )

    row = _one(
        scoped,
        """
        INSERT INTO helix_concepts
            (org_id, lake_id, product_id, namespace, path, title, description,
             body_md, node_type_id, sensitivity, frontmatter, not_definitions,
             certification, lifecycle, authored_by_user_id)
        VALUES (helix_current_org(), :l, :p, :ns, :path, :title, :desc, :body,
                :nt, :sens, CAST(:fm AS jsonb), CAST(:nd AS jsonb),
                -- A fork starts UNCERTIFIED however well-certified its parent
                -- was: the certificate attested to the lake's wording, and this
                -- is about to say something different.
                'uncertified', 'active', :by)
        RETURNING id, path
        """,
        l=p.lake_id,
        p=product_id,
        ns=src.namespace,
        path=src.path,
        title=src.title,
        desc=src.description,
        body=src.body_md,
        nt=src.node_type_id,
        sens=src.sensitivity,
        fm=_json(src.frontmatter or {}),
        nd=_json(src.not_definitions or []),
        by=scoped.principal.user_id,
    )

    ledger.write(
        scoped,
        event_type="concept.forked_to_product",
        actor=ledger.Actor(actor_type="user", actor_id=str(scoped.principal.user_id)),
        subject_kind="concept",
        subject_id=row.id,
        lake_id=p.lake_id,
        payload={"path": src.path, "product": p.key, "from_layer": "lake"},
    )
    scoped.session.commit()

    return {
        "id": str(row.id),
        "path": row.path,
        "layer": "product",
        "certification": "uncertified",
        "note": (
            "This product now has its own definition of this path, which resolves over the "
            "lake's. It starts uncertified — the previous certificate attested to the lake's "
            "wording, not to what you are about to write here."
        ),
    }


def _json(value: Any) -> str:
    import json

    return json.dumps(value)


# --------------------------------------------------------------------------- #
#  Compilation method — which representation this product's meaning lives in
# --------------------------------------------------------------------------- #
@router.get("/compile/methods", tags=["product"])
def compilation_methods(scoped: TenantSession = Depends(get_scoped)) -> dict[str, Any]:
    """Every registered method, with whether this deployment can run it.

    **Unavailable methods are listed, not hidden.** A picker that omits Neo4j
    because it is not implemented teaches the operator it is not planned; one
    that greys it out saying what it needs teaches them what to do next.
    """
    from ..compile import default_method, list_methods  # noqa: PLC0415

    return {"methods": list_methods(scoped), "default": default_method()}


class ProductPatch(BaseModel):
    name: str | None = None
    description: str | None = None
    #: `None` here means "not being changed". Clearing a choice back to the
    #: platform default is a separate, explicit act — see `reset_method`.
    compilation_method: str | None = None


@router.patch("/products/{product_id}", tags=["product"])
def update_product(
    product_id: uuid.UUID,
    body: ProductPatch,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """Edit a product's identity and its compilation method.

    This route did not exist. `api.updateProduct` had been in the client for
    some time calling `PATCH /products/{id}`, and nothing served it — so every
    save from a product settings screen would have 405'd.

    **Changing the method does not recompile.** The existing meaning stays
    exactly as it is until somebody runs a compile, because silently rebuilding
    a product's graph as a side effect of a settings change is the kind of
    surprise that costs a steward a day.
    """
    from .. import ledger  # noqa: PLC0415
    from ..compile import METHODS  # noqa: PLC0415
    from ..errors import invalid_action  # noqa: PLC0415

    p = _product(scoped, product_id)

    sets, params = [], {"p": product_id}
    if body.name is not None:
        sets.append("name = :name")
        params["name"] = body.name
    if body.description is not None:
        sets.append("description = :desc")
        params["desc"] = body.description
    if body.compilation_method is not None:
        if body.compilation_method not in METHODS:
            raise invalid_action(
                message=f"{body.compilation_method!r} is not a compilation method.",
                details={"known": sorted(METHODS)},
            )
        sets.append("compilation_method = :cm")
        params["cm"] = body.compilation_method

    if not sets:
        return {"product_id": str(product_id), "changed": []}

    scoped.session.execute(
        sqltext(
            f"UPDATE helix_context_products SET {', '.join(sets)}, updated_at = now() "
            f"WHERE id = :p"
        ),
        params,
    )
    ledger.write(
        scoped,
        event_type="product.updated",
        subject_kind="context_product",
        subject_id=product_id,
        lake_id=p.lake_id,
        actor=ledger.Actor.user(scoped.principal.user_id),
        payload={
            "name": body.name,
            "compilation_method": body.compilation_method,
            "note": "changing the method does not recompile; existing meaning is untouched",
        },
    )
    scoped.session.commit()
    scoped.renew_context()

    row = _one(
        scoped,
        "SELECT name, description, compilation_method FROM helix_context_products WHERE id = :p",
        p=product_id,
    )
    return {
        "product_id": str(product_id),
        "name": row.name,
        "description": row.description,
        "compilation_method": row.compilation_method,
        "changed": [s.split(" =")[0] for s in sets],
    }


# --------------------------------------------------------------------------- #
#  Method comparison — the evidence the default is meant to move on
# --------------------------------------------------------------------------- #
class EvalQuestionIn(BaseModel):
    question: str
    #: Concept paths a good answer must surface. Empty is allowed and means
    #: "measure latency and coverage for this one, exclude it from accuracy" —
    #: never "the right answer is nothing".
    expected: list[str] = []
    note: str | None = None


@router.post("/products/{product_id}/evaluation/questions", tags=["product"])
def add_evaluation_question(
    product_id: uuid.UUID,
    body: EvalQuestionIn,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """Add a question the comparison runs through every method."""
    p = _product(scoped, product_id)
    scoped.session.execute(
        sqltext(
            """
            INSERT INTO helix_evaluation_questions
                (org_id, lake_id, product_id, question, expected, note, added_by)
            VALUES (helix_current_org(), :l, :p, :q, CAST(:e AS jsonb), :n, :by)
            ON CONFLICT (org_id, lake_id, product_id, question) DO UPDATE
               SET expected = EXCLUDED.expected, note = EXCLUDED.note, updated_at = now()
            """
        ),
        {
            "l": p.lake_id, "p": product_id, "q": body.question,
            "e": _json(body.expected), "n": body.note,
            "by": scoped.principal.user_id,
        },
    )
    scoped.session.commit()
    return {"question": body.question, "labelled": bool(body.expected)}


@router.get("/products/{product_id}/evaluation/questions", tags=["product"])
def list_evaluation_questions(
    product_id: uuid.UUID, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    p = _product(scoped, product_id)
    rows = scoped.session.execute(
        sqltext(
            "SELECT question, expected, note FROM helix_evaluation_questions "
            " WHERE lake_id = :l AND product_id = :p ORDER BY created_at"
        ),
        {"l": p.lake_id, "p": product_id},
    ).mappings().all()
    return {
        "questions": [
            {"question": r["question"], "expected": r["expected"] or [], "note": r["note"]}
            for r in rows
        ],
        "labelled": sum(1 for r in rows if r["expected"]),
    }


@router.post("/products/{product_id}/evaluation:run", tags=["product"])
def run_evaluation(
    product_id: uuid.UUID, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """Run every available method over this product's question set.

    **Compares retrieval, not compilation.** Each method answers from whatever
    it last projected, so a method that has never compiled scores zero coverage
    — a true statement about it, and visibly different from scoring poorly on
    questions it did answer.
    """
    from ..compile import evaluate  # noqa: PLC0415

    p = _product(scoped, product_id)
    result = evaluate.run(scoped, lake_id=p.lake_id, product_id=product_id)
    scoped.session.commit()
    return result


@router.get("/products/{product_id}/evaluation", tags=["product"])
def evaluation_history(
    product_id: uuid.UUID, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """Past comparisons, newest first, plus what the default should be."""
    from ..compile.registry import recommended_default  # noqa: PLC0415

    p = _product(scoped, product_id)
    rows = scoped.session.execute(
        sqltext(
            "SELECT metric, winner, questions, labelled, inconclusive_reason, "
            "       results, measured_at "
            "  FROM helix_method_evaluations "
            " WHERE lake_id = :l AND product_id = :p "
            " ORDER BY measured_at DESC LIMIT 10"
        ),
        {"l": p.lake_id, "p": product_id},
    ).mappings().all()
    return {
        "runs": [
            {
                "metric": r["metric"], "winner": r["winner"],
                "questions": r["questions"], "labelled": r["labelled"],
                "inconclusive_reason": r["inconclusive_reason"],
                "results": r["results"],
                "measured_at": r["measured_at"].isoformat() if r["measured_at"] else None,
            }
            for r in rows
        ],
        "recommended_default": recommended_default(scoped),
    }
