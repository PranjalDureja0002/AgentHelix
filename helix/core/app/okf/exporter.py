"""
A lake, as an OKF bundle — in memory, so it can be checked before it is written.

The writer materialises a bundle on disk. This assembles the same bundle as an
object, which is what lets conformance and health run *before* an export rather
than after: a steward should see "this would export with 3 broken links" on the
screen where they press Export, not discover it from a file somebody else
opened a week later.

**One assembly path, two destinations.** `bundle_for_lake` builds it; the writer
serialises it; conformance reads it. If the export path built its files
differently from the path we validate, the report would describe a bundle
nobody ever receives — which is worse than no report, because it is a report
that is believed.

The directory layout mirrors the concept's own `path`, which is already a
`namespace/kind/name` shape. OKF §3 is explicit that structure is the
producer's choice, so we keep the one the graph already uses rather than
inventing a second hierarchy that would have to be kept in step.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import text as sqltext

from .reader import Bundle, OKFConcept
from .writer import generate_indexes

if TYPE_CHECKING:  # pragma: no cover
    from ..db.session import TenantSession


def bundle_for_lake(
    scoped: "TenantSession",
    *,
    lake_id: uuid.UUID,
    include_proposed: bool = False,
) -> Bundle:
    """Assemble the OKF bundle this lake would export.

    ``include_proposed`` defaults False for the same reason the RDF export does:
    a proposed edge is a suggestion nobody has accepted, and shipping it as an
    ordinary link presents the platform's guesses as the organisation's facts.
    """
    rows = scoped.session.execute(
        sqltext(
            """
            SELECT c.id, c.path, c.title, c.description, c.body_md, c.frontmatter,
                   c.namespace, c.certification, c.lifecycle, c.effective_from,
                   c.owner_user_id, c.not_definitions, c.updated_at, c.created_at,
                   nt.key AS node_type
              FROM helix_concepts c
              JOIN helix_node_type_registry nt
                ON nt.id = c.node_type_id AND nt.org_id = c.org_id
             WHERE c.org_id = :org AND c.lake_id = :lake AND c.recorded_to IS NULL
             ORDER BY c.path
            """
        ),
        {"org": scoped.org_id, "lake": lake_id},
    ).all()

    # Every accepted edge, so a concept body can carry real markdown links. The
    # graph is the source of relationships; the body is where OKF expresses
    # them, and §6.1 says a link IS the relationship assertion.
    edges = scoped.session.execute(
        sqltext(
            """
            SELECT a.path AS from_path, b.path AS to_path, b.title AS to_title,
                   r.key AS edge_type
              FROM helix_edges e
              JOIN helix_edge_type_registry r
                ON r.id = e.edge_type_id AND r.org_id = e.org_id
              JOIN helix_concepts a ON a.id = e.from_concept_id
               AND a.org_id = e.org_id AND a.recorded_to IS NULL
              JOIN helix_concepts b ON b.id = e.to_concept_id
               AND b.org_id = e.org_id AND b.recorded_to IS NULL
             WHERE e.org_id = :org AND e.lake_id = :lake AND e.recorded_to IS NULL
               AND (:proposed OR e.proposal_state = 'accepted')
             ORDER BY a.path, r.key
            """
        ),
        {"org": scoped.org_id, "lake": lake_id, "proposed": include_proposed},
    ).all()

    outgoing: dict[str, list[Any]] = {}
    for e in edges:
        outgoing.setdefault(e.from_path, []).append(e)

    concepts: list[OKFConcept] = []
    for r in rows:
        fm: dict[str, Any] = dict(r.frontmatter or {})
        # The registry is the truth about type, not whatever an older
        # frontmatter blob happens to hold.
        fm["type"] = r.node_type
        if r.title:
            fm["title"] = r.title
        if r.description:
            fm["description"] = r.description
        if r.not_definitions:
            # The anti-definition. Always retrieved with its concept and never
            # ranked out, so it exports too — "attrition is not turnover" is
            # exactly the correction a model needs and similarity search
            # discards.
            fm["not"] = r.not_definitions
        # Certification is OUR ladder, not OKF's; it maps onto §5.4's smaller
        # vocabulary rather than being invented as a new top-level key.
        fm["status"] = _okf_status(r.lifecycle, r.certification)
        fm.setdefault("generated", {
            "by": "helix/0.1.0",
            "at": (r.updated_at or r.created_at).isoformat()
            if (r.updated_at or r.created_at) else None,
        })

        concepts.append(OKFConcept(
            path=_file_path(r.path),
            frontmatter=fm,
            body=_body(r, outgoing.get(r.path, [])),
            warnings=[],
        ))

    return Bundle(
        concepts=concepts,
        # §12 — declared so a consumer knows what it is reading. The only place
        # frontmatter is permitted in an index.
        okf_version="0.2",
        indexes=generate_indexes(concepts, bundle_name=str(lake_id)),
        log=None,
        warnings=[],
    )


def _file_path(concept_path: str) -> str:
    """A concept path as a bundle-relative `.md` file."""
    p = str(concept_path).strip("/")
    return p if p.endswith(".md") else f"{p}.md"


def _okf_status(lifecycle: str | None, certification: str | None) -> str:
    """Our lifecycle, expressed in OKF §5.4's three values.

    OKF has `draft | stable | deprecated` and we have more states than that.
    Mapping down rather than exporting our own vocabulary keeps the file
    readable by any OKF consumer; the richer state stays in the platform, which
    is where it is actionable.
    """
    if (lifecycle or "").lower() in ("deprecated", "retired", "archived"):
        return "deprecated"
    if (certification or "uncertified") == "uncertified":
        return "draft"
    return "stable"


def _body(row: Any, edges: list[Any]) -> str:
    """The concept body, with its relationships as real markdown links.

    Links are bundle-relative and absolute (`/path.md`), which §6.1 calls the
    recommended form because it survives a document being moved.
    """
    parts: list[str] = []
    body = (row.body_md or "").strip()
    if body:
        parts.append(body)
    elif row.description:
        parts.append(f"# Definition\n\n{row.description.strip()}")

    if edges:
        lines = ["# Relationships", ""]
        for e in edges:
            # The edge TYPE is stated in the prose, because §6.1 is explicit
            # that a markdown link carries no type of its own — the kind of
            # relationship is conveyed by the surrounding words.
            verb = e.edge_type.replace("_", " ")
            lines.append(f"* {verb} — [{e.to_title or e.to_path}]"
                         f"(/{_file_path(e.to_path)})")
        parts.append("\n".join(lines))

    return "\n\n".join(parts).strip() + "\n"
