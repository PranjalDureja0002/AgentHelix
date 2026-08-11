"""Column types shared across the lineage.

Two things are worth stating up front, because both are easy to get subtly
wrong and neither fails loudly:

**The domains are real PostgreSQL domains, referenced by name.** They are
created by ``shared/db-conventions/sql/00_conventions.sql`` as ``text`` +
``CHECK`` rather than native ``ENUM``, deliberately: adding a value to a PG enum
is cheap, but *removing or reordering* one is a table rewrite, and these
vocabularies — node types, event kinds, job states — evolve. Referencing the
domain (rather than redeclaring a CHECK per column) means the vocabulary is
defined once and every column that uses it moves together.

**Bitemporality is two clocks with two different granularities**, and that is
not an accident:

* *valid time* (``effective_from`` / ``effective_to``) is a **date** — when a
  fact was true in the business. Policies take effect on the 1st of April, not
  at 09:14:22.
* *record time* (``recorded_from`` / ``recorded_to``) is a **timestamptz** —
  when the Lake came to believe it. Supersession happens at an instant, and a
  frozen product version pins to one.

Storing valid time as a timestamp invites callers to compare it against
``now()`` and get answers that drift by a timezone.
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import Dialect, String, types
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID

# --------------------------------------------------------------------------- #
#  UUID — native, always. `as_uuid=True` so the application deals in uuid.UUID
#  and never in strings that can silently compare unequal across formats.
# --------------------------------------------------------------------------- #
UUIDType = PG_UUID(as_uuid=True)

# jsonb, never json: jsonb stores keys sorted and deduped, which is what makes
# helix_digest_json() reproducible for manifests, dossiers and the ledger chain.
JSONBType = JSONB


class Ltree(types.UserDefinedType):
    """``ltree`` — the scope path.

    Workspace, lake and product scoping is an ltree **prefix predicate**
    evaluated in the repository layer, not in RLS. RLS answers "which org?";
    this answers "which part of that org?", and conflating them is how a Finance
    creator ends up able to read an HR lake inside the same tenant.
    """

    cache_ok = True

    def get_col_spec(self, **kw: Any) -> str:  # noqa: D102
        return "ltree"

    def bind_processor(self, dialect: Dialect):
        def process(value):
            return str(value) if value is not None else None

        return process

    def result_processor(self, dialect: Dialect, coltype):
        def process(value):
            return str(value) if value is not None else None

        return process


class _Domain(types.TypeDecorator):
    """A column backed by a named PostgreSQL domain.

    The domain carries the CHECK, so the vocabulary lives in exactly one place
    and a new value is a single migration rather than a sweep across every
    column that happens to use it.
    """

    impl = String
    cache_ok = True
    domain_name: str = ""

    def load_dialect_impl(self, dialect: Dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(_NamedDomain(self.domain_name))
        return dialect.type_descriptor(String())


class _NamedDomain(types.UserDefinedType):
    cache_ok = True

    def __init__(self, name: str) -> None:
        self.name = name

    def get_col_spec(self, **kw: Any) -> str:  # noqa: D102
        return self.name


class StageT(_Domain):
    """``dev`` | ``test`` | ``prod`` — **on a product version, never on a lake.**

    A Context Lake has no environments; it is the project-level container,
    curated continuously in place. ``dev`` is the Lake's own working compile —
    unversioned and continuously rebuilt — not a separate copy of anything. A
    frozen version occupies only ``test`` or ``prod``.

    The shipped pack indexes ``concepts (…, stage, …)``, which is defect #2 of
    the five: ``concepts`` has no such column, and correctly so.
    """

    domain_name = "helix_stage_t"


class SensitivityT(_Domain):
    domain_name = "helix_sensitivity_t"


class DataClassT(_Domain):
    """``content`` | ``operational_metadata``.

    The split decides what may cross a region boundary and what may reach the
    trace store. A column mislabelled ``operational_metadata`` that actually
    carries content reclassifies its whole table, which is why the CI view
    asserts no content column appears on a control-plane relation.
    """

    domain_name = "helix_data_class_t"


class ScopeTypeT(_Domain):
    domain_name = "helix_scope_type_t"


class LifecycleT(_Domain):
    """``draft`` | ``active`` | ``retired`` — per concept.

    ``in_review`` is gone: it is the proposal's state, not the concept's.
    ``published`` is gone too, because publication is a **product-level** act.
    A product version includes only ``active`` concepts; drafts are excluded
    from the candidate and do not fail coverage.
    """

    domain_name = "helix_lifecycle_t"


class CertificationT(_Domain):
    """``uncertified`` | ``steward_verified`` | ``certified``.

    An **orthogonal quality axis**, not a lifecycle state — a retired concept
    can still be certified, and an active one need not be.
    """

    domain_name = "helix_certification_t"


class SemverT(_Domain):
    domain_name = "helix_semver_t"


class PctT(_Domain):
    impl = types.Numeric
    domain_name = "helix_pct_t"


class EmbeddingDimT(_Domain):
    impl = types.Integer
    domain_name = "helix_embedding_dim_t"


#: The platform embedding contract. pgvector needs a fixed dimension to build an
#: index, and registered models differ (1536 / 1024 / 3072). Every registry entry
#: with ``kind='embedding'`` declares 1536 — native Matryoshka truncation where
#: the provider supports it, a projection matrix where it does not. 3072 exists
#: as a documented escape hatch for one high-fidelity model behind the Graph API.
EMBEDDING_DIM = 1536
EMBEDDING_DIM_ESCAPE_HATCH = 3072
