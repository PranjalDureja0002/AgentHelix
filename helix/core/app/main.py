"""Helix core — the FastAPI entrypoint. Port 8100.

Run::

    uvicorn app.main:app --port 8100

Three things happen at import that are worth stating, because each is a rule
rather than a convenience:

* **The typed error envelope is installed as the exception handler**, so every
  refusal in the product comes out the same shape. No bare 403, no stack trace,
  no 500 that a caller has to guess at.
* **No table creation at boot.** Migrations run as their own step, deliberately:
  a process that creates tables while serving traffic is how AgentCore's boot
  sequence ends up marking migrations complete without running them.
* **The database is verified, not assumed.** Startup checks it is reachable and
  that the lineage has been applied, and says so plainly rather than failing on
  the first request with a confusing error.
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text as sqltext

from . import __version__
from .api.deps import (
    consumer_denied_handler,
    helix_error_handler,
    unhandled_error_handler,
)
from .api.auth_routes import router as auth_router
from .api.build_routes import router as build_router
from .api.compile_routes import router as compile_router
from .api.model_routes import router as model_router
from .api.playground_routes import router as playground_router
from .api.catalogue_routes import router as catalogue_router
from .api.ontology_routes import router as ontology_router
from .api.reconcile_routes import router as reconcile_router
from .api.induct_routes import router as induct_router
from .api.pulse_routes import router as pulse_router
from .api.rule_routes import router as rule_router
from .api.rdf_routes import router as rdf_router
from .api.gateway_routes import router as gateway_router
from .api.consumer_routes import router as consumer_router
from .api.mcp_routes import router as mcp_v2_router
from .api.upload_routes import router as upload_router
from .api.steward_surfaces import router as steward_surfaces_router
from .api.work_routes import router as work_router
from .api.editor_routes import router as editor_router
from .api.product_routes import router as product_router
from .api.release_routes import router as release_router
from .api.steward_routes import router as steward_router
from .api.platform_routes import router as platform_router
from .api.routes import router
from .config import get_settings
from .db.session import get_engine
from .errors import HelixError
from .gateway.identity import ConsumerDenied

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Verify rather than assume. A clear message at boot beats a confusing one
    # on the first request.
    try:
        with get_engine().connect() as conn:
            applied = conn.execute(
                sqltext("SELECT to_regclass('public.alembic_version_helix') IS NOT NULL")
            ).scalar_one()
            if not applied:
                print(
                    "! The Helix lineage has not been applied to this database.\n"
                    "  Run:  cd helix/core && alembic upgrade head\n"
                    "  Migrations are a separate step on purpose: a process that "
                    "creates tables while serving traffic is how a boot sequence "
                    "ends up marking migrations done without running them."
                )
            else:
                head = conn.execute(
                    sqltext("SELECT version_num FROM alembic_version_helix")
                ).scalar_one_or_none()
                print(f"· Helix lineage at {head}")
    except Exception as exc:  # noqa: BLE001
        print(f"! Cannot reach PostgreSQL: {exc}")
        print("  Helix has no SQLite fallback: the tenancy model is built from "
              "PostgreSQL features SQLite does not have.")
    yield


app = FastAPI(
    title="Context Helix · core",
    version=__version__,
    description=(
        "The governed semantic core: typed graph, OKF v0.2 with attestation, "
        "seed-and-edge-walk retrieval with constraint completeness, the Atlas "
        "stewardship surfaces, and the Autopilot."
    ),
    lifespan=lifespan,
)

app.add_exception_handler(HelixError, helix_error_handler)
# A consumption refusal is an ordinary outcome with a reason, not a crash.
# Without this it escapes as a 500 and sends a developer hunting an outage
# instead of reading the sentence that says which scope they are missing.
app.add_exception_handler(ConsumerDenied, consumer_denied_handler)
# The catch-all, registered so an unhandled error is still an HTTP response
# that passes back through CORS. Without it the browser blocks the reply and
# the UI reports the API as unreachable while it is answering fine.
app.add_exception_handler(Exception, unhandled_error_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
# The read surface the platform UI is built on.
app.include_router(platform_router)
# The write surface: create a connection, a lake, a context product.
# Sign-in, session and capabilities.
app.include_router(auth_router)
# Document upload, so the file connector is reachable from a browser —
# `root_path` alone is a SERVER path the user cannot know.
#
# **Registered BEFORE build_router deliberately.** Both mount paths under
# `/connections`, and build's `/connections/{connection_id}` takes a UUID. A
# literal like `/connections/upload-limits` reaching that route first does not
# fall through to this one — FastAPI parses `upload-limits` as a UUID, fails,
# and answers 422. Literal paths must therefore be registered ahead of the
# parameterised sibling. `test_route_order.py` holds this.
app.include_router(upload_router)
app.include_router(build_router)
# Staged compile, its narration, and the mediation checkpoint.
app.include_router(compile_router)
# Atlas verification (gate 3) and the Dev release (gate 4).
app.include_router(steward_router)
# Dev -> Test -> Prod, and the four-eyes gate.
app.include_router(release_router)
# The Playground — ask as a chosen consumer, never as yourself.
app.include_router(playground_router)
# The Context Product cockpit — product meaning over the lake's shared layer.
app.include_router(product_router)
# The model catalogue — which models are allowed, and under whose key.
app.include_router(model_router)
# The structured editors. Frontmatter is a storage format, never a UI —
# these serve the per-type form definition AND the one write path that
# keeps 'editing meaning resets certification' true for every field.
app.include_router(editor_router)
# The Catalogue shelves beyond connections and models: MCP servers, the
# governed reference tools behind deterministic arithmetic, governed
# Skills, and the internal product exchange.
app.include_router(catalogue_router)
# The Ontology Hub: browse published packs, preview one against a lake, propose,
# and accept. Only accept writes, and it writes through the normal concept and
# edge path so an imported concept behaves like a hand-authored one afterwards.
app.include_router(ontology_router)
# Mediation: the conflict queue, one card, and the decision. Deciding and
# applying stay separate — UNIFY refuses while anything is unresolved.
app.include_router(reconcile_router)
# Induction: propose meaning FROM the customer's schemas and documents. The
# schema half costs no model calls, so it works with nothing bound.
app.include_router(induct_router)
# Pulse: capture tiers reported honestly, and the derivation loop that decides
# what flows silently and what stops to ask a person.
app.include_router(pulse_router)
# Decision rules: a Business Rule that can be evaluated, not only read. The
# arithmetic happens here, in Python, never in a model.
app.include_router(rule_router)
# RDF out and a SPARQL door. Projected on demand and discarded — Postgres stays
# the system of record, so there is nothing to fall out of sync.
app.include_router(rdf_router)
# The consumption surface. `/v2` is the door outside agents read through, and
# it is versioned because it is a published contract with people we cannot
# coordinate a change with.
app.include_router(gateway_router)
# The other side of that door: registering robots, issuing grants, revoking
# either. Publishing puts a product on the shelf; a grant decides who may read.
app.include_router(consumer_router)
# MCP: a second PROTOCOL, never a second policy. Same tokens, same scopes, same
# masking, same metering — a surface that governed differently would be the way
# around the gate rather than a way through it.
app.include_router(mcp_v2_router)
# My Work's verbs. `claim` and `resolve` lived in atlas/queue.py and were
# never exposed, which is why every button on that screen did nothing.
app.include_router(work_router)
# The four steward surfaces inside a lake: certification, scorecards,
# bulk operations and time-travel.
app.include_router(steward_surfaces_router)


@app.get("/health", tags=["ops"])
def health() -> dict:
    """Liveness. Deliberately does not touch the database.

    A health check that fails when the database blips takes the process out of
    rotation for a condition restarting it will not fix.
    """
    return {"status": "ok", "unit": "helix-core", "version": __version__}


@app.get("/ready", tags=["ops"])
def ready() -> dict:
    """Readiness. This one *does* check the database, and the lineage."""
    try:
        with get_engine().connect() as conn:
            conn.execute(sqltext("SELECT 1"))
            head = conn.execute(
                sqltext("SELECT version_num FROM alembic_version_helix")
            ).scalar_one_or_none()
        return {"status": "ready", "lineage": head}
    except Exception as exc:  # noqa: BLE001
        return {"status": "not_ready", "detail": str(exc)[:300]}
