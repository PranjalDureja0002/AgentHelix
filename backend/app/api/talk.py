"""Talk-to-Data endpoints — governed question answering, the ledger, feedback."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import authoring, models
from ..config import get_settings
from ..db import get_db
from ..llm import gemini_available
from ..rbac import require
from ..talk import answer_question

router = APIRouter(tags=["talk-to-data"])


class TalkRequest(BaseModel):
    product_id: int
    question: str


class FeedbackRequest(BaseModel):
    ledger_id: int
    title: str
    note: str | None = None


def _ledger_dict(r: models.DecisionLedger) -> dict:
    return {
        "id": r.id, "product_id": r.product_id, "consumer": r.consumer,
        "question": r.question, "answer": r.answer, "generated_sql": r.generated_sql,
        "retrieved": r.retrieved or [], "evidence": r.evidence or [],
        "confidence": r.confidence, "blocked_by_shield": r.blocked_by_shield,
        "outcome": r.outcome, "created_at": r.created_at.isoformat() if r.created_at else None,
    }


def _product_info(db: Session, product_ids: set[int]) -> dict[int, dict]:
    """Map each product_id → its Context Lake name and the data sources feeding it
    (structured DB sources + document stores), for the activity-log columns."""
    ids = {i for i in product_ids if i}
    if not ids:
        return {}
    products = {p.id: p for p in db.scalars(
        select(models.ContextProduct).where(models.ContextProduct.id.in_(ids))).all()}
    bundle_ids = {p.bundle_id for p in products.values()}
    bundles = ({b.id: b for b in db.scalars(
        select(models.Bundle).where(models.Bundle.id.in_(bundle_ids))).all()} if bundle_ids else {})
    datasources = list(db.scalars(select(models.DataSource)).all())
    ds_by_id = {d.id: d for d in datasources}
    cdc_by_bundle: dict[int, list] = {}
    for st in db.scalars(select(models.CdcState)).all():
        if st.bundle_id is not None:
            cdc_by_bundle.setdefault(st.bundle_id, []).append(st)
    info: dict[int, dict] = {}
    for pid, p in products.items():
        b = bundles.get(p.bundle_id)
        srcs: list[str] = []
        seen: set[int] = set()
        feed_ws: set[int] = {b.workspace_id} if (b and b.workspace_id) else set()
        if b is not None:
            for st in cdc_by_bundle.get(b.id, []):
                ds = ds_by_id.get(st.datasource_id)
                if ds and ds.id not in seen:
                    seen.add(ds.id)
                    if ds.workspace_id:
                        feed_ws.add(ds.workspace_id)
                    srcs.append(ds.name)
            docs = db.scalar(select(func.count(models.Concept.id)).where(
                models.Concept.bundle_id == b.id, models.Concept.type == "Document")) or 0
            if docs:
                files = [d for d in datasources
                         if d.kind == "files" and d.workspace_id in feed_ws and d.id not in seen]
                for d in files:
                    seen.add(d.id)
                    srcs.append(d.name)
                if not files:
                    srcs.append("Document store")
        info[pid] = {"lake": (b.name if b else (p.name if p else None)), "sources": srcs}
    return info


@router.get("/talk/config")
def talk_config() -> dict:
    from ..llm import available, provider_name

    s = get_settings()
    prov = provider_name()
    return {"available": available(), "gemini_available": available(), "provider": prov,
            "model": s.openai_model if prov == "openai" else s.gemini_model}


@router.post("/talk")
def talk(req: TalkRequest, db: Session = Depends(get_db),
         user: models.User = Depends(require("consume"))) -> dict:
    p = db.get(models.ContextProduct, req.product_id)
    if p is None:
        raise HTTPException(404, "product not found")
    return answer_question(db, req.question, p, user)


@router.get("/ledger")
def ledger(product_id: int | None = None, limit: int = 50,
           db: Session = Depends(get_db), _=Depends(require("ledger.read"))) -> list[dict]:
    q = select(models.DecisionLedger).order_by(models.DecisionLedger.id.desc())
    if product_id:
        q = q.where(models.DecisionLedger.product_id == product_id)
    rows = db.scalars(q.limit(limit)).all()
    info = _product_info(db, {r.product_id for r in rows})
    out = []
    for r in rows:
        d = _ledger_dict(r)
        d.update(info.get(r.product_id) or {"lake": None, "sources": []})
        out.append(d)
    return out


@router.get("/ledger/{ledger_id}")
def ledger_one(ledger_id: int, db: Session = Depends(get_db), _=Depends(require("ledger.read"))) -> dict:
    r = db.get(models.DecisionLedger, ledger_id)
    if r is None:
        raise HTTPException(404, "ledger entry not found")
    return _ledger_dict(r)


@router.post("/feedback")
def feedback(req: FeedbackRequest, db: Session = Depends(get_db),
             user: models.User = Depends(require("changerequest.submit"))) -> dict:
    led = db.get(models.DecisionLedger, req.ledger_id)
    if led is None:
        raise HTTPException(404, "ledger entry not found")
    cr = authoring.submit_change_request(
        db, workspace_id=led.workspace_id or 1, title=req.title, kind="feedback",
        payload={"note": req.note, "question": led.question, "answer": led.answer},
        submitted_by=user.email, product_id=led.product_id, ledger_id=led.id)
    return {"change_request_id": cr.id, "status": cr.status}
