"""Ontology packs — starting ontologies, offered and reviewed, never installed.

A pack is content, not code: concepts and the typed edges between them, held here
as Python so it is reviewable in a diff and testable without a database.
Importing one is always a proposal.
"""
from . import healthcare_patient360

PACKS = {healthcare_patient360.KEY: healthcare_patient360}

__all__ = ["PACKS", "healthcare_patient360"]
