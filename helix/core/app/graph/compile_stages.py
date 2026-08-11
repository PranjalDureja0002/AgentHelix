"""Staged compile: EXTRACT → RECONCILE → MEDIATE → UNIFY.

**A lake built from N sources is never merged in one blind pass.**

```
1 · EXTRACT     each source -> its own namespaced sub-ontology
                 grounding objects, entities, source-local joins
                 NO CROSS-SOURCE GUESSING AT ALL
2 · RECONCILE   matched across sub-ontologies with measured evidence
                 -> typed proposals. NEVER auto-merges
3 · MEDIATE     proposals land as decisions a human maps, defines, or parks
4 · UNIFY       approved decisions become canonical entities + bridges;
                 namespaces RETAINED underneath as grounding
```

The invariant stage 1 exists to hold: **at the end of extraction,
sub-ontologies are strangers.** No ``same_as``, no canonical entity, no
cross-source edge. A wrong guess there is invisible and permanent — nobody
reviews a merge that was never proposed.

Runs at **either scope**. A lake-scoped compile writes the shared layer
(``product_id IS NULL``); a product-scoped one writes that product's layer and
reconciles against its own plus the shared layer, never another product's.
"""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Iterable

from sqlalchemy import text as sqltext

from .. import ledger
from ..db.session import TenantSession
from ..autopilot.compose import qualified_name
from .repository import ConceptWrite, write_concept, write_edge

#: Emitted as the compile runs so the Autopilot can narrate against the plan:
#: "Plan item 4: authoring attrition metric (excluding interns) ✓".
StreamFn = Callable[[dict[str, Any]], None]


@dataclass
class CompileScope:
    """Which sources are in this run, and which layer it writes."""

    lake_id: uuid.UUID
    #: None = lake-scoped, writing the shared layer.
    product_id: uuid.UUID | None = None
    connection_ids: list[uuid.UUID] = field(default_factory=list)
    plan_id: uuid.UUID | None = None
    thread_id: uuid.UUID | None = None

    @property
    def kind(self) -> str:
        return "product" if self.product_id else "lake"


def _namespace_for(connection_name: str) -> str:
    """A namespace derived from the source, never from a hardcoded list.

    The POC keyed namespaces off a fixed tuple of prefixes and mapped them to
    literal domain names. That is exactly the static behaviour this replaces:
    the namespace comes from what was actually connected.
    """
    slug = re.sub(r"[^a-z0-9]+", "_", connection_name.lower()).strip("_")
    return slug or "source"


#: Text beyond this lands in the concept body but is marked truncated. A concept
#: body is retrieved into a context window, and a 900-page PDF pasted whole is
#: not a concept — it is a denial of service against every answer that cites it.
#: The full text stays reachable through the source; what is stored here is the
#: citable extract.
DOC_BODY_CHARS = 60_000

#: How many leading characters the auto-summary is drawn from. Deliberately the
#: OPENING of the document rather than a model call: policy documents put their
#: scope in the first paragraph, and a deterministic extract that is sometimes
#: thin beats a generated one that is confidently wrong and cannot be re-derived.
DOC_SUMMARY_CHARS = 900


def _ingest_document(
    scoped: TenantSession,
    scope: "CompileScope",
    *,
    conn: Any,
    obj: Any,
    namespace: str,
    actor: ledger.Actor,
    emit: StreamFn,
) -> uuid.UUID | None:
    """Read one file's text and write it as a **Document** concept.

    Three honesty properties, each of which the earlier table-shaped path lost:

    * **An extraction failure becomes a concept that says so**, not a missing
      one. A scanned PDF with no text layer is a real thing a steward must know
      about; silently dropping it is how a lake ends up missing the document
      somebody asked about. The concept is written `draft` and carries the
      connector's own reason.
    * **The text is bounded and the truncation is stated.** No silent partial.
    * **`generated.by` names the extractor and the connector version**, so a
      library upgrade that changes extraction raises a review over the affected
      documents rather than producing hundreds of unexplained diffs.
    """
    from ..connect import get_connector, vault

    resource = f"{conn.name}:{obj.schema_name or '.'}/{obj.object_name}"
    path = f"{namespace}/documents/{_slug(obj.object_name)}"

    text = ""
    note = ""
    failure = ""
    source_path = ""
    passages: list = []
    page_count = 0
    try:
        connector = get_connector(conn.connector_kind)
        cfg = scoped.session.execute(
            sqltext("SELECT config, credential_ref FROM helix_connections WHERE id = :id"),
            {"id": conn.id},
        ).first()
        config = dict((cfg.config if cfg else None) or {})
        if cfg is not None and cfg.credential_ref:
            config |= vault.get(scoped, cfg.credential_ref)

        for row in connector.read(config, {"object_name": obj.object_name}):
            source_path = str(row.get("path") or "")
            text = str(row.get("text") or "")
            note = str(row.get("extraction") or "")
            if row.get("error"):
                failure = str(row["error"])
            break

        # ---- The structured converter, where a path is available ----------
        #
        # This is what turns a document into CITABLE evidence rather than one
        # opaque blob. It supersedes the connector's own text for three reasons,
        # each measured against the Fortis corpus:
        #
        #   · it OCRs a scan the connector could not read at all — 0 characters
        #     from `pypdf`, 1046 from here, including the MRN;
        #   · it keeps a table bound to its headers, instead of a column-major
        #     token run in which no value can be attributed to a row;
        #   · it attaches the heading to every passage, so a clause under
        #     "4.2 Exclusions" cannot be retrieved as though it were coverage.
        #
        # The connector's text remains the fallback: a deployment without the
        # converter installed still ingests documents, and says so.
        if source_path:
            from ..connect import documents as _documents

            conversion = _documents.convert(source_path, document_title=obj.object_name)
            if conversion.ok:
                passages = conversion.passages
                page_count = conversion.page_count
                note = conversion.extraction
                text = "\n\n".join(p.text for p in passages)
                failure = ""
                emit({
                    "phase": "EXTRACT", "namespace": namespace, "state": "document_converted",
                    "object": obj.object_name, "passages": len(passages),
                    "pages": page_count, "extraction": note,
                    "ocr": conversion.used_ocr,
                })
            elif conversion.failure and not text.strip():
                # Only overwrite the failure when we have nothing else. If the
                # connector DID get text, a converter failure is a degradation,
                # not a total loss, and the text is still worth keeping.
                failure = conversion.failure
                note = conversion.extraction
    except Exception as exc:  # noqa: BLE001
        # Named, never swallowed. A compile that quietly skips a document the
        # plan promised reads as success.
        failure = f"{type(exc).__name__} while reading: {exc}"

    if not text.strip():
        emit({
            "phase": "EXTRACT", "namespace": namespace, "state": "document_unreadable",
            "object": obj.object_name,
            "why": failure or note or "No extractable text.",
        })
        body = (
            f"> **This document could not be read.**\n>\n> {failure or note or 'No extractable text.'}\n\n"
            "It is recorded here rather than omitted, so the gap is visible. "
            "Nothing was decoded with a lossy fallback — text that looks like prose "
            "and is not is worse than no text."
        )
        return write_concept(
            scoped, lake_id=scope.lake_id, product_id=scope.product_id,
            spec=ConceptWrite(
                path=path, node_type="Document", namespace=namespace,
                title=obj.object_name,
                description=f"Unreadable {obj.object_kind} in {conn.name}.",
                body_md=body,
                sensitivity=obj.suggested_sensitivity or "internal",
                # NOT active. An unreadable document must not be retrieved as
                # if it carried the policy it is named after.
                lifecycle="draft",
                connector_version=conn.connector_version,
                frontmatter={
                    "resource": resource,
                    "extraction_failed": failure or note or "No extractable text.",
                    "generated": {
                        "by": f"process:extract/{conn.connector_kind}",
                        "at": datetime.now(timezone.utc).isoformat(),
                    },
                },
            ),
            actor=actor,
        )

    truncated = len(text) > DOC_BODY_CHARS
    body_text = text[:DOC_BODY_CHARS]
    summary = " ".join(text[:DOC_SUMMARY_CHARS].split())
    if len(text) > DOC_SUMMARY_CHARS:
        summary = summary.rsplit(" ", 1)[0] + "…"

    body = body_text
    if truncated:
        body += (
            f"\n\n---\n\n_Truncated at {DOC_BODY_CHARS:,} of {len(text):,} characters._ "
            "The remainder is reachable through the source; this is the citable extract, "
            "and the cut is stated rather than silent."
        )

    emit({
        "phase": "EXTRACT", "namespace": namespace, "state": "document_ingested",
        "object": obj.object_name, "chars": len(text), "truncated": truncated,
        "extraction": note,
    })

    concept_id = write_concept(
        scoped, lake_id=scope.lake_id, product_id=scope.product_id,
        spec=ConceptWrite(
            path=path, node_type="Document", namespace=namespace,
            title=obj.object_name,
            description=summary,
            body_md=body,
            sensitivity=obj.suggested_sensitivity or "internal",
            lifecycle="active",
            connector_version=conn.connector_version,
            frontmatter={
                "resource": resource,
                # A first-class citable field, rendered atop the reading view and
                # inside citation previews.
                "summary": summary,
                "extraction": {
                    "method": note or "direct read",
                    "chars": len(text),
                    "truncated": truncated,
                    "lines": len(text.splitlines()),
                },
                "sources": [
                    {
                        "id": f"{namespace}-{_slug(obj.object_name)}",
                        "resource": f"connection://{conn.id}/{obj.object_name}",
                        "title": f"{conn.name} · {obj.object_name}",
                    }
                ],
                "generated": {
                    "by": f"process:extract/{conn.connector_kind}",
                    "at": datetime.now(timezone.utc).isoformat(),
                },
            },
        ),
        actor=actor,
    )

    # ---- The evidence layer, written under the concept --------------------
    #
    # After the concept, never before: the passages carry a composite foreign
    # key to it, so writing them first would fail. Deliberately NOT inside a
    # nested transaction — a document whose concept lands and whose passages do
    # not is a document that is silently uncitable, and it should take the whole
    # unit of work down rather than look like a success.
    if concept_id and passages:
        from . import passage_store

        result = passage_store.replace_passages(
            scoped,
            lake_id=scope.lake_id,
            product_id=scope.product_id,
            document_concept_id=concept_id,
            connection_id=conn.id,
            passages=passages,
        )
        emit({
            "phase": "EXTRACT", "namespace": namespace, "state": "passages_written",
            "object": obj.object_name, "passages": result.written,
            "replaced": result.deleted, "unchanged": result.unchanged,
        })

    return concept_id


def _plan_specs(scoped: TenantSession, plan_id: uuid.UUID, kind: str) -> list[dict[str, Any]]:
    rows = scoped.session.execute(
        sqltext("SELECT spec FROM helix_plan_items WHERE plan_id = :p AND kind = :k"),
        {"p": plan_id, "k": kind},
    ).all()
    return [r.spec or {} for r in rows]


def _planned_documents(
    scoped: TenantSession, plan_id: uuid.UUID | None
) -> set[tuple[str, str]] | None:
    """The `(source, schema.object)` pairs planned as **Documents**.

    Separate from the table allow-set because the two produce different node
    types. A file planned here is ingested for its *text*; a table planned there
    is modelled for its *shape*. One set with a flag would make it possible to
    ingest a table's rows as prose, which is not a mistake worth leaving open.
    """
    if plan_id is None:
        return None
    out: set[tuple[str, str]] = set()
    for spec in _plan_specs(scoped, plan_id, "document_taxonomy"):
        source, obj = spec.get("source"), spec.get("object")
        if source and obj:
            out.add((source, obj))
    return out


def _planned_objects(
    scoped: TenantSession, plan_id: uuid.UUID | None
) -> set[tuple[str, str]] | None:
    """The `(source, schema.object)` pairs the approved plan actually maps.

    Returns ``None`` when the run carries no plan — distinct from an empty set,
    which means *the plan mapped nothing* and must model nothing. Collapsing
    those two into one value is how "no plan" silently becomes "no limits".
    """
    if plan_id is None:
        return None

    out: set[tuple[str, str]] = set()
    for spec in _plan_specs(scoped, plan_id, "table_mapping"):
        source, obj = spec.get("source"), spec.get("object")
        if source and obj:
            out.add((source, obj))
    return out


# --------------------------------------------------------------------------- #
#  1 · EXTRACT
# --------------------------------------------------------------------------- #
def extract(
    scoped: TenantSession,
    scope: CompileScope,
    *,
    actor: ledger.Actor,
    stream: StreamFn | None = None,
) -> dict[str, Any]:
    """One namespaced sub-ontology per source. **Zero cross-source guesses.**

    Everything written here is deterministic, from the source itself: tables,
    columns, types, nullability, declared foreign keys, row-count estimates, and
    the source-local joins **the system itself declares** — safe precisely
    because they are not inferences.

    What is *not* written: any relationship between two sources. That is
    RECONCILE's job, and it produces proposals rather than facts.
    """
    emit = stream or (lambda _: None)
    created: list[uuid.UUID] = []
    namespaces: list[str] = []

    # **The approved plan is the contract, not a suggestion.**
    #
    # This stage used to model every discovered object on every bound
    # connection, which quietly broke the plan's central promise: a plan whose
    # `will_not_do` read "not modelling grades.csv, leave_policy.md" would
    # compile them anyway, as `.../tables/grades_csv`. A human approving a plan
    # and then receiving something else is worse than no plan at all — it
    # teaches people that the approval gate is decorative.
    mapped = _planned_objects(scoped, scope.plan_id)
    documents = _planned_documents(scoped, scope.plan_id)
    skipped_by_plan: list[str] = []

    connections = scoped.session.execute(
        sqltext(
            """
            SELECT id, name, connector_kind, connector_version
            FROM helix_connections
            WHERE id = ANY(:ids) AND status = 'active'
            """
        ),
        {"ids": scope.connection_ids},
    ).all()

    for conn in connections:
        ns = _namespace_for(conn.name)
        namespaces.append(ns)
        emit({"phase": "EXTRACT", "namespace": ns, "state": "started"})

        sub_id = _upsert_sub_ontology(scoped, scope, namespace=ns, connection_id=conn.id)

        objects = scoped.session.execute(
            sqltext(
                """
                SELECT id, object_kind, schema_name, object_name, columns,
                       declared_foreign_keys, row_count_estimate,
                       suggested_sensitivity
                FROM helix_discovered_objects
                WHERE connection_id = :cid AND disappeared_at IS NULL
                ORDER BY object_name
                """
            ),
            {"cid": conn.id},
        ).all()

        by_object_name: dict[str, uuid.UUID] = {}

        for obj in objects:
            # Honour the plan. `mapped is None` means this run has no plan to
            # honour, in which case fall back to the same structural rule the
            # planner uses — tables and views only — rather than to "everything",
            # so a plan-less path can never be the permissive one.
            qualified = qualified_name(obj.schema_name, obj.object_name)

            # A file planned as a Document takes the prose path: its TEXT is
            # ingested and it becomes a `Document` concept that can be cited
            # clause by clause. Modelling it as a Source Table -- which is what
            # happened before -- produced `tables/leave_policy_md` with no text
            # in it and nothing to cite.
            if documents is not None and (conn.name, qualified) in documents:
                doc_id = _ingest_document(
                    scoped, scope, conn=conn, obj=obj, namespace=ns,
                    actor=actor, emit=emit,
                )
                if doc_id is not None:
                    created.append(doc_id)
                continue

            if mapped is None:
                if (obj.object_kind or "").lower() not in ("table", "base table", "view"):
                    skipped_by_plan.append(f"{conn.name}:{qualified}")
                    continue
            elif (conn.name, qualified) not in mapped:
                skipped_by_plan.append(f"{conn.name}:{qualified}")
                continue

            path = f"{ns}/tables/{_slug(obj.object_name)}"
            body = _render_table_body(obj)
            concept_id = write_concept(
                scoped,
                lake_id=scope.lake_id,
                product_id=scope.product_id,
                spec=ConceptWrite(
                    path=path,
                    node_type="Source Table",
                    namespace=ns,
                    title=obj.object_name,
                    description=(
                        f"{obj.object_kind} in {conn.name}"
                        + (f".{obj.schema_name}" if obj.schema_name else "")
                    ),
                    body_md=body,
                    # PII classification is SUGGESTED at discover time and
                    # surfaced for steward confirmation. Defaulting to internal
                    # rather than public means an unclassified column fails safe.
                    sensitivity=obj.suggested_sensitivity or "internal",
                    lifecycle="active",
                    connector_version=conn.connector_version,
                    frontmatter={
                        "resource": f"{conn.name}:{obj.schema_name or ''}.{obj.object_name}",
                        "sources": [
                            {
                                "id": f"{ns}-{_slug(obj.object_name)}",
                                "resource": f"connection://{conn.id}/{obj.object_name}",
                                "title": f"{conn.name} · {obj.object_name}",
                            }
                        ],
                        "generated": {
                            "by": f"process:extract/{conn.connector_kind}",
                            "at": datetime.now(timezone.utc).isoformat(),
                        },
                    },
                ),
                actor=actor,
                reason=f"EXTRACT from {conn.name}",
            )
            created.append(concept_id)
            by_object_name[obj.object_name] = concept_id

        # Source-local joins only. These are declared by the source, so writing
        # them is transcription rather than inference.
        #
        # Normalised, because the connectors emit TWO shapes: a hand-written one
        # gives {column, references_table, references_column}; SQLAlchemy
        # reflection gives {constrained_columns, referred_table,
        # referred_columns}. This read only the first, so every Postgres source
        # produced ZERO join edges while the Lineage tab -- which normalises --
        # showed seven from the same rows. One dataset, two readers, one of them
        # silently wrong: the compile wrote concepts and no relationships, and a
        # graph of disconnected nodes looked like a modelling problem rather
        # than a parsing bug.
        from .lineage import _normalise_fk  # noqa: PLC0415

        joins_written = 0
        for obj in objects:
            for raw_fk in (obj.declared_foreign_keys or []):
                fk = _normalise_fk(raw_fk)
                if fk is None:
                    continue
                target = by_object_name.get(fk["table"])
                if target and target != by_object_name.get(obj.object_name):
                    write_edge(
                        scoped,
                        lake_id=scope.lake_id,
                        product_id=scope.product_id,
                        from_id=by_object_name[obj.object_name],
                        to_id=target,
                        edge_type="joins_via",
                        actor=actor,
                        properties={
                            "from_column": ", ".join(c["from"] for c in fk["columns"]),
                            "to_column": ", ".join(c["to"] for c in fk["columns"]),
                            "constraint": fk.get("name"),
                            "declared_by_source": True,
                        },
                    )
                    joins_written += 1
        if joins_written:
            emit({"stage": "EXTRACT", "detail":
                  f"{joins_written} join(s) written from keys the source itself declares"})

        scoped.session.execute(
            sqltext(
                "UPDATE helix_sub_ontologies SET state = 'extracted', concept_count = :n "
                "WHERE id = :id"
            ),
            {"id": sub_id, "n": len(objects)},
        )
        emit({"phase": "EXTRACT", "namespace": ns, "state": "done", "concepts": len(objects)})

    ledger.write(
        scoped, event_type="lake.extract.completed", actor=actor,
        subject_kind="lake", subject_id=scope.lake_id, lake_id=scope.lake_id,
        payload={"namespaces": namespaces, "concepts": len(created), "scope": scope.kind},
    )

    if skipped_by_plan:
        # Reported, never silent. "12 concepts written" with no mention of the
        # 5 objects deliberately left out reads as full coverage, and someone
        # will eventually ask why a table they can see is missing.
        emit(
            {
                "phase": "EXTRACT",
                "state": "skipped",
                "count": len(skipped_by_plan),
                "objects": skipped_by_plan[:20],
                "why": (
                    "not mapped by the approved plan"
                    if mapped is not None
                    else "not a table or view, and this run carries no plan"
                ),
            }
        )

    return {
        "namespaces": namespaces,
        "concepts_created": len(created),
        "objects_skipped": len(skipped_by_plan),
        "skipped_objects": skipped_by_plan[:50],
        "honoured_plan": mapped is not None,
        # The assertion the phase exists to make. A non-zero value here means
        # something guessed, and a wrong guess at this stage is permanent.
        "cross_namespace_edges": _count_cross_namespace_edges(scoped, scope),
    }


def _upsert_sub_ontology(scoped, scope: CompileScope, *, namespace: str, connection_id) -> uuid.UUID:
    existing = scoped.session.execute(
        sqltext(
            """
            SELECT id FROM helix_sub_ontologies
            WHERE lake_id = :lake AND namespace = :ns
              AND product_id IS NOT DISTINCT FROM :pid
            """
        ),
        {"lake": scope.lake_id, "ns": namespace, "pid": scope.product_id},
    ).first()
    if existing:
        return existing.id

    sub_id = uuid.uuid4()
    scoped.session.execute(
        sqltext(
            """
            INSERT INTO helix_sub_ontologies
              (id, org_id, lake_id, product_id, namespace, connection_id, state, data_class)
            VALUES (:id, :org, :lake, :pid, :ns, :cid, 'extracting', 'operational_metadata')
            """
        ),
        {"id": sub_id, "org": scoped.org_id, "lake": scope.lake_id,
         "pid": scope.product_id, "ns": namespace, "cid": connection_id},
    )
    return sub_id


def _count_cross_namespace_edges(scoped, scope: CompileScope) -> int:
    """The extraction-isolation invariant, as a number.

    Asserted by a conformance test that fails the build. It is checked here as
    well because the compile should refuse to advance rather than let MEDIATE
    present decisions that were partly made already.
    """
    return scoped.session.execute(
        sqltext(
            """
            SELECT count(*) FROM helix_edges e
            JOIN helix_concepts a ON a.id = e.from_concept_id AND a.recorded_to IS NULL
            JOIN helix_concepts b ON b.id = e.to_concept_id AND b.recorded_to IS NULL
            WHERE e.lake_id = :lake
              AND e.product_id IS NOT DISTINCT FROM :pid
              AND a.namespace IS NOT NULL AND b.namespace IS NOT NULL
              AND a.namespace <> b.namespace
            """
        ),
        {"lake": scope.lake_id, "pid": scope.product_id},
    ).scalar_one()


# --------------------------------------------------------------------------- #
#  4 · UNIFY
# --------------------------------------------------------------------------- #
def unify(
    scoped: TenantSession,
    scope: CompileScope,
    *,
    actor: ledger.Actor,
    stream: StreamFn | None = None,
) -> dict[str, Any]:
    """Approved decisions become canonical entities and bridges.

    Refuses while any proposal is unresolved — **nothing unresolved is ever
    guessed**, and advancing past an open checkpoint is the one shortcut that
    would make every earlier safeguard pointless.

    Canonical entities emerge **above** the namespaces; the namespaced originals
    survive **beneath** as grounding, so *"which system said this?"* stays
    answerable forever.
    """
    from ..errors import checkpoint_unresolved

    emit = stream or (lambda _: None)

    unresolved = scoped.session.execute(
        sqltext(
            """
            SELECT count(*) FROM helix_graph_proposals
            WHERE lake_id = :lake AND product_id IS NOT DISTINCT FROM :pid
              AND state = 'proposed'
            """
        ),
        {"lake": scope.lake_id, "pid": scope.product_id},
    ).scalar_one()

    if unresolved:
        raise checkpoint_unresolved(
            details={"unresolved_count": unresolved},
            message=(
                f"{unresolved} reconciliation proposal(s) are still open. "
                "Unification cannot proceed while any cross-source question is "
                "unsettled."
            ),
        )

    approved = scoped.session.execute(
        sqltext(
            """
            SELECT p.id, p.conflict_type, p.left_concept_id, p.right_concept_id,
                   d.decision, d.payload
            FROM helix_graph_proposals p
            JOIN helix_reconciliation_decisions d ON d.proposal_id = p.id
            WHERE p.lake_id = :lake AND p.product_id IS NOT DISTINCT FROM :pid
              AND p.state = 'approved'
            """
        ),
        {"lake": scope.lake_id, "pid": scope.product_id},
    ).all()

    canonical_created = 0
    bridges = 0

    for row in approved:
        if row.decision == "map" and row.conflict_type == "identity":
            canonical_id = _create_canonical(scoped, scope, row, actor=actor)
            canonical_created += 1
            # Bridges, not a merge. Both originals stay, and both keep pointing
            # at the canonical concept, which is what preserves per-source
            # lineage after unification.
            for side in (row.left_concept_id, row.right_concept_id):
                if side:
                    write_edge(
                        scoped, lake_id=scope.lake_id, product_id=scope.product_id,
                        from_id=side, to_id=canonical_id, edge_type="same_as",
                        actor=actor, provenance="reconciled",
                    )
                    bridges += 1

        elif row.decision == "accept_synonym" and row.left_concept_id and row.right_concept_id:
            write_edge(
                scoped, lake_id=scope.lake_id, product_id=scope.product_id,
                from_id=row.left_concept_id, to_id=row.right_concept_id,
                edge_type="synonym_of", actor=actor, provenance="reconciled",
            )
            bridges += 1

        elif row.decision == "keep_distinct":
            # A semantic collision resolved by keeping them apart writes NO
            # edge. That is the correct outcome, and it is the one people
            # mistake for "nothing happened" -- the decision is recorded, and
            # the proposal will not be re-raised.
            continue

    scoped.session.execute(
        sqltext(
            "UPDATE helix_sub_ontologies SET state = 'unified' "
            "WHERE lake_id = :lake AND product_id IS NOT DISTINCT FROM :pid"
        ),
        {"lake": scope.lake_id, "pid": scope.product_id},
    )

    emit({"phase": "UNIFY", "state": "done", "canonical": canonical_created, "bridges": bridges})

    ledger.write(
        scoped, event_type="lake.unify.completed", actor=actor,
        subject_kind="lake", subject_id=scope.lake_id, lake_id=scope.lake_id,
        payload={"canonical_entities": canonical_created, "bridges": bridges,
                 "scope": scope.kind},
    )

    return {"canonical_entities": canonical_created, "bridges": bridges}


def _create_canonical(scoped, scope: CompileScope, proposal_row, *, actor) -> uuid.UUID:
    """A canonical entity **above** the namespaces (``namespace IS NULL``)."""
    left = scoped.session.execute(
        sqltext("SELECT title, path FROM helix_concepts WHERE id = :id"),
        {"id": proposal_row.left_concept_id},
    ).first()
    name = (left.title if left else None) or "Entity"
    path = f"entities/{_slug(name)}"

    return write_concept(
        scoped,
        lake_id=scope.lake_id,
        product_id=scope.product_id,
        spec=ConceptWrite(
            path=path,
            node_type="Entity",
            namespace=None,  # canonical: above the namespaces
            title=name,
            description=(
                f"Canonical {name}, bridging the source representations below. "
                "The namespaced originals are retained as grounding."
            ),
            lifecycle="active",
            frontmatter={
                "generated": {
                    "by": "process:unify",
                    "at": datetime.now(timezone.utc).isoformat(),
                },
            },
        ),
        actor=actor,
        reason=f"UNIFY from proposal {proposal_row.id}",
    )


def _render_table_body(obj) -> str:
    """Structural markdown (§4.2) — headings, lists, tables.

    A consumer walking a bundle by hand needs the structure; a model reading it
    needs it more, because prose about a schema is a lossy encoding of a schema.
    """
    lines = ["# Schema", ""]
    for col in (obj.columns or []):
        nullable = "" if col.get("nullable", True) else " · required"
        lines.append(
            f"- `{col.get('name')}` — {col.get('type', 'unknown')}{nullable}"
        )
    if obj.declared_foreign_keys:
        lines += ["", "# Relationships", ""]
        for fk in obj.declared_foreign_keys:
            lines.append(
                f"- `{fk.get('column')}` → `{fk.get('references_table')}."
                f"{fk.get('references_column')}` (declared by the source)"
            )
    if obj.row_count_estimate is not None:
        lines += ["", f"_Approximately {obj.row_count_estimate:,} rows at discovery._"]
    return "\n".join(lines)


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(name).lower()).strip("_")
