# Cortex — The Semantic Layer

> An **OKF-native** enterprise semantic, context & knowledge-graph platform.
> Connect the data you already own → compile the business's meaning into
> versioned, human-approved **OKF Context Products** → serve it to a governed
> **Talk-to-Data** agent. Built on Google's **Open Knowledge Format** (no Neo4j).
>
> _Data platforms move data. We move understanding._

**Status: Phase 2 (Context as Code) — complete & verified.** Phases 0–1 give the
governed loop (Knowledge Graph, Context Compiler, Anti-Pattern Shield, Talk-to-Data,
Decision Ledger, HITL verify, publish gate). Phase 2 adds **OKF import/export with a
self-contained `viz.html`**, **PDF / Excel / CSV / notes connectors**, **product
versioning + rollback + diff**, the **change-request → apply** loop, and a
**bi-temporal timeline / "as-of"** query. The React UI has Overview, Graph Explorer,
Studio, **Connectors**, Talk-to-Data, and Decision Ledger, with a persona switcher
that exercises RBAC + sensitivity masking live. All three verifier suites are green.
See the [MVP blueprint](https://claude.ai/code/artifact/e0e7acdc-9c7c-4538-8fcb-abdfee9df7c1).

---

## What works today (Phase 0)

Point the platform at a database and it **deterministically drafts a governed OKF
bundle** — no LLM, no Neo4j:

```
seed source DB → introspect schema → draft 24 OKF concepts
              → write bundle to disk (+ index.md) → index into governed DB
              → build the knowledge graph (34 links, 0 broken, conformant)
              → serve over a role-gated REST API
```

* **OKF engine** (`backend/app/okf/`) — lossless frontmatter parse/serialize, the
  3-rule conformance validator, a link+tag graph builder (with ghost/stub nodes
  for broken links), and `index.md` progressive-disclosure generation.
* **Governance spine** (`backend/app/models/`) — workspaces, concepts, links,
  context products/versions, change requests, approvals, anti-patterns, a
  decision ledger, and audit log. Governance rides in OKF frontmatter extension
  keys (`owner`, `sensitivity`, `status`, `verified`, `version`, `valid_from`…).
* **SQL connector** (`backend/app/connectors/`) — introspects tables/views into
  `Source Table`/`Source View` concepts + FK-derived links, plus a curated
  business overlay (Entity/Metric/Glossary/Business Rule/Anti-Pattern).
* **RBAC** (`backend/app/rbac/`) — six personas, a permission matrix, and gated
  endpoints (a Consumer gets HTTP 403 on the connector).
* **Frontend** (`frontend/`) — the forked, rebranded SaaS shell (React + Vite +
  Tailwind) with a branded Overview page and the Cortex navigation.

---

## Repo layout

```
SemanticPlatform/
├─ backend/
│  ├─ app/
│  │  ├─ okf/            # OKF engine: parse · validate · serialize · graph · index
│  │  ├─ models/         # platform metadata (governance spine)
│  │  ├─ connectors/     # SQL introspection → draft OKF concepts
│  │  ├─ rbac/           # roles + permission gates (Governed Access Plane)
│  │  ├─ api/            # FastAPI routers
│  │  ├─ seed/           # HR + Finance source seeder (DB-agnostic)
│  │  ├─ services.py     # bundle sync: OKF files ⇄ governed DB index
│  │  ├─ config.py · db.py · main.py
│  ├─ scripts/verify.py  # end-to-end Phase 0 check
│  └─ requirements.txt
├─ frontend/             # forked + rebranded React/Vite UI (Cortex shell)
├─ data/
│  ├─ platform.db            # governance index          (gitignored)
│  ├─ source_hr_finance.db   # seeded source system      (gitignored)
│  └─ bundles/               # git-backed OKF bundles — the portable source of truth
├─ .env.example
└─ README.md
```

---

## Quickstart

**Prerequisites:** Python 3.11–3.14, Node 18+. (No Docker or Postgres needed —
defaults to zero-setup SQLite.)

### 1. Backend

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate      macOS/Linux:  source .venv/bin/activate
pip install -r backend/requirements.txt

# one-shot end-to-end check (seed → introspect → bundle → graph → API smoke test)
python backend/scripts/verify.py

# seed the source database (HR + light Finance)
cd backend && python -m app.seed.seed_hr_finance

# run the API
uvicorn app.main:app --reload --port 8000
# → http://localhost:8000/docs  (interactive OpenAPI)
```

Then draft the first OKF bundle (dev auth = a persona email header):

```bash
curl -X POST http://localhost:8000/connectors/introspect \
     -H "X-User-Email: maya.creator@cortex.local" \
     -H "Content-Type: application/json" -d "{}"
```

The bundle appears under `data/bundles/hr-finance/hr-finance-kb/`.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
# → http://localhost:5173  (redirects to /app/overview)
```

Use the **"Acting as" persona switcher** (top-right) to change who you are — e.g. ask
the average-salary question as *Sales Consumer* (masked) then as *Rahul Menon · owner*
(answered); publish a product as *owner*; edit/verify concepts as *creator*.

---

## Personas (dev auth)

Send an `X-User-Email` header to act as a role (real OIDC/JWT slots in behind
`get_current_user`). `GET /personas` lists them.

| Email | Role | May |
|---|---|---|
| `admin@cortex.local` | admin | everything |
| `maya.creator@cortex.local` | creator | connect, draft/edit concepts, author products |
| `rahul.owner@cortex.local` | owner | approve/reject publishes & change requests |
| `steward@cortex.local` | steward | sensitivity, anti-patterns |
| `consumer@cortex.local` | consumer | Talk-to-Data, submit change requests |
| `auditor@cortex.local` | auditor | read the decision ledger |

## Key endpoints

| Method · Path | Purpose |
|---|---|
| `GET /health` · `GET /me` · `GET /personas` | system & identity |
| `GET /workspaces` | list workspaces (with concept counts) |
| `POST /connectors/introspect` | connect source → draft + index an OKF bundle |
| `POST /source/seed` | (admin) re-seed the source DB |
| `GET /bundles` · `GET /bundles/{id}` | list / read bundles |
| `GET /bundles/{id}/index` | the generated `index.md` |
| `GET /bundles/{id}/graph` | knowledge graph (nodes + edges) for the Explorer |
| `GET /bundles/{id}/validate` | OKF conformance report |
| `GET /bundles/{id}/concepts` · `GET /concepts/{id}` | list / read concepts + links |
| `GET /concepts/{id}/raw` | the concept as raw OKF markdown |

---

## Switching to Postgres

The MVP defaults to SQLite so it runs with zero setup. To use Postgres (the
production target), install the driver and set connection strings in `.env`:

```bash
pip install "psycopg[binary]"
```
```ini
# .env
DATABASE_URL=postgresql+psycopg://cortex:cortex@localhost:5432/cortex_platform
SOURCE_DATABASE_URL=postgresql+psycopg://readonly:***@dbhost:5432/hr
```

No code changes — the seeder and connector are DB-agnostic (SQLAlchemy).

---

## Roadmap

* **Phase 1 — Grounded Answers, Provably ✅ done:** Studio editor (frontmatter
  form + markdown + links + HITL verify), the Graph Explorer wired to `/graph`, the
  compiled *HR Workforce 360* Context Product + golden tests + publish gate, and
  Talk-to-Data with governed SQL (Gemini Flash / offline) + the Anti-Pattern Shield
  + the Decision Ledger + the feedback→change-request loop.
* **Phase 2 — Context as Code ✅ done:** OKF import/export + self-contained
  `viz.html`, PDF/Excel/CSV/notes connectors, product versioning + rollback + diff,
  the change-request → apply loop, and the bi-temporal timeline / "as-of" query.
  Verified by `backend/scripts/verify_phase2.py`.
* **Phase 3 — The Living Layer:** agents that act, ledger precedent search, an
  MCP endpoint for external agents, and a marketplace of industry packs.
