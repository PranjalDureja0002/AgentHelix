"""
The Policy Enforcement Point — one door, and everything passes through it.

Policy **at the door, not in the app**. The same product answers HR-full and
Manager-banded from one lake because the *grant* differs, not because two
applications were written. If masking lived in the caller then every new caller
would re-implement it, one of them would get it wrong, and that one would be the
incident.

Two halves, and they are separate because they answer different questions:

**Retrieval-time masking** — `Grant`, `MaskingPolicy` and `answer_envelope`,
used by `modes.py`. Decides whether this consumer may *read a concept* at all,
and shapes the answer contract every response carries.

**Request-time enforcement** — `authorise`, `apply_masking`, `sql_predicate`
and `record_call`. Decides whether the request should happen: grant, stage
pinning, quota, row filters, field masking, metering.

Order matters and is the argument. Quota is checked **before** work is done — a
429 issued after the model call has already cost exactly what the quota existed
to prevent. Row filters are injected into governed SQL **before** execution,
never applied to results afterwards, because filtering after the fact means the
rows were already read.

`redact` versus `generalize` is the distinction that matters most. Redacting a
salary hides it; generalising it to a band still answers *"is this within
policy?"* without disclosing the figure. A policy language with only "hide"
forces that choice to be all-or-nothing.
"""

from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import text as sqltext

from .identity import ConsumerDenied, ConsumerPrincipal

if TYPE_CHECKING:  # pragma: no cover
    from ..db.session import TenantSession


# ===========================================================================
#  Part 1 · Retrieval-time — what modes.py uses
# ===========================================================================
@dataclass
class Grant:
    """One consumer's permission to read one product, at one stage.

    Carries the lake because retrieval needs it, and the product version
    because every answer must be able to say which version produced it. An
    answer that cannot name its version cannot be audited when the version
    changes, which is exactly when somebody asks.
    """

    id: uuid.UUID
    product_id: uuid.UUID
    lake_id: uuid.UUID
    product_version_id: uuid.UUID | None = None
    stage: str = "prod"
    masking_policy: dict[str, Any] = field(default_factory=dict)
    row_filters: list[dict[str, Any]] = field(default_factory=list)
    scopes: list[str] = field(default_factory=list)


class MaskingPolicy:
    """Whether this consumer may read a concept, by sensitivity.

    A concept the consumer may not read becomes a **redaction stub**, never an
    omission: the id, title and sensitivity survive so the model knows a
    governing rule applies and the answer can say it could not read it. Silently
    dropping it would produce a confidently ungoverned answer, which is the one
    failure mode worse than refusing.
    """

    #: Least to most sensitive. A policy admitting a class admits everything
    #: below it, so `confidential` never silently leaves `pii` readable.
    _ORDER = ("public", "internal", "confidential", "pii")

    def __init__(self, policy: dict[str, Any] | None = None) -> None:
        self.policy = policy or {}
        self._max_sensitivity = str(self.policy.get("max_sensitivity", "internal"))
        self.field_rules: dict[str, str] = self.policy.get("fields", {}) or {}
        self.class_rules: dict[str, str] = self.policy.get("sensitivity", {}) or {}

    def may_read(self, node: Any) -> bool:
        sensitivity = str(getattr(node, "sensitivity", "internal") or "internal")
        try:
            allowed = self._ORDER.index(self._max_sensitivity)
            asked = self._ORDER.index(sensitivity)
        except ValueError:
            # An unrecognised class is treated as the MOST sensitive. Failing
            # open on a class nobody registered is how a new tag becomes a leak.
            return False
        return asked <= allowed

    def describe(self) -> str:
        return (f"reads up to {self._max_sensitivity}"
                + (f", {len(self.field_rules)} field rule(s)" if self.field_rules else ""))


def answer_envelope(
    *,
    answer: str | None,
    citations: list[dict[str, Any]],
    confidence: float | None,
    product_version: str | None,
    ledger_id: uuid.UUID | str | None,
    resolved_at: Any = None,
    policy_actions: list[str] | None = None,
    warnings: list[str] | None = None,
    lifecycle: dict[str, Any] | None = None,
    outcome: str = "answer",
    clarification: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """The answer contract every consumer parses.

    Three fields earn their place beyond the obvious:

    **`lifecycle`** — a retirement announced only by email is not a retirement.
    The consumer reading this is a machine and email is not its inbox, so the
    answer itself says it is on a clock. Successor-aware clients surface an
    upgrade prompt; everyone else at least logs it.

    **`policy_actions`** — a masked answer that does not disclose the masking
    looks like a complete answer, and a consumer will treat it as one.

    **`outcome`** — three values, not two. `clarification_needed` exists because
    a question ambiguous between *Annual Bonus* and *Joining Bonus* deserves a
    question back rather than a guess. A wrong answer costs trust; a good
    question earns it.
    """
    return {
        "outcome": outcome,
        "answer": answer,
        "citations": citations,
        "confidence": confidence,
        # The wire keeps `environment` even though the concept is now the
        # version STAGE: renaming a published response field breaks every
        # consumer that parses it. Prose says stage; the wire says environment.
        "product_version": product_version,
        "ledger_id": str(ledger_id) if ledger_id else None,
        "resolved_at": (resolved_at.isoformat()
                        if hasattr(resolved_at, "isoformat") else resolved_at),
        "policy_actions": policy_actions or [],
        "warnings": warnings or [],
        "lifecycle": lifecycle or {"state": "active"},
        **({"clarification": clarification} if clarification else {}),
    }


# ===========================================================================
#  Part 2 · Request-time — the door
# ===========================================================================
#: What a masking policy may do to a field.
ACTIONS = ("allow", "mask", "redact", "generalize", "deny")

#: Coarse on purpose. Bands fine enough to identify an individual are not
#: generalisation, they are a slower leak.
_BANDS = (
    (0, 500_000, "under 5L"),
    (500_000, 1_000_000, "5L-10L"),
    (1_000_000, 2_000_000, "10L-20L"),
    (2_000_000, 5_000_000, "20L-50L"),
    (5_000_000, None, "above 50L"),
)


@dataclass
class PolicyAction:
    """One thing the door did, recorded so the answer can disclose it."""

    action: str
    target: str
    reason: str

    def as_dict(self) -> dict[str, str]:
        return {"action": self.action, "target": self.target, "reason": self.reason}


@dataclass
class Decision:
    """The door's verdict, plus everything the answer must disclose."""

    allowed: bool
    grant: dict[str, Any] | None = None
    actions: list[PolicyAction] = field(default_factory=list)
    row_filters: list[dict[str, Any]] = field(default_factory=list)
    denial_code: str = ""
    denial_message: str = ""
    remediation: str = ""
    retry_after_seconds: int | None = None

    def as_grant(self) -> Grant:
        """The Decision's grant, as the object `modes.py` consumes."""
        g = self.grant or {}
        return Grant(
            id=g["id"], product_id=g["product_id"], lake_id=g["lake_id"],
            product_version_id=g.get("product_version_id"),
            stage=g.get("stage", "prod"),
            masking_policy=g.get("masking_policy") or {},
            row_filters=g.get("row_filters") or [],
            scopes=list(g.get("scopes") or []),
        )


def authorise(
    scoped: "TenantSession",
    principal: ConsumerPrincipal,
    *,
    product_id: uuid.UUID,
    scope: str,
    stage: str | None = None,
) -> Decision:
    """Run the door. Returns a Decision; never raises for a policy refusal.

    Refusals come back as data because the caller must ledger them either way,
    and an exception path that skips the ledger is how refusals become
    invisible — the opposite of what a refusal is for.
    """
    principal.require(scope)

    grant = principal.grant_for(product_id)
    if grant is None:
        return Decision(
            allowed=False,
            denial_code="consumption.no_grant",
            denial_message="This consumer holds no grant for that product.",
            remediation=(
                "Possession of an endpoint URL grants nothing — identity plus a "
                "grant does. Request access through the product's owner."
            ),
        )

    # Stage pinning, before a single row is fetched. A Prod token that could
    # touch a Test version would leak candidate content into production
    # answers, and no downstream filtering un-reads it.
    wanted = stage or principal.stage
    if grant.get("stage") != wanted:
        return Decision(
            allowed=False,
            denial_code="consumption.stage_mismatch",
            denial_message=(
                f"This grant reads {grant.get('stage')} and the request asked "
                f"for {wanted}."
            ),
            remediation=(
                "Stage pinning is structural: a Test token cannot reach Prod "
                "and a Prod token cannot reach a candidate."
            ),
        )

    expires = grant.get("expires_at")
    if expires and expires <= datetime.now(UTC):
        return Decision(
            allowed=False,
            denial_code="consumption.grant_expired",
            denial_message="This grant has expired.",
            remediation="Ask the product owner to renew it. A grant on a "
                        "deprecated product cannot be renewed past its sunset.",
        )

    used, cap = _quota(scoped, principal, grant)
    if cap is not None and used >= cap:
        return Decision(
            allowed=False,
            denial_code="consumption.quota_exceeded",
            denial_message=f"Daily quota of {cap} calls is exhausted ({used} used).",
            remediation="The quota resets at midnight UTC.",
            retry_after_seconds=_seconds_to_midnight(),
        )

    actions: list[PolicyAction] = []
    filters = list(grant.get("row_filters") or [])
    for f in filters:
        actions.append(PolicyAction(
            "row_filter",
            f"{f.get('field')} {f.get('op', '=')} {f.get('value')}",
            "Applied to governed SQL before execution, never to results after.",
        ))

    return Decision(allowed=True, grant=grant, actions=actions, row_filters=filters)


def apply_masking(
    payload: Any, policy: dict[str, Any], *, actions: list[PolicyAction]
) -> Any:
    """Mask a payload's sensitive fields, recording every action taken.

    Walks the structure rather than stringifying it: a regex over serialised
    JSON would miss a salary nested three levels down and would corrupt any
    string that merely resembled one.
    """
    if not policy:
        return payload

    field_rules: dict[str, str] = policy.get("fields", {}) or {}
    class_rules: dict[str, str] = policy.get("sensitivity", {}) or {}

    def rule_for(key: str) -> str | None:
        if key in field_rules:
            return field_rules[key]
        for pattern, action in field_rules.items():
            if pattern.startswith("~") and re.search(pattern[1:], key, re.I):
                return action
        return None

    def walk(node: Any, path: str = "") -> Any:
        if isinstance(node, dict):
            out: dict[str, Any] = {}
            for k, v in node.items():
                here = f"{path}.{k}" if path else k
                action = rule_for(k)
                # A field's own sensitivity tag beats a name match: the tag is a
                # decision somebody made, the name match is a guess.
                if isinstance(v, dict) and v.get("sensitivity") in class_rules:
                    action = class_rules[v["sensitivity"]]
                out[k] = (_apply(action, v, here, actions)
                          if action and action != "allow" else walk(v, here))
            return out
        if isinstance(node, list):
            return [walk(v, f"{path}[{i}]") for i, v in enumerate(node)]
        return node

    return walk(payload)


def _apply(action: str, value: Any, path: str, actions: list[PolicyAction]) -> Any:
    if action == "redact":
        actions.append(PolicyAction("redact", path, "Removed for this consumer."))
        return "[redacted]"
    if action == "mask":
        text = str(value)
        # Last four kept: enough to reconcile against a record the consumer
        # already holds, useless for identifying anyone who does not.
        shown = text[-4:] if len(text) > 4 else ""
        actions.append(PolicyAction("mask", path, "Partially hidden."))
        return f"{'*' * max(4, len(text) - 4)}{shown}"
    if action == "generalize":
        actions.append(PolicyAction(
            "generalize", path,
            "Reported as a band. The exact figure is not disclosed, but the "
            "band still answers whether it is within policy."))
        return _band(value)
    if action == "deny":
        actions.append(PolicyAction("deny", path, "Not available under this grant."))
        return None
    return value


def _band(value: Any) -> str:
    try:
        n = float(value)
    except (TypeError, ValueError):
        return "[generalized]"
    for low, high, label in _BANDS:
        if n >= low and (high is None or n < high):
            return label
    return "[generalized]"


def sql_predicate(filters: list[dict[str, Any]]) -> tuple[str, dict[str, Any]]:
    """Turn attribute rules into a parameterised predicate.

    Attribute rules rather than a policy DSL, deliberately: real tenants express
    "region = EU" and "department in mine", and a DSL powerful enough to need a
    parser needs a security review of its own.

    Values are **bound**, never interpolated. A filter we cannot express safely
    raises rather than silently becoming no filter at all — the failure mode
    where a row filter quietly disappears is the one that discloses everything.
    """
    if not filters:
        return "", {}

    ops = {"=": "=", "!=": "<>", ">": ">", ">=": ">=", "<": "<", "<=": "<=",
           "in": "IN", "not_in": "NOT IN"}
    clauses: list[str] = []
    params: dict[str, Any] = {}

    for i, f in enumerate(filters):
        name = str(f.get("field", ""))
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,62}", name):
            raise ConsumerDenied(
                "consumption.bad_row_filter",
                f"Row filter names an unusable column {name!r}.",
                "No data is returned rather than unfiltered data being returned.",
            )
        op = ops.get(str(f.get("op", "=")).lower())
        if op is None:
            raise ConsumerDenied(
                "consumption.bad_row_filter",
                f"Row filter uses an unsupported operator {f.get('op')!r}.",
                f"Supported: {', '.join(sorted(ops))}.",
            )
        key = f"rf_{i}"
        params[key] = f.get("value")
        clauses.append(
            f'"{name}" {op} (SELECT unnest(CAST(:{key} AS text[])))'
            if op in ("IN", "NOT IN") else f'"{name}" {op} :{key}'
        )

    return " AND ".join(clauses), params


# ---------------------------------------------------------------------------
#  Metering
# ---------------------------------------------------------------------------
def _quota(
    scoped: "TenantSession", principal: ConsumerPrincipal, grant: dict[str, Any]
) -> tuple[int, int | None]:
    cap = grant.get("quota_per_day")
    if cap is None:
        return 0, None
    used = scoped.session.execute(
        sqltext(
            """
            SELECT count(*) FROM helix_consumption_calls
             WHERE org_id = :org AND service_account_id = :sa
               AND created_at >= date_trunc('day', now())
               AND outcome <> 'rate_limited'
            """
        ),
        {"org": principal.org_id, "sa": principal.service_account_id},
    ).scalar()
    return int(used or 0), int(cap)


def _seconds_to_midnight() -> int:
    now = datetime.now(UTC)
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return int((midnight.timestamp() + 86_400) - now.timestamp())


def record_call(
    scoped: "TenantSession",
    principal: ConsumerPrincipal,
    *,
    surface: str,
    operation: str,
    outcome: str,
    product_id: uuid.UUID | None = None,
    grant_id: uuid.UUID | None = None,
    latency_ms: int | None = None,
    actions: list[PolicyAction] | None = None,
    ledger_entry_id: uuid.UUID | None = None,
) -> uuid.UUID:
    """Record every call, whatever happened.

    Including refusals — a refused call is exactly the one an auditor asks
    about, and a metering table containing only successes cannot answer "was
    this ever attempted?".
    """
    call_id = uuid.uuid4()
    scoped.session.execute(
        sqltext(
            """
            INSERT INTO helix_consumption_calls
                (id, org_id, service_account_id, grant_id, product_id, surface,
                 operation, stage, outcome, latency_ms, policy_actions,
                 ledger_entry_id)
            VALUES (:id, :org, :sa, :grant, :product, :surface, :op, :stage,
                    :outcome, :ms, CAST(:actions AS jsonb), :ledger)
            """
        ),
        {"id": call_id, "org": principal.org_id,
         "sa": principal.service_account_id, "grant": grant_id,
         "product": product_id, "surface": surface, "op": operation,
         "stage": principal.stage, "outcome": outcome, "ms": latency_ms,
         "actions": json.dumps([a.as_dict() for a in (actions or [])]),
         "ledger": ledger_entry_id},
    )
    return call_id
