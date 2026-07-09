"""LLM-driven OKF authoring — turn a raw schema into governed business meaning.

Structural facts (tables, columns, FKs, the graph) stay deterministic (correct,
no hallucination). The LLM authors the *business* layer: rich table descriptions
plus Metric / Glossary / Business-Rule / Anti-Pattern concepts. Everything lands
draft/unverified for human-in-the-loop review.
"""
from __future__ import annotations

import re

from sqlalchemy import inspect
from sqlalchemy.engine import Engine

from .. import llm
from ..okf import OKFConcept, make_concept
from .sql import _slug


def guess_domain(engine: Engine) -> str:
    names = inspect(engine).get_table_names()
    if not names:
        return "Enterprise"
    hr = sum(1 for n in names if n.startswith("hr_") or "employee" in n or "leave" in n)
    fin = sum(1 for n in names if n.startswith("fin_") or "invoice" in n or "gl_" in n or "ledger" in n)
    if hr >= len(names) * 0.4:
        return "HR"
    if fin >= len(names) * 0.4:
        return "Finance"
    return "Enterprise"


def schema_summary(engine: Engine) -> str:
    insp = inspect(engine)
    lines: list[str] = []
    for t in insp.get_table_names():
        cols = insp.get_columns(t)
        colstr = ", ".join(f"{c['name']} {str(c['type'])}" for c in cols[:24])
        try:
            fks = insp.get_foreign_keys(t)
        except Exception:
            fks = []
        fkstr = ""
        if fks:
            fkstr = " | FKs: " + ", ".join(
                f"{','.join(fk.get('constrained_columns', []))}->{fk.get('referred_table')}" for fk in fks)
        lines.append(f"- {t}({colstr}){fkstr}")
    return "\n".join(lines)


def enrich_descriptions(summary: str, domain: str) -> dict:
    """One LLM call → a business-meaning sentence per table."""
    system = ("You are a senior enterprise data architect. Given a database schema, write a one-sentence "
              "business description of each table's meaning. Respond as strict JSON: "
              '{"tables": {"<table_name>": "<one sentence>"}}. No extra prose.')
    js = llm.chat_json(system, f"Domain: {domain}\nSchema:\n{summary}", max_tokens=2500)
    tables = (js or {}).get("tables", {})
    return {k: v for k, v in tables.items() if isinstance(v, str)}


def _link_sources(body: str, sql: str | None, table_names: set[str], path_for: dict[str, str]) -> str:
    text = f"{body}\n{sql or ''}".lower()
    hits = sorted({t for t in table_names if re.search(rf"\b{re.escape(t)}\b", text)})
    if hits:
        body += "\n\n## Sources\n" + "\n".join(f"- [{t}](/{path_for[t]})" for t in hits[:6])
    return body


def generate_business_concepts(engine: Engine, summary: str, domain: str, owner: str | None) -> list[OKFConcept]:
    """One LLM call → governed Metric / Glossary / Business-Rule / Anti-Pattern concepts."""
    table_names = set(inspect(engine).get_table_names())
    path_for = {t: f"tables/{t}.md" for t in table_names}
    system = (
        "You are an enterprise semantic-layer designer. From the schema, propose GOVERNED business knowledge. "
        "Respond as strict JSON with keys: metrics, glossary, rules, anti_patterns.\n"
        "- metrics: 6-9 items of {title, description, sql, tags, sensitivity}. sql MUST be a correct read-only "
        "SELECT using ONLY the given tables/columns (no bind params). sensitivity in "
        "{public,internal,confidential,pii}.\n"
        "- glossary: 4-6 items of {title, description}.\n"
        "- rules: 3-4 items of {title, description} (governance/business rules).\n"
        "- anti_patterns: 2-3 items of {title, description} (known-wrong queries or misleading fields).\n"
        "Titles are short. Be specific to the schema.")
    js = llm.chat_json(system, f"Domain: {domain}\nSchema:\n{summary}", max_tokens=3500)
    if not js:
        return []

    out: list[OKFConcept] = []

    def add(kind: str, folder: str, item: dict, extra_tags: list[str], sql: str | None = None):
        title = (item.get("title") or kind).strip()
        desc = (item.get("description") or "").strip()
        body = f"# {title}\n\n{desc}\n"
        if sql:
            body += f"\n```sql\n{sql.strip()}\n```\n"
        body = _link_sources(body, sql, table_names, path_for)
        out.append(make_concept(
            f"{folder}/{_slug(title)}.md", kind, title=title, description=desc,
            tags=list({*extra_tags, domain.lower()}), body=body, owner=owner, domain=domain,
            sensitivity=item.get("sensitivity", "internal"), status="draft", verified=False, version="0.1.0"))

    for m in (js.get("metrics") or [])[:10]:
        add("Metric", "metrics", m, ["metric", *(m.get("tags") or [])], sql=m.get("sql"))
    for g in (js.get("glossary") or [])[:8]:
        add("Glossary Term", "glossary", g, ["glossary", "definition"])
    for r in (js.get("rules") or [])[:6]:
        add("Business Rule", "rules", r, ["rule", "governance"])
    for a in (js.get("anti_patterns") or [])[:4]:
        add("Anti-Pattern", "anti-patterns", a, ["anti-pattern", "negative-knowledge"])
    return out
