"""Build a node/edge graph from a list of OKF concepts (pure — no DB, no Neo4j).

This is what powers the Marie's-Brain-style Graph Explorer and the shipped
static viz. Nodes are concepts (colored by ``type``); edges are in-body links.
Unresolved link targets become ghost/stub nodes.
"""
from __future__ import annotations

from .links import extract_links
from .models import OKFConcept, is_reserved


def _node(c: OKFConcept) -> dict:
    return {
        "path": c.path,
        "title": c.display_title(),
        "type": c.type or "Concept",
        "description": c.description,
        "tags": c.tags,
        "status": c.get("status", "draft"),
        "sensitivity": c.get("sensitivity"),
        "verified": bool(c.get("verified", False)),
        "is_stub": False,
    }


def build_graph(concepts: list[OKFConcept]) -> dict:
    real = [c for c in concepts if not is_reserved(c.path)]
    by_path = {c.path: c for c in real}

    nodes: list[dict] = [_node(c) for c in real]
    edges: list[dict] = []
    stubs: set[str] = set()

    for c in real:
        for text, target in extract_links(c):
            resolved = target in by_path
            if not resolved and target not in stubs:
                nodes.append({
                    "path": target,
                    "title": target.rsplit("/", 1)[-1].removesuffix(".md"),
                    "type": "Stub",
                    "description": "Unwritten knowledge (broken link target).",
                    "tags": [],
                    "status": "stub",
                    "is_stub": True,
                })
                stubs.add(target)
            edges.append({
                "source": c.path,
                "target": target,
                "text": text,
                "kind": "link",
                "stub": not resolved,
            })

    return {
        "nodes": nodes,
        "edges": edges,
        "stats": {
            "concepts": len(real),
            "stubs": len(stubs),
            "edges": len(edges),
        },
    }
