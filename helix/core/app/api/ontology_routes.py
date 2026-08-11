"""The Ontology Hub — starting a lake from a published vocabulary rather than
from an empty page.

A steward opening a new Context Lake faces the hardest screen in the product:
nothing, and a prompt to define meaning. The Hub answers it with twenty packs
mined from sources that already encode a domain — OGIT's enterprise namespaces,
the W3C's provenance and organisation vocabularies, Schema.org's class tree —
so the first act is *reviewing* a domain model rather than inventing one.

**Four steps, and only the last one writes.**

``browse`` → ``preview`` → ``propose`` → ``accept``

The split exists because installing a pack into the catalogue and importing it
into a lake are different decisions with different blast radii. A pack in the
catalogue is a definition nobody has adopted. Previewing it against a specific
lake is where the interesting question lives — *what does this collide with?* —
and that question has no answer until a lake is named. Propose records the
intent and writes nothing; accept is the only door to the graph, and it goes
through the same `write_concept` / `write_edge` path as every hand-authored
concept, so certification, revision history and the ledger all apply.

Two properties worth stating because they are easy to get wrong:

* **Preview and accept read the same stored items.** Re-deriving a pack from its
  source at accept time would mean approving one thing and importing another.
* **A collision is never resolved silently.** A path the lake already holds is
  reported with both readings; the import skips it unless a steward says
  otherwise. Overwriting a certified concept with a stock definition is the
  single worst thing this feature could do.
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text as sqltext

from ..db.session import Principal, TenantSession
from ..errors import not_found
from ..graph import pack_import
from ..ledger import Actor
from .deps import get_principal, get_scoped

router = APIRouter(prefix="/helix/api/v1", tags=["ontology"])


#: Licence by source host. Resolved from the pack's own ``source_urls`` rather
#: than stored per pack, so a new import cannot arrive licence-less by omission —
#: an unknown host reports as unknown, which is a prompt to check rather than a
#: blank that reads as "no restrictions".
#:
#: ``share_alike`` is the field that matters. CC BY-SA obliges a customer
#: deliverable built on those packs to be licensed under compatible terms, and
#: that is a decision somebody makes before shipping, not after — so it renders
#: on the pack screen where the adopt button is, not in a NOTICE file nobody
#: opens.
_LICENCES: dict[str, dict[str, Any]] = {
    "github.com/arago": {"name": "MIT", "holder": "arago / Almato AI GmbH",
                         "share_alike": False},
    "spec.edmcouncil.org": {"name": "MIT", "holder": "EDM Council / OMG",
                            "share_alike": False},
    "schema.org": {"name": "CC BY-SA 3.0", "holder": "Schema.org",
                   "share_alike": True,
                   "warning": "Share-alike. Distributing an adaptation of these "
                              "terms obliges you to license it under CC BY-SA 3.0 "
                              "or a compatible licence."},
    "www.w3.org": {"name": "W3C Software and Document Licence", "holder": "W3C",
                   "share_alike": False},
    "xmlns.com/foaf": {"name": "CC BY 1.0", "holder": "FOAF project",
                       "share_alike": False},
    "hl7.org": {"name": "CC0 1.0 (public domain)", "holder": "HL7 International",
                "share_alike": False},
}


def _licence(source_urls: list[str] | None, provenance: str) -> dict[str, Any]:
    """Every licence that applies, not the first one matched.

    A pack derived from more than one source carries more than one obligation,
    and returning whichever URL happened to be listed first reports a licence
    that depends on list order. `share_alike` is true if ANY applicable licence
    is share-alike, because the strictest obligation is the one that governs.
    """
    matched: list[dict[str, Any]] = []
    for url in source_urls or []:
        for host, lic in _LICENCES.items():
            if host in url and lic not in matched:
                matched.append({**lic, "source": url})

    if not matched:
        if provenance == "builtin":
            return {"name": "Authored in this platform", "holder": "This organisation",
                    "share_alike": False, "applies": []}
        return {"name": "Unknown", "holder": None, "share_alike": None, "applies": [],
                "warning": "No licence could be resolved from this pack's sources. "
                           "Check before publishing anything derived from it."}

    share_alike = any(m.get("share_alike") for m in matched)
    warnings = [m["warning"] for m in matched if m.get("warning")]
    return {
        "name": " + ".join(dict.fromkeys(m["name"] for m in matched)),
        "holder": " / ".join(dict.fromkeys(m["holder"] for m in matched if m["holder"])),
        "share_alike": share_alike,
        "applies": matched,
        **({"warning": " ".join(warnings)} if warnings else {}),
    }


# --------------------------------------------------------------------------- #
#  Browse
# --------------------------------------------------------------------------- #
@router.get("/ontology/packs")
def list_packs(scoped: TenantSession = Depends(get_scoped)) -> dict[str, Any]:
    """The catalogue, grouped by domain.

    Grouped rather than flat because a steward arrives knowing their vertical
    and not our pack keys, and a flat list of twenty sorted by concept count
    buries the healthcare pack under Schema.org's organisations.
    """
    packs = [
        {**p, "licence": _licence(p.get("source_urls"), p["provenance"])}
        for p in pack_import.list_packs(scoped)
    ]

    by_domain: dict[str, list[dict[str, Any]]] = {}
    for p in packs:
        by_domain.setdefault(p["domain"], []).append(p)

    return {
        "packs": packs,
        "domains": [
            {
                "domain": d,
                "packs": sorted(items, key=lambda x: -x["concept_count"]),
                "concept_count": sum(i["concept_count"] for i in items),
            }
            for d, items in sorted(by_domain.items())
        ],
        "totals": {
            "packs": len(packs),
            "concepts": sum(p["concept_count"] for p in packs),
            "edges": sum(p["edge_count"] for p in packs),
        },
        # Counted rather than listed: a steward scanning a catalogue needs to
        # know at a glance whether anything here carries share-alike terms.
        "share_alike_packs": sorted(
            p["key"] for p in packs if p["licence"].get("share_alike")
        ),
    }


@router.get("/ontology/packs/{pack_key}")
def get_pack(pack_key: str, scoped: TenantSession = Depends(get_scoped)) -> dict[str, Any]:
    """One pack's full contents, for reading before adopting."""
    row = scoped.session.execute(
        sqltext(
            """
            SELECT key, title, domain, description, version, provenance,
                   source_urls, concept_count, edge_count
              FROM helix_ontology_packs WHERE org_id = :org AND key = :k
            """
        ),
        {"org": scoped.org_id, "k": pack_key},
    ).first()
    if row is None:
        raise not_found(message=f"No ontology pack {pack_key!r} is installed.")

    items = pack_import.catalogue_items(scoped, pack_key)
    concepts = [i for i in items if i["item_kind"] == "concept"]
    edges = [i for i in items if i["item_kind"] == "edge"]

    types: dict[str, int] = {}
    for c in concepts:
        types[c["node_type"]] = types.get(c["node_type"], 0) + 1
    families: dict[str, int] = {}
    for e in edges:
        families[e["edge_type"]] = families.get(e["edge_type"], 0) + 1

    return {
        "key": row.key, "title": row.title, "domain": row.domain,
        "description": row.description, "version": row.version,
        "provenance": row.provenance, "source_urls": row.source_urls or [],
        "licence": _licence(row.source_urls, row.provenance),
        "concepts": [
            {"path": c["path"], "title": c["title"], "node_type": c["node_type"],
             "description": c["description"]}
            for c in concepts
        ],
        "edges": [
            {"edge_type": e["edge_type"], "from": e["from_path"], "to": e["to_path"]}
            for e in edges
        ],
        "node_types": dict(sorted(types.items(), key=lambda kv: -kv[1])),
        "edge_types": dict(sorted(families.items(), key=lambda kv: -kv[1])),
    }


# --------------------------------------------------------------------------- #
#  Preview — the only screen where the lake matters
# --------------------------------------------------------------------------- #
@router.get("/lakes/{lake_id}/ontology/packs/{pack_key}/preview")
def preview_pack(
    lake_id: uuid.UUID,
    pack_key: str,
    product_id: uuid.UUID | None = None,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """What accepting this pack into THIS lake would do.

    Computed live rather than cached: a preview is only worth showing if it
    reflects the lake as it is now, and a lake moves.
    """
    view = pack_import.preview(
        scoped, pack_key=pack_key, lake_id=lake_id, product_id=product_id)
    return view.as_dict()


# --------------------------------------------------------------------------- #
#  Propose — records intent, writes nothing
# --------------------------------------------------------------------------- #
class ProposeBody(BaseModel):
    pack_key: str = Field(min_length=1, max_length=120)
    product_id: uuid.UUID | None = None


@router.post("/lakes/{lake_id}/ontology/imports")
def propose_import(
    lake_id: uuid.UUID,
    body: ProposeBody,
    scoped: TenantSession = Depends(get_scoped),
    principal: Principal = Depends(get_principal),
) -> dict[str, Any]:
    """Raise a pack import for review. **Creates no concepts.**

    The response carries ``concepts_written: 0`` explicitly rather than leaving
    it to be inferred. An import that quietly wrote on propose would be
    indistinguishable from one that did not, until somebody looked at the graph.
    """
    return pack_import.propose(
        scoped, lake_id=lake_id, pack_key=body.pack_key,
        product_id=body.product_id, requested_by=principal.user_id,
    )


# --------------------------------------------------------------------------- #
#  Accept — the only door to the graph
# --------------------------------------------------------------------------- #
class AcceptBody(BaseModel):
    #: Paths the steward chose NOT to import, typically because the preview
    #: showed a collision they want to keep. Named rather than positional so a
    #: reordered preview cannot skip the wrong concept.
    skip_paths: list[str] = Field(default_factory=list)


@router.post("/ontology/imports/{import_id}:accept")
def accept_import(
    import_id: uuid.UUID,
    body: AcceptBody,
    scoped: TenantSession = Depends(get_scoped),
    principal: Principal = Depends(get_principal),
) -> dict[str, Any]:
    """Write the approved pack into the lake.

    Everything goes through the normal concept and edge write path, so an
    imported concept is indistinguishable from a hand-authored one afterwards —
    same revision history, same certification ladder, same ledger entries. That
    is deliberate: a pack is a starting point, not a separate class of object
    that behaves differently forever.
    """
    return pack_import.accept(
        scoped,
        import_id=import_id,
        actor=Actor.user(principal.user_id),
        decided_by=principal.user_id,
        skip_paths=set(body.skip_paths) or None,
    )


@router.get("/lakes/{lake_id}/ontology/imports")
def list_imports(
    lake_id: uuid.UUID, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """Which packs have been proposed or adopted into this lake, and by whom."""
    rows = scoped.session.execute(
        sqltext(
            """
            SELECT i.id, p.key, p.title, p.domain, i.state, i.requested_by,
                   i.decided_by, i.created_at, i.preview
              FROM helix_pack_imports i
              JOIN helix_ontology_packs p
                ON p.id = i.pack_id AND p.org_id = i.org_id
             WHERE i.org_id = :org AND i.lake_id = :lake
             ORDER BY i.created_at DESC
            """
        ),
        {"org": scoped.org_id, "lake": lake_id},
    ).all()
    return {
        "imports": [
            {
                "import_id": str(r.id), "pack_key": r.key, "pack_title": r.title,
                "domain": r.domain, "state": r.state,
                "requested_by": str(r.requested_by) if r.requested_by else None,
                "decided_by": str(r.decided_by) if r.decided_by else None,
                "created_at": r.created_at.isoformat() if r.created_at else None,
                "summary": (r.preview or {}).get("summary"),
            }
            for r in rows
        ]
    }
