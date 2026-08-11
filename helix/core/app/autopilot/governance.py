"""The governance ceiling — **the Autopilot is a delegate, never an exception**.

Three rules, and the second is the one that gets missed:

1. **It holds the acting person's permissions exactly, and never more.** Every
   Autopilot-initiated call resolves capability for the **principal of the
   current request**. There is no Autopilot service account, no Autopilot role,
   and no Autopilot row in the bindings table.

2. **``owner_user_id`` is not an authorisation input.** It records who *opened*
   the thread. A resident thread is re-entered months later, possibly by a
   different person — and if capability were derived from the owner, the second
   person would silently act with the first person's authority. That is a
   privilege-escalation defect sitting in the shipped schema, and it is closed
   here with a test rather than a comment.

3. **It prepares; it never approves.** Posting an approval *decision* is
   unreachable from any Autopilot code path, and promotion is **request-only,
   permanently**.

The one apparent exception is not one: **plan approval is the operator's own
approval against an ungated Dev lake**, so ``approved_by = the requesting user``
is legitimate. Routing it through the approval engine would make
``approver ≠ actor`` refuse every plan approval in the product.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

from ..db.session import Principal
from ..errors import (
    approval_not_permitted,
    capability_denied,
    not_found,
    not_interactive,
    synthetic_principal,
)

#: The nine identities, and what each may do. Every row is a test.
PERSONA_MATRIX: dict[str, dict[str, Any]] = {
    "super_admin": {
        "open_thread": True, "post_brief": True, "revise_plan": True, "approve_plan": True,
        "decide_mediation": True, "execute": True, "request_promotion": True,
        "approve_promotion": "if_not_requester",
    },
    "domain_admin": {
        "open_thread": True, "post_brief": True, "revise_plan": True, "approve_plan": True,
        "decide_mediation": True, "execute": True, "request_promotion": True,
        "approve_promotion": "if_not_requester",
    },
    "workspace_admin": {
        "open_thread": True, "post_brief": True, "revise_plan": True, "approve_plan": True,
        "decide_mediation": True, "execute": True, "request_promotion": True,
        "approve_promotion": "if_not_requester",
    },
    "creator": {
        "open_thread": True, "post_brief": True, "revise_plan": True,
        # Own plan, own lake. Dev is ungated, so this is the operator approving
        # their own working compile -- not a governance bypass.
        "approve_plan": "own", "decide_mediation": True, "execute": True,
        "request_promotion": True, "approve_promotion": False,
    },
    "reviewer": {
        "open_thread": "read", "post_brief": False,
        # A reviewer reads and comments; reshaping the plan is the author's act.
        # A reviewer who could silently strike items would be approving a plan
        # they had edited, which is the one thing this gate exists to prevent.
        "revise_plan": False, "approve_plan": False,
        "decide_mediation": "assigned", "execute": False,
        "request_promotion": False, "approve_promotion": "if_not_requester",
    },
    # 404, NOT 403. Existence does not leak -- the same rule the product picker
    # follows, where an unentitled product is omitted rather than greyed out.
    "consumer": {
        "open_thread": "not_found", "post_brief": "not_found",
        "revise_plan": "not_found", "approve_plan": "not_found", "decide_mediation": "not_found",
        "execute": "not_found", "request_promotion": "not_found",
        "approve_promotion": "not_found",
    },
    # Machines do not brief.
    "service_account": {
        "open_thread": "not_interactive", "post_brief": "not_interactive",
        "revise_plan": "not_interactive", "approve_plan": "not_interactive", "decide_mediation": "not_interactive",
        "execute": "not_interactive", "request_promotion": "not_interactive",
        "approve_promotion": "not_interactive",
    },
    # HARD REFUSE. An identity with no row in the person directory cannot be
    # dual-attributed, so it cannot act through a delegate at all.
    "root": {
        "open_thread": "synthetic", "post_brief": "synthetic",
        "revise_plan": "synthetic", "approve_plan": "synthetic", "decide_mediation": "synthetic",
        "execute": "synthetic", "request_promotion": "synthetic",
        "approve_promotion": "synthetic",
    },
    # The delegate itself.
    "autopilot": {
        "open_thread": None, "post_brief": None,
        # It drafts and it revises on instruction; it approves nothing.
        "revise_plan": True, "approve_plan": False, "decide_mediation": False,
        "execute": True, "request_promotion": True, "approve_promotion": False,
    },
}


@dataclass(frozen=True)
class ActingPrincipal:
    """Who is acting **right now** — resolved per request, never from a row.

    Constructed only by :func:`resolve`, which is why there is no path that
    builds one from a thread's ``owner_user_id``.
    """

    principal: Principal
    role: str
    capabilities: frozenset[str]

    @property
    def user_id(self) -> uuid.UUID | None:
        return self.principal.user_id


def resolve(principal: Principal, *, capabilities_client) -> ActingPrincipal:
    """Resolve capability for **the request principal**, on every request.

    The three hard refusals happen before anything else looks at a thread, a
    lake or a plan: an identity that may not act at all should not produce a
    "not found" for a resource it was never going to be allowed to touch, and
    should certainly not produce a partial side effect first.
    """
    if principal.is_synthetic:
        raise synthetic_principal(
            details={"principal": str(principal.user_id)},
            message=(
                "This is the synthetic all-zeros superuser. It has no row in the "
                "person directory, so nothing it did could be attributed to a "
                "human — which is what dual attribution exists to guarantee."
            ),
        )

    if principal.actor_kind == "service_account":
        raise not_interactive(
            details={"principal": str(principal.user_id)},
        )

    caps = capabilities_client.capabilities_for(principal)
    return ActingPrincipal(
        principal=principal,
        role=caps.get("role", "consumer"),
        capabilities=frozenset(caps.get("actions", [])),
    )


def check(acting: ActingPrincipal, action: str, *, owns_resource: bool = False) -> None:
    """Enforce the persona matrix. **Never reads a resource's owner column.**

    ``owns_resource`` is passed in by the caller from a comparison it made
    explicitly — it is never derived here, so there is no code path in this
    module that could accidentally treat a stored owner as an authorisation
    input.
    """
    row = PERSONA_MATRIX.get(acting.role)
    if row is None:
        raise capability_denied(details={"role": acting.role, "action": action})

    verdict = row.get(action)

    if verdict == "not_found":
        # 404, deliberately. A 403 confirms the resource is real, which is the
        # fact being protected.
        raise not_found()
    if verdict == "not_interactive":
        raise not_interactive()
    if verdict == "synthetic":
        raise synthetic_principal()
    if verdict is True:
        return
    if verdict == "own" and owns_resource:
        return
    if verdict in ("read", "assigned") and action == "open_thread":
        return

    raise capability_denied(
        details={"role": acting.role, "action": action},
        message=f"A {acting.role.replace('_', ' ')} may not {action.replace('_', ' ')}.",
    )


def refuse_approval_from_autopilot(actor_kind: str) -> None:
    """The wall. **Unreachable, not merely refused.**

    Called at the top of every approval route. The Autopilot may prepare any
    approval request in the product and may decide none of them, and promotion
    is request-only permanently rather than pending a future permission model.
    """
    if actor_kind == "autopilot":
        raise approval_not_permitted()


def authorisation_note(thread_owner_id: uuid.UUID | None, acting: ActingPrincipal) -> dict:
    """Surface the distinction the schema cannot enforce on its own.

    Returned on thread reads so a UI can show *"opened by X · you are acting as
    Y"* — which is how a person notices they are in someone else's thread before
    doing something surprising in it.
    """
    return {
        "opened_by": str(thread_owner_id) if thread_owner_id else None,
        "acting_as": str(acting.user_id) if acting.user_id else None,
        "capability_source": "request principal",
        "note": (
            "Capability comes from who is acting now, never from who opened the "
            "thread. Re-entering a months-old thread does not inherit the "
            "opener's authority."
        ),
    }
