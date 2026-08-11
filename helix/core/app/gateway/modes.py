"""The three consumption modes.

*"We shared the product — but how does the consumer's agent know how to use the
bundle, the index, the concepts?"* The reframe that answers it: **the bundle
never leaves home.** Consumers receive *operations over the bundle*, never the
files, so they never need to understand its structure.

| Mode | Who retrieves and synthesises | Must they understand the bundle? |
|---|---|---|
| **1 · `ask`** — room service | we do, our model | **never** |
| **2 · primitives** — the buffet | they do, their model | only the operations |
| **bundle export** | the coding agent, on files | yes — which is why it is gated |

The export is the one path where a consumer genuinely must understand OKF
structure, and that is exactly why it is approval-gated and discouraged: **the
zip carries the files but none of the machinery.** Retrieval, masking, governed
SQL, citations and revocation all die at the platform boundary. Live consumption
is where the intelligence they would otherwise have to build is already running
— that is what a Context Product *is*.

One certification nuance that must not be blurred: for Mode 1, certifying the
Gateway's answers certifies theirs. For **Mode 2 the platform certifies
retrieval quality, not synthesis** — the suite grades whether `search` and
`get_concept` return the right concepts with the right policy applied. Synthesis
correctness belongs to the consuming team.
"""
from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import text as sqltext

from .. import ledger
from ..db.session import TenantSession
from ..errors import not_found
from ..graph import api as graph_api
from ..graph.asof import TemporalCoordinate, coordinate_from_request
from ..okf import trust
from ..retrieval import pipeline
from .pep import Grant, MaskingPolicy, answer_envelope


# --------------------------------------------------------------------------- #
#  Mode 1 · ask — the Gateway does all the thinking
# --------------------------------------------------------------------------- #
def ask(
    scoped: TenantSession,
    *,
    question: str,
    grant: Grant,
    actor: ledger.Actor,
    synthesize=None,
    request_id: str | None = None,
) -> dict[str, Any]:
    """One tool. The whole pipeline runs server-side.

    Their integration is about ten lines plus one sentence of prompting — and
    with MCP it is near zero, because the tool description *is* the prompting
    and we wrote it.
    """
    coord = _coord_for(scoped, grant)
    masking = MaskingPolicy(grant.masking_policy)

    # The grant names a product, and the pipeline has always accepted one --
    # they simply never met here. Without it the layer predicate resolves to
    # `product_id IS NULL`, so a product that compiles its OWN meaning layer
    # served nothing at all through the Gateway: every answer came back "I have
    # no governed context for this question", which reads as an empty product
    # rather than as a bug.
    result = pipeline.retrieve(
        scoped, question=question, lake_id=grant.lake_id, coord=coord,
        masking=masking, request_id=request_id, product_id=grant.product_id,
    )

    package = result.package
    answer: str | None = None
    confidence: float | None = None

    if synthesize is not None and package.items:
        # One model call over ~8 WHOLE concepts, not 50 text chunks. The
        # consumption playbook, if the product carries one, orders the Skills
        # server-side before this call.
        answer = synthesize(question, package.to_prompt_context())
        confidence = 0.85 if package.pinned_count else 0.6
    elif not package.items:
        # An honest refusal beats a fabricated answer. `no_grounded_answer` is
        # itself a Learn signal, so a coverage gap that nobody reports still
        # gets counted.
        answer = (
            "I have no governed context for this question in this product. "
            "Nothing was fabricated."
        )
        confidence = 0.0

    citations = _citations(scoped, package)
    entry_id = ledger.write(
        scoped,
        event_type="gateway.answered",
        actor=actor,
        subject_kind="product",
        subject_id=grant.product_id,
        lake_id=grant.lake_id,
        product_version_id=grant.product_version_id,
        payload={
            "mode": "ask",
            "grant_id": str(grant.id),
            "cited": [c["path"] for c in citations],
            "pinned_count": package.pinned_count,
            "truncated": package.truncated,
            "confidence": confidence,
            "hop_ms": result.hop_ms,
        },
        correlation_id=request_id,
    )

    _record_utilization(scoped, grant.lake_id, package, citations)

    return answer_envelope(
        answer=answer,
        citations=citations,
        confidence=confidence,
        product_version=str(grant.product_version_id) if grant.product_version_id else None,
        ledger_id=entry_id,
        resolved_at=package.resolved_at,
        policy_actions=_policy_actions(package, masking),
        warnings=result.warnings,
    )


# --------------------------------------------------------------------------- #
#  Mode 2 · primitives — their model does the thinking
# --------------------------------------------------------------------------- #
def index(scoped: TenantSession, *, grant: Grant) -> dict[str, Any]:
    """The product's table of contents — where the bundle's index surfaces.

    This is OKF's own progressive-disclosure principle, served as an endpoint
    rather than a file: read the index, pick what you need, fetch only that.
    """
    coord = _coord_for(scoped, grant)
    rows = scoped.session.execute(
        sqltext(
            """
            SELECT c.path, c.title, c.description, c.ai_summary,
                   nt.key AS node_type, c.certification, c.sensitivity
            FROM helix_concepts c
            JOIN helix_node_type_registry nt ON nt.id = c.node_type_id
            WHERE c.lake_id = :lake AND c.recorded_to IS NULL
              AND c.lifecycle = 'active'
              AND (c.product_id = :pid OR c.product_id IS NULL)
            ORDER BY nt.key, c.path,
                     (c.product_id IS NOT NULL) DESC   -- product layer wins
            """
        ),
        {"lake": grant.lake_id, "pid": grant.product_id},
    ).all()

    masking = MaskingPolicy(grant.masking_policy)
    grouped: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        # Masked concepts are LISTED but not readable. Omitting them entirely
        # would hide that governed material exists, which is the same mistake as
        # dropping a masked rule from a context package.
        readable = masking._ORDER.get(r.sensitivity, 1) <= masking._ORDER.get(
            masking._max_sensitivity, 1
        )
        grouped.setdefault(r.node_type, []).append(
            {
                "path": r.path, "title": r.title,
                "description": (r.ai_summary or r.description) if readable else None,
                "certification": r.certification,
                "readable": readable,
            }
        )

    return {
        "product_version": str(grant.product_version_id) if grant.product_version_id else None,
        "resolved_at": coord.echo(),
        "concepts_by_type": grouped,
        "total": len(rows),
        "authority": _read_only(),
    }


def search(
    scoped: TenantSession, *, query: str, grant: Grant, limit: int = 10
) -> dict[str, Any]:
    """Seeding, exposed. **The same policy door as `ask`.**"""
    from ..retrieval.seed import get_seeder

    coord = _coord_for(scoped, grant)
    seeder = get_seeder(scoped, lake_id=grant.lake_id)
    seeds = seeder.seed(
        scoped, query=query, lake_id=grant.lake_id, coord=coord, limit=limit,
        product_id=grant.product_id,
    )

    nodes = graph_api.fetch_nodes(
        scoped, lake_id=grant.lake_id, product_id=grant.product_id,
        concept_ids=[s.concept_id for s in seeds],
        coord=coord,
    )
    by_id = {n.id: n for n in nodes}
    masking = MaskingPolicy(grant.masking_policy)

    return {
        "results": [
            {
                "path": by_id[s.concept_id].path,
                "title": by_id[s.concept_id].title,
                "score": s.score,
                # `why` travels to the consumer too: a Mode-2 agent that can see
                # WHY a concept matched can decide whether to trust it.
                "why": s.why,
                "readable": masking.may_read(by_id[s.concept_id]),
            }
            for s in seeds
            if s.concept_id in by_id
        ],
        "resolved_at": coord.echo(),
        "authority": _read_only(),
    }


def get_concept(scoped: TenantSession, *, path: str, grant: Grant) -> dict[str, Any]:
    """One whole concept, with its trust surface."""
    coord = _coord_for(scoped, grant)
    temporal, tparams = __import__(
        "app.graph.asof", fromlist=["temporal_sql"]
    ).temporal_sql("c", coord)

    row = scoped.session.execute(
        sqltext(
            f"""
            SELECT c.id, c.path, c.title, c.description, c.ai_summary, c.body_md,
                   c.frontmatter, c.sensitivity, c.certification, c.lifecycle,
                   c.not_definitions, nt.key AS node_type
            FROM helix_concepts c
            JOIN helix_node_type_registry nt ON nt.id = c.node_type_id
            WHERE c.lake_id = :lake AND c.path = :path AND {temporal}
              AND (c.product_id = :pid OR c.product_id IS NULL)
            ORDER BY (c.product_id IS NOT NULL) DESC   -- product layer wins
            LIMIT 1
            """
        ),
        {"lake": grant.lake_id, "path": path, "pid": grant.product_id, **tparams},
    ).first()

    if row is None:
        raise not_found(message="No such concept in this product.")

    masking = MaskingPolicy(grant.masking_policy)
    order = masking._ORDER
    if order.get(row.sensitivity, 1) > order.get(masking._max_sensitivity, 1):
        # A stub, not a 403: the consumer learns the concept exists and that
        # their grant does not cover it, which is actionable.
        return {
            "path": row.path, "title": row.title, "redacted": True,
            "sensitivity": row.sensitivity,
            "note": "This concept exists but your grant does not permit reading it.",
            "authority": _read_only(),
        }

    return {
        "path": row.path,
        "title": row.title,
        "type": row.node_type,
        "summary": row.ai_summary,
        "description": row.description,
        "body": row.body_md,
        # Anti-definitions travel with the concept, always.
        "not": row.not_definitions or [],
        "trust": trust.summarise(row.frontmatter or {}, row.body_md or ""),
        "certification": row.certification,
        "lifecycle": row.lifecycle,
        "resolved_at": coord.echo(),
        "authority": _read_only(),
    }


def traverse(
    scoped: TenantSession,
    *,
    grant: Grant,
    from_path: str,
    depth: int = 2,
    edge_types: list[str] | None = None,
) -> dict[str, Any]:
    """Let their agent walk the graph itself.

    Bounded exactly as ``neighborhood()`` is, because a consumer-facing
    unbounded traversal is a denial-of-service surface as well as a context-
    window problem.
    """
    coord = _coord_for(scoped, grant)
    root = scoped.session.execute(
        sqltext(
            "SELECT id FROM helix_concepts WHERE lake_id = :l AND path = :p "
            "AND recorded_to IS NULL"
        ),
        {"l": grant.lake_id, "p": from_path},
    ).scalar_one_or_none()

    if root is None:
        raise not_found(message="No such concept in this product.")

    result = graph_api.neighborhood(
        scoped, lake_id=grant.lake_id, product_id=grant.product_id,
        seeds=[root], depth=depth,
        edge_types=edge_types, coord=coord,
    )

    return {
        "nodes": [
            {"path": n.path, "title": n.title, "type": n.node_type,
             "certification": n.certification}
            for n in result.nodes
        ],
        "edges": [
            {"from": str(e.from_id), "edge_type": e.edge_type, "to": str(e.to_id),
             "family": e.family}
            for e in result.edges
        ],
        "truncated": result.truncated,
        "truncation_reason": result.truncation_reason,
        "resolved_at": result.resolved_at,
        "authority": _read_only(),
    }


# --------------------------------------------------------------------------- #
#  The governed middle path — the agent-bundle export
# --------------------------------------------------------------------------- #
def export_agent_bundle(
    scoped: TenantSession, *, grant: Grant, product_version: str
) -> dict[str, str]:
    """`skill_index.md` + one `SKILL.md` per Skill + semantic models.

    The native packaging format of Claude Code, Cursor, Copilot and Cortex Code,
    so a coding agent consumes a Helix product with zero integration work.

    Three rules keep it honest, and they are the difference between a
    distribution and an escape: the bundle is a **version-stamped snapshot**,
    every skill **links back to its live concept URL**, and bundles
    **regenerate on release**. Without those it is a copy that silently ages
    while the lake moves on.
    """
    from ..okf.reader import OKFConcept
    from ..okf.writer import write_skill_md

    rows = scoped.session.execute(
        sqltext(
            """
            SELECT c.path, c.title, c.description, c.body_md, c.frontmatter
            FROM helix_concepts c
            JOIN helix_node_type_registry nt ON nt.id = c.node_type_id
            WHERE c.lake_id = :lake AND c.recorded_to IS NULL
              AND c.lifecycle = 'active' AND nt.key = 'Skill'
            ORDER BY c.path
            """
        ),
        {"lake": grant.lake_id},
    ).all()

    files: dict[str, str] = {}
    entries: list[str] = []

    for r in rows:
        concept = OKFConcept(
            path=f"{r.path}.md", frontmatter=r.frontmatter or {}, body=r.body_md or ""
        )
        name = r.path.rsplit("/", 1)[-1]
        files[f"skills/{name}/SKILL.md"] = write_skill_md(
            concept,
            product_version=product_version,
            concept_url=f"/helix/lakes/{grant.lake_id}/concepts/{r.path}",
        )
        entries.append(f"* [{r.title or name}](skills/{name}/SKILL.md) - {r.description or ''}")

    files["skill_index.md"] = "\n".join(
        [
            f"# Skills · product version {product_version}",
            "",
            "> Version-stamped snapshot. Every skill links back to its live concept.",
            "> Bundles regenerate on release — do not edit these files.",
            "",
            "> **This bundle carries the files but none of the machinery.** "
            "Retrieval, masking, governed SQL, citations and revocation all live "
            "at the platform boundary. Live consumption is where the intelligence "
            "you would otherwise build is already running.",
            "",
            *entries,
        ]
    )
    return files


# --------------------------------------------------------------------------- #
#  helpers
# --------------------------------------------------------------------------- #
def _coord_for(scoped: TenantSession, grant: Grant) -> TemporalCoordinate:
    """A grant pinned to a version reads that version's graph, always."""
    if grant.product_version_id:
        return coordinate_from_request(
            scoped, product_version_id=grant.product_version_id
        )
    return TemporalCoordinate.live()


def _citations(scoped: TenantSession, package) -> list[dict[str, Any]]:
    """Citations carry the concept path AND its version coordinate.

    A citation without a version is a citation to a moving target.
    """
    return [
        {
            "path": item.node.path,
            "title": item.node.title,
            "type": item.node.node_type,
            "certification": item.node.certification,
            "inclusion_reason": item.inclusion_reason,
            "redacted": item.redacted,
        }
        for item in package.items
    ]


def _policy_actions(package, masking: MaskingPolicy) -> list[str]:
    actions: list[str] = []
    redacted = [i for i in package.items if i.redacted]
    if redacted:
        actions.append(
            f"masked {len(redacted)} concept(s) under the grant's policy; their "
            "existence is disclosed, their content is not"
        )
    if package.truncated:
        actions.append(f"trimmed {len(package.trimmed_items)} item(s) to fit the budget")
    if package.pinned_count:
        actions.append(
            f"attached {package.pinned_count} governing concept(s) that ranking "
            "would not have surfaced"
        )
    return actions


def _record_utilization(scoped, lake_id, package, citations) -> None:
    """Retrieved versus cited — the loop that turns the ledger into a signal.

    Built entirely from data already stored. Concepts repeatedly retrieved but
    never cited are dead weight and become a steward queue item; concepts
    carrying many answers are load-bearing and get certification priority.
    """
    cited_paths = {c["path"] for c in citations}
    for item in package.items:
        scoped.session.execute(
            sqltext(
                """
                INSERT INTO helix_concept_utilization
                  (id, org_id, lake_id, concept_id, retrieved_count, cited_count,
                   window_start, window_end, data_class)
                VALUES (:id, :org, :lake, :cid, 1, :cited,
                        date_trunc('day', now()), date_trunc('day', now()) + interval '1 day',
                        'operational_metadata')
                ON CONFLICT (org_id, lake_id, concept_id, window_start)
                DO UPDATE SET
                  retrieved_count = helix_concept_utilization.retrieved_count + 1,
                  cited_count = helix_concept_utilization.cited_count + :cited,
                  cited_ratio = (helix_concept_utilization.cited_count + :cited)::numeric
                                / NULLIF(helix_concept_utilization.retrieved_count + 1, 0)
                """
            ),
            {
                "id": uuid.uuid4(), "org": scoped.org_id, "lake": lake_id,
                "cid": item.node.id, "cited": 1 if item.node.path in cited_paths else 0,
            },
        )


def _read_only() -> dict[str, Any]:
    from .pep import READ_ONLY_ASSERTION

    return READ_ONLY_ASSERTION
