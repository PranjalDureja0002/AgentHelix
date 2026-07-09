"""Helpers to construct governed OKF concepts with a canonical frontmatter order.

Core OKF keys first (type, title, description, resource, tags, timestamp), then
the enterprise governance extension keys. Everything is spec-legal (arbitrary
frontmatter keys are allowed) and portable.
"""
from __future__ import annotations

from datetime import datetime, timezone

from .models import OKFConcept

_GOV_ORDER = [
    "owner", "domain", "sensitivity", "status", "verified", "version",
    "valid_from", "valid_to", "lineage", "golden_tests",
]


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def make_concept(
    path: str,
    type: str,
    *,
    title: str | None = None,
    description: str | None = None,
    resource: str | None = None,
    tags: list[str] | None = None,
    timestamp: str | None = None,
    body: str = "",
    **governance,
) -> OKFConcept:
    fm: dict = {"type": type}
    if title is not None:
        fm["title"] = title
    if description is not None:
        fm["description"] = description
    if resource is not None:
        fm["resource"] = resource
    if tags:
        fm["tags"] = list(tags)
    fm["timestamp"] = timestamp or now_iso()

    for key in _GOV_ORDER:
        val = governance.get(key)
        if val is not None:
            fm[key] = val
    # any additional extension keys, appended in call order
    for key, val in governance.items():
        if key not in _GOV_ORDER and val is not None:
            fm[key] = val

    return OKFConcept(path=path, frontmatter=fm, body=body)
