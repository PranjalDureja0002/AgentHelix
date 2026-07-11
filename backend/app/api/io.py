"""OKF portability endpoints — export a bundle/product, serve viz.html, import."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models
from ..db import get_db
from ..okf import OKFConcept
from ..okf_io import bundle_zip_bytes, generate_viz_html, import_zip
from ..rbac import require
from ..services import bundle_okf_concepts, sync_bundle

router = APIRouter(tags=["portability"])


def _product_concepts(db: Session, product: models.ContextProduct) -> list[OKFConcept]:
    rows = db.scalars(select(models.Concept).where(
        models.Concept.bundle_id == product.bundle_id,
        models.Concept.path.in_(product.concept_paths or []),
        models.Concept.is_stub == False,  # noqa: E712
    )).all()
    return [OKFConcept(path=r.path, frontmatter=r.frontmatter or {}, body=r.body or "") for r in rows]


@router.get("/products/{product_id}/export")
def export_product(product_id: int, db: Session = Depends(get_db), _=Depends(require("concept.read"))):
    p = db.get(models.ContextProduct, product_id)
    if p is None:
        raise HTTPException(404, "product not found")
    data = bundle_zip_bytes(_product_concepts(db, p), p.name, datetime.now(timezone.utc).isoformat())
    return Response(content=data, media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="{p.slug}-okf.zip"'})


@router.get("/bundles/{bundle_id}/export")
def export_bundle(bundle_id: int, db: Session = Depends(get_db), _=Depends(require("concept.read"))):
    b = db.get(models.Bundle, bundle_id)
    if b is None:
        raise HTTPException(404, "bundle not found")
    data = bundle_zip_bytes(bundle_okf_concepts(db, b), b.name, datetime.now(timezone.utc).isoformat())
    return Response(content=data, media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="{b.slug}-okf.zip"'})


@router.get("/bundles/{bundle_id}/viz", response_class=HTMLResponse)
def bundle_viz(bundle_id: int, db: Session = Depends(get_db), _=Depends(require("concept.read"))):
    b = db.get(models.Bundle, bundle_id)
    if b is None:
        raise HTTPException(404, "bundle not found")
    return generate_viz_html(bundle_okf_concepts(db, b), b.name, datetime.now(timezone.utc).strftime("%Y-%m-%d"))


@router.post("/bundles/import")
async def import_bundle(
    file: UploadFile = File(...),
    name: str = Form("Imported Context Lake"),
    slug: str = Form("imported"),
    workspace_id: int | None = Form(None),
    db: Session = Depends(get_db),
    user: models.User = Depends(require("connector.run")),
) -> dict:
    data = await file.read()
    try:
        concepts = import_zip(data)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(400, f"not a valid bundle zip: {e}")
    if not concepts:
        raise HTTPException(400, "no context concepts (.md with frontmatter) found in the archive")
    ws = (db.get(models.Workspace, workspace_id) if workspace_id
          else db.scalar(select(models.Workspace).order_by(models.Workspace.id)))
    if ws is None:
        raise HTTPException(404, "workspace not found")
    res = sync_bundle(db, ws, concepts, name=name, slug=slug, actor=user.email)
    res["imported"] = True
    return res
