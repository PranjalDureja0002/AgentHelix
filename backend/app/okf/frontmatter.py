"""YAML frontmatter parse/dump — lossless round-trip.

Unknown/extension keys are preserved verbatim (the OKF spec requires consumers
to keep them). Key order is preserved because both PyYAML's loader and CPython
dicts keep insertion order.
"""
from __future__ import annotations

import yaml

DELIM = "---"


def parse(text: str) -> tuple[dict, str]:
    """Split raw file text into (frontmatter dict, body). No frontmatter → ({}, text)."""
    if text.startswith("﻿"):
        text = text.lstrip("﻿")
    lines = text.splitlines()
    if lines and lines[0].strip() == DELIM:
        for i in range(1, len(lines)):
            if lines[i].strip() == DELIM:
                fm_text = "\n".join(lines[1:i])
                body = "\n".join(lines[i + 1:])
                try:
                    data = yaml.safe_load(fm_text) or {}
                except yaml.YAMLError:
                    data = {}
                if not isinstance(data, dict):
                    data = {}
                return data, body.lstrip("\n")
        # opening delimiter but no closing → treat everything as body
    return {}, text


def dump(frontmatter: dict, body: str) -> str:
    """Render (frontmatter, body) back to canonical OKF markdown text."""
    body = (body or "").strip("\n")
    if not frontmatter:
        return body + "\n"
    fm = yaml.safe_dump(
        frontmatter,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
        width=100,
    ).rstrip("\n")
    return f"{DELIM}\n{fm}\n{DELIM}\n\n{body}\n"
