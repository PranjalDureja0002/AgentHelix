"""Turning a customer's discovered sources into OKF v0.2 concepts.

This is the half of method 1 that did not exist. Everything downstream — writing
the markdown, generating per-directory `index.md`, `log.md`, parsing it back,
resolving links, checking §11 conformance — is already in :mod:`app.okf` and is
reused rather than rewritten.

**Links carry the graph, and they are ordinary markdown.** A relationship in OKF
is `[text](../entities/patient.md)` in a concept's body — not a row in an edge
table and not a `[[wikilink]]`. That is the whole reason this representation is
portable: the bundle explains itself to any markdown reader, and the graph falls
out of the links with no schema to agree on first.

**Nothing here guesses across sources.** One connection produces one namespace
directory, and a concept links only within its own. Cross-source identity is
what MEDIATE exists to settle with a human, and a link written here would be
that guess made silently and permanently.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from ..okf.reader import OKFConcept

#: Frontmatter key order. Core OKF keys first, then the governance extension —
#: §12 permits arbitrary keys, and a stable order is what makes a bundle diff
#: readable in git instead of a reshuffle on every write.
_CORE = ("type", "title", "description", "resource", "tags", "timestamp")
_GOVERNANCE = (
    "owner", "domain", "sensitivity", "status", "verified", "version",
    "valid_from", "valid_to", "lineage", "connector", "source_system",
)

_SLUG = re.compile(r"[^a-z0-9]+")


def _slug(text: str) -> str:
    return _SLUG.sub("_", str(text).strip().lower()).strip("_") or "untitled"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def make_concept(
    path: str,
    concept_type: str,
    *,
    title: str | None = None,
    description: str | None = None,
    resource: str | None = None,
    tags: list[str] | None = None,
    body: str = "",
    **governance: Any,
) -> OKFConcept:
    """One OKF concept with canonical frontmatter ordering."""
    fm: dict[str, Any] = {"type": concept_type}
    if title is not None:
        fm["title"] = title
    if description is not None:
        fm["description"] = description
    if resource is not None:
        fm["resource"] = resource
    if tags:
        fm["tags"] = list(tags)
    fm["timestamp"] = governance.pop("timestamp", None) or now_iso()

    for key in _GOVERNANCE:
        if governance.get(key) is not None:
            fm[key] = governance[key]
    for key, val in governance.items():
        if key not in _GOVERNANCE and val is not None:
            fm[key] = val

    return OKFConcept(path=path if path.endswith(".md") else f"{path}.md", frontmatter=fm, body=body)


def _rel(from_path: str, to_path: str) -> str:
    """A bundle-relative markdown target from one concept to another.

    Relative rather than absolute because a bundle must survive being moved or
    nested inside another repository — an absolute `/entities/x.md` breaks the
    moment somebody vendors the bundle one directory down.
    """
    from_dir = from_path.rsplit("/", 1)[0] if "/" in from_path else ""
    to_dir = to_path.rsplit("/", 1)[0] if "/" in to_path else ""
    if from_dir == to_dir:
        return to_path.rsplit("/", 1)[-1]
    up = "../" * (len(from_dir.split("/")) if from_dir else 0)
    return f"{up}{to_path}"


def link(from_path: str, to_path: str, text: str) -> str:
    return f"[{text}]({_rel(from_path, to_path)})"


# --------------------------------------------------------------------------- #
#  Sources -> concepts
# --------------------------------------------------------------------------- #
def table_concepts(
    namespace: str,
    objects: list[dict[str, Any]],
    *,
    connector: str,
    source_system: str,
) -> list[OKFConcept]:
    """One `Source Table` concept per discovered table or view.

    The body is written for a **reader**, not for a parser: what the table is,
    its columns with types, and its declared foreign keys **as links** to the
    tables they reference. Those links are the graph — nothing else records
    them in this representation.
    """
    tabular = [o for o in objects if (o.get("kind") or o.get("object_kind")) in ("table", "view")]
    by_name = {o["name"]: f"{namespace}/tables/{_slug(o['name'])}.md" for o in tabular}
    out: list[OKFConcept] = []

    for o in tabular:
        path = by_name[o["name"]]
        cols = o.get("columns") or []
        lines: list[str] = []

        if o.get("schema"):
            lines.append(f"Read from `{o['schema']}.{o['name']}` in **{source_system}**.\n")
        else:
            lines.append(f"Read from `{o['name']}` in **{source_system}**.\n")

        if cols:
            lines.append("## Columns\n")
            for c in cols:
                name = c.get("name") if isinstance(c, dict) else str(c)
                ctype = c.get("type") if isinstance(c, dict) else None
                lines.append(f"- `{name}`{f' — {ctype}' if ctype else ''}")
            lines.append("")

        # Declared foreign keys become LINKS. This is the representation's whole
        # claim: a relationship is a link in a document, readable by anything.
        fks = o.get("foreign_keys") or o.get("declared_foreign_keys") or []
        related: list[str] = []
        for fk in fks:
            target = fk.get("references_table") or fk.get("referred_table")
            if not target or target not in by_name:
                continue
            cols_from = fk.get("constrained_columns") or (
                [fk["column"]] if fk.get("column") else []
            )
            related.append(
                f"- {link(path, by_name[target], target)}"
                f"{f' via `{", ".join(cols_from)}`' if cols_from else ''}"
            )
        if related:
            lines.append("## Related tables\n")
            lines.append(
                "Declared by this source's own foreign keys — read from its DDL, "
                "never inferred.\n"
            )
            lines.extend(related)
            lines.append("")

        out.append(
            make_concept(
                path,
                "Source Table",
                title=o["name"],
                description=(
                    f"{'View' if (o.get('kind') or o.get('object_kind')) == 'view' else 'Table'} "
                    f"`{o['name']}` in {source_system}, with {len(cols)} column(s)."
                ),
                # §5 — `resource` may be a scope descriptor the reader cannot
                # follow. A connection string is exactly that, and is not a URL.
                resource=f"{connector}://{source_system}/{o.get('schema') or ''}/{o['name']}".replace(
                    "//", "/"
                ).replace(":/", "://"),
                tags=[namespace, "source"],
                body="\n".join(lines).strip() + "\n",
                sensitivity=o.get("suggested_sensitivity") or "internal",
                status="draft",
                connector=connector,
                source_system=source_system,
                domain=namespace,
            )
        )
    return out


def document_concepts(
    namespace: str,
    objects: list[dict[str, Any]],
    *,
    connector: str,
    source_system: str,
) -> list[OKFConcept]:
    """One `Document` concept per discovered file.

    Kept deliberately thin: a document's *content* belongs in passages that
    retrieval cites, not inlined into a concept body where it would bloat every
    bundle read. The concept records what the document is and where it lives.
    """
    docs = [
        o
        for o in objects
        if (o.get("kind") or o.get("object_kind")) not in ("table", "view")
    ]
    out: list[OKFConcept] = []
    for o in docs:
        name = o["name"]
        out.append(
            make_concept(
                f"{namespace}/documents/{_slug(name)}",
                "Document",
                title=name,
                description=f"Document `{name}` from {source_system}.",
                resource=f"{connector}://{source_system}/{name}",
                tags=[namespace, "document"],
                body=(
                    f"Source document **{name}**, read in place from {source_system}.\n\n"
                    "Its passages are cited by retrieval; the text is not inlined here, "
                    "so reading the bundle stays cheap regardless of document size.\n"
                ),
                sensitivity=o.get("suggested_sensitivity") or "internal",
                status="draft",
                connector=connector,
                source_system=source_system,
                domain=namespace,
            )
        )
    return out


def namespace_index_concept(namespace: str, *, source_system: str, count: int) -> OKFConcept:
    """A `Source System` concept the tables hang off.

    Without it a namespace is a flat pile of tables with nothing saying where
    they came from — and after EXTRACT, *which system said this* is the question
    the whole compile exists to keep answerable.
    """
    return make_concept(
        f"{namespace}/{_slug(source_system)}",
        "Source System",
        title=source_system,
        description=f"{count} object(s) read from {source_system}.",
        tags=[namespace, "source-system"],
        body=(
            f"Everything under `{namespace}/` was read from **{source_system}**.\n\n"
            "At the end of EXTRACT these namespaces are strangers to each other: "
            "no concept here links to another source's, because a cross-source "
            "identity claim is a decision a human makes at MEDIATE.\n"
        ),
        domain=namespace,
        source_system=source_system,
        status="draft",
    )


def author_bundle(
    per_connection: list[dict[str, Any]],
) -> list[OKFConcept]:
    """Every concept for a compile, one namespace per connection.

    `per_connection` items carry `namespace`, `source_system`, `connector` and
    `objects` — the discovered objects for that source.
    """
    concepts: list[OKFConcept] = []
    for src in per_connection:
        ns = src["namespace"]
        objs = src["objects"]
        kw = {"connector": src["connector"], "source_system": src["source_system"]}
        concepts.append(namespace_index_concept(ns, source_system=src["source_system"], count=len(objs)))
        concepts += table_concepts(ns, objs, **kw)
        concepts += document_concepts(ns, objs, **kw)
    return concepts
