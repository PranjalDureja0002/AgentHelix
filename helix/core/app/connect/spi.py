"""The connector SPI — one contract, every source.

**The addressable market equals the set of sources the platform can honestly
connect**, so the framework owns everything that is not source logic:
scheduling, retries, rate-limit budgets, checkpointing, structured logs and
metrics. Writing a connector means writing source logic only.

Two things here are security boundaries rather than conveniences, and both are
easy to erode by being helpful:

**``discover()`` vs ``profile()``.** Discovery returns table and column *names*,
types and relationships — control plane. Profiling returns row counts, distinct
values and samples — **data plane**, requiring the same elevation as reading a
concept. A discovery call that returns samples leaks business content to admins
who are explicitly blocked from reading concepts, and *a table named
``layoff_candidates_2026`` is a disclosure with zero rows attached.*

**Capability flags, not promises.** A connector declares what it truly supports
and the UI reflects it honestly. ``deletes_detectable`` is the flag teams forget
and the one that silently corrupts a lake: without it, deleted source rows stay
in the graph forever and every downstream count is quietly wrong.
"""
from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Iterable, Protocol


@dataclass(frozen=True)
class Capabilities:
    """What a connector **truly** supports. Absence is not a soft no."""

    incremental: bool = False
    change_feed: bool = False
    pushdown: bool = False
    schema_evolution: bool = False
    #: The flag teams forget. False means deletions are invisible, so the lake
    #: will drift upward forever and nobody will notice until a count is
    #: challenged. The UI must say so rather than implying completeness.
    deletes_detectable: bool = False
    #: The highest capture tier this source and its owner allow.
    capture_tier: str = "T5"

    def as_dict(self) -> dict[str, Any]:
        return {
            "incremental": self.incremental, "change_feed": self.change_feed,
            "pushdown": self.pushdown, "schema_evolution": self.schema_evolution,
            "deletes_detectable": self.deletes_detectable,
            "capture_tier": self.capture_tier,
        }

    def freshness_label(self) -> str:
        """What the UI shows. **No fake "live" badges.**

        Freshness honesty is a feature: auditors and buyers reward it, and a
        "live" badge over a daily snapshot destroys trust the moment it is
        discovered.
        """
        return {
            "T1": "live · log-based, <1 min",
            "T2": "live · trigger-based, seconds",
            "T3": "live · webhook, seconds",
            "T4": "polled · minutes to hours",
            "T5": "daily snapshot · diffed on read",
            "T6": "event-driven · document changes",
        }.get(self.capture_tier, "unknown")


@dataclass
class AuthMethod:
    """Auth is **method-first, not field-first**.

    Every source offers between three and eleven auth methods with *disjoint*
    credential field sets. A flat ``host/username/password`` form does not
    survive contact with workload identity federation — and at several sources
    password auth is simply unavailable at the enterprises we most want to sell
    to. The flow is: pick source type → pick auth METHOD → render the field set
    for THAT method.
    """

    key: str
    label: str
    fields: list[dict[str, Any]]
    secretless: bool = False


@dataclass
class DiscoveredObject:
    """Structure only. No values, no counts beyond an estimate."""

    object_kind: str
    object_name: str
    schema_name: str | None = None
    columns: list[dict[str, Any]] = field(default_factory=list)
    declared_foreign_keys: list[dict[str, Any]] = field(default_factory=list)
    row_count_estimate: int | None = None


@dataclass
class ProfileResult:
    """Data plane. Bounded and **masked before anything sees it**."""

    object_name: str
    column_name: str | None
    row_count: int | None = None
    distinct_count: int | None = None
    null_fraction: float | None = None
    sample_values: list[Any] = field(default_factory=list)
    masked: bool = True


@dataclass
class TestResult:
    ok: bool
    detail: str = ""
    #: Read-only comes from the GRANT on the technical user, not from an OAuth
    #: scope -- no source in the catalogue enforces read-only through a scope,
    #: with the single exception of Microsoft Graph and Google Workspace. The
    #: connector's job is to generate and VERIFY that grant, not to assume the
    #: token constrains it.
    read_only_verified: bool = False
    permitted_operations: list[str] = field(default_factory=lambda: ["select"])
    grant_script: str | None = None


@dataclass
class HealthResult:
    reachable: bool
    latency_ms: float | None = None
    quota_remaining: int | None = None
    credential_expires_at: datetime | None = None
    detail: str = ""


class Connector(ABC):
    """The contract every source implements."""

    kind: str = "generic"
    version: str = "0.1.0"

    @abstractmethod
    def capabilities(self) -> Capabilities: ...

    @abstractmethod
    def auth_methods(self) -> list[AuthMethod]: ...

    @abstractmethod
    def test(self, config: dict[str, Any]) -> TestResult:
        """Reachability, permission, and **read-only verification**."""

    @abstractmethod
    def discover(self, config: dict[str, Any]) -> list[DiscoveredObject]:
        """STRUCTURE ONLY. Control plane."""

    @abstractmethod
    def profile(
        self, config: dict[str, Any], *, objects: Iterable[str], sample_limit: int = 20
    ) -> list[ProfileResult]:
        """Row counts, distinct values, samples. **DATA PLANE.**"""

    @abstractmethod
    def read(self, config: dict[str, Any], spec: dict[str, Any]) -> Iterable[dict[str, Any]]:
        """Full or incremental extraction, cursor-aware."""

    def capture(self, config: dict[str, Any], cursor: str | None) -> Iterable[dict[str, Any]]:
        """Change feed, if any. Default: none, and the tier says so."""
        return []

    @abstractmethod
    def health(self, config: dict[str, Any]) -> HealthResult: ...

    def generate_grant_script(self, config: dict[str, Any]) -> str:
        """The DDL the customer's DBA runs.

        **We do not ask a customer to "create a read-only user" — we hand them
        the exact DDL**, and that script always includes the FUTURE/DEFAULT
        clause. A point-in-time grant works on day 1 and silently misses every
        table created afterwards, which presents months later as "the connector
        stopped seeing new tables" and is nearly impossible to diagnose from the
        symptom.
        """
        return ""


# --------------------------------------------------------------------------- #
#  Framework-owned behaviour — not per connector
# --------------------------------------------------------------------------- #
class SilentFailure(Exception):
    """Raised for the two universal silent-failure modes.

    Both are handled here rather than per connector, because both look like
    success and a connector author will not think to check for them.
    """


def check_discovery_result(objects: list[DiscoveredObject], *, source_name: str) -> None:
    """**Permission-filtered catalogues return empty, not an error.**

    ``information_schema``, ``sys.*``, ``ALL_*``, ``SYS.*``, Teradata ``VX``
    views — all return **zero rows** when the grant is missing, which is
    indistinguishable from "this database is empty". Reporting that as a
    successful connection is how a lake gets built over nothing.
    """
    if not objects:
        raise SilentFailure(
            f"0 objects discovered on {source_name!r} — verify metadata grants. "
            "A permission-filtered catalogue returns an empty result rather than "
            "an error, so this is far more likely to be a missing GRANT than an "
            "empty database."
        )


def diff_schema(
    previous: list[dict[str, Any]], current: list[DiscoveredObject]
) -> list[dict[str, Any]]:
    """``discover()`` diffed against the last snapshot.

    **Additive changes flow to Pulse; breaking changes pause dependent syncs and
    open a Reviewer task** rather than silently corrupting the lake. A dropped
    column that flows through unnoticed turns every metric built on it into a
    number that is wrong in a way nothing reports.
    """
    prev_by_name = {o["object_name"]: o for o in previous}
    cur_by_name = {o.object_name: o for o in current}
    events: list[dict[str, Any]] = []

    for name, obj in cur_by_name.items():
        if name not in prev_by_name:
            events.append({"change_kind": "object_added", "object_name": name,
                           "breaking": False})
            continue

        prev_cols = {c["name"]: c for c in (prev_by_name[name].get("columns") or [])}
        cur_cols = {c["name"]: c for c in obj.columns}

        for col in cur_cols.keys() - prev_cols.keys():
            events.append({"change_kind": "column_added", "object_name": name,
                           "detail": {"column": col}, "breaking": False})

        for col in prev_cols.keys() - cur_cols.keys():
            events.append({"change_kind": "column_removed", "object_name": name,
                           "detail": {"column": col}, "breaking": True})

        for col in prev_cols.keys() & cur_cols.keys():
            if prev_cols[col].get("type") != cur_cols[col].get("type"):
                events.append({
                    "change_kind": "column_retyped", "object_name": name,
                    "detail": {"column": col, "from": prev_cols[col].get("type"),
                               "to": cur_cols[col].get("type")},
                    # A retype is breaking: a metric that summed an integer now
                    # sums something else, and the query may still succeed.
                    "breaking": True,
                })

    for name in prev_by_name.keys() - cur_by_name.keys():
        events.append({"change_kind": "object_removed", "object_name": name,
                       "breaking": True})

    return events


#: PII classification at DISCOVER time, by name pattern and type. Surfaced for
#: steward confirmation rather than applied silently -- a wrong auto-tag that
#: nobody sees is as bad as no tag, because it is trusted.
PII_PATTERNS: list[tuple[str, str]] = [
    (r"aadhaar|aadhar|\bpan\b|\bssn\b|\bnino\b|national_?id", "pii"),
    (r"e?mail", "pii"),
    (r"phone|mobile|contact_?no", "pii"),
    (r"\bdob\b|date_?of_?birth|birth_?date", "pii"),
    (r"salary|compensation|ctc|basic_?pay|gross_?pay", "confidential"),
    (r"bank|iban|account_?no|ifsc|routing", "confidential"),
    (r"card_?no|credit_?card|pan_?number", "pii"),
    (r"passport|visa_?no|driving_?licen[cs]e", "pii"),
    (r"address|postcode|zip_?code|pincode", "pii"),
]


def classify_columns(obj: DiscoveredObject) -> tuple[str | None, list[dict[str, Any]]]:
    """Suggest a sensitivity for an object from its column names.

    Returns the **strongest** suggestion plus the evidence, so the steward sees
    *why* rather than being asked to trust a label.
    """
    import re

    hits: list[dict[str, Any]] = []
    strongest: str | None = None

    for col in obj.columns:
        name = str(col.get("name", "")).lower()
        for pattern, level in PII_PATTERNS:
            if re.search(pattern, name):
                hits.append({"column": col.get("name"), "matched": pattern, "level": level})
                if level == "pii" or strongest is None:
                    strongest = level if level == "pii" else (strongest or level)
                break

    return strongest, hits


def normalise_query_text(sql: str) -> str:
    """Strip literals **before anything is persisted**.

    Mining query history is how the strongest join evidence is found — somebody
    already joined these tables in anger. But raw query text contains literal
    values from ``WHERE`` clauses: ``WHERE national_id = '...'``,
    ``WHERE salary > ...``. **Mining without normalisation is a PII exposure**,
    and it bypasses the discover/profile split by the back door.

    ``pg_stat_statements`` normalises by design; Snowflake, Databricks, BigQuery
    and Redshift do not and hand back raw text. So normalisation happens here,
    at read time, before the value ever reaches a concept or a log line.
    """
    import re

    out = re.sub(r"'(?:[^']|'')*'", "?", sql)
    out = re.sub(r"\b\d+(?:\.\d+)?\b", "?", out)
    out = re.sub(r"\s+", " ", out)
    return out.strip()
