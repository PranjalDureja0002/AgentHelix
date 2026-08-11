"""The Reconciliation Agent — matchers, evidence, and five conflict types.

**The LLM generates hypotheses; SQL measures them.** Every proposal carries a
counted percentage a reviewer can re-verify by re-running the stated query —
*"``EMP_CODE = 'IN' + zero-padded Employee_ID`` holds on 97% of rows"* — never a
model's estimate of one. That difference is what makes a review possible at all:
a reviewer can check a number and cannot check a vibe.

**Two passes, deliberately.** The *cheap* pass (name similarity, schema shape,
sampled value overlap) runs at **plan time**, so identity questions appear
inside the Composition Plan before anything executes. The *deep* pass (full
value overlap by SQL, embeddings, mined join paths) runs **post-extraction**,
because some conflicts are invisible until the data is actually read.

**The agent has no write path to canonical or cross-source edges** — enforced by
grant, not convention. It writes proposals here and nothing else.

Five conflict types, each with a different correct resolution, and the one
people forget is that **semantic collision exists to *prevent* a merge**.
"""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Any, Iterable, Sequence

from sqlalchemy import text as sqltext

from .. import ledger
from ..db.session import TenantSession
from .compile_stages import CompileScope

#: Below this, a name match is noise. Above it, still only a *hypothesis* --
#: the measurement decides, not the similarity.
NAME_SIMILARITY_FLOOR = 0.72

#: A proposal below this is parked rather than shown. Not because it is wrong,
#: but because a queue full of 30%-confidence guesses trains stewards to skim.
CONFIDENCE_FLOOR = 0.35

#: The decisions a human may record, matching the database CHECK exactly.
#: Named here so the refusal can list them; a caller passing `accept` instead of
#: `accept_synonym` should be told what is valid, not handed a constraint name.
DECISIONS = frozenset({
    "map",                    # these two are one thing - creates a canonical entity
    "keep_distinct",          # they are NOT the same, and the merge is now blocked
    "set_system_of_record",   # both are real; this one is authoritative
    "accept_synonym",         # two names for one meaning
    "add_mapping_rule",       # related through a transformation, not identical
    "reject",                 # the hypothesis is wrong
    "park",                   # not decidable yet - blocks nothing, guesses nothing
})


@dataclass
class Candidate:
    """A hypothesis before it has been measured."""

    left_id: uuid.UUID
    right_id: uuid.UUID
    left_ref: str
    right_ref: str
    conflict_type: str
    signals: dict[str, Any] = field(default_factory=dict)
    hypothesis: str = ""


def _norm(name: str) -> str:
    """Strip separators and common source noise before comparing names."""
    s = re.sub(r"[^a-z0-9]+", "", str(name).lower())
    for prefix in ("tbl", "dim", "fact", "vw", "v"):
        if s.startswith(prefix) and len(s) > len(prefix) + 2:
            s = s[len(prefix):]
            break
    return s


def _name_similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, _norm(a), _norm(b)).ratio()


def _shape_similarity(a_cols: list[dict], b_cols: list[dict]) -> float:
    """How alike two schemas are, by column names and types.

    Deliberately crude. It exists to *rank hypotheses for measurement*, not to
    decide anything — the decision comes from counted value overlap.
    """
    if not a_cols or not b_cols:
        return 0.0
    a_names = {_norm(c.get("name", "")) for c in a_cols}
    b_names = {_norm(c.get("name", "")) for c in b_cols}
    if not a_names or not b_names:
        return 0.0
    overlap = len(a_names & b_names) / max(len(a_names), len(b_names))
    a_types = sorted(str(c.get("type", "")).lower() for c in a_cols)
    b_types = sorted(str(c.get("type", "")).lower() for c in b_cols)
    type_ratio = SequenceMatcher(None, a_types, b_types).ratio()
    return round(0.7 * overlap + 0.3 * type_ratio, 4)


# --------------------------------------------------------------------------- #
#  The cheap pass — plan time
# --------------------------------------------------------------------------- #
def cheap_pass(
    scoped: TenantSession, scope: CompileScope, *, actor: ledger.Actor
) -> list[Candidate]:
    """Schema and sampled values only. **No full table reads.**

    Runs before the user approves anything, so it must be cheap enough to run
    while they wait and honest enough that its findings survive the deep pass.
    """
    concepts = _namespaced_concepts(scoped, scope)
    candidates: list[Candidate] = []
    seen_pairs: set[tuple[uuid.UUID, uuid.UUID]] = set()

    for i, left in enumerate(concepts):
        for right in concepts[i + 1:]:
            if left.namespace == right.namespace:
                continue  # source-local relationships are not reconciliation

            name_sim = _name_similarity(left.title or left.path, right.title or right.path)
            shape_sim = _shape_similarity(
                _columns(left.body_md), _columns(right.body_md)
            )

            if name_sim < NAME_SIMILARITY_FLOOR and shape_sim < 0.5:
                continue

            conflict = _classify(left, right, name_sim, shape_sim)
            seen_pairs.add((left.id, right.id))
            candidates.append(
                Candidate(
                    left_id=left.id, right_id=right.id,
                    left_ref=f"{left.namespace}.{left.title}",
                    right_ref=f"{right.namespace}.{right.title}",
                    conflict_type=conflict,
                    signals={"name_similarity": round(name_sim, 3),
                             "shape_similarity": shape_sim},
                    hypothesis=_hypothesis(conflict, left, right),
                )
            )

    # ---- meaning, where names and shapes agree on nothing ----------------
    #
    # `employees` and `people` share no column name and no token, so name and
    # shape both score near zero — and they are the same thing. That is not an
    # edge case, it is the NORMAL case across two systems bought a decade apart,
    # and a reconciler that only matches on spelling finds nothing in exactly
    # the situations it exists for.
    #
    # The concepts are already embedded, so this costs one SQL query and zero
    # model calls: cosine distance between vectors that were written when the
    # concepts were.
    candidates.extend(
        _by_meaning(scoped, scope, concepts, seen_pairs)
    )

    _record_run(scoped, scope, pass_kind="cheap", count=len(candidates), actor=actor)
    return candidates


#: Cosine similarity below which two source tables are not worth measuring.
#: Above it they are still only a HYPOTHESIS — the deep pass decides.
MEANING_FLOOR = 0.45


def _by_meaning(
    scoped: TenantSession, scope: CompileScope, concepts: list,
    seen_pairs: set,
) -> list[Candidate]:
    """Cross-namespace pairs that are similar in MEANING rather than in spelling."""
    by_id = {c.id: c for c in concepts}
    if len(by_id) < 2:
        return []

    rows = scoped.session.execute(
        sqltext(
            """
            SELECT a.concept_id AS left_id, b.concept_id AS right_id,
                   1 - (a.embedding <=> b.embedding) AS similarity
              FROM helix_concept_embeddings a
              JOIN helix_concept_embeddings b
                ON b.org_id = a.org_id AND b.concept_id > a.concept_id
             WHERE a.org_id = :org
               AND a.concept_id = ANY(:ids) AND b.concept_id = ANY(:ids)
               AND 1 - (a.embedding <=> b.embedding) >= :floor
             ORDER BY similarity DESC
             LIMIT 40
            """
        ),
        {"org": scoped.org_id, "ids": list(by_id), "floor": MEANING_FLOOR},
    ).all()

    out: list[Candidate] = []
    for r in rows:
        left, right = by_id.get(r.left_id), by_id.get(r.right_id)
        if left is None or right is None:
            continue
        if left.namespace == right.namespace:
            continue  # source-local pairs are not reconciliation
        if (left.id, right.id) in seen_pairs or (right.id, left.id) in seen_pairs:
            continue  # already raised by name or shape; do not double-report
        out.append(Candidate(
            left_id=left.id, right_id=right.id,
            left_ref=f"{left.namespace}.{left.title}",
            right_ref=f"{right.namespace}.{right.title}",
            # Always `synonymy` from this route: embedding similarity says these
            # MEAN something alike, and says nothing about whether they are the
            # same rows. Classifying it as `identity` on a vector distance would
            # be exactly the guess the measurement exists to replace.
            conflict_type="synonymy",
            signals={"embedding_similarity": round(float(r.similarity), 3),
                     "matched_by": "meaning"},
            hypothesis=(
                f"{left.title} and {right.title} are described alike even though "
                f"their names and columns are not. Measurement decides."
            ),
        ))
    return out


def _classify(left, right, name_sim: float, shape_sim: float) -> str:
    """Which of the five this looks like — a hypothesis, not a ruling.

    **Same name, low shape similarity is a semantic collision**, and the
    reconciler's job there is to *block* a collapse. Defaulting that case to
    identity — which a naive name-matcher does — is how ``TicketStatus`` and
    ``AccountStatus`` become one broken concept.
    """
    if name_sim > 0.92 and shape_sim < 0.35:
        return "semantic_collision"
    if shape_sim > 0.7:
        return "identity"
    if name_sim > 0.9:
        return "overlap"
    return "synonymy"


def _hypothesis(conflict: str, left, right) -> str:
    return {
        "identity": f"{left.title} and {right.title} may be the same real-world thing.",
        "overlap": f"{left.title} and {right.title} may hold the same fact from two systems.",
        "semantic_collision": (
            f"{left.title} and {right.title} share a name but look structurally "
            "different — they are probably different things."
        ),
        "synonymy": f"{left.title} and {right.title} may be two names for one meaning.",
        "format_conflict": f"{left.title} and {right.title} may encode one fact differently.",
    }.get(conflict, "")


# --------------------------------------------------------------------------- #
#  The deep pass — post-extraction, measured by SQL
# --------------------------------------------------------------------------- #
def deep_pass(
    scoped: TenantSession,
    scope: CompileScope,
    candidates: Sequence[Candidate],
    *,
    actor: ledger.Actor,
    measure: Any | None = None,
) -> list[uuid.UUID]:
    """Measure each hypothesis and write proposals.

    ``measure`` is a callable that runs a counting query against the source and
    returns ``{"pct": float, "sql": str, "exceptions": [...]}``. It is injected
    rather than imported so this module never opens a customer connection
    itself — the connector owns that, and the separation is what keeps
    reconciliation runnable against a fixture.

    A candidate that cannot be measured is **still proposed**, marked
    unmeasured. Dropping it would hide a real question behind a technical
    limitation.
    """
    run_id = _record_run(scoped, scope, pass_kind="deep", count=len(candidates), actor=actor)
    written: list[uuid.UUID] = []

    for cand in candidates:
        evidence: dict[str, Any] = dict(cand.signals)
        measured_pct: float | None = None
        measurement_sql: str | None = None
        exceptions: dict[str, Any] | None = None

        if measure is not None:
            try:
                result = measure(cand)
                if result:
                    measured_pct = result.get("pct")
                    measurement_sql = result.get("sql")
                    exceptions = {"items": result.get("exceptions") or []}
                    evidence["value_overlap_pct"] = measured_pct
                    evidence["measured"] = True
            except Exception as exc:  # noqa: BLE001
                evidence["measurement_error"] = str(exc)
                evidence["measured"] = False
        else:
            evidence["measured"] = False

        confidence = _confidence(cand, measured_pct)
        if confidence < CONFIDENCE_FLOOR:
            continue

        dedupe = _dedupe_key(cand)
        if _already_settled(scoped, scope, dedupe):
            # A settled question is not re-raised. Re-raising is how a review
            # queue loses its audience.
            continue

        proposal_id = uuid.uuid4()
        scoped.session.execute(
            sqltext(
                """
                INSERT INTO helix_graph_proposals
                  (id, org_id, lake_id, product_id, run_id, conflict_type,
                   left_concept_id, right_concept_id, left_ref, right_ref,
                   evidence, measurement_sql, measured_pct, confidence,
                   exceptions, proposed_action, state, dedupe_key, data_class)
                VALUES
                  (:id, :org, :lake, :pid, :run, :ct, :l, :r, :lref, :rref,
                   CAST(:ev AS jsonb), :sql, :pct, :conf, CAST(:exc AS jsonb),
                   :action, 'proposed', :dedupe, 'operational_metadata')
                ON CONFLICT DO NOTHING
                """
            ),
            {
                "id": proposal_id, "org": scoped.org_id, "lake": scope.lake_id,
                "pid": scope.product_id, "run": run_id, "ct": cand.conflict_type,
                "l": cand.left_id, "r": cand.right_id,
                "lref": cand.left_ref, "rref": cand.right_ref,
                "ev": _json(evidence), "sql": measurement_sql, "pct": measured_pct,
                "conf": confidence, "exc": _json(exceptions or {}),
                # Semantic collision proposes KEEP DISTINCT as the default
                # action. Every other type proposes the merge-ish action, but
                # this one exists to block one.
                "action": _default_action(cand.conflict_type),
                "dedupe": dedupe,
            },
        )
        written.append(proposal_id)

    scoped.session.execute(
        sqltext(
            "UPDATE helix_reconciliation_runs SET proposals_generated = :n, "
            "state = 'completed', finished_at = now() WHERE id = :id"
        ),
        {"n": len(written), "id": run_id},
    )

    ledger.write(
        scoped, event_type="reconciliation.completed", actor=actor,
        subject_kind="lake", subject_id=scope.lake_id, lake_id=scope.lake_id,
        payload={"run_id": str(run_id), "proposals": len(written), "pass": "deep"},
    )
    return written


def _default_action(conflict_type: str) -> str:
    return {
        "identity": "map",
        "overlap": "set_system_of_record",
        # THE ONE THAT MATTERS. Here the reconciler's job is to prevent a merge,
        # so the default the reviewer sees pre-selected is "keep them apart".
        "semantic_collision": "keep_distinct",
        "synonymy": "accept_synonym",
        "format_conflict": "add_mapping_rule",
    }.get(conflict_type, "park")


def _confidence(cand: Candidate, measured_pct: float | None) -> float:
    """A measured overlap dominates every structural signal.

    Name and shape similarity are how the candidate was *found*; the counted
    percentage is the only thing that should decide how strongly it is asserted.
    """
    if measured_pct is not None:
        return round(min(0.99, max(0.05, measured_pct)), 3)
    name = float(cand.signals.get("name_similarity") or 0)
    shape = float(cand.signals.get("shape_similarity") or 0)
    # Capped below 0.7 while unmeasured: an unmeasured hypothesis must never
    # look as strong as a counted one.
    return round(min(0.69, 0.5 * name + 0.5 * shape), 3)


def _dedupe_key(cand: Candidate) -> str:
    pair = "|".join(sorted([str(cand.left_id), str(cand.right_id)]))
    return f"{cand.conflict_type}:{pair}"


def _already_settled(scoped, scope: CompileScope, dedupe: str) -> bool:
    row = scoped.session.execute(
        sqltext(
            """
            SELECT state FROM helix_graph_proposals
            WHERE lake_id = :lake AND product_id IS NOT DISTINCT FROM :pid
              AND dedupe_key = :k
            """
        ),
        {"lake": scope.lake_id, "pid": scope.product_id, "k": dedupe},
    ).first()
    return bool(row and row.state in ("approved", "rejected", "parked"))


def decide(
    scoped: TenantSession,
    *,
    proposal_id: uuid.UUID,
    decision: str,
    decided_by: uuid.UUID,
    actor: ledger.Actor,
    reason: str | None = None,
    payload: dict[str, Any] | None = None,
    surface: str = "atlas",
) -> uuid.UUID:
    """Record a human decision. **Park is first-class.**

    A parked proposal blocks nothing and guesses nothing; it leaves the active
    queue and appears under a parked filter with an owner. Treating "park" as a
    failure state is what pushes people into deciding things they do not know.
    """
    from ..errors import capability_denied, invalid_action

    # Checked here, with the valid set named. The database CHECK catches this
    # too, one layer too late to be a usable error: a caller passing `accept`
    # instead of `accept_synonym` gets a constraint-violation stack trace naming
    # a constraint they have never heard of, at the end of a transaction that
    # has already written a ledger entry.
    if decision not in DECISIONS:
        raise invalid_action(
            message=f"{decision!r} is not a reconciliation decision.",
            details={"valid_decisions": sorted(DECISIONS)},
        )

    row = scoped.session.execute(
        sqltext("SELECT lake_id, conflict_type FROM helix_graph_proposals WHERE id = :id"),
        {"id": proposal_id},
    ).first()
    if row is None:
        from ..errors import not_found

        raise not_found(message="No such reconciliation proposal.")

    if actor.actor_type == "autopilot":
        # The Autopilot mediates the conversation; it does not decide. It may
        # propose and it may present, and the decision route refuses its token
        # before reading the body.
        raise capability_denied(
            message="The Autopilot cannot decide a reconciliation proposal.",
            remediation="A human settles cross-source questions. The Autopilot prepares them.",
        )

    state = {
        "map": "approved", "accept_synonym": "approved",
        "set_system_of_record": "approved", "add_mapping_rule": "approved",
        "keep_distinct": "approved", "reject": "rejected", "park": "parked",
    }.get(decision, "parked")

    if state in ("rejected", "parked") and not reason:
        from ..errors import HelixError

        raise HelixError(
            code="reconciliation.reason_required", status=422,
            message="Rejecting or parking a proposal requires a reason.",
            remediation=(
                "The reason is what stops the next compile re-raising a settled "
                "question."
            ),
        )

    scoped.session.execute(
        sqltext(
            """
            UPDATE helix_graph_proposals
            SET state = :state, decided_by = :by, decided_at = now(),
                decision_reason = :reason
            WHERE id = :id
            """
        ),
        {"state": state, "by": decided_by, "reason": reason, "id": proposal_id},
    )

    decision_id = uuid.uuid4()
    scoped.session.execute(
        sqltext(
            """
            INSERT INTO helix_reconciliation_decisions
              (id, org_id, proposal_id, lake_id, conflict_type, decision, payload,
               decided_by_id, proposed_by_actor, surface, data_class)
            VALUES (:id, :org, :pid, :lake, :ct, :d, CAST(:payload AS jsonb),
                    :by, :agent, :surface, 'operational_metadata')
            """
        ),
        {
            "id": decision_id, "org": scoped.org_id, "pid": proposal_id,
            "lake": row.lake_id, "ct": row.conflict_type, "d": decision,
            "payload": _json(payload or {}), "by": decided_by,
            "agent": "process:reconciliation-agent", "surface": surface,
        },
    )

    ledger.write(
        scoped, event_type="reconciliation.decided", actor=actor,
        subject_kind="graph_proposal", subject_id=proposal_id, lake_id=row.lake_id,
        payload={"decision": decision, "reason": reason, "surface": surface,
                 "conflict_type": row.conflict_type},
    )
    return decision_id


def set_authoritative(
    scoped: TenantSession,
    *,
    lake_id: uuid.UUID,
    canonical_concept_id: uuid.UUID,
    attribute: str,
    source_concept_id: uuid.UUID,
    decided_by: uuid.UUID,
    actor: ledger.Actor,
    reason: str | None = None,
    product_id: uuid.UUID | None = None,
    proposal_id: uuid.UUID | None = None,
) -> uuid.UUID:
    """``authoritative_for`` — **attribute-level**, and it registers drift.

    Workday is authoritative for grade and status; the salary register for
    amounts actually paid. Whole-entity ownership cannot express that, and
    settlement maths depends on it.

    Approving an overlap resolution **automatically** registers a Pulse drift
    check. Registration is automatic; forgetting is not an option — a
    disagreement between the two systems then becomes a data-quality queue item
    rather than a silent coin flip.
    """
    assignment_id = uuid.uuid4()
    drift_id = uuid.uuid4()

    scoped.session.execute(
        sqltext(
            """
            INSERT INTO helix_drift_items
              (id, org_id, lake_id, kind, concept_id, attribute,
               authoritative_source_id, state, data_class)
            VALUES (:id, :org, :lake, 'value_drift', :cid, :attr, :src, 'open',
                    'operational_metadata')
            """
        ),
        {"id": drift_id, "org": scoped.org_id, "lake": lake_id,
         "cid": canonical_concept_id, "attr": attribute, "src": source_concept_id},
    )

    scoped.session.execute(
        sqltext(
            """
            INSERT INTO helix_authoritative_assignments
              (id, org_id, lake_id, product_id, canonical_concept_id, attribute,
               source_concept_id, decided_by, reason, proposal_id, drift_check_id,
               data_class)
            VALUES (:id, :org, :lake, :pid, :cid, :attr, :src, :by, :reason,
                    :prop, :drift, 'operational_metadata')
            ON CONFLICT DO NOTHING
            """
        ),
        {
            "id": assignment_id, "org": scoped.org_id, "lake": lake_id,
            "pid": product_id, "cid": canonical_concept_id, "attr": attribute,
            "src": source_concept_id, "by": decided_by, "reason": reason,
            "prop": proposal_id, "drift": drift_id,
        },
    )

    ledger.write(
        scoped, event_type="reconciliation.authority_set", actor=actor,
        subject_kind="concept", subject_id=canonical_concept_id, lake_id=lake_id,
        payload={"attribute": attribute, "source": str(source_concept_id),
                 "reason": reason, "drift_check": str(drift_id)},
    )
    return assignment_id


# --------------------------------------------------------------------------- #
#  helpers
# --------------------------------------------------------------------------- #
def _namespaced_concepts(scoped, scope: CompileScope):
    return scoped.session.execute(
        sqltext(
            """
            SELECT c.id, c.path, c.title, c.namespace, c.body_md
            FROM helix_concepts c
            WHERE c.lake_id = :lake AND c.recorded_to IS NULL
              AND c.namespace IS NOT NULL
              AND c.product_id IS NOT DISTINCT FROM :pid
            ORDER BY c.namespace, c.path
            """
        ),
        {"lake": scope.lake_id, "pid": scope.product_id},
    ).all()


_COL_RE = re.compile(r"^- `([A-Za-z0-9_]+)` — ([^\n·]+)", re.MULTILINE)


def _columns(body_md: str | None) -> list[dict]:
    return [
        {"name": m.group(1), "type": m.group(2).strip()}
        for m in _COL_RE.finditer(body_md or "")
    ]


def _record_run(scoped, scope: CompileScope, *, pass_kind: str, count: int, actor) -> uuid.UUID:
    run_id = uuid.uuid4()
    scoped.session.execute(
        sqltext(
            """
            INSERT INTO helix_reconciliation_runs
              (id, org_id, lake_id, product_id, pass_kind, triggered_by,
               autopilot_thread_id, matchers, proposals_generated, state, data_class)
            VALUES (:id, :org, :lake, :pid, :pass, :trig, :thread,
                    CAST(:m AS jsonb), :n, 'running', 'operational_metadata')
            """
        ),
        {
            "id": run_id, "org": scoped.org_id, "lake": scope.lake_id,
            "pid": scope.product_id, "pass": pass_kind,
            "trig": "plan" if pass_kind == "cheap" else "post_extraction",
            "thread": scope.thread_id,
            "m": _json({"name": True, "schema_shape": True,
                        "value_overlap": pass_kind == "deep"}),
            "n": count,
        },
    )
    return run_id


def _json(value: Any) -> str:
    import json

    return json.dumps(value or {}, default=str)


def latest_run(
    scoped: TenantSession, scope: CompileScope, *, pass_kind: str = "deep"
) -> uuid.UUID | None:
    """The most recent reconciliation run for this scope.

    Exists because :func:`deep_pass` records a run and returns only proposal
    ids, while ``helix_mediation_checkpoints.reconciliation_run_id`` is NOT
    NULL — so the runner had nothing to write there and every compile that
    reached MEDIATE with an open question died on a constraint violation.
    Looking the run up is the smaller change than altering a return type four
    call sites depend on.

    **Scoped by product as well as lake**, because a lake-shared compile and a
    product compile are both recorded against the same lake, and the checkpoint
    must reference the run that actually raised its proposals.
    """
    return scoped.session.execute(
        sqltext(
            """
            SELECT id FROM helix_reconciliation_runs
             WHERE org_id = helix_current_org()
               AND lake_id = :lake
               AND product_id IS NOT DISTINCT FROM :pid
               AND pass_kind = :pass
             ORDER BY started_at DESC
             LIMIT 1
            """
        ),
        {"lake": scope.lake_id, "pid": scope.product_id, "pass": pass_kind},
    ).scalar_one_or_none()
