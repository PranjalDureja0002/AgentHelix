"""Helix core settings.

Everything is overridable by environment or a repo-root ``.env``. Two rules
shape this file:

* **No SQLite.** ``TECH_STACK.md`` §1 — *"SQLite cannot be the production
  database… Choosing SQLite doesn't weaken the tenancy model, it removes it."*
  The isolation model rests on ``set_config('app.org_id',$1,true)``,
  ``FORCE ROW LEVEL SECURITY``, a non-owning ``NOBYPASSRLS`` role,
  ``security_invoker`` views and pgvector — none of which SQLite has. A
  non-PostgreSQL URL is refused at import time rather than degrading quietly.

* **Nothing calls a cloud SDK directly.** Model inference, storage, queue and
  KMS each sit behind an interface (``TECH_STACK.md`` §7), because the BYO-cloud
  commitment turns every direct call into a future rewrite. The one that bites
  hardest is credentials — without the abstraction, a provider credential object
  ends up in forty files.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# app/ -> core/ -> helix/ -> <repo root>
CORE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = CORE_ROOT.parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(REPO_ROOT / ".env"), str(CORE_ROOT / ".env")),
        env_file_encoding="utf-8",
        # Every variable is HELIX_-prefixed. Three products share one database
        # and one deployment environment, so a bare DATABASE_URL would be
        # ambiguous at best and would silently pick up AgentCore's at worst.
        env_prefix="HELIX_",
        extra="ignore",
    )

    app_name: str = "Context Helix · core"
    app_env: str = "dev"
    port: int = 8100

    # ------------------------------------------------------------------ #
    #  Database — PostgreSQL 16+ only.
    # ------------------------------------------------------------------ #
    #  Two URLs, deliberately.
    #
    #  * `database_url` is the APPLICATION connection. It must resolve to a
    #    non-owning role with NOBYPASSRLS (helix_app_rw). Everything a request
    #    or a job touches goes through it, under a tenant context.
    #
    #  * `migration_database_url` is the OWNER connection. It runs migrations
    #    and nothing else. Separating them is what lets the conformance suite
    #    assert the application role does not own its own tables — the single
    #    most common way a fully-configured tenancy model turns out to have no
    #    tenancy (TECH_STACK.md §4.1).
    database_url: str = Field(
        default="",
        description="helix_app_rw connection. NOBYPASSRLS, non-owning.",
    )
    migration_database_url: str = Field(
        default="",
        description="helix_owner connection. Migrations only; never serves requests.",
    )

    # Transaction-mode pooling is the reference deployment. Session mode is
    # prohibited: it leaks app.org_id across recycled backends, which is a
    # cross-tenant read that every other control would still report as correct.
    db_pool_size: int = 10
    db_max_overflow: int = 5
    #: How long to wait for a TCP+startup handshake before giving up.
    #: **Without this psycopg waits indefinitely**, so a database that accepts
    #: the socket and never answers — a suspended serverless compute, exactly
    #: what a scale-to-zero Postgres does — makes every request hang until the
    #: browser's own timeout fires. The screen then blames the API, which
    #: answered fine; it was waiting on the database.
    #: **Per host, not per attempt.** The Neon pooler resolves to three A
    #: records and psycopg tries each in turn, so the worst case is this × 3.
    #: At 10s that was 30s — exactly the client's own budget, so the browser
    #: gave up at the same moment the server was about to explain itself, and
    #: the user saw a generic timeout instead of the real reason.
    #:
    #: 5s × 3 = 15s: comfortably inside the budget, and still long enough for a
    #: serverless compute that is genuinely waking (a Neon cold start answers
    #: the SSLRequest in well under a second once the compute is up).
    db_connect_timeout_s: int = 5
    db_statement_timeout_ms: int = 30_000
    db_lock_timeout_ms: int = 60_000

    # ------------------------------------------------------------------ #
    #  Cache — Valkey/Redis. PURE CACHE, nothing authoritative.
    # ------------------------------------------------------------------ #
    #  Every key carries a hard product prefix, built in one function with a
    #  test guarding it (infra_decisions.md §6 condition 2). On a shared
    #  instance an unauthenticated flush endpoint elsewhere in the estate can
    #  wipe this cache; that is survivable ONLY because nothing here is
    #  authoritative and everything rebuilds from PostgreSQL.
    redis_url: str = "redis://localhost:6379/0"
    redis_key_prefix: str = "helix:"
    autopilot_hot_ttl_seconds: int = 86_400

    # ------------------------------------------------------------------ #
    #  The platform control plane.
    # ------------------------------------------------------------------ #
    #  :8007 does not exist yet — it is another track. pcp-client binds to the
    #  local stub serving the same /platform/v1 surface, so the switch to the
    #  real control plane is a base-URL change and not a refactor.
    platform_base_url: str = "http://localhost:8107/platform/v1"
    platform_contract_version: str = "1"

    # Model access goes through the platform model-service on :8001, never a
    # direct provider SDK. Until it exists the stub speaks the same shape.
    model_service_url: str = "http://localhost:8107/v1"

    # ------------------------------------------------------------------ #
    #  Object storage and per-lake git.
    # ------------------------------------------------------------------ #
    object_store_endpoint: str = "http://localhost:9000"
    object_store_bucket: str = "helix"
    git_base_url: str = "http://localhost:3300"

    # ------------------------------------------------------------------ #
    #  Retrieval budget — a contract enforced by a test, not an aspiration.
    #  Helix-owned hops only; the model call and the source read belong to
    #  other tracks and are excluded so a slow model never masks a slow walk.
    # ------------------------------------------------------------------ #
    retrieval_budget_ms: int = 450
    retrieval_max_depth: int = 3
    retrieval_max_frontier: int = 400
    retrieval_max_nodes: int = 120
    retrieval_seed_limit: int = 8
    hnsw_ef_search: int = 100

    cors_origins: list[str] = [
        "http://localhost:3200",
        "http://127.0.0.1:3200",
        "http://localhost:8104",
    ]

    @field_validator("database_url", "migration_database_url")
    @classmethod
    def _must_be_postgres(cls, v: str, info) -> str:
        if not v:
            return v
        if not v.startswith(("postgresql://", "postgresql+psycopg://", "postgres://")):
            raise ValueError(
                f"{info.field_name} must be a PostgreSQL URL. "
                "SQLite is not a supported backend for Helix at any tier: the "
                "isolation model is built from set_config('app.org_id',...), "
                "FORCE ROW LEVEL SECURITY, a non-owning NOBYPASSRLS role, "
                "security_invoker views and pgvector. Pointing this at SQLite "
                "does not weaken the tenancy model, it removes it."
            )
        # SQLAlchemy needs the driver named explicitly.
        if v.startswith("postgresql://"):
            v = v.replace("postgresql://", "postgresql+psycopg://", 1)
        elif v.startswith("postgres://"):
            v = v.replace("postgres://", "postgresql+psycopg://", 1)
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()
