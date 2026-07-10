"""Consumption API — the governed front door for EXTERNAL agents.

The platform does not run the agent; it serves the OKF Context Lake so any
consumer (a copilot on another host, an MCP client) can retrieve governed
context and cite it. Read-only.
"""
from __future__ import annotations

import re
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import datasource as ds_svc
from .. import models
from ..compiler import _concepts_for, compile_product
from ..db import get_db
from ..rbac import require
from ..talk import answer_question

router = APIRouter(prefix="/consume", tags=["consumption"])
_WORD = re.compile(r"[a-z0-9]+")


def _engine_for_bundle(db: Session, bundle_id: int):
    """Resolve the live engine of the source the bundle was compiled from, so the
    governed query runs against the RIGHT database (Neon or local), not a default.
    Skips CDC states whose data source has since been deleted; prefers the newest."""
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


def _tok(s: str) -> set[str]:
    return set(_WORD.findall((s or "").lower()))


def _product(db: Session, slug: str | None) -> models.ContextProduct:
    # Only SHARED products are reachable through the consumption gateway — an
    # unpublished / unshared lake is invisible to external agents.
    q = select(models.ContextProduct).where(models.ContextProduct.shared == True)  # noqa: E712
    if slug:
        q = q.where(models.ContextProduct.slug == slug)
    prods = db.scalars(q.order_by(models.ContextProduct.id.desc())).all()
    if not prods:
        raise HTTPException(404, "context product not found or not shared")
    # if several products share a slug (duplicate bundles), prefer the one whose
    # bundle has a live source (CDC-linked); else the newest
    for p in prods:
        if db.scalar(select(models.CdcState).where(models.CdcState.bundle_id == p.bundle_id)):
            return p
    return prods[0]


@router.get("/products")
def products(db: Session = Depends(get_db), _=Depends(require("consume"))) -> list[dict]:
    from sqlalchemy import func

    rows = db.scalars(select(models.ContextProduct).where(
        models.ContextProduct.shared == True).order_by(models.ContextProduct.id)).all()  # noqa: E712
    out = []
    for p in rows:
        q = select(func.count(models.Concept.id)).where(
            models.Concept.bundle_id == p.bundle_id, models.Concept.is_stub == False)  # noqa: E712
        if p.concept_paths:  # curated subset — count only concepts actually in scope
            q = q.where(models.Concept.path.in_(p.concept_paths))
        n = db.scalar(q) or 0
        out.append({"slug": p.slug, "name": p.name, "purpose": p.purpose, "status": p.status, "concepts": n})
    return out


@router.get("/products/{slug}/pack")
def pack(slug: str, db: Session = Depends(get_db), _=Depends(require("consume"))) -> dict:
    p = _product(db, slug)
    c = compile_product(db, p)
    return {
        "product": p.name, "slug": p.slug, "token_estimate": c["token_estimate"],
        "briefing": c["briefing_text"], "metrics": c["metrics"], "glossary": c["glossary"],
        "rules": c["rules"], "anti_patterns": c["anti_patterns"], "tables": c["tables"],
    }


@router.get("/products/{slug}/index", response_class=PlainTextResponse)
def index(slug: str, db: Session = Depends(get_db), _=Depends(require("consume"))) -> str:
    p = _product(db, slug)
    b = db.get(models.Bundle, p.bundle_id)
    ip = Path(b.path) / "index.md"
    return ip.read_text(encoding="utf-8") if ip.exists() else ""


@router.get("/search")
def search(q: str = Query(...), product: str | None = None, k: int = 6,
           db: Session = Depends(get_db), _=Depends(require("consume"))) -> dict:
    p = _product(db, product)
    qt = _tok(q)
    scored: list[tuple[int, models.Concept]] = []
    for c in _concepts_for(db, p):
        toks = _tok(f"{c.title} {c.description} {' '.join(c.tags or [])} {c.body}")
        s = len(qt & toks)
        if c.title and (qt & _tok(c.title)):
            s += 3
        if c.type == "Metric" and s > 0:
            s += 1
        if s > 0:
            scored.append((s, c))
    scored.sort(key=lambda x: -x[0])
    results = [{
        "path": c.path, "title": c.title, "type": c.type, "score": s,
        "snippet": (c.description or (c.body or "")[:160]).strip(),
        "citation": f"{p.slug}:{c.path}",
    } for s, c in scored[:k]]
    return {"product": p.slug, "query": q, "results": results}


@router.get("/concept")
def concept(path: str = Query(...), product: str | None = None,
            db: Session = Depends(get_db), _=Depends(require("consume"))) -> dict:
    p = _product(db, product)
    c = db.scalar(select(models.Concept).where(models.Concept.bundle_id == p.bundle_id, models.Concept.path == path))
    if c is None:
        raise HTTPException(404, "concept not found")
    return {"path": c.path, "type": c.type, "title": c.title, "description": c.description,
            "frontmatter": c.frontmatter, "body": c.body, "citation": f"{p.slug}:{c.path}"}


class DataReq(BaseModel):
    question: str
    product: str | None = None


@router.post("/data")
def data(body: DataReq, db: Session = Depends(get_db),
         user: models.User = Depends(require("consume"))) -> dict:
    """Governed data gateway — the platform generates SQL from the OKF context,
    passes the Anti-Pattern Shield, runs it read-only against the source, and
    returns rows + citations. This is how an EXTERNAL copilot gets *live* data
    without a copy, and why its answers change after CDC re-derives."""
    p = _product(db, body.product)
    eng = _engine_for_bundle(db, p.bundle_id)
    res = answer_question(db, body.question, p, user, engine=eng, gate_unapproved=False)
    return {
        "question": body.question, "product": p.slug, "answer": res.get("answer"),
        "sql": res.get("sql"), "columns": res.get("columns"), "rows": res.get("rows"),
        "source": res.get("source"), "confidence": res.get("confidence"),
        "outcome": res.get("outcome"), "citations": res.get("retrieved") or [],
        "ledger_id": res.get("ledger_id"),
    }


@router.get("/mcp")
def mcp_manifest() -> dict:
    """MCP-style tool manifest describing how an agent consumes the Context Lake."""
    return {
        "name": "cortex-okf",
        "version": "0.1",
        "description": "OKF Context Lake — governed enterprise knowledge for AI agents.",
        "tools": [
            {"name": "list_products", "description": "List available Context Products.", "http": "GET /consume/products"},
            {"name": "get_index", "description": "Progressive-disclosure index.md of a product.", "http": "GET /consume/products/{slug}/index"},
            {"name": "get_pack", "description": "Compiled briefing pack (metrics, glossary, rules, anti-patterns).", "http": "GET /consume/products/{slug}/pack"},
            {"name": "search_context", "description": "Search concepts; returns paths, snippets and citations.", "http": "GET /consume/search?q=&product="},
            {"name": "get_concept", "description": "Fetch one concept's full OKF content.", "http": "GET /consume/concept?path=&product="},
            {"name": "query_data", "description": "Ask a data question; the platform generates governed SQL, shields it, runs it read-only, and returns rows + citations.", "http": "POST /consume/data {question, product}"},
        ],
    }
