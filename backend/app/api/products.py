"""Context Product endpoints — compile, golden tests, and the publish gate."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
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
        "versions": [
            {"version": v.version, "status": v.status, "approved_by": v.approved_by,
             "export_path": v.export_path,
             "created_at": v.created_at.isoformat() if v.created_at else None}
            for v in versions
        ],
        "golden_tests": [
            {"id": g.id, "question": g.question, "expected": g.expected, "last_result": g.last_result}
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


@router.post("/{product_id}/publish")
def publish(product_id: int, db: Session = Depends(get_db),
            user: models.User = Depends(require("product.publish"))) -> dict:
    return authoring.publish_product(db, _get(db, product_id), decided_by=user.email)


class RollbackRequest(BaseModel):
    version: str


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
