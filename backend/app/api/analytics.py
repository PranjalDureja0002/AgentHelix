"""Admin analytics — platform-wide aggregates + per-lake / per-user drill-down.

Read-only. Gives leadership a command view across every user and Context Lake,
and the full detail of any single lake (sources, CDC volume, concept coverage,
governance status, golden-test accuracy, and served answers)."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models
from ..db import get_db
from ..rbac import require

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _lake_quality(db: Session, bundle: models.Bundle) -> dict:
    concepts = db.scalars(select(models.Concept).where(
        models.Concept.bundle_id == bundle.id, models.Concept.is_stub == False)).all()  # noqa: E712
    stubs = db.scalar(select(func.count(models.Concept.id)).where(
        models.Concept.bundle_id == bundle.id, models.Concept.is_stub == True)) or 0  # noqa: E712
    total = len(concepts)
    by_type: dict[str, int] = {}
    by_status: dict[str, int] = {}
    verified = with_desc = documents = 0
    for c in concepts:
        by_type[c.type] = by_type.get(c.type, 0) + 1
        by_status[c.status] = by_status.get(c.status, 0) + 1
        if c.verified:
            verified += 1
        if (c.description or "").strip():
            with_desc += 1
        if c.type == "Document":
            documents += 1
    links = db.scalars(select(models.ConceptLink).where(models.ConceptLink.bundle_id == bundle.id)).all()
    broken = sum(1 for l in links if l.dst_concept_id is None or
                 (db.get(models.Concept, l.dst_concept_id) or models.Concept()).is_stub)
    link_health = round(100 * (1 - broken / len(links)), 1) if links else 100.0
    pct = lambda n: round(100 * n / total, 1) if total else 0.0  # noqa: E731
    vpct, dpct = pct(verified), pct(with_desc)
    score = round(0.45 * vpct + 0.25 * dpct + 0.30 * link_health)
    latest = max((c.updated_at for c in concepts if c.updated_at), default=None)
    return {
        "total": total, "stubs": stubs, "documents": documents,
        "verified": verified, "verified_pct": vpct, "described": with_desc, "described_pct": dpct,
        "links": len(links), "broken_links": broken, "link_health": link_health,
        "by_type": by_type, "by_status": by_status, "trust_score": score,
        "last_updated": latest.isoformat() if latest else None,
    }


@router.get("/overview")
def overview(db: Session = Depends(get_db), _=Depends(require("concept.read"))) -> dict:
    bundles = db.scalars(select(models.Bundle)).all()
    products = db.scalars(select(models.ContextProduct)).all()
    datasources = db.scalars(select(models.DataSource)).all()
    users = db.scalars(select(models.User)).all()
    ledger = db.scalars(select(models.DecisionLedger)).all()
    cdc_states = db.scalars(select(models.CdcState)).all()
    workspaces = {w.id: w for w in db.scalars(select(models.Workspace)).all()}

    prod_by_bundle: dict[int, models.ContextProduct] = {}
    for p in products:
        prod_by_bundle.setdefault(p.bundle_id, p)
    cdc_by_bundle: dict[int, list] = {}
    for st in cdc_states:
        if st.bundle_id is not None:
            cdc_by_bundle.setdefault(st.bundle_id, []).append(st)
    ds_by_id = {ds.id: ds for ds in datasources}

    lakes = []
    trust_scores = []
    for b in bundles:
        q = _lake_quality(db, b)
        trust_scores.append(q["trust_score"])

        # structured sources feeding this lake (via CDC) + CDC volume
        srcs = []
        seen: set[int] = set()
        feed_ws: set[int] = {b.workspace_id} if b.workspace_id else set()
        cdc_changes = 0
        cdc_enabled = False
        last_sync = None
        for st in cdc_by_bundle.get(b.id, []):
            cdc_changes += st.watermark or 0
            cdc_enabled = cdc_enabled or bool(st.enabled)
            if st.last_sync_at and (last_sync is None or st.last_sync_at > last_sync):
                last_sync = st.last_sync_at
            ds = ds_by_id.get(st.datasource_id)
            if ds and ds.id not in seen:
                seen.add(ds.id)
                if ds.workspace_id:
                    feed_ws.add(ds.workspace_id)
                srcs.append({"id": ds.id, "name": ds.name, "kind": ds.kind,
                             "status": ds.status, "tables": ds.table_count, "documents": None})

        # document sources feeding this lake: file/document stores in the feeding
        # workspace(s). These carry no CDC state, so they're linked by workspace.
        if q["documents"] > 0:
            doc_ds = [d for d in datasources
                      if d.kind == "files" and d.workspace_id in feed_ws and d.id not in seen]
            for d in doc_ds:
                seen.add(d.id)
                srcs.append({"id": d.id, "name": d.name, "kind": "files",
                             "status": d.status, "tables": None, "documents": q["documents"]})
            if not doc_ds:  # docs exist but no file source is linked — represent the store
                srcs.append({"id": None, "name": "Document store", "kind": "files",
                             "status": "ok", "tables": None, "documents": q["documents"]})

        prod = prod_by_bundle.get(b.id)
        pinfo = None
        if prod is not None:
            versions = db.scalars(select(models.ProductVersion).where(
                models.ProductVersion.product_id == prod.id).order_by(models.ProductVersion.id.desc())).all()
            golden = db.scalars(select(models.GoldenTest).where(models.GoldenTest.product_id == prod.id)).all()
            g_pass = sum(1 for g in golden if g.last_result == "pass")
            scores = [g.last_score for g in golden if g.last_score is not None]
            pinfo = {
                "id": prod.id, "slug": prod.slug, "name": prod.name,
                "status": prod.status, "shared": bool(prod.shared),
                "version": versions[0].version if versions else None,
                "golden_pass": g_pass, "golden_total": len(golden),
                "golden_score": round(sum(scores) / len(scores), 2) if scores else None,
            }

        lake_answers = [r for r in ledger if prod is not None and r.product_id == prod.id]
        confs = [r.confidence for r in lake_answers if r.confidence is not None]
        outc: dict[str, int] = {}
        for r in lake_answers:
            outc[r.outcome] = outc.get(r.outcome, 0) + 1

        lakes.append({
            "id": b.id, "name": b.name, "slug": b.slug,
            "workspace": workspaces[b.workspace_id].name if b.workspace_id in workspaces else None,
            "concepts": q["total"], "documents": q["documents"], "stubs": q["stubs"],
            "trust_score": q["trust_score"], "verified_pct": q["verified_pct"],
            "described_pct": q["described_pct"], "link_health": q["link_health"],
            "links": q["links"], "broken_links": q["broken_links"],
            "by_type": q["by_type"], "by_status": q["by_status"], "last_updated": q["last_updated"],
            "sources": srcs,
            "cdc": {"enabled": cdc_enabled, "changes": cdc_changes,
                    "last_sync": last_sync.isoformat() if last_sync else None},
            "product": pinfo,
            "answers": len(lake_answers),
            "avg_confidence": round(100 * sum(confs) / len(confs)) if confs else None,
            "outcomes": outc,
        })

    # per-user activity
    ans_by_consumer: dict[str, list] = {}
    for r in ledger:
        ans_by_consumer.setdefault(r.consumer or "unknown", []).append(r)
    user_rows = []
    for u in users:
        ua = ans_by_consumer.get(u.email, [])
        confs = [r.confidence for r in ua if r.confidence is not None]
        user_rows.append({
            "email": u.email, "name": u.name, "role": u.role, "answers": len(ua),
            "avg_confidence": round(100 * sum(confs) / len(confs)) if confs else None,
        })
    user_rows.sort(key=lambda x: -x["answers"])

    ds_by_kind: dict[str, int] = {}
    for ds in datasources:
        ds_by_kind[ds.kind] = ds_by_kind.get(ds.kind, 0) + 1

    platform = {
        "users": len(users),
        "active_users": len([e for e, a in ans_by_consumer.items() if e != "unknown" and a]),
        "lakes": len(bundles),
        "published": sum(1 for p in products if p.status == "published"),
        "shared": sum(1 for p in products if p.shared),
        "datasources": len(datasources),
        "datasources_ok": sum(1 for ds in datasources if ds.status == "ok"),
        "datasources_by_kind": ds_by_kind,
        "concepts": sum(l["concepts"] for l in lakes),
        "documents": sum(l["documents"] for l in lakes),
        "answers": len(ledger),
        "cdc_changes": sum(st.watermark or 0 for st in cdc_states),
        "avg_trust": round(sum(trust_scores) / len(trust_scores)) if trust_scores else 0,
    }
    return {"platform": platform, "lakes": lakes, "users": user_rows}
