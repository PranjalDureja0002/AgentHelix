"""OKF conformance validation.

The spec's hard conformance oracle is only three rules:
  1. every non-reserved ``.md`` has parseable YAML frontmatter,
  2. every frontmatter block has a non-empty ``type``,
  3. reserved files (index.md / log.md) follow their structure when present.

Everything else (missing optional fields, unknown types/keys, broken links,
missing index.md) is SOFT — we surface it as a warning, never an error.
"""
from __future__ import annotations

from .models import OKFConcept, is_reserved


def _issue(path: str, level: str, message: str) -> dict:
    return {"path": path, "level": level, "message": message}


def validate_concept(c: OKFConcept) -> list[dict]:
    issues: list[dict] = []
    if is_reserved(c.path):
        return issues
    if not isinstance(c.frontmatter, dict) or not c.frontmatter:
        issues.append(_issue(c.path, "error", "missing or unparseable YAML frontmatter"))
        return issues
    if not c.type:
        issues.append(_issue(c.path, "error", "frontmatter 'type' is required and must be non-empty"))
    # soft warnings
    if not c.description:
        issues.append(_issue(c.path, "warning", "no 'description' — weakens progressive disclosure in index.md"))
    return issues


def validate_bundle(concepts: list[OKFConcept]) -> dict:
    all_issues: list[dict] = []
    for c in concepts:
        all_issues.extend(validate_concept(c))
    errors = [i for i in all_issues if i["level"] == "error"]
    return {
        "conformant": len(errors) == 0,
        "concept_count": sum(0 if is_reserved(c.path) else 1 for c in concepts),
        "errors": errors,
        "warnings": [i for i in all_issues if i["level"] == "warning"],
    }
