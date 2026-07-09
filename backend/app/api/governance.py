"""Governance endpoints — change requests, approvals, audit log."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import authoring, models
from ..db import get_db
from ..rbac import require

router = APIRouter(tags=["governance"])


class ResolveRequest(BaseModel):
    decision: str  # accept | reject
    note: str | None = None


def _cr_dict(c: models.ChangeRequest) -> dict:
    return {
        "id": c.id, "title": c.title, "kind": c.kind, "status": c.status,
        "submitted_by": c.submitted_by, "resolved_by": c.resolved_by,
        "product_id": c.product_id, "concept_path": c.concept_path, "ledger_id": c.ledger_id,
        "payload": c.payload, "note": c.note,
        "created_at": c.created_at.isoformat() if c.created_at else None,
    }


@router.get("/change-requests")
def list_change_requests(
    status: str | None = None,
    db: Session = Depends(get_db),
    _=Depends(require("changerequest.resolve")),
) -> list[dict]:
    q = select(models.ChangeRequest).order_by(models.ChangeRequest.id.desc())
    if status:
        q = q.where(models.ChangeRequest.status == status)
    return [_cr_dict(c) for c in db.scalars(q).all()]


@router.post("/change-requests/{cr_id}/resolve")
def resolve_change_request(
    cr_id: int, req: ResolveRequest,
    db: Session = Depends(get_db),
    user: models.User = Depends(require("changerequest.resolve")),
) -> dict:
    if req.decision not in ("accept", "reject"):
        raise HTTPException(400, "decision must be 'accept' or 'reject'")
    try:
        cr = authoring.resolve_change_request(db, cr_id, req.decision, resolver=user.email, note=req.note)
    except ValueError as e:
        raise HTTPException(404, str(e))
    return _cr_dict(cr)


@router.get("/approvals")
def approvals(db: Session = Depends(get_db), _=Depends(require("ledger.read"))) -> list[dict]:
    rows = db.scalars(select(models.Approval).order_by(models.Approval.id.desc()).limit(100)).all()
    return [
        {"id": a.id, "subject_type": a.subject_type, "subject_id": a.subject_id,
         "action": a.action, "decision": a.decision, "decided_by": a.decided_by,
         "created_at": a.created_at.isoformat() if a.created_at else None}
        for a in rows
    ]


@router.get("/audit")
def audit(limit: int = 100, db: Session = Depends(get_db), _=Depends(require("ledger.read"))) -> list[dict]:
    rows = db.scalars(select(models.AuditLog).order_by(models.AuditLog.id.desc()).limit(limit)).all()
    return [
        {"id": a.id, "actor": a.actor, "action": a.action, "subject": a.subject,
         "detail": a.detail, "created_at": a.created_at.isoformat() if a.created_at else None}
        for a in rows
    ]


class SubmitRequest(BaseModel):
    title: str
    kind: str = "edit"
    concept_path: str | None = None
    product_id: int | None = None
    workspace_id: int | None = None
    patch: dict | None = None


@router.post("/change-requests")
def submit_change_request(
    req: SubmitRequest,
    db: Session = Depends(get_db),
    user: models.User = Depends(require("changerequest.submit")),
) -> dict:
    ws_id = req.workspace_id or user.workspace_id or 1
    payload = {"patch": req.patch} if req.patch else {}
    cr = authoring.submit_change_request(
        db, workspace_id=ws_id, title=req.title, kind=req.kind, payload=payload,
        submitted_by=user.email, product_id=req.product_id, concept_path=req.concept_path)
    return _cr_dict(cr)
