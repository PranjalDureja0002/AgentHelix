"""Harvest the knowledge graph from in-body markdown links.

A link from concept A to concept B asserts a directed edge. Targets may be
bundle-absolute (``/tables/x.md``) or relative (``../metrics/y.md``); both are
normalized to a bundle-relative path. External links and pure anchors are
ignored. Broken links are allowed by the spec — the caller turns unresolved
targets into ghost/stub nodes.
"""
from __future__ import annotations

import posixpath
import re

from .models import OKFConcept

# [text](target) or [text](target "title")
_LINK_RE = re.compile(r"\[([^\]]*)\]\(\s*([^)\s]+)(?:\s+\"[^\"]*\")?\s*\)")
_EXTERNAL = ("http://", "https://", "mailto:", "ftp://", "tel:", "//")


def normalize_target(src_path: str, target: str) -> str | None:
    target = target.strip().split("#", 1)[0]
    if not target or target.startswith(_EXTERNAL):
        return None
    if target.startswith("/"):
        norm = posixpath.normpath(target.lstrip("/"))
    else:
        norm = posixpath.normpath(posixpath.join(posixpath.dirname(src_path), target))
    if norm.startswith("..") or norm in (".", ""):
        return None
    if not norm.endswith(".md"):
        return None
    return norm


def extract_links(concept: OKFConcept) -> list[tuple[str, str]]:
    """Return [(link_text, normalized_target_path), ...] for one concept."""
    out: list[tuple[str, str]] = []
    for m in _LINK_RE.finditer(concept.body or ""):
        norm = normalize_target(concept.path, m.group(2))
        if norm:
            out.append((m.group(1).strip(), norm))
    return out
