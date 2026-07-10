"""Document connector — turn a directory of PDFs / spreadsheets / notes into
entity-aware OKF Document concepts linked into the knowledge graph.

Text is extracted per file type, policy metadata (doc id, version, effective
date) is parsed, an LLM summary is authored, and the document is linked to the
governed structural concepts (tables / entities) it talks about — so an
unstructured policy PDF becomes queryable, connected knowledge, not a dead file.
All land as draft/unverified for human-in-the-loop review.
"""
from __future__ import annotations

import re
from pathlib import Path

from .. import llm
from ..okf import OKFConcept, make_concept

DOC_EXTS = (".txt", ".md", ".csv", ".xlsx", ".pdf")

# tokens that are too generic to make a good graph edge on their own
_STOP = {
    "type", "plan", "request", "balance", "history", "enrollment", "band",
    "center", "unit", "family", "opening", "record", "records", "data", "list",
    "name", "code", "date", "grade",  # 'grade' is ambiguous; pay-grade linked via 'pay'
}


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


# --------------------------------------------------------------------------- #
#  Text extraction
# --------------------------------------------------------------------------- #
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
                    if i > 40:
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
            raw = path.read_bytes().decode("latin-1", errors="ignore")
            return " ".join(re.findall(r"\(([^)]{2,})\)", raw))
    return ""


# --------------------------------------------------------------------------- #
#  Policy metadata parsing (feeds Context Ops diffing)
# --------------------------------------------------------------------------- #
_META_PATTERNS = {
    "doc_id": re.compile(r"Document ID\s+([A-Z0-9\-]+)", re.I),
    "doc_version": re.compile(r"Version\s+([0-9][0-9A-Za-z.\s()]*?)(?:\n|Effective|Review|$)", re.I),
    "effective_date": re.compile(r"Effective(?:\s+date)?\s+(\d{4}-\d{2}-\d{2})", re.I),
    "policy_owner": re.compile(r"Policy owner\s+([A-Za-z &]+?)(?:\n|Classification|$)", re.I),
    "classification": re.compile(r"Classification\s+([A-Za-z]+)", re.I),
}


def _parse_policy_meta(text: str) -> dict:
    meta: dict = {}
    head = text[:1200]
    for key, pat in _META_PATTERNS.items():
        m = pat.search(head)
        if m:
            meta[key] = m.group(1).strip()
    return meta


# --------------------------------------------------------------------------- #
#  Dynamic linking: connect a document to the structural concepts it mentions
# --------------------------------------------------------------------------- #
def build_link_index(concepts: list[OKFConcept]) -> list[tuple[str, str, int]]:
    """Return [(keyword, concept_path, priority), ...] used to link documents to
    the tables / entities / metrics they talk about. Higher priority wins."""
    index: list[tuple[str, str, int]] = []
    for c in concepts:
        path = c.path
        stem = path.rsplit("/", 1)[-1].removesuffix(".md")
        if path.startswith("entities/"):
            index.append((stem.lower(), path, 3))
        elif path.startswith("tables/"):
            core = stem[3:] if stem.startswith("hr_") else stem
            for tok in core.split("_"):
                if len(tok) >= 4 and tok not in _STOP:
                    index.append((tok.lower(), path, 2))
        elif path.startswith(("metrics/", "glossary/")):
            title = (c.frontmatter.get("title") or stem).lower()
            for tok in re.findall(r"[a-z]{4,}", title):
                if tok not in _STOP:
                    index.append((tok, path, 1))
    return index


def _linked_concepts(text: str, index: list[tuple[str, str, int]], limit: int = 10) -> list[str]:
    low = f" {text.lower()} "
    hits: dict[str, int] = {}
    for kw, path, pri in index:
        if re.search(rf"\b{re.escape(kw)}s?\b", low):
            hits[path] = max(hits.get(path, 0), pri)
    ordered = sorted(hits.items(), key=lambda kv: -kv[1])
    return [p for p, _ in ordered[:limit]]


_AREA_TAGS = [
    ("leave", "leave"), ("notice", "separation"), ("separation", "separation"),
    ("compensation", "compensation"), ("bonus", "compensation"), ("salary", "compensation"),
    ("remote", "workplace"), ("hybrid", "workplace"), ("posh", "compliance"),
    ("performance", "performance"), ("training", "learning"), ("learning", "learning"),
    ("benefit", "benefits"), ("holiday", "workplace"),
]


def _area_tags(name: str, text: str) -> list[str]:
    hay = (name + " " + text[:400]).lower()
    tags = {tag for kw, tag in _AREA_TAGS if kw in hay}
    return sorted(tags)


# --------------------------------------------------------------------------- #
#  Ingestion
# --------------------------------------------------------------------------- #
def make_document_concept(path: Path, link_index: list[tuple[str, str, int]] | None = None,
                          owner: str | None = None, source_name: str | None = None) -> OKFConcept | None:
    if path.suffix.lower() not in DOC_EXTS:
        return None
    text = _extract_text(path).strip()
    if not text:
        return None
    pmeta = _parse_policy_meta(text)
    linked = _linked_concepts(text, link_index or [])
    first = next((ln.strip() for ln in text.splitlines() if ln.strip()), path.stem)
    excerpt = text[:1600] + ("\n…(truncated)" if len(text) > 1600 else "")
    desc = first[:180]

    ai_block: list[str] = []
    if llm.available():
        summary = llm.chat(
            "Summarize this enterprise HR/policy document in 2-3 sentences for a knowledge graph. "
            "State the key rules/numbers a reader would cite (e.g. entitlements, notice periods, quotas).",
            text[:4000], max_tokens=200)
        if summary:
            desc = summary[:300]
            ai_block = ["## Summary (AI-authored)", "", summary, ""]

    meta_lines = ["## Document metadata", ""]
    for label, key in [("Document ID", "doc_id"), ("Version", "doc_version"),
                       ("Effective date", "effective_date"), ("Owner", "policy_owner"),
                       ("Classification", "classification")]:
        if pmeta.get(key):
            meta_lines.append(f"- **{label}:** {pmeta[key]}")
    meta_lines.append("")

    body = [f"# {path.name}", ""] + ai_block + meta_lines + \
           ["## Extracted content", "", "```", excerpt, "```", ""]
    if linked:
        body += ["## Linked concepts", ""] + [f"- [{p.rsplit('/', 1)[-1].removesuffix('.md')}](/{p})" for p in linked]

    ext_keys = {f"doc_{k}" if not k.startswith("doc_") else k: v for k, v in pmeta.items()}
    return make_concept(
        path=f"documents/{_slug(path.stem)}.md",
        type="Document",
        title=path.stem.replace("_", " ").title(),
        description=desc,
        resource=str(path),
        tags=["document", path.suffix.lower().lstrip(".")] + _area_tags(path.name, text),
        body="\n".join(body),
        owner=owner, domain="HR", sensitivity=(pmeta.get("classification", "internal") or "internal").lower(),
        status="draft", verified=False, version="0.1.0",
        lineage=[f"{source_name}:{path.name}" if source_name else path.name],
        source_file=path.name, source_connector=source_name,
        **ext_keys,
    )


def ingest_directory(dir_path: str | Path, owner: str | None = None,
                     link_index: list[tuple[str, str, int]] | None = None,
                     source_name: str | None = None) -> list[OKFConcept]:
    root = Path(dir_path)
    if not root.exists():
        return []
    concepts: list[OKFConcept] = []
    for path in sorted(root.iterdir()):
        c = make_document_concept(path, link_index=link_index, owner=owner, source_name=source_name)
        if c is not None:
            concepts.append(c)
    return concepts


def list_directory(dir_path: str | Path) -> list[dict]:
    """List ingestable files in a directory (for the Connectors UI)."""
    root = Path(dir_path)
    if not root.exists() or not root.is_dir():
        return []
    out = []
    for p in sorted(root.iterdir()):
        if p.suffix.lower() in DOC_EXTS and p.is_file():
            out.append({"name": p.name, "ext": p.suffix.lower().lstrip("."),
                        "size": p.stat().st_size})
    return out
