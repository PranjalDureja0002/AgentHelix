"""OKF core library — parse, validate, serialize, link, and graph OKF bundles.

This is the load-bearing, differentiated piece: an OKF engine that treats
git-backed markdown bundles as the portable source of truth, with a link-graph
served without Neo4j.
"""
from __future__ import annotations

from . import frontmatter
from .build import make_concept, now_iso
from .bundle import load_bundle, write_bundle, write_concept, write_indexes
from .graph import build_graph
from .links import extract_links, normalize_target
from .models import RESERVED, OKFConcept, is_reserved
from .parser import parse_file, parse_text
from .serializer import generate_indexes, generate_log, generate_root_index, to_markdown
from .validator import validate_bundle, validate_concept

__all__ = [
    "frontmatter",
    "OKFConcept", "RESERVED", "is_reserved",
    "make_concept", "now_iso",
    "parse_file", "parse_text",
    "to_markdown", "generate_root_index", "generate_indexes", "generate_log",
    "extract_links", "normalize_target",
    "build_graph",
    "load_bundle", "write_bundle", "write_concept", "write_indexes",
    "validate_concept", "validate_bundle",
]
