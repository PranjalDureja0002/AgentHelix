"""Serialize concepts back to markdown and generate the reserved index.md.

``index.md`` is the progressive-disclosure map: a denormalized rollup of child
frontmatter (title + description + link), grouped by concept ``type``. An agent
or human reads this first, then opens only the concepts it needs.
"""
from __future__ import annotations

from .frontmatter import dump
from .models import OKFConcept, is_reserved


def to_markdown(concept: OKFConcept) -> str:
    return dump(concept.frontmatter, concept.body)


def generate_root_index(concepts: list[OKFConcept], bundle_name: str) -> str:
    groups: dict[str, list[OKFConcept]] = {}
    for c in concepts:
        if is_reserved(c.path):
            continue
        groups.setdefault(c.type or "Concept", []).append(c)

    lines = [
        f"# {bundle_name}",
        "",
        "> OKF bundle index — progressive disclosure. Read this first; open only the "
        "concepts a task needs. Governance (owner, sensitivity, status) lives in each "
        "concept's frontmatter.",
        "",
    ]
    for typ in sorted(groups):
        lines.append(f"## {typ}")
        for c in sorted(groups[typ], key=lambda x: x.path):
            desc = (c.description or "").strip().replace("\n", " ")
            entry = f"* [{c.display_title()}](/{c.path})"
            if desc:
                entry += f" — {desc}"
            lines.append(entry)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def generate_log(events: list[dict], bundle_name: str) -> str:
    """The reserved ``log.md`` — a chronological change history of the bundle."""
    lines = [f"# Change Log — {bundle_name}", "",
             "Chronological history of changes to this OKF bundle (newest first).", ""]
    for e in events:
        ts = e.get("created_at") or ""
        actor = (e.get("actor") or "system").split("@")[0]
        action = e.get("action", "")
        subject = e.get("subject") or ""
        detail = e.get("detail") or {}
        extra = ""
        if isinstance(detail, dict) and detail:
            extra = " · " + ", ".join(f"{k}={v}" for k, v in list(detail.items())[:4])
        lines.append(f"- **{ts}** — `{action}` — {actor}{(' — ' + subject) if subject else ''}{extra}")
    return "\n".join(lines).rstrip() + "\n"
