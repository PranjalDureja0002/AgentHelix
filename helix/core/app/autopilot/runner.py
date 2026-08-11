"""The staged compile, run as a job and narrated against the approved plan.

EXTRACT → RECONCILE → **MEDIATE** → UNIFY.

Three properties make this the spine of the product rather than a pipeline:

* **It narrates against the plan, not against itself.** The stream says
  *"Plan item 4: authoring Loan Facility ✓"* rather than *"step 4 complete"*,
  because the person watching approved a plan and is checking that what runs is
  what they approved.

* **It PAUSES at MEDIATE.** When the deep pass produced anything the plan did
  not settle, the run stops in state ``blocked`` with a checkpoint id and waits
  for a human. It does not proceed with a default, and `unify` refuses
  independently — two locks on the same door, because advancing past an open
  checkpoint is the one shortcut that would make every earlier safeguard
  pointless.

* **Every event is persisted before it is streamed.** A refresh mid-run resumes
  from ``Last-Event-ID`` rather than replaying from zero or losing the
  narration. If events were only yielded, "this continues if you close this
  page" would be a promise the user could catch us breaking in one click.
"""
from __future__ import annotations

import uuid
from typing import Any, Callable, Iterator

from sqlalchemy import text as sqltext

from .. import ledger
from ..db.session import TenantSession
from ..graph import compile_stages, reconcile
from ..graph.compile_stages import CompileScope

#: Ordered, and the order is load-bearing: nothing may run before EXTRACT has
#: produced strangers, and nothing may unify before a human has mediated.
PHASES = ("EXTRACT", "RECONCILE", "MEDIATE", "UNIFY")


def emit_failure(scoped: TenantSession, *, job_id: uuid.UUID, message: str) -> None:
    """Put a failure onto the run's own narration and mark the job failed.

    A detached compile that dies has nowhere else to be seen: the request that
    started it has already returned, and the screen is reading the stream. An
    exception swallowed here leaves that screen narrating a run that simply
    stopped, with no reason on it — which is indistinguishable from a slow one.
    """
    _emit(
        scoped,
        job_id,
        phase="failed",
        kind="error",
        message=message,
    )
    scoped.session.execute(
        sqltext(
            "UPDATE helix_jobs SET state = 'failed', blocked_reason = :m, "
            "finished_at = now() WHERE id = :j AND state <> 'failed'"
        ),
        {"j": job_id, "m": message[:400]},
    )
    scoped.session.commit()


def _emit(
    scoped: TenantSession,
    job_id: uuid.UUID,
    *,
    phase: str,
    kind: str,
    message: str,
    payload: dict[str, Any] | None = None,
) -> int:
    """Persist one event and return its per-job sequence number.

    The sequence is allocated by the database under the job row, not by the
    process, so two workers narrating the same run cannot mint the same id — and
    ``Last-Event-ID`` resume depends on that being dense and monotonic.
    """
    seq = scoped.session.execute(
        sqltext(
            """
            UPDATE helix_jobs
               SET last_event_seq = COALESCE(last_event_seq, 0) + 1,
                   heartbeat_at = now(),
                   phase = :phase
             WHERE id = :j
         RETURNING last_event_seq
            """
        ),
        {"j": job_id, "phase": phase},
    ).scalar_one()

    scoped.session.execute(
        sqltext(
            """
            INSERT INTO helix_job_events
                (org_id, job_id, seq, phase, event_type, level, message, payload, occurred_at)
            VALUES (helix_current_org(), :j, :seq, :phase, :kind, :level, :msg,
                    CAST(:p AS jsonb), clock_timestamp())
            """
        ),
        {
            "j": job_id,
            "seq": seq,
            "phase": phase,
            "kind": kind,
            "msg": message,
            # `blocked` is not an error — it is the product working. Levelling it
            # as one would light up every alerting dashboard on a HITL pause.
            "level": "error" if kind == "failed" else ("warn" if kind == "blocked" else "info"),
            "p": _json(payload or {}),
        },
    )

    # ---- committed here, and that is the whole point of the function -------
    #
    # **An event nobody can read is not narration.** The stages used to run
    # inside one transaction, so all 28 events of a real compile were invisible
    # to `/jobs/{id}/stream` — which reads on a DIFFERENT connection — until the
    # run finished and committed them in a single burst. The screen showed the
    # one event `start_run` had already committed ("Compile queued against plan
    # v6.") and then nothing, for the entire run.
    #
    # The evidence was sitting in the rows: all 28 events of that run carried
    # `occurred_at = 19:26:45.190914`, to the microsecond, because `now()`
    # returns TRANSACTION start time. Twenty-eight events, one transaction, one
    # timestamp. Hence `clock_timestamp()` above — a phase that takes 40 seconds
    # must be able to show that it did.
    #
    # A progress log deliberately does NOT share the fate of the work it
    # describes: if EXTRACT fails at object 300, the 299 events leading up to it
    # are the diagnosis, and rolling them back with the write would destroy
    # exactly the record somebody needs.
    #
    # `renew_context()` because committing ends the transaction and `app.org_id`
    # is transaction-local — the next statement would fail with "tenant context
    # not set", after the event had already been written.
    scoped.session.commit()
    scoped.renew_context()
    return seq


def start_run(
    scoped: TenantSession,
    *,
    lake_id: uuid.UUID,
    plan_id: uuid.UUID,
    thread_id: uuid.UUID | None,
    connection_ids: list[uuid.UUID],
    product_id: uuid.UUID | None,
    actor: ledger.Actor,
) -> dict[str, Any]:
    """Create the job row. **Refuses unless the plan is approved.**"""
    from ..autopilot import plan as plan_service

    # Not a courtesy check — this is HITL gate 1 enforced at the point of
    # execution rather than trusted to the screen that offered the button.
    plan = plan_service.require_approved(scoped, plan_id=plan_id)

    run_id = uuid.uuid4()
    job_id = scoped.session.execute(
        sqltext(
            """
            INSERT INTO helix_jobs
                (org_id, kind, state, run_id, lake_id, product_id, phase,
                 last_event_seq, payload)
            VALUES (helix_current_org(), 'compile', 'queued', :run, :lake, :prod,
                    'EXTRACT', 0, CAST(:p AS jsonb))
            RETURNING id
            """
        ),
        {
            "run": run_id,
            "lake": lake_id,
            "prod": product_id,
            "p": _json(
                {
                    "plan_id": str(plan_id),
                    "thread_id": str(thread_id) if thread_id else None,
                    "connection_ids": [str(c) for c in connection_ids],
                    "plan_version": plan.get("version"),
                }
            ),
        },
    ).scalar_one()

    _emit(
        scoped,
        job_id,
        phase="EXTRACT",
        kind="queued",
        message=f"Compile queued against plan v{plan.get('version')}.",
        payload={"items": len(plan.get("items") or [])},
    )
    return {"job_id": str(job_id), "run_id": str(run_id), "state": "queued"}


def execute(
    scoped: TenantSession,
    *,
    job_id: uuid.UUID,
    actor: ledger.Actor,
    measure: Callable[..., dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Run the stages. Returns when the run finishes **or blocks at MEDIATE**."""
    job = scoped.session.execute(
        sqltext(
            "SELECT id, lake_id, product_id, payload, state FROM helix_jobs WHERE id = :j"
        ),
        {"j": job_id},
    ).first()
    if job is None:
        from ..errors import not_found

        raise not_found(message="No such compile run.")

    payload = job.payload or {}
    scope = CompileScope(
        lake_id=job.lake_id,
        product_id=job.product_id,
        connection_ids=[uuid.UUID(c) for c in payload.get("connection_ids", [])],
        plan_id=uuid.UUID(payload["plan_id"]) if payload.get("plan_id") else None,
        thread_id=uuid.UUID(payload["thread_id"]) if payload.get("thread_id") else None,
    )

    scoped.session.execute(
        sqltext("UPDATE helix_jobs SET state = 'running', started_at = now() WHERE id = :j"),
        {"j": job_id},
    )

    def stream_to_events(phase: str):
        def fn(msg: Any) -> None:
            _emit(
                scoped,
                job_id,
                phase=phase,
                kind="progress",
                message=_narrate(phase, msg),
                payload=msg if isinstance(msg, dict) else {},
            )

        return fn

    # ---- EXTRACT ---------------------------------------------------------
    _emit(scoped, job_id, phase="EXTRACT", kind="phase_start",
          message="Reading each source into its own namespace. No cross-source guesses are made here.")
    extracted = compile_stages.extract(scoped, scope, actor=actor, stream=stream_to_events("EXTRACT"))
    _emit(
        scoped, job_id, phase="EXTRACT", kind="phase_end",
        message=(
            f"{extracted.get('concepts_created', 0)} concept(s) across "
            f"{len(extracted.get('namespaces', []))} namespace(s): "
            f"{', '.join(extracted.get('namespaces', [])) or 'none'}. "
            f"Cross-namespace edges: {extracted.get('cross_namespace_edges', 0)} — "
            "the sub-ontologies are strangers to each other, which is the assertion "
            "this phase exists to make."
        ),
        payload=extracted,
    )

    # ---- RECONCILE -------------------------------------------------------
    _emit(scoped, job_id, phase="RECONCILE", kind="phase_start",
          message="Looking for the same real-world thing described by two different sources.")
    candidates = reconcile.cheap_pass(scoped, scope, actor=actor)
    proposal_ids = reconcile.deep_pass(scoped, scope, candidates, actor=actor, measure=measure)
    _emit(
        scoped, job_id, phase="RECONCILE", kind="phase_end",
        message=(
            f"{len(proposal_ids)} identity question(s) raised from {len(candidates)} candidate(s). "
            "The agent has no write path to canonical entities — these are proposals."
        ),
        payload={"proposals": len(proposal_ids), "candidates": len(candidates)},
    )

    # ---- MEDIATE — the pause --------------------------------------------
    unresolved = scoped.session.execute(
        sqltext(
            "SELECT count(*) FROM helix_graph_proposals "
            "WHERE lake_id = :l AND state = 'proposed'"
        ),
        {"l": scope.lake_id},
    ).scalar_one()

    if unresolved:
        # The checkpoint must name the run that raised these questions --
        # `reconciliation_run_id` is NOT NULL, and omitting it killed every
        # compile that reached MEDIATE with anything open.
        run_id = reconcile.latest_run(scoped, scope, pass_kind="deep")
        checkpoint_id = scoped.session.execute(
            sqltext(
                """
                INSERT INTO helix_mediation_checkpoints
                    (org_id, lake_id, execution_job_id, plan_id, thread_id,
                     reconciliation_run_id, state, unresolved_count, opened_at)
                VALUES (helix_current_org(), :l, :job, :plan, :thread, :run,
                        'open', :n, now())
                RETURNING id
                """
            ),
            {
                "l": scope.lake_id,
                "job": job_id,
                "plan": scope.plan_id,
                "thread": scope.thread_id,
                "run": run_id,
                "n": unresolved,
            },
        ).scalar_one()

        scoped.session.execute(
            sqltext(
                """
                UPDATE helix_jobs
                   SET state = 'blocked', phase = 'MEDIATE',
                       checkpoint_id = :cp,
                       blocked_reason = 'Unresolved cross-source identity questions'
                 WHERE id = :j
                """
            ),
            {"j": job_id, "cp": checkpoint_id},
        )
        _emit(
            scoped, job_id, phase="MEDIATE", kind="blocked",
            message=(
                f"Paused. {unresolved} identity question(s) need a human before anything is "
                "unified — nothing unresolved is ever guessed."
            ),
            payload={"checkpoint_id": str(checkpoint_id), "unresolved": unresolved},
        )
        scoped.session.commit()
        scoped.renew_context()
        return {
            "state": "blocked",
            "phase": "MEDIATE",
            "checkpoint_id": str(checkpoint_id),
            "unresolved": unresolved,
        }

    _emit(scoped, job_id, phase="MEDIATE", kind="phase_end",
          message="No cross-source conflicts to settle. Continuing.")

    # ---- UNIFY -----------------------------------------------------------
    _emit(scoped, job_id, phase="UNIFY", kind="phase_start",
          message="Writing canonical entities above the namespaces. The originals survive beneath as grounding.")
    unified = compile_stages.unify(scoped, scope, actor=actor, stream=stream_to_events("UNIFY"))

    scoped.session.execute(
        sqltext(
            "UPDATE helix_jobs SET state = 'completed', finished_at = now(), phase = 'UNIFY' "
            "WHERE id = :j"
        ),
        {"j": job_id},
    )
    _emit(
        scoped, job_id, phase="UNIFY", kind="completed",
        message="Compile complete. Every concept is unverified until a steward says otherwise.",
        payload=unified,
    )
    scoped.session.commit()
    scoped.renew_context()
    return {"state": "completed", "phase": "UNIFY", **unified}


def resume(
    scoped: TenantSession, *, job_id: uuid.UUID, actor: ledger.Actor
) -> dict[str, Any]:
    """Continue a blocked run. **Refuses while anything is unresolved.**

    The refusal is a typed envelope naming the count, not a silent no-op — an
    operator who clicks resume and sees nothing happen will click it again.
    """
    job = scoped.session.execute(
        sqltext("SELECT id, lake_id, checkpoint_id, state FROM helix_jobs WHERE id = :j"),
        {"j": job_id},
    ).first()
    if job is None:
        from ..errors import not_found

        raise not_found(message="No such compile run.")

    unresolved = scoped.session.execute(
        sqltext(
            "SELECT count(*) FROM helix_graph_proposals "
            "WHERE lake_id = :l AND state = 'proposed'"
        ),
        {"l": job.lake_id},
    ).scalar_one()

    if unresolved:
        from ..errors import checkpoint_unresolved

        raise checkpoint_unresolved(
            details={"unresolved": unresolved, "checkpoint_id": str(job.checkpoint_id)},
        )

    if job.checkpoint_id:
        scoped.session.execute(
            sqltext(
                "UPDATE helix_mediation_checkpoints SET state = 'resolved', "
                "resolved_at = now(), resolved_by = :by WHERE id = :cp"
            ),
            {"cp": job.checkpoint_id, "by": scoped.principal.user_id},
        )
    _emit(scoped, job_id, phase="MEDIATE", kind="phase_end",
          message="All identity questions settled by a human. Resuming.")

    return execute(scoped, job_id=job_id, actor=actor)


def events_since(
    scoped: TenantSession, *, job_id: uuid.UUID, after_seq: int = 0
) -> list[dict[str, Any]]:
    """Replay from a sequence number — the server half of Last-Event-ID resume."""
    rows = scoped.session.execute(
        sqltext(
            """
            SELECT seq, phase, event_type, level, message, payload, occurred_at
            FROM helix_job_events
            WHERE job_id = :j AND seq > :after
            ORDER BY seq
            """
        ),
        {"j": job_id, "after": after_seq},
    ).all()
    return [
        {
            "seq": r.seq,
            "phase": r.phase,
            "kind": r.event_type,
            "level": r.level,
            "message": r.message,
            "payload": r.payload or {},
            "at": r.occurred_at.isoformat() if r.occurred_at else None,
        }
        for r in rows
    ]


#: States from which no further event will ever arrive. `blocked` is one of
#: them: the run has stopped for a human, and holding the connection open would
#: narrate a job that is deliberately not moving.
TERMINAL_JOB_STATES = frozenset({"completed", "failed", "blocked", "cancelled", "dead"})


def sse_stream(
    scoped: TenantSession,
    *,
    job_id: uuid.UUID,
    after_seq: int = 0,
    poll_seconds: float = 1.0,
    max_seconds: float = 1800.0,
) -> Iterator[str]:
    """Frames for the browser, **until the run reaches a terminal state**.

    **This used to be a snapshot wearing a stream's content type.** It yielded
    whatever events existed at that instant, yielded the job's state, and
    returned. So every connection ended immediately, the client reconnected
    with `Last-Event-ID: 1`, got the same nothing, and went round again — a real
    compile produced fourteen reconnects in the access log, every one of them
    `?last_event_id=1`, while the run wrote 28 events it never saw.

    Nothing about the client was wrong. It resumes, it backs off, it honours
    `retry:`. It cannot invent frames a one-shot response never sent.

    So the loop lives here. It polls for new events, emits a heartbeat comment
    on quiet iterations so the client's watchdog can tell a working stream from
    a dead one, and stops on a terminal state — never on "there is nothing yet",
    which is what a compile looks like for its first few seconds.

    Each poll issues a fresh statement, and READ COMMITTED gives a fresh
    snapshot per statement, so events committed by the run's own connection
    become visible without reopening anything. The rollback between iterations
    keeps this from sitting idle-in-transaction for the length of a compile,
    which would pin the oldest snapshot in the database for the whole run.
    """
    import time  # noqa: PLC0415

    yield ": connected\n\n"

    seq = after_seq
    deadline = time.monotonic() + max_seconds

    while True:
        events = events_since(scoped, job_id=job_id, after_seq=seq)
        for e in events:
            seq = max(seq, int(e["seq"]))
            yield f"id: {e['seq']}\nevent: {e['kind']}\ndata: {_json(e)}\n\n"

        state = scoped.session.execute(
            sqltext("SELECT state FROM helix_jobs WHERE id = :j"), {"j": job_id}
        ).scalar_one_or_none()

        # A job row that vanished, or a state nothing will move off, ends the
        # stream with the state named. The client's terminal-event list keys on
        # the event NAME, so this frame has to carry one it recognises.
        if state is None or state in TERMINAL_JOB_STATES:
            yield f"event: state\ndata: {_json({'state': state, 'last_seq': seq})}\n\n"
            yield f"event: stream.end\ndata: {_json({'state': state, 'last_seq': seq})}\n\n"
            return

        if time.monotonic() >= deadline:
            # Said out loud rather than dropped: a stream that ends silently is
            # indistinguishable from one that finished, and the client would
            # stop reconnecting against a run that is still going.
            yield (
                "event: idle_timeout\ndata: "
                + _json(
                    {
                        "state": state,
                        "last_seq": seq,
                        "message": (
                            "Narration stopped after "
                            f"{int(max_seconds)}s; the run is still {state}. "
                            "Reopen the run to keep watching."
                        ),
                    }
                )
                + "\n\n"
            )
            return

        # Between polls only. Ending the read transaction here means the next
        # iteration opens a new snapshot -- and `app.org_id` is transaction
        # local, so it has to be re-established before the next statement.
        scoped.session.rollback()
        scoped.renew_context()

        yield ": heartbeat\n\n"
        time.sleep(poll_seconds)


def _narrate(phase: str, msg: Any) -> str:
    """Turn a stage's structured progress into a sentence.

    The person watching this stream approved a plan and is checking that what
    runs is what they approved. A raw dict tells them the job is alive; it does
    not tell them it is doing the right thing.
    """
    if not isinstance(msg, dict):
        return str(msg)
    if msg.get("message"):
        return str(msg["message"])

    ns = msg.get("namespace")
    state = msg.get("state")
    if phase == "EXTRACT" and ns:
        if state == "started":
            return f"Reading {ns} into its own namespace."
        if state == "done":
            return f"{ns}: {msg.get('concepts', 0)} concept(s) written, grounded in the source."
    if phase == "UNIFY" and state == "done":
        return (
            f"{msg.get('canonical', 0)} canonical entity(ies) and {msg.get('bridges', 0)} "
            "bridge(s). The namespaced originals survive beneath as grounding."
        )
    return "; ".join(f"{k}: {v}" for k, v in msg.items() if k not in ("phase",))


def _json(value: Any) -> str:
    import json

    return json.dumps(value, default=str)
