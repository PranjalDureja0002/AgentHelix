"""In-memory model of an OKF concept.

Per the OKF spec: a bundle is a directory tree of markdown files; each
non-reserved ``.md`` file is one *concept* whose PATH is its identity. Two
filenames are reserved: ``index.md`` (navigation) and ``log.md`` (change log).
"""
from __future__ import annotations

from dataclasses import dataclass, field

RESERVED = {"index.md", "log.md"}


def is_reserved(path: str) -> bool:
    return path.rsplit("/", 1)[-1] in RESERVED


@dataclass
class OKFConcept:
    """One OKF ``.md`` file: identity ``path`` + YAML ``frontmatter`` + markdown ``body``."""

    path: str
    frontmatter: dict = field(default_factory=dict)
    body: str = ""

    # --- convenience accessors over frontmatter (never mutate) ---
    @property
    def type(self) -> str | None:
        t = self.frontmatter.get("type")
        return str(t) if t not in (None, "") else None

    @property
    def title(self) -> str | None:
        return self.frontmatter.get("title")

    @property
    def description(self) -> str | None:
        return self.frontmatter.get("description")

    @property
    def resource(self) -> str | None:
        return self.frontmatter.get("resource")

    @property
    def tags(self) -> list[str]:
        t = self.frontmatter.get("tags") or []
        if isinstance(t, (list, tuple)):
            return [str(x) for x in t]
        return [str(t)]

    @property
    def timestamp(self) -> str | None:
        return self.frontmatter.get("timestamp")

    def display_title(self) -> str:
        return self.title or self.path.rsplit("/", 1)[-1].removesuffix(".md")

    def get(self, key: str, default=None):
        return self.frontmatter.get(key, default)
