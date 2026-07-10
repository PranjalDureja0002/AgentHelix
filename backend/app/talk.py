"""Talk-to-Data — the governed question→answer pipeline.

For each question:
  1. compile the product's briefing pack (approved metrics + rules + anti-patterns)
  2. route: prefer an APPROVED Metric concept's governed SQL; else Gemini free-form
     SQL constrained to the briefing; else explain what can be answered
  3. gate: unapproved metric → refused; confidential metric + unentitled role → masked
  4. Anti-Pattern Shield checks the SQL BEFORE execution
  5. execute read-only against the SOURCE db (never copies data)
  6. synthesize an answer (Gemini if available, else a deterministic formatter)
  7. write an immutable Decision Ledger entry — always
"""
from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy import text as sqltext
from sqlalchemy.orm import Session

from . import llm, models
from .compiler import _concepts_for, compile_product
from .db import get_source_engine
from .llm import provider
from .shield import check_sql

# roles allowed to see confidential/PII metrics (stand-in for fine-grained entitlements)
_ENTITLED = {models.Role.ADMIN, models.Role.OWNER, models.Role.CREATOR, models.Role.STEWARD}
_WORD = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> set[str]:
    return set(_WORD.findall((text or "").lower()))


def _match_metric(question: str, metrics: list[dict]) -> tuple[dict | None, int]:
    q = _tokens(question)
    best, best_score = None, 0
    for m in metrics:
        toks = _tokens(f"{m.get('title', '')} {m.get('description', '')} {' '.join(m.get('tags', []))}")
        score = len(q & toks)
        if "headcount" in q and "headcount" in toks:
            score += 3
        if (q & {"salary", "pay", "compensation", "comp"}) and (toks & {"salary", "compensation"}):
            score += 3
        if "attrition" in q and "attrition" in toks:
            score += 3
        if score > best_score:
            best, best_score = m, score
    # require a strong signal — weak single-token overlaps fall through to
    # governed free-form SQL rather than (mis)routing to an unrelated metric
    return (best, best_score) if best_score >= 2 else (None, 0)


def _jsonify(rows: list[list]) -> list[list]:
    def cell(v):
        return v if isinstance(v, (int, float, str, bool, type(None))) else str(v)

    return [[cell(v) for v in r] for r in rows]


def _format_rows(question: str, columns: list[str], rows: list[list]) -> str:
    if not rows:
        return "The query returned no rows."
    if len(rows) == 1 and len(columns) == 1:
        return f"{columns[0].replace('_', ' ').title()}: {rows[0][0]}."
    head = rows[:12]
    lines = [", ".join(f"{c}={r[i]}" for i, c in enumerate(columns)) for r in head]
    more = f" (+{len(rows) - len(head)} more rows)" if len(rows) > len(head) else ""
    return f"{len(rows)} rows{more}:\n" + "\n".join(lines)


def answer_question(db: Session, question: str, product: models.ContextProduct,
                    user: models.User, engine=None, gate_unapproved: bool = True) -> dict:
    bundle = db.get(models.Bundle, product.bundle_id)
    briefing = compile_product(db, product)
    metrics = briefing["metrics"]
    ap_rows = list(db.scalars(
        select(models.AntiPattern).where(models.AntiPattern.bundle_id == product.bundle_id)
    ).all())

    state = {
        "answer": None, "sql": None, "source": None, "confidence": 0.0,
        "retrieved": [], "evidence": [], "blocked": False, "masked": False,
        "outcome": "answered", "violations": [], "columns": None, "rows": None,
        "token_estimate": briefing["token_estimate"],
    }

    def finish() -> dict:
        led = models.DecisionLedger(
            workspace_id=bundle.workspace_id if bundle else None,
            product_id=product.id, consumer=user.email, question=question,
            retrieved=state["retrieved"], generated_sql=state["sql"], answer=state["answer"],
            evidence=state["evidence"], confidence=state["confidence"],
            blocked_by_shield=state["blocked"], outcome=state["outcome"],
        )
        db.add(led)
        db.commit()
        db.refresh(led)
        state["ledger_id"] = led.id
        return state

    metric, score = _match_metric(question, metrics)
    # external consumers fall through to governed free-form SQL on unapproved metrics
    if metric and metric["status"] != models.ConceptStatus.APPROVED and not gate_unapproved:
        metric = None
    if metric:
        state["retrieved"] = [metric["path"]]
        state["evidence"] = [{"concept": metric["path"], "title": metric["title"]}]
        if metric["status"] != models.ConceptStatus.APPROVED:
            state["outcome"] = "gated_unapproved"
            state["confidence"] = 0.3
            state["answer"] = (
                f"'{metric['title']}' can't be served yet — its definition is "
                f"'{metric['status']}' and awaits domain-owner sign-off."
            )
            return finish()
        if metric["sensitivity"] in ("confidential", "pii") and user.role not in _ENTITLED:
            state["outcome"] = "masked_sensitivity"
            state["masked"] = True
            state["confidence"] = 0.5
            state["answer"] = (
                f"'{metric['title']}' is {metric['sensitivity']} data. Your role "
                f"('{user.role}') lacks the entitlement to view it — request access from the data steward."
            )
            return finish()
        state["sql"] = metric.get("sql")
        state["source"] = f"approved_metric:{metric['path']}"
        state["confidence"] = 0.9

    if state["sql"] is None:
        gen = llm.generate_sql(question, briefing["briefing_text"])
        if gen:
            state["sql"] = gen
            state["source"] = "gemini"
            state["confidence"] = 0.6

    if state["sql"] is None:
        answerable = [m["title"] for m in metrics
                      if m["status"] == models.ConceptStatus.APPROVED and m.get("sql")]
        state["outcome"] = "no_match"
        state["confidence"] = 0.2
        state["answer"] = (
            "I can answer these governed metrics: " + ", ".join(answerable) + "."
            + ("" if llm.gemini_available() else " (Set GEMINI_API_KEY for free-form questions.)")
        )
        return finish()

    shield = check_sql(state["sql"], question, ap_rows)
    if not shield["allowed"]:
        state["blocked"] = True
        state["outcome"] = "blocked_by_shield"
        state["violations"] = shield["violations"]
        state["answer"] = "Blocked by the Anti-Pattern Shield: " + "; ".join(shield["violations"])
        return finish()

    try:
        with (engine or get_source_engine()).connect() as conn:
            res = conn.execute(sqltext(state["sql"]))
            columns = list(res.keys())
            rows = [list(r) for r in res.fetchall()]
    except Exception as exc:  # noqa: BLE001
        state["outcome"] = "sql_error"
        state["answer"] = f"The governed query could not be executed: {exc}"
        return finish()

    state["columns"] = columns
    state["rows"] = _jsonify(rows[:200])
    state["answer"] = llm.synthesize(question, columns, _jsonify(rows)) or _format_rows(question, columns, rows)
    return finish()


# --------------------------------------------------------------------------- #
#  Grounded answer + LLM-as-judge — used by golden tests so they exercise the
#  SAME behavior an external agent gets (documents + governed data, not SQL only).
# --------------------------------------------------------------------------- #
def _retrieve_concepts(db: Session, product: models.ContextProduct, question: str, k: int = 3) -> list[models.Concept]:
    qt = _tokens(question)
    scored: list[tuple[int, models.Concept]] = []
    for c in _concepts_for(db, product):
        if getattr(c, "is_stub", False):
            continue
        toks = _tokens(f"{c.title} {c.description} {' '.join(c.tags or [])} {c.body}")
        s = len(qt & toks)
        if c.title and (qt & _tokens(c.title)):
            s += 3
        if s > 0:
            scored.append((s, c))
    scored.sort(key=lambda x: -x[0])
    return [c for _, c in scored[:k]]


def answer_grounded(db: Session, question: str, product: models.ContextProduct,
                    user: models.User, engine=None) -> dict:
    """Full grounded answer: governed SQL data (if any) + retrieved OKF concepts
    (including policy documents) synthesized by the LLM — mirrors the copilot."""
    data = answer_question(db, question, product, user, engine=engine, gate_unapproved=False)
    concepts = _retrieve_concepts(db, product, question, k=3)
    ctx = [f"## {c.title} ({c.type})\n{(c.body or c.description or '').strip()[:1500]}" for c in concepts]
    if data.get("sql") and data.get("outcome") == "answered":
        ctx.append(f"## GOVERNED DATA RESULT\nSQL:\n{data['sql']}\nPlatform summary: {data.get('answer')}")

    final = None
    if ctx and provider.available():
        system = ("Answer the QUESTION using ONLY the CONTEXT (governed OKF concepts and, if present, a governed "
                  "SQL data result). Be concise and specific. For a policy question, answer from the CURRENT version "
                  "and note what changed versus any superseded version and the effective date. If the context lacks "
                  "the answer, say so plainly.")
        final = provider.chat(system, f"CONTEXT:\n{chr(10).join(ctx)}\n\nQUESTION: {question}",
                              temperature=0.1, max_tokens=500)
    if not final:
        final = data.get("answer")
    return {"answer": final or "", "data": data, "concepts": [c.path for c in concepts]}


def judge_answer(question: str, expected: str | None, answer: str) -> dict:
    """LLM-as-judge: semantic pass/fail + 0..1 score, not exact-string matching.
    Deterministic fallback keeps it working with no LLM."""
    a = (answer or "").strip()
    if not a:
        return {"passed": False, "score": 0.0, "reason": "no answer produced"}
    if provider.available():
        system = (
            "You are a strict QA judge for a governed knowledge assistant. Decide if the ACTUAL answer correctly "
            "and responsively answers the QUESTION. If an EXPECTED answer/criterion is given, ACTUAL must be "
            "semantically consistent with it (NOT necessarily word-for-word). If EXPECTED is empty, pass only if "
            "ACTUAL gives a real, grounded answer (NOT 'I don't know', 'None', an error, or a list of what it could "
            "answer). Return STRICT JSON {\"score\": 0.0-1.0, \"pass\": true|false, \"reason\": \"one short sentence\"}.")
        user = (f"QUESTION: {question}\nEXPECTED: {expected or '(none given - judge responsiveness & grounding)'}\n"
                f"ACTUAL: {answer}\nJSON:")
        out = provider.chat_json(system, user, temperature=0.0, max_tokens=250)
        if isinstance(out, dict) and ("pass" in out or "score" in out):
            score = float(out.get("score", 0) or 0)
            passed = bool(out.get("pass", score >= 0.6))
            return {"passed": passed, "score": round(score, 2), "reason": str(out.get("reason", ""))[:300]}
    # deterministic fallback
    low = a.lower()
    if expected:
        ok = expected.lower() in low
        return {"passed": ok, "score": 1.0 if ok else 0.0,
                "reason": "matched expected" if ok else "expected value not found"}
    bad = any(x in low for x in ("i couldn't", "i can't", "cannot", "no match", "don't know", ": none", "notice_period: none"))
    return {"passed": not bad, "score": 0.0 if bad else 0.75, "reason": "unresponsive" if bad else "answered"}
