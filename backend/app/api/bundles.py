"""Bundle endpoints — list, index.md, validation, and the knowledge graph."""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models
from ..db import get_db
from ..okf import load_bundle, validate_bundle
from ..rbac import require
from ..services import graph_for_bundle

router = APIRouter(prefix="/bundles", tags=["bundles"])


def _bundle_dict(db: Session, b: models.Bundle) -> dict:
    concepts = db.scalar(
        select(func.count(models.Concept.id)).where(
            models.Concept.bundle_id == b.id, models.Concept.is_stub == False,  # noqa: E712
        )
    ) or 0
    return {
        "id": b.id, "workspace_id": b.workspace_id, "name": b.name, "slug": b.slug,
        "path": b.path, "okf_version": b.okf_version, "domain": b.domain, "concepts": concepts,
    }


@router.get("")
def list_bundles(
    workspace_id: int | None = None,
    db: Session = Depends(get_db),
    _=Depends(require("concept.read")),
) -> list[dict]:
    q = select(models.Bundle).order_by(models.Bundle.id)
    if workspace_id:
        q = q.where(models.Bundle.workspace_id == workspace_id)
    return [_bundle_dict(db, b) for b in db.scalars(q).all()]


def _get_bundle(db: Session, bundle_id: int) -> models.Bundle:
    b = db.get(models.Bundle, bundle_id)
    if b is None:
        raise HTTPException(404, "bundle not found")
    return b


@router.get("/{bundle_id}")
def get_bundle(bundle_id: int, db: Session = Depends(get_db), _=Depends(require("concept.read"))) -> dict:
    return _bundle_dict(db, _get_bundle(db, bundle_id))


@router.get("/{bundle_id}/index", response_class=PlainTextResponse)
def bundle_index(bundle_id: int, db: Session = Depends(get_db), _=Depends(require("concept.read"))) -> str:
    b = _get_bundle(db, bundle_id)
    idx = Path(b.path) / "index.md"
    if not idx.exists():
        raise HTTPException(404, "index.md not found on disk")
    return idx.read_text(encoding="utf-8")


@router.get("/{bundle_id}/log", response_class=PlainTextResponse)
def bundle_log(bundle_id: int, db: Session = Depends(get_db), _=Depends(require("concept.read"))) -> str:
    b = _get_bundle(db, bundle_id)
    p = Path(b.path) / "log.md"
    return p.read_text(encoding="utf-8") if p.exists() else "# Change Log\n\n(no entries yet)\n"


@router.get("/{bundle_id}/validate")
def bundle_validate(bundle_id: int, db: Session = Depends(get_db), _=Depends(require("concept.read"))) -> dict:
    b = _get_bundle(db, bundle_id)
    return validate_bundle(load_bundle(b.path))


@router.get("/{bundle_id}/graph")
def bundle_graph(bundle_id: int, db: Session = Depends(get_db), _=Depends(require("concept.read"))) -> dict:
    return graph_for_bundle(db, _get_bundle(db, bundle_id))
