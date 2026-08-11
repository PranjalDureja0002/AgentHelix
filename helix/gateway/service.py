"""Helix Gateway — the public door. Port 8101.

One door, three consumption modes, one policy check. Whatever a consumer calls —
``ask``, a Mode-2 primitive, or an export — the same checks run: grant validity,
stage pinning, masking, row filters, quota, ledger.

Separate from core deliberately. The Gateway is the only unit exposed to
consumers, so it is the only one that has to be hardened against untrusted
callers; keeping it apart means core's surface never has to assume hostile
input.
"""
from __future__ import annotations

import sys
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))

from fastapi import Depends, FastAPI, Header, HTTPException  # noqa: E402
from pydantic import BaseModel  # noqa: E402

from app import ledger  # noqa: E402
from app.api.deps import get_scoped, helix_error_handler  # noqa: E402
from app.db.session import TenantSession  # noqa: E402
from app.errors import HelixError  # noqa: E402
from app.gateway import modes, pep  # noqa: E402

api = FastAPI(
    title="Context Helix · Gateway",
    version="0.1.0",
    description=(
        "Mode 1 ask, Mode 2 primitives, and the governed agent-bundle export. "
        "A grant confers READ authority only."
    ),
)
api.add_exception_handler(HelixError, helix_error_handler)


def _grant(scoped: TenantSession, token: str | None) -> pep.Grant:
    if not token:
        raise HTTPException(
            status_code=401,
            detail={
                "error": {
                    "code": "grant.missing",
                    "message": "No grant presented.",
                    "remediation": "Send X-Helix-Grant.",
                }
            },
        )
    return pep.resolve_grant(scoped, token_or_id=token)


class AskRequest(BaseModel):
    question: str


@api.post("/gw/v1/ask", tags=["mode1"])
def ask(
    body: AskRequest,
    x_helix_grant: str | None = Header(default=None, alias="X-Helix-Grant"),
    scoped: TenantSession = Depends(get_scoped),
) -> dict:
    """Room service: the whole pipeline runs server-side."""
    grant = _grant(scoped, x_helix_grant)
    return modes.ask(
        scoped,
        question=body.question,
        grant=grant,
        actor=ledger.Actor.service_account(grant.consumer_id, grant.on_behalf_of_user_id),
    )


@api.get("/gw/v1/index", tags=["mode2"])
def index(
    x_helix_grant: str | None = Header(default=None, alias="X-Helix-Grant"),
    scoped: TenantSession = Depends(get_scoped),
) -> dict:
    """The product's table of contents — where the bundle's index surfaces."""
    return modes.index(scoped, grant=_grant(scoped, x_helix_grant))


@api.get("/gw/v1/search", tags=["mode2"])
def search(
    query: str,
    limit: int = 10,
    x_helix_grant: str | None = Header(default=None, alias="X-Helix-Grant"),
    scoped: TenantSession = Depends(get_scoped),
) -> dict:
    return modes.search(
        scoped, query=query, grant=_grant(scoped, x_helix_grant), limit=limit
    )


@api.get("/gw/v1/concept", tags=["mode2"])
def get_concept(
    path: str,
    x_helix_grant: str | None = Header(default=None, alias="X-Helix-Grant"),
    scoped: TenantSession = Depends(get_scoped),
) -> dict:
    return modes.get_concept(scoped, path=path, grant=_grant(scoped, x_helix_grant))


@api.get("/gw/v1/traverse", tags=["mode2"])
def traverse(
    from_path: str,
    depth: int = 2,
    x_helix_grant: str | None = Header(default=None, alias="X-Helix-Grant"),
    scoped: TenantSession = Depends(get_scoped),
) -> dict:
    """Let their agent walk the graph — bounded exactly as ours is."""
    return modes.traverse(
        scoped, grant=_grant(scoped, x_helix_grant), from_path=from_path, depth=depth
    )


@api.get("/gw/v1/export/agent-bundle", tags=["export"])
def export_bundle(
    product_version: str = "0.0.0",
    x_helix_grant: str | None = Header(default=None, alias="X-Helix-Grant"),
    scoped: TenantSession = Depends(get_scoped),
) -> dict:
    """One SKILL.md per Skill, version-stamped, each linking to its live concept."""
    grant = _grant(scoped, x_helix_grant)
    files = modes.export_agent_bundle(
        scoped, grant=grant, product_version=product_version
    )
    return {
        "files": files,
        "warning": (
            "This bundle carries the files but none of the machinery. Retrieval, "
            "masking, governed SQL, citations and revocation all live at the "
            "platform boundary and do not travel with the export."
        ),
    }


@api.get("/health", tags=["ops"])
def health() -> dict:
    return {"status": "ok", "unit": "helix-gateway"}
