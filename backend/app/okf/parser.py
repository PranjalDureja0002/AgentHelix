"""Parse markdown files/text into OKFConcept objects."""
from __future__ import annotations

from pathlib import Path

from .frontmatter import parse
from .models import OKFConcept


def parse_text(rel_path: str, text: str) -> OKFConcept:
    fm, body = parse(text)
    return OKFConcept(path=rel_path, frontmatter=fm, body=body)


def parse_file(root: str | Path, file_path: str | Path) -> OKFConcept:
    root = Path(root)
    file_path = Path(file_path)
    rel = file_path.relative_to(root).as_posix()
    return parse_text(rel, file_path.read_text(encoding="utf-8"))
