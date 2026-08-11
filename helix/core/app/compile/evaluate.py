"""Running one corpus through several representations and comparing the answers.

**Why this exists.** A pluggable compilation layer whose default is chosen by
argument is decoration. This measures, on the customer's own corpus, so the
default can move on evidence.

**What is honestly measurable, and what is not.**

With a *labelled* question set — each question naming the concept paths a good
answer must surface — we can score **MRR** and **precision@k**, and name a
winner. That is real accuracy against a stated expectation.

Without labels we can measure **latency** and **coverage** and nothing else. In
particular we do **not** score methods against each other's agreement: three
methods returning the same wrong concept is not evidence of correctness, and a
number derived that way would be worse than no number because it would look
like one.

So an unlabelled run reports latency, says accuracy was not measured, and
declines to name an accuracy winner. That refusal is the feature.
"""

from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from sqlalchemy import text as sqltext

from .registry import METHODS, MethodUnavailable

if TYPE_CHECKING:  # pragma: no cover
    from ..db.session import TenantSession

#: Cut-off for precision@k. Ten is the practical size of a context package —
#: scoring at 100 would flatter every method equally and measure nothing.
K = 10


@dataclass
class MethodScore:
    method: str
    #: Mean reciprocal rank over labelled questions. 1.0 = the expected concept
    #: was always first.
    mrr: float = 0.0
    precision_at_k: float = 0.0
    #: Questions that returned at least one result. Separate from accuracy: a
    #: method returning nothing is failing differently from one returning
    #: something wrong, and the two need different fixes.
    coverage: float = 0.0
    median_latency_ms: float = 0.0
    total_latency_ms: float = 0.0
    errors: list[str] = field(default_factory=list)
    per_question: list[dict[str, Any]] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "method": self.method,
            "mrr": round(self.mrr, 4),
            "precision_at_k": round(self.precision_at_k, 4),
            "coverage": round(self.coverage, 4),
            "median_latency_ms": round(self.median_latency_ms, 1),
            "total_latency_ms": round(self.total_latency_ms, 1),
            "errors": self.errors,
            "per_question": self.per_question,
        }


def _median(values: list[float]) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    mid = len(s) // 2
    return s[mid] if len(s) % 2 else (s[mid - 1] + s[mid]) / 2


def _normalise(path: str) -> str:
    """Compare paths without letting `.md` decide a match.

    `okf_files` returns `a/b.md`; `pg_edges` returns `a/b`. Scoring them as
    different concepts would hand the comparison to a file extension.
    """
    p = str(path or "").strip()
    return p[:-3] if p.endswith(".md") else p


def score_method(
    scoped: "TenantSession",
    method_key: str,
    *,
    lake_id: uuid.UUID,
    product_id: uuid.UUID | None,
    questions: list[dict[str, Any]],
) -> MethodScore:
    """Run every question through one method and score what came back."""
    out = MethodScore(method=method_key)
    method = METHODS[method_key]

    ranks: list[float] = []
    precisions: list[float] = []
    latencies: list[float] = []
    answered = 0

    for q in questions:
        expected = {_normalise(p) for p in (q.get("expected") or [])}
        started = time.perf_counter()
        try:
            hits = method.retrieve(
                scoped,
                lake_id=lake_id,
                product_id=product_id,
                question=q["question"],
                limit=K,
            )
        except MethodUnavailable as exc:
            out.errors.append(f"{exc.reason}")
            return out
        except Exception as exc:  # noqa: BLE001
            # One bad question must not void the whole comparison, but it is
            # recorded rather than swallowed — a method that throws on a third
            # of the set has not "scored lower", it has failed.
            out.errors.append(f"{q['question'][:48]}: {exc}")
            continue
        elapsed = (time.perf_counter() - started) * 1000
        latencies.append(elapsed)

        got = [_normalise(h.get("path", "")) for h in hits]
        if got:
            answered += 1

        entry: dict[str, Any] = {
            "question": q["question"],
            "returned": len(got),
            "latency_ms": round(elapsed, 1),
            "top": got[:3],
        }

        if expected:
            first = next((i + 1 for i, p in enumerate(got) if p in expected), None)
            rank = 1.0 / first if first else 0.0
            hit_count = len([p for p in got[:K] if p in expected])
            ranks.append(rank)
            precisions.append(hit_count / min(K, len(got)) if got else 0.0)
            entry |= {
                "expected": sorted(expected),
                "first_hit_rank": first,
                "reciprocal_rank": round(rank, 3),
            }

        out.per_question.append(entry)

    out.mrr = sum(ranks) / len(ranks) if ranks else 0.0
    out.precision_at_k = sum(precisions) / len(precisions) if precisions else 0.0
    out.coverage = answered / len(questions) if questions else 0.0
    out.median_latency_ms = _median(latencies)
    out.total_latency_ms = sum(latencies)
    return out


def run(
    scoped: "TenantSession",
    *,
    lake_id: uuid.UUID,
    product_id: uuid.UUID | None,
    method_keys: list[str] | None = None,
    persist: bool = True,
) -> dict[str, Any]:
    """Compare every available method over this scope's question set."""
    rows = scoped.session.execute(
        sqltext(
            "SELECT question, expected FROM helix_evaluation_questions "
            " WHERE lake_id = :l AND product_id IS NOT DISTINCT FROM :p "
            " ORDER BY created_at"
        ),
        {"l": lake_id, "p": product_id},
    ).mappings().all()
    questions = [{"question": r["question"], "expected": r["expected"] or []} for r in rows]

    if not questions:
        return {
            "ran": False,
            "reason": "No evaluation questions for this scope.",
            "remediation": (
                "Add questions with the concept paths a good answer should surface. "
                "Unlabelled questions still measure latency and coverage."
            ),
        }

    candidates = method_keys or sorted(METHODS)
    scores: dict[str, MethodScore] = {}
    skipped: dict[str, str] = {}
    for key in candidates:
        method = METHODS.get(key)
        if method is None:
            skipped[key] = "not registered"
            continue
        ok, why = method.available(scoped)
        if not ok:
            # Recorded, not silently dropped: "three methods compared" when one
            # could not run is a different claim from "four compared".
            skipped[key] = why or "unavailable"
            continue
        scores[key] = score_method(
            scoped, key, lake_id=lake_id, product_id=product_id, questions=questions
        )

    labelled = sum(1 for q in questions if q["expected"])
    usable = {k: s for k, s in scores.items() if not s.errors or s.per_question}

    if labelled and usable:
        metric = "mrr"
        winner = max(usable, key=lambda k: (usable[k].mrr, -usable[k].median_latency_ms))
        reason = None
        # A tie on accuracy is broken by latency, and that is said out loud
        # rather than left to look like an accuracy verdict.
        top = usable[winner].mrr
        if sum(1 for s in usable.values() if abs(s.mrr - top) < 1e-9) > 1:
            reason = (
                f"Tied on {metric}; broken by median latency. "
                "Treat the accuracy difference as unproven."
            )
    elif usable:
        metric = "latency_ms"
        winner = min(usable, key=lambda k: usable[k].median_latency_ms)
        reason = (
            "No question carried expected concepts, so accuracy was NOT measured. "
            "This winner is the fastest, which says nothing about answer quality. "
            "Label some questions to compare accuracy."
        )
    else:
        metric, winner, reason = "latency_ms", None, "No method could be evaluated."

    result = {
        "ran": True,
        "questions": len(questions),
        "labelled": labelled,
        "metric": metric,
        "winner": winner,
        "inconclusive_reason": reason,
        "skipped": skipped,
        "results": {k: s.as_dict() for k, s in scores.items()},
    }

    if persist:
        scoped.session.execute(
            sqltext(
                """
                INSERT INTO helix_method_evaluations
                    (org_id, lake_id, product_id, methods, questions, labelled,
                     metric, winner, results, inconclusive_reason, measured_by)
                VALUES (helix_current_org(), :l, :p, CAST(:m AS jsonb), :q, :lab,
                        :metric, :winner, CAST(:res AS jsonb), :why, :by)
                """
            ),
            {
                "l": lake_id, "p": product_id,
                "m": json.dumps(sorted(scores)),
                "q": len(questions), "lab": labelled,
                "metric": metric, "winner": winner,
                "res": json.dumps(result["results"]),
                "why": reason,
                "by": scoped.principal.user_id,
            },
        )

    return result
