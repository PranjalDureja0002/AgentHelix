"""Document connector — turn a directory of PDFs / spreadsheets / notes into
entity-aware OKF Document concepts linked into the knowledge graph.

Text is extracted per file type, then linked to graph entities/tables by keyword
so an unstructured file becomes queryable, connected knowledge (not a dead PDF).
All land as draft/unverified for human-in-the-loop review.
"""
from __future__ import annotations

import re
from pathlib import Path

from .. import llm
from ..okf import OKFConcept, make_concept

# keyword -> concept path it should link to (creates a graph edge)
_ENTITY_LINKS = {
    "employee": "/tables/hr_dim_employee.md",
    "department": "/tables/hr_dim_department.md",
    "salary": "/tables/hr_fact_compensation.md",
    "compensation": "/tables/hr_fact_compensation.md",
    "leave": "/tables/hr_fact_leave.md",
    "headcount": "/metrics/active_headcount.md",
    "relocation": "/glossary/active_employee.md",
    "grade": "/entities/employee.md",
}


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def _extract_text(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in (".txt", ".md"):
        return path.read_text(encoding="utf-8", errors="ignore")
    if ext == ".csv":
        return "\n".join(path.read_text(encoding="utf-8", errors="ignore").splitlines()[:40])
    if ext == ".xlsx":
        try:
            from openpyxl import load_workbook

            wb = load_workbook(path, read_only=True, data_only=True)
            out = []
            for ws in wb.worksheets:
                out.append(f"[sheet: {ws.title}]")
                for i, row in enumerate(ws.iter_rows(values_only=True)):
                    if i > 20:
                        break
                    out.append(" | ".join("" if c is None else str(c) for c in row))
            return "\n".join(out)
        except Exception:
            return ""
    if ext == ".pdf":
        try:
            from pypdf import PdfReader

            reader = PdfReader(str(path))
            return "\n".join((pg.extract_text() or "") for pg in reader.pages)
        except Exception:
            # naive fallback: pull parenthesized text tokens
            raw = path.read_bytes().decode("latin-1", errors="ignore")
            return " ".join(re.findall(r"\(([^)]{2,})\)", raw))
    return ""


def _linked_entities(text: str) -> list[tuple[str, str]]:
    low = text.lower()
    seen = {}
    for kw, target in _ENTITY_LINKS.items():
        if kw in low and target not in seen:
            seen[target] = kw
    return [(kw, target) for target, kw in seen.items()]


def ingest_directory(dir_path: str | Path, owner: str | None = None) -> list[OKFConcept]:
    root = Path(dir_path)
    if not root.exists():
        return []
    concepts: list[OKFConcept] = []
    for path in sorted(root.iterdir()):
        if path.suffix.lower() not in (".txt", ".md", ".csv", ".xlsx", ".pdf"):
            continue
        text = _extract_text(path).strip()
        first = next((ln.strip() for ln in text.splitlines() if ln.strip()), path.stem)
        links = _linked_entities(text)
        excerpt = text[:1400] + ("\n…(truncated)" if len(text) > 1400 else "")
        desc = first[:180]
        ai_block: list[str] = []
        if llm.available() and text.strip():
            summary = llm.chat(
                "Summarize this enterprise HR/policy document in 2-3 sentences for a knowledge graph.",
                text[:4000], max_tokens=180)
            if summary:
                desc = summary[:300]
                ai_block = ["## Summary (AI)", "", summary, ""]
        body = [f"# {path.name}", "", *ai_block, "## Extracted content", "", "```", excerpt, "```", ""]
        if links:
            body += ["## Linked entities", ""]
            body += [f"- [{kw}]({target})" for kw, target in links]
        concepts.append(make_concept(
            path=f"documents/{_slug(path.stem)}.md",
            type="Document",
            title=path.stem.replace("_", " ").title(),
            description=desc,
            resource=str(path),
            tags=["document", path.suffix.lower().lstrip(".")],
            body="\n".join(body),
            owner=owner, domain="HR", sensitivity="internal",
            status="draft", verified=False, version="0.1.0",
            lineage=[path.name],
        ))
    return concepts
