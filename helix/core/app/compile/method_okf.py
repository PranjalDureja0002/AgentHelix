"""OKF v0.2 files — the bundle is the artifact, and links are the graph.

**What makes this a different representation rather than a different export.**

A relationship here is `[patients](patients.md)` inside a concept's body. That is
all it is. :meth:`graph` does not read the edge table — it parses the rendered
bundle and follows its links, so what you see is what the bundle contains. If
the rendering ever lost a relationship, the graph would show the loss instead of
covering it with a query against a store the bundle does not include.

That is also the guarantee being sold: a customer unzips the archive and has a
git-able markdown tree that explains itself to any reader, with no platform, no
schema and no licence in the way.

**The concepts themselves still go through `repository.write_concept`.** Bypassing
it to write files directly would drop eight things at once — supersede-and-insert
retention, the content-hash no-op, the revision row, the ledger entry, registry
validation, cross-product containment, the propose-only rule. The bundle is
rendered *from* the record; it does not replace it.

**Rendered, then read back.** :meth:`compile` renders and stores; :meth:`graph`
and :meth:`retrieve` read the stored bundle. The round trip is the point — it
proves the archive is complete rather than asserting it.
"""

from __future__ import annotations

import hashlib
import io
import json
import uuid
import zipfile
from typing import TYPE_CHECKING, Any

from sqlalchemy import text as sqltext

from ..okf import reader as okf_reader
from ..okf import writer as okf_writer
from ..okf.reader import _LINK_RE, OKFConcept
from .registry import CompilationMethod, CompileOutcome, GraphView, register

if TYPE_CHECKING:  # pragma: no cover
    from ..db.session import TenantSession


#: Refuse rather than truncate. The archive lives in a bytea column until the
#: object-store backend exists, and a bundle silently cut in half is a bundle
#: whose missing half nobody notices until they need it.
MAX_INLINE_BYTES = 64 * 1024 * 1024


def _rel(from_path: str, to_path: str) -> str:
    """A bundle-relative link target, so a moved bundle still resolves."""
    from_dir = from_path.rsplit("/", 1)[0] if "/" in from_path else ""
    to_dir = to_path.rsplit("/", 1)[0] if "/" in to_path else ""
    if from_dir == to_dir:
        return to_path.rsplit("/", 1)[-1]
    up = "../" * (len(from_dir.split("/")) if from_dir else 0)
    return f"{up}{to_path}"


class OkfFiles:
    key = "okf_files"
    label = "OKF v0.2 files"
    description = (
        "Concepts as markdown with YAML frontmatter, relationships as in-body "
        "links, per-directory index.md. The bundle is the artifact."
    )
    best_at = (
        "Portability and provenance — the bundle explains itself to any reader "
        "and survives this platform."
    )

    def available(self, scoped: "TenantSession") -> tuple[bool, str | None]:
        return True, None

    # ---------------------------------------------------------------- render
    def _concept_paths(
        self, scoped: "TenantSession", *, lake_id: uuid.UUID, product_id: uuid.UUID | None
    ):
        """The resolved overlay: this scope's own layer over the lake's shared one."""
        return scoped.session.execute(
            sqltext(
                """
                SELECT DISTINCT ON (c.path)
                       c.id, c.path, c.title, c.description, c.namespace,
                       nt.key AS node_type, c.sensitivity, c.certification,
                       c.lifecycle, c.frontmatter, c.content_hash,
                       CASE WHEN c.product_id IS NULL THEN 'lake' ELSE 'product' END AS layer
                  FROM helix_concepts c
                  JOIN helix_node_type_registry nt ON nt.id = c.node_type_id
                 WHERE c.lake_id = :l AND c.recorded_to IS NULL
                   AND c.lifecycle <> 'retired'
                   AND (c.product_id IS NULL OR c.product_id = :p)
                 ORDER BY c.path, c.product_id NULLS LAST
                """
            ),
            {"l": lake_id, "p": product_id},
        ).mappings().all()

    def _render(
        self, scoped: "TenantSession", *, lake_id: uuid.UUID, product_id: uuid.UUID | None
    ) -> tuple[list[OKFConcept], str, int]:
        """Concepts and their typed edges, rendered as an OKF bundle.

        Edges become **links in the body**, grouped by type with the type named
        in the heading. Losing the type would make the bundle a list of things
        that are somehow related, which is the part that matters thrown away.
        """
        rows = self._concept_paths(scoped, lake_id=lake_id, product_id=product_id)
        by_id = {r["id"]: r for r in rows}
        ids = list(by_id)

        edges = (
            scoped.session.execute(
                sqltext(
                    """
                    SELECT e.from_concept_id, e.to_concept_id, et.key AS edge_type
                      FROM helix_edges e
                      JOIN helix_edge_type_registry et ON et.id = e.edge_type_id
                     WHERE e.lake_id = :l AND e.recorded_to IS NULL
                       AND (e.product_id IS NULL OR e.product_id = :p)
                       AND e.proposal_state = 'accepted'
                       AND e.from_concept_id = ANY(:ids)
                       AND e.to_concept_id = ANY(:ids)
                    """
                ),
                {"l": lake_id, "p": product_id, "ids": ids},
            ).mappings().all()
            if ids
            else []
        )

        outgoing: dict[Any, list[tuple[str, Any]]] = {}
        for e in edges:
            outgoing.setdefault(e["from_concept_id"], []).append(
                (e["edge_type"], e["to_concept_id"])
            )

        concepts: list[OKFConcept] = []
        for r in rows:
            path = r["path"] if r["path"].endswith(".md") else f"{r['path']}.md"
            fm: dict[str, Any] = dict(r["frontmatter"] or {})
            fm["type"] = r["node_type"]
            if r["title"]:
                fm["title"] = r["title"]
            if r["description"]:
                fm["description"] = r["description"]
            fm["sensitivity"] = r["sensitivity"]
            fm["status"] = "stable" if r["certification"] == "certified" else "draft"
            if r["namespace"]:
                fm["domain"] = r["namespace"]

            body = [str(r["description"] or "").strip(), ""]
            grouped: dict[str, list[str]] = {}
            for etype, target_id in sorted(outgoing.get(r["id"], []), key=lambda x: x[0]):
                t = by_id.get(target_id)
                if not t:
                    continue
                tp = t["path"] if t["path"].endswith(".md") else f"{t['path']}.md"
                grouped.setdefault(etype, []).append(
                    f"- [{t['title'] or tp}]({_rel(path, tp)})"
                )
            for etype, links in grouped.items():
                # The heading names the edge type. `## Related` would flatten
                # twenty-four typed families into one, which is precisely the
                # fidelity loss an OKF export is otherwise accused of.
                body.append(f"## {etype.replace('_', ' ')}\n")
                body.extend(links)
                body.append("")

            concepts.append(
                OKFConcept(path=path, frontmatter=fm, body="\n".join(body).strip() + "\n")
            )

        digest = hashlib.sha256(
            "\n".join(f"{r['path']}:{r['content_hash'] or ''}" for r in rows).encode()
        ).hexdigest()
        return concepts, digest, len(edges)

    def _archive(self, concepts: list[OKFConcept], bundle_name: str) -> tuple[bytes, int]:
        """The zip: every concept, plus the derived index.md tree."""
        buf = io.BytesIO()
        files = 0
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for c in concepts:
                z.writestr(c.path, okf_writer.to_markdown(c))
                files += 1
            # §8 progressive disclosure: one index per directory, generated —
            # never stored — so an index cannot disagree with what it indexes.
            for directory, text in okf_writer.generate_indexes(concepts, bundle_name).items():
                z.writestr(f"{directory}/index.md" if directory else "index.md", text)
                files += 1
        return buf.getvalue(), files

    # --------------------------------------------------------------- compile
    def compile(
        self,
        scoped: "TenantSession",
        *,
        lake_id: uuid.UUID,
        product_id: uuid.UUID | None,
        connection_ids: list[uuid.UUID],
        actor: Any,
        job_id: uuid.UUID | None = None,
    ) -> CompileOutcome:
        from ..errors import invalid_action  # noqa: PLC0415
        from .registry import run_shared_spine  # noqa: PLC0415

        state = "rendered"
        if job_id is not None:
            result = run_shared_spine(scoped, job_id=job_id, actor=actor)
            state = result.get("state", "")
            if state == "blocked":
                # Do NOT render. A bundle built over open identity questions
                # asserts merges nobody approved — and unlike the graph, a
                # bundle leaves the building.
                return CompileOutcome(
                    method=self.key,
                    location=None,
                    detail={"state": state},
                    warnings=[
                        "Not rendered: the compile is blocked at MEDIATE. "
                        "Settle the identity questions and re-run."
                    ],
                )

        lake = scoped.session.execute(
            sqltext("SELECT name FROM helix_lakes WHERE id = :l"), {"l": lake_id}
        ).scalar() or "bundle"

        concepts, source_digest, edge_count = self._render(
            scoped, lake_id=lake_id, product_id=product_id
        )
        archive, files = self._archive(concepts, lake)
        if len(archive) > MAX_INLINE_BYTES:
            raise invalid_action(
                message=(
                    f"The rendered bundle is {len(archive) // (1024 * 1024)} MB, over the "
                    f"{MAX_INLINE_BYTES // (1024 * 1024)} MB inline limit."
                ),
                remediation=(
                    "Object storage is required at this size. The manifest already "
                    "carries object_ref_id; the backend is not implemented yet."
                ),
            )

        generation = (
            scoped.session.execute(
                sqltext(
                    "SELECT coalesce(max(generation), 0) + 1 FROM helix_okf_bundles "
                    " WHERE lake_id = :l AND product_id IS NOT DISTINCT FROM :p"
                ),
                {"l": lake_id, "p": product_id},
            ).scalar_one()
        )

        scoped.session.execute(
            sqltext(
                """
                INSERT INTO helix_okf_bundles
                    (org_id, lake_id, product_id, generation, source_digest,
                     bundle_digest, concepts, relationships, files,
                     archive, archive_bytes, job_id, compiled_by)
                VALUES (helix_current_org(), :l, :p, :g, :sd, :bd, :c, :r, :f,
                        :arc, :n, :job, :by)
                """
            ),
            {
                "l": lake_id, "p": product_id, "g": generation,
                "sd": source_digest,
                "bd": hashlib.sha256(archive).hexdigest(),
                "c": len(concepts), "r": edge_count, "f": files,
                "arc": archive, "n": len(archive),
                "job": job_id, "by": scoped.principal.user_id,
            },
        )

        return CompileOutcome(
            method=self.key,
            concepts=len(concepts),
            relationships=edge_count,
            location=f"okf-bundle:generation-{generation}",
            detail={
                "generation": generation,
                "files": files,
                "archive_bytes": len(archive),
                "state": state,
            },
        )

    # ------------------------------------------------------------- read back
    def _latest(
        self, scoped: "TenantSession", *, lake_id: uuid.UUID, product_id: uuid.UUID | None
    ):
        return scoped.session.execute(
            sqltext(
                "SELECT generation, source_digest, archive FROM helix_okf_bundles "
                " WHERE lake_id = :l AND product_id IS NOT DISTINCT FROM :p "
                " ORDER BY generation DESC LIMIT 1"
            ),
            {"l": lake_id, "p": product_id},
        ).mappings().first()

    def _read_bundle(self, archive: bytes) -> list[OKFConcept]:
        out: list[OKFConcept] = []
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            for name in z.namelist():
                if not name.endswith(".md") or okf_reader.is_reserved(name):
                    continue
                out.append(okf_reader.parse(z.read(name).decode("utf-8"), name))
        return out

    def _is_stale(
        self, scoped: "TenantSession", *, lake_id: uuid.UUID, product_id: uuid.UUID | None,
        stored: str,
    ) -> bool:
        rows = self._concept_paths(scoped, lake_id=lake_id, product_id=product_id)
        current = hashlib.sha256(
            "\n".join(f"{r['path']}:{r['content_hash'] or ''}" for r in rows).encode()
        ).hexdigest()
        return current != stored

    def graph(
        self,
        scoped: "TenantSession",
        *,
        lake_id: uuid.UUID,
        product_id: uuid.UUID | None,
        limit: int = 400,
    ) -> GraphView:
        """Parsed from the bundle's own links — never from the edge table.

        Unresolved targets become **ghost nodes** rather than being dropped. A
        link to something the bundle does not contain is a real fact about the
        bundle, and hiding it would make an incomplete export look complete.
        """
        row = self._latest(scoped, lake_id=lake_id, product_id=product_id)
        if row is None or row["archive"] is None:
            return GraphView()

        concepts = self._read_bundle(bytes(row["archive"]))
        known = {c.path: c for c in concepts}
        nodes: list[dict[str, Any]] = []
        edges: list[dict[str, Any]] = []
        ghosts: set[str] = set()

        for c in concepts[:limit]:
            fm = c.frontmatter or {}
            nodes.append(
                {
                    "id": c.path, "path": c.path, "title": c.display_title(),
                    "type": c.type or "Concept",
                    "namespace": fm.get("domain") or c.path.split("/", 1)[0],
                    "certification": "certified" if fm.get("status") == "stable" else "uncertified",
                    "sensitivity": fm.get("sensitivity"),
                    "layer": "product" if product_id else "lake",
                }
            )

        shown = {n["id"] for n in nodes}
        for c in concepts:
            if c.path not in shown:
                continue
            # The edge type is the heading the link sits under, which is how the
            # rendering encoded it. Falls back to `links_to` when a bundle was
            # hand-written without headings — still a relationship, honestly
            # untyped rather than guessed.
            etype = "links_to"
            for line in c.body.splitlines():
                if line.startswith("## "):
                    etype = line[3:].strip().replace(" ", "_")
                    continue
                for _text, target in _LINK_RE.findall(line):
                    resolved = okf_reader.resolve_link(target, from_path=c.path)
                    if not resolved:
                        continue
                    if resolved not in known and resolved not in ghosts:
                        ghosts.add(resolved)
                        nodes.append(
                            {
                                "id": resolved, "path": resolved,
                                "title": resolved.rsplit("/", 1)[-1][:-3],
                                "type": "Ghost", "namespace": resolved.split("/", 1)[0],
                                "certification": "uncertified", "sensitivity": None,
                                "layer": "ghost",
                            }
                        )
                    if resolved in known or resolved in ghosts:
                        edges.append(
                            {"from": c.path, "to": resolved, "edge_type": etype,
                             "family": "okf-link", "state": "accepted"}
                        )

        return GraphView(
            nodes=nodes,
            edges=edges,
            truncated=len(concepts) > limit,
            stale=self._is_stale(
                scoped, lake_id=lake_id, product_id=product_id, stored=row["source_digest"]
            ),
            generation=row["generation"],
        )

    def retrieve(
        self,
        scoped: "TenantSession",
        *,
        lake_id: uuid.UUID,
        product_id: uuid.UUID | None,
        question: str,
        limit: int = 12,
    ) -> list[dict[str, Any]]:
        """Text search over the rendered bodies — how a bundle is actually read."""
        row = self._latest(scoped, lake_id=lake_id, product_id=product_id)
        if row is None or row["archive"] is None:
            return []

        terms = [t for t in question.lower().split() if len(t) > 2]
        scored: list[tuple[float, dict[str, Any]]] = []
        for c in self._read_bundle(bytes(row["archive"])):
            hay = f"{c.display_title()} {c.description or ''} {c.body} {c.path}".lower()
            hits = [t for t in terms if t in hay]
            if not hits:
                continue
            # Title matches weigh more: a concept named for the question is a
            # better answer than one that merely mentions it in passing.
            title_hits = [t for t in terms if t in c.display_title().lower()]
            score = len(hits) + 2 * len(title_hits)
            scored.append(
                (
                    score,
                    {
                        "path": c.path, "title": c.display_title(),
                        "type": c.type or "Concept", "score": score,
                        "why": f"bundle text match on {', '.join(sorted(set(hits))[:4])}",
                    },
                )
            )
        scored.sort(key=lambda x: -x[0])
        return [d for _, d in scored[:limit]]

    def teardown(
        self, scoped: "TenantSession", *, lake_id: uuid.UUID, product_id: uuid.UUID | None
    ) -> dict[str, Any]:
        """Drop this scope's bundles. The concepts they were rendered from stay."""
        n = scoped.session.execute(
            sqltext(
                "DELETE FROM helix_okf_bundles "
                " WHERE lake_id = :l AND product_id IS NOT DISTINCT FROM :p"
            ),
            {"l": lake_id, "p": product_id},
        ).rowcount
        return {"removed": n, "location": "helix_okf_bundles"}


METHOD: CompilationMethod = register(OkfFiles())
