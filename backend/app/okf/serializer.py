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


def _dir_of(path: str) -> str:
    return path.rsplit("/", 1)[0] if "/" in path else ""


def generate_indexes(concepts: list[OKFConcept], bundle_name: str) -> dict[str, str]:
    """Generate a nested ``index.md`` for EVERY directory in the bundle (OKF
    progressive disclosure). Returns {relative_dir: index_text}; "" is the root.

    Each index groups its direct concepts by ``type`` and lists immediate
    subdirectories with a synthesized one-line description."""
    from collections import defaultdict

    reals = [c for c in concepts if not is_reserved(c.path)]
    files_by_dir: dict[str, list[OKFConcept]] = defaultdict(list)
    all_dirs: set[str] = {""}
    for c in reals:
        d = _dir_of(c.path)
        files_by_dir[d].append(c)
        cur = ""
        for part in (d.split("/") if d else []):
            cur = f"{cur}/{part}" if cur else part
            all_dirs.add(cur)

    subdirs_by_dir: dict[str, set[str]] = defaultdict(set)
    for d in all_dirs:
        if d:
            parent = d.rsplit("/", 1)[0] if "/" in d else ""
            subdirs_by_dir[parent].add(d)

    def dir_desc(d: str) -> str:
        fs = files_by_dir.get(d, [])
        if len(fs) == 1 and fs[0].description:
            return fs[0].description.replace("\n", " ").strip()
        types = sorted({f.type or "Concept" for f in fs}) if fs else []
        n_direct = len(fs)
        n_sub = len(subdirs_by_dir.get(d, []))
        bits = []
        if n_direct:
            bits.append(f"{n_direct} {'/'.join(types) if len(types) <= 2 else 'concept'} document{'s' if n_direct != 1 else ''}")
        if n_sub:
            bits.append(f"{n_sub} subdirector{'ies' if n_sub != 1 else 'y'}")
        return "Contains " + " and ".join(bits) + "." if bits else ""

    out: dict[str, str] = {}
    for d in sorted(all_dirs):
        lines: list[str] = []
        if d == "":
            lines += [f"# {bundle_name}", "",
                      "> OKF bundle index — progressive disclosure. Open only the concepts a task "
                      "needs; governance (owner, sensitivity, status) lives in each concept's frontmatter.",
                      ""]
        groups: dict[str, list[OKFConcept]] = defaultdict(list)
        for c in files_by_dir.get(d, []):
            groups[c.type or "Concept"].append(c)
        for typ in sorted(groups):
            lines.append(f"# {typ}")
            for c in sorted(groups[typ], key=lambda x: x.path):
                rel = c.path[len(d) + 1:] if d else c.path
                desc = (c.description or "").replace("\n", " ").strip()
                lines.append(f"* [{c.display_title()}]({rel})" + (f" - {desc}" if desc else ""))
            lines.append("")
        subs = sorted(subdirs_by_dir.get(d, []))
        if subs:
            lines.append("# Subdirectories")
            for sd in subs:
                name = sd.rsplit("/", 1)[-1]
                lines.append(f"* [{name}]({name}/index.md) - {dir_desc(sd)}")
            lines.append("")
        out[d] = "\n".join(lines).rstrip() + "\n"
    return out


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
