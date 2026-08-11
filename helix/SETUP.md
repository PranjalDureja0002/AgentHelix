# Context Helix — setup and operations

Everything needed to run, migrate, seed and verify Helix locally.
Commands are **Windows PowerShell**; the repo root is assumed to be
`C:\Users\durej\Downloads\Helix\contextlayer`.

> This supersedes the root `SETUP.md`, which describes the POC at its old path.

---

## 0 · What you are running

Helix is **five deployable units plus a frontend**, laid out exactly as they
will sit in `CorePlatform/` — so the transplant is `git mv helix/ …/helix/`.

| Unit | Port | What it owns |
|---|---|---|
| `helix/core` | **8100** | graph · OKF v0.2 · attestation · retrieval · Atlas · Autopilot · Connect · Pulse · Learn |
| `helix/gateway` | **8101** | the public door — Mode 1 `ask`, Mode 2 primitives, agent-bundle export |
| `helix/workers` | **8102** | derivation, embeddings, SLA sweeps, snapshots *(health port only)* |
| `helix/sandbox` | **8103** | the attester — **no credentials, no network** *(health port only)* |
| `helix/copilot` | **8104** | the reference Mode-2 consumer, on a separate origin |
| `helix/frontend` | **3200** | Retrieval Inspector · Atlas · Composer · Learn |

**There is no SQLite fallback, at any tier.** The isolation model is built from
`set_config('app.org_id',$1,true)`, `FORCE ROW LEVEL SECURITY`, a non-owning
`NOBYPASSRLS` role, `security_invoker` views and pgvector. Pointing Helix at
SQLite does not weaken the tenancy model — it removes it.

---

## 1 · Database

Any PostgreSQL 16+ with `pgcrypto`, `citext`, `ltree`, `vector`, `btree_gin`
and `pg_trgm`. Two URLs, deliberately:

| Variable | Role | Endpoint |
|---|---|---|
| `HELIX_MIGRATION_DATABASE_URL` | owner — migrations **only**, never serves a request | direct (non-pooled) |
| `HELIX_DATABASE_URL` | `helix_app_rw` — NOBYPASSRLS, owns nothing | pooled (transaction mode) |

Splitting them is what lets the conformance suite assert the application role
does not own its own tables — the most common way a fully-configured tenancy
model turns out to have no tenancy.

> **The Neon landmine.** Roles created through the Console, API or CLI are
> granted `neon_superuser`, which carries **`BYPASSRLS`** — that role reads every
> tenant's rows while your policies look perfectly configured. On this database
> `neondb_owner` **does** have it, verified. The bootstrap therefore creates
> `helix_app_rw` with plain SQL and refuses to report success if it comes out
> with BYPASSRLS.

```powershell
cd C:\Users\durej\Downloads\Helix\contextlayer

# One-off: extensions, roles, tenancy conventions, CI assertion views.
.\.venv\Scripts\python.exe helix\core\scripts\bootstrap_db.py `
  "<owner-connection-string>" --app-password "<choose-one>"

# Write both URLs into .env (gitignored).
```

---

## 2 · Install and migrate

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r helix\core\requirements.txt

cd helix\core
..\..\.venv\Scripts\python.exe -m alembic upgrade head
```

Migrations are a **separate step on purpose**. A process that creates tables
while serving traffic is how a boot sequence ends up marking migrations complete
without running them — and the resulting data loss is discovered months later.

Verify what actually landed:

```powershell
..\..\.venv\Scripts\python.exe scripts\db_state.py
# 67 tables, all tenant tables showing RLS+FORCE
```

---

## 3 · The suite that must pass before anything is believed

```powershell
cd helix\core

# Written FIRST, before any feature. It asserts, against whatever PostgreSQL it
# points at: FORCE RLS on every tenant table; the connected role is NOBYPASSRLS,
# NOSUPERUSER and non-owning; every view is security_invoker; a cross-org read
# returns ZERO rows; and app.org_id does not survive a pool checkout.
..\..\.venv\Scripts\python.exe -m pytest tests\conformance -q

# The attester: hermetic, deterministic, and all six adversarial cases refused
# with distinct, non-accusatory reasons.
..\..\.venv\Scripts\python.exe -m pytest tests\attest -q

# Constraint completeness — the single most important behaviour in the product.
..\..\.venv\Scripts\python.exe -m pytest tests\retrieval -q

# Everything.
..\..\.venv\Scripts\python.exe -m pytest tests -q
```

---

## 4 · Seed a working lake

```powershell
cd helix\core
..\..\.venv\Scripts\python.exe scripts\seed_lake.py          # or --reset
```

Builds the two-source HR fixture **through the real write path** — the concept
service and the edge vocabulary, not raw inserts — so what the tests exercise is
the product rather than a fixture-shaped shortcut. It carries the genuine
conflicts: Workday versus payroll identity at 97%, grade disagreement at 3.1%,
`AB` (absconding) with no counterpart, and the Basic-versus-Gross contradiction
between the Leave Policy and the F&F SOP.

---

## 5 · Run it

Each in its own terminal, from the repo root.

```powershell
# core :8100
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir helix\core --port 8100

# gateway :8101
.\.venv\Scripts\python.exe -m uvicorn app.main:api --app-dir helix\gateway --port 8101

# sandbox :8103   (attester — no credentials, no network)
.\.venv\Scripts\python.exe -m uvicorn app.main:api --app-dir helix\sandbox --port 8103

# workers :8102   (health and metrics only)
.\.venv\Scripts\python.exe -m uvicorn app.main:api --app-dir helix\workers --port 8102

# frontend :3200
cd helix\frontend ; npm install ; npm run dev
```

Check:

```powershell
curl.exe -s http://127.0.0.1:8100/ready     # {"status":"ready","lineage":"0003_gateway"}
curl.exe -s http://127.0.0.1:8100/docs      # OpenAPI, 19 endpoints
```

---

## 6 · The acceptance walk

```powershell
cd helix\core
$env:PYTHONIOENCODING="utf-8"
..\..\.venv\Scripts\python.exe scripts\walk_end_to_end.py
```

Nineteen checks against the running service, each printing the **claim** it
proves rather than an assertion number:

- a governing rule that shares no vocabulary with the question is still in
  context, **and marked as pinned**;
- retrieval is capped at depth 3; blast radius deliberately is not;
- inference proposes and never applies — `auto_applied` is always 0;
- opening a thread twice returns the same thread;
- **Consumer gets 404, not 403** — existence does not leak;
- a service account is refused as non-interactive; the synthetic root principal
  is hard-refused;
- the brief extracts structure **and keeps the prose verbatim**;
- the ledger hash chain verifies.

---

## 7 · Where things are

```
helix/core/app/
  db/          types, private MetaData, TenantSession (request + job forms)
  models/      64 tables, helix_-prefixed, bitemporal, composite FKs
  graph/       registry seed · as-of · Graph API v0 · repository · constraints
               compile stages · reconciliation · inference
  okf/         v0.2 reader (permissive) · trust families · writer · SKILL.md
  attest/      canonicaliser + join graph · executor · hermetic attester · gate
  retrieval/   three seeders · assembly + trimmer · pipeline
  gateway/     PEP + the three consumption modes
  atlas/       queue · proposals · semantic diff
  autopilot/   governance ceiling · threads · memory · brief · plan · tools · SSE
  connect/     SPI (discover ≠ profile) · PostgreSQL connector
  pulse/       ChangeEvent · T4 poll · T5 snapshot diff · derivation · freshness
  learn/       improvement engine · aggregation · measurement spine
shared/db-conventions/sql/00_conventions.sql   the tenancy contract
deploy/ports.yaml                              the port registry, CI-gated
```

---

## 8 · Things worth knowing before changing anything

**Migrations use one transaction for the whole upgrade.** `transaction_per_migration`
is `False` deliberately: with it on, the outer `begin_transaction()` becomes a
no-op and any statement issued beforehand opens an implicit transaction Alembic
nests inside and never commits. The upgrade then rolls back on close **while
still exiting 0** — a migration that reports success and changes nothing.

**`helix_reconcile_grants()` honours a retention registry.** It runs as the last
statement of every migration and re-grants the write set, so without
`helix_retained_relations` it would hand `DELETE` straight back on `helix_concepts`
and silently undo the retention guarantee.

**The trimmer cannot reach a pinned concept.** `assemble()` partitions into
`pinned` and `rankable` and the loop iterates `rankable` only. There is no
`if pinned: continue` guard, because a guard is one refactor away from failing
silently.

**Constraint completeness has no off switch.** The environment variable that
could disable it is not created, and a grep test fails the build if one appears.

**Rotate the Neon password after any demo.**
