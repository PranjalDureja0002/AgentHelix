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
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models
from ..compiler import _concepts_for, compile_product
from ..db import get_db
from ..rbac import require

router = APIRouter(prefix="/consume", tags=["consumption"])
_WORD = re.compile(r"[a-z0-9]+")


def _tok(s: str) -> set[str]:
    return set(_WORD.findall((s or "").lower()))


def _product(db: Session, slug: str | None) -> models.ContextProduct:
    p = (db.scalar(select(models.ContextProduct).where(models.ContextProduct.slug == slug)) if slug
         else db.scalar(select(models.ContextProduct).order_by(models.ContextProduct.id)))
    if p is None:
        raise HTTPException(404, "context product not found")
    return p


@router.get("/products")
def products(db: Session = Depends(get_db), _=Depends(require("consume"))) -> list[dict]:
    rows = db.scalars(select(models.ContextProduct).order_by(models.ContextProduct.id)).all()
    return [{"slug": p.slug, "name": p.name, "purpose": p.purpose, "status": p.status} for p in rows]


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
        ],
    }
