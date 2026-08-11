# Starting AgentHelix

Every command below is the one actually used to bring this stack up, verbatim,
on Windows with Git Bash or PowerShell. Two processes, two ports, one database.

| What | Port | Started by |
|---|---|---|
| **helix-core** — the API | `8100` | `uvicorn app.main:app` |
| **helix-frontend** — the UI | `3200` | `vite` |
| **PostgreSQL** | — | **Neon, remote.** Nothing to start locally |

There is no local database container, no Redis, no object store to run. Neon is
the only database, and it is already provisioned — which is also why every
statement costs a network round trip of roughly 266 ms, and why a compile of
twelve concepts takes about two minutes rather than two seconds.

---

## 0 · Once, on a fresh machine

```bash
cd contextlayer

# Python 3.14, its own virtualenv. Every command below uses this interpreter
# explicitly rather than relying on an activated shell -- a background job that
# inherits the wrong Python fails in a way that reads like a code error.
py -3.14 -m venv .venv
.venv/Scripts/python.exe -m pip install --upgrade pip
.venv/Scripts/python.exe -m pip install -e helix/core[dev]

# Frontend dependencies
cd helix/frontend && npm install && cd ../..
```

### `.env` — required, and never committed

Create `contextlayer/.env`. It is gitignored, and it must stay that way: it
holds a live database password and a live model key.

```ini
HELIX_APP_ENV=dev
HELIX_PORT=8100

# Neon. Two URLs on purpose:
#  · the POOLED endpoint for the app role, which owns nothing and is subject to RLS
#  · the DIRECT endpoint for the owner role, used only by Alembic
HELIX_DATABASE_URL=postgresql://<app_user>:<password>@<host>-pooler.<region>.aws.neon.tech/Helix?sslmode=require
HELIX_MIGRATION_DATABASE_URL=postgresql://<owner>:<password>@<host>.<region>.aws.neon.tech/Helix?sslmode=require

# OpenAI-compatible key for embeddings and the autopilot slots.
HELIX_EMBED_API_KEY=<key>

# Optional; unset is fine for local work.
HELIX_REDIS_URL=
HELIX_OBJECT_STORE_ENDPOINT=
HELIX_GIT_BASE_URL=
HELIX_PLATFORM_BASE_URL=
HELIX_MODEL_SERVICE_URL=
```

Every variable is `HELIX_`-prefixed because three products share one database
and an unprefixed `DATABASE_URL` is the kind of collision nobody debugs twice.

### Schema

```bash
cd helix/core
../../.venv/Scripts/python.exe -m alembic upgrade head
cd ../..
```

Alembic tracks its own lineage in `alembic_version_helix` under advisory lock
`880412`, and its `include_object` hook admits `helix_` tables only — so this
cannot touch the other products' tables even by accident.

---

## 1 · Bring it up

Two terminals, or two background jobs. **Order matters only in that the UI
shows a connection error until the API answers** — it recovers on its own.

### Terminal 1 — the API on `:8100`

```bash
cd contextlayer/helix/core
../../.venv/Scripts/python.exe -m uvicorn app.main:app --port 8100 --host 127.0.0.1
```

`--host 127.0.0.1` is not decoration. Vite binds IPv4 explicitly because on
Windows the default resolves `localhost` to `::1` only — half the stack on one
loopback and half on the other is a confusing ten minutes nobody needs.

Add `--reload` for editing. Leave it off when running a compile: a reload
mid-run kills the detached background task and the job sits `queued` forever.

### Terminal 2 — the UI on `:3200`

```bash
cd contextlayer/helix/frontend
npm run dev
```

Then open **<http://127.0.0.1:3200>**.

The frontend calls `http://127.0.0.1:8100/helix/api/v1` by default. Override
with `VITE_HELIX_API` in `helix/frontend/.env` if the API is elsewhere.

---

## 2 · Confirm it is actually up

```bash
# The API answers. NOTE the path: health sits at the app root, NOT under
# /helix/api/v1 -- a liveness probe that needed the versioned prefix would
# start failing on the day the prefix changed, which is the one day you need it.
curl -s http://127.0.0.1:8100/health
# -> {"status":"ok","unit":"helix-core","version":"0.1.0"}

# The API is serving the code you think it is
curl -s http://127.0.0.1:8100/helix/api/v1/compile/methods \
  -H "X-Helix-Org: aaaaaaaa-0000-4000-8000-000000000001" \
  -H "X-Helix-User: aaaaaaaa-3333-4000-8000-000000000001" \
  -H "X-Helix-Role: creator" -H "X-Helix-Scopes: root"
# -> four methods: okf_files, pg_edges, fuseki_rdf, neo4j_graphrag

# The UI
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:3200
```

**A 404 on `/` means the server is healthy.** Every real path lives under
`/helix/api/v1`.

---

## 3 · Restarting after a code change

The API does **not** hot-reload without `--reload`, and claiming a fix works
without restarting is the single easiest way to waste an hour.

```bash
# Stop whatever holds 8100
netstat -ano -p TCP | grep ':8100.*LISTENING'
taskkill /PID <pid> /F

# Start it again
cd contextlayer/helix/core
../../.venv/Scripts/python.exe -m uvicorn app.main:app --port 8100 --host 127.0.0.1
```

Frontend changes hot-reload through Vite. **A tab open since before the change
still runs the old bundle** — hard-reload with `Ctrl+Shift+R` before judging
whether a UI fix worked.

---

## 4 · Tests

```bash
cd contextlayer/helix/core
../../.venv/Scripts/python.exe -m pytest tests -q
# 482 passed, 16 skipped
```

The suite runs against the live Neon database, so it takes about two minutes.
The skips are the ones needing infrastructure that is not deployed — a Fuseki
server, an object store.

Frontend:

```bash
cd contextlayer/helix/frontend
npx tsc --noEmit -p tsconfig.json   # typecheck
npm run build                        # production bundle into dist/
```

---

## 5 · Optional — seeding a demo estate

Only needed on an empty database. Each script is idempotent.

```bash
cd contextlayer
.venv/Scripts/python.exe scripts/medassist_seed_sources.py     # two Postgres sources
.venv/Scripts/python.exe scripts/medassist_seed_documents.py   # four clinical documents
.venv/Scripts/python.exe scripts/bind_embed_model.py           # bind the embedding slot
.venv/Scripts/python.exe scripts/install_packs.py              # ontology packs
```

`helix/core/scripts/` holds the operational tools: `bootstrap_db.py`,
`db_state.py`, `probe_db.py`, `reconcile_grants.py`, `seed_lake.py`, and
`walk_end_to_end.py`.

---

## 6 · Ports, and what is deliberately not here

`deploy/ports.yaml` is the registry; it is CI-gated so two services cannot
claim one port.

| Port | Service | State |
|---|---|---|
| **8100** | **helix-core** | **runs — this is the API** |
| **3200** | **helix-frontend** | **runs — this is the UI** |
| 8101 | helix-gateway — the public door | not started locally |
| 8102 | helix-workers | not started locally (health port only) |
| 8103 | helix-sandbox — the attester | not started locally (health port only) |
| 8104 | helix-copilot — reference consumer | not started locally |
| 8107 | platform-mock — the `/platform/v1` stub | not started locally |
| 8200 | fortis-fhir — a **demo source system**, not the product | start only for the Fortis walk |
| 6379 / 9000 / 3300 | valkey · minio · gitea | compose only; unused in this setup |

The 8100–8104 band is Helix's and is reserved in `ports.yaml`; 8200–8209 is the
band for demo *source* systems, kept separate from mocks on purpose — a mock
stands in for a platform service not yet built, whereas these are third-party
systems the platform connects *to*. Confusing the two eventually lets a
connector point at a mock and look like it worked.

`deploy/compose/docker-compose.yml` exists for postgres+pgvector, valkey, minio
and gitea. **It is not used in this setup** — the database is Neon and the other
services are not yet wired in. Running it will not break anything; it will also
not be read by anything.

---

## Troubleshooting

| Symptom | Cause |
|---|---|
| `500` with `tenant context not set` | Something committed without `renew_context()`. `app.org_id` is transaction-local and dies with the transaction |
| Compile sits at "Compile queued" and never moves | The API was restarted mid-run; the detached background task died with it. Start a new compile |
| UI says "Cannot reach the Helix API" | `:8100` is down, or you opened `localhost:3200` while the API binds `127.0.0.1` |
| `alembic upgrade head` hangs | Another process holds advisory lock `880412` |
| Tests fail on connection | `.env` missing, or the Neon branch is suspended — open the Neon console once to wake it |
| A UI fix "did not work" | The tab is running the pre-change bundle. `Ctrl+Shift+R` |
