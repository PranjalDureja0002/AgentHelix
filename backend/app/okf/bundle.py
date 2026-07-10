"""Load and write OKF bundles on disk (the git-backed source of truth)."""
from __future__ import annotations

from pathlib import Path

from .models import OKFConcept, is_reserved
from .parser import parse_file
from .serializer import generate_indexes, generate_root_index, to_markdown


def load_bundle(root: str | Path) -> list[OKFConcept]:
    """Read every ``.md`` under ``root`` into OKFConcepts (includes reserved files)."""
    root = Path(root)
    if not root.exists():
        return []
    return [parse_file(root, p) for p in sorted(root.rglob("*.md"))]


def write_concept(root: str | Path, concept: OKFConcept) -> Path:
    dest = Path(root) / concept.path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(to_markdown(concept), encoding="utf-8")
    return dest


def write_indexes(root: str | Path, concepts: list[OKFConcept], bundle_name: str) -> None:
    """Write a nested ``index.md`` into every directory of the bundle (OKF
    progressive disclosure)."""
    root = Path(root)
    for rel_dir, text in generate_indexes(concepts, bundle_name).items():
        target = (root / rel_dir) if rel_dir else root
        target.mkdir(parents=True, exist_ok=True)
        (target / "index.md").write_text(text, encoding="utf-8")


def write_bundle(root: str | Path, concepts: list[OKFConcept], bundle_name: str) -> Path:
    """Write all concepts + freshly generated nested index.md files.

    Purges any pre-existing markdown first so the directory matches the concept
    set exactly (no orphaned files after deletes or re-syncs)."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    for existing in root.rglob("*.md"):
        try:
            existing.unlink()
        except OSError:
            pass
    for c in concepts:
        if not is_reserved(c.path):
            write_concept(root, c)
    write_indexes(root, concepts, bundle_name)
    return root
