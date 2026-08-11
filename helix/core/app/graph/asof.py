"""Temporal resolution — two clocks, one choke point.

**Record time serves the version; valid time serves the question.** They are
independent parameters and both are needed:

* A frozen ``ProductVersion`` pins ``lake_tree_ref`` at freeze, that pin
  resolves to a *record-time* coordinate, and every traversal the frozen version
  performs is filtered to the graph **as recorded at that instant**. Stewards
  keep curating the Lake underneath and a certified version's answers do not
  move — with no duplication and no second copy to keep consistent.

* *"As of 15 March"* is a *valid-time* question: it picks the policy version
  then in force, regardless of when the Lake learned about it.

A caller supplying both gets the graph as the Lake believed it on date A about
the world as it stood on date B — which is the query a regulator actually asks.

**One choke point, enforced by a test.** No module outside this one may emit a
``recorded_to IS NULL`` or an ``effective_from <=`` predicate. Scattered
temporal filters are how a frozen version quietly starts reading live data on
one code path out of nine, and that bug is invisible until an auditor finds it.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import ColumnElement, and_, or_
from sqlalchemy.sql.elements import TextClause


@dataclass(frozen=True)
class TemporalCoordinate:
    """Where in the two clocks a read is anchored.

    Frozen, because a coordinate that can be mutated after a traversal has begun
    means two hops of the same walk can read different graphs.
    """

    #: When the fact was true in the business. None = today.
    valid_at: date | None = None
    #: When the Lake believed it. None = now (the live view).
    recorded_at: datetime | None = None
    #: Set when this coordinate came from a frozen version's pin, so the
    #: response can echo which graph it read and a client can prove it.
    product_version_id: Any | None = None

    def __post_init__(self) -> None:
        if self.recorded_at is not None:
            now = datetime.now(timezone.utc)
            at = self.recorded_at
            if at.tzinfo is None:
                at = at.replace(tzinfo=timezone.utc)
            if at > now:
                # A future record time is always a bug: the Lake cannot have
                # believed something it has not been told yet. Silently clamping
                # would hide the caller's error and return the live view.
                raise ValueError(
                    "recorded_at is in the future; the Lake cannot have believed "
                    "something before it was recorded"
                )

    @classmethod
    def live(cls) -> "TemporalCoordinate":
        return cls(valid_at=None, recorded_at=None)

    @property
    def is_live(self) -> bool:
        return self.valid_at is None and self.recorded_at is None

    @property
    def is_pinned(self) -> bool:
        return self.product_version_id is not None

    def echo(self) -> dict[str, Any]:
        """What the response carries back.

        Every response echoes the coordinate it resolved at, so a client can
        prove which graph produced its answer rather than inferring it from
        timing.
        """
        return {
            "valid_at": (self.valid_at or date.today()).isoformat(),
            "recorded_at": (
                self.recorded_at.isoformat() if self.recorded_at else "now"
            ),
            "product_version_id": (
                str(self.product_version_id) if self.product_version_id else None
            ),
            "live": self.is_live,
        }


def temporal_predicate(alias, coord: TemporalCoordinate) -> ColumnElement[bool]:
    """The **only** place a temporal filter is constructed.

    Emits exactly::

        recorded_from <= :recorded_at
        AND (recorded_to IS NULL OR recorded_to > :recorded_at)
        AND (effective_from IS NULL OR effective_from <= :valid_at)
        AND (effective_to   IS NULL OR effective_to   >  :valid_at)

    Note the asymmetry on valid time: ``effective_from`` and ``effective_to``
    are *nullable*, because a concept may be true for all time (a glossary
    definition) while a policy version is not. Treating NULL as "not yet in
    force" would make every undated concept invisible.
    """
    conds: list[ColumnElement[bool]] = []

    if coord.recorded_at is None:
        # The live view: the open record-time row.
        conds.append(alias.recorded_to.is_(None))
    else:
        conds.append(alias.recorded_from <= coord.recorded_at)
        conds.append(
            or_(alias.recorded_to.is_(None), alias.recorded_to > coord.recorded_at)
        )

    valid_at = coord.valid_at or date.today()
    conds.append(or_(alias.effective_from.is_(None), alias.effective_from <= valid_at))
    conds.append(or_(alias.effective_to.is_(None), alias.effective_to > valid_at))

    return and_(*conds)


def temporal_sql(table_alias: str, coord: TemporalCoordinate) -> tuple[str, dict[str, Any]]:
    """The same predicate as a SQL fragment, for the recursive CTE.

    ``impacted_by()`` is a ``WITH RECURSIVE`` query that the ORM cannot express,
    so it needs the text form — but it must produce **identical** semantics to
    :func:`temporal_predicate`, or blast radius would read a different graph
    from retrieval. Both are generated here for exactly that reason.
    """
    params: dict[str, Any] = {}
    parts: list[str] = []

    if coord.recorded_at is None:
        parts.append(f"{table_alias}.recorded_to IS NULL")
    else:
        parts.append(f"{table_alias}.recorded_from <= :rec_at")
        parts.append(
            f"({table_alias}.recorded_to IS NULL OR {table_alias}.recorded_to > :rec_at)"
        )
        params["rec_at"] = coord.recorded_at

    params["val_at"] = coord.valid_at or date.today()
    parts.append(
        f"({table_alias}.effective_from IS NULL OR {table_alias}.effective_from <= :val_at)"
    )
    parts.append(
        f"({table_alias}.effective_to IS NULL OR {table_alias}.effective_to > :val_at)"
    )

    return " AND ".join(parts), params


# --------------------------------------------------------------------------- #
#  Frozen-version pins
# --------------------------------------------------------------------------- #
_PIN_CACHE: dict[str, datetime] = {}


def resolve_pin(scoped, product_version_id) -> TemporalCoordinate:
    """Resolve a frozen version to its record-time coordinate.

    Cached with an **unbounded TTL**, which is correct by construction rather
    than optimistic: a frozen version's pin never changes. That is the whole
    point of freezing.
    """
    from sqlalchemy import text as sqltext

    key = str(product_version_id)
    if key in _PIN_CACHE:
        return TemporalCoordinate(
            recorded_at=_PIN_CACHE[key], product_version_id=product_version_id
        )

    row = scoped.session.execute(
        sqltext(
            """
            SELECT pinned_recorded_at, frozen_at, lake_tree_ref
            FROM helix_product_versions WHERE id = :id
            """
        ),
        {"id": product_version_id},
    ).first()

    if row is None:
        from ..errors import not_found

        raise not_found(message="No such product version.")

    pinned = row.pinned_recorded_at or row.frozen_at
    if pinned is None:
        # Not frozen yet: it reads the live Lake, which is correct for a
        # candidate still being assembled.
        return TemporalCoordinate.live()

    _PIN_CACHE[key] = pinned
    return TemporalCoordinate(recorded_at=pinned, product_version_id=product_version_id)


def coordinate_from_request(
    scoped,
    *,
    valid_at: date | None = None,
    recorded_at: datetime | None = None,
    product_version_id=None,
) -> TemporalCoordinate:
    """Build the coordinate for one request, refusing contradictions.

    A pin and an explicit ``recorded_at`` together is a **400**, not a
    precedence rule. Silently preferring one would mean a caller who believes
    they are reading history is reading the pin, or vice versa — and they would
    have no way to tell.
    """
    if product_version_id is not None and recorded_at is not None:
        from ..errors import conflicting_temporal_coordinate

        raise conflicting_temporal_coordinate()

    if product_version_id is not None:
        pinned = resolve_pin(scoped, product_version_id)
        return TemporalCoordinate(
            valid_at=valid_at,
            recorded_at=pinned.recorded_at,
            product_version_id=product_version_id,
        )

    return TemporalCoordinate(valid_at=valid_at, recorded_at=recorded_at)
