"""Workspace endpoints."""
from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models
from ..db import get_db
from ..rbac import require

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


def _ws_dict(db: Session, ws: models.Workspace) -> dict:
    bundle_ids = [b.id for b in db.scalars(
        select(models.Bundle).where(models.Bundle.workspace_id == ws.id)).all()]
    concepts = 0
    if bundle_ids:
        concepts = db.scalar(
            select(func.count(models.Concept.id)).where(
                models.Concept.bundle_id.in_(bundle_ids),
                models.Concept.is_stub == False,  # noqa: E712
            )
        ) or 0
    return {
        "id": ws.id,
        "name": ws.name,
        "slug": ws.slug,
        "description": ws.description,
        "bundles": len(bundle_ids),
        "concepts": concepts,
    }


@router.get("")
def list_workspaces(
    db: Session = Depends(get_db),
    _=Depends(require("workspace.read")),
) -> list[dict]:
    return [_ws_dict(db, w) for w in db.scalars(select(models.Workspace).order_by(models.Workspace.id)).all()]


@router.get("/{workspace_id}")
def get_workspace(
    workspace_id: int,
    db: Session = Depends(get_db),
    _=Depends(require("workspace.read")),
) -> dict:
    ws = db.get(models.Workspace, workspace_id)
    if ws is None:
        raise HTTPException(404, "workspace not found")
    return _ws_dict(db, ws)


class WorkspaceCreate(BaseModel):
    name: str
    description: str | None = None


def _slugify(db: Session, name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "project"
    slug, i = base, 2
    while db.scalar(select(models.Workspace).where(models.Workspace.slug == slug)):
        slug, i = f"{base}-{i}", i + 1
    return slug


@router.post("")
def create_workspace(
    body: WorkspaceCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require("connector.run")),
) -> dict:
    ws = models.Workspace(name=body.name, slug=_slugify(db, body.name), description=body.description)
    db.add(ws)
    db.add(models.AuditLog(actor=user.email, action="workspace.create", subject=ws.name))
    db.commit()
    db.refresh(ws)
    return _ws_dict(db, ws)
