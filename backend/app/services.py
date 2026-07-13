"""Application services that bridge the OKF file layer and the governed DB index."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from . import models
from .config import get_settings
from .okf import (
    OKFConcept,
    extract_links,
    is_reserved,
    load_bundle,
    validate_bundle,
    write_bundle,
)

R = models.Role

DEFAULT_PERSONAS = [
    ("admin@cortex.local", "Alex Rao", R.ADMIN),
    ("maya.creator@cortex.local", "Maya Sethi", R.CREATOR),
    ("rahul.owner@cortex.local", "Rahul Menon", R.OWNER),
    ("steward@cortex.local", "Priya Nair", R.STEWARD),
    ("consumer@cortex.local", "Sales Consumer", R.CONSUMER),
    ("auditor@cortex.local", "Compliance Auditor", R.AUDITOR),
]


def bootstrap_defaults(db: Session) -> models.Workspace:
    """Ensure a default workspace and one user per persona exist."""
    ws = db.scalar(select(models.Workspace).where(models.Workspace.slug == "enterprise-finance-ops"))
    if ws is None:
        ws = models.Workspace(
            name="Enterprise Finance Operations",
            slug="enterprise-finance-ops",
            description="Governed context workspace for enterprise finance operations.",
        )
        db.add(ws)
        db.flush()

    for email, name, role in DEFAULT_PERSONAS:
        if not db.scalar(select(models.User).where(models.User.email == email)):
            budget = 200_000 if role == R.CONSUMER else None
            db.add(models.User(email=email, name=name, role=role, workspace_id=ws.id, token_budget=budget))

    db.commit()
    return ws


def _concept_row(bundle_id: int, c: OKFConcept) -> models.Concept:
    fm = c.frontmatter
    return models.Concept(
        bundle_id=bundle_id,
        path=c.path,
        type=c.type or "Concept",
        title=c.title,
        description=c.description,
        resource=c.resource,
        tags=c.tags,
        timestamp=c.timestamp,
        frontmatter=fm,
        body=c.body,
        status=str(fm.get("status", models.ConceptStatus.DRAFT)),
        verified=bool(fm.get("verified", False)),
        sensitivity=str(fm.get("sensitivity", models.Sensitivity.INTERNAL)),
        owner=fm.get("owner"),
        domain=fm.get("domain"),
        version=str(fm.get("version", "0.1.0")),
        valid_from=fm.get("valid_from"),
        valid_to=fm.get("valid_to"),
    )


def sync_bundle(
    db: Session,
    workspace: models.Workspace,
    concepts: list[OKFConcept],
    *,
    name: str,
    slug: str,
    actor: str | None = None,
) -> dict:
    """Write concepts to disk as an OKF bundle and (re)index them into the DB.

    Rebuilds the concept + link index for the bundle. Unresolved link targets
    become ghost/stub concept rows (spec-allowed not-yet-written knowledge).
    """
    settings = get_settings()
    root = Path(settings.bundles_dir) / workspace.slug / slug

    # 1) materialize the OKF bundle on disk (source of truth) + index.md
    write_bundle(root, concepts, name)

    # 2) upsert the bundle row
    bundle = db.scalar(
        select(models.Bundle).where(
            models.Bundle.workspace_id == workspace.id, models.Bundle.slug == slug
        )
    )
    if bundle is None:
        bundle = models.Bundle(
            workspace_id=workspace.id, name=name, slug=slug,
            path=str(root), domain=workspace.name,
        )
        db.add(bundle)
        db.flush()
    else:
        bundle.path = str(root)

    # 3) rebuild the concept + link index
    db.execute(delete(models.ConceptLink).where(models.ConceptLink.bundle_id == bundle.id))
    db.execute(delete(models.Concept).where(models.Concept.bundle_id == bundle.id))
    db.flush()

    real = [c for c in concepts if not is_reserved(c.path)]
    id_by_path: dict[str, int] = {}
    for c in real:
        row = _concept_row(bundle.id, c)
        db.add(row)
        db.flush()
        id_by_path[c.path] = row.id

    link_count = 0
    stub_count = 0
    for c in real:
        for text, target in extract_links(c):
            dst_id = id_by_path.get(target)
            if dst_id is None:
                stub = models.Concept(
                    bundle_id=bundle.id, path=target, type="Stub",
                    title=target.rsplit("/", 1)[-1].removesuffix(".md"),
                    status=models.ConceptStatus.DRAFT, is_stub=True,
                    frontmatter={"type": "Stub"}, body="", tags=[],
                )
                db.add(stub)
                db.flush()
                id_by_path[target] = stub.id
                dst_id = stub.id
                stub_count += 1
            db.add(models.ConceptLink(
                bundle_id=bundle.id, src_concept_id=id_by_path[c.path],
                dst_path=target, dst_concept_id=dst_id, link_text=text, kind="link",
            ))
            link_count += 1

    db.add(models.AuditLog(
        actor=actor, action="bundle.sync", subject=f"bundle:{bundle.id}",
        detail={"concepts": len(real), "links": link_count, "stubs": stub_count},
    ))
    db.commit()
    _write_log_md(db, bundle)

    report = validate_bundle(concepts)
    return {
        "bundle_id": bundle.id,
        "bundle_slug": bundle.slug,
        "path": str(root),
        "concepts": len(real),
        "links": link_count,
        "stubs": stub_count,
        "conformant": report["conformant"],
        "errors": report["errors"],
        "warnings": len(report["warnings"]),
    }


def concept_to_dict(c: models.Concept, *, include_body: bool = True) -> dict:
    d = {
        "id": c.id,
        "bundle_id": c.bundle_id,
        "path": c.path,
        "type": c.type,
        "title": c.title,
        "description": c.description,
        "resource": c.resource,
        "tags": c.tags or [],
        "timestamp": c.timestamp,
        "status": c.status,
        "verified": c.verified,
        "sensitivity": c.sensitivity,
        "owner": c.owner,
        "domain": c.domain,
        "version": c.version,
        "valid_from": c.valid_from,
        "valid_to": c.valid_to,
        "is_stub": c.is_stub,
    }
    if include_body:
        d["frontmatter"] = c.frontmatter
        d["body"] = c.body
    return d


def graph_for_bundle(db: Session, bundle: models.Bundle) -> dict:
    """Build the knowledge graph from the authoritative DB index (not disk)."""
    from .okf import build_graph

    return build_graph(bundle_okf_concepts(db, bundle))


def ensure_demo_ready(db: Session) -> None:
    """Make the app immediately demonstrable: seed the source if empty, introspect
    a bundle if none exists, and ensure the HR Workforce 360 product. Best-effort."""
    from sqlalchemy import inspect as sa_inspect

    from .connectors import build_bundle_concepts
    from .db import get_source_engine

    ws = bootstrap_defaults(db)
    if not get_settings().auto_seed_demo:
        return  # clean start: personas + workspace only, no auto-seeded lake

    engine = get_source_engine()
    if "hr_dim_employee" not in sa_inspect(engine).get_table_names():
        from .seed import seed_all
        seed_all(engine)

    bundle = db.scalar(select(models.Bundle).where(models.Bundle.workspace_id == ws.id))
    if bundle is None:
        concepts = build_bundle_concepts(get_source_engine(), owner="maya.creator@cortex.local")
        res = sync_bundle(db, ws, concepts, name="HR & Finance Knowledge Base",
                          slug="hr-finance-kb", actor="system")
        bundle = db.get(models.Bundle, res["bundle_id"])

    from .authoring import ensure_hr_workforce_360
    ensure_hr_workforce_360(db, bundle)


def ensure_lake_product(db: Session, bundle: models.Bundle, name: str) -> models.ContextProduct:
    """Ensure a full-bundle Context Product exists over a compiled lake, so the
    consumption API (and external copilot) can query the ENTIRE schema + policies.
    ``concept_paths = []`` means 'all concepts in the bundle' (no curated subset)."""
    slug = f"{bundle.slug}-product"
    prod = db.scalar(select(models.ContextProduct).where(
        models.ContextProduct.bundle_id == bundle.id, models.ContextProduct.slug == slug))
    if prod is None:
        # Starts as DRAFT: the owner must Run golden tests → Publish → Share in
        # Context Ops before any external agent can reach it. (Sharing is gated
        # on `shared`, so a draft lake is never exposed.)
        prod = models.ContextProduct(
            bundle_id=bundle.id, name=name, slug=slug,
            purpose="Governed answers over the full HR Production Lake — schema, metrics, and policies.",
            status=models.ProductStatus.DRAFT, concept_paths=[])
        db.add(prod)
        db.flush()
    else:
        prod.name = name
        prod.concept_paths = []
    # No golden tests are seeded — the owner authors or uploads their own suite
    # in Context Ops (a genuine regression set, not canned questions).
    db.commit()
    db.refresh(prod)
    return prod


def bundle_okf_concepts(db: Session, bundle: models.Bundle) -> list[OKFConcept]:
    """Reconstruct OKFConcepts from the DB index for a bundle (non-stub)."""
    rows = db.scalars(
        select(models.Concept).where(
            models.Concept.bundle_id == bundle.id, models.Concept.is_stub == False  # noqa: E712
        )
    ).all()
    return [OKFConcept(path=r.path, frontmatter=r.frontmatter or {}, body=r.body or "") for r in rows]


_LOG_ACTIONS = {"bundle.sync", "concept.create", "concept.edit", "concept.verify", "concept.delete",
                "product.publish", "product.rollback", "datasource.seed_hr", "cdc.sync", "changerequest.accept",
                "contextops.apply"}


def _write_log_md(db: Session, bundle: models.Bundle) -> None:
    """Write the reserved OKF ``log.md`` change history from the audit log."""
    from .okf import generate_log

    rows = db.scalars(select(models.AuditLog).order_by(models.AuditLog.id.desc()).limit(150)).all()
    events = [{
        "created_at": r.created_at.isoformat() if r.created_at else "",
        "actor": r.actor, "action": r.action, "subject": r.subject, "detail": r.detail,
    } for r in rows if r.action in _LOG_ACTIONS]
    try:
        (Path(bundle.path) / "log.md").write_text(generate_log(events, bundle.name), encoding="utf-8")
    except OSError:
        pass


def compile_datasource_events(ds_id: int, workspace_id: int, name: str, slug: str, actor: str,
                              doc_datasource_ids: list[int] | None = None):
    """Generator that compiles a live DataSource into an OKF bundle, yielding
    progress events (for SSE). Uses its own DB session (safe under streaming).

    If ``doc_datasource_ids`` is given, the referenced Directory Files sources are
    ingested into the SAME bundle — one Context Lake from two connectors."""
    from sqlalchemy import inspect as sa_inspect

    from . import datasource as ds_svc
    from .connectors.sql import (
        _objects, cross_link_concepts, derive_entities, derive_joins, source_concept,
    )
    from .db import SessionLocal

    db = SessionLocal()
    try:
        ds = db.get(models.DataSource, ds_id)
        ws = db.get(models.Workspace, workspace_id)
        if ds is None or ws is None:
            yield {"stage": "error", "message": "data source or project not found"}
            return
        yield {"stage": "connect", "message": f"Connecting to {ds.kind} · {ds.name} …"}
        engine = ds_svc.get_engine(ds)
        insp = sa_inspect(engine)
        dialect = engine.dialect.name
        objs = _objects(insp)
        total = len(objs)
        path_for = {n: f"tables/{n}.md" for n, _ in objs}
        yield {"stage": "discover", "message": f"Discovered {total} tables & views in {ds.database or ds.name}", "total": total}

        concepts: list[OKFConcept] = []
        for i, (nm, kind) in enumerate(objs, 1):
            concepts.append(source_concept(insp, nm, kind, path_for, dialect, actor, engine=engine))
            yield {"stage": "concept", "message": f"Modeling {nm}", "i": i, "total": total, "name": nm, "concept_type": kind}

        yield {"stage": "entities", "message": "Deriving business entities from foreign keys …"}
        entities = derive_entities(engine, owner=actor)
        concepts.extend(entities)
        joins = derive_joins(engine, owner=actor)
        concepts.extend(joins)
        yield {"stage": "entities", "message": f"Derived {len(entities)} entities and {len(joins)} join paths"}

        from . import llm
        if llm.available():
            from .connectors.enrich import (
                enrich_descriptions, generate_business_concepts, guess_domain, schema_summary,
            )
            domain = guess_domain(engine)
            yield {"stage": "enrich", "message": f"AI is authoring business meaning for the {domain} domain …"}
            try:
                summ = schema_summary(engine)
                descs = enrich_descriptions(summ, domain)
                for c in concepts:
                    base = c.path.rsplit("/", 1)[-1].removesuffix(".md")
                    if descs.get(base):
                        c.frontmatter["description"] = descs[base]
                biz = generate_business_concepts(engine, summ, domain, actor)
                concepts.extend(biz)
                yield {"stage": "enrich", "message": f"AI authored {len(biz)} governed business concepts (metrics, glossary, rules, anti-patterns)"}
            except Exception as e:  # noqa: BLE001
                yield {"stage": "enrich", "message": f"AI enrichment skipped: {str(e)[:120]}"}

        # make links bidirectional: tables ← metrics/joins, entities ← metrics
        cross_link_concepts(concepts)

        # fold in unstructured documents (Directory Files connectors) → same bundle
        doc_ids = doc_datasource_ids or []
        doc_total = 0
        if doc_ids:
            from .connectors import build_link_index, ingest_directory
            link_index = build_link_index(concepts)
            for did in doc_ids:
                dds = db.get(models.DataSource, did)
                if not dds or dds.kind != "files" or not dds.file_path:
                    continue
                yield {"stage": "documents", "message": f"Ingesting documents from {dds.name} …"}
                docs = ingest_directory(dds.file_path, owner=actor, link_index=link_index, source_name=dds.name)
                concepts.extend(docs)
                doc_total += len(docs)
                dds.table_count = len(docs)
                yield {"stage": "documents",
                       "message": f"Linked {len(docs)} document(s) from {dds.name} into the graph",
                       "count": len(docs), "source": dds.name}

        yield {"stage": "link", "message": f"Linking the knowledge graph — {len(entities)} entities …"}
        res = sync_bundle(db, ws, concepts, name=name, slug=slug, actor=actor)
        yield {"stage": "index", "message": "Writing index.md + log.md …"}
        # link CDC state (source -> bundle) so change-capture knows what to update
        from . import cdc
        st = db.scalar(select(models.CdcState).where(models.CdcState.datasource_id == ds.id))
        if st is None:
            st = models.CdcState(datasource_id=ds.id, bundle_id=res["bundle_id"], workspace_id=ws.id,
                                 schema_snapshot=cdc.schema_snapshot(engine))
            db.add(st)
        else:
            st.bundle_id = res["bundle_id"]
            st.schema_snapshot = cdc.schema_snapshot(engine)
        db.commit()
        # ensure a full-bundle Context Product so the copilot can query everything
        bundle_row = db.get(models.Bundle, res["bundle_id"])
        ensure_lake_product(db, bundle_row, name)
        yield {"stage": "done", "message": "Context Lake ready.", "summary": res,
               "bundle_id": res["bundle_id"], "concepts": res["concepts"],
               "entities": len(entities), "links": res["links"], "documents": doc_total}
    except Exception as e:  # noqa: BLE001
        yield {"stage": "error", "message": str(e)[:300]}
    finally:
        db.close()


def upsert_concepts(db: Session, bundle: models.Bundle, concepts: list[OKFConcept],
                    removed_paths: list[str] | None = None) -> None:
    """Incrementally update a bundle: upsert the given concepts, remove others,
    rebuild affected links, and regenerate index.md + log.md."""
    from .okf import extract_links, write_concept, write_indexes

    root = Path(bundle.path)
    for rp in removed_paths or []:
        row = db.scalar(select(models.Concept).where(
            models.Concept.bundle_id == bundle.id, models.Concept.path == rp))
        if row:
            db.execute(delete(models.ConceptLink).where(models.ConceptLink.src_concept_id == row.id))
            for l in db.scalars(select(models.ConceptLink).where(models.ConceptLink.dst_concept_id == row.id)).all():
                l.dst_concept_id = None
            fp = root / rp
            if fp.exists():
                fp.unlink()
            db.delete(row)
    db.flush()

    for c in concepts:
        row = db.scalar(select(models.Concept).where(
            models.Concept.bundle_id == bundle.id, models.Concept.path == c.path))
        if row is None:
            row = _concept_row(bundle.id, c)
            db.add(row)
        else:
            fm = c.frontmatter
            row.type = c.type or "Concept"
            row.title, row.description, row.resource = c.title, c.description, c.resource
            row.tags, row.timestamp, row.frontmatter, row.body = c.tags, c.timestamp, fm, c.body
            row.sensitivity = fm.get("sensitivity", row.sensitivity)
            row.domain = fm.get("domain", row.domain)
            # keep first-class governance columns in sync with frontmatter
            row.status = str(fm.get("status", row.status))
            row.verified = bool(fm.get("verified", row.verified))
            row.version = str(fm.get("version", row.version))
            row.valid_from = fm.get("valid_from", row.valid_from)
            row.valid_to = fm.get("valid_to", row.valid_to)
            row.owner = fm.get("owner", row.owner)
        db.flush()
        write_concept(root, c)

    id_by_path = {r.path: r.id for r in db.scalars(
        select(models.Concept).where(models.Concept.bundle_id == bundle.id)).all()}
    for c in concepts:
        src_id = id_by_path.get(c.path)
        if not src_id:
            continue
        db.execute(delete(models.ConceptLink).where(models.ConceptLink.src_concept_id == src_id))
        for txt, target in extract_links(c):
            dst_id = id_by_path.get(target)
            if dst_id is None:
                stub = models.Concept(bundle_id=bundle.id, path=target, type="Stub", is_stub=True,
                                      title=target.rsplit("/", 1)[-1].removesuffix(".md"),
                                      status="draft", frontmatter={"type": "Stub"}, body="", tags=[])
                db.add(stub)
                db.flush()
                id_by_path[target] = stub.id
                dst_id = stub.id
            db.add(models.ConceptLink(bundle_id=bundle.id, src_concept_id=src_id, dst_path=target,
                                      dst_concept_id=dst_id, link_text=txt, kind="link"))

    all_rows = db.scalars(select(models.Concept).where(
        models.Concept.bundle_id == bundle.id, models.Concept.is_stub == False)).all()  # noqa: E712
    okcs = [OKFConcept(path=r.path, frontmatter=r.frontmatter or {}, body=r.body or "") for r in all_rows]
    write_indexes(root, okcs, bundle.name)
    db.commit()
    _write_log_md(db, bundle)


def cdc_sync_events(ds_id: int, actor: str):
    """Generator: read captured changes + schema diff, incrementally update the
    linked Context Lake, yielding progress events (SSE)."""
    from sqlalchemy import inspect as sa_inspect

    from . import cdc
    from . import datasource as ds_svc
    from .connectors.sql import cross_link_concepts, derive_entities, derive_joins, source_concept
    from .db import SessionLocal

    db = SessionLocal()
    try:
        ds = db.get(models.DataSource, ds_id)
        state = db.scalar(select(models.CdcState).where(models.CdcState.datasource_id == ds_id))
        if not ds or not state or not state.bundle_id:
            yield {"stage": "error", "message": "CDC not enabled or project not compiled yet"}
            return
        bundle = db.get(models.Bundle, state.bundle_id)
        engine = ds_svc.get_engine(ds)
        changes = cdc.read_changes(engine, state.watermark or 0)
        insp = sa_inspect(engine)
        dialect = engine.dialect.name
        current = cdc.schema_snapshot(engine)
        prev = state.schema_snapshot or {}
        new_tables = [t for t in current if t not in prev]
        dropped = [t for t in prev if t not in current]
        col_changed = [t for t in current if t in prev and current[t] != prev[t]]
        changed_tables = {c["table"] for c in changes}
        affected = (changed_tables | set(new_tables) | set(col_changed)) & set(current.keys())

        yield {"stage": "detect",
               "message": (f"{len(changes)} row change(s) in {len(changed_tables)} table(s); "
                           f"{len(new_tables)} new, {len(dropped)} dropped, {len(col_changed)} altered"),
               "changes": len(changes), "tables": sorted(changed_tables)}

        if not affected and not dropped:
            state.watermark = changes[-1]["id"] if changes else state.watermark
            state.schema_snapshot = current
            state.last_sync_at = datetime.now(timezone.utc)
            db.commit()
            yield {"stage": "done", "message": "No structural changes — Context Lake is current.",
                   "summary": {"rerendered": 0}}
            return

        path_for = {t: f"tables/{t}.md" for t in current}
        rederived: list[OKFConcept] = []
        for i, t in enumerate(sorted(affected), 1):
            rederived.append(source_concept(insp, t, "Source Table", path_for, dialect, actor, engine=engine))
            yield {"stage": "remodel", "message": f"Re-modeling {t}", "i": i, "total": len(affected), "name": t}

        entities = derive_entities(engine, owner=actor)
        joins = derive_joins(engine, owner=actor)
        removed = [f"tables/{t}.md" for t in dropped]
        yield {"stage": "apply", "message": "Applying incremental update to the Context Lake …"}
        db.add(models.AuditLog(actor=actor, action="cdc.sync", subject=bundle.name,
                               detail={"row_changes": len(changes), "tables": len(affected),
                                       "new": len(new_tables), "dropped": len(dropped)}))
        db.flush()
        batch = cross_link_concepts(rederived + entities + joins)
        upsert_concepts(db, bundle, batch, removed_paths=removed)
        state.watermark = changes[-1]["id"] if changes else state.watermark
        state.schema_snapshot = current
        state.last_sync_at = datetime.now(timezone.utc)
        db.commit()
        g = graph_for_bundle(db, bundle)
        yield {"stage": "done", "message": "Context Lake updated.",
               "summary": {"rerendered": len(affected), "new": len(new_tables), "dropped": len(dropped)},
               "concepts": g["stats"]["concepts"], "edges": g["stats"]["edges"]}
    except Exception as e:  # noqa: BLE001
        yield {"stage": "error", "message": str(e)[:300]}
    finally:
        db.close()
