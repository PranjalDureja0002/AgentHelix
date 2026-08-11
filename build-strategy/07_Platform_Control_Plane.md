# 07 · The Target Architecture — One Platform, Two Products

> **SINGLE-DATABASE RULING — governing, and it supersedes passages throughout this document.** The client has ruled: *"Ok. Then I will proceed with 1 DB only. Please update all docs accordingly with this approach now."* There is **one PostgreSQL database**, named `agentcore`, on the existing General Purpose Azure Flexible Server — the database AgentCore runs against in production today (`scripts/keyvault_master.env:6`, verified). It holds all three products, namespaced **by table-name prefix inside `public`**: AgentCore keeps its existing unprefixed names, platform takes `platform_`, Helix takes `helix_`. The three-database design described below in §2.2, §3.3, §6.2, §8 and §9 is **superseded**; each of those passages is marked in place and points here. Four conditions make the single database safe, all mandatory and all CI-tested: separate Alembic version tables (§6.2a), `include_object` filters in all three `env.py` files (§6.1 item 0.2 and §6.2a), separate processes with separate `MetaData()`, and per-product `GRANT`/`REVOKE`. The costs are real and are recorded honestly in **§9.4**, not argued away. One question remains **blocking**: what database account AgentCore connects as in production — if it is the Flexible Server administrator, condition 4 does not hold and the tenancy contract cannot be honestly claimed. See §9.5.

**The client has lifted the constraint that made every earlier version of this document wrong. AgentCore may now be modified: its schema, its tables, its UI, its code. "Nothing may break" means *no regressions*, and no regressions is achieved by expand-contract migration — add, dual-write, dual-read, prove equivalence, cut over, contract — not by avoidance. The read-only mirror recommended in the previous edition is therefore superseded in full, and this document replaces it with the architecture that was previously unavailable: the shared concerns move **out** of AgentCore and **into** a Platform Control Plane, and both products consume them. One organisation, one workspace tree, one directory of people, one scoped role-binding model, one approval engine, one secret store, one catalogue governance spine, one entitlement record. AgentCore gets a materially better platform than it has today — scoped bindings instead of a `varchar(50)`, a real create-department API where none exists, maker≠checker enforced in the database, per-org key encryption instead of one global Fernet key with a published fallback. Helix gets the spine it needs without re-implementing it. The client's sentence — added once, honoured twice — becomes true for departments, people, approvals and catalogues, and this document is explicit about the two places where it does not become true for free: a person needs one workspace-level role template applied before an AgentCore developer can author governed context in Helix, and a model needs one recorded retention decision before it may carry content-classed prompts. The honest costs are stated in §9 and §10: the control plane becomes a dependency of both products, AgentCore's boot machinery must be repaired before any of this is safe to ship, and four findings from the adversarial review remain open.**

---

## 1 · The requirement, the constraint change, and what is now superseded

### 1.1 The requirement in the client's words

> A Super Admin creates a department, say "PwC-HC1-Ext". The department admin adds 4–5 developers. Those people build, test and deploy agents in AgentCore. The Super Admin must **not** have to create that department again in Helix (where it is a Workspace), nor add those users again (where they are Creators and Reviewers). Added once, they can also create Context Lakes and Context Products, with the Department Admin (= Workspace Admin) owning approval processes in **both** products. A model onboarded once in the Model Catalogue — say Claude Opus 4.7 — must be usable in both products. The same applies to the MCP page and the Connectors page.

And, separately and decisively:

> I never said we cannot modify or change anything in AgentCore. If needed we will change its schema, add / delete / modify tables, change the UI for common reusability etc.
> Leave the timeline aside. I need the perfect Product.

### 1.2 What that changes

The previous edition of this document opened from a constraint that no longer exists: that AgentCore's repository must not be touched, that the AgentCore-side cost must be one `CREATE ROLE` and one `GRANT SELECT`. Under that constraint the only reachable design was a **read-only mirror**: a control plane that reads AgentCore's identity tables over a `SELECT`-only login, projects them into its own tables, and never writes back. It was a correct answer to the question asked. It is the wrong answer to the question now being asked, for four reasons, each of which is now fixable rather than merely regrettable.

**It made AgentCore permanently authoritative for identity in Scenario 1.** Departments could only be created in AgentCore, because AgentCore is the only place they *can* be created — `api/organizations.py` and `api/departments.py` expose exactly one `@router.delete` each, and organisations and departments come into existence solely as side effects of `POST /api/v1/users/`. The mirror design accepted that and wrote a `409 Conflict` into the contract to express it. The client's requirement that a Super Admin "creates a department" has no first-class API on either side today; the mirror could not add one.

**It left two role models permanently divergent.** AgentCore authorises from a scalar `user.role varchar(50)`; Helix from bitemporal, `ltree`-scoped bindings. The mirror projected one into the other on a schedule and hoped they stayed in step. They cannot: `PATCH /api/users/{id}` changes the scalar without touching the membership rows, so the two sources already disagree in production today, and the mirror faithfully reproduces the disagreement.

**It could never deliver a shared approval engine.** The client asked for the Department Admin to own approvals in both products. The mirror could aggregate pointers into an inbox; it could not enforce maker≠checker, could not route to a role queue, could not invalidate a stale approval, and could not stop AgentCore's live self-approval path (a `department_admin` who requests a department-scoped model approval today gets `request_to = themselves`).

**And it left AgentCore with the platform it has rather than the platform it needs.** One global Fernet key that falls back to a hard-coded literal. Three parallel approval tables that have already drifted. An APScheduler with a memory job store that loses every schedule on restart and double-fires on every replica. Six unauthenticated cache routes, one of which is `flushdb()`. None of that is Helix's problem, and under the old constraint none of it could be fixed.

**Superseded, therefore: §4 (the recommended design), §5 (the contract), §6 (the scenarios), §8 (AgentCore impact) and §9 (migration) of the previous edition.** What survives, and is reproduced here because it is still correct, is most of the *infrastructure* analysis: separate Alembic lineage with its own `MetaData()`, its own version table and its own advisory-lock id; tombstone-never-cascade; the blast-radius discipline around `SQLModel.metadata`. Document 02's infrastructure rulings stand in that respect. Its "zero AgentCore changes" framing does not.

**One clause of that list is itself now superseded: "separate PostgreSQL database rather than a shared schema".** The client has ruled one database. There is one database, `agentcore`, and the separation that a database boundary used to provide is now provided by a table-name prefix plus the four conditions of §6.2a. Everything else in the list survives unchanged, and two of the items — separate `MetaData()` and a separate advisory-lock id — become *more* load-bearing rather than less, because they are now the only thing standing where a database boundary used to stand. `pg_advisory_xact_lock` keys are scoped per database, so under three databases a lock-id collision would have been harmless; under one database the three ids share one keyspace and **must** differ, or a Helix migration silently blocks an AgentCore deploy for the full 60-second `lock_timeout` and then fails it.

### 1.3 What "nothing may break" now means

It means **no regressions**, and it is achieved mechanically, not by avoidance:

- **Expand** — add the new column, table or endpoint alongside the old one. Nullable, server-defaulted, additive.
- **Dual-write** — write both. The old path remains authoritative.
- **Dual-read** — resolve both, serve the old answer, and record every disagreement to a counter.
- **Prove** — the counter reads zero for a sustained window, against production traffic, with every role and route exercised.
- **Cut over** — a flag flip. The old path is retained and revertible.
- **Contract** — drop the old thing, only after its metric has read zero for a full release. This is the one step with an unclean reverse, which is why it is always last and always gated on a number rather than a date.

Every change in §6 is expressed in that shape, with a named flag, a named test and a named rollback.

---

## 2 · The target architecture

### 2.1 The shape

```
                        ┌───────────────────────────────────────────────┐
                        │  SHELL  (@pwc/shell)   one origin, path-mounted │
                        │  /  login · picker · My Work                   │
                        └──────┬──────────────────┬───────────────┬──────┘
                               │                  │               │
                    /agentcore │           /helix │      /platform│ (route subtree,
                               │                  │               │  mounted INTO
                  ┌────────────▼──────┐  ┌────────▼───────┐       │  whichever SPA
                  │ AgentCore SPA     │  │ Helix SPA      │◄──────┘  is loaded)
                  │ canvas · runtime  │  │ lakes·products │
                  └────────────┬──────┘  └────────┬───────┘
                               │                  │
        ┌──────────────────────▼──────┐  ┌────────▼──────────────────────┐
        │  AGENTCORE BACKEND          │  │  HELIX BACKEND                │
        │  :7860 + 4 microservices    │  │  core:8100 · gateway:8101     │
        │  pinecone 8003 graph-rag 8004│ │  workers:8102 · sandbox:8103  │
        │  guardrails 8005 region-gw 8006│ │ copilot:8104                │
        │  pcp-client (pinned wheel)  │  │  pcp-client (pinned wheel)    │
        │  L0 LRU·L1 Redis·L2 SQL·L3 HTTP│ │ L0 LRU·L1 Redis·L2 SQL·L3   │
        └───────┬──────────────┬──────┘  └──────┬───────────────┬────────┘
                │              │                │               │
                │  RS256 JWKS  │  /platform/v1  │               │
                │  cap_epoch   │  outbox events │               │
                │              ▼                ▼               │
                │   ┌────────────────────────────────────────┐  │
                │   │  PLATFORM CONTROL PLANE  :8007         │  │
                │   │  ────────────────────────────────────  │  │
                │   │  identity · scopes · bindings          │  │
                │   │  approvals · secrets · entitlements    │  │
                │   │  catalogue governance spine + CATALOGUES│ │
                │   │  sessions · tokens (sole issuer)       │  │
                │   │  ledger spine · outbox                 │  │
                │   ├────────────────────────────────────────┤  │
                │   │  model-service  :8001  ⇢ MOVED here    │  │
                │   │  mcp-service    :8002  ⇢ MOVED here    │  │
                │   │  (folders move; ports, URLs, image     │  │
                │   │   names and x-api-key all unchanged)   │  │
                │   └──────────────────┬─────────────────────┘  │
                │                      │                        │
        ┌───────▼──────────────────────▼────────────────────────▼───────┐
        │        ONE POSTGRESQL DATABASE — name: `agentcore`            │
        │        on the existing General Purpose Azure Flexible Server  │
        │  ───────────────────────────────────────────────────────────  │
        │  AgentCore  · NO PREFIX (69 existing + all future)            │
        │             · alembic_version            · lock 112233        │
        │  Platform   · platform_*                 (~54 tables)         │
        │             · alembic_version_platform   · lock 770311        │
        │             · FORCE RLS on every tenant table                 │
        │  Helix      · helix_*                    (~61 tables)         │
        │             · alembic_version_helix      · lock 880412        │
        │             · FORCE RLS on every tenant table                 │
        │  ───────────────────────────────────────────────────────────  │
        │  Boundary = GRANT/REVOKE + 3 include_object filters.          │
        │  NOT a property of the server. See the cost ledger, §9.4.     │
        └───────────────────────────────────────────────────────────────┘

  AUTHORITY:  control plane is the ONE writer of every platform_ table.
              No product ever writes another product's tables.
              Products READ platform_ catalogues directly (L2, §9.1) —
              a read, never a write. No reverse path, no reconciliation.
```

**Two things in this diagram changed with the single-database ruling and are worth reading twice.** The three database boxes collapsed into one, and the catalogues moved *into* the control-plane box rather than being split across product boxes — because a name prefix, unlike a database boundary, severs no foreign key. §3.3 carries the reversal. And `L2 proj` became `L2 SQL`: the projection tables are gone, replaced by a direct read of `platform_` tables in the same database. §9.1 carries that.

### 2.2 Every component, and what it owns

**The Platform Control Plane (PCP).** A FastAPI service on port 8007 — free; AgentCore's monolith holds 7860 and the six microservices hold 8001–8006, two of which now sit with the control plane (see below). **Superseded by the single-database ruling: its own PostgreSQL database (`platform`), objects in schema `cp`.** The control plane's tables live in the shared `agentcore` database, in `public`, under the `platform_` prefix. The `cp.` qualifier used throughout §3.3, §4 and §5 of this document is now the `platform_` prefix — `cp.catalogue_entries` → `platform_catalogue_entries`, `cp.secrets` → `platform_secrets`, `cp.role_bindings` → `platform_role_bindings`. **The design of each table is unchanged; only its name is.** The prefix rule extends past tables to functions, types, domains and enums, because `public` is one namespace for all of them: `cp_current_org()` → `platform_current_org()`.

Ownership and roles survive with names disambiguated for a shared database: a `NOLOGIN NOBYPASSRLS` role `platform_owner` owns everything and runs migrations only, a non-owning `NOBYPASSRLS` `platform_app_rw` serves the application, `platform_secrets` holds the only column privileges on secret material, and `platform_app_ro` serves analytics. `FORCE ROW LEVEL SECURITY` on every tenant-scoped table from day one — `FORCE` is what stops the owner being exempt from its own policies, and in a shared database that matters more, not less. Its own `MetaData()` instance — never `sqlmodel.SQLModel.metadata`, and `sqlmodel` is **forbidden as a dependency** of the platform package, absent from its `pyproject.toml` rather than merely unused. Its own Alembic lineage with `version_table='alembic_version_platform'` and `version_table_schema='public'` set explicitly, its own `include_object` allow-list on `platform_` only, and `pg_advisory_xact_lock(770311)` — explicitly not AgentCore's `112233`, verified at `alembic/env.py:95`, and now genuinely in the same keyspace rather than merely conventionally distinct. Migrations run from a Job, never from a request-serving process. The package imports nothing from `agentcore.*` or `helix.*`, CI-enforced, so it deploys unchanged in every scenario.

**Why prefix rather than a PostgreSQL schema.** Schemas are the more natural mechanism and would have been chosen on a green field. They are unavailable here: AgentCore's 69 tables are in `public`, all 188 of its revisions call `op.batch_alter_table(..., schema=None)`, and `01_As_Is_Baseline.md:173` records that no non-`public` schema is used anywhere and that `search_path` is never manipulated. Moving AgentCore into a schema is a 69-table rename against a live production database by another route, and we do not do it — 188 revisions reference the old names, ~66 FK columns point at `user.id` alone, and `services/auth/hard_delete.py` builds its delete list from a runtime `SQLModel.metadata` scan. Since AgentCore must stay unprefixed in `public`, and mixing "one product in a schema, two in `public`" produces a filter that has to reason about both schema and name, one mechanism is used consistently. The asymmetry — AgentCore's namespace expressed as "everything not prefixed" — is deliberate and load-bearing: it is what makes AgentCore's filter a **deny-list**, which means every future AgentCore table is included automatically with no filter edit.

**model-service (:8001) and mcp-service (:8002) move to the control plane.** The client asked whether the microservices behind the shared catalogues should move with them. Two do. `model-service` moves to `platform/services/model-service/` because both products need LLM inference and AgentCore has no fallback whatsoever — `components/models/registry_model.py:4` states *"No provider SDKs are imported here"*, thirteen modules import `model_service_client`, and **AgentCore cannot invoke a single LLM without it running**. The decisive argument is drift, not architecture taste: `model_registry` has **three** SQLModel classes today (monolith 34 columns at `services/database/models/model_registry/model.py:48`, model-service 28, guardrails-service 27) and they already disagree on defaults — model-service declares a `ModelEnvironment.TEST` member the monolith does not have and defaults `environment='test'` against the monolith's `'uat'` (verified: `src/services/model-service/app/models/registry.py:22-24`, `:48` versus `model/model.py:19-24`). `mcp_registry` has two classes (34 versus 25 columns) and mcp-service defaults `deployment_env='DEV'`, which is not a legal value in the monolith's own inline comment (`# UAT | PROD`). Moving each service to sit with the registry it serves resolves drift that exists in production today rather than compounding it.

The other four stay in AgentCore. `guardrails-service` (**:8005**) splits at the table and code-path level, never at the deployment level — the NeMo/Presidio rail executor is genuinely shared, but the Anti-Pattern Shield is a different object (`shield_rulesets.lake_id NOT NULL`, rules compiled from ontology concepts) with an 8–20 ms budget that forbids a network hop, so Helix builds the Shield compiler inside helix-core and its enforcement point inside helix-gateway. `graph-rag-service` (**:8004**) is Neo4j and Helix has ruled against a graph engine. `pinecone-service` (**:8003**) is Pinecone SaaS and Helix has ruled pgvector in the same database, no second store — the same one-database ruling that governs everything else here. `region-gateway` (**:8006**) is a pure `httpx` proxy with no database dependency at all; what moves is its *credential*, not its folder.

**Port correction, verified three ways.** Earlier drafts and the brief carried guardrails at 8003 and pinecone at 8005. They are transposed. Every service was checked against its Dockerfile `EXPOSE`, its Dockerfile `CMD --port` and its `app/config.py` `port: int` default, and all three agree for all six: model 8001, mcp 8002, **pinecone 8003**, graph-rag 8004, **guardrails 8005**, region-gateway 8006. The code has never disagreed with itself; only the prose has. `clarifications2.0.md:293` carries the transposition and must be corrected. **Port rule: a service that moves folder keeps its port.** Moving a folder is a repository change; renumbering a live service is a deployment change with real risk and no benefit.

It owns: persons and org identities; organisations, domains, workspaces and the `ltree` scope tree; roles, the namespaced action catalogue, and role bindings with delegation and recertification; sessions and token issuance; approval policies, requests and decisions; secrets and rotation; entitlements, feature flags and quotas; the catalogue **governance spine**; the audit ledger spine; and the transactional outbox that drives every projection.

**`pcp-client`.** A pinned, versioned wheel that both products import. Two transports, one API: `http` (all scenarios) and — deliberately removed from earlier drafts — no in-process transport, because an in-process control plane runs as the host product's database role and voids the `NOBYPASSRLS` separation that is the entire tenancy argument. The client resolves capabilities from a process-local LRU keyed `(sub, cap_epoch)`, backed by a product-namespaced Redis layer, backed by an HTTP call. **On the hot path there is zero network I/O**: `cap_epoch` is a token claim, so a capability change invalidates by construction rather than by a cache-busting protocol.

**Local projections — and the distinction an updater must not collapse.** `public.organization`, `public.department` and `public."user"` remain AgentCore's own physical tables, carrying control-plane ids, maintained by an outbox consumer with exactly one writer and no reverse path. **They survive the single-database ruling unchanged**, and they survive for a referential-integrity reason that has nothing to do with caching: 61 AgentCore tables carry `org_id`, ~66 FK columns point at `user.id`, and `Project` and `UserDepartmentMembership` carry composite FKs into `organization`. These are **not** L2 cache tables. The L2 projection tables described in the previous edition of §9 *are* deleted (§9.1); these three are not. Do not conflate them.

What no longer follows is the second half of the old sentence. These projections were also described as "what stops the design from severing the fourteen enforced foreign keys of §3.3". That is no longer their job, because in one database nothing severs those foreign keys. §3.3 reverses accordingly.

**The shell.** One origin, path-mounted. `access_token_ag` is set with `path: "/"`, `sameSite: "lax"` and **no `domain` attribute** — a host-only, JS-readable cookie — so two hostnames cannot share a session and one origin makes cross-product session continuity free. `src/frontend/nginx.conf` already ends with `include /etc/nginx/extra-conf.d/*.conf;` inside the `server` block, so `/helix`, `/platform` and `/ops` are dropped-in files rather than an edit to a shipped config.

---

## 3 · The ownership table

This is the most useful artefact in the document. Read the third column as the answer to "who is the single writer".

> **Naming, once, for the whole of this document — §3, §4 and §5 where it appears most, and equally §2, §6, §7, §9 and §10 where it appears in passing.** Every `cp.<name>` anywhere in this document is now `platform_<name>` in the shared database: `cp.orgs` → `platform_orgs`, `cp.workspaces` → `platform_workspaces`, `cp.persons` → `platform_persons`, `cp.org_identities` → `platform_org_identities`, `cp.role_bindings` → `platform_role_bindings`, `cp.secrets` → `platform_secrets`, and so on. The `cp.` form is left in place rather than mechanically rewritten, because **the table designs are unchanged and the reasoning is what matters**, and a blind find-and-replace through several hundred lines of DDL and API contract is a worse risk than a mapping rule stated once — but the physical name is always the prefixed one, and any DDL written from this document uses the prefix. **There is no `cp` schema.** Namespacing is by table-name prefix inside `public`; `cp.` here is a legacy qualifier retained for legibility, not an instruction to create a schema, and a reader who writes `CREATE SCHEMA cp` from this document has misread it. The same mapping applies to functions: `cp_current_org()` is `platform_current_org()`.

### 3.1 Identity, tenancy and access

| Object | Owner | Ruling |
|---|---|---|
| `public.organization` | **Control plane**, projected | `cp.orgs` is a strict superset (slug, `home_region`, `residency_family`, `isolation_mode`, 5-state status). AgentCore's table survives as an outbox-written projection carrying control-plane ids, because 61 tables carry `org_id` and `Project`/`UserDepartmentMembership` carry composite FKs into it |
| `public.department` | **Control plane**, projected | Maps to `cp.workspaces` (leaf) and `cp.domains` (has children), derived once from `parent_dept_id`. `admin_user_id NOT NULL` does **not** survive: administration becomes a `workspace_admin` binding, which permits two admins or transiently none |
| `public."user"` | **Split** | Person-level facts (who this human is, which IdP subject) → `cp.persons` + `cp.org_identities`. AgentCore-local facts (`store_api_key`, opt-ins, profile image, agent/project links) stay. `id` is preserved so ~66 FK columns are untouched |
| `user.role` (scalar) | **Control plane** | Becomes a read-only derived mirror of the highest-priority live binding. All four write sites removed. This is the authorisation source today — `decorators.py` and `utils.py:67` both read the scalar, never the membership `role_id` |
| `user.is_superuser` | **Control plane** | A three-role bitmask (root, super_admin, department_admin) masquerading as a boolean, and stale on any password-less role change. Its two readers become explicit action keys |
| The six denormalised user columns | **Control plane** | `creator_email`, `creator_role`, `department_admin_email`, `department_admin`, `department_name` (**declared twice** — line 38 and the indexed line 44) → replaced by a view. `created_by` is **kept permanently**: it is a real FK used by delete-safety logic |
| `user_organization_membership`, `user_department_membership` | **Control plane** | Flat, non-temporal, single-scope bindings. Generalised by `cp.role_bindings`. Note the live vocabulary defect: org memberships filter `{accepted, active}`, department memberships filter `{active}` only |
| `public.role`, `permission`, `role_permission` | **Control plane** | `role.name` carries a **global** `uq_role_name`, so two tenants cannot both have a role called `analyst`. Custom roles become org-scoped |
| `api/roles.py` — Access Control (8 routes) | **Control plane** | `_ensure_access_control_actor:502` hard-restricts every route to `role=='root'`, so the elaborate super_admin scoping beneath it is unreachable dead code today. Delete rather than port |
| `timeout_settings` | **Control plane** | `UNIQUE(setting_key)`, **no `org_id`** — one session timeout for every tenant is a correctness defect, not an inconvenience |
| `PLATFORM_ROOT_EMAIL` escalation | **Control plane** | A bootstrap backdoor keyed on a mutable env string, no expiry, no ledger. Becomes a `break_glass` operator row with mandatory expiry and a per-use ledger entry |
| `backend_service_api_key` → synthetic `role="root"` | **Control plane** | Returns a non-persisted `User(id=0000…, role="root", is_superuser=True)`. Becomes a scoped service account |
| `PermissionChecker` (enforcement) | **AgentCore** | Enforcement stays local — a network hop per authorisation check would make AgentCore unavailable whenever the control plane blips. Only the *resolver* changes |
| `services/auth/hard_delete.py` | **AgentCore**, control-plane-orchestrated | Keeps deleting its own tables, but from an **explicit checked-in list**, not a runtime `SQLModel.metadata` scan (§6.1) |

### 3.2 The catalogues

| Object | Owner | Ruling |
|---|---|---|
| Model catalogue — **governance spine** | **Control plane** | `platform_model_groups` + `platform_model_endpoints`: identity, provider, kind, region, retention class, snapshot pinning, credential reference, lifecycle, approval, ceilings |
| Model catalogue — **physical row** | **Control plane, unified** | ~~Each product keeps a physical row~~ **Superseded — see §3.3.** One physical table, in the platform namespace, with both products' foreign keys pointing at it natively. The single-database decision is what unlocked this |
| MCP registry | **Control plane, unified** | One `platform_mcp_servers`. stdio survives; Helix's `url NOT NULL` is what changes |
| `connector_catalogue` ≡ Helix `connections` | **Control plane, unified** | **The brief's premise was wrong.** This is not an agent-tool list: its columns are `host`, `port`, `database_name`, `schema_name`, `username`, `password_secret_name`, `ssl_enabled`, `tables_metadata`, and its providers are postgresql / oracle / sqlserver / mysql / azure_blob / sharepoint / outlook. It is a **data-source connection registry** — genuinely the same object as Helix `connections`, and now genuinely one table, `platform_connections`, taking the richer Helix shape |
| `connector_definitions` / `connector_installs` | **Control plane**, net-new | AgentCore's `provider` varchar *is* its driver key. There is no manifest, version, capability-flag or certification layer at all. This is new, not a merge |
| Guardrail catalogue (safety rails) | **Control plane** spine | `guardrail_catalogue` + `guardrail_version` + `nemo_service.py` is a "may this be said?" catalogue. Its immutable snapshot-frozen-at-deploy pattern is adopted verbatim — it is already correct |
| `guardrail_catalogue.model_registry_id` FK | **Preserved, re-pointed** | Doc 17 requires that any rail invoking a model resolve through the registry. AgentCore **already does this**. The strongest pre-existing convergence in the whole area. It was previously the reason the physical row had to stay local; under one database it re-points at `platform_model_groups.id` and stays a real, enforced foreign key (§3.3) |
| Rate-limit buckets | **Control plane** config, product-local enforcement | Configuration (ceilings, allocations, budgets) in the control plane; the token bucket stays in Redis on the hot path |
| Secrets | **Control plane** | `cp.secrets` + `cp.secret_versions` with per-org KEK. Azure Key Vault is **promoted**, not discarded: it becomes the `azure_kv` driver behind `cp.external_secret_backends` |
| `AGENTCORE_SECRET_KEY` | **AgentCore only** | Must never be shared. It also seeds the Fernet derivation, so a compromise that could read it would both mint AgentCore root tokens and decrypt AgentCore's credential store |

### 3.3 The catalogue placement ruling — REVERSED BY THE SINGLE-DATABASE DECISION

> **This section previously ruled that the catalogues are NOT physically moved, and that each product keeps its own physical serving row. That ruling is superseded and reversed.** It is reproduced below rather than deleted, because the evidence it rests on is correct, was re-verified, and remains the reason the *old* answer was right. What changed is not the evidence but the premise: the argument was entirely about cross-database reach, and there is no longer a second database to reach across. **The catalogues are now physically unified.** A reader who remembers the old text should read §3.3.1 for the evidence, which stands, and §3.3.2 for the ruling, which does not.

#### 3.3.1 The evidence — re-verified, unchanged, and no longer decisive

Earlier drafts moved the physical catalogue tables into the control-plane database. Under three databases that was wrong, and the adversarial review found why. Helix's own schema pack contains thirteen enforced foreign keys onto exactly those tables — eleven of them `ON DELETE CASCADE`:

- `03_connect_and_pulse.sql` lines 108, 159, 183, 207, 236, 273, 349, 373, 396, 414 — **ten** tables with `FOREIGN KEY (org_id, connection_id) REFERENCES connections (org_id, id) ON DELETE CASCADE`, all of them Context Pulse tables that are explicitly Helix-only;
- `04_lifecycle_and_promotion.sql:126` — an eleventh onto `connections`, this one a plain foreign key with default `NO ACTION`;
- `06_consumption_hub_marketplace_autopilot.sql:393` onto `model_registry_entries` (also `NO ACTION`) and `:592` onto `mcp_servers` (`ON DELETE CASCADE`).

And AgentCore has a fourteenth: `guardrail_catalogue.model_registry_id → model_registry.id`, declared nullable at `services/database/models/guardrail_catalogue/model.py:34` and restored by its own dedicated revision, so it is a defended relationship rather than an accident. **Eleven of the fourteen cascade** — the ten Context Pulse foreign keys plus `:592` — and the other three restrict. PostgreSQL does not do cross-database foreign keys. Moving the parent into another database destroys both halves at once: the cascading eleven leave orphaned CDC slots, watermarks, change events and sync runs with nothing to clean them up, while the restricting three lose the interlock that *stops* you decommissioning a model still bound to a live task slot. A trigger-plus-application-check reimplementation of fourteen constraints is not referential integrity; it is fourteen new bugs.

#### 3.3.2 The ruling, reversed

**Every one of those fourteen constraints was severed by a database boundary. Not one of them is severed by a name prefix.** PostgreSQL enforces foreign keys freely within a database; the parent table's *name* is irrelevant to the constraint. The entire load-bearing argument of the old §3.3 was cross-database reach, and cross-database reach is not the situation any more. **The single-database decision is what unlocked this, and it should be said in exactly those words when this reversal is presented.**

**The new ruling: the catalogues are physically unified. One table per catalogue object, in the platform namespace, with both products' foreign keys pointing at it natively.** No trigger reimplementation, no application-level check, no materialised-foreign-key pattern, no epoch, no outbox, no reconciliation loop for the catalogues. All fourteen constraints survive as real, database-enforced, correctly-cascading constraints.

The mechanism is one table carrying **both** uniqueness shapes, so both products' existing foreign-key styles resolve without either product changing its style:

```sql
CREATE TABLE platform_model_groups (
  id       uuid PRIMARY KEY DEFAULT gen_random_uuid(),  -- AgentCore's plain FK target
  org_id   uuid NOT NULL,
  ...                                                    -- governed columns, §5.1
  UNIQUE (org_id, id)                                    -- Helix's composite FK target
);
```

`platform_model_endpoints`, `platform_mcp_servers` and `platform_connections` follow the same pattern. Helix's thirteen constraints re-point at `platform_connections (org_id, id)`, `platform_model_endpoints (org_id, id)` and `platform_mcp_servers (org_id, id)` — same columns, same cascade semantics, same enforcement. AgentCore's fourteenth, `guardrail_catalogue.model_registry_id`, re-points at `platform_model_groups.id`, which is the group level because that is the id AgentCore's saved flows serialise (§5.1).

**A naming reconciliation to record, because two documents name this differently.** The single-database design spec names the unified model catalogue `platform_model_registry`, one table. This document's §5.1 splits the same object into `platform_model_groups` and `platform_model_endpoints`, for a reason that is not cosmetic: AgentCore needs one stable id forever because `components/models/registry_model.py:56-59` serialises the model choice as a literal string into saved agent JSON, while Helix's `UNIQUE (org_id, provider, model_id, provider_snapshot_id, region)` forces one row per region and per pinned snapshot. The split is how one onboarding act serves both. **Ruling: the two-table split stands, and `platform_model_registry` in the design spec reads as the collective name for the unified model catalogue realised as those two tables.** Each of the two carries both uniqueness shapes, so the spec's actual requirement is satisfied at both levels. This wants ratifying rather than assuming — it is listed under Decisions.

**What each product keeps physically: nothing.** After contract, `model_registry`, `mcp_registry` and `connector_catalogue` are dropped from AgentCore, and `connections`, `model_registry_entries` and `mcp_servers` never exist as `helix_`-namespaced tables at all. Both products keep their *joins* — natively, in SQL, which is the thing three databases made impossible.

**The reconciliation work that unification leaves, and it is real.** A schema merge is not free, and three concrete mismatches must be resolved rather than waved at.

1. **`model_registry.org_id` is nullable.** Verified: `services/database/models/model_registry/model.py:63` declares `org_id: UUID | None = Field(default=None, foreign_key="organization.id", nullable=True, index=True)`. A composite FK onto `(org_id, id)` requires `org_id NOT NULL`, so a NULL-org row cannot satisfy it. The backfill is already a programme item and already has a revision in the tree — `d0e1f2a3b4c5_add_model_registry_action_permissions_and_backfill_org_id.py`. **Make `org_id NOT NULL` a hard precondition of the catalogue phase**, and note that §6.6 already rules how NULL-org rows are classified.
2. **The environment vocabulary already disagrees in production.** The backend's `ModelEnvironment` is `{uat, prod}` defaulting `uat` (`model/model.py:19-24`); model-service's duplicate SQLModel is `{test, uat, prod}` defaulting **`test`** (`src/services/model-service/app/models/registry.py:22-24`, `:48`). Two definitions of one table, disagreeing on a default, today. The unified column takes the superset `{test, uat, prod}`. There is a second axis: revision `e0f1a2b3c4d6_add_model_registry_environments_array.py` added an `environments` **array** alongside the scalar. The unified table carries one representation, and which one belongs to the catalogue workstream — but it must be ruled **before** the backfill, not during it.
3. **`connector_catalogue` versus Helix `connections`.** §3.2 already established these are the same object. The unified `platform_connections` takes the Helix shape, which is strictly richer (`scope_path ltree`, `integration_method`, `politeness`, `environment_class`, `read_only_verified`), and AgentCore's rows import into it.

**Table-count consequence, so nobody quotes the old figure.** The previous ~185 total counted each product's serving row separately. Unification counts each catalogue once: platform 51 → **54**, Helix 64 → **61**, AgentCore ~70 → **~67**, total **≈182**. Recount at the gate where the platform lineage lands rather than restating either figure from memory.

**And the price, which must be stated in the same breath as the benefit.** **Unifying the catalogues buys simplicity now and costs separability later.** A future move of Helix to its own server was previously a `pg_dump`; it now additionally requires severing and reimplementing three foreign keys that today cross nothing and would then cross a server boundary. Both halves of that sentence appear together wherever this ruling is cited. §9.4 carries it in the ledger.

#### 3.3.3 The governance spine, which survives unchanged

The spine is not affected by the reversal. What disappears is the *second* copy — previously spine plus one row per product; now spine plus one row, full stop.

```sql
-- control plane: the spine. One row per governed catalogue object, per org.
-- Physical name: platform_catalogue_entries.
CREATE TABLE cp.catalogue_entries (
  id                uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id            uuid NOT NULL DEFAULT cp_current_org(),
  resource_type     text NOT NULL CHECK (resource_type IN
                      ('model_group','model_endpoint','mcp_server',
                       'connection','connector_install','guardrail_definition')),
  name              text NOT NULL,
  owning_scope_id   uuid NOT NULL,                    -- workspace or domain
  scope_path        ltree NOT NULL,
  visibility        text NOT NULL DEFAULT 'private'
                      CHECK (visibility IN ('private','scope','org')),
  lifecycle_state   text NOT NULL DEFAULT 'proposed'
                      CHECK (lifecycle_state IN ('proposed','approved','active',
                             'needs_reapproval','deprecated','disabled','rejected')),
  is_platform_global boolean NOT NULL DEFAULT false,   -- affirmative act, never a backfill default
  approval_request_id uuid,
  secret_id         uuid REFERENCES cp.secrets(id),
  epoch             bigint NOT NULL DEFAULT 1,
  attrs             jsonb NOT NULL DEFAULT '{}'::jsonb, -- type-specific governed facts
  UNIQUE (org_id, id),
  UNIQUE (org_id, resource_type, name)
);
```

The spine's `id` **is** the catalogue table's `id` — a shared primary key. `platform_model_groups.id = platform_catalogue_entries.id`, and likewise for `platform_mcp_servers` and `platform_connections`. So the polymorphic governance columns (lifecycle, visibility, approval, `is_platform_global`) live once, on the spine, and the type-specific columns live once, on the catalogue table, and a join resolves both.

> **Superseded text, recorded so the change is legible.** This paragraph previously read: *"Each product maintains a physical row whose primary key **is** `cp.catalogue_entries.id` … It is still one governance decision and one approval; it is simply not one physical table. This is a materialised foreign key pattern."* It is now **one** physical table. The materialised-foreign-key pattern is retained for `organization`, `department` and `"user"` (§2.2), where it is still needed for referential integrity; it is **not** used for the catalogues, where a real foreign key is now available and a real foreign key is strictly better. It is one governance decision, one approval, **and** one physical table.

### 3.4 Things that look shared and are not — do not sell reuse here

| Word | AgentCore's object | Helix's object | Why they must not merge |
|---|---|---|---|
| **Connectors** | Connection *instances* — host, port, credentials | `connector_definitions`: a global driver/manifest/version/certification registry with **no `org_id`** | Two different levels of one domain. Rename AgentCore's page to **Connections**; the Catalogue tab called "Connectors" is the driver shelf |
| **Guardrails** | Safety rails: "may this be said?" (NeMo, Presidio) | `shield_rulesets`: the Anti-Pattern Shield, `lake_id NOT NULL`, rules compiled from `Anti-Pattern` **concepts** in the ontology | Doc 17 §G.2 says the Shield exists "here and nowhere else" and calls it a named stub today. AgentCore has no lakes, no ontology, no concepts. **Zero reuse** |
| **Context Pulse** | *Nothing* | `cdc_slots`, `change_events`, `capture_watermarks`, `sync_schedules`, `sync_runs`, `derivation_jobs`, `freshness_slos`, `schema_drift_events`, `gateway_agents` | AgentCore has no equivalent for any of them. `services/trigger/service.py` schedules agent *runs*, not source change capture |
| **status** (catalogues) | `{connected, disconnected, error}` — **health**. `mcp_registry.status` literally defaults to `'disconnected'` | `{draft, pending_approval, active, paused, quarantined, archived}` — **lifecycle** | Two orthogonal axes wearing one column name. The target column is `lifecycle_state`; health moves to `cp.*_health_current` |
| **environment** | `model_registry.environments`, promoted UAT→PROD by mutating the same row | `task_slot_mappings.stage`, which **freezes** with the Test candidate so the eval certificate covers context and model together | Different questions. Do not unify |
| **Approval** | A promotion **executor** — Pinecone namespace migration, Neo4j graph migration, guardrail promotion — with ~40 lines of decision recording bolted on | A decision **record** with policy snapshot, artefact digest and immutability after resolution | Migrating "approvals" wholesale would drag Pinecone migration into the control plane and break S2 |
| **Job queue** | `JobQueueService`: in-process `asyncio.Queue` per build id for SSE progress fan-out | `helix.jobs`: durable leased work queue, `FOR UPDATE SKIP LOCKED`, reaper, cross-org fair scheduling | Merging them makes every progress tick a database write. Keep both |
| **Audit log** | `model_audit_log`, `mcp_audit_log`: two narrow mutable tables, no sequence, no chain, no outcome, no reason code | `ledger_entries`: per-org monotonic seq, hash-chained, INSERT-only three ways, anchorable | Same word, different guarantee. The spine is shared; `decision_ledger_answers` is Helix-only and content-classed |
| **Tracing** | Langfuse, carrying prompt and completion **content**, in its own backing store | OTel, content-free **by mandate**, which is what makes a managed backend lawful | Opposite data classifications. **Two stores, permanently.** Shared: `correlation_id`, `trace_id`, `span_id` and W3C traceparent |

*One clarification this row needs under the single-database ruling, because the phrasing invites a misreading.* Langfuse's store is **not** a fourth namespace in the shared `agentcore` database and is not an exception to §2.2. It is a self-hosted third-party product with its own schema, its own migration lineage and its own `LANGFUSE_SCHEMA_LOCK` fingerprint, and it stays on its own infrastructure. The one-database ruling governs the three *products'* tables — AgentCore unprefixed, `platform_`, `helix_` — and says nothing about a vendored observability backend. The reason the two trace stores stay separate is **data classification**, not topology, and that reason is untouched by the client's decision: one carries prompt and completion content and the other is content-free by mandate. Who owns and operates the self-hosted Langfuse, at what version and what capacity, remains open — **unknown, must be obtained.**
| **Playground** | `/playground/:id` — chat acting **as you** | Context Playground — acts **as a chosen consumer**, through that grant's masking and row filters | Testing as yourself proves nothing. Different instruments |
| **root** | An **in-tenant** superuser, added as a member of every org it creates, permissions = union of every `permission` row | `platform_operators`: outside the org model, holds no binding, structurally unable to read tenant content | Opposite designs sharing a word. `root` is **not registered as a role** |
| **super_admin** | 47 UI permission keys with **no scope qualifier** — scoping is imperative code in `api/users.py` | Standing read of all business content, every read ledgered | Same string, materially different power and a different audit obligation |
| **Release Management** | Agent release | A 24-screen promotion pipeline with conformance gates, semantic diff, blast-radius preview, release dossiers, freeze windows | Two orders of magnitude apart. Do not present one as the other's implementation |
| **Agent / Context Product** | An executable graph on an `@xyflow` canvas that **acts** | A published, frozen, versioned semantic artefact that is **read** through a Gateway grant | Keep both nouns permanently. Unifying them would be the single worst terminology decision available |

---

## 4 · The control-plane contract

Base path `/platform/v1`. Additive-only within a major version; every response carries `X-Platform-Contract: 1`. The frozen OpenAPI document is committed to all three repositories as `contract.lock.json` and diffed in CI, so a breaking change cannot merge silently. Errors are always `{"error":{"code","reason_code","message","retry_after_s","correlation_id"}}` — never a bare 500, never a silent empty list. Collection GETs take `?limit=&cursor=&updated_since=`, return `ETag`, and honour `If-None-Match`. Mutations require `Idempotency-Key`. Colon-suffixed paths are actions, not resources.

### 4.1 Authentication — how the products authenticate

**Not a shared secret, and emphatically not `backend_service_api_key`.** Each product deployment holds an EC P-256 private key; the control plane holds only the public key.

```http
POST /platform/v1/oauth/token
  grant_type=client_credentials
  client_assertion_type=urn:ietf:params:oauth:client-assertion-type:jwt-bearer
  client_assertion=<JWT signed by the product key, aud=platform, jti, exp<=60s>
  scope=platform.catalogue.read platform.grants.check
→ 200 {access_token (RS256, 10 min), token_type, expires_in, scope}
```

`cp.service_clients(client_id, product, deployment, public_jwk, scopes[], owner_identity_id NOT NULL, status, rotated_at)`. `owner_identity_id NOT NULL` is deliberate: an ownerless machine identity is an audit finding. Two active JWKs per client with a 30-day rotation overlap.

**On-behalf-of** (RFC 8693) for anything user-scoped, because a catalogue read must reflect *the user's* visibility, not the workload's:

```http
POST /platform/v1/oauth/token
  grant_type=urn:ietf:params:oauth:grant-type:token-exchange
  subject_token=<end-user access token>
  requested_token_type=…:access_token   audience=platform
→ access token with sub=<org_identity_id>, act={sub:"svc:agentcore@uat"}, org, cap_epoch
```

The control plane authorises the **intersection** of workload scopes and the actor's capability set at the requested scope path, and records both `actor_id` and `act.sub` in the ledger — so "AgentCore did it on behalf of Priya" is a fact, not an inference.

### 4.2 Discovery, identity and capabilities

```http
GET  /.well-known/jwks.json
POST /platform/v1/introspect            {token} → {active, sub, org, scope, cap_epoch, act}
GET  /platform/v1/healthz | /readyz | /health/degraded

GET  /platform/v1/me
GET  /platform/v1/me/capabilities?product=agentcore&scope_path=org.pwc.hc1_ext
     → {cap_epoch, scope_path, actions:["agentcore.view_admin_page", …],
        expires_at, degraded:false}
GET  /platform/v1/me/entitlements       → [{product, state, valid_to}]
POST /platform/v1/access:check          batch; one call per screen, not per control
```

`GET /me` returns subject, orgs, workspaces, bindings and `managed_here` per binding, so an admin screen knows what it may edit without knowing anything about provenance mechanics.

### 4.3 Tenancy and identity administration

```http
POST   /platform/v1/orgs                              (platform operator)
GET    /platform/v1/orgs/{org_id}
GET    /platform/v1/orgs/{org_id}/domains
POST   /platform/v1/orgs/{org_id}/domains
GET    /platform/v1/orgs/{org_id}/workspaces?scope_path_prefix=
POST   /platform/v1/orgs/{org_id}/workspaces          ← NET-NEW capability
PATCH  /platform/v1/orgs/{org_id}/workspaces/{id}
GET    /platform/v1/orgs/{org_id}/identities?email=&status=
POST   /platform/v1/orgs/{org_id}/identities
PATCH  /platform/v1/orgs/{org_id}/identities/{id}
POST   /platform/v1/orgs/{org_id}/identities/{id}/invitations
GET    /platform/v1/orgs/{org_id}/bindings?subject_id=&scope_path=&role=
POST   /platform/v1/orgs/{org_id}/bindings
DELETE /platform/v1/bindings/{id}
GET    /platform/v1/orgs/{org_id}/binding-templates
POST   /platform/v1/orgs/{org_id}/binding-templates   ← see §5.4
GET    /platform/v1/roles?product=
GET    /platform/v1/action-catalogue?product=
```

`POST /orgs/{id}/workspaces` deserves the flag beside it. **AgentCore has never had a create-department API.** This is not a replacement of an AgentCore capability; it is the first time the capability exists, and it is the most demonstrable win of the whole programme.

### 4.4 Catalogue

```http
GET    /platform/v1/provider-catalogue
POST   /platform/v1/provider-catalogue                (platform operator)

GET    /platform/v1/orgs/{org}/model-groups
         ?kind=&lifecycle_state=&provider=&product_view=agentcore|helix
POST   /platform/v1/orgs/{org}/model-groups
GET    /platform/v1/orgs/{org}/model-groups/{id}
PATCH  /platform/v1/orgs/{org}/model-groups/{id}
POST   /platform/v1/orgs/{org}/model-groups/{id}/endpoints
GET    /platform/v1/orgs/{org}/model-endpoints:resolve?group_id=&region=&purpose=
POST   /platform/v1/orgs/{org}/model-endpoints/{id}:test-connection
POST   /platform/v1/orgs/{org}/model-endpoints/{id}:decommission
GET    /platform/v1/orgs/{org}/model-endpoints/{id}/limits
POST   /platform/v1/orgs/{org}/model-invocations:batch      (metering)

GET/POST  /platform/v1/orgs/{org}/mcp-servers
GET       /platform/v1/orgs/{org}/mcp-servers:resolve?name=   ← org-scoped
GET/PATCH /platform/v1/orgs/{org}/mcp-servers/{id}/tools
POST      /platform/v1/orgs/{org}/mcp-servers/{id}:probe
POST      /platform/v1/orgs/{org}/mcp-servers/{id}:reapprove  {manifest_hash}
GET       /platform/v1/orgs/{org}/mcp-servers/{id}/manifest-events

GET       /platform/v1/connector-definitions
GET/POST  /platform/v1/orgs/{org}/connector-installs
GET/POST  /platform/v1/orgs/{org}/connections
POST      /platform/v1/orgs/{org}/connections/{id}:test
POST      /platform/v1/orgs/{org}/connections/{id}:broker
            → {handle_id, expires_at (<=300s), dsn_template,
               permitted_operations, politeness}     ← NEVER a secret
GET/POST  /platform/v1/orgs/{org}/guardrail-definitions
GET/POST  /platform/v1/orgs/{org}/guardrail-definitions/{id}/versions

GET/POST  /platform/v1/orgs/{org}/resource-grants
GET       /platform/v1/orgs/{org}/resource-grants:check
            ?resource_type=&resource_id=&subject_id=&scope_path=
```

Note `:broker`. `DatabaseConnectorComponent.provide_connection()` today returns the **plaintext password** in its `Data` payload, which flows to downstream canvas nodes and — because Langfuse serialises node inputs and outputs — into the content-classed trace store. A shared connection row must never resolve to plaintext in a product process. `:broker` returns a short-lived handle; the credential is injected by a sidecar.

Note also `resource-grants:check` carries `subject_id`. The adversarial review found that an earlier signature had no subject dimension, which made AgentCore's per-user `shared_user_ids` sharing unrepresentable and would have leaked credential-bearing rows across departments. Fixed here.

**What the single database changes in this contract, and what it does not.** **The contract itself is unchanged. Not one path, parameter or response shape in §4 moves.** What changes is that some of these GETs stop being the *only* way to read a catalogue. Under one database, Helix and the control plane read the `platform_` catalogue tables directly in SQL, as L2 (§9.1); the HTTP surface above remains the contract for writes, for anything requiring control-plane business logic, and for AgentCore's reads until it adopts a transaction-local org context (§9.1, §6.9 Gate 7). Three consequences worth stating explicitly rather than leaving to be discovered:

- **`ETag` / `If-None-Match` / `updated_since` remain the contract for HTTP consumers and gain nothing from direct reads.** A direct reader sees the row, not the entity tag. `catalogue_epoch` is still the invalidation signal for L0 and L1, and is still delivered as a token claim and by `GET /orgs/{org}/catalogue-epoch`.
- **`:broker` becomes more important, not less.** Direct read access to `platform_connections` must never become direct read access to a credential. Product roles receive `SELECT` on the catalogue tables and **no privilege whatsoever** on `platform_secrets` — and even if that were granted, the per-org KEK is held by the control-plane *service*, so a directly-read secret row is ciphertext. That is a designed property and is stated as a feature in §9.2.
- **`POST /model-invocations:batch`, `:test-connection`, `:probe`, `:reapprove`, `:decommission` and every mutation stay HTTP, unconditionally.** A product never writes a `platform_` table. The single database removes the technical obstacle to a product writing one; the ruling that it must not is unchanged, and is now enforced by `GRANT` rather than by the server (§9.4).

### 4.5 Approvals, secrets, ledger, events

```http
POST /platform/v1/orgs/{org}/approval-requests
       {action_key, subject_ref, bound_to, bound_to_kind, justification}
GET  /platform/v1/orgs/{org}/approval-requests?state=&assignee=me
POST /platform/v1/orgs/{org}/approval-requests/{id}/decisions
POST /platform/v1/orgs/{org}/approval-requests/{id}:withdraw
GET  /platform/v1/orgs/{org}/approval-policies

POST /platform/v1/orgs/{org}/secrets
POST /platform/v1/orgs/{org}/secrets/{id}:use   → ephemeral handle, never material
GET  /platform/v1/orgs/{org}/external-secret-backends

POST /platform/v1/orgs/{org}/ledger-entries
GET  /platform/v1/orgs/{org}/ledger-entries?since_seq=

GET  /platform/v1/events?after_seq=&types=       ← the products' inbox
GET  /platform/v1/orgs/{org}/catalogue-epoch
```

Event types a product subscribes to: `org.created`, `workspace.created`, `workspace.archived`, `identity.created`, `identity.suspended`, `binding.granted`, `binding.revoked`, `approval.resolved`, `entitlement.changed`, `catalogue.updated`, `secret.rotated`, `session.revoked`. Consumers are idempotent through `cp.dedupe_keys` with a per-product namespace, so replay is safe.

There is **no `withdraw`-equivalent for a resolved decision**, deliberately. AgentCore's `POST /approvals/{agent_id}/reset-status` — docstring: *"Reset status back to pending (kept for testing/demo utility)"* — mutates a resolved approval record in production. It is deleted, not migrated.

---

## 5 · The unified catalogues

### 5.1 Models — the split that makes one onboarding act possible

Helix's `UNIQUE (org_id, provider, model_id, provider_snapshot_id, region)` forces one row per region and per pinned snapshot. AgentCore needs one stable id forever, because `components/models/registry_model.py:56-59` serialises the flow's model choice as the literal string `"{display_name} | {model_name} | {uuid}"` into saved agent JSON, and `build_model` at `:154-157` parses `parts[2]` as the id. Splitting one AgentCore row into N rows would orphan every saved flow.

**Two tables resolve it.** A stable *group* is what a product binds to; *endpoints* are the physical, region- and snapshot-specific rows Helix's constraint governs. **Under the single-database ruling these are the unified physical catalogue** — there is no product-local copy beneath them (§3.3). Their physical names are `platform_model_groups` and `platform_model_endpoints`; the `cp.` form below is retained for continuity with the surrounding text.

```sql
CREATE TABLE cp.model_groups (            -- physical name: platform_model_groups
  id              uuid PRIMARY KEY,          -- = the OLD model_registry.id on backfill
  org_id          uuid NOT NULL DEFAULT cp_current_org(),
  provider        text NOT NULL REFERENCES cp.provider_catalogue(key),
  model_id        text NOT NULL,             -- 'claude-opus-4-7'
  model_family    text NOT NULL,             -- 'claude-opus'  (judge independence)
  display_name    text NOT NULL,
  kind            text NOT NULL CHECK (kind IN ('generation','embedding','judge','rerank')),
  owning_scope_id uuid NOT NULL,
  visibility      text NOT NULL DEFAULT 'private',
  lifecycle_state text NOT NULL DEFAULT 'proposed',
  is_platform_global boolean NOT NULL DEFAULT false,
  approval_request_id uuid,
  show_in         text[],        -- AgentCore-scoped; Helix ignores
  default_params  jsonb,         -- AgentCore-scoped
  environments    text[],        -- AgentCore-scoped availability filter
  UNIQUE (org_id, id),
  UNIQUE (org_id, provider, model_id)
);

CREATE TABLE cp.model_endpoints (         -- physical name: platform_model_endpoints
  id uuid PRIMARY KEY, org_id uuid NOT NULL DEFAULT cp_current_org(),
  group_id uuid NOT NULL,
  provider_snapshot_id text NOT NULL,  snapshot_pinned boolean NOT NULL DEFAULT false,
  region text NOT NULL,                          -- may be 'unverified'
  endpoint_url text, deployment_name text, provider_config jsonb,
  credential_secret_id uuid REFERENCES cp.secrets(id),
  credential_mode text NOT NULL DEFAULT 'byo',
  data_retention_class text NOT NULL DEFAULT 'standard',
  retention_terms jsonb,
  content_prohibited boolean NOT NULL DEFAULT true,
  capabilities jsonb NOT NULL DEFAULT '{}'::jsonb,
  rpm_alloc int, tpm_alloc int, concurrency_alloc int,          -- platform allocation
  rpm_ceiling int, tpm_ceiling int, concurrency_ceiling int,    -- provider contract
  lifecycle_state text NOT NULL DEFAULT 'proposed',
  decommission_blocked_until timestamptz,
  UNIQUE (org_id, id),
  UNIQUE (org_id, group_id, provider_snapshot_id, region),
  FOREIGN KEY (org_id, group_id) REFERENCES cp.model_groups (org_id, id) ON DELETE RESTRICT,
  CONSTRAINT ck_active_region_verified
    CHECK (lifecycle_state <> 'active' OR region <> 'unverified') NOT VALID,
  CONSTRAINT ck_content_retention
    CHECK (lifecycle_state <> 'active' OR data_retention_class <> 'standard'
           OR content_prohibited)
);
```

Both tables carry `UNIQUE (org_id, id)` alongside the `id` primary key. That is not redundancy — it is what lets AgentCore's plain `model_registry_id` foreign keys and Helix's composite `(org_id, …)` foreign keys both resolve against the same physical table without either product changing its foreign-key style (§3.3.2).

**Three places Helix must change, not AgentCore.**

1. `provider text NOT NULL CHECK (provider IN ('openai','azure_openai','anthropic','vertex','bedrock','mistral','self_hosted'))` is unusable. AgentCore's live `@register_provider` keys are `openai`, `azure`, `anthropic`, `google`, `google_genai_vertex`, `google_vertex`, `groq`, `openai_compatible`, plus `azure_openai` in `API_KEY_REQUIRED_PROVIDERS`. Six of nine violate the CHECK on contact. Replace it with an FK into `cp.provider_catalogue` — which Doc 08's own governance model requires anyway, because it distinguishes "register a new provider" (a vendor and data-exposure decision) from "add a SKU under a cleared provider".
2. `capabilities->>'kind'` buries a routing discriminator in unindexable JSON. AgentCore already has an indexed `model_type` and filters on it. Promote `kind` to a column.
3. Helix's retention CHECK depends on `capabilities->>'content_prohibited' = 'true'` — a JSON path no writer is obliged to set. Promote it to a boolean so the escape hatch is visible to the type system.

**Region is not derivable.** `https://<resource>.openai.azure.com` carries no region; it is a property of the Azure resource. Inventing one is a fabricated compliance claim. Backfill to the sentinel `'unverified'` with the CHECK created `NOT VALID`, validated per-org only when a Super Admin completes the residency attestation. Helix refuses to bind an `'unverified'` endpoint to a task slot from day one, so the sentinel constrains Helix immediately and AgentCore never.

**Retention backfills to `'standard'` and `content_prohibited` to `true`.** Defaulting to `zero_retention` would fabricate a contract term. That combination satisfies the CHECK without deactivating a single existing row, and it is truthful: AgentCore has no content classification today, so the flag constrains nothing it does, while binding the instant Helix routes a content-classed prompt at the same endpoint.

### 5.2 Claude Opus 4.7, end to end

A Super Admin opens **Catalogue → Models → Add**. `anthropic` is already `cleared` in `cp.provider_catalogue`, so this is the lightweight SKU path. She enters display name "Claude Opus 4.7", `model_id` `claude-opus-4-7`, `model_family` `claude-opus`, kind `generation`, selects regions (multi-select), pastes the API key, sets `data_retention_class` and attaches the contract evidence — all on the same form.

One `POST /platform/v1/orgs/{org}/model-groups` creates the group, N endpoints, and **one** approval request bound to the digest of the whole payload. The Workspace Admin approves once.

- **AgentCore** sees it immediately. `_fetch_models_for_provider` now calls `GET /model-groups?kind=generation&lifecycle_state=active&product_view=agentcore`, and the canvas dropdown emits `"Claude Opus 4.7 | claude-opus-4-7 | <group-uuid>"`. A creator drops the Registry Model node, picks it, saves. `build_model` parses `parts[2]` → group id → `:resolve?group_id=…&region=<home>` → the physical endpoint. **No AgentCore-side onboarding at all.**
- **Helix** sees the same group. A Context Engineer binds it to the `answer.synthesis` task slot in Dev. The judge-independence trigger fires against `model_family`. Promotion to Test freezes the mapping with the candidate.

Later pinning to `claude-opus-4-7-20260115` is an `UPDATE` of `provider_snapshot_id` + `snapshot_pinned=true` **on the endpoint**. The group id — and therefore every saved AgentCore flow — is untouched. Adding `eu-west` later is `POST /model-groups/{id}/endpoints`, one approval, no new group.

**Is a second governance act unavoidable? Yes — exactly one, and it is honest to say so.** Making the endpoint eligible to receive *content-classed* prompts requires asserting that the provider contract carries zero-retention and no-training terms. That is a **contract fact, not a technical fact**: it cannot be derived from anything in either system and it carries legal consequence. It is designed as small as it can be — a selector plus an evidence upload on the *same* creation form, approved by the *same* approver in the *same* approval request, recorded as a distinct `approval_decisions` row with its own reason code. **The user experiences one screen and one click. The ledger records two decisions, because two different things were decided.** If the org has not completed provider-level retention attestation, the model still onboards, still works in both products, and simply carries `content_prohibited=true` until the attestation lands. Nothing blocks.

**Two further acts must be disclosed, because they are AgentCore's own and the design does not remove them.** AgentCore's UAT→PROD promotion is a separate approval-gated action that also sets `is_active=False` while pending; and `visibility_scope` raised to `organization` triggers super-admin approval. The creation form offers "request UAT and PROD together", emitting both as decisions inside one approval request — same click, two ledgered decisions — and defaults visibility to the creating user's workspace so the common case needs no extra thought. **Honest count for the client: one act, three or four recorded decisions.** Say that; the alternative is a demo that works and a governed Lake that will not activate.

Finally, one AgentCore-side blocker that would otherwise silently defeat the whole story: `components/models/registry_model.py:24-34` hardcodes `PROVIDER_LABEL_TO_KEY` as a seven-entry Python literal used directly as the canvas Provider dropdown. Anthropic happens to be in it, so the client's example survives — but a model onboarded under `bedrock` or `mistral` would be invisible on the canvas regardless of the catalogue. That literal must become a cached read of `GET /provider-catalogue`, with the current seven as the offline fallback.

### 5.3 MCP — stdio survives; the uniqueness change has a hard ordering precondition

The unified model supports stdio: `transport ∈ {sse, streamable_http, stdio}`, `url` NULLABLE, `command`/`args` retained, with `CHECK ((transport = 'stdio') = (command IS NOT NULL))` and `CHECK ((transport <> 'stdio') = (url IS NOT NULL))`, and `UNIQUE (org_id, url) WHERE url IS NOT NULL` as a partial index. Helix's `url NOT NULL` is what changes — Helix has no code yet; AgentCore spawns stdio processes in production. `execution_target ∈ {platform_worker, gateway_agent}` is added because spawning a local process is a materially different blast radius from an outbound HTTPS call, which lets Helix policy-refuse stdio per org without amputating it from the schema.

**Per-org uniqueness has a mandatory ordering.** `alembic/versions/v6w7x8y9z0a1_create_mcp_registry_table.py:42` creates `ix_mcp_registry_server_name` **globally unique**, and `mcp_registry/model.py:23` declares `unique=True`. `components/mcp/mcp_node.py:131-139` resolves a server by **name** through a first-match linear scan over `fetch_mcp_servers_async(active_only=False)`, and `services/mcp_service_client.py:59-79` passes **no org parameter**. That is safe today only because the name is globally unique.

1. **Org-scope resolution first** — the mcp-service list endpoint, `fetch_mcp_servers_async`, `_resolve_server_id`, and `_ensure_mcp_name_available`. Prefer resolving by stored id where the flow has one; name resolution becomes a logged deprecated fallback. `active_only=False` also means the scan matches servers that are pending approval or disabled, so the same change adds a required lifecycle filter.
2. `CREATE UNIQUE INDEX (org_id, server_name)`.
3. Drop the global index — model change and migration in the same commit, or `command.check()` sees the diff and halts production startup.

Reverse steps 1 and 2 and you ship a cross-tenant MCP tool binding: org B registers `github`, org A's flow binds to it.

**`manifest_hash`** is `sha256` over a canonical serialisation of the normalised tool set — tools sorted by name, each rendered `{name, classification, schema}` with sorted keys, **`description` excluded**, so a prose edit does not trigger re-approval but a schema or classification change does. Demotion is **tool-level, not server-level**, gated by `cp.org_policy.mcp_manifest_pinning ∈ {off, warn, enforce}`, default `off` for pre-existing AgentCore orgs. Full-server demotion would stop every running agent on the first tool-list refresh — precisely the regression class this programme forbids. **One floor overrides policy in all three modes**: a tool whose classification escalates `read → write` is disabled immediately. A read-only tool silently gaining write capability is the exact supply-chain attack manifest pinning exists to catch; it is not a per-org preference.

### 5.4 Connectors and guardrails — the rulings

**Connectors: partially shared, at one level of three. Do not sell whole-page reuse.** Helix splits the concept into `connector_definitions` (global driver shelf) → `connector_installs` (per-org adoption) → `connections` (per-org instance). AgentCore has **only the third level**. `public.connector_catalogue` ≡ `helix.connections`: merge. The other two are net-new. Context Pulse is not shared at all.

One hard conflict must be designed around rather than papered over. Doc 04 §1: *"Context Connect is read-only by design. Write-back and reverse-ETL are explicit non-goals."* `DatabaseConnectorComponent` itself issues only hardcoded `information_schema` SELECTs — but `provide_connection` hands a full credential downstream, so any node can do anything. Add `permitted_operations text[] NOT NULL DEFAULT '{select}'` alongside `read_only_verified`; Helix refuses to bind any connection whose permitted operations exceed `{select}`. The guarantee then holds by construction rather than by promise.

**Guardrails: the safety-rail catalogue is shared; the Anti-Pattern Shield is not, and never will be.** `helix.shield_rulesets.lake_id` is `NOT NULL` and its rules compile from `Anti-Pattern` **concepts** in the ontology. AgentCore has no lakes, no ontology, no concepts. Doc 17 itself calls the Shield "a named stub" today. There is no reuse here and the client must not be told there is.

Both catalogues carry a live gap worth stating: **`connector_catalogue` and `guardrail_catalogue` have no approval columns at all today** — no `approval_status`, no `requested_by`, no `reviewed_by`. Any user who can see the page can create a production database connection. Attaching them to the shared approval engine is therefore a **new control**, not a migration, and it ships with `cp.org_policy.autoapprove_legacy_catalogue_scopes = true` for pre-existing orgs so no existing workflow blocks on day one.

---

## 6 · The migration

This is the section engineers will live in. Every step names its flag, its test and its rollback. **The governing rule for the entire programme: every AgentCore schema change ships the SQLModel change and the Alembic migration in the same commit.** `command.check()` raises on any diff and `service.py:305` converts that to `RuntimeError`, halting production startup. It bites in both directions — a migration without a model change halts startup exactly as hard as a model change without a migration.

### 6.1 Phase 0 — repair the ground

Nothing here mentions Helix. Every item is a defect AgentCore has today and would need fixed anyway. **Ship it first, in production, and let it soak.** The adversarial review found that without three of these items, every later migration in this programme is one restart away from being silently skipped or from halting production.

**0.1 — The boot sequence. This is the most important item in the document.** `initialize_database` (`services/database/utils.py`) calls, in order: `create_db_and_tables()` → `check_schema_health()` → `run_migrations()`. `_create_db_and_tables` calls `table.create(connection, checkfirst=True)` for **every** table in `SQLModel.metadata`, returning early only when nothing is missing — i.e. it fires on the first boot of every release that adds a table. The migration that was supposed to create that table then hits `DuplicateTable`, and **both** `init_alembic` and `_run_migrations` respond by calling `command.stamp(alembic_cfg, "heads")`. Every intervening revision is marked applied without executing.

This programme ships roughly twenty revisions carrying **data backfills**, and it introduces at least six new AgentCore-side tables — the shadow-mismatch counter plus five `cp_*` projection caches — which is exactly the trigger condition.

Therefore, before anything else:

- One flag, `AGENTCORE_MANAGE_SCHEMA_ON_BOOT` (default `true` = today's behaviour), gating **both** `create_db_and_tables()` and `run_migrations()`. Set `false` in the deployment; run migrations from an init container.
- **Delete both `stamp("heads")` fallbacks** — the `DuplicateTable` branch in `init_alembic` and the bare `except Exception` in `_run_migrations`. Replace with a hard failure. Both convert a schema error into silent data loss.
- **No migration in this programme may carry a data backfill.** Backfills run as separate idempotent one-shot Jobs keyed on a watermark table.
- *Test:* boot against a database one revision behind, with a new table present in metadata, and assert `alembic_version` advanced **and** a sentinel row written by the migration's data step exists.

**0.2 — `include_object` in `alembic/env.py`. Under the single-database ruling this is promoted to the very front of Phase 0 and it is the single most important change in the programme after 0.1.** Verified: `env.py` sets no `include_object` and no `include_schemas`, so autogenerate is symmetric — it emits `remove_table` for any database table absent from metadata, `command.check()` (called at `services/database/service.py:284, 301, 360`) raises, and `_run_migrations` converts it to `RuntimeError("There's a mismatch between the models and the database.")` at `:305`, halting production startup. This is not inference — `alembic/versions/d4e5f6a7b8c9_drop_user_project_membership_table.py` exists solely to `DROP TABLE IF EXISTS user_project_membership CASCADE`, written for exactly this reason, and a scan of all 188 revisions finds no other unmodelled table. The invariant is currently exact and currently enforced.

**What changed: the filter now has two jobs, and the second one is existential.** It still enables Phase 6's rename-before-drop rollback, which without it takes production down on the next pod restart. But under one database it is also **the only thing that stops AgentCore refusing to boot the moment a `helix_` or `platform_` table exists** — `command.check` would see ~115 tables absent from `SQLModel.metadata`, report them as diffs, and halt startup. The same absence means `alembic revision --autogenerate` writes `op.drop_table(...)` for every foreign table.

AgentCore's filter is a **deny-list** on the two known prefixes, plus the two foreign version tables. Deny-list polarity is correct here precisely because AgentCore's table set is open and unprefixed: every future AgentCore table is included automatically, with no filter edit ever.

```python
# agentcore/alembic/env.py
_FOREIGN_PREFIXES = ("helix_", "platform_")
_FOREIGN_VERSION_TABLES = {"alembic_version_platform", "alembic_version_helix"}

def agentcore_include_object(obj, name, type_, reflected, compare_to):
    # Tables, and anything hanging off a table, belonging to another product.
    target = name if type_ == "table" else getattr(getattr(obj, "table", None), "name", "")
    if target in _FOREIGN_VERSION_TABLES:
        return False
    if target.startswith(_FOREIGN_PREFIXES):
        return False
    return name not in LEGACY_RETAINED_OBJECTS or type_ != "table"
```

It must be passed in **both** `run_migrations_offline()` and `_do_run_migrations()` — the file configures each separately, at roughly lines 62 and 87, and a filter installed in only one of them is a filter that works until somebody runs offline mode. The checked-in `LEGACY_RETAINED_OBJECTS` set is folded in as above and stays covered by the same CI drift gate.

**Ship this change on its own, before anything else, and soak it in production.** It is a pure no-op while no foreign table exists — nothing in the database starts with either prefix today — so it carries no behavioural risk at all, and nothing else in the single-database programme may start until it has soaked. It is the lowest-risk, highest-value change available.

**And state the pairing every time, because a reader who implements this and believes they are covered is wrong: `include_object` does not cover `create_all`.** `services/database/utils.py:23-25` calls `create_db_and_tables_with_retry()` **before** migrations run, and `service.py:418` `_create_db_and_tables` issues `SQLModel.metadata.create_all`. `include_object` is an Alembic hook and has no effect there. The only defence on that path is condition 3 — separate `MetaData()` in the other two products, so their tables are never in the registry AgentCore sweeps. Conditions 2 and 3 are complementary and are always described together.

**0.3 — `_check_schema_health` hardcodes `models.ModelRegistry`.** `service.py:198-229` contains a three-entry `model_mapping` naming `models.Agent`, `models.User` and `models.ModelRegistry`, invoked at `utils.py:33-38` where any exception becomes `RuntimeError` **before** migrations run. Deleting the `ModelRegistry` SQLModel class in the catalogue contract step would stop production booting. Replace the hardcoded map with an iteration over `SQLModel.metadata.sorted_tables` so it cannot go stale — and note in passing that its return value is discarded by `check_schema_health`, so it only ever fails by raising, which is itself worth fixing.

**0.4 — `hard_delete.py`: three runtime metadata scans, not one.** `_delete_org_scoped_rows` builds its target list from a runtime scan of `SQLModel.metadata.sorted_tables` for an `org_id` column. `public."user"` has no `org_id` today, so it is not in that list. **Phase 3 adds `user.org_id`.** The instant that column exists, `hard_delete_organization` begins issuing `DELETE FROM "user" WHERE org_id = :org` — unconditionally, bypassing the `delete_member_users` flag and the `skip_user_ids` set, and deleting the acting operator's own row. And `hard_delete_user` runs a **third** scan, walking every table for FK columns onto `user.id` and deleting non-nullable ones.

Replace all three with checked-in explicit lists plus a CI test that recomputes each scan and fails when a table appears that is not in the list or an explicit `EXCLUDED` set. **This is a hard prerequisite for `user.org_id`. No exceptions, no flags.** It is also load-bearing for a second reason: `organization.owner_user_id` and `created_by` are both NOT NULL FKs to `user.id`, so any reserved org row would be destroyed by deleting whichever user owns it.

**0.5 — Security prerequisites.**
- `api/cache.py`: six routes (`grep -c "@router\." api/cache.py` → 6), **zero `Depends` on any of them** (`grep -c "Depends"` → 0), and `DELETE /cache/clear/all` resolves to `flushdb()` on the same Redis that holds sessions, the RBAC permission cache, token-revocation watermarks and the identity blocklist. Add an auth dependency, and replace `flushdb()` with `SCAN`+`DEL` over an explicit prefix allowlist that **excludes `auth:*` unconditionally, for every caller including root**. Until this lands, no Redis may be shared.
- `PATCH /api/users/{id}`: the assignable-role gate and the `is_superuser` recompute both sit inside `if update_password:`. A PATCH that changes `role` without sending a password skips both — a privilege-escalation path and the mechanical source of the `role`↔`is_superuser` divergence. **Until this is fixed, the binding backfill will faithfully replicate escalated roles.**
- `clear_permission_cache` deletes `f"role:{role.lower()}"` while the real key is `f"role:{PERMISSION_VERSION}:{role}"`, and iterates a hardcoded `["admin","manager","developer","viewer"]`, three of which are not roles in this product. It clears nothing. Fix it, and add a programme rule: **every migration touching `role`, `permission` or `role_permission` bumps `PERMISSION_VERSION` in the same commit**, CI-enforced.
- Delete the duplicate `department_name` declaration on `User` and the dead `require_permission` helper in `utils.py`.

**0.6 — The regression harness. Three artefacts that gate every later phase.**

- **G1 · Per-subject authorisation matrix.** For **every row in `public."user"`** on a production restore, the full resolved permission set under legacy and under the control plane, compared exactly. Not seven roles — N users. A role×permission matrix cannot detect a subject whose bindings differ from their scalar role, a subject holding different roles at different scopes, or scope flattening; it would read zero mismatches while every one of those shipped. Note also that non-root resolution reads the **database** via `_get_permissions_for_role_db`, not the `ROLE_PERMISSIONS` constant — so the snapshot must come from a production restore, or it proves nothing.
- **G2 · Endpoint reachability and response-body diff.** For sampled real subjects (weighted to include every subject whose scalar role disagrees with their membership `role_id`), every route in `api/router.py`, recording the status-code class **and the returned id set for every collection endpoint**. Status-code parity alone is not acceptable: a handler returning `200 []` because its permission list collapsed passes a status assertion perfectly.
- **G3 · Response-shape snapshots.** Recorded request/response pairs for all branches of `POST /api/v1/users/` — including the create-or-**reactivate** org branch with its owner reassignment, and the three reuse branches — plus `GET /api/v1/users/`, `/whoami`, `/export-csv`, `/departments`, `/organizations`, and `GET /api/registry`.

**0.7 — CI drift gates.** Empty DB → `alembic upgrade head` → `alembic check` clean. Production restore → same. `alembic heads` returns exactly one revision (verified today: 188 revisions, 1 head, 4 bases, 39 merge revisions, 0 dangling parents, by AST parse).

### 6.2 Phase 1 — the control plane exists and owns nothing

> **Superseded opening.** This phase previously began *"Stand up the `platform` database, the `cp` schema…"*. There is no `platform` database and no `cp` schema. Phase 1 now creates the `platform_`-prefixed tables inside the existing `agentcore` database, and it may not start until §6.2a's conditions are in place and its CI tests are green.

Create the ~54 `platform_` tables, the four platform roles, `FORCE RLS` with the fail-closed `platform_current_org()` accessor, the Alembic lineage, and the `pcp-client` wheel. **Nothing in AgentCore changes — and the proof that nothing changed is that AgentCore restarts and boots.** That restart is the first live evidence that condition 2 holds, and it is a mandatory step of this phase rather than an afterthought. Revert is `DROP TABLE platform_*`; AgentCore is unaffected in either direction, which is the point.

Three CI gates ship with it: every tenant-classified table has a `tenant_isolation` policy and `relforcerowsecurity = true`; no application role has `rolbypassrls` or `rolsuper`; and a two-org fixture in one connection pool leaks zero rows across every tenant table.

`cp.persons` is **not** exempt from RLS, contrary to an earlier draft. `primary_idp_subject` is an Entra object id — a directly identifying corporate identifier — and an unrestricted read enumerates every human across every tenant of both products. Its policy is membership-derived: a tenant sees only humans who hold an identity in that tenant. Cross-org resolution goes through the platform-operator path, which iterates orgs explicitly and ledgers each read.

**Bootstrap is a first-class ceremony**, not an AgentCore env var. `platformctl bootstrap --org-name --home-region --residency-family --operator-email` runs once as a Job against an empty database, creates the org, one `break_glass` operator row with mandatory expiry and a one-time credential, and one binding with `source='bootstrap'` explicitly exempted from the parent-scope trigger and ledgered. It refuses to run if any org exists. `PLATFORM_ROOT_EMAIL` is honoured **only** as a migration-time seed in S1/S3 upgrades, distinct from this.

`cp.role_bindings` ships with all four of Helix's structural triggers, not just its columns: no-self-elevation (`granted_by` must hold the grant capability at a strict ancestor scope), last-admin protection, the append-only history trigger, and revocation-enqueues-session-invalidation — plus the partial unique index enforcing one live binding per `(org, subject, role, scope)`. The triggers are what make the model trustworthy; a table with the same columns and none of the enforcement is not the product.

**`ltree`.** `CREATE EXTENSION IF NOT EXISTS ltree` — now in the `agentcore` database, not a separate one, which changes the change-advisory conversation materially and not in our favour. See §9.4: six extensions are now inside AgentCore's blast radius. If PwC's DBA policy refuses `ltree`, `scope_path` degrades to `text` with `text_pattern_ops` and prefix `LIKE`. The client API is identical; only index characteristics differ. Probe the target server before Phase 2. The genuine simplification is that extensions are per-database, so `pgcrypto`, `citext`, `ltree`, `vector`, `btree_gin` and `pg_trgm` are installed **once**, not twice.

---

### 6.2a The four conditions — what makes one database safe

All four are mandatory. All four are CI-tested. **Any one of them missing is a production incident, not a code-review comment.** They land before the things they guard exist, because a test written after the thing it guards is a test written to pass.

**Condition 1 — separate version tables.**

| Lineage | Version table | Set where |
|---|---|---|
| AgentCore | `alembic_version` | Alembic default — **no change, and that is the point** |
| Platform | `alembic_version_platform` | `context.configure(version_table=…)` in `platform/alembic/env.py` |
| Helix | `alembic_version_helix` | `context.configure(version_table=…)` in `helix/alembic/env.py` |

Two verified AgentCore behaviours make this non-negotiable. `services/database/service.py` (the stale-revision cleanup block, ~lines 326–350) opens a raw synchronous connection, reads every row of `alembic_version`, and **`DELETE`s any `version_num` not present in AgentCore's own `ScriptDirectory`**, committing immediately, on every boot. And `services/database/utils.py:53` executes **`DROP TABLE alembic_version`** outright as an error-recovery path when the exception text contains `overlaps with other requested revisions` or `Can't locate revision identified by`. Both statements name `alembic_version` as a literal. With separate version tables both remain correct and **AgentCore needs no code change for this condition at all**. Set `version_table_schema="public"` explicitly in all three, so a future `search_path` change cannot silently relocate a version table.

```python
# platform/alembic/env.py — inside the configure call
context.configure(
    connection=connection,
    target_metadata=platform_metadata,
    version_table="alembic_version_platform",
    version_table_schema="public",
    include_object=platform_include_object,
    include_schemas=False,
    compare_type=True,
)
```

Helix is identical with `alembic_version_helix`, `helix_metadata` and `helix_include_object`.

**Condition 2 — `include_object` in all three `env.py` files.** AgentCore's is the deny-list of §6.1 item 0.2. Helix and platform use **allow-lists** on their own prefix only, which is the correct polarity for them because their table sets are closed and prefixed by construction:

```python
# helix/alembic/env.py
def helix_include_object(obj, name, type_, reflected, compare_to):
    target = name if type_ == "table" else getattr(getattr(obj, "table", None), "name", "")
    return target.startswith("helix_")
```

`platform_include_object` is the same with `platform_`. Condition 2 does not cover `create_all`; only condition 3 does. Always state them together.

**Condition 3 — separate processes with separate `MetaData()`.** Helix and platform must never touch `sqlmodel.SQLModel.metadata`. It is a process-global registry and `_create_db_and_tables` iterates all of it.

```python
# helix/db/base.py
from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

helix_metadata = MetaData(naming_convention={
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
})

class HelixBase(DeclarativeBase):
    metadata = helix_metadata
```

Platform declares `platform_metadata` and `PlatformBase` identically. **`sqlmodel` is forbidden as a dependency of both packages** — absent from `pyproject.toml`, not merely unimported. Separate processes are already the shape of the plan: AgentCore 7860, platform 8007, Helix 8100–8104, distinct containers, distinct database logins.

**Condition 4 — per-product `GRANT`/`REVOKE`.** Each product's application roles hold rights only on their own tables. The Helix schema pack already has the right shape; what changes is that the bare role names `app_rw` / `app_secrets` / `app_ro` are ambiguous in a shared database and become `helix_app_rw`, `helix_app_secrets`, `helix_app_ro`, against `platform_owner` / `platform_app_rw` / `platform_secrets` / `platform_app_ro` and `agentcore_app`.

```sql
REVOKE CREATE ON SCHEMA public FROM PUBLIC;   -- mandatory, and easily forgotten
                                              -- on clusters upgraded in place from pre-15
REVOKE ALL ON ALL TABLES IN SCHEMA public
  FROM helix_app_rw, helix_app_ro, helix_app_secrets,
       platform_app_rw, platform_app_ro, platform_secrets,
       agentcore_app;

CREATE OR REPLACE FUNCTION platform_reconcile_grants() RETURNS void
LANGUAGE plpgsql AS $$
DECLARE t text;
BEGIN
  FOR t IN SELECT tablename FROM pg_tables
           WHERE schemaname='public' AND tablename LIKE 'platform\_%'
  LOOP
    EXECUTE format('GRANT SELECT, INSERT, UPDATE, DELETE ON public.%I TO platform_app_rw', t);
    EXECUTE format('GRANT SELECT ON public.%I TO platform_app_ro', t);
  END LOOP;
END $$;
```

`helix_reconcile_grants()` is the same over `helix\_%`. `agentcore_reconcile_grants()` iterates the **checked-in AgentCore table list** — the same list that replaces `hard_delete.py`'s runtime metadata scan (§6.1 item 0.4) — and explicitly **not** `pg_tables`, because "everything unprefixed" would sweep in anything an operator left behind. **Each lineage's final migration step calls its own reconciler: grants are part of the migration, not a runbook step.** Add `ALTER DEFAULT PRIVILEGES FOR ROLE helix_owner IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO helix_app_rw;` — default privileges are per-grantor and `helix_owner` only ever creates `helix_` tables, so it is exact. It does not apply retroactively, which is why the reconciler exists as well.

**Say what the reconciler is and is not.** It converts *"somebody must remember to write the GRANT"* into *"the migration writes it, and CI fails if it did not"*. That is an honest improvement on discipline. **It does not stop a privileged account reading across the boundary,** and it does not make the boundary structural. §9.4 and §9.5 carry that.

**A third grant category the four conditions did not originally cover.** Direct L2 reads (§9.1) require an explicit, checked-in allow-list of `platform_` tables readable by product roles — `SELECT` only, never `INSERT`/`UPDATE`/`DELETE`, with CI asserting the granted set equals the checked-in list exactly, and the RLS policies on those tables admitting the product roles under the same `org_id = platform_current_org()` predicate (otherwise a direct read returns zero rows and looks like missing data). Whether that is one shared list or a per-product list is a real choice; **per-product is tighter and is the recommendation**, and it is listed under Decisions.

**The nine CI tests, all landed before the things they guard exist.**

| Test | Asserts |
|---|---|
| `test_version_tables_are_distinct` | three distinct `version_table` values, AgentCore's is the default, and exactly three `alembic_version%` tables after all three lineages run to head |
| `test_agentcore_boots_with_foreign_tables` | with `helix_probe`, `platform_probe` and `alembic_version_helix` present, `command.check(cfg)` does **not** raise |
| `test_autogenerate_emits_no_foreign_drop` | no generated script in any lineage contains `drop_table` naming a table outside its namespace |
| `test_metadata_registries_are_disjoint` | the three `set(metadata.tables)` are pairwise disjoint and each lies wholly inside its own namespace |
| `test_no_sqlmodel_in_helix_or_platform` | `sqlmodel` absent from both dependency trees; zero `from sqlmodel` / `SQLModel.metadata` matches |
| `test_grants_are_namespace_exclusive` | every row of `information_schema.role_table_grants` for each application role names a table inside that role's namespace, plus the checked-in read allow-list, and nothing else |
| `test_no_role_is_privileged` | zero rows from `SELECT rolname FROM pg_roles WHERE (rolsuper OR rolbypassrls OR rolcreaterole) AND rolname IN (…)` |
| `test_force_rls_on_every_tenant_table` | every `helix_`/`platform_` table carrying `org_id` shows `relrowsecurity AND relforcerowsecurity` and has a `tenant_isolation` policy |
| `test_no_foreign_data_wrapper` | zero rows in `pg_foreign_server` and `pg_foreign_table` |

That last one carries forward the `postgres_fdw` prohibition from `03_Data_Architecture_and_Migration.md` §7.4 unchanged. **The single-database decision removes the reason anyone would want `postgres_fdw` and does not soften the ban.**

`test_autogenerate_emits_no_foreign_drop` deserves its own sentence. AgentCore's filter failing is **loud** — `RuntimeError` at boot, on the next restart, impossible to miss. Helix's or platform's filter failing is **quiet**: a generated script containing `drop_table` for foreign tables, which reaches production only if a human does not read it. That test exists specifically for the quiet failure.

**The Alembic layout, all three lineages, one database.**

| | AgentCore | Platform | Helix |
|---|---|---|---|
| Script location | `src/backend/base/agentcore/alembic` | `platform/alembic` | `helix/alembic` |
| Version table | `alembic_version` | `alembic_version_platform` | `alembic_version_helix` |
| `version_table_schema` | `public` | `public` | `public` |
| `target_metadata` | `sqlmodel.SQLModel.metadata` | `platform_metadata` | `helix_metadata` |
| `include_object` | deny `helix_`, `platform_`, foreign version tables | allow `platform_` only | allow `helix_` only |
| Advisory lock id | **`112233`** (existing, `env.py:95`, verified — do not change) | **`770311`** | **`880412`** (proposed, unverified) |
| `lock_timeout` | `60s` (existing, `env.py:94`, verified) | `60s` | `60s` |
| Migration role | `agentcore_app` (§9.5) | `platform_owner` | `helix_owner` |

Concurrent migrations across the three lineages are otherwise safe: they touch disjoint table sets, so no `ACCESS EXCLUSIVE` lock collides, and although all three touch `pg_class`, `CREATE TABLE` takes only a `RowExclusiveLock` on the catalogue, which does not serialise. The one genuine ordering constraint is the catalogue phase, where Helix's foreign keys require `platform_` parents to exist — enforced by gate ordering, not by locks.

### 6.3 Phase 2 — import, with AgentCore still authoritative

A **one-way import that runs to completion** — not a steady state. Every backfill runs `--dry-run` first against a production restore, emitting a diff report and an exception count, and is scheduled only once those numbers are known.

Order, and the rules that make it lossless:

1. `cp.orgs` ← `public.organization`, **id preserved**. `home_region`/`residency_family` have no AgentCore source: set from a deployment default plus `needs_admin_confirmation = true`. Do not invent a region.
2. `cp.domains` / `cp.workspaces` ← `public.department`, **id preserved**. Zero children → workspace; has children → domain with children as workspaces; `scope_path` chained by `parent_dept_id`.
3. `cp.persons` ← one per distinct `entra_object_id`, else per distinct `lower(email)`, else per user row.
4. `cp.org_identities` ← `public."user"`, **id preserved** so `org_identities.id == public."user".id`. This is the single most important invariant: ~66 FK columns are untouched and every existing JWT `sub` still resolves.
5. `cp.roles` seeded from the published registry, keyed `UNIQUE (product, key)` — **not** globally unique. Helix's `roles.key` is globally UNIQUE with a closed eleven-value CHECK, and five of AgentCore's seven roles are absent from it; a `product` column on a globally-unique key does not disambiguate, it just labels the single row. Overlapping keys mean different things: an AgentCore `super_admin` must not silently acquire Helix governance authority.
6. `cp.action_catalogue` ← every `permission.key`, **namespaced** `agentcore.<key>`. `cp.action_aliases` ← the `PERMISSION_ALIASES` entries (assert the count in the migration so a future edit fails loudly). The root union becomes `WHERE product = 'agentcore'` — today's behaviour preserved exactly, and made safe against Helix keys, because `get_permissions_for_role("root")` selects **every row** of the permission table and would otherwise grant `lake.compile` to every AgentCore root.
7. `cp.role_actions` ← the `role_permission` join, read from the production database.
8. `cp.role_bindings` ← **both** membership tables **and** the scalar `user.role`. Non-`{accepted, active}` rows migrate as **revoked** bindings so history survives. **Divergence rule:** where the scalar disagrees with the membership role, create the live binding from the **scalar**, because the scalar is what `PermissionChecker` actually enforced; taking the membership would silently change effective access — a regression. Write a `cp.identity_reconciliation_exception` row carrying both values.

**Three gating measurements, each of which decides whether a step is a footnote or a project:** users with more than one active org membership (`whoami` collapses to `.first()`, so multi-org is structurally unrepresentable in the current API, but rows may exist); users whose scalar role disagrees with their membership `role_id`; and **users with zero active org memberships**. That third one was missing from earlier designs and matters: `POST /api/azure/sso` self-provisions a bare `User` with **no memberships at all** and `NEW_USER_IS_ACTIVE` defaulting to `True`, so any Entra principal who has ever hit the SSO endpoint has such a row. They are unrepresentable in a tenant-scoped `org_identities` and would lose their live token at the Phase 4 cutover. They are assigned to a reserved per-tenant `__unaffiliated__` org with zero capabilities, and `POST /api/azure/sso`'s self-provisioning becomes a per-org `jit_provisioning` policy, defaulting `true` for migrated orgs.

**Shadow authorisation.** `AUTHZ_SOURCE ∈ {legacy, shadow, control_plane}`, default `legacy`. In `shadow` the resolver computes both, **serves legacy**, and records every mismatch. Advance only at zero mismatches for a sustained window with G2 proving every role and route was exercised.

**The switch point is `get_permissions_for_role`, not `PermissionChecker`.** This is a correction the adversarial review forced and it is the largest scope change in the migration. `get_permissions_for_role` is called from **48 sites across 19 files** — sixteen of them API handlers doing body-level filtering (`control_panel.py`, `connector_catalogue.py`, `guardrails_catalogue.py`, `files_user.py`, `help_support.py`, `login.py`, `human_in_loop.py`, `mcp_registry.py`, `model_registry.py`, `projects.py`, `packages.py`, `releases.py`, `vector_db_catalogue.py`, `timeout_settings.py`, `users.py`, `roles.py`), not route guards. Putting the flag inside `PermissionChecker` would migrate the guard layer and leave sixteen handlers reading dropped tables at Phase 6. The flag lives inside `get_permissions_for_role` itself, so there is exactly one switch point.

**And `PermissionChecker`'s signature must change.** It takes no scope; Helix's bindings are scoped. Preserving the signature exactly forces a union across all of a subject's bindings — which means a person who is `workspace_admin` on workspace A and `creator` on workspace B holds `view_admin_page` globally, a straightforward privilege widening introduced by the migration. The resolution: `PermissionChecker(perms, all_required=True, scope: ScopeResolver | None = None)`, where `scope=None` resolves at **org scope only** — provably a subset of today's flat behaviour for single-workspace users, and the safe default. Routes migrate to explicit scopes in tranches, each gated by G2.

### 6.4 Phase 3 — flip the writer

**3a — First-class creation.** `POST /orgs`, `/domains`, `/workspaces`, `/identities`, `/bindings`. Each writes its rows and an outbox row in one transaction.

**3b — Projection columns**, additive, nullable, server-defaulted, model+migration in one commit: `organization.platform_org_id`, `source`; `department.platform_scope_id`, `scope_type`, `scope_path`; `user.org_id`, `platform_person_id` — **only after 0.4 has shipped**.

**3c — `POST /api/v1/users/` becomes a facade, and the read-back stays synchronous.** Today the handler creates the org and department and reads them back inside one transaction; `_resolve_user_organization_name` runs at the end and feeds the notification email. Under a purely asynchronous projection that read returns NULL — a silent behaviour change. So the control-plane call returns the full payload **synchronously** and the facade writes the projection rows itself inside AgentCore's existing transaction, stamped with an `outbox_seq` watermark; the async consumer becomes an idempotent repair keyed on `(entity, seq)`, not the primary path.

Three properties of the existing handler the facade must reproduce and earlier designs missed: lookup is by **normalised name** against a **globally unique** `organization.name`; a suspended org is silently **reactivated** rather than rejected; and `owner_user_id` is **reassigned to the newly created user**. Departments additionally carry `uq_department_org_name`. All four go into the G3 recorded-pair set.

**Ordering constraint:** `department.admin_user_id` is `NOT NULL`, and `_resolve_department_admin_user_id` raises `400 "No department admin configured"` when it is absent. So **`DEPT_ADMIN_FROM_BINDINGS` and the NULLABLE migration must ship *before* `POST /workspaces` is enabled**, and the approver resolution must be repointed at live bindings in the same release — resolving to `workspace_admin` bindings at that scope, falling back to the nearest ancestor, then to org `super_admin`. Otherwise the first workspace created without an admin wedges the outbox consumer on a poison message and has no approval path at all.

**3d — Langfuse decouples, at all four call sites.** `_ensure_langfuse_org_admin_binding` is called from `add_user` **and twice from `update_user`**; `LangfuseProvisioningError` handlers raise 500 and roll back on both paths. Decoupling only the create path leaves two consistency models for one side effect, which is worse than either alone. All four move to the already-existing `observability_provision_job` queue, driven by `org.created` / `workspace.created`. This also fixes a live availability defect: today a third-party outage blocks tenant onboarding. With `OBS_PROVISIONING_ENABLED` at its default `"false"` the change is a no-op — **but the production value is unknown and must be read from the deployment, not guessed.**

**3e — `user.role` becomes derived.** All four write sites removed; the projection sets it from the highest-priority live binding using the existing `_role_priority` ordering, so the ~10 read sites and the frontend are unchanged. `AUTHZ_SOURCE=control_plane`. The `view_assets_files_tab → view_files_tab` shim is preserved as an alias row. The five `print()` statements in `decorators.py` leaking usernames, roles and full permission lists to stdout are replaced with structured logging in the same change.

**3f — `is_superuser`** becomes projection-maintained; its two readers become `agentcore.platform_admin` and `agentcore.reset_other_user_password`, granted to `super_admin` and `workspace_admin` — matching today's effective behaviour exactly.

**3g — The six denormalised columns.** Create `public.v_user_directory`; repoint the behavioural read sites (`registry.py`, `projects.py`, `knowledge_bases.py`, `control_panel.py`, `user_email.py` — the first two already derive from a `dept_id → name` map). Keep the physical columns projection-maintained with a nightly **full-table checksum** — not an `updated_at` window, because a repository-wide grep for `onupdate` returns zero and no column self-maintains it. Note one honest side effect: `RegistryRead.organization_name` is populated by `getattr(user, "organization_name", None)` against the `User` **table** class, which has no such column, so the field is **always `null` in production today**. The moment a projection makes it resolvable it starts returning a value. That is probably a desirable fix, but it is a behaviour change on a published API and ships announced, on its own.

### 6.5 Phase 4 — tokens and sessions

The control plane becomes the sole issuer: RS256, JWKS, `aud='agentcore'`, `sub = org_identities.id = public."user".id`. Cookie names `access_token_ag` / `refresh_token_ag` are preserved, so nginx and the SPA need no change.

**The order is not negotiable.** `jwt.decode` at `services/auth/utils.py:177` passes no `audience=` and no `verify_aud: False`. Per RFC 7519 §4.1.3, python-jose rejects a token carrying an unrecognised `aud`, and the surrounding `except JWTError` turns that into a blanket 401 on **every request**.

1. Ship the dual verifier — RS256/JWKS with `audience="agentcore"` first, HS256 fallback behind `LEGACY_HS256_ACCEPT` — **while still minting HS256 without `aud`.** A pure no-op release.
2. *Then* switch minting to the control plane.

Reversing this 401s the entire product.

**Write the verifier as decode-plus-shared-post-checks.** The current `get_current_user_by_jwt` does more than decode: it checks the revocation watermark, loads the user and 401s if inactive, and **auto-deactivates on `expires_at`**. The natural JWKS implementation does none of that. Both branches must call one shared post-decode function, with a test asserting an RS256 token for a deactivated user 401s within one request, not one cache TTL. `user.is_active` and `user.expires_at` join the projection contract explicitly.

`timeout_settings` moves to `cp.org_session_policy` with `UNIQUE(org_id, setting_key)`, seeded with today's global values so lifetimes are bit-identical at cutover.

`_validate_service_api_key` stops returning the synthetic root user: run in shadow for a full traffic cycle logging every action the region-gateway attempts, derive the minimal scope set from that log, then flip `SERVICE_KEY_SCOPED`.

### 6.6 Phase 5 — the catalogues

**This phase changes shape under the single-database ruling, because the catalogues are now unified rather than split (§3.3).** It becomes a three-step expand-contract with a trigger-fed shadow in each direction, and the direction of the trigger is the flag:

- **Expand.** Create `platform_model_groups`, `platform_model_endpoints`, `platform_mcp_servers` and `platform_connections` alongside AgentCore's existing tables. Make `model_registry.org_id NOT NULL` first — it is a hard precondition, verified nullable at `model/model.py:63`. Backfill. Install a **one-directional** trigger `model_registry → platform_model_groups`. AgentCore remains the sole writer and reads its own table. Nothing else changes. *Revert: drop the trigger and the new tables.*
- **Flip the writer.** The control plane becomes the sole writer of the four `platform_` catalogues. AgentCore's tables become trigger-fed shadows written in the reverse direction, so every existing AgentCore read path and its `guardrail_catalogue` foreign key keep working untouched. **Helix's thirteen foreign keys are created against the `platform_` parents at this point — real, enforced, cascading.** *Revert: flip the trigger direction back. Both copies stay populated throughout, which is exactly what makes this revertible.*
- **Contract.** Re-point `guardrail_catalogue.model_registry_id` at `platform_model_groups.id`, then and only then drop `model_registry`, `mcp_registry` and `connector_catalogue`. **Do not drop on a schedule; drop on evidence** — baseline `pg_stat_user_tables.seq_scan` and `idx_scan` for each of the three and drop only after a full retention window with a flat counter. This is the one irreversible step in the whole programme, which is why it is last and why it is gated on a measurement rather than a date.

`CATALOGUE_SOURCE ∈ {legacy, dual, cp}` still governs the read path throughout, with a divergence checker that fails the rollout on any mismatch. Two mechanical rules, both derived from verified code, and both unchanged by the single database:

- **Never replace an AgentCore table with a view.** Alembic's reflection excludes views, so `command.check()` would see the metadata table as missing, emit a `create_table` diff, raise, and halt startup.
- **Every new NOT NULL column ships with a server-side DEFAULT in the DDL.** Three SQLModel classes map to `model_registry` and they already disagree — **monolith 34 columns (`model_registry/model.py:48`), model-service 28, guardrails-service 27**, with model-service carrying a `ModelEnvironment.TEST` member the monolith lacks and defaulting `environment='test'` against the monolith's `'uat'` (verified at `src/services/model-service/app/models/registry.py:22-24`, `:48`). `mcp_registry` has two classes, **34 against 25**, and mcp-service defaults `deployment_env='DEV'` — a value the monolith's own inline comment (`# UAT | PROD`) does not admit. The drift is one-directional: neither microservice copy declares a column the monolith lacks, so a superset table can absorb all three. The microservices do not run migrations (`app/database.py:19`: *"Does NOT call create_all — Alembic owns the schema"*), so a Python-side-only default breaks their INSERT path. A CI contract test instantiates all three classes and diffs them against `information_schema.columns` — **it fails today, on three classes for `model_registry` and two for `mcp_registry`, which is the point of writing it.**

- **Two ordering dependencies that bite if ignored, both created by the microservice boundary ruling (§2.2).** guardrails-service's read-only `ModelRegistry` mirror reads the `model_registry` table *directly*, purely to fetch `api_key_secret_ref` for a NeMo LLM backend; it must be switched to `GET /v1/registry/models/{id}/config` on model-service **before** the table is renamed, not after — which also deletes the third drifting class and closes the residency hole Doc 17 §C.2 names. And the `git mv` of model-service and mcp-service is a **separate commit in a separate release** from the `__tablename__` change to the unified catalogue: the folder move is trivially reversible and the table unification is not, and conflating them means a failure could be either.

**`org_id` becomes NOT NULL** on all four catalogues. Safe for models: `_can_access_model` returns `False` on `not row.org_id` before any *role* logic — but note the root short-circuit sits **above** that line, so NULL-org rows *are* fully visible to root today, and the earlier claim that "NOT NULL removes nothing anyone can see" is false for root. Consequently:

- The backfill target is `lifecycle_state`, a **new** column. `model_registry` has no `status` column at all; setting `is_active=False` would hide the row from everyone including root, and setting `approval_status='pending'` would push it into the approval queue and change who can see it. Both are visible production changes.
- Classification uses `COALESCE(created_by_id::text, created_by)` resolved against a user snapshot taken **before** any deletion, because `hard_delete_user` NULLs nullable user FKs and an unknown fraction of rows have a since-deleted creator. Unresolvable rows go to a manual exception queue, not an automatic deactivation.
- **`is_platform_global` is never a backfill default.** All NULL-org rows land in `__unassigned__` with `lifecycle_state='deprecated'` and `is_platform_global=false`; making a row platform-global is an affirmative, approval-gated act by a platform operator. A test asserts the count of `is_platform_global=true` rows is zero immediately after the backfill. Under the read-widening RLS policy, the earlier design would have made a root user's test model — holding a live vault secret reference — visible in every tenant of the platform.

**The ACL must survive the migration.** All four catalogues carry `visibility_scope`/`visibility`, `dept_id`, `public_dept_ids` and — on three of the four — `shared_user_ids`. `_can_access_model` is a five-branch, role-conditional, per-row evaluator: a **pending** row is visible only to `requested_by`/`request_to`; a **private** row to a `department_admin` only when `dept_id` is in their memberships; a **department** row when `dept_id` **or any element of** `public_dept_ids` intersects the caller's set. A target schema of `org_id` + `is_platform_global` under a policy of `org_id = cp_current_org()` makes every credential-bearing row in an org readable by every user in it. Hence `owning_scope_id` and `visibility` as promoted columns (§3.3) and a subject-bearing grant table. **Write the differential visibility test — a two-department, three-role, four-visibility fixture — and refuse to schedule the migration until it passes on a production restore.**

**Rate limiting.** The hot path stays in Redis, in-product; the control plane owns configuration only. But `_redis_cluster_enabled` documents *"Default: True (OSS cluster behavior)"* and instantiates `RedisCluster` on that path. Today's limiter survives only because **every** Lua script takes exactly `KEYS[1]`. A multi-key atomic script whose keys share no hash tag returns `CROSSSLOT`, and with `fail_mode` defaulting to `"open"` it fails **open** — unlimited spend across both products. So: read `REDIS_CLUSTER_POLICY` from the deployment first. If cluster is on (the default), **abandon the byte-identical-key trick**, adopt a hash tag (`ratelimit:{<endpoint_id>}:rpm`) from the start, and execute a documented one-off key-format cutover with a dual-write warm-up. Add a CI test that runs the limiter against a real three-node cluster, and one asserting the two vendored `rate_limiter.py` copies remain identical (verified today: they differ only by an appended exception class; the key builders and Lua bodies are byte-identical, so the shared-bucket guarantee is intact).

### 6.7 Phase 6 — contract

Each drop lands only after its dual-read metric has read zero for a full release, as a model change plus a migration in one commit with `alembic check` green.

Order: `role_permission` → `permission` → `role` → `user_organization_membership` → `user_department_membership` → `user.role` → `user.is_superuser` → the five denormalised columns → `department.admin_user_id`. `user.created_by` is kept permanently.

**Rename-before-drop only works with 0.2 shipped.** Retaining a `_legacy` table without an `include_object` filter halts startup. The safer variant, available regardless: create the backup in a **separate schema**, which `env.py` cannot see because `include_schemas` is unset — and note that this is the *one* place a non-`public` schema is used, for an object no product's models describe, which is consistent with §2.2's ruling that no *product* lives in a schema.

**One drop-order addition.** The four catalogue tables — `model_registry`, `mcp_registry`, `connector_catalogue` and (if it is not retained) any AgentCore-side shadow — drop **after** everything in the list above and only on the flat-counter evidence described in §6.6, because they are the only drops in the programme with a foreign key from another product now pointing at their replacement.

The imperative single-department assertion is deleted here, gated behind `ALLOW_MULTI_WORKSPACE_ADMIN=false` so behaviour is bit-identical at cutover, then opened deliberately.

### 6.8 What happens to production data

Phases 0–5 are additive: no column is dropped and no table removed before Phase 6, by which time each has been proven dead by a zero-valued metric. A production restore is the substrate for G1, G2, G3 and every dry run. Backfills run as chunked one-shot Jobs with an explicit `statement_timeout`, never from the request-serving process. Two production configuration values must be **read, not guessed**: `OBS_PROVISIONING_ENABLED` and `PLATFORM_ROOT_EMAIL`. Rollback for every phase is a flag; the only unclean reverse is a Phase 6 column drop, which is why it is last and gated on a number.

---

## 7 · The unified experience

### 7.1 Shell and rendering

One origin, path-mounted: `/` shell, `/agentcore`, `/helix`, `/platform`, `/ops`. `BASENAME` in `config-constants.ts` relocates the AgentCore SPA with one constant.

**`/platform` is not a separate SPA.** It is a route subtree exported by `@pwc/platform-screens` and spliced into whichever product router is mounted — which is what preserves the persistent chrome and the global `⌘K`. Only `/ops` (Root-only Platform Operations, 8 screens including Schema Migration State) is a genuinely separate app, because it must remain usable when the tenant apps are down or mid-migration.

**Rendering: shared build-time React packages.** Five: `@pwc/design-tokens`, `@pwc/ui` (the 39 extracted `components/ui/*`), `@pwc/platform-client`, `@pwc/platform-screens`, `@pwc/shell`.

Module federation is rejected on a demonstrable failure mode: on Vite 6 it requires singleton negotiation across React, TanStack Query, Zustand and **17 `@radix-ui/react-*` packages** whose composition is context-based — a `Trigger` from one instance inside a `Root` from another **silently does nothing**, and there are **zero `*.stories.*` files** in the repo to catch it. Iframes are rejected: they kill the mandated global `⌘K`, clip Radix portals at the frame boundary, and make every deep link a two-level URL problem.

**The purge trap is the likeliest silent failure.** `tailwind.config.mjs` globs `./src/**` only, so a package outside `./src/` has its classes purged and renders **unstyled in production builds only**. Add package paths to `content`, carry the existing `safelist`, and add a CI job that greps the emitted production CSS for a known package-only class.

**Prerequisite refactors, each a standalone no-behaviour-change PR:** fix the `LoginPage` `ReferenceError` (its `onSuccess` calls `setAuthContext` and `setIsAuthenticated`, neither imported — a live defect on the password path); guard `/cost-limits`, which has **no guard element at all** while its menu link is role-gated; convert the 791-line `sideBarFolderButtons` to a declarative `NavItem[]` registry and retire `rootVisiblePermissions`, a hardcoded six-key allowlist that is a **second, divergent** authorisation model under which root sees six sidebar items while `ProtectedPermissionRoute` grants it every route.

**Build the visual-regression suite first.** Storybook plus Playwright baselines for all 39 components and the top ~25 screens, in **both** themes (`index.html` ships `class="dark"` by default). Nothing visual ships before it is green.

### 7.2 Navigation, and the two screens that do not exist

Do not impose Helix's eight sections on AgentCore. What is shared is the top bar and two sidebar groups: **Catalogue** (Models, MCP Servers, Connections, Guardrails) and **Administration** (Users, Access, Workspaces, Approvals, Quotas, Secrets, Audit).

**Administration appears in AgentCore's sidebar for the first time.** Today `/admin`, `/access-control` and `/cost-limits` are reachable only from an avatar dropdown, which is the actual reason nobody finds them.

**And two of the four screens everyone assumes are being "replaced" do not exist.** There is no Departments screen and no Organizations screen anywhere in `routes.tsx`; they appear only as filter dropdowns inside `AdminPage`. That is the headline for the client: the control plane is not taking a capability away from AgentCore, it is giving it one it has never had.

**Chrome height: 48px, not Doc 16's 56px.** `appHeaderComponent` renders `h-[48px]` under a live production layout and 424 `dark:` usages. Doc 16's 56px is the only measurement in 115KB of UX strategy. Change the doc.

**My Work** is the single highest-value shared screen and the literal realisation of "the Department Admin owns approvals in BOTH products": one inbox aggregating AgentCore publish approvals, Helix approvals, recertification tasks and expiring delegations. HITL runtime pauses appear in a **separate, clearly-labelled band** — a paused LangGraph run is not a governance decision, and conflating them trains people to rubber-stamp. Decisions execute in the owning product, so My Work is an aggregator and never an engine, which is what keeps it implementable in S2 and S3.

### 7.3 Terminology

Department → **Workspace**. Department Admin → **Workspace Admin**. Connectors → **Connections**. Agent Control Panel → **Agent Runtime**. root → **Platform Operator** (in the UI only). Agent and Context Product both stay, **permanently**.

This is cheap because AgentCore runs `react-i18next` with **natural-language keys** — `en-US/translation.json` already contains `"Department": "Department"` and `"Creator": "Creator"`, and every nav and menu label routes through `t()` across 1,769 call sites. The rename is an edit to JSON *values*, reversible by reverting one line, and the other 58 locales regenerate through the existing script. **Do not rename the schema**: `department_id`, `dept_id`, `parent_dept_id` and every `view_*` permission key stay. API responses keep `department_id`/`department_name` for one release with `workspace_id`/`workspace_name` added as aliases.

**Developer → Creator and Business User → Consumer are BLOCKED.** The two roles hold **byte-identical 29-key permission lists**, so renaming them to two Helix roles with materially different authority ships a distinction the backend does not enforce. The rename cannot precede a product decision to differentiate or merge, and either way a per-user diff report is required first.

### 7.4 The restyle

Extract `@pwc/ui` rather than copy-and-converge — that recommendation was justified by "risk: High, touching files AgentCore ships from", which was purely a function of the lifted constraint, and it guarantees the drift the client is paying to prevent.

**Never move brand colour onto `--primary`.** It is black in light and white in dark, 326 files consume `bg-primary`/`text-primary` as a neutral, and `src/style/ag-theme-shadcn.css` contains `--ag-checkbox-checked-color: hsl(var(--primary)) !important;` — so brand-on-primary turns **every AG Grid checkbox in the product** orange in one commit, unoverridable. Introduce `--brand-*` and flip only `--button-primary` and `--login-sso-button-bg`.

**Excluded from rebranding, enforced by a CI gate** asserting these token values are unchanged from baseline in both themes: `--datatype-*` (**14** hue pairs / 28 variable names encoding canvas **port type** — collapsing them makes incompatible connections indistinguishable and breaks the primary affordance of a node editor); `--status-*` (red means failed); `--node-selected` and the canvas selection tokens; the **80** distinct `--jse-*` variables across 99 declarations (a third-party JSON editor's internal contract); and `ag-theme-shadcn.css` in its entirety — 17 `--ag-*` variables, zero hex literals, a pure alias layer onto the shadcn tokens that therefore inherits the restyle automatically and correctly, and must never be hand-edited.

### 7.5 First-class Helix nodes on the AgentCore canvas — this is the product

`components/HumanInTheLoop/human_approval.py` carries a `business_rules` `TableInput` with `field_path` / `operator ∈ {equals, not equals, contains, >, >=, <, <=, regex}` / `value`, and `conditional_router.py` carries the same vocabulary. **These are rule stores living inside a flow, versioned only by whoever last saved it.** Every PwC customer's delegation-of-authority thresholds and matching tolerances sit in a JSON blob in `agent.data` with no approval, no eval, no promotion, no diff and no audit. That is exactly the problem Helix exists to solve, sitting inside the other product's canvas.

**Four nodes.** ROUTE folds into DECIDE (the verdict is an output field, not a seventh endpoint) and VALIDATE folds in for the deterministic tier.

1. **`HelixContextQuery`** (ENRICH) — "Query Context Lake". Product selector **populated from the grant, never free text**, following the `registry_model.py` precedent. Outputs `answer`/`hits`, `citations[]` (concept path + version), `confidence`, `policy_actions[]`, `product_version_served`, `ledger_id`.
2. **`HelixGovernedDecision`** (VALIDATE + DECIDE + ROUTE) — "Governed Decision". Four grouped outputs mirroring `routing_verdict` (`stp`, `verify`, `approve`, `reject`), each carrying `action`, `authority_chain[]`, `evaluation_trace` with the governing spec cited and versioned, `flags[]` (boundary flags), `ledger_id`.
3. **`HumanApprovalComponent`, extended** — a fourth `trigger_mode`, `"Governed (Helix)"`, appended to a `DropdownInput` options list. `business_rules` is **empty and hidden**; the pause decision arrives from `routing_verdict`; the interrupt card renders the Helix evidence pack. **An empty `business_rules` table is the cleanest demonstration of the entire seam and should be the demo.**
4. **`HelixLedgerWrite`** (OBSERVE) — closes the loop so the Langfuse span and the Helix ledger row are joinable without either store reading the other.

**Authentication:** on publish to PROD, AgentCore registers the agent as a `helix.consumers` row and requests a grant; the **first grant requires approval, routed through the same control-plane engine the Workspace Admin already uses.** At run time the node resolves a short-lived token by client credentials — never a user token. `session_manager.py:191-196` dispatches only `stdio` and `sse`; a `streamable_http` branch plus OAuth2 client-credentials with refresh is required, as a new `elif` with the existing branches byte-unchanged.

**The acceptance test is the product thesis:** change the ±2% tolerance in Helix, promote Dev → Test → Prod through Helix's gates, and the AgentCore flow behaves differently on the next run — **zero AgentCore redeploy, zero canvas edit, full audit trail.**

**Blockers, stated honestly:** five of roughly nine required Gateway scopes are unnamed (Doc 07 names only four); `span_id` appears **zero times** in the 5,383-line Helix schema pack and must be added to `ledger_entries`, `decision_ledger_answers` and `gateway_requests`; and `ocr_extractor.py` emits **no per-field confidence**, so ENRICH cannot be tested end to end on document inputs.

---

## 8 · The three selling scenarios

### S1 — both products

**Deployed:** control plane, AgentCore (migrated), Helix, shell, **one PostgreSQL server with one database, `agentcore`, holding three prefixed namespaces** (superseding "three databases"), one Redis with product-namespaced keys. Sixteen units in all: the control plane on 8007 with model-service on 8001 and mcp-service on 8002 beside it; the AgentCore monolith on 7860 with pinecone 8003, graph-rag 8004, guardrails 8005 and region-gateway 8006; helix-core 8100, helix-gateway 8101, helix-workers 8102, helix-sandbox 8103, helix-copilot 8104; and three frontends — AgentCore 3000, shell 3100, Helix 3200. **Net movement from today: two folders, zero ports, zero URLs.**

**The client's narrative, traced:** the Super Admin creates "PwC-HC1-Ext" through the shared Workspaces screen — a real API, for the first time. The Workspace Admin adds four developers through the shared Users screen. Both products see the workspace and the people **immediately**, because the control plane is the single writer and the projections are outbox-driven, not polled. The Workspace Admin owns one approval inbox spanning both products. A model onboarded once appears in both catalogues. MCP servers and Connections likewise.

**What still needs one act, and must be said:** `developer → creator` does **not** confer lake or product creation. Helix's vocabulary separately names `context_engineer`, `product_owner` and `data_steward`, and no `role_actions` seed exists on disk to check against — which means **every capability claim in every design in this set is currently unfalsifiable until that matrix is published.** The mitigation is `cp.binding_templates`: a Workspace Admin declares once, per workspace, "every AgentCore creator here also gets Helix `creator` + `context_engineer` at this scope", and the binding materialises automatically on identity creation with an audit trail and a recertification obligation. **That makes the client's sentence true at the workspace level with one act, instead of false at the person level.** Say it that way: *identity and workspace membership carry over with zero re-entry; product-specific authority is granted once per workspace by template, not once per person.*

### S2 — Helix alone

**Deployed:** control plane and Helix. No AgentCore.

**Administered** entirely through the shared screens, which are the same screens — with `identity_authority='platform'`, the create paths are simply writable. Bootstrap is the `platformctl` ceremony of §6.2. Only the `helix` action namespace is registered. The product switcher self-suppresses to `<></>` because `whoami` reports one entitlement — omitted, not greyed; existence never leaks. The words "AgentCore" and "MiCore" appear nowhere in the UI or the bundle, CI-enforced by a dependency-boundary lint rule plus a job that builds Helix with the AgentCore packages absent from the workspace entirely.

**Absent:** canvas, Agent Runtime, agent catalogue, Playground.

### S3 — AgentCore alone

**This is where the lifted constraint changes the answer most.** Under the old design an AgentCore-alone customer got nothing from the control plane. Now S3 = AgentCore + control plane, where **AgentCore's admin screens *are* the control-plane screens**, and that customer finally gets: scoped role bindings instead of a free-text `varchar(50)`; a real Workspaces management screen where `api/departments.py` exposes only DELETE today; delegation; recertification campaigns; break-glass with expiry and a ledger; maker≠checker enforced in the database; one approval engine instead of three drifting tables; per-org KEKs instead of one global Fernet key with a hard-coded published fallback; durable scheduling instead of an APScheduler that loses every schedule on restart and double-fires on every replica; and a tamper-evident ledger instead of two narrow mutable audit tables.

**The control plane is not a Helix tax on AgentCore. It is the platform AgentCore needed anyway** — and that is the argument that makes S3 sellable at a higher price than AgentCore alone commands today.

**The real cost, stated plainly:** the control plane becomes a hard dependency, and AgentCore can no longer ship as one container against one database.

**The deployment shape, respecified under the single-database ruling** (earlier drafts gave three incompatible answers, and the answer given in the previous edition — *"two databases on one PostgreSQL server, one connection string each"* — is now **superseded**): **one container, two processes — the AgentCore uvicorn and a control-plane uvicorn — one database on one PostgreSQL server, two connection strings differing in their login role.**

The reasoning for two *processes* is unchanged and is not weakened: an in-process control plane would run as AgentCore's database role and void the `NOBYPASSRLS` separation that is the entire tenancy argument. The reasoning for two *databases* was that the `cp` schema must be unreachable by `SQLModel.metadata` sweeps and by the `DROP TABLE alembic_version` recovery path. **Both hazards are real and both are now answered by conditions 1 to 3 instead of by a database boundary**: the `platform_` tables are unreachable by the metadata sweep because they are in a different `MetaData()` in a different process, and the recovery path names `alembic_version` as a literal, which is not the platform lineage's version table.

The conformance test changes accordingly, and it must be rewritten rather than dropped. It previously asserted a different `current_database()`. It now asserts: same `current_database()`; a **different `current_user`**; that the role is neither superuser nor `BYPASSRLS` nor `CREATEROLE`; that it owns no `helix_` or unprefixed AgentCore object; and that a `SELECT` from `"user"`, `agent` and `helix_concepts` returns `permission denied`, with the reverse for the other roles.

**And the caveat that rides on that test until §9.5 is answered:** if AgentCore connects in production as the Flexible Server administrator, the test passes while proving nothing, because an administrative account reads every table in its database regardless of grants. **Unknown — must be verified.**

---

## 9 · Failure and degraded modes

The control plane is now on the critical path for both products. This must be designed, not discovered, and it must be sold as a trade rather than buried as a ladder.

### 9.1 The cache — L2 re-examined, and it improves

> **Superseded.** This section previously read: *"L0 in-process LRU (60s) → L1 product-namespaced Redis (15 min) → **L2 local projection tables in the product's own database**, outbox-fed, append/upsert-only, single-writer → L3 the control plane."* **The L2 projection tables are deleted.** They existed partly because a `SELECT` across a database boundary is impossible in PostgreSQL and `postgres_fdw` is prohibited (03 §7.4). Neither premise survives one database.

**The stack keeps four levels, and level 2 changes what it is and where it sits.** L0 in-process LRU (60s, keyed on `cap_epoch` and `catalogue_epoch`) → L1 product-namespaced Redis (15 min) → **L2 a direct SQL read of the `platform_` tables in the same database** → L3 HTTP to the control-plane service, used for writes and for anything requiring control-plane business logic. **L2 moves above HTTP rather than below it.** A product can now read, join, and hold a foreign key into a `platform_` table directly. `cap_epoch` still travels as a token claim, so the authorisation hot path still performs zero network I/O; that argument is unchanged.

**Availability genuinely improves, and the degraded-mode story must be rewritten to say so rather than merely dropping the old text.** Previously, control plane down meant reads served from an outbox-fed projection with unbounded staleness, an `X-Platform-Staleness` header and a `platform.degraded` log. Now, the control-plane **service** being down means catalogue reads are served from **the authoritative rows themselves: exact, not stale.** There is no projection lag because there is no projection, and there is **no `X-Platform-Staleness` header on a catalogue read** because there is nothing for it to report.

What genuinely fails when the service is down is narrower, and should be enumerated as such rather than left as "degraded":

| Fails | Why |
|---|---|
| Control-plane **writes** | The service is the only writer of `platform_` tables. Unchanged, and deliberate |
| RS256 token **issuance and refresh** | The service is the sole issuer. Mitigated by refresh-ahead and the permanent break-glass local path in §9.3 |
| **Approval** transitions | State machine and maker≠checker enforcement live in the service |
| **Secret decryption** | The per-org KEK is held by the service, not the database. A `platform_secrets` row read directly is **ciphertext and useless** — which is correct, and is a feature rather than a limitation. State it that way |

**Three consequences that must be carried, not glossed.** First, condition 4 needs the third grant category of §6.2a: an explicit checked-in allow-list of `platform_` tables granted `SELECT` only to product roles. Second, the RLS policies on those tables must **admit** the product roles under the same `org_id = platform_current_org()` predicate, or a direct read returns zero rows and looks exactly like missing data. Third, and this one is a phased ruling with a named unblocking condition rather than a hedge:

**AgentCore cannot use L2 on day one.** A repo-wide grep across the AgentCore backend for `set_config`, `current_setting`, `ROW LEVEL SECURITY` and `CREATE POLICY` returns **nothing** — verified. AgentCore never sets a transaction-local tenant context, so a read of an RLS-protected `platform_` table would raise `tenant context not set` (ERRCODE 28000) from the fail-closed accessor. **Ruling: Helix and the platform use L2 direct reads from the outset; AgentCore reads the catalogue over L3 HTTP until it adopts `SELECT set_config('app.org_id', $1, true)` per request transaction.** That is a named gate (§11, Gate 8a), and until it lands AgentCore's degraded-read behaviour is the old one: L0, L1, then unavailable.

**And the distinction §2.2 already drew, repeated because it is the likeliest thing for a later editor to collapse:** AgentCore's projections of `organization`, `department` and `"user"` are **not** L2 and do not go away. They exist for referential integrity — 61 tables carry `org_id`, ~66 FK columns point at `user.id` — and have nothing to do with caching.

### 9.2 Mutations and entitlements

**All mutations fail closed** with `503` and `reason_code: control_plane_unavailable`. Never a local write — a local write is exactly the reconciliation loop the client rejected. **The single database removes the technical obstacle to a product writing a `platform_` table and changes nothing about the ruling that it must not.** What used to be prevented by a connection that could not name the table is now prevented by a `GRANT` that does not include `INSERT`. That is a weaker guarantee and it is recorded as such in §9.4.

**Entitlement checks fail *open* for 24 hours** against last-known state, then closed. A control-plane outage must not read as a licence revocation.

### 9.3 Login, which is still the honest one

**The honest one: login.** `ACCESS_TOKEN_EXPIRE_SECONDS` is 3600, and refresh requires the issuer. Naïvely, sixty minutes after a control-plane outage both products are fully unavailable to every user — including in S3, where AgentCore today authenticates with **zero** external dependencies. A chaos test that runs for exactly the token TTL tests the last hour that works and stops before the hour that does not. Three mitigations, all required:

1. **A permanent, non-deprecated local authentication path** in each product, gated to a small break-glass operator set behind `LEGACY_LOCAL_AUTH=emergency`, with a ledger entry per use. Permanent — not "one release after migration". `/agentcore/login` stays reachable.
2. **Survivable refresh.** A 7-day refresh token the **product** can exchange for a new access token using cached JWKS and a cached capability snapshot, marking the result `degraded=true` and restricting it to read actions. That turns a 60-minute outage into a 7-day read-only degradation.
3. **At least two control-plane instances** against a PostgreSQL with automatic failover, with the target availability number stated in the SLA next to AgentCore's current one — so the client sees the trade explicitly rather than discovering it in an incident.

**Chaos tests:** sever the control plane for **90 minutes**, not for the token TTL. Assert reads served from L2 — **and for Helix and the platform, assert they are exact rather than merely present**, which is a stronger assertion than the previous edition could make — capabilities correct, typed 503 with reason code on every mutation, and, after minute 61, successful degraded refresh rather than lockout. Assert that a `platform_secrets` row read directly through L2 yields ciphertext and that no code path attempts to use it. Separately, assert that revoking a session produces a 401 within the configured TTL for each role.

**A failure mode the single database adds and the chaos test must now cover:** the control-plane *service* being down and the *database* being down are no longer the same event with the same blast radius, and the second one now takes all three products with it. Sever the database, not the service, and assert that every product fails closed with a typed error rather than a stack trace.

### 9.4 The honest cost ledger of the single database

These are decisions taken with eyes open, at the client's direction. **They are not risks that were argued away, and no part of this document may present them as mitigated.**

**The tenancy boundary between products is now maintained by `GRANT` discipline plus three migration filters, not enforced structurally by PostgreSQL.** Under three databases, a connection to `agentcore` simply could not name a `helix_` table; the boundary was a property of the server. It is now a property of a privilege table and three Python functions. Both are correct today. Both are editable by anyone with commit access or a `psql` prompt.

**Every new table needs its revoke.** The reconciler function makes this automatic *within a migration* and CI makes its absence loud, but a table created outside a migration — by a hotfix, by an operator, by `create_all` — is granted by default privileges or by nothing, and in neither case by review.

**The three filters are load-bearing forever.** Delete AgentCore's and production refuses to boot on the next restart. Delete Helix's or platform's and the next `--autogenerate` writes `drop_table` for every foreign table. The first failure is loud; the second is quiet and catastrophic.

**Blast radius now spans all three products.** One bad migration, one `DROP SCHEMA public CASCADE`, one disk-full, one exhausted connection limit takes down all three.

**Point-in-time recovery is now all-or-nothing.** **You cannot restore Helix to Tuesday without restoring AgentCore to Tuesday.** This is the single most severe operational consequence of the decision and it gets its own line wherever backups are discussed, in this document and every other.

**The connection budget is now shared against one `max_connections`.** AgentCore's pool (20 + 30 overflow per worker × `(cpu_count()*2)+1` workers) plus the control plane plus five Helix services. **That arithmetic must be done against the actual server tier before the platform lineage lands. No number is stated here because the tier is unverified**, and a Burstable tier would additionally disable the built-in PgBouncer.

**Six PostgreSQL extensions now live in AgentCore's database.** `pgcrypto`, `citext`, `ltree`, `vector`, `btree_gin`, `pg_trgm`. AgentCore installs zero today. `01_As_Is_Baseline.md` §729 cited exactly this as an argument for a separate server. Accepted.

**A future move of Helix to its own server is now a filtered export, not a `pg_dump`.** `pg_dump -t 'helix_*'`, a prefix-strip rename, a re-creation of the roles — and, because of §3.3, the severing and reimplementation of the catalogue foreign keys that unification made native. **Unifying the catalogues buys simplicity now and costs separability later.** Both halves of that sentence appear together wherever §3.3 is cited.

### 9.5 The unresolved blocker — what account AgentCore connects as

**Still blocking. Still unanswered. Every claim in this document that the tenancy boundary is enforced carries this caveat until it is answered.**

If AgentCore connects as the Azure Flexible Server administrator, it is a member of `azure_pg_admin`, and **condition 4 does not hold**: an administrative account with `CREATEROLE` can grant itself membership of `helix_owner` and read everything in the database, and a `BYPASSRLS` or superuser account voids `FORCE ROW LEVEL SECURITY` on every `helix_` and `platform_` table while every policy still appears to exist. **Under three databases this was survivable — an admin on `agentcore` was still outside `helix`. Under one database it is not.** The single-database decision converted a latent concern into a live gate.

The only checked-in evidence points the wrong way. `scripts/keyvault_master.env:6` gives `postgresql+psycopg://postgres:***@localhost:5432/agentcore` — **username `postgres`**, verified. That is a localhost value and may not be the production string, but it is the only artefact in the repository and it names the superuser.

The question is answered by one query against the production server, not by inference:

```sql
SELECT r.rolname, r.rolsuper, r.rolbypassrls, r.rolcreaterole, r.rolcreatedb,
       pg_has_role(r.rolname, 'azure_pg_admin', 'member') AS is_azure_pg_admin
FROM pg_roles r WHERE r.rolname = current_user;
```

**Remediation, if the answer is what the evidence suggests.** Create `agentcore_app` as `LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEROLE NOCREATEDB`, transfer ownership of the 69 existing tables to it, and repoint the connection string. AgentCore runs `create_all` and `alembic upgrade heads` from inside the request-serving process, so `agentcore_app` necessarily holds `CREATE ON SCHEMA public` — it can create tables and it owns what it creates. That is contained: an owner is exempt only from policies on tables **it** owns, and every `helix_`/`platform_` table is owned by the other products' owners and carries `FORCE`. The residual hole is that `agentcore_app` could create a table *named* `helix_something` and confuse the filters. Close it with an event trigger:

```sql
CREATE OR REPLACE FUNCTION guard_namespace_ownership() RETURNS event_trigger
LANGUAGE plpgsql AS $$
DECLARE o record;
BEGIN
  FOR o IN SELECT * FROM pg_event_trigger_ddl_commands() WHERE object_type='table' LOOP
    IF (o.object_identity LIKE 'public.helix\_%'    AND current_user <> 'helix_owner')
    OR (o.object_identity LIKE 'public.platform\_%' AND current_user <> 'platform_owner') THEN
      RAISE EXCEPTION 'role % may not create %', current_user, o.object_identity
        USING ERRCODE = '42501';
    END IF;
  END LOOP;
END $$;
CREATE EVENT TRIGGER trg_guard_namespace ON ddl_command_end
  WHEN TAG IN ('CREATE TABLE') EXECUTE FUNCTION guard_namespace_ownership();
```

**This is the one place where the boundary regains a structural enforcement mechanism, and it is worth being precise about what it enforces: namespace *ownership*, not *reads*.** It stops the wrong role creating a prefixed table. It does not stop a privileged account reading one.

**Nothing that asserts tenancy may ship before this gate closes.**

---

## 10 · What the adversarial review found

Two independent adversarial passes ran against this design. Their findings are incorporated above rather than answered separately; this section names them so nothing is hidden.

**Answered and folded in.** The boot-order defect that would silently stamp data backfills as applied (§6.1). The symmetric-autogenerate hazard that would turn Phase 6's rename-before-drop into a production outage (§6.1). The 48 `get_permissions_for_role` call sites across 19 files, sixteen of them body-level filters, which no `PermissionChecker`-scoped flag could cover (§6.3). The hardcoded `models.ModelRegistry` in `_check_schema_health` (§6.1). Redis Cluster being **on by default**, making the atomic three-key Lua script a guaranteed `CROSSSLOT` failure that fails **open** (§6.6). The `mcp_registry.status` collision, where the target column name is already taken by connection health (§3.4). The reserved-org destructibility via a third, previously unmentioned metadata scan in `hard_delete_user` (§6.1). The catalogue ACL loss, which would have leaked credential-bearing rows across departments (§6.6). The `status='deprecated'` backfill targeting a column that does not exist (§6.6). Zero-membership SSO users being unrepresentable and losing their tokens at cutover (§6.3). The broken RBAC cache invalidation and the missing `PERMISSION_VERSION` discipline (§6.1). `flushdb()` erasing revocation state (§6.1). Langfuse being called from four sites, not one (§6.4). The fourteen enforced foreign keys — eleven of them cascading — that a *cross-database* catalogue move would have severed, which forced the original catalogue placement ruling. **That finding is now historical: it was correct, it was re-verified, and it stopped applying the moment the client ruled one database. §3.3 reverses on it and says so. The finding is recorded here rather than deleted, because it is the reason the old answer was right and a reader who remembers it deserves to know what changed.** Login as a single point of failure (§9). The globally-unique `roles.key` that cannot hold both vocabularies (§6.3). `department.admin_user_id NOT NULL` versus a control-plane-created workspace (§6.4). `PermissionChecker`'s scope-free signature and the privilege widening it forces (§6.3). The three incompatible S3 deployment shapes (§8). The missing `role_binding` triggers and a backfill that would violate one of them (§6.2). The missing S2 bootstrap path (§6.2). `cp.persons` exempted from RLS (§6.2). The create-or-reactivate branch with owner reassignment (§6.4). The `registry.organization_name` phantom column (§6.4). The hardcoded canvas provider list (§5.2).

**Not fully resolved. These are stated as open risk, not as solved problems.**

**A · The `role_actions` seed matrix does not exist.** There are no `INSERT INTO roles` or `INSERT INTO action_catalogue` statements anywhere in the schema pack. Every capability claim in this document — including "a `creator` can do X" and "`reviewer` grants nothing in S3" — is currently unfalsifiable. The mitigation (`binding_templates`, §8) makes the client's requirement true at the workspace level, but it does not substitute for the matrix. **Publish it as a reviewed artefact before anything is built.**

**B · In-flight approvals at cutover have no clean migration.** AgentCore routes to a single named `request_to` user id with "only assigned approver can act"; Helix routes to a role pool with quorum. A pending request cannot be migrated to a pool without changing who may decide it mid-flight — and because `_can_access_model` makes a pending row visible only to `requested_by`/`request_to`, migrating the approval also changes who can see the model. The plan is **freeze and drain**: stop accepting new native requests for a resource type, drain the open queue to zero behind a hard gate, then flip; undrainable requests get an explicit cancel-and-reraise that ledgers both approver sets. That works, but it is an operational commitment with an unbounded tail, and the count of open self-approvals (`request_to == requested_by`) is unknown and requires a named exception decision.

**C · The `pwc_scope` acting-scope switcher is presentational until Phase 3 completes.** AgentCore's data-access filters evaluate against **all** of a user's memberships, not an acting workspace, so a switcher selection the backend ignores is worse than no switcher — an admin may believe a destructive action is scoped when it is not. Until the token carries `scope_path` and `_get_scope_memberships` filters to its subtree, the switcher ships **labelled as a filter, not as an acting identity**.

**D · Shadow identities.** `public."user"` has a NOT NULL password and globally unique username, email and `entra_object_id`. A Helix-only person would need a `public."user"` row with a synthesised password hash, consuming AgentCore's global uniqueness namespace and appearing in AgentCore's admin directory and CSV export. The chosen resolution relaxes the invariant: `org_identities.id` is reserved but the `public."user"` row is **materialised only when the person holds an AgentCore entitlement**, with `provisioning_source` and default exclusion from the directory for any shadow row that does exist. This is believed correct but has not been proven against the full FK surface; it is the item most likely to need a second design pass.

**E · What database account AgentCore connects as. Added by the single-database ruling, and it outranks A to D.** Under three databases this was a hygiene item; an admin on `agentcore` was still outside `helix`. Under one database it decides whether condition 4 — and therefore every tenancy claim in this document — is true or merely intended. The only checked-in evidence names `postgres`. §9.5 carries the query, the remediation and the event trigger. **Blocking. Nothing that asserts tenancy ships before it closes.**

**F · The `backend_service_api_key`, whose reach is wider than its docstring admits.** `services/auth/utils.py:76-100` compares the presented `x-api-key` with `secrets.compare_digest` and, on a match, returns a **non-persisted** `User(id=00000000-…, username="__region_gateway_service__", is_superuser=True, role="root")` with no `org_id` and no `dept_id`. The call sits at **step 3 of `get_current_user`** (~lines 140–147), after the OAuth2 and HTTPBearer attempts — and `get_current_user` is the *generic* dependency, not a dashboard-only one. **The key therefore authenticates as a root superuser on every endpoint depending on `get_current_user`, not merely the dashboard, releases and packages endpoints region-gateway actually calls.** The `SERVICE_KEY_SCOPED` remediation in §6.5 stands unchanged. What is new is that under one database the blast radius of that synthetic root needs tracing past AgentCore before the microservice boundary is finally settled — filed as open, not resolved. A lower-severity companion to the `keyvault_master.env` item belongs beside it: `region-gateway/regions.json` is git-tracked and carries a literal `"api_key"` value for all three regions. Same rotation list, lower severity, and it **must not be allowed to dilute the primary item**.

**G · The single database's own cost ledger is a finding, not a footnote.** §9.4 records seven consequences accepted with eyes open. Two of them are the kind that surface first in an incident rather than in a review, and are repeated here so they are not lost in a long section: **point-in-time recovery is now all-or-nothing across all three products**, and **the shared connection budget has not been sized because the server tier is unverified**. Neither is a reason to revisit the decision. Both are reasons to do arithmetic before the platform lineage lands.

---

## 11 · Sequencing

Dependency order. No dates — the client set the timeline aside.

**Gate 0 · Repair the ground.** **First, and on its own: land AgentCore's `include_object` filter as an isolated commit and soak it in production.** It is a pure no-op while no `helix_` or `platform_` table exists, it is the single lowest-risk highest-value change in the programme, and nothing in the single-database work may start until it has soaked. Then the rest of Phase 0: boot-sequence flag and the two `stamp("heads")` deletions; `_check_schema_health`; the three `hard_delete` allowlists; `api/cache.py` auth and prefix-scoped clear; the PATCH indentation fix; `clear_permission_cache`; the `LoginPage` `ReferenceError`; the `/cost-limits` guard; CI drift and single-head gates. *Every item is a live AgentCore defect. Nothing else may start.*

**Gate 0.5 · Answer the role question (§9.5). NEW, and blocking.** Run the `pg_roles` query against production. If remediation is needed, create `agentcore_app`, transfer ownership of the 69 tables, repoint the connection string, install the namespace event trigger. *Revert: repoint the connection string back.* **Nothing that asserts tenancy may ship before this gate closes.**

**Gate 0.7 · Extensions and the connection-budget arithmetic. NEW.** File the `azure.extensions` allowlist change for `ltree` and `vector` — long lead time, external change-advisory board, so file it the day Gate 0 starts — then `CREATE EXTENSION` for all six in `agentcore`. Do the shared `max_connections` arithmetic against the actual server tier. *Revert: the extensions are additive and unused until the Helix lineage lands.*

**Gate 0.9 · The four conditions, their nine CI tests, and the two folder moves. NEW.** Create the eight product roles, run the revokes, install the three reconciler functions, and land all nine tests of §6.2a **before any table exists for them to guard**. In the same window, `git mv` model-service to `platform/services/model-service` — alone, first, with mcp-service following only after a full stable release cycle. The folder move has **zero CI blast radius today**: a grep across all 31 workflow files in `agentcore/.github/workflows/` for `src/services`, `model-service` or `mcp-service` returns zero matches, and `.github` sits below the repository root so none of them run at all. Moving before the pipelines are authored costs one `git mv`; moving after costs a pipeline rewrite plus a coordinated cutover. *Revert: drop the roles; revert the `git mv`.*

**Gate 1 · Evidence.** G1 per-subject matrix, G2 reachability plus body diff, G3 response snapshots, the visual-regression baselines, and the four production measurements. **Publish the `role_actions` seed matrix.** *Nothing ships without a way to prove it changed nothing.*

**Gate 2 · Mechanical refactors, zero behaviour change.** Nav registry; `@pwc/design-tokens` no-op release; `@pwc/ui` codemod. Each proven by zero screenshot diffs.

**Gate 3 · Control plane exists.** The ~54 `platform_` tables in the shared `agentcore` database, RLS, triggers, the Alembic lineage on `alembic_version_platform` and lock `770311`, `pcp-client`, bootstrap ceremony. Owns nothing. **Restart AgentCore and confirm it boots — the first live proof that condition 2 holds. Recount the table totals here rather than quoting ≈182 from memory.** Then, and only then, the Helix lineage: the prefix-rewritten schema pack, `alembic_version_helix`, lock `880412`, and every function, type, domain and enum renamed per §2.2. Helix has no production data, so that is a create, not a migration.

**Gate 4 · Import and shadow.** Backfills with dry runs; `AUTHZ_SOURCE=shadow`; the exception queue drained to zero.

**Gate 5 · Flip the writer.** First-class creation; the `POST /users/` facade; `DEPT_ADMIN_FROM_BINDINGS` **before** `POST /workspaces`; Langfuse decoupled at all four sites; `user.role` derived; `AUTHZ_SOURCE=control_plane`.

**Gate 6 · Tokens.** Dual verifier as a no-op release, **then** control-plane minting. Never the reverse.

**Gate 7 · Shell and administration.** One origin; switcher; My Work; screen-by-screen swap behind per-org flags.

**Gate 8 · Catalogues.** Differential visibility test green first. Then the three steps of §6.6: expand with a one-directional trigger and AgentCore still the writer → flip the writer, at which point Helix's thirteen foreign keys are created against the `platform_` parents → contract, on flat `pg_stat_user_tables` counters and never on a date. `model_registry.org_id NOT NULL` is a precondition of the first step, and the `environment` scalar-versus-array ruling must be taken **before** the backfill. MCP ordering unchanged: org-scope resolution → `UNIQUE(org_id, name)` → drop the global index. Redis key format decided against the actual cluster policy.

**Gate 8a · AgentCore adopts transaction-local org context. NEW.** `SELECT set_config('app.org_id', $1, true)` on every request transaction. This is what unblocks AgentCore's L2 direct reads (§9.1) and it is the precondition for RLS meaning anything on AgentCore's side. Until it lands, AgentCore reads the catalogue over HTTP. *Revert: the HTTP path stays available, permanently.*

**Gate 9 · The canvas seam.** Blocked on the five unnamed scopes, `span_id` in the Helix schema, and `streamable_http` + OAuth2 in `session_manager.py`.

**Gate 10 · Restyle.** Brand tokens, then fonts, then radius. Last, because it is the most visible.

**Gate 11 · Contract.** Drops, each gated on a zero metric.

The terminology rename ships any time after Gate 2 — **except** Creator/Consumer, blocked on the `developer ≡ business_user` product decision.

**Running throughout, urgent, and entirely separate from everything above: `agentcore/scripts/keyvault_master.env` is git-tracked, is not gitignored, and contains 27 real secret values across 18 commits since 14 March 2026 — including the HS256 signing key, which also derives the credential-encryption key.** Rotation must precede deletion; deleting the file without rotating leaves every value live in history. The single-database decision does not touch this item, does not reduce its urgency, and must not be allowed to crowd it out of a status report. `region-gateway/regions.json`, also git-tracked and carrying a literal `api_key` for all three regions, belongs on the same rotation list at lower severity and must not dilute the primary item.

---

## Decisions required

**D19 · Ratify the target architecture: shared concerns move into a Platform Control Plane and both products consume it.** ~~in its own database~~ — **superseded by the client's single-database ruling.** The control plane is a separate *process* with a separate *database role* and a separate *Alembic lineage*, inside **one** PostgreSQL database named `agentcore`, namespaced by the `platform_` prefix. This supersedes the read-only mirror in full. *Architect + delivery lead.*

**D19a · NEW — Ratify the four conditions and their nine CI tests as mandatory, landed before the tables they guard exist.** Separate version tables; `include_object` in all three `env.py` files; separate `MetaData()` with `sqlmodel` forbidden in the Helix and platform packages; per-product `GRANT`/`REVOKE` applied by an idempotent reconciler as the last step of every migration. Any one missing is a production incident, not a review comment. *Architect + AgentCore platform owner.*

**D19b · NEW — Accept the cost ledger of §9.4 as stated, not as mitigated.** In particular: the product boundary is now a privilege table plus three Python functions rather than a property of the server; the blast radius spans all three products; and **point-in-time recovery is all-or-nothing — Helix cannot be restored to Tuesday without restoring AgentCore to Tuesday.** *Partner + infrastructure owner + client risk owner.*

**D19c · NEW — Ratify the microservice boundary.** model-service → `platform/services/model-service`, port 8001 unchanged. mcp-service → `platform/services/mcp-service`, port 8002 unchanged, on catalogue co-location and drift-removal grounds only; Helix does not consume it before P3. guardrails-service, graph-rag-service, pinecone-service and region-gateway stay in AgentCore at 8005, 8004, 8003 and 8006. **A service that moves folder keeps its port, its image name, its URL and its `x-api-key`.** Ratify also the port correction: guardrails and pinecone are transposed in `clarifications2.0.md:293` and in earlier prose; verified three ways, pinecone is 8003 and guardrails is 8005. *Architect + AgentCore platform owner.*

**D19d · NEW — Rule on the model-catalogue table naming.** The single-database design spec names one unified `platform_model_registry`; §5.1 of this document splits the same object into `platform_model_groups` + `platform_model_endpoints`, for the saved-flow-id reason at `registry_model.py:56-59`. This document rules the split stands and the spec's name reads as the collective. It needs ratifying, because DDL will be written from one document or the other. *Architect.*

**D20 · Ratify Gate 0 as a mandatory, standalone, production-soaked release before any control-plane work.** Every item is a live AgentCore defect and three of them make later migrations unsafe. *AgentCore platform owner.*

**D21 · Publish the `role_actions` seed matrix** — every `(product, role, action_key)` triple for all eleven Helix roles and all seven AgentCore roles. It does not exist and every capability claim depends on it. *Architect + client RBAC owner.*

**D22 · REVERSED — Ratify the *unified* catalogue ruling.** ~~The control plane owns identity and governance state; each product keeps its physical serving row keyed on the control-plane id.~~ **Superseded by the single-database decision, and it must be presented as a reversal rather than slipped in.** The catalogues are now **physically unified** as `platform_model_groups` / `platform_model_endpoints`, `platform_mcp_servers` and `platform_connections`, each carrying both an `id` primary key and `UNIQUE (org_id, id)` so AgentCore's plain foreign keys and Helix's composite foreign keys both resolve natively. All fourteen constraints — eleven `ON DELETE CASCADE` — survive as real, enforced, database-level constraints. The old ruling was correct: a *cross-database* move would have severed them. A name prefix severs nothing. **Say plainly that the single-database decision is what unlocked this, and in the same breath that unifying the catalogues buys simplicity now and costs separability later** — three foreign keys that cross nothing today would cross a server boundary if Helix ever moves. *Architect.*

**D23 · Accept that a model needs one recorded retention decision** before it may serve content-classed prompts, and that AgentCore's UAT→PROD promotion and visibility elevation remain separate decisions — folded into one form and one approval request, but three or four ledgered decisions. *Client risk owner + product owner.*

**D24 · Rule on `business_user`**: collapse into `creator` with a display-only persona label (its permission list is byte-identical to `developer`'s), or register it as a distinct role. This blocks the Creator/Consumer rename. *AgentCore product owner.*

**D25 · Rule on the Reviewer/maker≠checker workflow change.** Under maker≠checker a Workspace Admin who requests a publish can no longer approve it. For a small department with one admin, either escalation to Super Admin becomes routine or a second Reviewer must be named. This is a real operational change. *Client platform owner.*

**D26 · Rule on multi-org identity**: one login with an org switcher, or one login per org. Helix Doc 02 mandates one identity per org; PwC may want one Entra tenant with an in-app switcher. This determines whether `cp.persons` is user-visible. *Client identity owner.*

**D27 · Accept that the control plane becomes a hard dependency of both products**, with the §9 degradation contract — permanent break-glass local auth, degraded refresh, HA — and a stated availability target. *Partner + delivery lead.*

**D27a · NEW — Ratify the revised degraded-mode contract.** L2 becomes a direct SQL read of `platform_` tables, above HTTP rather than below it; the duplicated projection tables are deleted; **catalogue reads with the control-plane service down are exact rather than stale, and carry no `X-Platform-Staleness` header**; what actually fails narrows to writes, token issuance and refresh, approvals and secret decryption. AgentCore reads over HTTP until Gate 8a. Ratify also the third grant category this creates, and whether the `platform_` read allow-list is one shared list or per-product — **per-product is the recommendation**, and CI must assert whichever is chosen. *Architect + delivery lead.*

**D28 · REVISED — Approve the S3 deployment shape**: one container, **two processes, one database on one server, two connection strings differing in their login role.** ~~two databases on one server~~ superseded. Two processes is unchanged and unweakened; the two-database requirement is replaced by conditions 1 to 3. The conformance test is rewritten: same `current_database()`, different `current_user`, no `SUPERUSER`/`BYPASSRLS`/`CREATEROLE`, owns no foreign object, and `permission denied` on the other products' tables. *Architect + infrastructure owner.*

**D29 · Decide the Redis key format against the actual cluster policy.** Cluster is on by default; if it is on in production, the byte-identical-key trick is unavailable and a one-off key-format cutover is required. *Infrastructure owner.*

**D30 · Rule on the MiCore / Motherson brand and commercial position.** `index.html` ships `<title>MiCore</title>`; the header imports `micore.svg` and `mothersonLogo.svg`; 37 i18n keys mention AgentCore/MiCore. No restyle PR may touch `src/assets/` before this is answered. *Partner + client commercial owner.*

---

## Open questions

**BLOCKING, and it sits above everything else on this page.** **What role does AgentCore connect to PostgreSQL as in production?** Run the §9.5 query. Until it is answered, condition 4 is unverified, the grant tests pass while proving nothing, and **no document in this set may claim the tenancy boundary is enforced**. Related and nearly as urgent: does AgentCore's runtime role *own* the 69 existing tables, or is ownership held elsewhere — which decides whether the Gate 0.5 ownership transfer is needed and how large it is.

**Sizing that cannot be inferred.** What is the Flexible Server tier and the configured `max_connections`? The now-shared connection budget — AgentCore's `(20 + 30 overflow) × ((cpu_count()*2)+1)` workers, plus the control plane, plus five Helix services — cannot be sized without it, and a Burstable tier would additionally disable the built-in PgBouncer. **Do not invent a number.** Is `ltree` permitted via the `azure.extensions` allowlist, and is the deployed `pgvector` ≥ 0.8? Both now land in AgentCore's own database rather than a separate one, which makes this a materially different change-advisory conversation from the one already filed.

**Catalogue unification, which must be ruled before the Gate 8 backfill and not during it.** Does the unified model catalogue carry the scalar `environment` column, the `environments` array (revision `e0f1a2b3c4d6`), or both? How many `model_registry` rows have `org_id IS NULL` — the answer decides whether the `NOT NULL` precondition is a formality or a data-cleanup exercise with a business decision attached, namely which org an orphaned row belongs to. Does AgentCore read `connector_catalogue` anywhere that assumes the AgentCore column shape rather than the richer Helix shape? The reverse-direction shadow trigger must be able to project every column AgentCore reads.

**Two smaller ones with named owners.** Advisory lock id `880412` for Helix is **proposed, not verified against anything** — confirm no other tenant of this database uses it, and check it in. And: are `package` and `product_release` to remain AgentCore-owned, or become `platform_package` / `platform_product_release`? All five database-backed services call `sync_packages_to_db()` at startup, wrapped in `try/except` so a `permission denied` is **caught, logged and non-fatal** — meaning a moved service silently stops updating its inventory, which is the worst kind of stop. Decide explicitly: a documented single-line grant exception now, asserted by the grant test so it cannot spread, or the table move at P1.

**Production configuration that must be read, not guessed.** `OBS_PROVISIONING_ENABLED` (default `"false"`; if true, a per-department Langfuse project holding prompt and completion **content** exists in production today with no stated retention policy — a compliance disclosure, not just a sequencing input). `PLATFORM_ROOT_EMAIL` and to whom it belongs. `AUTH_REDIS_SECURITY_KEYS_ENABLED` (default `"false"`, so token revocation is very likely **inert** today — meaning immediate revocation is a *new* guarantee the control plane introduces, and should be described to the client as such). `REDIS_CLUSTER_POLICY`. (The two former entries here — whether AgentCore's production role owns `public` or belongs to `azure_pg_admin`, and whether `ltree` is permitted — are **promoted to the blocking items at the head of this section** by the single-database ruling, and are not repeated.)

**Production measurements that decide whether a step is a footnote or a project.** Users with more than one active org membership. Users with **zero** active org memberships. Users whose scalar `role` disagrees with their membership `role_id`. Departments with `parent_dept_id IS NOT NULL` (if zero, the domain tier can be omitted at first cut and an entire derivation rule disappears). Catalogue rows with `org_id IS NULL`, and how many were created by a root user. Open approvals with `request_to == requested_by` — the size of the existing maker=checker control gap.

**Specification gaps that block work.** The five unnamed Gateway scopes (`decision:evaluate`, `rule:evaluate`, `metrics:read`, `ledger:read`, `feedback:write`) — no contract test can assert against a scope that has no name. `span_id`, absent from the entire Helix schema pack, gating the OBSERVE node. Whether any AgentCore extraction path emits per-field confidence (`ocr_extractor.py` does not), which determines whether confidence scoring is an AgentCore, a Helix or a joint responsibility.

**Commercial and product questions.** How the Azure OpenAI provider quota splits between the two products, and who owns the split — until answered, allocations default to 100% AgentCore, which is safe and useless. Whether AgentCore keeps dark mode after the restyle (it ships `class="dark"` by default with 424 `dark:` usages; PwC has no ratified dark palette). Whether a PwC digital design system already exists inside the firm — if it does, `@pwc/design-tokens` and `@pwc/ui` are a fallback rather than the proposal. Whether internationalisation is in scope for Helix at all; AgentCore ships 59 locales and 1,769 `t()` sites and Helix has no i18n statement.

**Operational unknowns.** Whether any production runbook or script calls `DELETE /cache/clear/all` unauthenticated. Whether any AgentCore consumer outside the React SPA depends on `POST /api/v1/users/` implicitly creating an organisation or department. Whether any production flow issues non-`SELECT` SQL through a connection — if so, it breaks the moment `permitted_operations` defaults to `{select}`. Whether the guardrails-service NeMo runtime is on the AgentCore hot path today; if it is, adopting Doc 17's tiering is a latency change, not just a schema change.
