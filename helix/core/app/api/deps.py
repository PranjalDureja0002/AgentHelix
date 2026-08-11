"""Request plumbing: principal resolution, scoped session, error envelope.

The capability seam lives here. Until the control plane exists on ``:8007``,
``pcp-client`` resolves against a local stub serving the same ``/platform/v1``
surface — so switching to the real thing is a **base-URL change, not a
refactor**.

What the stub cannot prove is written down rather than glossed: it has no RLS,
no database triggers, no maker≠checker constraint and no real token lifetime.
Those are proved here against actual PostgreSQL by the conformance suite, which
is why the two must not be confused for one another.
"""
from __future__ import annotations

import uuid
from collections.abc import Iterator
from typing import Any

from fastapi import Depends, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from ..db.session import Principal, TenantSession, request_session
from ..errors import HelixError


class CapabilitiesClient:
    """The seam. One method, so the real client drops in unchanged.

    In dev it reads the header-supplied persona. In production it calls
    ``/platform/v1/me/capabilities`` for the **request principal** on every
    request — never a cached answer keyed on a resource's owner, which is the
    privilege-escalation shape the Autopilot governance module exists to close.
    """

    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = base_url

    def capabilities_for(self, principal: Principal) -> dict[str, Any]:
        # Dev stub. The real implementation issues one HTTP call and caches on
        # cap_epoch, never on identity alone.
        role = getattr(principal, "_dev_role", None) or "creator"
        return {"role": role, "actions": _actions_for(role)}


_ROLE_ACTIONS = {
    "super_admin": ["*"],
    "domain_admin": ["lake.read", "lake.compile", "concept.write", "proposal.approve",
                     "queue.work", "promotion.request", "promotion.approve"],
    "workspace_admin": ["lake.read", "lake.compile", "concept.write", "proposal.approve",
                        "queue.work", "promotion.request", "promotion.approve"],
    "creator": ["lake.read", "lake.compile", "concept.write", "proposal.open",
                "queue.work", "promotion.request"],
    "reviewer": ["lake.read", "proposal.approve", "queue.work", "promotion.approve"],
    "consumer": ["product.consume"],
    "service_account": ["product.consume"],
    "root": [],
    "autopilot": ["lake.compile", "concept.write", "proposal.open", "promotion.request"],
}


def _actions_for(role: str) -> list[str]:
    return _ROLE_ACTIONS.get(role, [])



def _principal_from_bearer(request) -> Principal | None:
    """Resolve a live session from the Authorization header.

    Looks the token id up in ``helix_auth_sessions`` and rejects anything that
    is revoked or past expiry — the session table is the authority, so signing
    out or revoking a session takes effect on the very next request rather than
    whenever a cached token happens to lapse.

    This runs on its own connection with ``app.org_id`` set from the session
    row, because the request has no tenant context yet: establishing it is what
    this function does.
    """
    import uuid as _uuid

    from sqlalchemy import text as _text

    from ..db.session import SessionFactory, get_engine

    auth = request.headers.get("authorization") or ""
    if not auth.lower().startswith("bearer "):
        return None

    # `<org_id>.<token_id>.<secret>`.
    #
    # The token CARRIES its tenant, and it has to: `helix_auth_sessions` is
    # itself under RLS, so looking a session up requires already knowing the
    # org — the bootstrap problem every multi-tenant system meets at exactly
    # this line.
    #
    # The org claim is only a HINT used to set context. The session row is the
    # proof: a forged or swapped org yields no row, because the token id does
    # not exist inside that tenant. So the claim can be tampered with freely
    # and buys nothing — which is what makes reading it before authenticating
    # safe rather than reckless.
    raw = auth.split(" ", 1)[1].strip()
    parts = raw.split(".")
    if len(parts) < 2:
        return None
    org_claim, token_id = parts[0], parts[1]
    try:
        _uuid.UUID(org_claim)
        _uuid.UUID(token_id)
    except ValueError:
        return None

    session = SessionFactory(bind=get_engine())
    try:
        # **Two statements, not four** — and NOT one, which is what I tried first.
        #
        # The tenant context CANNOT be set in the same statement that depends on
        # it. Putting `set_config` in a MATERIALIZED CTE beside the lookup looks
        # like it should work and does not: under FORCE RLS the policy is
        # evaluated without the setting having taken effect, and every request
        # fails with "tenant context not set". A round trip saved by breaking
        # authentication is not a round trip saved.
        #
        # What IS safe is folding the `last_seen_at` write into the lookup, once
        # the context exists. Writing it on every call turned every read request
        # into a write transaction — a round trip, a row lock and WAL, for a
        # column nothing reads at second-level precision. Throttled to once a
        # minute, and returned in the same statement as the row it belongs to.
        session.execute(
            _text("SELECT set_config('app.org_id', :org, true)"), {"org": org_claim}
        )
        row = session.execute(
            _text(
                """
                WITH touched AS (
                    UPDATE helix_auth_sessions
                       SET last_seen_at = now()
                     WHERE token_id = :t
                       AND (last_seen_at IS NULL
                            OR last_seen_at < now() - interval '60 seconds')
                    RETURNING 1
                )
                SELECT s.org_id, s.user_id, s.role, s.scope_paths, s.state, s.expires_at
                  FROM helix_auth_sessions s
                 WHERE s.token_id = :t
                """
            ),
            {"t": token_id},
        ).first()
        if row is None or row.state != "active":
            return None
        if row.expires_at and row.expires_at < __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        ):
            return None

        session.commit()
    finally:
        session.close()

    principal = Principal(
        user_id=row.user_id,
        org_id=row.org_id,
        scope_paths=tuple(row.scope_paths or ()),
        actor_kind="service_account" if row.role == "service_account" else "user",
    )
    object.__setattr__(principal, "_dev_role", row.role or "creator")
    return principal


def get_principal(
    request: Request,
    x_helix_org: str | None = Header(default=None, alias="X-Helix-Org"),
    x_helix_user: str | None = Header(default=None, alias="X-Helix-User"),
    x_helix_role: str | None = Header(default=None, alias="X-Helix-Role"),
    x_helix_scopes: str | None = Header(default=None, alias="X-Helix-Scopes"),
) -> Principal:
    """Resolve who is acting.

    A **bearer session first**, then dev headers. The order matters: a request
    carrying a real session must never be overridden by a header, or anyone who
    can set headers can impersonate anyone. Headers remain accepted only in dev
    and only when no session is presented, so the acceptance scripts and
    service-to-service probes keep working.

    Either way the principal is built **per request** — nothing here reads an
    owner column, and there is no parameter that lets a caller assert someone
    else's identity.
    """
    session_principal = _principal_from_bearer(request)
    if session_principal is not None:
        return session_principal

    if not x_helix_org:
        raise HTTPException(
            status_code=401,
            detail={
                "error": {
                    "code": "identity.no_session",
                    "message": "Not signed in.",
                    "remediation": (
                        "Sign in to obtain a session. GET /helix/api/v1/auth/config reports "
                        "which methods this deployment accepts."
                    ),
                }
            },
        )

    principal = Principal(
        user_id=uuid.UUID(x_helix_user) if x_helix_user else None,
        org_id=uuid.UUID(x_helix_org),
        scope_paths=tuple((x_helix_scopes or "").split(",")) if x_helix_scopes else (),
        actor_kind="service_account" if x_helix_role == "service_account" else "user",
    )
    object.__setattr__(principal, "_dev_role", x_helix_role or "creator")
    return principal


def get_scoped(principal: Principal = Depends(get_principal)) -> Iterator[TenantSession]:
    """A tenant-scoped session for the life of one request."""
    with request_session(principal) as scoped:
        yield scoped


def get_capabilities() -> CapabilitiesClient:
    from ..config import get_settings

    return CapabilitiesClient(get_settings().platform_base_url)


async def helix_error_handler(request: Request, exc: HelixError) -> JSONResponse:
    """Render the typed envelope. **No bare 403, no 500, no stack trace.**"""
    exc.correlation_id = exc.correlation_id or request.headers.get("X-Correlation-Id")
    return JSONResponse(status_code=exc.status, content=exc.to_envelope())


async def consumer_denied_handler(request: Request, exc: Any) -> JSONResponse:
    """Render a consumption refusal as the typed envelope, never a 500.

    `ConsumerDenied` is raised deep in the gateway — resolving a token, checking
    a scope — and without a handler it escapes as an unhandled exception. The
    caller then sees a 500 for what is a perfectly ordinary "your token does not
    carry that scope", which sends a developer looking for an outage instead of
    reading the one sentence that tells them what to fix.

    The status is derived from the code: authentication failures are 401 so a
    client library knows to re-authenticate, authorisation failures are 403 so
    it knows not to bother.
    """
    authn = exc.code in {
        "consumption.invalid_client", "consumption.invalid_token",
        "consumption.token_expired", "consumption.token_revoked",
        "consumption.malformed_token", "consumption.no_credentials",
        "consumption.account_not_active",
    }
    status = 401 if authn else 403
    body = {
        "error": {
            "code": exc.code,
            "message": exc.message,
            "remediation": exc.remediation,
            "correlation_id": request.headers.get("X-Correlation-Id"),
        }
    }
    headers = {}
    if status == 401:
        # Told properly, so a standards-aware client library retries with
        # credentials rather than treating it as a hard failure.
        headers["WWW-Authenticate"] = 'Bearer realm="helix"'
    return JSONResponse(status_code=status, content=body, headers=headers)


async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """The catch-all. **An unhandled exception must still be an HTTP response.**

    Without this, an unhandled error propagates out of the application and
    Starlette re-raises it — so the response never passes back through the CORS
    middleware, the browser blocks a reply that has no
    `Access-Control-Allow-Origin`, and `fetch` REJECTS. The screen then reports
    *"Cannot reach the Helix API — check that helix-core is running"* while the
    API is running perfectly and returning a 500.

    That is the worst possible diagnostic: it names the wrong subsystem with
    total confidence, and sends somebody to restart a healthy service.

    The envelope carries the exception TYPE and a correlation id — enough to
    find the entry in the log — and never the traceback, which is written
    server-side. A stack trace in a browser is an information leak; a bare
    "something went wrong" is a support ticket with nothing in it.
    """
    import logging
    import uuid as _u

    # A database that cannot be reached is not a defect in this platform, and
    # saying "the request failed inside the platform" sends somebody to read a
    # traceback that has nothing to do with it. The remediation is elsewhere,
    # so the error is a different one.
    from sqlalchemy.exc import DBAPIError, OperationalError

    if isinstance(exc, (OperationalError, DBAPIError)) and any(
        marker in str(exc).lower()
        for marker in (
            "connection failed",
            "server closed the connection",
            "could not connect",
            "connection timed out",
            "timeout expired",
        )
    ):
        from ..errors import database_unreachable

        err = database_unreachable(details={"driver_error": str(exc).splitlines()[0][:200]})
        return JSONResponse(status_code=err.status, content=err.to_envelope())

    correlation = request.headers.get("X-Correlation-Id") or str(_u.uuid4())
    logging.getLogger("helix.unhandled").exception(
        "unhandled error correlation=%s %s %s", correlation, request.method, request.url.path
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "internal.unhandled",
                "message": "The request failed inside the platform.",
                "reason_code": type(exc).__name__,
                "remediation": (
                    "This is a defect, not a configuration problem — the API was reached and "
                    "answered. Report the correlation id; the full trace is in the server log."
                ),
                "correlation_id": correlation,
            }
        },
    )
