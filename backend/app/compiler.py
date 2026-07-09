"""The Context Compiler — turn a Context Product into a compact briefing pack.

Instead of dumping the whole database/schema into the model (hundreds of
thousands of tokens), we compile a small, pre-approved pack: the approved metric
definitions (with their SQL), glossary, business rules, anti-patterns, and the
source tables in scope. This is the token-economy + governance win from the PDD.
"""
from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models

_SQL_RE = re.compile(r"```sql\s+(.*?)```", re.DOTALL | re.IGNORECASE)


def extract_sql(body: str | None) -> str | None:
    m = _SQL_RE.search(body or "")
    return m.group(1).strip() if m else None


def _concepts_for(db: Session, product: models.ContextProduct) -> list[models.Concept]:
    paths = product.concept_paths or []
    q = select(models.Concept).where(
        models.Concept.bundle_id == product.bundle_id,
        models.Concept.is_stub == False,  # noqa: E712
    )
    if paths:
        q = q.where(models.Concept.path.in_(paths))
    return list(db.scalars(q).all())


def compile_product(db: Session, product: models.ContextProduct) -> dict:
    concepts = _concepts_for(db, product)
    metrics, glossary, rules, antipatterns, tables, entities = [], [], [], [], [], []
    for c in concepts:
        item = {
            "path": c.path, "title": c.title, "type": c.type,
            "description": c.description, "tags": c.tags or [],
            "status": c.status, "sensitivity": c.sensitivity,
        }
        if c.type == "Metric":
            item["sql"] = extract_sql(c.body)
            metrics.append(item)
        elif c.type == "Glossary Term":
            glossary.append(item)
        elif c.type == "Business Rule":
            rules.append(item)
        elif c.type == "Anti-Pattern":
            antipatterns.append(item)
        elif c.type in ("Source Table", "Source View"):
            tables.append(item)
        elif c.type == "Entity":
            entities.append(item)

    lines = [f"# Context Product: {product.name}", product.purpose or "", "", "## Approved metrics"]
    for m in metrics:
        lines.append(f"- {m['title']} [status={m['status']}, sensitivity={m['sensitivity']}]: {m['description']}")
        if m.get("sql"):
            lines.append("  ```sql\n  " + m["sql"].replace("\n", "\n  ") + "\n  ```")
    lines.append("\n## Glossary")
    lines += [f"- {g['title']}: {g['description']}" for g in glossary]
    lines.append("\n## Business rules")
    lines += [f"- {r['title']}: {r['description']}" for r in rules]
    lines.append("\n## Anti-patterns (MUST NOT do)")
    lines += [f"- {a['title']}: {a['description']}" for a in antipatterns]
    lines.append("\n## Source tables in scope")
    lines += [f"- {t['title']} (`{t['path']}`)" for t in tables]
    briefing = "\n".join(lines)

    return {
        "product_id": product.id,
        "name": product.name,
        "metrics": metrics,
        "glossary": glossary,
        "rules": rules,
        "anti_patterns": antipatterns,
        "tables": tables,
        "entities": entities,
        "briefing_text": briefing,
        "token_estimate": len(briefing) // 4,
        "concept_paths": [c.path for c in concepts],
    }
