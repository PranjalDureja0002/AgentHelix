"""Concept endpoints — read, author (create/edit/delete), and human-verify."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import authoring, models
from ..db import get_db
from ..okf import to_markdown
from ..okf.models import OKFConcept
from ..rbac import get_current_user, require
from ..services import concept_to_dict

router = APIRouter(tags=["concepts"])


class ConceptCreate(BaseModel):
    path: str
    type: str = "Concept"
    title: str | None = None
    description: str | None = None
    tags: list[str] | None = None
    body: str = ""
    domain: str | None = None
    sensitivity: str = "internal"


class ConceptEdit(BaseModel):
    title: str | None = None
    description: str | None = None
    tags: list[str] | None = None
    body: str | None = None
    sensitivity: str | None = None
    status: str | None = None


# ------------------------------ reads ------------------------------ #
@router.get("/bundles/{bundle_id}/concepts")
def list_concepts(
    bundle_id: int,
    type: str | None = None,
    include_stubs: bool = False,
    db: Session = Depends(get_db),
    _=Depends(require("concept.read")),
) -> list[dict]:
    q = select(models.Concept).where(models.Concept.bundle_id == bundle_id)
    if not include_stubs:
        q = q.where(models.Concept.is_stub == False)  # noqa: E712
    if type:
        q = q.where(models.Concept.type == type)
    rows = db.scalars(q.order_by(models.Concept.type, models.Concept.path)).all()
    return [concept_to_dict(c, include_body=False) for c in rows]


def _links_for(db: Session, concept: models.Concept) -> dict:
    out = db.scalars(select(models.ConceptLink).where(models.ConceptLink.src_concept_id == concept.id)).all()
    inc = db.scalars(select(models.ConceptLink).where(models.ConceptLink.dst_concept_id == concept.id)).all()

    def _stub(cid: int | None) -> bool:
        c = db.get(models.Concept, cid) if cid else None
        return bool(c and c.is_stub) or cid is None

    def _path(cid: int | None) -> str | None:
        c = db.get(models.Concept, cid) if cid else None
        return c.path if c else None

    return {
        "outbound": [{"target": l.dst_path, "text": l.link_text, "stub": _stub(l.dst_concept_id)} for l in out],
        "inbound": [{"source": _path(l.src_concept_id), "text": l.link_text} for l in inc],
    }


@router.get("/concepts/{concept_id}")
def get_concept(concept_id: int, db: Session = Depends(get_db), _=Depends(require("concept.read"))) -> dict:
    c = db.get(models.Concept, concept_id)
    if c is None:
        raise HTTPException(404, "concept not found")
    d = concept_to_dict(c, include_body=True)
    d["links"] = _links_for(db, c)
    return d


@router.get("/concepts/{concept_id}/raw", response_class=PlainTextResponse)
def get_concept_raw(concept_id: int, db: Session = Depends(get_db), _=Depends(require("concept.read"))) -> str:
    c = db.get(models.Concept, concept_id)
    if c is None:
        raise HTTPException(404, "concept not found")
    return to_markdown(OKFConcept(path=c.path, frontmatter=c.frontmatter or {}, body=c.body or ""))


# ------------------------------ authoring ------------------------------ #
@router.post("/bundles/{bundle_id}/concepts")
def create_concept(
    bundle_id: int,
    payload: ConceptCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require("concept.write")),
) -> dict:
    try:
        c = authoring.create_concept(db, bundle_id, payload.model_dump(), actor=user.email)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return concept_to_dict(c, include_body=True)


@router.patch("/concepts/{concept_id}")
def edit_concept(
    concept_id: int,
    payload: ConceptEdit,
    db: Session = Depends(get_db),
    user: models.User = Depends(require("concept.write")),
) -> dict:
    patch = {k: v for k, v in payload.model_dump().items() if v is not None}
    try:
        c = authoring.edit_concept(db, concept_id, patch, actor=user.email)
    except ValueError as e:
        raise HTTPException(404, str(e))
    return concept_to_dict(c, include_body=True)


@router.post("/concepts/{concept_id}/verify")
def verify_concept(
    concept_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(require("concept.verify")),
) -> dict:
    try:
        c = authoring.verify_concept(db, concept_id, decided_by=user.email)
    except ValueError as e:
        raise HTTPException(404, str(e))
    return concept_to_dict(c, include_body=True)


@router.delete("/concepts/{concept_id}")
def delete_concept(
    concept_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(require("concept.write")),
) -> dict:
    try:
        authoring.delete_concept(db, concept_id, actor=user.email)
    except ValueError as e:
        raise HTTPException(404, str(e))
    return {"deleted": True}
