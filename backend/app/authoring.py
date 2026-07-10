"""Authoring & lifecycle services.

Concept authoring (create/edit/verify/delete) keeps the OKF files on disk, the
governed DB index, the link graph, and index.md all in sync. Product lifecycle
covers compile → golden-test → publish (the human-approved release gate).
"""
from __future__ import annotations

import hashlib
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from . import models
from .compiler import compile_product
from .llm import provider
from .okf import (
    OKFConcept,
    extract_links,
    is_reserved,
    load_bundle,
    make_concept,
    now_iso,
    to_markdown,
    validate_bundle,
    write_concept,
    write_indexes,
)
from .services import bundle_okf_concepts, sync_bundle
from .talk import answer_grounded, answer_question, judge_answer

CS = models.ConceptStatus


# --------------------------------------------------------------------------- #
#  low-level resync helpers
# --------------------------------------------------------------------------- #
def _okc(c: models.Concept) -> OKFConcept:
    return OKFConcept(path=c.path, frontmatter=c.frontmatter or {}, body=c.body or "")


def _write_file(bundle: models.Bundle, c: models.Concept) -> None:
    write_concept(bundle.path, _okc(c))


def _regenerate_index(db: Session, bundle: models.Bundle) -> None:
    rows = db.scalars(
        select(models.Concept).where(
            models.Concept.bundle_id == bundle.id, models.Concept.is_stub == False  # noqa: E712
        )
    ).all()
    write_indexes(bundle.path, [_okc(r) for r in rows], bundle.name)


def _rebuild_links_for(db: Session, bundle: models.Bundle, c: models.Concept) -> None:
    db.execute(delete(models.ConceptLink).where(models.ConceptLink.src_concept_id == c.id))
    id_by_path = {r.path: r.id for r in db.scalars(
        select(models.Concept).where(models.Concept.bundle_id == bundle.id)).all()}
    for txt, target in extract_links(_okc(c)):
        dst_id = id_by_path.get(target)
        if dst_id is None:
            stub = models.Concept(
                bundle_id=bundle.id, path=target, type="Stub", is_stub=True,
                title=target.rsplit("/", 1)[-1].removesuffix(".md"),
                status=CS.DRAFT, frontmatter={"type": "Stub"}, body="", tags=[])
            db.add(stub)
            db.flush()
            id_by_path[target] = stub.id
            dst_id = stub.id
        db.add(models.ConceptLink(
            bundle_id=bundle.id, src_concept_id=c.id, dst_path=target,
            dst_concept_id=dst_id, link_text=txt, kind="link"))


# --------------------------------------------------------------------------- #
#  concept authoring
# --------------------------------------------------------------------------- #
def edit_concept(db: Session, concept_id: int, patch: dict, actor: str) -> models.Concept:
    c = db.get(models.Concept, concept_id)
    if c is None:
        raise ValueError("concept not found")
    fm = dict(c.frontmatter or {})
    content_changed = False

    for key in ("title", "description"):
        if key in patch:
            setattr(c, key, patch[key])
            fm[key] = patch[key]
            content_changed = True
    if "tags" in patch:
        c.tags = patch["tags"]
        fm["tags"] = patch["tags"]
        content_changed = True
    if "body" in patch:
        c.body = patch["body"]
        content_changed = True
    if "sensitivity" in patch:
        c.sensitivity = patch["sensitivity"]
        fm["sensitivity"] = patch["sensitivity"]
    if "status" in patch:
        c.status = patch["status"]
        fm["status"] = patch["status"]

    # editing content invalidates a prior human verification (HITL integrity)
    if content_changed and c.verified:
        c.verified = False
        fm["verified"] = False
        if c.status in (CS.APPROVED, CS.PUBLISHED):
            c.status = CS.IN_REVIEW
            fm["status"] = CS.IN_REVIEW

    fm["timestamp"] = now_iso()
    c.timestamp = fm["timestamp"]
    c.frontmatter = fm

    bundle = db.get(models.Bundle, c.bundle_id)
    _write_file(bundle, c)
    _rebuild_links_for(db, bundle, c)
    _regenerate_index(db, bundle)
    db.add(models.AuditLog(actor=actor, action="concept.edit", subject=c.path,
                           detail={"fields": list(patch.keys())}))
    db.commit()
    db.refresh(c)
    return c


def verify_concept(db: Session, concept_id: int, decided_by: str) -> models.Concept:
    c = db.get(models.Concept, concept_id)
    if c is None:
        raise ValueError("concept not found")
    fm = dict(c.frontmatter or {})
    c.verified = True
    fm["verified"] = True
    if c.status in (CS.DRAFT, CS.IN_REVIEW):
        c.status = CS.APPROVED
        fm["status"] = CS.APPROVED
    fm["timestamp"] = now_iso()
    c.timestamp = fm["timestamp"]
    c.frontmatter = fm

    bundle = db.get(models.Bundle, c.bundle_id)
    _write_file(bundle, c)
    _regenerate_index(db, bundle)
    db.add(models.Approval(subject_type="concept", subject_id=c.id, action="verify",
                           decided_by=decided_by, decision="approved",
                           decided_at=datetime.now(timezone.utc)))
    db.add(models.AuditLog(actor=decided_by, action="concept.verify", subject=c.path))
    db.commit()
    db.refresh(c)
    return c


def delete_concept(db: Session, concept_id: int, actor: str) -> None:
    c = db.get(models.Concept, concept_id)
    if c is None:
        raise ValueError("concept not found")
    bundle = db.get(models.Bundle, c.bundle_id)
    path = c.path
    db.execute(delete(models.ConceptLink).where(models.ConceptLink.src_concept_id == c.id))
    # inbound links become dangling (stub) references
    for l in db.scalars(select(models.ConceptLink).where(models.ConceptLink.dst_concept_id == c.id)).all():
        l.dst_concept_id = None
    fpath = Path(bundle.path) / path
    if fpath.exists():
        fpath.unlink()
    db.delete(c)
    db.flush()
    _regenerate_index(db, bundle)
    db.add(models.AuditLog(actor=actor, action="concept.delete", subject=path))
    db.commit()


def create_concept(db: Session, bundle_id: int, data: dict, actor: str) -> models.Concept:
    bundle = db.get(models.Bundle, bundle_id)
    if bundle is None:
        raise ValueError("bundle not found")
    okc = make_concept(
        path=data["path"], type=data.get("type", "Concept"),
        title=data.get("title"), description=data.get("description"),
        tags=data.get("tags"), body=data.get("body", ""),
        owner=actor, domain=data.get("domain"), sensitivity=data.get("sensitivity", "internal"),
        status=CS.DRAFT, verified=False, version="0.1.0",
    )
    row = models.Concept(
        bundle_id=bundle.id, path=okc.path, type=okc.type or "Concept",
        title=okc.title, description=okc.description, tags=okc.tags,
        timestamp=okc.timestamp, frontmatter=okc.frontmatter, body=okc.body,
        status=CS.DRAFT, verified=False, sensitivity=okc.get("sensitivity", "internal"),
        owner=actor, domain=okc.get("domain"), version="0.1.0")
    db.add(row)
    db.flush()
    _write_file(bundle, row)
    _rebuild_links_for(db, bundle, row)
    _regenerate_index(db, bundle)
    db.add(models.AuditLog(actor=actor, action="concept.create", subject=row.path))
    db.commit()
    db.refresh(row)
    return row


# --------------------------------------------------------------------------- #
#  Context Product lifecycle
# --------------------------------------------------------------------------- #
HR_360_PATHS = [
    "entities/employee.md", "entities/department.md",
    "glossary/active_employee.md",
    "metrics/active_headcount.md", "metrics/average_base_salary.md",
    "metrics/regretted_attrition_rate.md",
    "rules/salary_visibility.md", "anti-patterns/terminated_in_headcount.md",
    "tables/hr_dim_employee.md", "tables/hr_dim_department.md",
    "tables/hr_fact_headcount_snapshot.md", "tables/hr_fact_compensation.md",
]

GOLDEN_TESTS = [
    ("What is the active headcount by department?", None),
    ("What is the average base salary of active employees?", None),
    ("What is the regretted attrition rate?", "awaits"),
]


def ensure_hr_workforce_360(db: Session, bundle: models.Bundle) -> models.ContextProduct:
    prod = db.scalar(select(models.ContextProduct).where(
        models.ContextProduct.bundle_id == bundle.id,
        models.ContextProduct.slug == "hr-workforce-360"))
    if prod is None:
        prod = models.ContextProduct(
            bundle_id=bundle.id, name="HR Workforce 360", slug="hr-workforce-360",
            purpose="Governed answers on headcount, workforce, and (entitled) compensation.",
            status=models.ProductStatus.DRAFT, concept_paths=HR_360_PATHS)
        db.add(prod)
        db.flush()
    else:
        prod.concept_paths = HR_360_PATHS

    if not db.scalar(select(models.GoldenTest).where(models.GoldenTest.product_id == prod.id)):
        for q, exp in GOLDEN_TESTS:
            db.add(models.GoldenTest(product_id=prod.id, question=q, expected=exp))

    if not db.scalar(select(models.AntiPattern).where(models.AntiPattern.bundle_id == bundle.id)):
        db.add(models.AntiPattern(
            bundle_id=bundle.id, scope="join",
            rule="Active headcount over hr_dim_employee must filter status/termination_date.",
            reason="Terminated employees inflate active headcount (terminated_in_headcount).",
            blocked_join="hr_dim_employee headcount without status filter",
            created_by="steward@cortex.local"))
    db.commit()
    db.refresh(prod)
    return prod


def _system_user(db: Session) -> models.User:
    return db.scalar(select(models.User).where(models.User.role == models.Role.ADMIN).order_by(models.User.id))


def _engine_for_bundle(db: Session, bundle_id: int):
    """Live source engine the bundle was compiled from, so golden data questions
    run against the real DB (mirrors the consumption gateway)."""
    from . import datasource as ds_svc

    states = db.scalars(select(models.CdcState).where(
        models.CdcState.bundle_id == bundle_id).order_by(models.CdcState.id.desc())).all()
    for st in states:
        ds = db.get(models.DataSource, st.datasource_id)
        if ds and ds.kind in ("postgres", "sqlite"):
            try:
                return ds_svc.get_engine(ds)
            except Exception:
                continue
    return None


def add_golden_test(db: Session, product: models.ContextProduct, question: str,
                    expected: str | None = None) -> models.GoldenTest:
    gt = models.GoldenTest(product_id=product.id, question=question.strip(), expected=(expected or None))
    db.add(gt)
    db.commit()
    db.refresh(gt)
    return gt


def add_golden_tests(db: Session, product: models.ContextProduct, items: list[dict]) -> list[models.GoldenTest]:
    """Bulk-add golden tests (e.g. imported from a CSV/Excel suite). One commit."""
    created: list[models.GoldenTest] = []
    for it in items:
        q = (it.get("question") or "").strip()
        if not q:
            continue
        gt = models.GoldenTest(product_id=product.id, question=q, expected=(it.get("expected") or None))
        db.add(gt)
        created.append(gt)
    if created:
        db.commit()
        for gt in created:
            db.refresh(gt)
    return created


def delete_golden_test(db: Session, product: models.ContextProduct, gid: int) -> dict:
    gt = db.get(models.GoldenTest, gid)
    if gt and gt.product_id == product.id:
        db.delete(gt)
        db.commit()
        return {"deleted": True}
    return {"deleted": False}


def run_golden_tests(db: Session, product: models.ContextProduct) -> dict:
    """Run each golden test through the full grounded pipeline (documents + data,
    like the copilot), then score it with an LLM-as-judge (semantic, not exact
    string). Persists the actual answer + score for the UI."""
    tester = _system_user(db)
    engine = _engine_for_bundle(db, product.bundle_id)
    tests = db.scalars(select(models.GoldenTest).where(models.GoldenTest.product_id == product.id)).all()
    results = []
    passed = 0
    for gt in tests:
        res = answer_grounded(db, gt.question, product, tester, engine=engine)
        answer = res.get("answer") or ""
        verdict = judge_answer(gt.question, gt.expected, answer)
        gt.last_result = "pass" if verdict["passed"] else "fail"
        gt.last_answer = answer[:2000]
        gt.last_score = verdict["score"]
        gt.last_run_at = datetime.now(timezone.utc)
        passed += 1 if verdict["passed"] else 0
        results.append({"id": gt.id, "question": gt.question, "expected": gt.expected,
                        "answer": answer, "result": gt.last_result,
                        "score": verdict["score"], "reason": verdict["reason"]})
    db.commit()
    return {"total": len(tests), "passed": passed, "failed": len(tests) - passed, "results": results}


def publish_product(db: Session, product: models.ContextProduct, decided_by: str) -> dict:
    bundle = db.get(models.Bundle, product.bundle_id)
    conformance = validate_bundle(load_bundle(bundle.path))
    golden = run_golden_tests(db, product)

    reasons = []
    if not conformance["conformant"]:
        reasons.append(f"{len(conformance['errors'])} OKF conformance error(s)")
    if golden["failed"] > 0:
        reasons.append(f"{golden['failed']} golden test(s) failing")

    if reasons:
        db.add(models.AuditLog(actor=decided_by, action="product.publish.blocked",
                               subject=product.slug, detail={"reasons": reasons}))
        db.commit()
        return {"published": False, "reasons": reasons, "conformance": conformance, "golden": golden}

    # bump version
    last = db.scalar(select(models.ProductVersion).where(
        models.ProductVersion.product_id == product.id).order_by(models.ProductVersion.id.desc()))
    parts = [int(x) for x in (last.version.split(".") if last else ["1", "0", "-1"])]
    version = f"{parts[0]}.{parts[1]}.{parts[2] + 1}" if last else "1.0.0"

    export_path = _export_product(db, product, bundle, version)
    pv = models.ProductVersion(product_id=product.id, version=version,
                               status=models.ProductStatus.PUBLISHED, created_by=decided_by,
                               approved_by=decided_by, export_path=export_path,
                               notes="Auto-gated: conformance + golden tests passed.")
    db.add(pv)
    product.status = models.ProductStatus.PUBLISHED
    db.flush()
    db.add(models.Approval(subject_type="product_version", subject_id=pv.id, action="publish",
                           decided_by=decided_by, decision="approved",
                           decided_at=datetime.now(timezone.utc)))
    db.add(models.AuditLog(actor=decided_by, action="product.publish", subject=product.slug,
                           detail={"version": version}))
    db.commit()
    return {"published": True, "version": version, "export_path": export_path,
            "conformance": conformance, "golden": golden}


def share_product(db: Session, product: models.ContextProduct, actor: str, enable: bool = True) -> dict:
    """Flip a product's sharing gate. Only a PUBLISHED product may be shared —
    that's what makes it visible to external agents through the Consumption API.
    Generates a stable share token (the credential agent developers embed)."""
    if enable:
        if product.status != models.ProductStatus.PUBLISHED:
            return {"shared": False, "reason": "Publish the product before sharing it."}
        product.shared = True
        if not product.share_token:
            product.share_token = secrets.token_hex(16)
        product.shared_at = datetime.now(timezone.utc)
        action = "product.share"
    else:
        product.shared = False
        product.shared_at = None
        action = "product.unshare"
    db.add(models.AuditLog(actor=actor, action=action, subject=product.slug))
    db.commit()
    db.refresh(product)
    return {
        "shared": product.shared, "share_token": product.share_token,
        "shared_at": product.shared_at.isoformat() if product.shared_at else None,
    }


# --------------------------------------------------------------------------- #
#  Human-in-the-loop raw ingest — raw file + instruction → governed OKF concept(s)
# --------------------------------------------------------------------------- #
_TYPE_FOLDER = {
    "Metric": "metrics", "Glossary Term": "glossary", "Business Rule": "rules",
    "Entity": "entities", "Anti-Pattern": "anti-patterns", "Reference": "references",
    "Playbook": "playbooks", "Few-Shot Example": "examples", "Source Table": "tables",
}


def _slugify(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", (s or "concept").lower()).strip("_")
    return s or "concept"


def _author_okf_from_raw(name: str, text: str, instruction: str) -> list[dict]:
    """Ask the LLM to turn a raw file + human instruction into OKF concept specs.
    Falls back to a single Reference concept that preserves the raw content."""
    types = ", ".join(_TYPE_FOLDER)
    system = (
        "You convert a raw enterprise file plus a human's plain-language instruction into one or more "
        "governed OKF (Open Knowledge Format) concepts. Valid concept types: " + types + ". "
        "Return STRICT JSON of the form {\"concepts\":[{\"type\":..,\"title\":..,\"description\":..,"
        "\"tags\":[..],\"body\":\"markdown\"}]}. The body is clean markdown that captures the file's meaning: "
        "for a Few-Shot Example use an '# Examples' section; for a Metric include a '# Definition' with the "
        "formula; for a Glossary Term a crisp one-paragraph definition. Honor the human's instruction. "
        "Produce 1-4 concepts."
    )
    user = f"INSTRUCTION FROM HUMAN:\n{instruction or '(none given)'}\n\nRAW FILE ({name}):\n{text[:6000]}\n\nJSON:"
    out = provider.chat_json(system, user, temperature=0.2, max_tokens=2000)
    specs = (out or {}).get("concepts") if isinstance(out, dict) else None
    if specs and isinstance(specs, list):
        cleaned = []
        for s in specs:
            if not isinstance(s, dict) or not s.get("title"):
                continue
            cleaned.append({
                "type": s.get("type") if s.get("type") in _TYPE_FOLDER else "Reference",
                "title": str(s["title"])[:200],
                "description": (s.get("description") or "")[:500],
                "tags": [str(t) for t in (s.get("tags") or [])][:8],
                "body": s.get("body") or "",
            })
        if cleaned:
            return cleaned
    # deterministic fallback — preserve the raw content verbatim as a Reference
    return [{
        "type": "Reference", "title": (instruction[:80] or name),
        "description": f"Imported from raw upload {name} (human-in-the-loop).",
        "tags": ["imported", "hitl"],
        "body": (f"> Human instruction: _{instruction or 'ingest as-is'}_\n\n"
                 f"Source file: `{name}`\n\n```\n{text[:4000]}\n```\n"),
    }]


def ingest_raw_files(db: Session, bundle_id: int, files: list[dict], instruction: str, actor: str) -> dict:
    """files = [{'name':.., 'text':..}]. Authors OKF concept(s) for each and
    re-syncs the lake (create_concept keeps files/index/graph in sync)."""
    bundle = db.get(models.Bundle, bundle_id)
    if bundle is None:
        raise ValueError("bundle not found")
    existing = {c.path for c in db.scalars(
        select(models.Concept).where(models.Concept.bundle_id == bundle_id)).all()}
    created: list[dict] = []
    for f in files:
        for spec in _author_okf_from_raw(f.get("name", "file"), f.get("text", ""), instruction):
            folder = _TYPE_FOLDER.get(spec["type"], "references")
            base = _slugify(spec["title"])
            path = f"{folder}/{base}.md"
            i = 2
            while path in existing:
                path = f"{folder}/{base}_{i}.md"
                i += 1
            existing.add(path)
            row = create_concept(db, bundle_id, {
                "path": path, "type": spec["type"], "title": spec["title"],
                "description": spec["description"], "tags": spec["tags"],
                "body": spec["body"], "sensitivity": "internal",
            }, actor=actor)
            created.append({"id": row.id, "path": row.path, "type": row.type, "title": row.title,
                            "source_file": f.get("name")})
    db.add(models.AuditLog(actor=actor, action="lake.ingest_raw", subject=bundle.slug,
                           detail={"files": [f.get("name") for f in files], "created": len(created)}))
    db.commit()
    return {"created": created, "count": len(created)}


def _export_product(db: Session, product: models.ContextProduct, bundle: models.Bundle, version: str) -> str:
    from .okf import write_bundle

    rows = db.scalars(select(models.Concept).where(
        models.Concept.bundle_id == bundle.id,
        models.Concept.path.in_(product.concept_paths or []),
        models.Concept.is_stub == False,  # noqa: E712
    )).all()
    root = Path(bundle.path).parent / "exports" / f"{product.slug}-v{version}"
    write_bundle(root, [_okc(r) for r in rows], f"{product.name} v{version}")
    return str(root)


# --------------------------------------------------------------------------- #
#  change requests (consumer feedback → approval)
# --------------------------------------------------------------------------- #
def submit_change_request(db: Session, *, workspace_id: int, title: str, kind: str,
                          payload: dict, submitted_by: str, product_id: int | None = None,
                          concept_path: str | None = None, ledger_id: int | None = None) -> models.ChangeRequest:
    cr = models.ChangeRequest(
        workspace_id=workspace_id, product_id=product_id, concept_path=concept_path,
        kind=kind, title=title, payload=payload, ledger_id=ledger_id,
        status=models.RequestStatus.OPEN, submitted_by=submitted_by)
    db.add(cr)
    db.add(models.AuditLog(actor=submitted_by, action="changerequest.submit", subject=title))
    db.commit()
    db.refresh(cr)
    return cr


def resolve_change_request(db: Session, cr_id: int, decision: str, resolver: str,
                           note: str | None = None) -> models.ChangeRequest:
    cr = db.get(models.ChangeRequest, cr_id)
    if cr is None:
        raise ValueError("change request not found")
    cr.status = models.RequestStatus.ACCEPTED if decision == "accept" else models.RequestStatus.REJECTED
    cr.resolved_by = resolver
    cr.resolved_at = datetime.now(timezone.utc)
    cr.note = note
    db.add(models.AuditLog(actor=resolver, action=f"changerequest.{decision}", subject=cr.title))

    # Accepting a CR that carries a concrete patch applies it as a governed edit
    # (which resets verification, re-entering the approval flow).
    patch = (cr.payload or {}).get("patch")
    if decision == "accept" and patch and cr.concept_path:
        bundle_ids = [b.id for b in db.scalars(
            select(models.Bundle).where(models.Bundle.workspace_id == cr.workspace_id)).all()]
        row = db.scalar(select(models.Concept).where(
            models.Concept.bundle_id.in_(bundle_ids or [0]),
            models.Concept.path == cr.concept_path))
        if row is not None:
            edit_concept(db, row.id, patch, actor=resolver)  # commits

    db.commit()
    db.refresh(cr)
    return cr


# --------------------------------------------------------------------------- #
#  version rollback + diff
# --------------------------------------------------------------------------- #
def _version_row(db: Session, product: models.ContextProduct, version: str) -> models.ProductVersion | None:
    return db.scalar(select(models.ProductVersion).where(
        models.ProductVersion.product_id == product.id, models.ProductVersion.version == version))


def _bump(last: models.ProductVersion | None) -> str:
    if not last:
        return "1.0.0"
    a, b, c = (last.version.split(".") + ["0", "0", "0"])[:3]
    return f"{a}.{b}.{int(c) + 1}"


def rollback_product(db: Session, product: models.ContextProduct, version: str, actor: str) -> dict:
    target = _version_row(db, product, version)
    if target is None or not target.export_path or not Path(target.export_path).exists():
        raise ValueError("no exported snapshot for that version")

    bundle = db.get(models.Bundle, product.bundle_id)
    ws = db.get(models.Workspace, bundle.workspace_id)

    snapshot = [c for c in load_bundle(target.export_path) if not is_reserved(c.path)]
    by_path = {c.path: c for c in bundle_okf_concepts(db, bundle)}
    for c in snapshot:
        by_path[c.path] = c  # restore snapshot content over current
    sync_bundle(db, ws, list(by_path.values()), name=bundle.name, slug=bundle.slug, actor=actor)

    last = db.scalar(select(models.ProductVersion).where(
        models.ProductVersion.product_id == product.id).order_by(models.ProductVersion.id.desc()))
    new_version = _bump(last)
    export_path = _export_product(db, product, bundle, new_version)
    pv = models.ProductVersion(product_id=product.id, version=new_version,
                               status=models.ProductStatus.PUBLISHED, created_by=actor,
                               approved_by=actor, export_path=export_path,
                               notes=f"Rollback to v{version}.")
    db.add(pv)
    product.status = models.ProductStatus.PUBLISHED
    db.add(models.AuditLog(actor=actor, action="product.rollback", subject=product.slug,
                           detail={"to": version, "new_version": new_version}))
    db.commit()
    return {"rolled_back": True, "restored_from": version, "new_version": new_version}


def _hashes(export_path: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for c in load_bundle(export_path):
        if not is_reserved(c.path):
            out[c.path] = hashlib.md5(to_markdown(c).encode("utf-8")).hexdigest()
    return out


def diff_versions(db: Session, product: models.ContextProduct, va: str, vb: str) -> dict:
    ra, rb = _version_row(db, product, va), _version_row(db, product, vb)
    if not ra or not rb or not ra.export_path or not rb.export_path:
        raise ValueError("both versions must have exported snapshots")
    ha, hb = _hashes(ra.export_path), _hashes(rb.export_path)
    return {
        "from": va, "to": vb,
        "added": sorted(p for p in hb if p not in ha),
        "removed": sorted(p for p in ha if p not in hb),
        "changed": sorted(p for p in ha if p in hb and ha[p] != hb[p]),
    }
