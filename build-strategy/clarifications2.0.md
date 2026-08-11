# Clarifications 2.0 — The Short Answers, Delivery, Structure and How to Run It

**A follow-up to [new_clarifications.md](new_clarifications.md), capturing the questions asked after it was delivered. Part 1 gives the six original questions answered in a paragraph each. Parts 2 to 6 cover what was asked next: what physically changes hands when a client demands the Helix code and IP rights; the final folder structure of the whole product; whether the two products share one frontend; what you start up and on which ports; and the single URL to open in development. Where this note and [07 · The Target Architecture](07_Platform_Control_Plane.md) disagree, 07 governs.**

> **UPDATED — two client rulings landed after this note was written, and both change it.**
>
> **One database, not three.** The client ruled: *"Ok. Then I will proceed with 1 DB only. Please update all docs accordingly with this approach now."* Every passage below that spoke of a `platform` database, an `agentcore` database and a `helix` database is superseded. There is **one** PostgreSQL database on the existing Azure Flexible Server, named `agentcore` because that is the database AgentCore is running against in production today (`scripts/keyvault_master.env:6` — verified). Namespacing is by **table-name prefix inside `public`**: AgentCore keeps its existing unprefixed names, the control plane takes `platform_`, Helix takes `helix_`. The four conditions that make this safe, the honest cost ledger, and the unresolved database-account blocker are all in **The Single-Database Design**, which governs.
>
> **Two microservices move folder.** `model-service` and `mcp-service` move to `platform/services/`. The other four stay in `agentcore/`. **Every one of the six keeps its port.** A folder move is a repository change; renumbering a live service is a deployment change with real risk and no benefit.
>
> Superseded passages below are marked in place rather than deleted, so a reader who remembers the old text can see what changed and why.

---

## Part 1 · The six questions, in short

### 1 · Can a department be Helix-only?

Not today. Nothing anywhere expresses "which product" — `Organization.tier` exists and is migrated but is read by nothing, and there is no department-creation screen at all. It has to be built: entitlement at **org** level (what was bought), **workspace** level (what it uses) and **user** level (narrowing only), enforced by an `apps` claim in the token. Two rules make it safe — a workspace cannot hold what the org did not buy, and a user cannot hold what their workspace does not have.

### 2 · Can a model, MCP server or connector be scoped to one product?

Yes, with one column — `platform_catalogue_entries.apps`. "Helix only" means the governance row exists and **no AgentCore serving row is ever created**, so row presence *is* the permission and no handler needs a filter. Widening later materialises the second row under approval; narrowing disables one after an impact check. Nothing is ever deleted.

### 3 · What ships when the products are sold separately?

**No source code, in almost every case.** Either it is hosted and the client gets a URL, or they get sealed container images — seven for Helix-only against fourteen for both. One repository can ship several products because the repository layout and the shipping manifest are different things. Part 2 covers the case where a client insists on the code itself.

*Revised for one database.* The old sentence here read *"the `agentcore` database is never created for a Helix-only customer"*. There is now one database in every scenario, so what is never created for a Helix-only customer is the **AgentCore table namespace** — the sixty-nine unprefixed tables — not a database. The customer's single database holds `platform_` and `helix_` tables and nothing else. The guarantee is unchanged in substance and weaker in mechanism, and Part 3 says so plainly.

### 4 · Ports and folder structure?

The architecture deck is not contradicting anything — **443 is the edge port at Front Door; 8080-style numbers are the container's own socket.** Verified three ways for every service — Dockerfile `EXPOSE`, Dockerfile `CMD --port` and the `port: int` default in `app/config.py`, which agree in all six cases: **8001** model-service, **8002** mcp-service, **8003** pinecone-service, **8004** graph-rag-service, **8005** guardrails-service, **8006** region-gateway. AgentCore backend on **7860**; Platform Control Plane on **8007**; Helix on **8100–8104**. Bands are reserved per product in `deploy/ports.yaml` with a CI check.

Two of those six now live under `platform/` rather than `agentcore/` — model-service and mcp-service — and **both keep their numbers**. The band `8001–8006` is therefore a *service* band, not an AgentCore band; it spans two folders and stays frozen at six members so that 8007 can never be squeezed.

### 5 · Does an AgentCore project appear in Helix?

**No, and the architecture guarantees it.** A project and its agents are rows in the `agentcore` database and are never written to `helix`. A department admin looking at Helix sees the shared workspace and the shared people, and empty Lakes and Products — genuine absence, not a permission hiding something. Department = workspace is a **vocabulary** mapping, not a data mapping. One exception: when an agent *consumes* a Helix Context Product, Helix stores a `consumers` row naming that agent — one per agent, never the agent itself.

### 6 · Do we really need 189 tables?

No. **189 becomes 51 control-plane tables plus 64 Helix tables**, and AgentCore stays roughly where it is — **69 physical tables today, net +1** — giving about **185 in total** instead of 258 if both products were built as designed.

**The counts are unchanged by the one-database ruling. The containers are.** Those same tables no longer sit in three databases; they sit in **one database under three name prefixes**:

| Namespace | Owner | Count | Example |
|---|---|---|---|
| *no prefix* | AgentCore, existing names, **not renamed** | 69 today, net +1 | `user`, `organization`, `agent`, `department` |
| `platform_` | Platform Control Plane | 51 | `platform_orgs`, `platform_role_bindings`, `platform_catalogue_entries` |
| `helix_` | Helix | 64 | `helix_lakes`, `helix_concepts`, `helix_cdc_slots` |

AgentCore's sixty-nine are **not renamed**, and that is a deliberate ruling rather than an oversight. The rename would touch 188 existing Alembic revisions, roughly sixty-six foreign-key columns pointing at `user.id` alone, a runtime `SQLModel.metadata` scan in `services/auth/hard_delete.py`, and every `__tablename__` and raw-SQL string across the backend and six microservices — a high-risk migration on a live system for cosmetic symmetry. So one namespace is expressed as *"everything that is not prefixed"*, which is what makes AgentCore's migration filter a deny-list and means every future AgentCore table is covered with no filter edit.

**Then one consequence changes the counts, and it is a genuine simplification.** With everything in one database, the three catalogues can finally be *physically unified* — one `platform_model_registry`, one `platform_mcp_servers`, one `platform_connections`, each carrying both `id uuid PRIMARY KEY` (for AgentCore's plain foreign keys) and `UNIQUE (org_id, id)` (for Helix's composite ones), so both products' existing foreign-key styles resolve natively against one row. Previously the catalogues were kept as one governance row plus one physical serving row *per product*, because PostgreSQL cannot enforce a foreign key across a database boundary and fourteen enforced constraints — thirteen in the Helix pack, eleven of them `ON DELETE CASCADE`, plus `guardrail_catalogue.model_registry_id` on the AgentCore side — would have been severed. **Every one of those fourteen was severed by a database boundary. None of them is severed by a name prefix.** The single-database decision is what unlocked this.

Counting each catalogue once instead of twice:

| Namespace | Was | Now | Change |
|---|---|---|---|
| `platform_` | 51 | **54** | +3 unified catalogue tables |
| `helix_` | 64 | **61** | −3, its serving rows absorbed |
| *unprefixed* (AgentCore) | ~70 | **~67** | −3, `model_registry` · `mcp_registry` · `connector_catalogue` dropped at Gate 8 |
| **Total** | ~185 | **≈182** | |

**Quote ≈182, not 185, and recount at Gate 3.** One further reduction is pending and deliberately not netted here: deleting the L2 projection tables (see Part 5) removes a further six Helix tables and up to four AgentCore ones, but the governing design does not settle the residue and instructs a physical recount when the platform lineage first exists. Do not publish a number below 182 until that recount is done.

AgentCore barely moves because two effects cancel: eight identity tables (`organization`, `department`, `user`, the two membership tables, `role`, `permission`, `role_permission`) leave for the control plane, while projection tables arrive. It does not get simpler — it gets correct, stopping owning identity and starting to consume it.

The 48-table Data Architecture v2.0 is the newest document in the pack and supplied most of the answer; roughly 25 of its consolidations were adopted verbatim, 14 were reversed because they dropped tables that carry enforced foreign keys, and job tables were added that the database split had left missing.

> **Caveat on the +1.** The count of tables leaving is firm (eight). The count arriving depends on which projection tables survive the ruling above, so treat AgentCore's target as **~67 ± 3** and settle it at the Gate 3 recount.

> **The sentence that must not be lost.** The old answer's best line was *"no database exceeds ~70 tables, against 189 in a single place."* **That line is now false and must not be repeated.** One database holds all ~182. What replaced the guarantee is a *namespace* rather than a *server*: the boundary is now maintained by per-product `GRANT`/`REVOKE` plus three Alembic `include_object` filters, not enforced structurally by PostgreSQL. That is an accepted trade, not a mitigated risk, and the honest ledger for it is in the governing design. **It also carries an unresolved blocker: if AgentCore connects to production as the Azure Flexible Server administrator, the grant boundary does not hold at all, because an administrator reads everything in its own database regardless of grants.** The only checked-in evidence — `scripts/keyvault_master.env:6`, username `postgres` — points the wrong way. Until one `pg_roles` query is run against production, no document may claim the tenancy boundary between products is enforced.

---

## Part 2 · IP rights, and what physically changes hands

> *"Lets say client says, give me the IP rights of the Helix code, and give him the codebase and run on his VM. Then will I give entire code or just Helix?"*

### The direct answer — three folders, not one

```
✅ helix/       the five Helix units
✅ platform/    the Platform Control Plane
✅ shared/      pcp-client, PwC design tokens, DB conventions
❌ agentcore/   never
```

### Why "just Helix" is not a thing you can hand over

Helix on its own **cannot log a single user in.** Identity, tenancy, workspaces, roles, approvals and the catalogues all live in the Platform Control Plane. Ship `helix/` alone and the client receives an application with no front door. The control plane travels with Helix by necessity — it is precisely what makes Helix independently sellable.

### The commercial catch nobody has priced

The control plane is **shared with AgentCore**, so handing it over means handing over a component of the other product.

It is not as bad as it sounds. The control plane holds identity, tenancy, RBAC and catalogue governance. It contains **no agent builder, no canvas and no flow engine**, so AgentCore cannot be reconstructed from it. But the client does receive a production-grade multi-tenant IAM and governance spine, which has real standalone value. The licence needs a **field-of-use restriction** stating what may be built on it.

### "IP rights" and "the codebase" are different asks

Clients use the phrase loosely. These are five very different deals, in ascending cost:

| Deal | What they get | What you keep |
|---|---|---|
| **Perpetual licence** | Run it forever, no source | Everything |
| **Source-available** | Code, may modify for internal use | Ownership; they cannot resell |
| **Escrow** | Code held by a third party, released only if you go bust or stop supporting | Everything unless triggered |
| **Exclusive licence, field-limited** | Sole rights in their sector | Ownership; every other sector |
| **Full IP assignment** | They own it | **Nothing — Helix can never be sold again** |

If the ask is genuinely the last row, that is not a delivery decision. It is a decision to exit the product.

Most clients saying "we want the IP" actually want **escrow plus source-available** — protection against the vendor disappearing, and the ability to fix things themselves. That costs very little and usually satisfies the concern behind the request.

### The blocker to resolve before anything is promised

You cannot grant clean IP rights to code whose provenance has not been established.

**Verified:** there is no `LICENSE`, `NOTICE` or `COPYING` file anywhere in AgentCore, and neither `pyproject.toml` nor `package.json` declares a licence — while every structural fingerprint of a Langflow fork is present with the name stripped out. Langflow is MIT, and MIT requires the copyright and permission notice to be retained in all copies. As things stand that obligation is not being met.

Two consequences:

- **It probably does not block a Helix deal.** The control plane is extracted from AgentCore's *bespoke* additions — organisations, departments, RBAC — which Langflow never had. That is a reading, not a legal finding.
- **It must be audited before signature.** Someone has to confirm that no Langflow-derived code travelled into `platform/` or `shared/` during the extraction. Warranting IP that is not cleanly owned is an expensive mistake.

### The mechanics, if it proceeds

A filtered export, not a fork:

```bash
git filter-repo --path helix/ --path platform/ --path shared/
```

**Check the history before it leaves the building.** The committed-secrets file sits at `agentcore/scripts/keyvault_master.env`, so a path filter excluding `agentcore/` *should* drop it — but verify rather than assume, and rotate the credentials regardless. See the note at the end of this document.

**And note what the filter now sweeps in that it did not before.** `platform/` is no longer purely net-new code. It contains `platform/services/model-service/` and `platform/services/mcp-service/`, both of which were lifted out of `agentcore/src/services/` by a `git mv` — so their **entire history travels with them** under a path filter, including any commit that predates the move. Two consequences, both actionable rather than alarming. The provenance audit in this section must cover those two trees explicitly instead of assuming everything under `platform/` was written fresh; and the secret scan must run over the moved history, not only over the current tree. Neither service imports anything from `agentcore.*` — verified — so there is no code-level entanglement to unpick, but a licence question is about lineage, not imports.

The one-database ruling does not change the mechanics of the export. It changes the *destination*: the client stands up one database and runs two migration lineages into it (`platform_` and `helix_`), rather than creating two databases and running one lineage into each. The `include_object` filters ship regardless, because the code is shared with a deployment where all three namespaces coexist.

### Recommendation

Offer **source-available with escrow, field-of-use limited**, delivered as a filtered export of `helix/ + platform/ + shared/` plus the images and Helm chart to run it. The client gets the code, the ability to run it on their own VM, and protection if the vendor vanishes. You keep the right to sell Helix to the next client — which is the entire point of having built it this way.

---

## Part 3 · The final folder structure

```
CorePlatform/                          ← repo root (this is where .github must live)
│
├── platform/                          🆕 THE SHARED SPINE — always shipped
│   ├── backend/                       Control Plane API            :8007
│   │   ├── app/                         identity · tenancy · RBAC · approvals
│   │   │                                secrets · entitlement · catalogue governance
│   │   ├── alembic/                     own MetaData() · own lineage
│   │   │                                → alembic_version_platform · lock 770311
│   │   │                                → include_object ALLOWS platform_ only
│   │   ├── pyproject.toml               ⚠ sqlmodel FORBIDDEN as a dependency
│   │   └── Dockerfile
│   ├── services/                      🆕 MOVED FROM agentcore/src/services
│   │   ├── model-service/             LLM inference · embeddings   :8001
│   │   │                                serves platform_model_registry
│   │   └── mcp-service/               External MCP client · probe  :8002
│   └── shell/                         Login · product picker · admin screens
│       └── src/                         org · workspaces · users · roles · catalogues
│
├── agentcore/                         ✅ EXISTS — product A
│   └── src/
│       ├── backend/base/agentcore/    FastAPI monolith             :7860
│       │   └── alembic/                 188 revisions · alembic_version (default)
│       │                                lock 112233 · include_object DENIES
│       │                                helix_ and platform_
│       ├── frontend/                  React 18 · Vite · shadcn
│       └── services/                  4 microservices          :8003–8006
│           ├── pinecone-service/      Pinecone SaaS                :8003
│           ├── graph-rag-service/     Neo4j                        :8004
│           ├── guardrails-service/    NeMo · Presidio              :8005
│           └── region-gateway/        Hub→spoke proxy              :8006
│
├── helix/                             🆕 product B — the five units
│   ├── core/                          Modular core                 :8100
│   │   ├── app/                         graph · lifecycle · atlas · autopilot
│   │   │                                pulse planner · evals · reconciliation
│   │   │                                + the Anti-Pattern Shield compiler
│   │   └── alembic/                     own MetaData() · own lineage
│   │                                    → alembic_version_helix · lock 880412
│   │                                    → include_object ALLOWS helix_ only
│   ├── gateway/                       Public door · MCP + REST     :8101
│   ├── workers/                       Heavy jobs · KEDA    :8102 health only
│   ├── sandbox/                       Untrusted code · isolated :8103 health only
│   ├── copilot/                       Separate origin              :8104
│   └── frontend/                      Lakes · Products · Atlas · Composer
│
├── shared/                            🆕 consumed by both products
│   ├── pcp-client/                    Python — 4-level cache to the control plane
│   ├── pcp-client-ts/                 TypeScript — same, for the frontends
│   ├── design-tokens/                 PwC palette · type · spacing
│   └── db-conventions/                RLS helpers · tenancy contract · CI assertions
│
├── deploy/                            🆕
│   ├── helm/                          one chart per unit
│   ├── compose/                       local dev
│   ├── terraform/                     Azure
│   └── ports.yaml                     the single source of truth, CI-gated
│
├── docs/                              🆕 the strategy set (00–07, User-Journey, …)
│
└── .github/workflows/                 ⚠️ MOVE HERE from agentcore/.github
                                          path-filtered per product
```

### Five things worth noting

**`.github` is in the wrong place today.** It sits at `agentcore/.github`, one level below the repo root, which is why all 31 workflow files are dormant — GitHub Actions only reads from the root. Moving it up is what turns CI back on, and it needs path filters so Helix work cannot fail AgentCore builds.

**Each unit is a self-contained deployable** — its own `pyproject.toml`, `uv.lock` and `Dockerfile`. That is the existing pattern from `src/services/`, and it is what makes partial shipping possible.

**The two service moves are a `git mv` and nothing else, and now is the cheapest moment they will ever be.** Neither moved service imports anything from `agentcore.*` — every internal import is `from app.…`, the Dockerfile sets `WORKDIR /app` and copies `app ./app`, and the entrypoint is `app.main:app`, so neither package knows what its parent directory is called. And the folder move has **zero CI blast radius today**, because none of the 31 workflow files references `src/services` or any microservice by name and none of them runs anyway. Move the folders *before* the pipelines are hoisted to the root and written against whatever paths exist then; afterwards the same move costs a pipeline rewrite plus a coordinated cutover.

**Three Alembic lineages, never one — and now they share a database, which raises the stakes.** `platform/backend/alembic/`, `helix/core/alembic/` and AgentCore's existing 188 revisions each keep their own version table (`alembic_version_platform`, `alembic_version_helix`, and AgentCore's untouched default `alembic_version`), their own `MetaData()`, their own `include_object` filter and their own advisory lock ID (770311, 880412, and AgentCore's existing 112233). Under three databases the advisory-lock IDs shared no keyspace and a collision would have been harmless. **`pg_advisory_xact_lock` keys are scoped per database, so under one database they now genuinely share one keyspace and must differ** — otherwise a Helix migration silently blocks an AgentCore deploy for the sixty-second `lock_timeout` and then fails it.

**The filters are load-bearing forever, and their two failure modes are not equally loud.** AgentCore runs `command.check()` at boot and raises `RuntimeError("There's a mismatch between the models and the database.")` on any diff, so deleting *its* filter halts production startup on the next restart — loud, immediate, unmissable. Deleting Helix's or platform's filter is quiet: the next `alembic revision --autogenerate` simply writes `op.drop_table(...)` for every foreign table, and whether that reaches production depends on whether a human reads the generated script. A CI test asserting no generated script names a table outside its own namespace exists specifically for the quiet one. Note also that `include_object` is an Alembic hook and **has no effect on `create_all`**, which AgentCore calls *before* migrations run — the only defence there is that Helix and platform declare their own `MetaData()` and never touch `sqlmodel.SQLModel.metadata`. State the two together; a reader who implements one and believes they are covered is wrong.

### How this maps to what ships

*Superseded, and this is the row that changed most.* The old table's third column was **Databases created**, with values like *"platform · agentcore · helix"*. There is one database in every scenario. What varies is which **table namespaces** exist inside it.

| Sale | Folders that ship | Namespaces present in the one database |
|---|---|---|
| **Both products** | `platform/` `agentcore/` `helix/` `shared/` | unprefixed · `platform_` · `helix_` |
| **Helix only** | `platform/` `helix/` `shared/` | `platform_` · `helix_` |
| **AgentCore only** | `platform/` `agentcore/` `shared/` | unprefixed · `platform_` |

`platform/` and `shared/` appear in every row — that is the design working as intended, and it is exactly the filtered export described in Part 2.

**Two consequences of collapsing that column, both of which must be said out loud.**

*The database name is settled for the existing estate and open for a new one.* The shared database is named `agentcore` because that is the production database AgentCore already runs against; we neither create a new one nor rename that one, since renaming buys a nicer noun in exchange for touching every connection string, Key Vault secret and pipeline variable in the estate. A **Helix-only sale is a greenfield install with no legacy database at all**, so nothing forces that name there. Recommendation: make the database name a deployment variable with the same literal default, so one Helm chart serves all three scenarios and no code path has to reason about which it is in. This is a decision, recorded below as C7, not a fact — the governing ruling fixes the name only for the estate that already exists.

*Point-in-time recovery is now all-or-nothing.* You cannot restore Helix to Tuesday without restoring AgentCore to Tuesday. Under three databases each product had its own restore target. This is the single most severe operational consequence of the one-database decision, it belongs in every backup conversation, and it is an accepted cost rather than one that has been engineered away.

---

## Part 4 · Is the frontend common to both products?

**No — three frontends, not one. But they share three layers.**

### Why not one

Merging them would be a mistake technically and commercially. AgentCore's frontend is a mature Vite SPA with 57 routes, 40 page directories, a reactflow canvas, AG Grid and a JSON editor. Helix is 223 screens of a completely different shape — object-first navigation, a Command Center, Lakes and Atlas.

One bundle would mean **one release train and one deploy**: no Helix fix without redeploying AgentCore, and no selling either product without shipping the other's code.

### What is genuinely shared

```
┌──────────────────────────────────────────────────────┐
│  shared/design-tokens        ← MANDATORY             │
│  PwC palette · type scale · spacing · radius         │
│  one package, both apps import it                    │
├──────────────────────────────────────────────────────┤
│  shared/ui  (@pwc/ui)        ← RECOMMENDED, a refactor│
│  buttons · forms · tables · dialogs · nav            │
├──────────────────────────────────────────────────────┤
│  platform/shell             ← ONE REAL SHARED APP    │
│  login · product picker · org · workspaces           │
│  users · roles · entitlements · catalogues           │
└──────────────────────────────────────────────────────┘
              ▲                          ▲
              │                          │
   ┌──────────┴─────────┐    ┌───────────┴──────────┐
   │ agentcore/frontend │    │   helix/frontend     │
   │ canvas · flows     │    │ Lakes · Atlas        │
   │ agent builder      │    │ Composer · Products  │
   └────────────────────┘    └──────────────────────┘
        product-specific          product-specific
```

**The shell is the important one.** Login, the product picker and every administration screen live there and are served *once*. When a Super Admin creates a workspace they are in the shell — not in AgentCore and not in Helix. That is what makes "create the department once" real.

### How it feels to the user

Same origin, different bundles:

```nginx
location /        { → platform/shell     }   # login, picker, admin
location /app/    { → agentcore/frontend }   # agent builder
location /helix/  { → helix/frontend     }   # lakes, atlas
```

One sign-in, one cookie. Switching products is navigation, not re-authentication, because it is all one origin. The user perceives one product; the engineering stays three deployables.

### The decision that actually needs making

**Design tokens are non-negotiable.** Without one shared token package the two products will not look like one product, and the PwC theming requirement fails.

**The shared component library is the real fork in the road.** AgentCore already has shadcn/Radix primitives, but they sit inside `agentcore/src/frontend/src/components` and are coupled to AgentCore's stores. Lifting them into `@pwc/ui` is the highest-leverage reuse available and also a genuine refactor.

| Choice | Consequence |
|---|---|
| **Extract** | Real visual consistency — but the two products now share a release train for UI changes |
| **Do not extract** | Faster start — and guaranteed drift within a year |

Recommendation: extract, but *after* the token package has shipped and proven itself, never in the same step.

### Two traps from the theming analysis

AgentCore sets `html { font-size: 14.5px }`. Any shared token expressed in `rem` renders **9.4% smaller** in AgentCore than in Helix, so the shared scale should be expressed in `px`.

Do **not** rebrand AgentCore's `--datatype-*`, `--jse-*`, `--node-*` or `--status-*` tokens, or the AG Grid theme. Those are *functional* colour — they are how a user reads a flow graph. Overriding them is the single most likely way to visually break AgentCore.

---

## Part 5 · What to start, and on which ports

### In production, one address

```
https://coreplatform.pwc.com        → nginx / Front Door on 443
```

Everything else is internal. Nginx routes by path:

| Path | Reaches | Port |
|---|---|---|
| `/` | Shell — login, product picker, admin | 3100 |
| `/app/*` | AgentCore frontend | 3000 |
| `/helix/*` | Helix frontend | 3200 |
| `/platform/v1/*` | Control Plane API | 8007 |
| `/api/*` | AgentCore backend | 7860 |
| `/helix/api/*` | Helix core | 8100 |
| `/gw/*` · `/mcp` | Helix Gateway | 8101 |

One origin is what lets a user switch products without signing in again.

### In development, the full list

**Infrastructure first**

| Service | Port | Count |
|---|---|---|
| PostgreSQL — **one database, `agentcore`**, holding all three namespaces | 5432 | 1 |
| Redis | 6379 | 1 |

*Superseded.* This row previously read *"3 databases: `platform`, `agentcore`, `helix`"*. One `createdb`, one connection host, one `CREATE EXTENSION` pass for all six extensions (`pgcrypto`, `citext`, `ltree`, `vector`, `btree_gin`, `pg_trgm`) instead of two. That is a real simplification for a developer and a real cost in production, where those six extensions are now inside AgentCore's blast radius.

**Then the control plane** — both products need it to authenticate, and two microservices now sit beside it

| Service | Port | Count |
|---|---|---|
| Platform Control Plane API | 8007 | 1 |
| Shell (login · picker · admin) | 3100 | 1 |
| model-service | 8001 | 1 |
| mcp-service | 8002 | 1 |

**Then AgentCore** ✅ *ports verified three ways — `EXPOSE`, `CMD --port`, `config.py` default*

| Service | Port | Count |
|---|---|---|
| Backend monolith | 7860 | 1 |
| pinecone-service | 8003 | 1 |
| graph-rag-service | 8004 | 1 |
| guardrails-service | 8005 | 1 |
| region-gateway | 8006 | 1 |
| Frontend | 3000 | 1 |

> **Port correction, and it was wrong in this document.** The old table paired *"model-service · mcp-service · guardrails-service | 8001 · 8002 · 8003"* and *"graph-rag-service · pinecone-service · region-gateway | 8004 · 8005 · 8006"*, which **transposes guardrails and pinecone**. Guardrails is **8005** and Pinecone is **8003**. The code has never disagreed with itself — `EXPOSE`, `CMD --port` and the `port: int` default in `app/config.py` agree for all six — the error was entirely in prose, which is why every service now gets its own row rather than sharing one. AgentCore's own `services/settings/base.py` carries the same defect in two live docstrings: `guardrails_service_url` is documented as `http://localhost:8003` when the service listens on 8005, and `rag_service_url` is documented as `http://localhost:8005`, which is guardrails' actual port, for a service that has no folder, no Dockerfile and no port at all. Fix those docstrings; they are a live bug, not a typo.

**Then Helix** 🆕 *proposed allocation*

| Service | Port | Count |
|---|---|---|
| Core | 8100 | 1 |
| Gateway (MCP + REST) | 8101 | 1 |
| Workers | 8102 *health only* | 1 |
| Sandbox | 8103 *health only* | 1 |
| Copilot | 8104 | 1 |
| Frontend | 3200 | 1 |

**Finally nginx** on 80/443 — 1.

### The recount

**19 processes**, and the arithmetic is written out so it cannot drift again:

| Group | Processes | Count |
|---|---|---|
| Infrastructure | postgres · redis | 2 |
| Platform | control-plane 8007 · shell 3100 · model-service 8001 · mcp-service 8002 | 4 |
| AgentCore | monolith 7860 · pinecone 8003 · graph-rag 8004 · guardrails 8005 · region-gateway 8006 · frontend 3000 | 6 |
| Helix | core 8100 · gateway 8101 · workers 8102 · sandbox 8103 · copilot 8104 · frontend 3200 | 6 |
| Edge | nginx | 1 |
| | | **19** |

**Two corrections are folded into that number and neither of them is the folder move.** First, the old figure of **17** omitted Helix Workers and Sandbox on the grounds that they have "no port". They are containers and they do have sockets: `new_clarifications.md` §4.3 Ruling 2 rules that *"no endpoint" means no business endpoint, not no socket* — both bind health and metrics ports (8102 and 8103) because Container Apps needs a liveness probe and a portless worker cannot be distinguished from one wedged on a poisoned message. Second, collapsing three databases into one removes zero processes, because PostgreSQL was always a single server process serving three databases.

**The folder move changes the grouping, not the total.** Two rows move from the AgentCore block to the Platform block. The same nineteen processes come up, on the same nineteen ports, listening on the same addresses, called by the same clients with the same `x-api-key`. AgentCore has no way to observe that either folder moved.

### The minimum to see something working

**Ten, not nineteen** — and the old text said "nine", which undercounted by one because it did not count nginx while listing it:

```
postgres · redis                    infrastructure                    2
platform-api  :8007                 auth — nothing works without it   1
shell         :3100                 login + product picker            1
model-service :8001                 AgentCore has NO LLM fallback     1
agentcore     :7860  + frontend :3000                                 2
helix-core    :8100  + frontend :3200                                 2
nginx         :80                                                     1
                                                                   ── 10
```

**model-service is not optional and the reason is stronger than it looks.** `components/models/registry_model.py:4` states plainly that *"No provider SDKs are imported here"* — the component builds a proxy and delegates, with no fallback path anywhere. Without model-service on 8001, **no agent in AgentCore can call an LLM at all**. Thirteen modules import its client. Treat an inference smoke test as a release blocker rather than a smoke test.

Gateway, workers, sandbox, copilot, mcp-service and the four remaining AgentCore services can come up later — they are needed for agent consumption, background compiles and sandboxed code, not for logging in and clicking around.

### Startup order matters

The control plane must be up **before** either product, because both call it to validate a token. If AgentCore starts first, a fresh login will fail until 8007 answers.

*Revised.* The old sentence continued *"…it will serve from its cached projection tables"*. Under one database the story is better and should be told accurately: with the control-plane **service** down, the `platform_` rows are still in the same database and still readable, so a direct read is **exact rather than stale** — there is no projection lag because there is no projection. What genuinely fails is narrower and worth enumerating: control-plane **writes**, RS256 token **issuance and refresh**, **approval** transitions, and **secret decryption** — the last because the per-org key-encryption key is held by the service, not the database, so a `platform_secrets` row read directly is ciphertext and useless. That last one is a feature, not a gap.

One phasing caveat rides on this. **AgentCore cannot take the direct-read path on day one.** A repository-wide search across the AgentCore backend for `set_config`, `current_setting`, `ROW LEVEL SECURITY` and `CREATE POLICY` returns nothing — it never establishes a transaction-local tenant context, so a read of an RLS-protected `platform_` table would fail closed with `tenant context not set`. AgentCore therefore reads the catalogue over HTTP until it adopts `SELECT set_config('app.org_id', $1, true)` per request transaction. Helix and the platform itself use direct reads from the outset.

### Three caveats

The service ports are **verified** three ways from each service's Dockerfile and `config.py`. The platform and Helix ports are a **proposed allocation** — reserved bands (`78xx` AgentCore first-party, `8001–8006` services *frozen at six members and now spanning two folders*, `80xx` platform, `81xx` Helix) held in `deploy/ports.yaml` with a CI check so nothing collides.

**The connection budget is now shared and must be sized before anything is provisioned.** One `max_connections` serves AgentCore's pool — 20 plus 30 overflow per worker, across `(cpu_count() * 2) + 1` workers — plus the control plane, plus five Helix services. Under three databases this arithmetic was three separate conversations; it is now one, and it must be done against the actual Flexible Server tier. **The tier and its configured `max_connections` are unknown and must be verified.** No number is invented here.

One gap remains open: **there is no Dockerfile for the AgentCore monolith**, and the only `uvicorn.run` in the code binds `127.0.0.1` with `reload=True`. How 7860 is actually served in production must come from the deployment pipeline, not the repository.

---

## Part 6 · The development URL

**`http://localhost`** — port 80, through a local nginx. That is the one URL.

### Why nginx locally, not the Vite servers directly

Because **same origin is the whole mechanism.** Log in at `localhost:3100`, click "AgentCore", land on `localhost:3000`, and the browser treats that as a different site — the session cookie is not sent and the user is asked to log in again. Product switching breaks.

Put nginx in front and everything is `http://localhost`, so the cookie travels and switching is just navigation. It also makes CORS disappear entirely: AgentCore's `CORS_ALLOWED_ORIGINS` defaults to `http://localhost:3000`, but same-origin requests never trigger CORS at all, so that config never needs touching.

### The dev nginx config

```nginx
server {
  listen 80;
  location /              { proxy_pass http://localhost:3100; }  # shell
  location /app/          { proxy_pass http://localhost:3000; }  # agentcore UI
  location /helix/        { proxy_pass http://localhost:3200; }  # helix UI
  location /platform/v1/  { proxy_pass http://localhost:8007; }
  location /api/          { proxy_pass http://localhost:7860; }
  location /helix/api/    { proxy_pass http://localhost:8100; }

  # Vite hot reload needs websockets
  proxy_http_version 1.1;
  proxy_set_header Upgrade    $http_upgrade;
  proxy_set_header Connection "upgrade";
  proxy_set_header Host       $host;
}
```

Then browse:

| URL | What you get |
|---|---|
| `http://localhost` | Login → product picker |
| `http://localhost/app` | AgentCore — canvas, agents |
| `http://localhost/helix` | Helix — Lakes, Atlas, Products |

### If you would rather not run nginx

Point the **shell's** Vite dev server at the other two using its built-in proxy and browse `http://localhost:3100` instead. Same single-origin effect, one less container.

What must **not** be done is opening the three Vite servers on their own ports and expecting login to carry across. It will not, and the resulting bug is the system working as designed.

---

## Decisions required

| # | Decision | Recommendation |
|---|---|---|
| C1 | The IP deal shape for a client demanding the Helix code | Source-available with escrow, field-of-use limited |
| C2 | Whether `platform/` and `shared/` may be licensed to a Helix-only client, and on what terms | Yes, with a field-of-use restriction on what may be built on the spine |
| C3 | Commission the provenance audit before any IP warranty is signed | Blocking — see Part 2 |
| C4 | Extract `@pwc/ui` as a shared component library, or let the two frontends diverge | Extract, after the token package has shipped |
| C5 | Ratify the port allocation and commit `deploy/ports.yaml` with its CI gate | Adopt as proposed. The gate must assert Dockerfile `EXPOSE` == Dockerfile `CMD --port` == `config.py` default == `ports.yaml`, **and** that every `*_service_url` in `settings/base.py` has a row. It passes on today's code — the drift was entirely in prose — which is exactly what makes it worth having |
| C6 | Move `.github/` to the repository root and add per-product path filters | Do it early — CI is dormant until then. Sequence it *after* the two folder moves, not before |
| **C7** | **The database name on a greenfield install** — the shared database is `agentcore` for the existing estate, but a Helix-only sale has no legacy database to keep the name of | Make it a deployment variable defaulting to the same literal, so one chart serves all three scenarios. Do **not** rename the existing production database |
| **C8** | **Move `model-service` and `mcp-service` to `platform/services/`, keeping ports 8001 and 8002** | **Yes.** model-service passes on evidence: both products need LLM inference, AgentCore has no provider-SDK fallback whatsoever, and moving the service to sit with the registry it serves removes drift that already exists in production rather than compounding it. mcp-service passes on catalogue co-location only — Helix does not consume it before P3. Move model-service first and alone; mcp-service follows after a full stable release cycle |
| **C9** | **Whether the four remaining services stay put** | **Yes, all four.** graph-rag is Neo4j and Helix has ruled against a graph engine; pinecone is Pinecone SaaS and Helix has ruled pgvector in the same database with no second store; guardrails splits at the table and code-path level but never at the deployment level, because the Helix Anti-Pattern Shield compiles from ontology concepts that guardrails-service has no access to and an 8–20 ms budget forbids a network hop; region-gateway's *credential* moves to a platform-issued scoped token, its folder does not |
| **C10** | **Which database role model-service and mcp-service connect as after the move** | Repointing is a Key Vault DSN **secret-value** change — not a code change, not an AgentCore redeploy, and it reverts by restoring the old value. But decide it explicitly: all five database-backed services write `package` and `product_release` at startup via `sync_packages_to_db()`, those tables are AgentCore-owned, and under per-product grants a moved service loses that write and **fails silently** (the call is wrapped in `try/except` so the service still boots). Grant a documented, test-asserted exception now; move the inventory to `platform_package` at P1 |
| **C11** | **Accept the one-database cost ledger as stated** | **Yes, with eyes open.** The product boundary is now a privilege table plus three Python functions rather than a property of the server; every new table needs its revoke; the three filters are load-bearing forever; blast radius and point-in-time recovery span all three products. These are recorded as decisions taken, never as risks that were argued away |

## Open questions

1. **BLOCKING — what database account does AgentCore connect as in production?** If it is the Azure Flexible Server administrator, the per-product `GRANT`/`REVOKE` boundary does not hold: an administrator reads every table in its own database regardless of grants, a `BYPASSRLS` or superuser account voids `FORCE ROW LEVEL SECURITY` on every `helix_` and `platform_` table while every policy still appears to exist, and the grant test passes while proving nothing. Under three databases an administrator on `agentcore` was still outside `helix`; under one database it is not, so the decision has converted a latent concern into a live gate. The only checked-in evidence points the wrong way — `scripts/keyvault_master.env:6` gives username `postgres`, which is a localhost value but is all the repository contains. Answered by one query, not by inference: `SELECT rolname, rolsuper, rolbypassrls, rolcreaterole, rolcreatedb, pg_has_role(rolname,'azure_pg_admin','member') FROM pg_roles WHERE rolname = current_user;` **Until it is answered, no document may claim the tenancy boundary between products is enforced.**
2. **What is the Flexible Server tier and its configured `max_connections`?** The connection budget is now shared across one server by AgentCore, the control plane and five Helix services, and it cannot be sized without this. Burstable would additionally disable the built-in PgBouncer.
3. **What actually runs the AgentCore monolith on 7860 in production?** No Dockerfile exists and the only `uvicorn.run` binds `127.0.0.1` with `reload=True`. Must come from the deployment pipeline.
4. **Is there a unified RAG service?** Both service clients prefer `rag_service_url` and the per-service settings are marked legacy, but no directory, Dockerfile or port exists. The port map is complete only for the fallback topology.
5. **Does any production runbook, script or Azure DevOps pipeline outside the 31 dormant workflow files build the microservice images from their current paths?** The in-repository search found nothing, but an external pipeline would not appear there — and it is the only thing that could turn a `git mv` into a deployment incident.
6. **Do `package` and `product_release` stay AgentCore-owned, or become `platform_package` / `platform_product_release`?** Six writers, one answer, and it decides whether the two moved services need a documented grant exception or a table rename. See C10.
7. **AgentCore's licence position.** No `LICENSE`, `NOTICE` or `COPYING` file anywhere; no `license` field in either manifest; every structural fingerprint of a Langflow fork. A legal question, not an architectural one — but it gates any IP conversation.
8. **Does any Langflow-derived code travel into `platform/` or `shared/` during the extraction?** Believed not, unproven. Note that the extraction boundary just moved: `platform/` now contains two services lifted out of `agentcore/src/services`, so the provenance audit must cover them explicitly rather than by assuming the folder was always new.
9. **Are the three frontend dev ports (3000 / 3100 / 3200) acceptable**, given AgentCore's CORS default already names `http://localhost:3000`?
10. **Is advisory lock id 880412 genuinely free?** It is proposed for Helix and verified against nothing. Under one database the three lock ids share one keyspace, so this must be confirmed and checked in rather than assumed. AgentCore's 112233 is verified at `alembic/env.py:95` and must not change.

---

> **Related and urgent.** `agentcore/scripts/keyvault_master.env` is git-tracked, not gitignored, and contains 27 real secret values across 18 commits dating to 14 March 2026 — including the HS256 signing key that also derives the credential-encryption key, and the service API key that resolves to a `root` superuser. Deleting the file does not help; the values live in history and in every existing clone. **Rotate before deleting**, and treat it as a security incident owned by the AgentCore team rather than a Helix programme item. This bears directly on Part 2: any filtered export must be verified to carry no secrets in any commit. **The one-database decision does not touch this item and does not reduce its urgency.**
>
> **A lower-severity companion, filed beside it and deliberately not allowed to dilute it.** `agentcore/src/services/region-gateway/regions.json` is git-tracked and carries a literal `"api_key": "agentcore-backend-svc-key-001"` on all three region entries — verified. `config.py` prefers Key Vault (`agentcore-region-registry`) and *raises* if `REGION_GATEWAY_KEY_VAULT_URL` is unset, so this is a development fixture rather than the production source. It is nonetheless a plaintext key literal in the repository and belongs in the same rotation list. What makes it worth naming is where that key resolves: `services/auth/utils.py:76–100` compares the presented `x-api-key` against `settings.backend_service_api_key` and, on a match, returns a **synthetic, never-persisted** `User(id=00000000-…-0000, username="__region_gateway_service__", is_superuser=True, role="root")` with no `org_id` and no `dept_id`. That check sits at step 3 of the *generic* `get_current_user` dependency, not a dashboard-only one, **so the key authenticates as a root superuser on every endpoint that depends on `get_current_user`** — a materially wider reach than the docstring implies. The remediation already scheduled in 07 stands: shadow-log every action for a full traffic cycle, derive the minimal scope set, then replace the key with a platform-issued service-account token carrying an explicit scope set and delete `_validate_service_api_key` with it. **Moving the region-gateway folder would achieve none of this, which is precisely why the folder stays and only the credential moves.**
