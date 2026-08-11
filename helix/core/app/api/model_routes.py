"""The Model Catalogue — which models this organisation allows, and under whose key.

**A model endpoint is a vendor and data-exposure decision, not a config edit.**
Registering one says: our context may be sent to this provider, under this
credential, for these jobs. That is why it lives in the Catalogue beside data
sources rather than in a settings panel, and why the key goes to the same vault
seam a database password does.

Two controls are the point of the page rather than decoration:

* **Task slots.** Internal jobs bind to a slot (`autopilot.plan`,
  `atlas.summarise`, `eval.judge`), and a slot resolves to a model. Swapping a
  model is then a catalogue change rather than a code change — and the swap is
  recorded.

* **The judge carve-out.** `eval.judge` is refused to anyone who can also
  request a promotion. A builder who can quietly repoint the judge can weaken
  the grader of their own work, and the check runs on FALLBACKS too — the
  fallback is exactly the path that runs when the primary is down.

Nothing here calls a model. `app.model.client` does that; this module decides
what it is allowed to call.
"""
from __future__ import annotations

import json
import uuid
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text as sqltext

from ..db.session import TenantSession
from ..errors import not_found
from .deps import get_scoped

router = APIRouter(prefix="/helix/api/v1", tags=["catalogue"])

#: Providers this deployment can speak to. All are OpenAI-wire-compatible,
#: which is the whole reason one client covers them: the differences that matter
#: are the base URL and the key, not the protocol.
PROVIDERS: dict[str, dict[str, Any]] = {
    "openai": {
        "label": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "wire": "openai",
        "suggested": ["gpt-4o", "gpt-4o-mini", "o3-mini"],
        "key_hint": "sk-…",
    },
    "azure_openai": {
        "label": "Azure OpenAI",
        "base_url": None,  # per-deployment; the customer supplies it
        "wire": "openai",
        "suggested": [],
        "key_hint": "Azure API key",
        "note": "Base URL is your resource endpoint, including the deployment name.",
    },
    "anthropic": {
        "label": "Anthropic",
        "base_url": "https://api.anthropic.com/v1",
        "wire": "openai_compatible",
        "suggested": ["claude-sonnet-4-5", "claude-opus-4-1"],
        "key_hint": "sk-ant-…",
    },
    "openai_compatible": {
        "label": "Any OpenAI-compatible endpoint",
        "base_url": None,
        "wire": "openai",
        "suggested": [],
        "key_hint": "provider key",
        "note": "vLLM, Ollama, Together, Groq, LM Studio — anything serving /v1/chat/completions.",
    },
}

#: Where models are used. Each names a job, not a capability, so a slot can be
#: repointed without anyone reasoning about what the job needs.
#: Two vocabularies live on a slot, and conflating them made every slot
#: unbindable through this route:
#:
#:   `workload`       what the model must be ABLE to do -- reasoning, chat,
#:                    embedding. Used to check a registration is suitable.
#:   `workload_class` what the slot degrades AS under load -- authoring,
#:                    evaluation, maintenance, consumption. This is the column's
#:                    CHECK vocabulary, and writing `reasoning` into it raised a
#:                    constraint violation on every bind.
#:
#: They are different questions with different answers, so they are different
#: keys. A slot that authors meaning degrades before one that serves a live
#: consumer, regardless of which of them needs the cleverer model.
TASK_SLOTS: dict[str, dict[str, Any]] = {
    "autopilot.plan": {
        "label": "Autopilot — drafting a composition plan",
        "workload": "reasoning",
        "workload_class": "authoring",
        "degrades_to": "A deterministic plan derived from the discovered schema.",
    },
    "autopilot.chat": {
        "label": "Autopilot — conversation",
        "workload": "chat",
        "workload_class": "authoring",
        "degrades_to": "Scripted replies that state what the Autopilot can do.",
    },
    "graph.induct": {
        "label": "Graph — inducing concepts from documents",
        "workload": "reasoning",
        "workload_class": "authoring",
        "degrades_to": "Schema induction only. Documents contribute passages but "
                       "propose no concepts.",
    },
    "atlas.summarise": {
        "label": "Atlas — drafting descriptions and summaries",
        "workload": "chat",
        "workload_class": "authoring",
        "degrades_to": "The field stays empty rather than being filled with a guess.",
    },
    "retrieval.answer": {
        "label": "Copilot — synthesising an answer",
        "workload": "reasoning",
        "workload_class": "consumption",
        "degrades_to": "The governed context package is returned without prose synthesis.",
    },
    "eval.judge": {
        "label": "Evaluation — grading a release candidate",
        "workload": "reasoning",
        "workload_class": "evaluation",
        "degrades_to": "Evaluation cannot run; the release gate reports ERRORED, never PASS.",
        "carve_out": True,
    },
    # The one model call that was previously ungoverned.
    #
    # Embedding had no slot, so there was no allowlist, no ledger entry, and no
    # way to change the model without a deploy — while it is the model whose
    # output is *stored*, not merely returned. Two properties follow from that
    # and are unlike every other slot:
    #
    #   · **Swapping it invalidates existing vectors.** Two models do not share
    #     a vector space, so a mixed table returns nonsense ranked confidently.
    #     `dimensions` is recorded per registration and per row, and a swap must
    #     re-embed rather than proceed.
    #   · **It degrades to something that works.** Lexical seeding is a genuine
    #     fallback, not a stub, so an unbound slot is a quality loss rather than
    #     an outage — which is why the honest wording matters here.
    "index.embed": {
        "label": "Indexing — embedding concepts and passages",
        "workload": "embedding",
        "workload_class": "maintenance",
        "degrades_to": (
            "Lexical seeding only. Retrieval still works and still cites, but a "
            "question phrased in different words from the concept will not find it."
        ),
    },
}


def _one(scoped: TenantSession, sql: str, **params: Any):
    return scoped.session.execute(sqltext(sql), params).first()


@router.get("/catalogue/providers")
def list_providers() -> dict[str, Any]:
    """What can be registered, and what each provider needs."""
    return {
        "providers": [{"id": k, **v} for k, v in PROVIDERS.items()],
        "task_slots": [{"key": k, **v} for k, v in TASK_SLOTS.items()],
        "note": (
            "Every slot has a documented degradation. Nothing in the platform hard-requires a "
            "model — a flow that becomes undemonstrable when a key expires is not a product."
        ),
    }


@router.get("/catalogue/models")
def list_models(scoped: TenantSession = Depends(get_scoped)) -> dict[str, Any]:
    """Registered models and the slots bound to them.

    The API key is **never returned** — only whether one is present and when it
    was last rotated. There is no reveal endpoint here for the same reason there
    isn't one for a database password.
    """
    rows = scoped.session.execute(
        sqltext(
            """
            SELECT m.id, m.key, m.name, m.provider, m.model_name, m.base_url,
                   m.status, m.credential_ref IS NOT NULL AS has_key,
                   m.credential_rotated_at, m.capabilities, m.last_tested_at,
                   m.last_test_ok, m.last_test_detail
            FROM helix_model_registrations m
            ORDER BY m.name
            """
        )
    ).all()

    slots = scoped.session.execute(
        sqltext(
            "SELECT slot_key, model_family, workload_class, fallback_order "
            "FROM helix_task_slot_mappings ORDER BY slot_key, fallback_order"
        )
    ).all()

    by_slot: dict[str, list[dict[str, Any]]] = {}
    for s in slots:
        by_slot.setdefault(s.slot_key, []).append(
            {"model": s.model_family, "workload": s.workload_class, "order": s.fallback_order}
        )

    return {
        "models": [
            {
                "id": str(r.id),
                "key": r.key,
                "name": r.name,
                "provider": r.provider,
                "model_name": r.model_name,
                "base_url": r.base_url,
                "status": r.status,
                "has_key": r.has_key,
                "key_rotated_at": r.credential_rotated_at.isoformat() if r.credential_rotated_at else None,
                "capabilities": r.capabilities or {},
                "last_tested_at": r.last_tested_at.isoformat() if r.last_tested_at else None,
                "last_test_ok": r.last_test_ok,
                "last_test_detail": r.last_test_detail,
            }
            for r in rows
        ],
        "slots": [
            {"key": k, **TASK_SLOTS.get(k, {}), "bindings": by_slot.get(k, [])}
            for k in TASK_SLOTS
        ],
        "unbound_slots": [k for k in TASK_SLOTS if k not in by_slot],
    }


class ModelIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    provider: str
    #: The provider's own identifier — `gpt-4o`, `claude-sonnet-4-5`.
    model_name: str = Field(min_length=1)
    #: Required for `azure_openai` and `openai_compatible`; defaulted otherwise.
    base_url: str | None = None
    #: Held only long enough to reach the vault. Never stored on the row and
    #: never returned by any endpoint.
    api_key: str | None = None


@router.post("/catalogue/models", status_code=201)
def register_model(
    body: ModelIn, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """Register a model endpoint. **A vendor decision, recorded as one.**"""
    from .. import ledger
    from ..connect import vault
    from ..errors import invalid_action

    provider = PROVIDERS.get(body.provider)
    if provider is None:
        raise invalid_action(
            message=f"{body.provider!r} is not a supported provider.",
            details={"given": body.provider, "allowed": list(PROVIDERS)},
        )

    base_url = body.base_url or provider["base_url"]
    if not base_url:
        raise invalid_action(
            message=f"{provider['label']} requires an explicit base URL.",
            details={"provider": body.provider, "hint": provider.get("note")},
        )

    key = "".join(ch if ch.isalnum() else "_" for ch in body.name.lower())[:60]
    credential_ref = None
    if body.api_key:
        credential_ref = vault.put(
            scoped, scope=f"model:{key}", material={"api_key": body.api_key}
        )

    row = _one(
        scoped,
        """
        INSERT INTO helix_model_registrations
            (org_id, key, name, provider, model_name, base_url, wire,
             credential_ref, credential_rotated_at, capabilities, status, registered_by)
        VALUES (helix_current_org(), :key, :name, :prov, :model, :url, :wire,
                -- `:cref` is referenced EXACTLY ONCE. Using it twice — in the
                -- column position and again inside a CASE — made PostgreSQL
                -- deduce two different types for one parameter and refuse the
                -- statement outright, so registering a model failed on every
                -- path. Casting both occurrences would also work; a separate
                -- boolean is clearer and keeps the timestamp on SERVER time,
                -- which matters for a rotation record.
                :cref, CASE WHEN :has_cred THEN now() ELSE NULL END,
                CAST(:caps AS jsonb), 'registered', :by)
        ON CONFLICT ON CONSTRAINT uq_helix_model_registrations_key
        DO UPDATE SET name = EXCLUDED.name,
                      model_name = EXCLUDED.model_name,
                      base_url = EXCLUDED.base_url,
                      credential_ref = COALESCE(EXCLUDED.credential_ref,
                                                helix_model_registrations.credential_ref),
                      credential_rotated_at = CASE
                          WHEN EXCLUDED.credential_ref IS NOT NULL THEN now()
                          ELSE helix_model_registrations.credential_rotated_at END,
                      updated_at = now()
        RETURNING id, key, name, provider, model_name, base_url, status
        """,
        key=key,
        name=body.name,
        prov=body.provider,
        model=body.model_name,
        url=base_url,
        wire=provider["wire"],
        cref=credential_ref,
        has_cred=credential_ref is not None,
        caps=json.dumps({"wire": provider["wire"]}),
        by=scoped.principal.user_id,
    )

    ledger.write(
        scoped,
        event_type="model.registered",
        actor=ledger.Actor(actor_type="user", actor_id=str(scoped.principal.user_id)),
        subject_kind="model_registration",
        subject_id=row.id,
        payload={
            "provider": body.provider,
            "model_name": body.model_name,
            "base_url": base_url,
            "key_supplied": bool(body.api_key),
        },
    )
    scoped.session.commit()

    return {
        "id": str(row.id),
        "key": row.key,
        "name": row.name,
        "provider": row.provider,
        "model_name": row.model_name,
        "base_url": row.base_url,
        "status": row.status,
        "has_key": credential_ref is not None,
        "next": "POST /catalogue/models/{id}:test — registration does not imply it works.",
    }


@router.post("/catalogue/models/{model_id}:test")
def test_model(model_id: uuid.UUID, scoped: TenantSession = Depends(get_scoped)) -> dict[str, Any]:
    """Actually call the endpoint. Registration is a claim; this is the check."""
    from ..connect import vault
    from ..model import client as model_client

    row = _one(
        scoped,
        "SELECT id, key, name, provider, model_name, base_url, wire, credential_ref "
        "FROM helix_model_registrations WHERE id = :m",
        m=model_id,
    )
    if row is None:
        raise not_found(message="No such model registration.")

    api_key = None
    if row.credential_ref:
        api_key = vault.get(scoped, row.credential_ref).get("api_key")

    result = model_client.probe(
        base_url=row.base_url, api_key=api_key, model_name=row.model_name
    )

    scoped.session.execute(
        sqltext(
            """
            UPDATE helix_model_registrations
               SET last_tested_at = now(), last_test_ok = :ok, last_test_detail = :detail,
                   status = CASE WHEN :ok THEN 'active' ELSE 'unreachable' END
             WHERE id = :m
            """
        ),
        {"m": model_id, "ok": result["ok"], "detail": result["detail"][:500]},
    )
    scoped.session.commit()
    return {"model": row.name, **result}


class SlotIn(BaseModel):
    model_key: str
    fallback_order: int = 0


@router.put("/catalogue/slots/{slot_key}")
def bind_slot(
    slot_key: str, body: SlotIn, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """Bind a task slot to a model.

    **The judge carve-out applies here.** A caller who may request a promotion
    may not repoint `eval.judge` — otherwise the person shipping a change can
    quietly choose the model that grades it. The check covers fallbacks as well
    as the primary, because the fallback is precisely what runs when the primary
    is unavailable.
    """
    from .. import ledger
    from ..errors import invalid_action
    from ..errors_release import judge_carveout

    if slot_key not in TASK_SLOTS:
        raise invalid_action(
            message=f"{slot_key!r} is not a task slot.",
            details={"allowed": list(TASK_SLOTS)},
        )

    if TASK_SLOTS[slot_key].get("carve_out"):
        role = getattr(scoped.principal, "_dev_role", "creator")
        if role not in ("super_admin", "domain_admin"):
            raise judge_carveout(
                details={
                    "slot": slot_key,
                    "acting_role": role,
                    "why": (
                        "Anyone who can request a promotion is refused this slot — including on "
                        "its fallbacks, which are what run when the primary is down."
                    ),
                }
            )

    model = _one(
        scoped,
        "SELECT id, key, name, model_name FROM helix_model_registrations WHERE key = :k",
        k=body.model_key,
    )
    if model is None:
        raise not_found(message="No such registered model.")

    scoped.session.execute(
        sqltext(
            """
            INSERT INTO helix_task_slot_mappings
                (org_id, slot_key, model_endpoint_id, model_family,
                 workload_class, fallback_order)
            VALUES (helix_current_org(), :slot, :endpoint, :family, :workload, :ord)
            ON CONFLICT ON CONSTRAINT uq_helix_task_slot_mappings_slot
            DO UPDATE SET model_endpoint_id = EXCLUDED.model_endpoint_id,
                          model_family = EXCLUDED.model_family,
                          workload_class = EXCLUDED.workload_class,
                          updated_at = now()
            """
        ),
        {
            "slot": slot_key,
            # The ENDPOINT, not only the family. Every resolver joins the slot
            # to a registration through `model_endpoint_id`; writing only
            # `model_family` bound a slot that then resolved to nothing, so the
            # UI reported a successful bind and the feature stayed degraded
            # with no error anywhere to explain why.
            "endpoint": model.id,
            "family": model.key,
            "workload": TASK_SLOTS[slot_key]["workload_class"],
            "ord": body.fallback_order,
        },
    )

    ledger.write(
        scoped,
        event_type="model.slot_bound",
        actor=ledger.Actor(actor_type="user", actor_id=str(scoped.principal.user_id)),
        subject_kind="task_slot",
        payload={"slot": slot_key, "model": model.key, "fallback_order": body.fallback_order},
    )
    scoped.session.commit()

    return {
        "slot": slot_key,
        "model": model.name,
        "fallback_order": body.fallback_order,
        "degrades_to": TASK_SLOTS[slot_key]["degrades_to"],
    }


# --------------------------------------------------------------------------- #
#  Autopilot conversation
# --------------------------------------------------------------------------- #
class ChatIn(BaseModel):
    question: str = Field(min_length=1)
    lake_id: uuid.UUID | None = None
    thread_id: uuid.UUID | None = None


@router.post("/autopilot/chat")
def autopilot_chat(body: ChatIn, scoped: TenantSession = Depends(get_scoped)) -> dict[str, Any]:
    """Open-ended conversation, grounded in what the platform actually knows.

    The prompt carries **real state** — the lake's sources, its concept counts,
    its open questions — rather than inviting the model to imagine a platform.
    A grounded assistant that says *"you have two sources and no business rules
    yet"* is useful; one that describes a generic data catalogue is worse than
    silence, because it sounds authoritative.

    Degrades: with no model bound, this returns the deterministic reply and says
    which slot is empty.
    """
    from ..connect import vault
    from ..model import client as model_client

    ctx: list[str] = []
    if body.lake_id:
        lake = _one(
            scoped,
            "SELECT name, description FROM helix_lakes WHERE id = :l", l=body.lake_id
        )
        if lake:
            ctx.append(f"Lake: {lake.name}. {lake.description or ''}")
        counts = _one(
            scoped,
            """
            SELECT (SELECT count(*) FROM helix_concepts
                     WHERE lake_id = :l AND recorded_to IS NULL) AS concepts,
                   (SELECT count(*) FROM helix_graph_proposals
                     WHERE lake_id = :l AND state = 'proposed') AS open_conflicts
            """,
            l=body.lake_id,
        )
        if counts:
            ctx.append(
                f"It holds {counts.concepts} concept(s) and has "
                f"{counts.open_conflicts} unresolved identity question(s)."
            )

    sources = scoped.session.execute(
        sqltext(
            "SELECT name, connector_kind, capture_tier, read_only_verified FROM helix_connections "
            "WHERE status = 'active'"
        )
    ).all()
    if sources:
        ctx.append(
            "Bound sources: "
            + "; ".join(f"{s.name} ({s.connector_kind}, tier {s.capture_tier})" for s in sources)
        )

    slot = _one(
        scoped,
        """
        SELECT m.base_url, m.model_name, m.credential_ref
        FROM helix_task_slot_mappings t
        JOIN helix_model_registrations m ON m.key = t.model_family
        WHERE t.slot_key = 'autopilot.chat' AND m.status IN ('active', 'registered')
        ORDER BY t.fallback_order LIMIT 1
        """,
    )

    api_key = None
    if slot and slot.credential_ref:
        api_key = vault.get(scoped, slot.credential_ref).get("api_key")

    result = model_client.complete(
        base_url=slot.base_url if slot else None,
        api_key=api_key,
        model_name=slot.model_name if slot else None,
        system=(
            "You are the Helix Autopilot, an assistant inside a context-governance platform. "
            "You PREPARE work; you never approve anything — every gate belongs to a human. "
            "Answer from the state given below and say plainly when you do not know something. "
            "Never invent a source, a concept or a number."
        ),
        prompt=f"Platform state:\n{chr(10).join(ctx) or '(nothing bound yet)'}\n\nQuestion: {body.question}",
        fallback=(
            "No model is bound to the autopilot.chat slot, so I cannot hold an open conversation "
            "yet — but the things I perform directly still work: reading sources, drafting a plan, "
            "running a compile. Register a model in Catalogue → Models and bind it to that slot."
        ),
    )

    return {
        "text": result.text,
        "by_model": result.by_model,
        "model": result.model_name,
        "fallback_reason": result.fallback_reason,
        "tokens": {
            "prompt": result.prompt_tokens,
            "completion": result.completion_tokens,
        },
        "latency_ms": result.latency_ms,
        "grounded_in": ctx,
    }


# --------------------------------------------------------------------------- #
#  The vector index — coverage, and running the job
# --------------------------------------------------------------------------- #
@router.get("/lakes/{lake_id}/index/coverage")
def index_coverage(
    lake_id: uuid.UUID, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """How much of this lake can be found by meaning rather than by keyword.

    Surfaced because an empty vector index is otherwise **invisible**. Retrieval
    keeps working, keeps citing, and quietly answers from keyword matching alone
    — so "search cannot find a document that is plainly there" has no visible
    cause. This endpoint is that cause, on screen.
    """
    from ..graph import embedding_job

    cov = embedding_job.coverage(scoped, lake_id)
    reg = embedding_job.resolve_model(scoped)
    total, done = cov["passages_total"], cov["passages_embedded"]

    return {
        "slot": embedding_job.SLOT,
        "bound": reg is not None,
        "model": (reg or {}).get("key"),
        "model_status": (reg or {}).get("status"),
        "passages_total": total,
        "passages_embedded": done,
        "passages_pending": total - done,
        "percent": round(done / total * 100, 1) if total else None,
        # Named plainly rather than left for the reader to infer from two zeros.
        "state": (
            "no_model" if reg is None
            else "model_inactive" if reg["status"] != "active"
            else "empty" if total == 0
            else "complete" if done == total
            else "partial"
        ),
        "consequence": (
            "Retrieval is lexical-only. It still works and still cites, but a question "
            "phrased in different words from the concept will not find it."
            if reg is None or done < total else
            "Every passage in this lake can be found by meaning."
        ),
    }


@router.post("/lakes/{lake_id}/index:embed")
def run_index_embed(
    lake_id: uuid.UUID,
    limit: int = 2000,
    scoped: TenantSession = Depends(get_scoped),
) -> dict[str, Any]:
    """Embed everything in this lake that has no vector yet.

    Synchronous and bounded by `limit` rather than fire-and-forget: at demo
    scale it returns in seconds, and a caller that can see the result can act on
    a failure. A 600k-passage estate belongs on the worker, and `limit` is what
    lets the same code path be driven in slices until it is.

    Re-running is free — work is selected by `embedding IS NULL`.
    """
    from ..graph import embedding_job

    result = embedding_job.run(scoped, lake_id=lake_id, limit=limit)
    return {
        "ok": result.ok,
        "summary": result.summary,
        "embedded": result.embedded,
        "skipped": result.skipped,
        "failed": result.failed,
        "calls": result.calls,
        "model": result.model,
        "error": result.error,
        "remediation": result.remediation,
        "notes": result.notes,
    }


@router.delete("/catalogue/models/{model_id}")
def delete_model(
    model_id: uuid.UUID, scoped: TenantSession = Depends(get_scoped)
) -> dict[str, Any]:
    """Remove a registration, its stored key, and nothing else.

    **A model bound to a task slot is refused, and the refusal names the
    slots.** Deleting it would leave a binding pointing at a registration that
    no longer exists — and a slot in that state still *looks* bound on the
    catalogue screen while resolving to nothing, so the feature it powers
    degrades silently and the screen says it is fine. Unbind first; that is one
    click and it is a decision somebody should make deliberately.

    **The vault entry goes with it.** A credential whose owner has been deleted
    is a secret nobody is managing and nobody will rotate.
    """
    from .. import ledger  # noqa: PLC0415
    from ..errors import invalid_action  # noqa: PLC0415

    row = _one(
        scoped,
        "SELECT id, key, name, provider, model_name, credential_ref "
        "FROM helix_model_registrations WHERE id = :m",
        m=model_id,
    )
    if row is None:
        raise not_found(message="No such model registration.")

    bound = [
        r.slot_key
        for r in scoped.session.execute(
            sqltext(
                "SELECT slot_key FROM helix_task_slot_mappings "
                " WHERE model_endpoint_id = :m ORDER BY slot_key"
            ),
            {"m": model_id},
        ).all()
    ]
    if bound:
        raise invalid_action(
            message=(
                f"{row.name} is bound to {len(bound)} task slot"
                f"{'' if len(bound) == 1 else 's'} and cannot be deleted."
            ),
            details={
                "slots": bound,
                "why": (
                    "A binding whose model no longer exists still reads as bound on "
                    "this screen while resolving to nothing, so the job it powers "
                    "degrades with no error to explain it."
                ),
                "remediation": "Point those slots at another model first, then delete this one.",
            },
        )

    # Through the vault seam, never raw SQL. The application role holds no
    # DELETE on the credential table by design, so the key is TOMBSTONED — the
    # material is destroyed and the row survives as the record that a
    # credential existed and when it went.
    key_removed = False
    if row.credential_ref:
        from ..connect import vault  # noqa: PLC0415

        key_removed = vault.forget(
            scoped, row.credential_ref, reason=f"model registration {row.name!r} deleted"
        )
    scoped.session.execute(
        sqltext("DELETE FROM helix_model_registrations WHERE id = :m"), {"m": model_id}
    )

    ledger.write(
        scoped,
        event_type="model.deleted",
        actor=ledger.Actor(actor_type="user", actor_id=str(scoped.principal.user_id)),
        subject_kind="model_registration",
        subject_id=model_id,
        # The registration row is gone, so the ledger is the only remaining
        # record of what was removed. It carries enough to reconstruct it.
        payload={
            "key": row.key,
            "name": row.name,
            "provider": row.provider,
            "model_name": row.model_name,
            "key_removed": key_removed,
        },
    )
    scoped.session.commit()

    return {
        "deleted": True,
        "name": row.name,
        "key_removed": key_removed,
        "note": (
            "The registration is gone and its key is destroyed. Two records "
            "survive on purpose: the ledger entry, and a tombstoned credential "
            "row — because \"there was never a key here\" and \"the key was "
            "destroyed\" are different answers, and both get asked."
        ),
    }
