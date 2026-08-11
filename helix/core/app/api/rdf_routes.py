"""RDF out, and a SPARQL door.

An enterprise ontology team lives in Turtle and SPARQL. Telling them to learn a
REST API is how a platform gets rejected by the people it is for — so the graph
projects into RDF on demand, answers, and throws the projection away.

**PostgreSQL stays the system of record.** There is no synchronised triple
store here and there will not be: two systems of record for one graph is two
answers to every question, and the second one is always stale.

Every response carries its fidelity note. An export that does not say what it
dropped will be re-imported, and the review history will be gone.
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

from ..db.session import TenantSession
from ..errors import invalid_action
from ..graph import rdf_export, shapes
from ..okf import conformance, schemas
from .deps import get_scoped

router = APIRouter(prefix="/helix/api/v1", tags=["rdf"])


@router.get("/lakes/{lake_id}/export.ttl")
def export_turtle(
    lake_id: uuid.UUID,
    include_proposed: bool = False,
    product_id: uuid.UUID | None = None,
    scoped: TenantSession = Depends(get_scoped),
) -> Response:
    """The lake as Turtle.

    `include_proposed` defaults to False: a proposed edge is a suggestion nobody
    has accepted, and exporting it as an ordinary triple presents the platform's
    guesses as the organisation's facts.
    """
    ttl, report = rdf_export.to_turtle(
        scoped, lake_id=lake_id, product_id=product_id,
        include_proposed=include_proposed)

    # The fidelity note rides on the response itself, not only in a sibling
    # endpoint nobody calls. A file that travels without it is a file whose
    # limits travel nowhere.
    header = (
        "# Exported from PwC AgentHelix.\n"
        "#\n"
        f"# {report.concepts} concepts, {report.edges} relationships, "
        f"{report.triples} triples.\n"
        "#\n"
        "# FIDELITY: concepts export whole. Edge REASONING does not — proposal\n"
        "# state, confidence and the inference rule behind an edge have no RDF\n"
        "# equivalent and are dropped. Re-importing this file will not restore\n"
        "# your review history.\n"
        "#\n"
    ) + "".join(f"#   dropped: {d}\n" for d in report.dropped_properties) + "#\n\n"

    return Response(
        content=header + ttl,
        media_type="text/turtle",
        headers={
            "Content-Disposition": f'attachment; filename="lake-{lake_id}.ttl"',
            "X-Helix-Triples": str(report.triples),
            "X-Helix-Fidelity": "concepts-whole; edge-reasoning-dropped",
        },
    )


@router.get("/lakes/{lake_id}/export/fidelity")
def export_fidelity(
    lake_id: uuid.UUID,
    product_id: uuid.UUID | None = None,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """What an export would carry and what it would lose — before downloading."""
    _, report = rdf_export.to_turtle(scoped, lake_id=lake_id, product_id=product_id)
    return report.as_dict()


class SparqlBody(BaseModel):
    query: str = Field(min_length=1, max_length=20_000)
    limit: int = Field(default=500, ge=1, le=5000)


@router.post("/lakes/{lake_id}/sparql")
def run_sparql(
    lake_id: uuid.UUID,
    body: SparqlBody,
    product_id: uuid.UUID | None = None,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """Answer one SPARQL query against a fresh, discarded projection."""
    try:
        return rdf_export.sparql(
            scoped, lake_id=lake_id, product_id=product_id,
            query=body.query, limit=body.limit)
    except rdf_export.SparqlUnavailable as exc:
        raise invalid_action(
            message=str(exc),
            remediation="Use the Turtle export and query it in your own tools.",
        ) from exc
    except ValueError as exc:
        # A read-only refusal is a 400 with a reason, not a 500. The caller did
        # something the door does not do, and they can act on being told which.
        raise invalid_action(
            message=str(exc),
            remediation="Use a SELECT, ASK, CONSTRUCT or DESCRIBE form. Writes "
                        "go through the Atlas concept editor, where they are "
                        "reviewed and versioned.",
        ) from exc


# ---------------------------------------------------------------------------
#  SHACL shapes — the constraints, where anyone can read them
# ---------------------------------------------------------------------------
@router.get("/shapes.ttl")
def shapes_turtle() -> Response:
    """The shapes as a real SHACL file.

    This is what makes the claim checkable. Shapes that exist only as Python
    dicts are "SHACL-inspired"; shapes a reference implementation can execute
    are SHACL, and an ontology team can tell the difference in about a minute.
    """
    return Response(
        content=shapes.to_shacl(),
        media_type="text/turtle",
        headers={"Content-Disposition": 'attachment; filename="helix-shapes.ttl"'},
    )


@router.get("/lakes/{lake_id}/shapes/validate")
def validate_shapes(
    lake_id: uuid.UUID,
    reference: bool = False,
    product_id: uuid.UUID | None = None,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """Validate a lake against its node-type shapes.

    The native engine by default — it runs in milliseconds and is what every
    save uses. `reference=true` additionally runs pyshacl over the RDF
    projection, which is the call an ontology team makes to check that our
    shapes really are SHACL rather than merely SHACL-shaped.
    """
    report = shapes.validate(scoped, lake_id=lake_id).as_dict()
    report["severity_to_tier"] = shapes.SEVERITY_TIER
    if reference:
        report["reference_implementation"] = shapes.validate_with_pyshacl(
            scoped, lake_id=lake_id)
    return report


# ---------------------------------------------------------------------------
#  OKF — conformance, health, and the schemas an export carries
# ---------------------------------------------------------------------------
@router.get("/okf/schemas")
def okf_schemas(scoped: TenantSession = Depends(get_scoped)) -> dict[str, Any]:
    """The `_schema/` directory an exported bundle carries.

    Generated from the node-type registry and the SHACL shapes that already
    govern every concept on the way in — so these are not a description of what
    we hope a bundle contains, they are the constraint the editor enforced,
    serialised for anyone else's tooling.
    """
    files = schemas.generate(scoped)
    return {
        "files": files,
        "count": len(files),
        "convention": (
            "One schema per node type, discovered by a concept's `type` field, "
            "following the okf-schema project's `_schema/` layout."
        ),
        "note": (
            "Every schema sets additionalProperties: true. OKF §4.1 says "
            "producers MAY add keys and consumers MUST NOT reject unrecognised "
            "ones, so a closed schema would make our own exports non-conformant."
        ),
    }


@router.get("/okf/schemas/{filename}")
def okf_schema_file(
    filename: str, scoped: TenantSession = Depends(get_scoped)
) -> Response:
    """One schema file, servable at a stable URL so `$ref` resolves."""
    files = schemas.generate(scoped)
    if filename not in files:
        raise not_found(
            message=f"No schema named {filename!r}.",
            remediation=f"Available: {', '.join(sorted(files))}",
        )
    return Response(content=files[filename], media_type="application/schema+json")


@router.get("/lakes/{lake_id}/okf/health")
def okf_health(
    lake_id: uuid.UUID,
    as_of: str | None = None,
    product_id: uuid.UUID | None = None,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """Conformance and health for the bundle this lake would export.

    The two are reported separately and must stay that way. Conformance is the
    three rules of OKF §11; health is everything §11 explicitly forbids
    rejecting a bundle for. A screen that merged them into one score would tell
    a steward that a broken link makes their bundle illegal, which is the
    opposite of what the spec says.
    """
    from datetime import date  # noqa: PLC0415

    from ..okf import exporter  # noqa: PLC0415

    bundle = exporter.bundle_for_lake(scoped, lake_id=lake_id)
    when = date.fromisoformat(as_of) if as_of else None

    return {
        "conformance": conformance.check_conformance(bundle).as_dict(),
        "health": conformance.health(bundle, as_of=when).as_dict(),
        "graph": conformance.link_graph(bundle),
    }


# ---------------------------------------------------------------------------
#  Lineage and the ER view — derived on read, stored nowhere
# ---------------------------------------------------------------------------
@router.get("/lakes/{lake_id}/lineage")
def lake_lineage(
    lake_id: uuid.UUID,
    root_id: uuid.UUID | None = None,
    product_id: uuid.UUID | None = None,
    depth: int = 2,
    mode: str = "lineage",
    include_columns: bool = True,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """What feeds what (`mode=lineage`), or how tables relate (`mode=er`).

    Both are computed from the graph at request time. There is no stored
    lineage table, because a second copy of the truth goes stale the first time
    somebody re-runs EXTRACT — and it goes stale *silently*, which is the worst
    way for a lineage diagram to be wrong.
    """
    from ..graph import lineage  # noqa: PLC0415

    if mode not in ("lineage", "er"):
        from ..errors import invalid_action  # noqa: PLC0415

        raise invalid_action(
            message=f"{mode!r} is not a lineage mode.",
            details={"valid": ["lineage", "er"]},
        )

    return lineage.graph_for(
        scoped, lake_id=lake_id, root_id=root_id, product_id=product_id,
        depth=depth, mode=mode, include_columns=include_columns,
    )
