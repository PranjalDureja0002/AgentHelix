"""Context Ops — the human-in-the-loop engine for incorporating *unstructured*
change (new / updated documents) into a governed OKF Context Lake.

Flow:
  1. analyze()   — detect which incoming files update existing policies, compute
                   a semantic diff, and recommend a merge strategy.
  2. interpret() — turn a human's spoken (Web Speech) or typed instruction into a
                   structured merge decision.
  3. apply()     — apply the decision as governed, versioned OKF changes with
                   supersedes-links, validity windows, lineage and a log entry.

Nothing changes without an explicit human decision (step 3).
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import llm, models
from .connectors.documents import (
    DOC_EXTS,
    _extract_text,
    _parse_policy_meta,
    build_link_index,
    list_directory,
    make_document_concept,
)
from .okf import OKFConcept
from .services import bundle_okf_concepts, upsert_concepts

def file_signatures(directory: str) -> dict[str, str]:
    """A cheap signature per ingestable file (size:mtime) for change detection."""
    root = Path(directory)
    out: dict[str, str] = {}
    if root.exists() and root.is_dir():
        for p in sorted(root.iterdir()):
            if p.suffix.lower() in DOC_EXTS and p.is_file():
                st = p.stat()
                out[p.name] = f"{st.st_size}:{int(st.st_mtime)}"
    return out


def scan_watch(directory: str, seen: dict) -> tuple[list[dict], dict[str, str]]:
    """Return (pending, current_signatures). A file is pending if it is new or has
    changed since it was last reviewed (its signature differs from ``seen``)."""
    sigs = file_signatures(directory)
    pending = [{"name": n, "changed": (n in (seen or {}))} for n, sig in sigs.items()
               if (seen or {}).get(n) != sig]
    return pending, sigs


STRATEGIES = {
    "version_link": "Version & link — keep both; new is current, old is retained as the prior version and cross-linked (time-travel).",
    "supersede": "Supersede — retire the old version from the lake; the new document becomes the single source of truth (old kept in the change log).",
    "amend": "Amend — splice the changed clauses into the existing concept; one living document, version bumped.",
    "partial": "Partial — incorporate only the specifically changed clauses, leaving the rest of the old policy in force.",
    "add_new": "Add as new — no existing policy matches; onboard it as a fresh governed concept.",
}


# --------------------------------------------------------------------------- #
#  Detection
# --------------------------------------------------------------------------- #
def _existing_documents(db: Session, bundle: models.Bundle) -> list[models.Concept]:
    return list(db.scalars(select(models.Concept).where(
        models.Concept.bundle_id == bundle.id, models.Concept.type == "Document",
        models.Concept.is_stub == False)).all())  # noqa: E712


def _match_existing(meta: dict, text: str, existing: list[models.Concept]) -> models.Concept | None:
    """Find the existing Document concept this incoming file is a new version of."""
    inc_id = (meta.get("doc_id") or "").upper()
    if inc_id:
        for c in existing:
            if (c.frontmatter.get("doc_id") or "").upper() == inc_id:
                return c
    # fallback: strong title-token overlap
    inc_tokens = set(_title_tokens(text[:200]))
    best, best_score = None, 0
    for c in existing:
        toks = set(_title_tokens((c.title or "") + " " + (c.description or "")))
        score = len(inc_tokens & toks)
        if score > best_score and score >= 3:
            best, best_score = c, score
    return best


def _title_tokens(s: str) -> list[str]:
    import re
    return [t for t in re.findall(r"[a-z]{4,}", (s or "").lower())
            if t not in {"policy", "document", "version", "effective", "internal"}]


# --------------------------------------------------------------------------- #
#  Semantic diff
# --------------------------------------------------------------------------- #
def _semantic_diff(old: models.Concept | None, new_text: str, old_ver: str, new_ver: str) -> dict:
    if old is None:
        return {"summary": "New document — no prior version in the lake.", "changes": [], "impact": ""}
    old_excerpt = (old.body or old.description or "")[:2600]
    if llm.available():
        out = llm.chat_json(
            "You are an enterprise HR policy change analyst. Compare the PREVIOUS and INCOMING "
            "versions of a policy document and identify concrete, clause-level changes — numbers, "
            "durations, quotas, eligibility, dates. Be precise; do not invent changes.",
            f"PREVIOUS (v{old_ver}):\n{old_excerpt}\n\nINCOMING (v{new_ver}):\n{new_text[:2600]}\n\n"
            'Return strict JSON: {"summary": "1-2 sentences", '
            '"changes": [{"item": "...", "previous": "...", "updated": "..."}], '
            '"impact": "who/what is affected"}',
            max_tokens=700)
        if isinstance(out, dict) and "summary" in out:
            out.setdefault("changes", [])
            out.setdefault("impact", "")
            return out
    return {"summary": f"Version {new_ver} supersedes {old_ver}.", "changes": [], "impact": ""}


def _recommend(match: models.Concept | None, meta: dict, diff: dict) -> tuple[str, str]:
    if match is None:
        return "add_new", "No existing policy shares this document identity, so there is nothing to reconcile — onboard it as a new governed concept."
    old_ver = match.frontmatter.get("doc_version") or match.version
    new_ver = meta.get("doc_version") or "new"
    return ("version_link",
            f"This is a new version (v{old_ver} → v{new_ver}) of an existing governed policy. For "
            f"compliance and explainability, keep both: the new version becomes current from its "
            f"effective date, and the prior version is retained and cross-linked so the copilot can "
            f"explain what changed and answer 'as of' any date.")


def analyze(db: Session, bundle: models.Bundle, directory: str, actor: str) -> dict:
    root = Path(directory)
    existing = _existing_documents(db, bundle)
    plans: list[dict] = []
    if not root.exists():
        return {"bundle_id": bundle.id, "directory": directory, "plans": plans, "error": "directory not found"}
    for path in sorted(root.iterdir()):
        if path.suffix.lower() not in DOC_EXTS or not path.is_file():
            continue
        text = _extract_text(path).strip()
        if not text:
            continue
        meta = _parse_policy_meta(text)
        match = _match_existing(meta, text, existing)
        new_ver = meta.get("doc_version") or "new"
        old_ver = (match.frontmatter.get("doc_version") or match.version) if match else ""
        diff = _semantic_diff(match, text, old_ver, new_ver)
        strategy, rationale = _recommend(match, meta, diff)
        plans.append({
            "file": path.name,
            "file_path": str(path),
            "incoming": {"title": path.stem.replace("_", " ").title(),
                         "doc_id": meta.get("doc_id"), "version": new_ver,
                         "effective": meta.get("effective_date"), "owner": meta.get("policy_owner")},
            "match": ({"path": match.path, "title": match.title, "version": old_ver,
                       "effective": match.frontmatter.get("doc_effective_date")} if match else None),
            "diff": diff,
            "recommended": strategy,
            "rationale": rationale,
        })
    return {"bundle_id": bundle.id, "directory": directory, "plans": plans,
            "strategies": [{"key": k, "label": v} for k, v in STRATEGIES.items()]}


# --------------------------------------------------------------------------- #
#  Intent interpretation (voice / text)
# --------------------------------------------------------------------------- #
_KEYWORDS = [
    (("replace", "remove", "retire", "supersede", "get rid", "only the new", "delete the old"), "supersede"),
    (("keep both", "both", "version", "link", "prior", "time travel", "history", "retain"), "version_link"),
    (("amend", "merge", "splice", "update the", "incorporate", "combine"), "amend"),
    (("only", "just the", "partial", "section", "part of"), "partial"),
]


def interpret(transcript: str, recommended: str, incoming: dict, match: dict | None) -> dict:
    t = (transcript or "").strip()
    if not t:
        return {"strategy": recommended, "effective_date": incoming.get("effective"),
                "notes": "", "summary": "No instruction given — using the recommended strategy.",
                "source": "default"}
    if llm.available():
        out = llm.chat_json(
            "You convert a human's instruction about how to incorporate an updated policy document "
            "into a governed knowledge lake into a structured decision. Choose exactly one strategy "
            "from: version_link, supersede, amend, partial, add_new.",
            f"Allowed strategies:\n" + "\n".join(f"- {k}: {v}" for k, v in STRATEGIES.items()) +
            f"\n\nIncoming document: {incoming}\nExisting match: {match}\nRecommended: {recommended}\n\n"
            f"Human instruction: \"{t}\"\n\n"
            'Return strict JSON: {"strategy": one of the allowed keys, '
            '"effective_date": "YYYY-MM-DD or null", "notes": "any scoping the human specified", '
            '"summary": "one plain-English sentence restating the decision"}',
            max_tokens=300)
        if isinstance(out, dict) and out.get("strategy") in STRATEGIES:
            out.setdefault("effective_date", incoming.get("effective"))
            out.setdefault("notes", "")
            out.setdefault("summary", "")
            out["source"] = "llm"
            if not out.get("effective_date"):
                out["effective_date"] = incoming.get("effective")
            return out
    # heuristic fallback
    low = t.lower()
    strategy = recommended
    for kws, strat in _KEYWORDS:
        if any(k in low for k in kws):
            strategy = strat
            break
    return {"strategy": strategy, "effective_date": incoming.get("effective"),
            "notes": t, "summary": f"Interpreted as: {STRATEGIES.get(strategy, strategy)}",
            "source": "heuristic"}


# --------------------------------------------------------------------------- #
#  Apply
# --------------------------------------------------------------------------- #
def _today() -> str:
    return date(2026, 7, 10).isoformat()


def _augment(concept: OKFConcept, *, version: str | None, valid_from: str | None,
             relation: str, other_path: str, other_title: str) -> None:
    if version:
        concept.frontmatter["version"] = version
    if valid_from:
        concept.frontmatter["valid_from"] = valid_from
    concept.frontmatter[relation] = "/" + other_path.lstrip("/")
    label = {"supersedes": "Supersedes (previous version)",
             "superseded_by": "Superseded by (current version)",
             "previous_version": "Previous version"}.get(relation, relation)
    concept.body += f"\n\n## Version lineage\n\n- **{label}:** [{other_title}](/{other_path.lstrip('/')})\n"


def apply(db: Session, bundle: models.Bundle, *, file_path: str, match_path: str | None,
          strategy: str, effective_date: str | None, notes: str, actor: str) -> dict:
    if strategy not in STRATEGIES:
        raise ValueError(f"unknown strategy: {strategy}")
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(file_path)

    link_index = build_link_index(bundle_okf_concepts(db, bundle))
    new_concept = make_document_concept(path, link_index=link_index, owner=actor,
                                        source_name="Context Ops (uploaded)")
    if new_concept is None:
        raise ValueError("could not read the incoming document")
    eff = effective_date or new_concept.frontmatter.get("doc_effective_date") or _today()
    new_ver = new_concept.frontmatter.get("doc_version") or "1.0"

    old = db.scalar(select(models.Concept).where(
        models.Concept.bundle_id == bundle.id, models.Concept.path == match_path)) if match_path else None

    to_upsert: list[OKFConcept] = []
    removed: list[str] = []
    old_ver = (old.frontmatter.get("doc_version") or old.version) if old else None

    if strategy in ("add_new",) or old is None:
        new_concept.frontmatter["status"] = "approved"
        new_concept.frontmatter["verified"] = True
        new_concept.frontmatter["valid_from"] = eff
        to_upsert = [new_concept]

    elif strategy == "version_link":
        # new is current, cross-linked to old; old retained as prior version
        new_concept.frontmatter["status"] = "approved"
        new_concept.frontmatter["verified"] = True
        _augment(new_concept, version=new_ver, valid_from=eff,
                 relation="supersedes", other_path=old.path, other_title=old.title or "previous version")
        old_c = OKFConcept(path=old.path, frontmatter=dict(old.frontmatter or {}), body=old.body or "")
        old_c.frontmatter["status"] = "deprecated"
        old_c.frontmatter["valid_to"] = eff
        _augment(old_c, version=old_ver, valid_from=old.frontmatter.get("valid_from"),
                 relation="superseded_by", other_path=new_concept.path, other_title=new_concept.frontmatter.get("title") or "current version")
        to_upsert = [old_c, new_concept]

    elif strategy == "supersede":
        # new is sole truth; old removed from the lake (kept in the change log)
        new_concept.frontmatter["status"] = "approved"
        new_concept.frontmatter["verified"] = True
        new_concept.frontmatter["valid_from"] = eff
        new_concept.frontmatter["version"] = new_ver
        new_concept.body += (f"\n\n## Supersedes\n\n- Replaces the retired document "
                             f"**{old.title}** (v{old_ver}), removed from the lake on {_today()}.\n")
        to_upsert = [new_concept]
        removed = [old.path]

    elif strategy in ("amend", "partial"):
        # keep the SAME concept path; splice changes into the living document
        diff = _semantic_diff(old, _extract_text(path), old_ver or "", new_ver)
        old_c = OKFConcept(path=old.path, frontmatter=dict(old.frontmatter or {}), body=old.body or "")
        kind = "Partial amendment" if strategy == "partial" else "Amendment"
        lines = [f"\n\n## {kind} — v{new_ver} (effective {eff})", "",
                 diff.get("summary", ""), ""]
        for ch in diff.get("changes", [])[:12]:
            lines.append(f"- **{ch.get('item','')}:** {ch.get('previous','')} → {ch.get('updated','')}")
        if notes:
            lines += ["", f"_Steward note:_ {notes}"]
        old_c.body += "\n".join(lines) + "\n"
        old_c.frontmatter["version"] = new_ver
        old_c.frontmatter["doc_version"] = new_ver
        old_c.frontmatter["valid_from"] = eff
        old_c.frontmatter["status"] = "approved"
        old_c.frontmatter["verified"] = True
        to_upsert = [old_c]

    db.add(models.AuditLog(actor=actor, action="contextops.apply", subject=bundle.name,
                           detail={"strategy": strategy, "doc": new_concept.frontmatter.get("doc_id") or path.stem,
                                   "from_version": old_ver, "to_version": new_ver,
                                   "effective": eff, "file": path.name}))
    db.flush()
    upsert_concepts(db, bundle, to_upsert, removed_paths=removed)

    return {"ok": True, "strategy": strategy, "effective": eff,
            "new_path": new_concept.path if strategy != "amend" and strategy != "partial" else old.path,
            "removed": removed, "from_version": old_ver, "to_version": new_ver,
            "doc_id": new_concept.frontmatter.get("doc_id"),
            "message": f"Applied '{strategy}' — the Context Lake now reflects v{new_ver}, effective {eff}."}
