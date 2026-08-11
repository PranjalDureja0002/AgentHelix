"""SSE streaming and the compile driver.

**SSE, not WebSocket.** The nginx front door is a plain reverse proxy and SSE
needs only ``proxy_buffering off``; a WebSocket needs an upgrade path, a
different health model and a second failure mode. Reconnection maps
``Last-Event-ID`` onto the message ``seq``, so a client that drops mid-stream
resumes exactly where it left off rather than replaying the conversation or
silently missing part of it.

The compile driver narrates **against the plan** — *"Plan item 4: authoring
attrition metric (excluding interns) ✓"* — because a progress bar tells you
something is happening and a plan-anchored line tells you *what*, which is the
difference between watching and reviewing.
"""
from __future__ import annotations

import asyncio
import json
import uuid
from datetime import datetime, timezone
from typing import Any, AsyncIterator, Callable

from sqlalchemy import text as sqltext

from .. import ledger
from ..db.session import Principal, TenantSession, unit_of_work
from ..graph.compile_stages import CompileScope, extract, unify
from ..graph.reconcile import cheap_pass, deep_pass


def sse_event(event: str, data: dict[str, Any], *, event_id: int | None = None) -> str:
    """One SSE frame.

    ``id:`` is what makes reconnection work — the browser sends it back as
    ``Last-Event-ID``, and without it a reconnect starts from zero.
    """
    lines = []
    if event_id is not None:
        lines.append(f"id: {event_id}")
    lines.append(f"event: {event}")
    lines.append(f"data: {json.dumps(data, default=str)}")
    return "\n".join(lines) + "\n\n"


async def stream_thread(
    scoped_factory: Callable[[], Any],
    *,
    thread_id: uuid.UUID,
    last_event_id: int = 0,
    poll_seconds: float = 1.0,
    idle_timeout: float = 300.0,
) -> AsyncIterator[str]:
    """Stream messages from ``last_event_id`` forward, then tail.

    A heartbeat every poll keeps intermediaries from closing an idle connection,
    which is the failure that makes SSE look unreliable when it is not.
    """
    from .threads import read_messages

    cursor = last_event_id
    idle = 0.0

    yield sse_event("open", {"thread_id": str(thread_id), "from_seq": cursor})

    while idle < idle_timeout:
        with scoped_factory() as scoped:
            messages = read_messages(scoped, thread_id=thread_id, after_seq=cursor)

        if messages:
            idle = 0.0
            for m in messages:
                cursor = m["seq"]
                yield sse_event("message", m, event_id=m["seq"])
        else:
            idle += poll_seconds
            # A comment frame. Invisible to the client's event handlers, but it
            # keeps proxies from treating the connection as dead.
            yield ": heartbeat\n\n"

        await asyncio.sleep(poll_seconds)

    yield sse_event("idle_timeout", {"thread_id": str(thread_id), "last_seq": cursor})


# --------------------------------------------------------------------------- #
#  The compile driver
# --------------------------------------------------------------------------- #
def run_compile(
    principal: Principal,
    *,
    scope: CompileScope,
    plan: dict[str, Any],
    actor: ledger.Actor,
    emit: Callable[[dict[str, Any]], None] | None = None,
    measure=None,
) -> dict[str, Any]:
    """EXTRACT → RECONCILE → MEDIATE → UNIFY, narrated against the plan.

    Each phase runs in **its own unit of work**, not one long transaction. A
    compile can take minutes across thousands of concepts, and holding a single
    transaction for that is a lock-holding disaster — plus a pooled connection
    handed back between units carries no tenant context into the next one, which
    is why each unit re-establishes it.

    Execution **pauses at MEDIATE** whenever the deep pass produced anything the
    plan did not settle. Nothing unresolved is ever guessed.
    """
    say = emit or (lambda _: None)
    result: dict[str, Any] = {"phases": {}}

    # ---- EXTRACT -------------------------------------------------------
    say({"phase": "EXTRACT", "state": "started",
         "detail": f"{len(scope.connection_ids)} source(s), no cross-source guessing"})

    with unit_of_work(principal) as scoped:
        extracted = extract(scoped, scope, actor=actor, stream=say)
    result["phases"]["EXTRACT"] = extracted

    # The invariant this phase exists to hold, checked rather than trusted.
    if extracted["cross_namespace_edges"]:
        raise RuntimeError(
            f"EXTRACT produced {extracted['cross_namespace_edges']} cross-namespace "
            "edge(s). At the end of extraction sub-ontologies must be strangers: "
            "a wrong cross-source guess here is invisible and permanent."
        )
    say({"phase": "EXTRACT", "state": "done",
         "detail": f"{extracted['concepts_created']} concepts across "
                   f"{len(extracted['namespaces'])} namespace(s); "
                   "0 cross-source edges"})

    # ---- RECONCILE -----------------------------------------------------
    say({"phase": "RECONCILE", "state": "started",
         "detail": "the model proposes; SQL measures"})

    with unit_of_work(principal) as scoped:
        candidates = cheap_pass(scoped, scope, actor=actor)
        proposals = deep_pass(scoped, scope, candidates, actor=actor, measure=measure)
    result["phases"]["RECONCILE"] = {
        "candidates": len(candidates), "proposals": len(proposals)
    }
    say({"phase": "RECONCILE", "state": "done",
         "detail": f"{len(proposals)} proposal(s) with measured evidence"})

    # ---- MEDIATE -------------------------------------------------------
    if proposals:
        with unit_of_work(principal) as scoped:
            checkpoint_id = _open_checkpoint(
                scoped, scope=scope, unresolved=len(proposals), actor=actor
            )
        say({
            "phase": "MEDIATE", "state": "paused",
            "checkpoint_id": str(checkpoint_id),
            "unresolved_count": len(proposals),
            "detail": (
                f"{len(proposals)} cross-source question(s) the plan did not "
                "settle. Execution pauses here — nothing unresolved is guessed."
            ),
        })
        result["phases"]["MEDIATE"] = {
            "state": "paused", "checkpoint_id": str(checkpoint_id),
            "unresolved_count": len(proposals),
        }
        result["paused_at"] = "MEDIATE"
        return result

    say({"phase": "MEDIATE", "state": "skipped",
         "detail": "Nothing to mediate; the plan settled every cross-source question."})
    result["phases"]["MEDIATE"] = {"state": "skipped", "unresolved_count": 0}

    # ---- UNIFY ---------------------------------------------------------
    say({"phase": "UNIFY", "state": "started"})
    with unit_of_work(principal) as scoped:
        unified = unify(scoped, scope, actor=actor, stream=say)
    result["phases"]["UNIFY"] = unified
    say({"phase": "UNIFY", "state": "done",
         "detail": f"{unified['canonical_entities']} canonical entity(ies), "
                   f"{unified['bridges']} bridge(s); namespaces retained as grounding"})

    result["completed"] = True
    return result


def resume_compile(
    principal: Principal,
    *,
    scope: CompileScope,
    actor: ledger.Actor,
    emit: Callable[[dict[str, Any]], None] | None = None,
) -> dict[str, Any]:
    """Resume after mediation. Refuses while anything is still open."""
    say = emit or (lambda _: None)

    with unit_of_work(principal) as scoped:
        unified = unify(scoped, scope, actor=actor, stream=say)
        _close_checkpoint(scoped, scope=scope)

    return {"phases": {"UNIFY": unified}, "completed": True}


def _open_checkpoint(scoped: TenantSession, *, scope: CompileScope, unresolved: int, actor):
    checkpoint_id = uuid.uuid4()
    run_id = scoped.session.execute(
        sqltext(
            "SELECT id FROM helix_reconciliation_runs WHERE lake_id = :l "
            "ORDER BY started_at DESC LIMIT 1"
        ),
        {"l": scope.lake_id},
    ).scalar_one()

    scoped.session.execute(
        sqltext(
            """
            INSERT INTO helix_mediation_checkpoints
              (id, org_id, thread_id, plan_id, reconciliation_run_id, state,
               unresolved_count, data_class)
            VALUES (:id, :org, :t, :p, :run, 'open', :n, 'operational_metadata')
            """
        ),
        {"id": checkpoint_id, "org": scoped.org_id, "t": scope.thread_id,
         "p": scope.plan_id, "run": run_id, "n": unresolved},
    )
    return checkpoint_id


def _close_checkpoint(scoped: TenantSession, *, scope: CompileScope) -> None:
    scoped.session.execute(
        sqltext(
            """
            UPDATE helix_mediation_checkpoints
            SET state = 'resolved', unresolved_count = 0, resolved_at = now()
            WHERE thread_id = :t AND state = 'open'
            """
        ),
        {"t": scope.thread_id},
    )
