"""Connector endpoints — connect a source and draft an OKF bundle."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models
from ..connectors import build_bundle_concepts
from ..db import get_db, get_source_engine
from ..rbac import require
from ..services import sync_bundle

router = APIRouter(tags=["connectors"])


class IntrospectRequest(BaseModel):
    workspace_id: int | None = None
    bundle_name: str = "HR & Finance Knowledge Base"
    bundle_slug: str = "hr-finance-kb"


@router.post("/connectors/introspect")
def introspect(
    req: IntrospectRequest,
    db: Session = Depends(get_db),
    user: models.User = Depends(require("connector.run")),
) -> dict:
    """Introspect the SOURCE database → draft OKF concepts → materialize + index."""
    ws = (
        db.get(models.Workspace, req.workspace_id)
        if req.workspace_id
        else db.scalar(select(models.Workspace).order_by(models.Workspace.id))
    )
    if ws is None:
        raise HTTPException(404, "workspace not found")

    engine = get_source_engine()
    concepts = build_bundle_concepts(engine, owner=user.email)

    result = sync_bundle(
        db, ws, concepts,
        name=req.bundle_name, slug=req.bundle_slug, actor=user.email,
    )

    # record/refresh the connector row
    conn = db.scalar(
        select(models.Connector).where(
            models.Connector.workspace_id == ws.id, models.Connector.kind == "sql"
        )
    )
    if conn is None:
        conn = models.Connector(workspace_id=ws.id, kind="sql", name="Source SQL (HR & Finance)")
        db.add(conn)
    conn.dsn = str(engine.url)
    conn.last_run_at = datetime.now(timezone.utc)
    db.commit()

    # ensure the default Context Product (HR Workforce 360) exists for this bundle
    from ..authoring import ensure_hr_workforce_360

    bundle = db.get(models.Bundle, result["bundle_id"])
    product = ensure_hr_workforce_360(db, bundle)

    result["workspace_id"] = ws.id
    result["product_id"] = product.id
    return result


@router.get("/connectors")
def list_connectors(
    db: Session = Depends(get_db),
    _=Depends(require("workspace.read")),
) -> list[dict]:
    rows = db.scalars(select(models.Connector).order_by(models.Connector.id)).all()
    return [
        {
            "id": c.id, "workspace_id": c.workspace_id, "kind": c.kind, "name": c.name,
            "dsn": c.dsn, "last_run_at": c.last_run_at.isoformat() if c.last_run_at else None,
        }
        for c in rows
    ]


@router.post("/source/seed")
def seed_source(_: models.User = Depends(require("admin"))) -> dict:
    """Dev convenience: (re)seed the HR + Finance SOURCE database."""
    from ..seed import seed_all

    return seed_all()


class DocumentsRequest(BaseModel):
    workspace_id: int | None = None
    path: str | None = None


@router.post("/connectors/documents")
def ingest_documents(
    req: DocumentsRequest,
    db: Session = Depends(get_db),
    user: models.User = Depends(require("connector.run")),
) -> dict:
    """Ingest a directory of PDFs/spreadsheets/notes as OKF Document concepts.
    With no path, generates + ingests the bundled sample documents."""
    from ..connectors.documents import ingest_directory
    from ..seed.sample_docs import generate_sample_docs
    from ..services import bundle_okf_concepts, sync_bundle

    ws = (db.get(models.Workspace, req.workspace_id) if req.workspace_id
          else db.scalar(select(models.Workspace).order_by(models.Workspace.id)))
    if ws is None:
        raise HTTPException(404, "workspace not found")
    bundle = db.scalar(select(models.Bundle).where(models.Bundle.workspace_id == ws.id))
    if bundle is None:
        raise HTTPException(400, "connect a SQL source first (POST /connectors/introspect)")

    path = req.path or generate_sample_docs()["path"]
    docs = ingest_directory(path, owner=user.email)
    if not docs:
        raise HTTPException(400, f"no supported documents (.pdf/.xlsx/.csv/.txt/.md) found in {path}")

    by_path = {c.path: c for c in bundle_okf_concepts(db, bundle)}
    for c in docs:
        by_path[c.path] = c
    res = sync_bundle(db, ws, list(by_path.values()), name=bundle.name, slug=bundle.slug, actor=user.email)
    res["documents_added"] = len(docs)
    res["path"] = path
    res["files"] = [c.path for c in docs]
    return res
