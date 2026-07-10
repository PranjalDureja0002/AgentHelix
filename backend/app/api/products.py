"""Context Product endpoints — compile, golden tests, and the publish gate."""
from __future__ import annotations

import csv
import io

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import authoring, models
from ..compiler import compile_product
from ..db import get_db
from ..rbac import require

router = APIRouter(prefix="/products", tags=["products"])


def _product_dict(db: Session, p: models.ContextProduct) -> dict:
    versions = db.scalars(
        select(models.ProductVersion)
        .where(models.ProductVersion.product_id == p.id)
        .order_by(models.ProductVersion.id.desc())
    ).all()
    golden = db.scalars(
        select(models.GoldenTest).where(models.GoldenTest.product_id == p.id)
    ).all()
    return {
        "id": p.id, "bundle_id": p.bundle_id, "name": p.name, "slug": p.slug,
        "purpose": p.purpose, "status": p.status, "concept_paths": p.concept_paths or [],
        "shared": bool(p.shared), "share_token": p.share_token,
        "shared_at": p.shared_at.isoformat() if p.shared_at else None,
        "versions": [
            {"version": v.version, "status": v.status, "approved_by": v.approved_by,
             "export_path": v.export_path,
             "created_at": v.created_at.isoformat() if v.created_at else None}
            for v in versions
        ],
        "golden_tests": [
            {"id": g.id, "question": g.question, "expected": g.expected, "last_result": g.last_result,
             "last_answer": g.last_answer, "last_score": g.last_score}
            for g in golden
        ],
    }


@router.get("")
def list_products(
    workspace_id: int | None = None,
    db: Session = Depends(get_db),
    _=Depends(require("concept.read")),
) -> list[dict]:
    q = select(models.ContextProduct).order_by(models.ContextProduct.id)
    if workspace_id:
        bundle_ids = [b.id for b in db.scalars(
            select(models.Bundle).where(models.Bundle.workspace_id == workspace_id)).all()]
        q = q.where(models.ContextProduct.bundle_id.in_(bundle_ids or [0]))
    return [_product_dict(db, p) for p in db.scalars(q).all()]


def _get(db: Session, product_id: int) -> models.ContextProduct:
    p = db.get(models.ContextProduct, product_id)
    if p is None:
        raise HTTPException(404, "product not found")
    return p


@router.get("/{product_id}")
def get_product(product_id: int, db: Session = Depends(get_db), _=Depends(require("concept.read"))) -> dict:
    return _product_dict(db, _get(db, product_id))


@router.get("/{product_id}/compile")
def compile_prod(product_id: int, db: Session = Depends(get_db), _=Depends(require("concept.read"))) -> dict:
    return compile_product(db, _get(db, product_id))


@router.post("/{product_id}/golden/run")
def run_golden(product_id: int, db: Session = Depends(get_db), _=Depends(require("concept.write"))) -> dict:
    return authoring.run_golden_tests(db, _get(db, product_id))


class GoldenCreate(BaseModel):
    question: str
    expected: str | None = None


@router.post("/{product_id}/golden")
def add_golden(product_id: int, req: GoldenCreate, db: Session = Depends(get_db),
               _=Depends(require("concept.write"))) -> dict:
    gt = authoring.add_golden_test(db, _get(db, product_id), req.question, req.expected)
    return {"id": gt.id, "question": gt.question, "expected": gt.expected, "last_result": gt.last_result}


@router.delete("/{product_id}/golden/{gid}")
def del_golden(product_id: int, gid: int, db: Session = Depends(get_db),
               _=Depends(require("concept.write"))) -> dict:
    return authoring.delete_golden_test(db, _get(db, product_id), gid)


def _rows_from_file(filename: str, raw: bytes) -> list[list[str]]:
    name = (filename or "").lower()
    if name.endswith((".xlsx", ".xlsm")):
        from openpyxl import load_workbook

        wb = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
        ws = wb.active
        return [["" if c is None else str(c) for c in r] for r in ws.iter_rows(values_only=True)]
    text = raw.decode("utf-8-sig", errors="ignore")
    return [r for r in csv.reader(io.StringIO(text))]


def _parse_golden(filename: str, raw: bytes) -> list[dict]:
    """Lenient: use a 'question'/'expected' header if present, else col0=question,
    col1=expected. Returns [{question, expected}]."""
    rows = [r for r in _rows_from_file(filename, raw) if any((c or "").strip() for c in r)]
    if not rows:
        return []
    header = [(c or "").strip().lower() for c in rows[0]]
    has_header = any(("question" in h) or h in ("q", "test", "prompt") for h in header)
    if has_header:
        qi = next((i for i, h in enumerate(header) if "question" in h or h in ("q", "test", "prompt")), 0)
        ei = next((i for i, h in enumerate(header) if "expect" in h or h in ("answer", "contains")), None)
        data = rows[1:]
    else:
        qi, ei, data = 0, 1, rows
    items: list[dict] = []
    for r in data:
        q = (r[qi].strip() if qi < len(r) else "")
        if not q:
            continue
        exp = (r[ei].strip() if (ei is not None and ei < len(r) and r[ei]) else None)
        items.append({"question": q, "expected": exp or None})
    return items


@router.post("/{product_id}/golden/upload")
async def upload_golden(product_id: int, file: UploadFile = File(...), db: Session = Depends(get_db),
                        _=Depends(require("concept.write"))) -> dict:
    """Import a golden-test suite from a CSV or Excel file (columns: question,
    optional expected)."""
    raw = await file.read()
    try:
        items = _parse_golden(file.filename or "", raw)
    except Exception as e:
        raise HTTPException(400, f"could not parse {file.filename}: {e}")
    if not items:
        raise HTTPException(400, "no questions found — expected a 'question' column (and optional 'expected').")
    created = authoring.add_golden_tests(db, _get(db, product_id), items)
    return {"count": len(created), "created": [{"id": g.id, "question": g.question} for g in created]}


@router.post("/{product_id}/publish")
def publish(product_id: int, db: Session = Depends(get_db),
            user: models.User = Depends(require("product.publish"))) -> dict:
    return authoring.publish_product(db, _get(db, product_id), decided_by=user.email)


class RollbackRequest(BaseModel):
    version: str


class ShareRequest(BaseModel):
    enable: bool = True


@router.post("/{product_id}/share")
def share(product_id: int, req: ShareRequest, db: Session = Depends(get_db),
          user: models.User = Depends(require("product.publish"))) -> dict:
    """Publish → Share gate: exposes (or hides) the product to external agents via
    the Consumption API. Requires the Owner/Admin persona."""
    return authoring.share_product(db, _get(db, product_id), actor=user.email, enable=req.enable)


@router.post("/{product_id}/rollback")
def rollback(product_id: int, req: RollbackRequest, db: Session = Depends(get_db),
             user: models.User = Depends(require("product.publish"))) -> dict:
    try:
        return authoring.rollback_product(db, _get(db, product_id), req.version, actor=user.email)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/{product_id}/diff")
def diff(product_id: int, va: str, vb: str, db: Session = Depends(get_db),
         _=Depends(require("concept.read"))) -> dict:
    try:
        return authoring.diff_versions(db, _get(db, product_id), va, vb)
    except ValueError as e:
        raise HTTPException(400, str(e))
