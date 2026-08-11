# 01 · The As-Is Baseline — What Exists Today, Verified

**Context Helix is a 24-document, 189-table design specification with no implementation, sitting beside AgentCore (MiCore) — a fully-renamed Langflow fork carrying a very large bespoke enterprise layer that is genuinely running on Azure — and a proof-of-concept called Cortex/SemanticPlatform that contains roughly 544 lines of production-shaped intellectual property inside a hackathon shell. Those three things are the whole of the estate. This document is the reference baseline every subsequent decision is measured against, and it is deliberately unflattering: AgentCore has zero row-level security anywhere in its Python backend, its `super_admin` and `department_admin` roles are byte-identical 47-key permission lists, its `developer` and `business_user` roles are byte-identical 29-key lists, it has no product, entitlement or licence concept of any kind, its 188-revision Alembic chain actively deletes migration rows it does not recognise on every boot, its 31 CI workflows are dormant and contain no Azure deploy step, and neither a backend Dockerfile nor a single line of infrastructure-as-code exists in the checkout. On the Helix side, the executable SQL does not execute as shipped (five verified defects), three competing data models — 189, 191 and 48 tables — are in circulation with no ruling, and the two supplied PwC PDFs are not brand manuals. It has no Departments screen and no Organizations screen at all — both objects exist only as filter dropdowns and as a single `DELETE` route each — so the control plane is not replacing a capability there, it is supplying one. Everything below is cited to a file and, where it matters, a line. Where my own reading of the code differs from the discovery dossier, I have said so and given the command that produced the number: seven such corrections in §11, eleven more in §11.1. **This is an inventory of what exists, not a statement of what should be built — document 07 governs the target, and §12 lists the passages here whose *consequences* 07 overrides.**

---

## 1 · Provenance, and how to read this

This baseline is assembled from a 17-agent discovery pass over the AgentCore codebase at `C:\Users\durej\Downloads\Helix\agentcore`, the Helix design pack at `C:\Users\durej\Downloads\helixdocx\helixdocx`, the proof of concept at `C:\Users\durej\Downloads\SemanticPlatform`, and the formal PDF/PPTX artefacts. Nine dossier files were read in full (03, 05, 06, 07, 08, 09, 10, 11, 13) and every load-bearing count in this document was re-derived directly from the source tree rather than trusted from the dossier. Section 11 lists the seven places where my count differs from the discovery record, with the command that produced each.

Nothing under `agentcore\`, `helixdocx\` or `SemanticPlatform\` was created, edited or deleted. Verification was read-only: `grep`, `find`, `wc`, `stat` and one `ast.literal_eval` over `services/auth/permissions.py`.

**Read this document as an inventory, never as a target.** Since it was first written the client has lifted the constraint that AgentCore could not be modified — *"I never said we cannot modify or change anything in AgentCore. If needed we will change its schema, add / delete / modify tables, change the UI for common reusability"* — and **document 07, "The Target Architecture — One Platform, Two Products", now governs what happens to every object described below.** In particular, 07 rules that the shared concerns (identity, the scope tree, role bindings, sessions and token issuance, approvals, secrets, entitlement, catalogue governance, the ledger spine) **move out of AgentCore into a Platform Control Plane** on port 8007. *Two clauses that stood here are superseded and are corrected in place rather than quietly dropped.* The control plane **does not get its own `platform` database**: the client has ruled **one** PostgreSQL database, the existing production `agentcore` on the existing Azure Flexible Server, holding all three products namespaced by table-name prefix inside `public` — AgentCore keeps its 69 existing unprefixed names, platform takes `platform_`, Helix takes `helix_`, under four mandatory CI-tested conditions (separate version tables, `include_object` filters in all three `env.py` files, separate `MetaData()` per product, per-product `GRANT`/`REVOKE`). And **the catalogues *are* now physically moved and unified**, into `platform_model_registry`, `platform_mcp_servers` and `platform_connections`: the fourteen enforced foreign keys — eleven `ON DELETE CASCADE` — were severed by a *database* boundary and are severed by nothing at all by a *name prefix*, so the split that a database boundary forced is no longer necessary. The single-database decision is what unlocked that reversal. The cost is stated honestly and is not argued away: the tenancy boundary between products is now maintained by `GRANT` discipline plus three migration filters rather than enforced structurally by PostgreSQL, every new table needs its revoke, the filters are load-bearing forever, the blast radius spans all three products, and point-in-time recovery is all-or-nothing. **The governing text for both corrections is [07](07_Platform_Control_Plane.md) §2.2, §3.3 and §6.2.** Where anything below reads as a constraint on the design — "the no-break constraint forbids touching this file", "requirement 5 forbids editing AgentCore" — that framing is **superseded by 07 §1.2 and §1.3**: "nothing may break" now means *no regressions*, achieved by expand–dual-write–dual-read–prove–cut-over–contract, not by avoidance. The findings themselves stand; only their consequences changed. Section 12 lists the specific passages that 07 overrides.

Three framing facts belong at the top because they change how everything else reads.

First, **there is a plan of record on disk**: `C:\Users\durej\Downloads\SemanticPlatform\Overall_Project_Dev_Plan.xlsx`, five sheets, 106 measured engineer-days of development across four named engineers between 27 July and 28 August 2026, with production deployment and go-live on 4 September. That plan contains zero line items for frontend/design system, common login, product picker, AgentCore integration, PwC theming, data migration, security review or procurement. **The dates are recorded here as an as-is artefact, not as a live constraint:** the client has since said *"Leave the timeline aside. I need the perfect Product. Please make the plan best, not timeline sensitive."* Sizing in this set is therefore presented as dependency order and effort — see 07 §11 — and the 4 September date should not be quoted back as a deadline. The gap the number exposes is still real: 106 funded days against the scope in the next paragraph.

Second, **the specified scope is 223 screens** (8 green / 32 amber / 183 net-new; P0 39 · P1 90 · P2 67 · P3 27), sized at roughly 350–500 engineer-days for P0 alone and 2,000–3,000 for the full product. The plan funds 106.

Third, **neither supplied PwC PDF is a brand manual**. `playbook-pwc.pdf` is a 20-page PwC India thought-leadership report on agentic AI for CMOs; `pwc-template-design.pdf` is the 25-page PwC 29th Global CEO Survey. The only authoritative named PwC palette on this machine is the Office theme inside `C:\Users\durej\Downloads\helixdocx\helixdocx\CH_Architecture (1).pptx` → `ppt/theme/theme2.xml`: accent1 `#D04A02`, accent2 `#E0301E`, accent3 `#EB8C00`, accent4 `#FFB600`, accent5 `#DB536A`, accent6 `#7D7D7D`, dk2 `#2D2D2D`, lt2 `#F5F2EF`, font Arial. The real brand manual is not on this machine and must be obtained from PwC Brand.

---

## 2 · AgentCore — what it actually is

### 2.1 A fully-renamed Langflow fork plus a large bespoke enterprise layer

`agentcore\src\backend\base\agentcore` is a single monolithic FastAPI application (`pyproject` name `agentcore`, version `1.0.0`, `requires-python >=3.10,<3.13`, hatchling build). A repo-wide grep for `langflow` in any casing returns **zero files**, including in `src/backend/uv.lock`. The rename is complete. The structural fingerprints, however, are unambiguous and every one of them is still load-bearing:

| Fingerprint | Where |
|---|---|
| `src/backend/base/<pkg>` layout | the package root itself |
| `ServiceManager` / `ServiceFactory` / `ServiceType` enum DI | `services\manager.py`, `services\factory.py`, `services\schema.py` |
| `vertex_build` + `transaction` tables, `max_vertex_builds_to_keep` | `services\database\models\vertex_build\`, `services\settings\base.py:292-295` |
| `custom/code_parser`, `interface/components.py`, `components_path`, `bundle_urls` | `services\settings\base.py:206-209`, `interface\components.py:174-266` |
| `template/frontend_node/base` | `template\frontend_node\` |
| `initial_setup/STARTER_FOLDER_NAME`, `starter_projects` router | `api\starter_projects.py:6` |
| `POST /api/build/{agent_id}/vertices`, `get_and_cache_all_types_dict` | `api\build.py`, `api\chat.py` |
| Vestigial `/api/store` stub returning `{"has_api_key": false}` | `api\store.py:1-11` |

Langflow's "flow" has been renamed to "agent" (`api\agent.py`, `models\agent\`), "folder" to "project" — and `Folder` is now literally an alias, `Folder = Project` at `services\database\models\project\model.py:100` — and the graph engine has been swapped for `agentcore\graph_langgraph` on LangGraph 1.x.

Bolted on top of that fork is a genuinely large bespoke product: organisation/department multi-tenancy, a UAT→PROD approval/publish/release pipeline, five catalogues (model, MCP, connector, guardrails, vector-DB), Langfuse-backed observability with per-tenant provisioning, an evaluation subsystem, HITL, cost limits, Teams/Outlook/SharePoint connectors, and the "MiBuddy" orchestrator chat product. This is not a thin skin. `api\evaluation.py` alone is 249,912 bytes.

**The Motherson dimension.** AgentCore is branded MiCore and the branding is not a theme variable: `src\frontend\index.html:20` is `<title>MiCore</title>`; `src\frontend\src\components\core\appHeaderComponent\index.tsx:22-23` imports `micore.svg` and `mothersonLogo.svg`; `src\frontend\src\customization\utils\urls.ts:2` and `config-constants.ts:11` both return `https://www.motherson.com/`; the support page carries `MiCore.support@motherson.com`; and `services\mibuddy\system_prompts.py:102` opens a literal `if company_name.lower() == "motherson":` branch carrying hard-coded corporate facts. Motherson is also a named Helix target account (Adoption.md §5, workflows 29 and 30). Requirement 6 (PwC theme) and the MiCore brand are in direct tension, and ownership of the MiCore name and Motherson marks is unknown — it must be obtained from the client's commercial owner.

### 2.2 Bootstrap and middleware order

`main.py::create_app()` is the app factory (`main.py:255-266`). `FastAPI(title="AgentCore", version=get_version_info()["version"], lifespan=get_lifespan(...))`.

Lifespan startup, in order (`main.py:129-198`):

1. `configure(async_file=True)` — loguru logging
2. `initialize_services(fix_migration=...)` → settings → cache (Redis connect probe; `CACHE_STRICT_STARTUP` default `"true"` decides between raising `ConnectionError` and silently swapping in `AsyncInMemoryCache` and mutating `settings.cache_type = "async"`, at `services\utils.py:126-151`) → `initialize_database()` → Alembic migrations → `clean_transactions` / `clean_vertex_builds` → `PermissionCacheService` + `UserCacheService`
3. `sync_packages_to_db()`
4. `setup_llm_caching()`
5. `get_and_cache_all_types_dict()`
6. telemetry start → JobQueue start → RabbitMQ start (best-effort) → Scheduler + Trigger start with `load_active_schedules()` / `load_active_monitors()` → LTM start (best-effort)

Shutdown does `teardown_services()` with a 10 s timeout, temp-dir cleanup, OTel flush, loguru flush.

Middleware, **in add order** — this matters because the outermost is added first:

1. A `@app.middleware("http")` correlation-logging middleware (`main.py:268-332`) that **decodes the JWT payload without verifying the signature** (`_decode_jwt_payload_unverified`) to pull `sub`/`oid` into log context, for the Authorization header and any cookie whose name contains `token`.
2. `ContentSizeLimitMiddleware` (`middleware.py:12-58`) — raw ASGI, reads `settings.max_file_size_upload` (default 1024 MB) via `get_settings_service()` on **every** `receive()`.
3. `CORSMiddleware` (`main.py:352-364`) — origins from `CORS_ALLOWED_ORIGINS` → `CORS_ALLOW_ORIGIN` → `LOCALHOST_FRONTEND_ORIGIN` → literal `http://localhost:3000`, split on `[;,]`, `allow_credentials=True`, methods and headers `*`.
4. `SlowAPIMiddleware` + a `slowapi` `Limiter` keyed Authorization header → `access_token_ag` cookie → remote IP, `default_limits=["60/minute"]` (`rate_limit.py:8-21`).
5. `QueryStringFlattenMiddleware` — splits comma-separated query values.
6. `BoundaryCheckMiddleware` — validates multipart boundaries, only for `/api/files/upload`.

Then routers, a `/ready` probe gated on a module-global `_app_ready`, a catch-all exception handler recording a Prometheus error metric, optional OTel tracing and Prometheus metrics, and `add_pagination(app)`.

There is **no `StaticFiles` mount** — the React frontend is served separately by nginx (`src\frontend\nginx.conf`). There is **no global auth middleware**; unprotected routes are unprotected.

### 2.3 The API surface — ~50 routers, lopsided beyond belief

`api\router.py` declares `router = APIRouter(prefix="/api")` and makes **51 `include_router(...)` calls**, of which `approvals_router` appears twice (lines 62 and 85) — a real double registration. So **50 distinct routers**. `main.py:465-468` additionally mounts `health_check_router`, `log_router` and `openai_compat_router` at the root, outside `/api`.

There are 63 files in `api/`; 53 declare an `APIRouter(`. The rest are support modules — including `api\hub_auth.py`, which is never registered and only exports `verify_hub_request()`, and `api\callback.py`, which imports a non-existent `get_socket_service` from `services\deps` and is therefore unimportable dead code.

Route volume is extraordinarily lopsided (verified with `stat` + a regex over `^@router\.(get|post|put|patch|delete)`):

| Module | Bytes | Routes |
|---|---:|---:|
| `evaluation.py` | 249,912 | 25 |
| `orchestrator.py` | 167,256 | 20 |
| `publish.py` | 138,514 | 17 |
| `approvals.py` | 114,699 | 16 |
| `users.py` | 100,360 | 12 |
| `control_panel.py` | 80,024 | 7 |
| `connector_catalogue.py` | 63,360 | 11 |
| `model_registry.py` | 60,913 | 11 |
| `dashboard.py` | 58,937 | 17 |
| `endpoints.py` | 57,567 | 7 |

Ten files carry 143 routes and roughly 1.05 MB of source. The remaining forty routers share the rest. Anything that must be understood before integration should start with `model_registry.py` and `mcp_registry.py`; anything in `evaluation.py`, `orchestrator.py` or `publish.py` should be treated as call-only, never import.

The one clean structural precedent in the codebase is `api\observability\__init__.py:26-37`: a package-level `APIRouter(prefix="/observability", dependencies=[Depends(PermissionChecker(["view_observability_page"]))])` including six sub-routers. That is the pattern Helix should mirror.

### 2.4 The DI container — enum-driven, global, and 16 ServiceTypes

`services\manager.py` holds a module-global singleton `service_manager = ServiceManager()`. Registration is **enum-driven, not plugin-driven**: `get_factories()` iterates `ServiceType` and `importlib.import_module(f"agentcore.services.{name}.factory")`, taking the first `ServiceFactory` subclass found and silently skipping `ModuleNotFoundError`. `ServiceFactory.__init__` infers its dependency list from `create()`'s type hints via `get_type_hints` against `import_all_services_into_a_dict()`, which imports `agentcore.services.{name}.service` for every `ServiceType` and **raises `RuntimeError` if any one fails to import**.

`services\schema.py` defines exactly **16** enum members: `AUTH_SERVICE`, `CACHE_SERVICE`, `SHARED_COMPONENT_CACHE_SERVICE`, `SETTINGS_SERVICE`, `DATABASE_SERVICE`, `CHAT_SERVICE`, `SESSION_SERVICE`, `STORAGE_SERVICE`, `TRACING_SERVICE`, `TELEMETRY_SERVICE`, `JOB_QUEUE_SERVICE`, `TEAMS_SERVICE`, `SCHEDULER_SERVICE`, `TRIGGER_SERVICE`, `LTM_SERVICE`, `RABBITMQ_SERVICE`. (The discovery dossier says 17 and then lists 16; 16 is correct — see §11.)

Adding a service therefore requires **editing `services/schema.py`**, which is exactly the file the no-break constraint forbids touching. Two latent defects sit in this layer: `services\factory.py:22-23` uses `raise self.service_class(...)` instead of `return` (never hit, because every concrete factory overrides `create`), and `services\deps.py:189-190` contains an orphaned `return get_service(ServiceType.TASK_SERVICE, TaskServiceFactory())` referencing an enum member that no longer exists.

Many things called "services" are not `ServiceType` at all — they are plain modules or HTTP clients: `model_service_client.py` (43 KB), `mcp_service_client.py`, `guardrail_service_client.py`, `pinecone_service_client.py`, `graph_rag_service_client.py`, `semantic_search.py`, `git_manifest.py`, plus the subpackages `auth/`, `permissions/`, `observability/`, `guardrails/`, `mcp_security/`, `mibuddy/`, `sharepoint/`, `outlook/`, `notifications/`, `a2a/`.

### 2.5 Settings, environment and the Key Vault fail-fast path

Configuration is pydantic-settings: `Settings(BaseSettings)` in `services\settings\base.py` (~180 fields, `env_prefix=""`, `extra="ignore"`, a custom `MyCustomSource(EnvSettingsSource)` for comma-separated lists) and `AuthSettings(BaseSettings)` in `services\settings\auth.py` (`env_prefix="AGENTCORE_"`). Both call `load_dotenv(find_dotenv(), override=True)` **at import time**, and so do `main.py`, `deps.py`, `services\utils.py` and `alembic\env.py`. A stray `.env` anywhere up the directory tree silently overrides the real process environment. That is a monorepo landmine.

`SettingsService.initialize()` first calls `resolve_backend_secrets_from_key_vault()` (`services\settings\key_vault.py:69-138`). When `AGENTCORE_KEY_VAULT_URL` is set this is **all-or-nothing**: 14 required `AGENTCORE_KEY_VAULT_*_SECRET_NAME` variables must each be set and resolvable (`DATABASE_URL`, `AGENTCORE_SECRET_KEY`, `AZURE_CLIENT_SECRET`, five `*_SERVICE_API_KEY`s, `GITHUB_TOKEN`, `ADO_TOKEN`, `NEO4J_PASSWORD`, `LTM_EMBEDDING_API_KEY`, `LTM_PINECONE_API_KEY`, `AGENTCORE_INTERNAL_SECRET`) or startup raises `RuntimeError`. Nine more are optional. `KeyVaultSecretStore` uses `DefaultAzureCredential(exclude_environment_credential=True, exclude_interactive_browser_credential=True)` with `retry_total=5` and a `TTLCache(maxsize=512, ttl=600)`.

Several `Settings` fields call `os.getenv()` with **no default at class-definition time** — `redis_host`, `redis_port`, `redis_ssl`, `cache_expire`, `redis_cache_expire`, `host` (from `LOCALHOST_HOST`), `port` (from `BACKEND_PORT`), `telemetry_base_url` (`services\settings\base.py:121-131, 259, 266-268`). A missing variable yields `None` and a pydantic validation error at import. AgentCore's environment surface must be treated as **frozen**: Helix uses disjoint `HELIX_*` names and `helix-*` Key Vault secrets, never repurposed `REDIS_*`, `DATABASE_URL` or `AZURE_STORAGE_*`.

`database_url` is mandatory: the validator raises `"No DATABASE_URL environment variable set. PostgreSQL is required."` (`services\settings\base.py:596-601`) and `postgresql://`/`postgres://` is rewritten to `postgresql+psycopg://`.

There is **no `.env` or `.env.example`** anywhere in the repo — env-var knowledge is only recoverable from code and from `scripts\keyvault_master.env`, which is a committed plaintext file containing live-looking Pinecone, Neo4j, Azure AI Search, Grafana, Azure DevOps PAT, CloudAMQP and Fernet credentials.

---

## 3 · AgentCore data layer

### 3.1 ORM, tables and the honest tenancy finding

SQLModel **0.0.22** (pinned, `src\backend\pyproject.toml:22`) on SQLAlchemy 2.0.38+ async with psycopg3. Every persisted class is `class X(SQLModel, table=True)` and therefore lands in the **process-global `sqlmodel.SQLModel.metadata`** singleton. There is no private `MetaData()` anywhere.

I counted **69 `table=True` classes** across `services\database\models\*/model.py`. Of these, **61 declare an explicit `__tablename__`**; the remaining eight (`agent`, `department`, `evaluator`, `file`, `organization`, `permission`, `role`, `user`) rely on SQLModel's default class-name mapping. The figure "61 tables" that circulates in the reconciliation layer is the count of *explicitly named* tables and undercounts the physical set by exactly those eight — which happen to be the eight that matter most for a shared identity story.

Twenty-two native Postgres ENUM types are created in the `public` namespace (`org_tier_enum`, `dept_status_enum`, `kb_visibility_enum`, `lifecycle_status_enum`, …). Those are a name-collision surface for Helix in the same way table names are.

**Tenancy is 100% application-layer.** A repo-wide grep of the entire Python backend for `ROW LEVEL SECURITY`, `CREATE POLICY`, `set_config` and `current_setting` returns **zero files**. Verified independently:

```
grep -ril "row level security|current_setting|set_config|CREATE POLICY" src/backend --include=*.py  →  0
```

The hierarchy is `organization` → `department` (self-referencing via `parent_dept_id`) → `project` → `agent`. There is no `workspace` and no `tenant_id`. The tenant discriminators are the pair `org_id`/`dept_id`, present on roughly 40 of the 69 tables and **nullable almost everywhere** — nothing at the database level prevents an orphan row. Composite integrity exists in exactly two places: `department` carries `UniqueConstraint("org_id","id")` so that `project` (`project\model.py:51-58`) and `user_department_membership` (`user_department_membership\model.py:30-34`) can hang composite foreign keys off it.

Enforcement is per-endpoint Python. `api\model_registry.py:639-730` fetches **every** model over HTTP from model-service and filters visibility in a Python `for` loop — not a SQL `WHERE`. `role == "root"` short-circuits to see everything. The same `_get_scope_memberships()` / `_resolve_user_primary_dept()` helpers are copy-pasted into `api\mcp_registry.py`.

Cross-department sharing uses a JSON/JSONB array column `public_dept_ids` on `model_registry`, `mcp_registry`, `knowledge_base`, `guardrail_catalogue`, `connector_catalogue`, `dataset` and `model_approval_request` — arrays of UUIDs, so no referential integrity.

There is also a physical UAT/PROD table split rather than an environment column: `conversation` / `conversation_uat` / `conversation_prod`, `transaction` / `transaction_uat` / `transaction_prod`, `agent_deployment_uat` / `agent_deployment_prod`, `control_panel_uat`.

**No column self-maintains its own `updated_at`.** A grep for `onupdate` across the whole of `services\database\models\` returns **zero matches**:

```
grep -rn "onupdate" src/backend/base/agentcore/services/database/models/ | wc -l   →  0
```

Every `updated_at` in AgentCore is set imperatively by whichever handler happens to remember, and `datetime.now(timezone.utc)` is a `default_factory` at insert, not a SQLAlchemy `onupdate` hook. The consequence is entirely practical and belongs in the baseline rather than in a design note: **no incremental, `updated_at`-windowed reconciliation over AgentCore tables can be trusted.** Anything that must prove two copies of a row agree has to do a full-table checksum, which is exactly the mechanism 07 §6.4 specifies for the six denormalised user columns once they become projection-maintained.

### 3.2 Alembic — 188 revisions and three genuinely hostile behaviours

`alembic\versions\` contains **188 revision files** (verified). The graph resolves to one head (`20260511_guardrail_versioning`), four bases, 39 merge revisions and three existing branch labels. Four incompatible filename conventions coexist. `alembic\env.py` mutates the **global** `SQLModel.metadata.naming_convention`, uses `SQLModel.metadata` as `target_metadata`, and wraps every run in `SET LOCAL lock_timeout='60s'` plus `pg_advisory_xact_lock(112233)`. It sets **no** `version_table`, **no** `version_table_schema`, **no** `include_schemas`, **no** `include_object`.

Both `alembic.ini` files on disk are dead config at runtime: `services\database\service.py:266-270` builds `Config(stdout=buffer)` with no ini path and sets only `script_location` and `sqlalchemy.url`.

Three behaviours make a shared migration chain unsurvivable, and all three are in the boot path:

1. **`services\database\service.py:326-350`** — on every startup, a sync engine is opened, all rows of `alembic_version` are read, and any `version_num` not present in AgentCore's own `ScriptDirectory.walk_revisions()` is **`DELETE`d**, inside a bare `except` that logs at debug level.
2. **`services\database\utils.py:41-54`** — `initialize_database()` executes `DROP TABLE alembic_version` outright when a `CommandError` contains `"overlaps with other requested revisions"` or `"Can't locate revision identified by"`.
3. **`command.upgrade(cfg, "heads")` and `command.stamp(cfg, "heads")` — plural** — at `service.py:240, 252, 289, 296, 369, 375`. Any foreign head visible in the same version table would be executed or stamped by AgentCore's boot.

Additionally, `_create_db_and_tables` (`service.py:417-461`) iterates the entire shared `SQLModel.metadata.sorted_tables` and calls `table.create(connection, checkfirst=True)` for each, and startup runs `command.check(alembic_cfg)` twice — so a stray Helix model in the shared metadata would either be auto-created outside Helix's migrations or hard-fail AgentCore's boot with `"There's a mismatch between the models and the database"`.

Pooling defaults: `pool_size=20`, `max_overflow=30`, `pool_timeout=30`, `pool_pre_ping=True`, `pool_recycle=1800` (`services\settings\base.py:83-110`) — 50 connections per worker, with `(cpu_count()*2)+1` uvicorn workers by default.

**No non-public schema is used anywhere** (every `op.batch_alter_table(..., schema=None)`; no `CREATE SCHEMA`; no `search_path` manipulation) and **no Postgres extension is installed by the codebase** — zero `CREATE EXTENSION`, no pgvector, no `ltree`, no `citext`. UUID PKs are generated client-side via `default_factory=uuid4`. This matters directly: the Helix schema pack unconditionally creates six extensions (`pgcrypto, citext, ltree, vector, btree_gin, pg_trgm` at `schema\00_conventions.sql:11-16`), and on Azure Flexible Server `vector` and `ltree` require an `azure.extensions` allowlist change — a server-parameter change on the server AgentCore runs on.

---

## 4 · AgentCore identity and RBAC

### 4.1 Two auth paths, one locally-minted HS256 token

There are exactly two interactive authentication paths and both terminate in the same token:

- `POST /api/login` — OAuth2 password form, bcrypt via passlib, rate-limited `10/minute`.
- `POST /api/azure/sso` — the frontend does an MSAL `loginPopup` (`@azure/msal-browser`, `src\frontend\src\authConfig.js`), posts the raw `idToken`, and the backend verifies it against `https://login.microsoftonline.com/common/discovery/v2.0/keys` with `audience=AZURE_CLIENT_ID`, `issuer=https://login.microsoftonline.com/{AZURE_TENANT_ID}/v2.0`, `algorithms=["RS256"]` (`api\login.py:223-252`). **This endpoint has no rate limit.**

The client's stated position is that Entra ID exists but is not yet wired to AgentCore. That is not what the code says. **AgentCore already performs full MSAL id-token verification against the Microsoft JWKS endpoint today.** It is materially closer to Entra-native than the client believes, and the discovery of `POST /api/azure/sso` should be reported back explicitly, because it changes the cost of the common-login workstream.

After either path the backend mints **its own** tokens via `create_user_tokens()` and sets three cookies: `access_token_ag` (HttpOnly defaults to **False** — readable by JS), `refresh_token_ag` (HttpOnly true), `apikey_tkn_ag`. `COOKIE_DOMAIN` defaults to `None` (host-only).

The JWT payload is exactly `{"sub": str(user_id), "type": "access"|"refresh"|"api_key", "exp": <datetime>, "iat": <int>}` (`services\auth\utils.py:289-302, 429-438`). **No role, no permissions, no org, no department, no product, no `jti`, no `iss`, no `aud`.** Library is `python-jose`, algorithm HS256, secret is a single symmetric `SECRET_KEY` persisted to `{CONFIG_DIR}/secret_key`. Default lifetimes 3600 s / 604800 s, overridden at request time from the `timeout_settings` table.

That same `SECRET_KEY` also derives the Fernet key encrypting stored API keys (`services\auth\utils.py:541-593`). Rotating it breaks every session **and** every encrypted secret simultaneously.

SSO auto-provisions unknown users with `role="consumer"`, a random 32-byte password, and `is_active=AuthSettings.NEW_USER_IS_ACTIVE`, which **defaults to True** — any tenant user can self-provision an active account. `PLATFORM_ROOT_EMAIL` promotes a matching SSO email to `role='root'` + `is_superuser=True` on every login.

User-facing API-key authentication is **disabled**: `api_key_security()` and `ws_api_key_security()` unconditionally raise 403 (`services\auth\utils.py:103-122`). Agent API keys are live (`agk_` prefix, SHA-256 hash, scoped to `(agent_id, deployment_id, version, environment)`). A service-to-service escape hatch exists and is blunt: `_validate_service_api_key()` compares `x-api-key` to `settings.backend_service_api_key` and returns a **synthetic non-persisted `User(id=00000000-0000-0000-0000-000000000000, username='__region_gateway_service__', role='root', is_superuser=True)`**. Helix must never be given that key.

### 4.2 Seven roles, and two pairs that are indistinguishable

Roles are a plain `varchar(50)` string column `user.role` (default `"developer"`), and also rows in a `role` table joined to `permission` through `role_permission`. The canonical runtime matrix is the hard-coded `ROLE_PERMISSIONS` dict in `services\auth\permissions.py`. I parsed it with `ast.literal_eval` rather than counting by eye:

| Role | Permission keys | Note |
|---|---:|---|
| `root` | 48 | adds `publish_release` + `view_access_control_page`; omits `request_packages` |
| `super_admin` | 47 | |
| `department_admin` | 47 | **set-identical to `super_admin`** |
| `developer` | 29 | |
| `business_user` | 29 | **set-identical to `developer`** |
| `leader_executive` | 1 | `view_dashboard` only |
| `consumer` | 4 | `view_published_agents`, `view_registry_agent`, `view_orchastration_page`, `interact_agents` |

51 distinct permission keys appear across the whole matrix. `PERMISSION_ALIASES` has **48** entries; `ROLE_ALIASES` is an **empty dict**, so role identity is the exact literal string after `normalize_role()` lowercases, strips and converts spaces/hyphens to underscores.

The two identical pairs are the single most important RBAC finding for requirement 4. `department_admin` — the role the client wants mapped to Helix's Workspace Admin — is, in permissions, indistinguishable from `super_admin`: **47 keys each, and the two sets are equal, not merely equinumerous.** AgentCore cannot tell them apart by permission at all. Whatever scoping separates them lives entirely in Python (`_require_single_department_for_admin()`, `_get_scope_memberships()`), not in the permission matrix. A mapping table that says "AgentCore Department Admin ≈ Helix Workspace Admin" is therefore mapping a *label*, not a capability set, and that must be said out loud to the client. (The figure **47** is re-confirmed against `ROLE_PERMISSIONS` by AST parse; **46** circulates in the discovery record and in earlier drafts of documents 00, 03 and 04, and is wrong. See §11 row 3.)

`root` bypasses the join entirely: `get_permissions_for_role('root')` reads `select(Permission.key)` — **every row of the `permission` table**, with no `product`, `org` or any other filter — and merges it with the in-code `ROLE_PERMISSIONS["root"]` list before expanding aliases (`permissions.py:453-462`). The moment Helix inserts its permission keys into a shared `permission` table, every AgentCore root user's list silently gains them. 07 §6.3 step 6 closes this by namespacing every migrated key `agentcore.<key>` and constraining the root union to `WHERE product = 'agentcore'`, which preserves today's behaviour exactly while making it safe against Helix keys.

**And `root` is an *in-tenant* superuser, not a platform operator.** This is the correction that matters most for the shared-identity story, because the two products use the same word for opposite designs. When a `root` user creates an organisation through `POST /api/v1/users/`, the handler writes an org membership row **for root itself** into `user_organization_membership`, with the `root` role entity:

```python
# api/users.py — the creator_role == "root" branch
root_role = await _get_role_entity(session, "root")
await _ensure_org_membership(
    session, user_id=current_user.id, org_id=org.id,
    role_id=root_role.id, actor_user_id=current_user.id,
)
```

So AgentCore's root accumulates a membership in every tenant it ever provisions, holds the union of every permission row, and is a first-class row in the tenant graph. Helix's Root sits **outside** the org model entirely — `platform_operators`, holding no binding and structurally unable to read tenant content. `root` is also **not a role in the sense the rest of the model uses it**: it never reaches `_get_permissions_for_role_db()`, and authority flows from a literal string comparison — the literal `"root"` appears **231 times across 58 Python files**, of which 11 are direct `normalize_role(...) == "root"` short-circuits (`normalize_role(` itself has 143 call sites). Do not present these as the same identity, and do not migrate one into the other without the deliberate `break_glass` design in 07 §6.2.

Effective permissions are cached in Redis under `role:{PERMISSION_VERSION}:{role}` with `PERMISSION_VERSION = "v22"` (`permissions.py:369`), with `"__none__"` as the empty sentinel.

### 4.3 Enforcement is inconsistent, and there is no product dimension

Three overlapping mechanisms:

- `PermissionChecker([...])` as a FastAPI dependency (`services\auth\decorators.py:9-54`) — used in **6 of 50 routers**: `orchestrator.py` (11), `users.py` (10), `roles.py` (9), `organizations.py` (2), `observability_provisioning.py` (2), `departments.py` (2). It also contains five `print()` statements leaking usernames, roles and full permission lists to stdout.
- `CurrentActiveUser` — authentication only — in roughly 40 routers, with per-handler inline `normalize_role(current_user.role) == "root"` comparisons doing the actual authorisation.
- Frontend guards in `src\frontend\src\components\authorization\`, hydrated from `GET /api/users/whoami`.

`require_permission()` in `services\auth\utils.py:65-74` and `verify_permissions()` in `decorators.py:58-71` are **dead code with zero call sites**. Note also that `services\permissions\` is *not* the RBAC package — it is Microsoft Graph OAuth scope checking for the Outlook/SharePoint/Teams connectors.

**There is no product, entitlement, licence or subscription concept anywhere.** An exhaustive grep for `entitlement|licence|license_|subscription|product_code|feature_flag` returns no user-, org- or role-level construct. `Organization.tier: OrgTierEnum(free|standard|enterprise)` is declared and migrated but **never read anywhere in the codebase** — the only proto-licence field, and it is dead. Backend `FeatureFlags` has exactly one global boolean (`mvp_components`); frontend `customization/feature-flags.ts` is 19 hard-coded compile-time booleans. `product_release` is version metadata, not entitlement.

Role names are globally unique (`UniqueConstraint("name", name="uq_role_name")`), so a Helix `workspace_admin` and an AgentCore role would share one namespace unless a `product` column is added — and `_get_permissions_for_role_db()` queries `WHERE Role.name == role` with no product filter, so that query would have to change in the same migration.

One useful asset: `DefaultLandingRedirect()` in `src\frontend\src\routes.tsx:63-99` already picks a landing page from the permission list. That is the exact insertion point for a product picker.

### 4.4 Deletion is hard, and it is driven by three runtime metadata scans

This subsection exists because earlier drafts across this set described AgentCore's deletion machinery loosely, and it is load-bearing: 07 §6.1 item 0.4 makes fixing it a **hard prerequisite** for adding `user.org_id`, with no flag and no exception.

**Users are hard-deleted.** `api\users.py:1021` is `await session.delete(target_user)` — a physical row deletion, preceded by `_hard_delete_user_dependencies()` and `_hard_delete_user_assets()`. There is no tombstone and no `deleted_at` on `user`. `services\auth\soft_delete.py` exists and defines `soft_delete_user_hierarchy()` at line 89, but a repo-wide grep finds **zero importers** — it is dead code. (The identifiers `soft_deleted` / `is_reusing_soft_deleted` in `api\users.py` refer to a *reuse* branch keyed on inactive rows, not to that module.) Anything that assumes a deleted AgentCore user leaves a resolvable identity behind is wrong today.

**`services\auth\hard_delete.py` performs three separate runtime scans of `SQLModel.metadata`, not one.** None of the three has a checked-in target list, and all three widen automatically the moment a new table or column appears:

| # | Function | Scan | What it then issues |
|---|---|---|---|
| 1 | `_delete_org_scoped_rows` (`:18-23`) | every table in `SQLModel.metadata.sorted_tables` carrying an `org_id` column | `delete(table).where(table.c.org_id == org_id)`, in reverse dependency order, skipping `organization` itself |
| 2 | `_delete_department_scoped_rows` (`:26-31`) | every table carrying a `department_id` column | `delete(table).where(table.c.department_id == department_id)`, skipping `department` |
| 3 | `hard_delete_user` (`:73-86`) | every table, inspecting **every column's `foreign_keys`** for one pointing at `user.id` | nullable FK → `UPDATE … SET col = NULL`; **non-nullable FK → `DELETE` the whole row** |

**`hard_delete_organization` is filtered, and the "unfiltered delete" characterisation that appears in earlier text is wrong.** The scan chooses *which tables* to touch dynamically; the `DELETE` it issues against each is always `WHERE org_id = :org_id`. The hazard is not that it deletes everything — it is that **the set of tables it deletes from is decided at runtime rather than checked in**, so a schema change silently changes the blast radius with no code review and no test. That is precisely why 07 §6.1 requires all three scans be replaced by explicit checked-in lists plus a CI test that recomputes each scan and fails when a table appears that is in neither the list nor an explicit `EXCLUDED` set.

Two second-order facts complete the picture. `hard_delete_user` first walks `Organization.owner_user_id` and `Department.admin_user_id`, cascading into `hard_delete_organization` / `hard_delete_department` for anything the user owns or administers — so deleting one person can destroy a tenant. And both org and department deletion skip `root` (department deletion additionally skips `super_admin`) when cascading into member users, which is the only protection any of this has.

---

## 5 · AgentCore catalogues and microservices

The "catalogues" are not one thing. They are three structurally different patterns on **one shared PostgreSQL database**.

**Pattern A — microservice owns CRUD, secrets and execution; the backend is an RBAC-enforcing proxy.** Model, MCP and guardrails.

**Pattern B — no microservice at all; CRUD, Key Vault writes and connection tests live inside the AgentCore backend process.** Connector and vector-DB.

**Pattern C — no catalogue table for the asset; Langfuse is the store.** Observability and evaluation.

### 5.1 What each catalogue can and cannot express

| Catalogue | Table | Can express | Cannot express |
|---|---|---|---|
| **Model** | `model_registry` | provider (8: openai, azure, anthropic, google, google_vertex, google_genai_vertex, groq, openai_compatible), `model_type` llm\|embedding, `base_url`, `api_key_secret_ref` → Key Vault, `environment(s)` uat\|prod, `org_id`/`dept_id`/`public_dept_ids`, `visibility_scope` private\|department\|organization, `approval_status` + reviewer fields, `provider_config`/`capabilities`/`default_params`/`show_in`, `rate_limit_rpm`/`rate_limit_tpm`, `source_model_id` lineage | Helix's task slots (`ontology.authoring`, `doc.extraction`, `answer.synthesis`, `eval.judge`, `embedding`, `voice.interpretation`), per-workspace budgets, judge-independence, residency/data-processing class, ordered fallback chains |
| **MCP** | `mcp_registry` | `server_name` (unique), `mode` ∈ {`sse`,`stdio`} only, `deployment_env`, `url`/`command`/`args`, `env_vars_secret_ref`/`headers_secret_ref`, visibility + `public_scope` + `public_dept_ids` + `shared_user_ids`, approval fields, `tools_count`/`tools_checked_at`/`tools_snapshot` | **a pinned `manifest_hash`** — so Doc 08's "auto-drop to needs-re-approval when the tool list changes" is not implementable against this table today; streamable-HTTP transport; any OAuth flow |
| **Connector** | `connector_catalogue` | exactly 7 providers — `postgresql, oracle, sqlserver, mysql, azure_blob, sharepoint, outlook`; `host`/`port`/`database_name`/`schema_name`/`username`/`password_secret_name` → Key Vault; `ssl_enabled`; `tables_metadata`; visibility fields | **any approval at all** — the table has no `approval_status`, no `requested_by`, no `reviewed_by`; and anything at volume — there is **no connector microservice**, `psycopg2`/`oracledb` connections are opened inside the AgentCore web process (`api\connector_catalogue.py:670-690`) |
| **Guardrails** | `guardrail_catalogue` + `guardrail_version` + `guardrail_execution_log` | framework `nemo\|arize`, FK to `model_registry.id`, `runtime_config` as a NeMo config bundle (`config_yml`, `rails_co`, `prompts_yml`, `files{}`), frozen PROD version snapshots | anything without a model-catalogue row — consuming guardrails pulls in the model catalogue as a hard dependency |
| **Vector DB** | `vector_db_catalogue` | provider/deployment/dimensions/index_type/namespace, uat\|prod, `source_entry_id` lineage, migration status | non-Pinecone semantics |

Three column-level facts in that table were stated imprecisely in earlier drafts across this set, and each one changes a migration step, so they are set out here in full.

**`model_registry` has no `status` column at all.** The only lifecycle-shaped column on the table is `approval_status` (`model_registry\model.py:71`, with `ModelApprovalStatus` defaulting to `APPROVED` on the read and create schemas at `:137`, `:170`, `:201`), alongside the boolean `is_active`. A grep for `status` in that model file returns `approval_status` and nothing else. Any plan that says "backfill `status = 'deprecated'`" is targeting a column that does not exist — and neither substitute is neutral: setting `is_active = False` hides the row from **everyone including root**, and setting `approval_status = 'pending'` pushes it into the approval queue and changes who can see it (see the visibility evaluator below). Both are visible production changes. 07 §6.6 therefore rules that the backfill target must be a **new** `lifecycle_state` column.

**`mcp_registry.status` is already taken, and it means connection health, not lifecycle.** `mcp_registry\model.py:44` is `status: str = Field(default="disconnected", …)` — the vocabulary is `{connected, disconnected, error}`, written by `/probe`. `connector_catalogue.status` (`:38`) is the identical pattern with the identical default and an inline comment saying so. `guardrail_catalogue.status` (`:36`) defaults to `'active'` and is a third, different meaning again. So across the four catalogues 07 §6.6 governs — model, MCP, connector, guardrails — the word `status` carries **three different meanings on three tables and does not exist on the fourth**. The name a lifecycle column would naturally want is therefore unavailable everywhere it might have been used. This is why 07 §3.4 names the target column `lifecycle_state` and moves health to `platform_*_health_current` rather than reusing `status`.

**The root short-circuit in `_can_access_model` sits *above* the `org_id` gate, so NULL-org rows are fully root-visible.** The ordering is exact and it matters:

```python
# api/model_registry.py:343-352
def _can_access_model(row, current_user, org_ids, dept_pairs) -> bool:
    if _is_root_user(current_user):
        return True          # ← root returns before org_id is ever examined
    if not row.org_id:
        return False         # ← every non-root caller is refused a NULL-org row
    ...
```

The consequence is narrow but decisive for the catalogue migration: the reassuring claim that making `org_id` `NOT NULL` "removes nothing anyone can see" is **true for every role except root, and false for root** — which is exactly the population most likely to have created NULL-org test rows carrying live vault secret references. 07 §6.6 hangs three rules off this: NULL-org rows land in a reserved `__unassigned__` scope, `is_platform_global` is never a backfill default, and a test asserts the count of `is_platform_global = true` rows is zero immediately after the backfill.

Below the root line, `_can_access_model` is a five-branch, role-conditional, per-row evaluator, and it is the ACL any target schema must reproduce: `super_admin` sees any row in an org it belongs to; a **non-approved** row is visible only to `requested_by` or `request_to`; a **private** row is visible to a `department_admin` only when `row.dept_id` is in their memberships, and otherwise only to its creator; a **department** row matches on `row.dept_id` **or any element of** `public_dept_ids`; an **organization** row matches on `org_id`. A target policy of `org_id = current_org()` alone would make every credential-bearing row in an organisation readable by every user in it.

Critically, **model-service's `GET /v1/registry/models` applies no org/dept/visibility filter at all** — it returns every active row, and all tenancy filtering happens afterwards in the AgentCore backend. And `GET /v1/registry/models/{id}/config` returns the **decrypted** provider API key to anyone holding the static `x-api-key`. Neither path may be exposed to Helix.

There is also schema drift **already present**: model-service's local `ModelEnvironment` has an extra `TEST` member the backend rejects with HTTP 400, and its `create_model` does not persist `environments`, `source_model_id` or the `review_*` columns the backend writes.

`mcp_security` is *not* a microservice — it is a stateless 560-line rule engine at `services\mcp_security\risk_advisor.py` exposed at `POST /api/mcp/registry/analyze-risk`, flagging dangerous executables, untrusted npm scopes and `LD_PRELOAD`-class env keys. It is dependency-free and trivially liftable.

A second, legacy MCP surface still exists: `api\mcp_config.py` stores an `_mcp_servers.json` blob per user through blob storage at `/api/mcp/servers`. Treat it as frozen.

### 5.1a "Connectors" is misnamed — it is a data-source connection registry

This is the single most consequential naming error in the estate, and it ran through every earlier version of this document set. **`connector_catalogue` is not an agent-tool list.** Its physical columns, read directly off `services\database\models\connector_catalogue\model.py`, are:

```
id · org_id · dept_id · name · description · provider
host · port · database_name · schema_name · username
password_secret_name · ssl_enabled · provider_config
visibility · public_scope · shared_user_ids · public_dept_ids
status · tables_metadata · last_tested_at · is_custom
created_by/at · updated_by/at · published_by/at
```

Host, port, database name, schema name, username, a Key Vault reference to a password, a TLS flag and a cached `tables_metadata` schema snapshot. The provider set is partitioned in `api\connector_catalogue.py:24-26` as `DB_PROVIDERS = {postgresql, oracle, sqlserver, mysql}`, `STORAGE_PROVIDERS = {azure_blob, sharepoint}` and `EMAIL_PROVIDERS = {outlook}` — seven in total, with `outlook` gated in the UI behind `ENABLE_OUTLOOK_CONNECTOR` (`pages\ConnectorsCatalogue\index.tsx:1030`).

That is, precisely and without strain, **the same object as Helix's `connections`**: a per-tenant registry of credentialled data-source connection instances. It is genuinely shared — but it is shared at **one level of three**. Helix splits the domain into `connector_definitions` (a global driver/manifest/version/certification shelf with no `org_id`), `connector_installs` (per-org adoption) and `connections` (per-org instance). AgentCore has only the third. The first two are **net-new**, not a merge, and Context Pulse — `cdc_slots`, `change_events`, `capture_watermarks`, `sync_schedules`, `sync_runs`, `derivation_jobs`, `freshness_slos`, `schema_drift_events`, `gateway_agents` — is not shared at all; AgentCore has no equivalent for any of it.

Two consequences follow, both ruled in 07 §3.4 and §5.4. **Rename the AgentCore page to Connections**, keeping the word "Connectors" for the driver shelf. And **do not sell whole-page reuse to the client**: the honest sentence is that one of the three levels merges, one is new, and one has no counterpart. The same discipline applies to the word *Guardrails*, where AgentCore's `guardrail_catalogue` (a "may this be said?" safety-rail catalogue over NeMo and Presidio) shares only a name with Helix's `shield_rulesets` — the Anti-Pattern Shield, `lake_id NOT NULL`, its rules compiled from `Anti-Pattern` concepts in an ontology AgentCore does not have. Helix Doc 17 says the Shield exists "here and nowhere else". **Zero reuse there.**

### 5.2 Observability

The `agentcore\langfuse` directory contains **zero files** — Langfuse is an external self-hosted deployment reached by env var. Provisioning writes **raw SQL directly into Langfuse's own Postgres** (allowlisted to `organizations`, `organization_memberships`, `projects`, `project_memberships`, `api_keys`), guarded by a `LANGFUSE_SCHEMA_LOCK` fingerprint and gated behind `OBS_PROVISIONING_ENABLED` (default false). Per-tenant credentials live Fernet-encrypted in `langfuse_binding`. Exactly one component may ever provision Langfuse.

`api\metrics_dashboard.py` is a deliberately standalone Prometheus/Grafana proxy (its own docstring says "To remove this feature: 1. Delete this file 2. Remove 2 lines from router.py"), with ~30 PromQL presets and six shipped Grafana dashboards under `agentcore\dashboards\grafana\` (uids `agentcore-executive-summary`, `-infrastructure-health`, `-llm-cost-efficiency`, `-performance`, `-reliability`, `-usage-analytics`). Every one of the 44 datasource references is Prometheus. Metric names are `agentcore_`-prefixed but the panel PromQL is **unlabelled** (`sum(rate(http_server_requests_total[5m]))`) — so Helix traffic would silently distort AgentCore's SLO panels unless a `product=` selector is added to AgentCore's Grafana JSON first.

**A trace-content problem sits under all of this.** AgentCore's Langfuse traces carry prompt and completion content by design (`api\observability\models.py:40-41`, populated at `services\tracing\langfuse.py:381,421`), while Helix Doc 17 bans content in its trace store and rejects self-hosted Langfuse "not even as a stopgap". There is no one-pane-of-glass that satisfies both products; unification is possible at most at the Grafana dashboard layer.

### 5.3 The six microservices

`agentcore\src\services\` holds six FastAPI services, each `python:3.11-slim` + `uv`, each with its own Dockerfile and `pyproject`:

| Service | Port | Notes |
|---|---:|---|
| model-service | 8001 | registry CRUD + OpenAI-compatible `/v1/chat/completions` and `/v1/embeddings`; refuses to boot without Key Vault |
| mcp-service | 8002 | server CRUD, `/probe`, `/tools` (JSON Schemas), `/tools/invoke`; SSE and STDIO only — `session_manager.py:191-196` raises "Unknown transport type" for anything else |
| pinecone-service | 8003 | |
| graph-rag-service | 8004 | smallest complete scaffold; the right template to fork |
| guardrails-service | 8005 | NeMo + Presidio; monkey-patches spaCy globally (`en_core_web_lg` → `en_core_web_sm`) at import |
| region-gateway | 8006 | hub-only cross-region proxy; region registry loaded from Key Vault secret `agentcore-region-registry`; per-region circuit breaker (5 failures / 30 s) |

All six authenticate with a single static `x-api-key` and, **if that key is empty, allow all requests** ("dev mode", `model-service\app\auth.py:6-20`). All five DB-backed ones open their own `create_async_engine`, redeclare duplicate SQLModel classes for backend-owned tables with the comment "Does NOT call create_all — Alembic owns the schema", and write dependency inventories into the shared `package` and `product_release` tables via `sync_packages_to_db()`.

Two operational couplings matter for Helix. Redis rate-limit keys `ratelimit:rpm:{model_id}` and `ratelimit:tpm:{model_id}` are shared **by design**: `rate_limiter.py` is vendored verbatim into both model-service and guardrails-service with a header comment warning that diverging key formats would break the shared-bucket guarantee, and `fail_mode` defaults to **open**. And `redis_client.py` is likewise vendored, reading unprefixed env vars "so all services point at one managed Azure Cache instance".

---

## 6 · AgentCore frontend

A single, non-monorepo Vite SPA. The only `package.json` in the entire repository is this one. **1,090 TypeScript source files (632 `.tsx` + 458 `.ts`), roughly 154,700 lines**, 40 page directories, 28 modal directories.

**Stack.** React 18.3.1 · TypeScript 5.4.5 · Vite 6.4.1 with `@vitejs/plugin-react-swc`, `vite-plugin-svgr`, `vite-tsconfig-paths` · react-router-dom 6.23 (one `createBrowserRouter` tree in `src\routes.tsx`, 458 lines) · Zustand 4.5 (18 stores) · TanStack Query 5.49 over one Axios instance with `withCredentials: true` (36 query-domain folders) · 39 hand-rolled shadcn/ui components on ~17 Radix primitives + CVA + clsx + tailwind-merge · Tailwind 3.4.4 · `@xyflow/react` v12 for the canvas (51 importing files; legacy `reactflow` v11 is declared and imported by **zero** files) · AG Grid v32 (14 files) · Recharts v3 · `vanilla-jsoneditor` · i18next with 59 locale folders · Biome 2.1.1 rather than ESLint/Prettier · Jest + Testing Library. `react-hook-form`, `@hookform/resolvers` and `zod` are declared dependencies with **zero imports**.

There is **no Storybook, no shared UI package and no npm workspace**.

### 6.1 The token layer

All design tokens live in exactly one file: `src\style\index.css` (496 lines), `:root` for light and `.dark` for dark, inside `@layer base`. `tailwind.config.mjs` maps roughly 150 Tailwind colour names onto those CSS variables, most as `hsl(var(--x))`.

Light semantics (`index.css:18-43,143`): `--background 0 0% 100%` · `--foreground 0 0% 27%` · `--primary 0 0% 0%` (**black**) · `--secondary 0 0% 100%` · `--muted 240 5% 96%` · `--border`/`--input 240 6% 90%` · `--ring 0 0% 0%` · `--destructive 0 72% 51%` · `--radius: 0.5rem`. Dark (`:225-247`): `--background 240 6% 10%` · `--foreground 0 0% 100%` · `--primary 0 0% 100%` · `--border 240 5% 26%`.

**The brand red is not `--primary`.** It is isolated in nine tokens at `index.css:209-219`: `--button-primary: #DA2128`, `--button-primary-hover: #b81b20`, `--button-primary-disabled: #f0a3a6`, `--button-primary-foreground: #ffffff`, `--tabs-label: #ffffff`, and `--login-sso-button-bg/-hover/-disabled/-foreground` with the same values. In `.dark` (`:483-493`) `--button-primary` flips to `white` while `--login-sso-button-bg` stays `#da2128` — so in dark mode the red survives only on the SSO button.

This is the good news and it is genuinely good: **3,789 semantic-token utility occurrences across 326 files rebrand for free by editing `index.css`**, and the `Button` component funnels the brand through one token (`components\ui\button.tsx:12-45`, 12 variants and 9 sizes).

Three derived facts are worth stating explicitly because they change what a restyle costs:

- **`html { font-size: 14.5px }`** at `index.css:8-10` globally scales every `rem`-based size in the app. Any PwC type scale must be authored against 14.5px, not 16px, or every spacing value shifts by 9.4%.
- **`borderRadius` is derived, not declared**: `tailwind.config.mjs:328-332` defines only `lg: var(--radius)`, `md: calc(var(--radius) - 2px)`, `sm: calc(var(--radius) - 4px)`. Changing `--radius` from `0.5rem` to a PwC-standard small radius therefore moves three scales at once and is the single highest-visual-churn token in the file. It should ship on its own flag.
- **Two secondary token sets already map cleanly onto the semantic layer and rebrand for free**: **17** distinct `--ag-*` AG Grid variables in `src\style\ag-theme-shadcn.css`, every one written as `hsl(var(--foreground)) !important`-style indirection; and **80 distinct `--jse-*` variables** for `vanilla-jsoneditor` inside `index.css` (99 declarations). Neither needs hand-editing. Note one of the seventeen: `ag-theme-shadcn.css:18` is `--ag-checkbox-checked-color: hsl(var(--primary)) !important`, which is exactly why brand colour must never move onto `--primary` — see 07 §7.4.

### 6.2 What will not rebrand for free

**48 hard-coded brand-red literals across 11 code files bypass the token layer entirely.** This is the canonical count for the whole document set and it replaces the "53 across 11" that circulated in the discovery pass. Three greps, each stated so the figure can be reproduced. A grep for `#da2128` alone across `src\frontend` returns **39 occurrences in 13 files**. A grep for all four spellings `#da2128|#b81b20|#b81c22|#f0a3a6` across `src/` and `index.html` returns **55 occurrences in 13 files** — the extra two files being the SVG assets `micore.svg` and `sen_sei.svg`. A grep for all six spellings, adding `#da2121` and `#da2020`, restricted to `.ts`/`.tsx`/`.css` under `src/`, returns **61 occurrences in 13 code files**; subtract the ten legitimate token definitions in `style\index.css` and the three in the dead duplicate `style\index copy.css` and **48 literals across 11 code files** remain. The offenders, in descending order: `EvaluationPage` (10), `ForgotPasswordPage` (9), `ResetPasswordPage` (9), `style\classes.css` (7), `LoginPage` (5), `pages\ObservabilityPage\theme.ts` (3), and one each in `App.css`, `CustomEdges\index.tsx`, `pages\OrchestratorChat\NotebookLMPanel.tsx`, `utils\styleUtils.ts` and `components\common\loadingComponent\index.tsx`.

Beyond the brand red, the wider hardcoded-colour surface is 1,340 Tailwind palette-literal utilities across 77 files (305 of them `red-*` across 41 files), 384 raw `#RRGGBB` literals across 46 `.ts`/`.tsx` files, 37 arbitrary `bg-[#…]` classes and 105 hexes in `style\classes.css` — a union of 109 of 1,090 source files. There are also 424 `dark:` variants across 57 files to re-audit.

Two parallel, token-free theme systems exist and must be replaced rather than retuned: `utils\styleUtils.ts` (603 lines of gradient/node-colour maps, `nodeColors.inputs = "#da2128"`) and `pages\ObservabilityPage\theme.ts` (`THEME.primary = "#da2128"`, `chartColors: [...]` used for Recharts SVG fills).

Three inconsistent brand-red spellings exist — `#DA2128` (tokens, `micore.svg`, `styleUtils`), `#DA2121` (7 occurrences in `style\classes.css`), `#DA2020` (`assets\mothersonLogo.svg`) — plus two hover reds `#b81b20` and `#b81c22`. Naive find-and-replace will miss cases.

Fonts are fetched at runtime from `fonts.googleapis.com` via a `<link>` in `index.html`: Inter, JetBrains Mono, Chivo. The family is *also* hard-coded outside the tokens at `style\applies.css:15` and in `style\classes.css`. A licensed PwC font must be self-hosted and those three places changed.

One structural defect: `--sidebar-background`/`--sidebar-foreground` are defined **twice in incompatible formats** — hex in `App.css:238-243`, bare HSL triples in `index.css:418-425` — and the sidebar consumes them as `bg-[var(--sidebar-background)]`, which produces an invalid colour in dark mode.

### 6.3 Shell, seams and known bugs

`AppHeader` (48 px bar) already renders `<CustomOrgSelector />` and `<CustomProductSelector />` behind the `ENABLE_AGENTCORE` flag — and **both are empty stubs returning `<></>`** (`src\customization\components\custom-product-selector.tsx`). That is a ready-made mount point for a product switcher requiring no edit to `AppHeader`. `CustomRoutesStore()` / `CustomRoutesStorePages()` are already invoked inside `routes.tsx` and can inject routes.

Against that, the left navigation is **fully hardcoded**: exactly **19** literal `<SidebarMenuItem>` blocks in one **791**-line file (`components\core\folderSidebarComponent\components\sideBarFolderButtons\index.tsx:403-788` — 791 by `wc -l`, not the 792 stated in earlier drafts), each gated by `can("view_*_page")`, each repeating the same ~200-character className. There is no nav registry.

The entire permission catalogue is a **frontend literal**: `EXCEL_PERMISSION_STRUCTURE` in `src\pages\AccessControlPage\index.tsx:35-230`, 21 pages × Page Access/Actions, plus a `ROLE_PERMISSION_ALIASES` legacy map.

Two pre-existing defects to baseline now so regression triage is unambiguous later: `LoginPage.signIn()`'s `onSuccess` handler calls `setAuthContext(...)` and `setIsAuthenticated(...)`, neither of which is defined or imported in that module — a `ReferenceError` after a successful password login (`pages\LoginPage\index.tsx:170-183`). And `public\manifest.json` references icon files (`icons/32x32.png` etc.) that do not exist in `public/`.

### 6.4 There is no Departments screen and no Organizations screen

Every design in this set has at some point spoken about "replacing" AgentCore's tenancy administration screens. **Two of them do not exist.** I re-verified this directly against `src\frontend\src` for this revision, because it is the strongest single argument the programme has and it must not be wrong.

`src\routes.tsx` carries **57 `path=` declarations in one `createBrowserRouter` tree** (many of them layout wrappers with `path=""`). Neither `departments` nor `organizations` appears among them, in any casing. The full set of addressable routes is:

```
help-support · approval · hitl-approvals · model-catalogue · orchestrator-chat
guardrails · vector-db · connectors · mcp-servers · dashboard-admin
timeout-settings · packages · release-management · agent-catalogue
agent-catalogue/:registryId/view · observability-dashboard · workflows
evaluation · assets{files, knowledge-bases} · agents/ · components/ · all/
mcp/ (each with folder/:folderId) · settings/* · account/delete
admin · cost-limits · access-control
approval/:agentId/review · agent/:id/{view, folder/:folderId}
playground/:id · login · login/admin · forgot-password · reset-password
sharepoint-callback
```

`src\pages\` holds **40 page directories**, and there is no `DepartmentsPage` and no `OrganizationsPage` among them. What exists instead:

- **`AdminPage`** — a single user-directory grid. Organisations and departments appear inside it only as **filter dropdowns**: `selectedOrganizationId` / `selectedDepartmentId` state, `handleOrganizationFilterChange` / `handleDepartmentFilterChange`, feeding `organization_id` and `department_id` query parameters onto the user list call (`pages\AdminPage\index.tsx:73-74, 286-305, 345-351, 845-847`). There is no create, no edit and no detail view for either object.
- **`AccessControlPage`** — the role×permission grid, itself driven by the frontend literal `EXCEL_PERMISSION_STRUCTURE`.
- **`CostLimitsPage`** — and note its route has **no guard element at all** (`routes.tsx`: `<Route path="cost-limits" element={<CostLimitsPage />} />`), while `admin` and `access-control` are wrapped in `ProtectedAdminRoute` and `ProtectedAccessControlRoute` respectively. Its *menu entry* is gated on `normalizedRole ∈ {root, super_admin, department_admin}`; the route behind it is not gated at all. Fix this before anything else touches routing — 07 §7.1 lists it among the prerequisite no-behaviour-change refactors.

None of these three is reachable from the left navigation. Every `_navigate(...)` target in `sideBarFolderButtons\index.tsx` is one of `/dashboard-admin`, `/agents`, `/approval`, `/hitl-approvals`, `/agent-catalogue`, `/model-catalogue`, `/workflows`, `/orchestrator-chat`, `/observability-dashboard`, `/evaluation`, `/guardrails`, `/vector-db`, `/connectors`, `/mcp-servers`, `/assets/knowledge-bases`, `/packages`, `/release-management`, `/timeout-settings`, `/help-support`, `/settings` and `/assets/files` — and never `/admin`, `/access-control` or `/cost-limits`. All three live **only in the avatar dropdown** — `components\core\appHeaderComponent\components\AccountMenu\index.tsx:146, 162, 178`, gated on `can("view_admin_page")`, `role === "root"` and the three-role set respectively. 07 §7.2 draws the obvious conclusion: Administration should appear in AgentCore's sidebar for the first time.

The backend agrees. `api\organizations.py` and `api\departments.py` declare **exactly one route each, and both are `@router.delete`**:

```
api/organizations.py:19   @router.delete("/{org_id}")
api/departments.py:21     @router.delete("/{department_id}")
```

Organisations and departments come into existence **only** as side effects of `POST /api/v1/users/`. There is no create, no update, no list-and-manage API for either.

**Say this to the client in exactly these terms:** the control plane is not taking a capability away from AgentCore. For departments — the object the client's own scenario opens with — **it is giving AgentCore a first-class create, list and administer capability it has never had** (07 §4.3, `POST /platform/v1/orgs/{org_id}/workspaces`). That is the most demonstrable win in the programme, and it is available in S3 with no Helix licence at all.

---

## 7 · AgentCore infrastructure

### 7.1 What is deployed

The target platform is unambiguously Azure. Key Vault `https://micore-dev-kv1.vault.azure.net/` (`scripts\keyvault_master.env:2`); App Service origins `agentcore-sa.azurewebsites.net` and `agentcore-eg.azurewebsites.net`; `AGENTCORE_IS_POD` gating AKS-pod behaviour in `services\rabbitmq\service.py` and `api\endpoints.py`; "auth via AKS Managed Identity" comments in `metrics_dashboard.py`; `nginx.conf` logging to stdout "for Container Insights"; default namespaces `micore-dev` / `micore-prod`.

Shared resources, verified:

- **PostgreSQL** — one database. The Key Vault secret is literally named `agentcore-shared-postgres-url`. Backend + all five DB-backed microservices point at it.
- **Redis** — Azure Managed Redis over TLS with **Entra ID streaming-token auth** (`AzureEntraRedisCredentialProvider` + `DefaultAzureCredential`, no password). `REDIS_CLUSTER_ENABLED` **defaults to True**, and `RedisCluster` is constructed with no `db` argument — so **DB-index isolation is unavailable in the default configuration**. Keys are mostly unprefixed: `user:{id}`, `role:v22:{role}`, `ratelimit:rpm:{model_id}`, `auth:blocked:email:*`, `auth:revoked_after:user:*`, `ltm:msg_count:*`, `teams:graph_token:*`, `outlook_oauth:{state}`. Only the job-event store namespaces (`agentcore:{namespace}:{{job_id}}:events`). And `DELETE /api/cache/clear/all` → `CacheService.clear()` → `client.flushdb()` (`api\cache.py:58-77`, `services\cache\service.py:427-432`) is an **unauthenticated total wipe** — `api/cache.py` has no `Depends` of any kind on any route.
- **Blob** — `azure.storage.blob.aio` + `DefaultAzureCredential`, three containers (`agentcore-knowledge-container` with blob path `{agent_id}/{file_name}`, `agentcore-mibuddy`, and a release-documents container). `_ensure_container_exists` auto-creates on any failure. This is the cleanest shared resource.
- **RabbitMQ** — CloudAMQP, single vhost `yjjiilia`, five durable queues on the **default exchange** (`agentcore.build/.run/.schedule/.trigger/.orchestrator`), `RABBITMQ_ENABLED` default **false**.
- **Key Vault** — `micore-dev-kv1`, seeded by `scripts\seed_keyvault.py` from `scripts\keyvault_master.env`.

### 7.2 What is missing from the checkout

This is the section engineers will return to most, so it is stated flatly.

- **No backend Dockerfile. No frontend Dockerfile.** Exactly **six** Dockerfiles exist, one per microservice. `docker-build.yml:158,164,169,174,179,268,272` references `./docker/build_and_push*.Dockerfile` and `./docker/frontend/build_and_push_frontend.Dockerfile` — and **there is no `docker/` directory** (verified: `ls docker` → No such file or directory).
- **No docker-compose, no Terraform, no Bicep, no Helm chart, no Kubernetes manifest, no `azure-pipelines.yml`.** Verified by `find` over the whole tree for `*.tf`, `*.bicep`, `Chart.yaml`, `docker-compose*`, `azure-pipelines*` → empty.
- **No Azure Container Registry.** Images go to Docker Hub (`cloudgeometry/agentcore*`) and `ghcr.io`.
- **No Azure deploy step anywhere in CI.** `azure/login` and `azure/webapps-deploy` do not appear in `.github/` at all.

### 7.3 CI is dormant, and that is the good news

`agentcore\.github\workflows\` contains **31 workflow YAML files** (33 directory entries including `cross-platform-test.md` and a `matchers/` folder). They lint, test, build wheels, publish to PyPI and push Docker images — referencing Dockerfiles that do not exist. `docker-build.yml:331-355` still contains a "Restart HuggingFace Spaces" job calling `./scripts/factory_restart_space.py`, which is not in `scripts/`. Only one workflow is genuinely AgentCore-specific and useful: `release-management-bump.yml`, which on push to `main` POSTs to `${RELEASE_API_URL}/api/releases/bump` — CI calling the running product's own API. Only one GitHub Environment exists: `release-management`.

Two structural facts make this safe rather than alarming. First, `agentcore/.github/changes-filter.yaml` scopes path filters to `src/backend/**` and `src/frontend/**`, so a new sibling folder cannot trigger AgentCore CI. Second, **`agentcore/.github` sits one level below the repository root**, so GitHub does not see it at all — all of these workflows are currently **dormant**, inherited from the Langflow fork. Helix cannot break AgentCore CI by existing, because AgentCore CI is not running.

The corollary is uncomfortable: **Helix CI/CD is 100% net-new**, and the real deployment pipeline — the missing `docker/` directory, the Helm chart repo that `services\git_manifest.py` pushes `agents.yaml` into, the App Service configs — is **unknown and must be obtained from the AgentCore platform team**.

Environment is a *product* concept, not a pipeline concept: dev/uat/prod are encoded as table names (`agent_deployment_uat`, `conversation_prod`, `transaction_uat`) and as a `ModelEnvironment = test|uat|prod` enum. Python versions disagree three ways: root `pyproject` requires `>=3.10,<3.13`, `docker-build.yml` pins `PYTHON_VERSION` 3.13, the six service Dockerfiles use `python:3.11-slim`. Pin Helix to 3.11 to match what actually runs.

---

## 8 · Context Helix as designed

### 8.1 The documents

`C:\Users\durej\Downloads\helixdocx\helixdocx` contains **24 markdown files** — nineteen numbered notes `00_Executive_Summary_and_Roadmap.md` through `18_The_Context_Learning_Loop.md`, plus `README.md`, `TECH_STACK.md`, `Atlan_Detailed.md`, `Adoption.md` and `Adoption_Workflows.md` — together with four `.docx` (SDD, Data Architecture, Governance/Tenancy/Lifecycle, User Journey), `CH_Architecture (1).pptx`, and the `schema/` directory. `README.md:5` states the position plainly: **"Nothing in this folder is implemented yet. Each document is a proposal."**

That is contradicted by `CH_Architecture (1).pptx` slide 8, which marks 8 of 20 capabilities as "Built and running today" and refers to "a working prototype". Neither the prototype nor the "single-file database" referenced in the Data Architecture §19 exists under `C:\Users\durej\Downloads\Helix`. The prototype is the POC at `SemanticPlatform`, described in §9.

The SDD sets a formal precedence rule at its Appendix B: *"This Solution Design Document consolidates eighteen detailed design notes. They remain the authoritative engineering reference; where this document and a note differ, the note governs until this document is re-issued."* **The markdown notes outrank the PDFs.** (The same appendix says "eighteen" while listing nineteen.)

### 8.2 The planes and the vocabulary

The product is a multi-tenant **Context Fabric** whose loop is `connect → compile → govern → keep live → serve`. The named planes:

| Plane | What it is |
|---|---|
| **Context Connect** | integration fabric — 12 patterns, connector SDK, on-prem connector runtime |
| **Context Pulse** | change capture, six tiers T1–T6, ChangeEvent envelope; "data flows; meaning waits for a human" |
| **Composer** | the build plane, being superseded by **Helix Autopilot** (BRIEF → PLAN → APPROVE/ITERATE → EXECUTE → RESIDENT) |
| **Context Graph** | the semantic core — a typed five-family edge vocabulary, bitemporality, node-type registry, Reconciliation Agent; Postgres + pgvector, explicitly *not* Neo4j |
| **Context Atlas** | stewardship workbench — Workbench face + Business Glossary face, change proposals ("context PRs"), certification ladder |
| **Context Ops** | release console — the `Promote()` state machine, gates, release dossier, rollback |
| **Decision Ledger** | immutable hash-chained audit |
| **Consumption Gateway** | OAuth2 client-credentials, one Policy Enforcement Point, Mode 1 `ask()` vs Mode 2 primitives, REST v2 + hardened MCP |
| **Catalogue Hub** | per-org registry of Models · Sources · MCP Servers · Skills · Reference Tools — "the shelf" |
| **Marketplace** | Context Packs, internal exchange, Consumer Registry — "the shop" |
| **Context Playground** | reference-consumer lens; acts *as* a chosen consumer |

Vocabulary, from `README.md:69-75`: **Context Fabric** = the platform as a whole. **Context Lake** = one governed, compiled body of business context. **Context Product** = the versioned, tested, publishable bundle cut from a Lake. **Concept** = a typed node stored as markdown + YAML frontmatter in OKF format.

Personas are closed: Super Admin, Domain Admin, Workspace Admin, Creator, Reviewer, Consumer, plus Service Account, Autopilot and Root as non-persona identities. A role is not a title but a **binding** — `(user, role, scope, [valid_from → valid_to], granted_by, reason)` over `Organization → Domain → Workspace → Context Lake → Context Product`, carried by an `ltree` `scope_path`. There is deliberately **no role per level**: "Domain Admin" is a UI label for Workspace Admin bound at domain scope. **There is no Auditor persona** — `ledger.read` is a free-standing, time-boxed capability.

Four governance floors no configuration may collapse: maker ≠ checker; the Ledger is immutable even to a Super Admin; one live binding per person; nobody grades their own release.

The UI thesis (Doc 16) is one structural inversion: **a plane becomes a lens, not a place.** You navigate to a Lake, and Compose/Graph/Atlas/Pulse/Release/Playground become tabs on it. Eight sections replace ten flat plane tabs, plus a separate Root console at its own route. Doc 16 contains **no visual design system** — no colours, no typography scale, no font names, no spacing grid beyond "a single 56px top bar", no component library, no framework choice, no literal route strings. **PwC theming is a greenfield decision, not a documented constraint.**

Helix explicitly **never builds, hosts or runs agents**. "We never run the agent; we serve the context." The integration seam is always the Consumption Gateway.

### 8.3 The schema pack — and why it does not run

`helixdocx\schema\` is **8 SQL files, 5,383 lines, 189 `CREATE TABLE` statements** (all three figures verified by direct count). Per-file: `00_conventions` 1, `01_global_control_plane` 24, `02_identity_approvals_secrets` 25, `03_connect_and_pulse` 24, `04_lifecycle_and_promotion` 24, `05_graph_and_atlas` 31, `06_consumption_hub_marketplace_autopilot` 41, `07_ledger_and_infrastructure` 19.

The tenancy contract is already DDL: `org_id uuid NOT NULL DEFAULT app_current_org()`, `ENABLE` + `FORCE ROW LEVEL SECURITY`, `CREATE POLICY tenant_isolation … USING (org_id = app_current_org())`, composite `UNIQUE (org_id, <natural key>)` and composite foreign keys. Four database roles: `helix_owner` (NOLOGIN, owns every object, migrations only), `app_rw` (LOGIN, non-owning, `NOBYPASSRLS`), `app_secrets`, `app_ro`. Six extensions are created unconditionally at `00_conventions.sql:11-16`.

**The pack does not execute as shipped.** Five verified defects:

1. `04_lifecycle_and_promotion.sql:98` — an `ALTER TABLE` preceding its own `CREATE TABLE` at `:514`.
2. `05_graph_and_atlas.sql:157` — an index on a non-existent `stage` column.
3. The same non-existent `stage` column indexed in `03_connect_and_pulse.sql`.
4. `02_identity_approvals_secrets.sql:386` — an unescaped quote inside a `COMMENT`.
5. The five `ci_*` assertion views lack `security_invoker`, so they flag themselves.

And two identifiers required by the design are **entirely absent**: `workload_class` and `span_id` each appear **zero times in 5,383 lines** (verified per-file). Doc 02's quota rule needs the first; Doc 17's ledger-to-trace join and the Adoption pack's OBSERVE invocation point need the second. Both must be added in the baseline migration.

### 8.4 Three competing data models, no ruling

| Artefact | Table count | Version |
|---|---:|---|
| The executable SQL in `helixdocx\schema\` | **189** (counted) | v1.0 |
| Doc 16 §10, the SDD (~"one hundred and ninety"), `CH_Architecture (1).pptx` slide 8 | **191** | v1.0 |
| `Context_Helix_Data_Architecture` (7 domains) | **48** | **v2.0** |

The newest artefact specifies the smallest model, inverting the SDD's own precedence rule. Nobody has ruled. No track can safely persist anything until someone does.

There are further internal disagreements worth recording: Doc 16's own per-file table claims (19/25/24/25/31/41/19 = 184) disagree with its own SQL on two files; and Doc 16's prose names the four DB roles as `app_owner`/`app_rw`/`app_ro`/`app_migrator` while the shipped `00_conventions.sql:21-42` and the Data Architecture PDF both say `helix_owner`/`app_rw`/`app_secrets`/`app_ro`. The SQL and the PDF agree with each other and against the markdown.

`Semantic_Platform_Product_Design_Document_v2.pdf` is a **different, earlier product thesis** and should not be treated as part of the signed-off set: it specifies "Neo4j-class engines" for the graph (the other four artefacts say two Postgres tables and Doc 11 pre-answers "The Neo4j question" with a flat "No"), a single-tenant "inside the customer's own VPC" deployment with no Root operator and no Context Lake concept, and a Trino/Kafka/Qdrant/Neo4j stack. It also uses "Data Products" where the July family uses "Context Products".

---

## 9 · The POC — Cortex / SemanticPlatform

### 9.1 What genuinely works

`C:\Users\durej\Downloads\SemanticPlatform` is branded three ways in one tree: the code says *Cortex — The Semantic Layer*, `frontend\src\brand.ts` says *Context Helix*, and `frontend\package.json` is still literally named **`foreman-ui`**, described as "FOREMAN — autonomous field-operations control room (UiPath AgentHack 2026, Track 1: Maestro Case)". It is a hackathon UI with a product bolted in.

**The OKF engine is the one production-shaped artefact, and it is smaller than the discovery record claims.** `backend\app\okf\` is **10 Python files totalling 544 lines** — verified with `wc -l backend/app/okf/*.py`, which prints `544 total`. Not ~1.1k. The files are `__init__.py`, `models.py`, `frontmatter.py`, `parser.py`, `serializer.py`, `validator.py`, `links.py`, `graph.py`, `build.py`, `bundle.py`. They are pure functions with no database, no framework and no I/O except in `bundle.py`.

What they do is genuinely well-designed:

- **Lossless frontmatter round-trip** — `yaml.safe_dump(sort_keys=False, allow_unicode=True, width=100)`, unknown extension keys preserved verbatim, BOM stripped on parse (`frontmatter.py:14-47`).
- **Nested `index.md` generation into every directory**, grouping direct children by concept `type` and listing subdirectories with synthesised one-line descriptions — the progressive-disclosure mechanism (`serializer.py:48-113`).
- **Exactly three hard conformance rules** (parseable frontmatter; non-empty `type`; reserved-file structure). Missing description, unknown types, broken links and missing `index.md` are all soft warnings (`validator.py:1-45`).
- **Graph edges harvested purely from in-body markdown links**, with unresolved targets becoming `type: "Stub"` ghost nodes (`graph.py:27-65`).
- **A canonical governance key order** — owner, domain, sensitivity, status, verified, version, valid_from, valid_to, lineage, golden_tests (`build.py:13-16`).

Two other pieces of real IP sit outside `okf/`: the deterministic SQL introspection pipeline in `connectors\sql.py` (FK → Entity → Join-reference → back-link cross-linking, dialect-agnostic via SQLAlchemy `inspect`, sampled enum-value hints), and the Context Compiler's token-economy briefing pack in `compiler.py` (approved metrics with embedded SQL, glossary, rules, anti-patterns, source tables with column lists and quoted enum hints). Both need surgery — `curated_overlay()` must be deleted entirely and `_domain_for`/`_sensitivity_for` must become policy-driven rather than substring-hardcoded — but the designs are sound.

### 9.2 What is demo-only

- **Authentication is an `X-User-Email` header.** If it is absent or unmatched, `get_current_user` silently returns the first user with `role=admin` (`rbac\__init__.py:36-49`). Anonymous callers get full admin.
- **The frontend login is fake** — `admin/12345` hard-coded in `lib\session.ts`, auth state a localStorage flag.
- **There is no tenant filtering anywhere.** `/analytics/overview` and `/consume/products` read every bundle, product, datasource, user and ledger row in the database regardless of caller.
- **Source database passwords are plaintext** in `data_sources.password`, with the comment "MVP: plaintext; encrypt in prod".
- **The share token is generated and never verified.** `secrets.token_hex(16)` lands in `context_products.share_token`; no endpoint validates it.
- **The Anti-Pattern Shield is 49 lines** — a 13-keyword blacklist plus one hard-coded structural rule keyed on `hr_dim_employee`, a table that does not exist in the current 31-table demo schema, and a `blocked_join` branch that is literally `pass`.
- **CDC installs AFTER INSERT/UPDATE/DELETE triggers on every table of the client's source database.** No enterprise DBA will approve that.
- **No Alembic, no migrations, no tests.** `db.py:51-86` calls `Base.metadata.create_all()` plus a SQLite-only `_add_missing_columns()` ALTER shim. There are 8 ad-hoc `verify_*.py` scripts and no pytest.
- **Everything heavy runs inline in the request thread** — compile and CDC sync are SSE generators opening their own sessions and making blocking LLM calls.
- `contextops.py:219-220` — `_today()` returns a hard-coded `date(2026, 7, 10)`.

### 9.3 The PwC assets are images, and the theme is still FOREMAN blue

`frontend\src\pwc-assets\` contains **28 files** (verified by `find . -type f | wc -l` → 28; the figure 29 circulating in the briefing is one high). Only seven are imported anywhere: `newlogo.png`, `helix_new.png`, `iop1.png`, `newUI_1/3/9.png` and `pwc-com-wordmark.png`. Three MP4s account for roughly 27.9 MB of unimported dead weight. `pwc-com-logo.png` and `pwc-com-logo-dark.png` are **byte-identical** — there is no real dark variant.

**There are zero token artefacts in that directory** — no colour variables, no typography scale, no fonts, no logo SVGs, no dark variants. It is a raster image kit, not a brand system.

The theme is not PwC. `frontend\tailwind.config.js:45-83` still defines `brand.500 = #2f6dff` under the literal comment `// FOREMAN brand blue`, a TwelveLabs-derived pastel palette, and the fonts Fraunces / General Sans / Inter / JetBrains Mono. No PwC orange, red or amber appears anywhere in code. The `LoginModal` banner and CTA use a hard-coded inline `linear-gradient(120deg,#2f6dff,#5a63e6,#7c5cdb)`. The only PwC text is two hard-coded strings: "© 2026 PwC. A PwC product." in `Sidebar.tsx:50` and `Landing.tsx:376`.

Some of the assets are also **not PwC product marks at all**: `frontend\src\assets\logos\` holds nine third-party PNGs — `uipath.png`, `neo4j.png`, `gemini.png`, `gmail.png`, `claude-code.png`, `maestro.png`, `action-center.png`, `twilio-whatsapp.png`, `langgraph.png` — used only by the dead `LogoMarquee.tsx` and the dead `Home.tsx`. Copying the frontend tree wholesale would import third-party trademarks into a PwC-branded product. It must not be forked.

Roughly 40% of the POC frontend is dead FOREMAN code: 8 of 18 tab components are never imported, plus `Home.tsx` (28 KB), the CaseEvent Zustand store, `types.ts` (12 KB), `frontend\server\*.py`, `INTEGRATION.md` and `render.yaml`.

---

## 10 · What is genuinely reusable

Reuse modes: **share-as-is** (use the running instance or the table unchanged) · **call-via-api** (consume over HTTP, never import) · **extract-to-shared-lib** (lift into a package both products import) · **fork-and-diverge** (copy as a template, then own it) · **do-not-reuse**. Effort bands: S ≤ 4 engineer-weeks · M 5–15 · L 16–40 · XL > 40.

**Read the mode column with one correction applied throughout.** This table was written when AgentCore could not be modified, so it assigns the most defensive mode each asset could carry under that constraint. With the constraint lifted, **07 §3 is the ownership authority and it overrides the mode column wherever the two disagree.** The three that move furthest: rows 9 and 10 (`user` / `organization` / `department` / the two membership tables, and `role` / `permission` / `role_permission`) are marked here as read-only sharing or a nullable `product` column, and 07 instead moves them **into the control plane**, leaving AgentCore outbox-written projections that keep their real foreign keys; rows 11 and 12 (the Model and MCP catalogues) are marked call-via-api, and 07 §3.3 first split each into a control-plane **governance spine** plus a **product-local physical serving row keyed on the control-plane id**. *That second answer is itself now superseded.* Under the client's single-database ruling the catalogues are **physically unified** into `platform_model_registry`, `platform_mcp_servers` and `platform_connections`, each carrying both `id uuid PRIMARY KEY` (for AgentCore's plain foreign keys) and `UNIQUE (org_id, id)` (for Helix's composite ones), so all fourteen constraints survive as real, database-enforced, cascading foreign keys. The split existed only because a *database* boundary severed them; a *name prefix* severs nothing. **The governing text is [07](07_Platform_Control_Plane.md) §3.3 as reversed.** What survives unchanged is everything in the `extract-to-shared-lib`, `fork-and-diverge` and `do-not-reuse` bands, which is most of the table and all of its genuinely load-bearing findings.

| # | Asset | Source | Mode | Effort | The catch |
|---|---|---|---|---|---|
| 1 | **OKF engine** (parse/serialise/validate/links/graph/index/log) | `SemanticPlatform\backend\app\okf\` — 544 lines, 10 files | extract-to-shared-lib | **S** (days) | Only `bundle.py` needs an abstracted storage backend (local FS → Blob/Gitea). Write a golden-corpus round-trip test on day one. The single highest-value artefact in the estate. |
| 2 | **Azure Entra Redis credential provider + cluster/address-remap client** | `agentcore\...\services\cache\redis_client.py`, `entra_credential_provider.py` | extract-to-shared-lib | **S** | Already vendored three times, so a fourth copy is consistent with practice. Helix keys **must** carry a `helix:` prefix — cluster mode is on by default so DB-index isolation is unavailable. |
| 3 | **Azure Blob storage service** (managed identity) | `services\storage\azure.py`, `factory.py` | extract-to-shared-lib | **S** | Same storage account, **separate containers**, container-scoped managed-identity assignment — never account-wide. The WORM immutability policy goes on a Helix-only ledger container. |
| 4 | **`KeyVaultSecretStore`** (TTLCache + `SecretClient`) | `services\settings\key_vault.py` | extract-to-shared-lib | **S** | Reuse the store; **do not** reuse `resolve_backend_secrets_from_key_vault()` — it hard-fails on 14 AgentCore-specific secrets. Helix gets `HELIX_KEY_VAULT_*` and `helix-*` names. Near-duplicates of this file already exist in five microservices. |
| 5 | **MCP risk advisor** (static rule engine) | `services\mcp_security\risk_advisor.py` | extract-to-shared-lib | **S** (< 1 day) | Stateless, dependency-free, one public function `analyze(payload, mode)`. |
| 6 | **Entra ID / MSAL SSO handshake** | `api\login.py:223-364` + `src\frontend\src\authConfig.js` | extract-to-shared-lib | **M** | The most valuable asset for the common login. Currently entangled with AgentCore concerns: it auto-provisions `role='consumer'`, applies `PLATFORM_ROOT_EMAIL` promotion, writes AgentCore's user cache. Extract the verification + identity-resolution half only. **It already works — say so to the client.** |
| 7 | **JWT mint/verify helpers** | `services\auth\utils.py` | extract-to-shared-lib | **M** | Must gain an `aud`/`products` claim. Strongly prefer moving to RS256 + JWKS so Helix can verify but not mint. Today the same HS256 `SECRET_KEY` also derives the Fernet key for stored secrets — rotation is a cross-product breaking event. |
| 8 | **`PermissionChecker` dependency** | `services\auth\decorators.py` (~45 lines) | extract-to-shared-lib | **S** | Remove the five `print()` calls and make the permission resolver injectable. Keep the AgentCore import path as a re-export shim so no AgentCore route changes. |
| 9 | **`user` / `organization` / `department` / two membership tables** | `services\database\models\{user,organization,department,user_*_membership}` | share-as-is (**read-only**) | **M** | The one thing that must genuinely be shared for a common login. Helix reads, never writes, never migrates them. The membership tables already carry an unused `role_id` Helix can start using without changing AgentCore behaviour. `hard_delete_organization` is the hazard — see below. |
| 10 | **`role` / `permission` / `role_permission`** | same directory | extract-to-shared-lib **or** separate Helix tables | **M–L** | `uq_role_name` is global with no product discriminator, and `root` unions **all** rows of `permission`. Either add a nullable `product` column (an AgentCore schema change needing sign-off) or namespace Helix permission keys `helix:*` and keep separate role tables. Decide before either team writes migrations. |
| 11 | **Model Catalogue** | `src\services\model-service` (port 8001) + `api\models\registry` | call-via-api | **M** | Do not share the table. Do **not** hand Helix the service `x-api-key` — the list endpoint has no tenancy filter and `/v1/registry/models/{id}/config` returns decrypted keys. Front it with a thin tenant-filtering gateway. Cannot express Helix task slots or budgets; those become a Helix-side overlay. |
| 12 | **MCP Catalogue** | `src\services\mcp-service` (port 8002) | call-via-api | **M** | Cleanest HTTP contract in the estate. Two hard constraints as shipped: **SSE or STDIO only** — `session_manager.py:191-196` raises "Unknown transport type" for anything else — and no `manifest_hash` column, so Doc 08's re-approval-on-drift is not implementable against this table. **Neither is now a blocker.** 07 §7.5 adds a `streamable_http` branch plus OAuth2 client credentials to `session_manager.py` as a new `elif` with the existing branches byte-unchanged, and 07 §5.3 puts `manifest_hash` on the control-plane spine. What survives is the security argument: STDIO spawns subprocesses in a pod holding AgentCore's Key Vault identity, so `execution_target` lets Helix policy-refuse it per org. |
| 13 | **Guardrails execution** | `src\services\guardrails-service` (port 8005) | call-via-api | **M** | `POST /v1/guardrails/apply` is a clean text-in/text-out contract, but it requires a `guardrail_catalogue` row pointing at a `model_registry` row — so it pulls in the model-catalogue decision as a hard dependency. Inherits a global spaCy monkey-patch. |
| 14 | **Microservice scaffold** | `src\services\graph-rag-service` (smallest complete example) | fork-and-diverge | **S** | `python:3.11-slim` + `uv`, pydantic-settings with `env_prefix`, Key Vault boot, `APIKeyHeader` auth, async engine with "Alembic owns the schema". **Delete `sync_packages_to_db()`** or point it at a Helix-owned table, or Helix rows appear in AgentCore's release-management UI. |
| 15 | **Nested-router composition pattern** | `api\observability\__init__.py:26-37` | share-as-is | trivial | The cleanest structural precedent in the codebase. Mirror it exactly. |
| 16 | **Alembic `env.py` structure** (async engine, advisory lock, naming convention, DateTime/TIMESTAMP `compare_type` hook) | `alembic\env.py` | fork-and-diverge | **S** | Copy, then **add** `version_table='alembic_version_helix'`, `version_table_schema`, `include_object`, its own `MetaData` (never `sqlmodel.SQLModel.metadata`) and a **distinct advisory-lock id — not 112233**. The `compare_type` hook is mandatory if Helix also uses SQLModel. |
| 17 | **Alembic CLI wrapper** (ini-free, `--branch-label`, `--rev-id`, merge) | `scripts\alembic_cli.py` (~120 lines) | fork-and-diverge | **S** | Gives Helix a working `heads/current/check/upgrade/stamp/revision/merge` CLI on day one. |
| 18 | **Migration idempotency helpers** | `agentcore\utils\migration.py` | share-as-is | trivial | Small `sa.inspect` wrappers; what makes AgentCore's migrations re-runnable. |
| 19 | **shadcn/ui component set** (39 components) | `src\frontend\src\components\ui` | extract-to-shared-lib *later*, **copy now** | **M** now / **L** if extracted | Extraction means creating an npm workspace and rewriting hundreds of `@/components/ui/x` imports across AgentCore — the single biggest AgentCore-regression risk in the programme. Copy into Helix for v1; converge afterwards. |
| 20 | **Design-token layer + Tailwind preset** | `src\style\index.css`, `tailwind.config.mjs`, `src\style\ag-theme-shadcn.css` | extract-to-shared-lib | **M** | This is *the* integration seam for requirement 6. Redefine the exact variable names as space-separated HSL triples and import before `index.css`. Covers ~80% of AgentCore's surface for free, plus 17 `--ag-*` and 80 `--jse-*` tokens. Blocked on the 48 hard-coded literals (§6.2) and on the `--sidebar-*` double definition. **Do not repurpose `--primary`** — it is neutral black/white across 326 files. |
| 21 | **`customization/` override seam** | `src\frontend\src\customization` | share-as-is | **S** | `CustomProductSelector` and `CustomOrgSelector` are empty stubs already rendered by `AppHeader`. Implement the product switcher there — zero edits to `AppHeader`. `CustomRoutesStorePages()` is already wired into `routes.tsx`. |
| 22 | **`DefaultLandingRedirect`** | `src\frontend\src\routes.tsx:63-99` | fork-and-diverge | **S** | The exact insertion point for the product picker: replace with a chooser driven by a new `products` array on `whoami`; if the user is entitled to one product, skip the picker and reuse the existing permission-based landing logic. |
| 23 | **Grafana dashboard set** (6 JSONs) | `agentcore\dashboards\grafana` | fork-and-diverge | **S** | Fork to `helix-*` uids. Before Helix emits a single metric, **add a `product=` label selector to AgentCore's existing unlabelled PromQL** — a change to Grafana JSON, not to code. |
| 24 | **`metrics_dashboard` PromQL/Grafana proxy** | `api\metrics_dashboard.py` | extract-to-shared-lib | **S** | Explicitly written as removable and self-contained. Lift `/query`, `/query_range`, `/presets` and `/grafana/*`; leave `/analytics/*` behind (it queries agent/conversation tables). |
| 25 | **Langfuse per-tenant bindings** | `langfuse_binding` table + `services\observability\provisioning.py` | call-via-api | **M** | Reuse the *bindings*, never the provisioner — it writes raw SQL into Langfuse's private schema behind a `LANGFUSE_SCHEMA_LOCK`. Pin `OBS_PROVISIONING_ENABLED=false` in Helix. Note Doc 17 bans content in Helix's trace store and rejects self-hosted Langfuse outright, so this is a bounded reuse at best. |
| 26 | **Deterministic SQL introspection** | `SemanticPlatform\backend\app\connectors\sql.py` | extract-to-shared-lib | **M** | Good design, needs surgery: delete `curated_overlay()` (8 hand-authored concepts pointing at tables that no longer exist), make domain/sensitivity policy-driven, and put a read budget and timeout on `_sample_values`, which runs `SELECT DISTINCT` against client production tables. |
| 27 | **Context Compiler** (briefing pack) | `SemanticPlatform\backend\app\compiler.py` | extract-to-shared-lib | **M** | The token-economy idea and the "use these EXACT values" enum hinting are the real IP. Must be rewritten multi-tenant and precomputed per product-version, not per request. |
| 28 | **Context Ops merge-strategy taxonomy** (`version_link`/`supersede`/`amend`/`partial`/`add_new`) | `SemanticPlatform\backend\app\contextops.py` | fork-and-diverge | **M** | Keep the taxonomy and the frontmatter lineage mutation as a spec. The implementation hard-codes today's date and does synchronous per-document LLM diffs in the request. |
| 29 | **Demo dataset + runbooks** (31-table HR Postgres dump, 13 policy documents) | `SemanticPlatform\sample_data\`, `sample_docs\` | share-as-is | trivial | Genuinely good UAT fixture and golden-test seed corpus, especially the superseded-policy set. Keep it **out** of the product repo. |
| 30 | **Helix executable DDL** | `helixdocx\schema\` — 189 tables | share-as-is → baseline migration | **L** | Convert into the first Alembic revision **after** fixing the five defects and adding `span_id` and `workload_class`. Also add `produced_under_platform_version` to release dossiers, eval certificates and exported OKF bundle manifests — hours now, un-retrofittable later. |
| — | `hard_delete.py` cascades (`soft_delete.py` is dead code) | `services\auth\hard_delete.py:18-31, 73-86` | **do-not-reuse** — and **must be repaired before anything else ships** | — | **Three** runtime `SQLModel.metadata` scans, not one (§4.4): org-scoped, department-scoped, and an FK-walk in `hard_delete_user` that NULLs nullable user FKs and **deletes rows on non-nullable ones**. The `DELETE`s themselves **are** org-filtered — `delete(table).where(table.c.org_id == org_id)` — so earlier text in this set calling `hard_delete_organization` "unfiltered" is wrong; the hazard is that the *set of tables* is chosen at runtime. If Helix tables were ever to share the metadata, an AgentCore org deletion would silently destroy Helix data. 07 §6.1 item 0.4 makes replacing all three scans with checked-in lists a **hard prerequisite for adding `user.org_id`**, because the instant that column exists scan #1 begins issuing `DELETE FROM "user" WHERE org_id = :org`, bypassing both the `delete_member_users` flag and the `skip_user_ids` set. `services\auth\soft_delete.py` has zero importers; users are physically deleted at `api\users.py:1021`. |
| — | `ServiceManager` / `ServiceFactory` / `ServiceType` | `services\manager.py` | **do-not-reuse** | — | Global mutable singleton, enum-driven discovery requiring an edit to `schema.py`, and `import_all_services_into_a_dict()` raises `RuntimeError` if *any* service module fails to import. Registering Helix here couples Helix startup failures to AgentCore's. |
| — | Connector catalogue — **the code** | `api\connector_catalogue.py` (63 KB) | **do-not-reuse** | — | No HTTP API a second product can call, no microservice, and connection attempts run `psycopg2`/`oracledb` inside the AgentCore web process. A Helix ingestion burst could take AgentCore's API down. **The `connector_catalogue` *table*, by contrast, is the one genuine catalogue merge in the estate** — it is a data-source connection registry equivalent to Helix `connections` (§5.1a), and 07 §3.2 rules it into the control-plane spine with a product-local serving row. Reuse the *object*, never this module. |
| — | Evaluation subsystem | `api\evaluation.py` (250 KB, 25 routes) | **do-not-reuse** | — | Hard dependencies on Langfuse traces *and* the model registry *and* agent ids. Reuse the `dataset`/`dataset_item` table shapes as a concept; write Helix's own. |
| — | RabbitMQ / CloudAMQP | `services\rabbitmq\` | **do-not-reuse** | — | One vhost, `agentcore.*` queues on the default exchange, disabled by default. Helix runs on `helix.jobs`/`outbox` with Postgres `SKIP LOCKED` at P0 — the DDL already implements the lease-based queue. |
| — | CI workflows | `agentcore\.github\workflows\` (31 files) | **do-not-reuse** | — | Dormant, un-pruned Langflow OSS CI referencing non-existent Dockerfiles. The only pattern worth copying is `release-management-bump.yml`. |
| — | POC frontend shell | `SemanticPlatform\frontend\src\` | **do-not-reuse** | — | A fork of a hackathon app: ~40% dead code, FOREMAN-blue theme, fake localStorage auth, nine third-party vendor logos. Copy `ui.tsx` primitives and the `streamSSE` reader by hand; fork nothing. |
| — | POC Anti-Pattern Shield, CDC, RBAC matrix | `shield.py`, `cdc.py`, `rbac\__init__.py` | **do-not-reuse** | — | 49 lines with a dead hard-coded rule; production-database triggers no DBA will approve; a six-role matrix the Helix docs already superseded plus an admin fallback that is a security hole. |

---

## 11 · Where I differ from the discovery record

Seven corrections, each with the command that produced the number. These are stated so that no one later has to re-litigate them. **A further eleven, found during the reconciliation against document 07, follow in §11.1 — they are appended rather than folded in, so a reader who remembers the earlier text can see exactly what moved and why.**

| # | Circulating figure | Verified figure | How |
|---|---|---|---|
| 1 | AgentCore has **17** `ServiceType` members | **16** | `sed -n '1,30p' services/schema.py` — the dossier states 17 and then lists 16 |
| 2 | AgentCore has **61** tables | **69** physical tables; 61 carry an explicit `__tablename__`, 8 (`agent`, `department`, `evaluator`, `file`, `organization`, `permission`, `role`, `user`) use SQLModel's default | `grep -rho "table=True" … \| wc -l` → 69; `grep -rhoE '__tablename__…' \| sort -u \| wc -l` → 61 |
| 3 | `super_admin` and `department_admin` have **46** keys each | **47** each, and the sets are identical. `developer`/`business_user` are 29 each and identical — both confirmed | `ast.literal_eval` over the `ROLE_PERMISSIONS` `AnnAssign` in `services/auth/permissions.py` |
| 4 | `PERMISSION_ALIASES` has **~55** entries (dossier 05) or **70** (dossier 07) | **48**; `ROLE_ALIASES` is an empty dict | same AST pass |
| 5 | **35** dormant workflows | **31** workflow YAML files (33 directory entries, including one `.md` and a `matchers/` folder) | `ls .github/workflows` |
| 6 | The POC OKF engine is **~1.1k lines across 9 files** | **544 lines across 10 `.py` files** | `wc -l backend/app/okf/*.py` → `544 total` |
| 7 | `pwc-assets` holds **29** files | **28** | `find . -type f \| wc -l` inside `frontend/src/pwc-assets` |

Two figures I confirmed exactly as stated, because they are the ones most likely to be doubted: **188** Alembic revisions, and **189** `CREATE TABLE` statements across 5,383 lines of Helix SQL with **zero** occurrences of `span_id` or `workload_class` in any of the eight files. Also confirmed: `PERMISSION_VERSION = "v22"` at `permissions.py:369`; `51` `include_router` calls in `api/router.py` with `approvals_router` duplicated at lines 62 and 85, giving **50** distinct routers; `html { font-size: 14.5px }` at `index.css:9`; `--radius: 0.5rem` at `index.css:143` with `borderRadius` derived by `calc()` in `tailwind.config.mjs:328-332`; and **zero** matches for row-level security across the entire Python backend.

### 11.1 Eleven further corrections, found reconciling this baseline against document 07

These were produced by re-opening the source files rather than by re-reading any dossier. Each one had propagated into at least one other document in this set, and several were load-bearing for a migration step.

| # | Circulating claim | Verified finding | Where in this document | How |
|---|---|---|---|---|
| 8 | `services\auth\hard_delete.py` performs **one** runtime metadata scan | **Three.** `_delete_org_scoped_rows` (`org_id` columns), `_delete_department_scoped_rows` (`department_id` columns), and an FK-walk inside `hard_delete_user` over every column whose `foreign_keys` point at `user.id` | §4.4 | direct read of `hard_delete.py:18-31, 73-86` |
| 9 | `hard_delete_organization` is an **unfiltered** delete across every `org_id` table | **Filtered.** Every statement is `delete(table).where(table.c.org_id == org_id)`. The hazard is that the *table set* is resolved at runtime, not that the predicate is missing | §4.4, §10 | `hard_delete.py:19-23` |
| 10 | Users are **soft**-deleted; `soft_delete.py` is live | Users are **hard**-deleted — `await session.delete(target_user)` at `api\users.py:1021`. `services\auth\soft_delete.py` defines `soft_delete_user_hierarchy()` at `:89` and has **zero importers** anywhere in the tree | §4.4 | `grep -rn "soft_delete" --include=*.py src/` returns only the definition site |
| 11 | `model_registry.status` can carry a lifecycle backfill | **`model_registry` has no `status` column at all.** The only lifecycle-shaped columns are `approval_status` and the boolean `is_active`. A `status = 'deprecated'` backfill targets nothing | §5.1 | `grep -n "status" services/database/models/model_registry/model.py` → `approval_status` only |
| 12 | `mcp_registry.status` is available for lifecycle | **Already means health.** `mcp_registry\model.py:44` defaults it to `'disconnected'`; the vocabulary is `{connected, disconnected, error}`. `connector_catalogue.status` is identical; `guardrail_catalogue.status` defaults to `'active'` — three meanings, one column name | §5.1 | direct read of all three model files |
| 13 | Making catalogue `org_id` `NOT NULL` "removes nothing anyone can see" | **False for root.** `_can_access_model`'s `_is_root_user` short-circuit at `api\model_registry.py:349-350` returns `True` **above** the `if not row.org_id: return False` gate at `:351-352`, so NULL-org rows are fully root-visible today | §5.1 | direct read, lines 343-381 |
| 14 | Some AgentCore columns self-maintain `updated_at` | **None do.** `grep -rn "onupdate" services/database/models/` returns **zero** matches, so no `updated_at`-windowed reconciliation over AgentCore tables can be trusted; only a full-table checksum can | §3.1 | as stated |
| 15 | AgentCore "Connectors" is an agent-tool list, comparable to an MCP or skills registry | **It is a data-source connection registry** — `host`, `port`, `database_name`, `schema_name`, `username`, `password_secret_name`, `ssl_enabled`, `tables_metadata`, over `DB_PROVIDERS ∪ STORAGE_PROVIDERS ∪ EMAIL_PROVIDERS` = `{postgresql, oracle, sqlserver, mysql, azure_blob, sharepoint, outlook}`. It is the same object as Helix `connections`. It also has **no approval columns of any kind** | §5.1, §5.1a | `connector_catalogue\model.py`; `api\connector_catalogue.py:24-26` |
| 16 | AgentCore has Departments and Organizations screens that the control plane will replace | **Neither exists.** No such `path=` in `routes.tsx` (57 declarations) and no such directory in `src\pages\` (40). Both appear only as filter dropdowns inside `AdminPage`. The backend agrees: `api\organizations.py` and `api\departments.py` expose **one `@router.delete` each and nothing else** | §6.4 | `grep -n "path=" routes.tsx`; `ls pages/`; `grep -n "@router\." api/organizations.py api/departments.py` |
| 17 | `sideBarFolderButtons\index.tsx` is a **792**-line file | **791** lines, 19 `<SidebarMenuItem>` blocks | §6.3 | `wc -l` → 791; `grep -c "<SidebarMenuItem"` → 19 |
| 18 | AgentCore `root` is a platform operator sitting outside the tenants | **In-tenant.** `api\users.py` writes an org membership row **for root itself** into `user_organization_membership` on every organisation it creates, and `get_permissions_for_role('root')` unions **every row** of the `permission` table. Helix's Root is the opposite design — outside the org model, holding no binding | §4.2 | direct read of the `creator_role == "root"` branch; `permissions.py:453-462` |

**Figures that were already right here and are wrong elsewhere in this set.** Documents 00, 03 and 04 predate the constraint change and carry at least five numbers this document already states correctly. For the avoidance of a second round of re-litigation: `super_admin` and `department_admin` hold **47** identical permission keys (not 46); `api/router.py` makes **51** `include_router` calls yielding **~50** distinct routers (not 52); there are **31** dormant workflow YAML files in 33 directory entries (not 35); the POC OKF engine is **544** lines across **10** files (not ~1.1k across 9); and `frontend\src\pwc-assets` holds **28** files (not 29). The 189 / 191 / 48 table-count dispute in §8.4 is a genuinely open ruling and is **not** a correction — see the first Decision below.

### 11.2 Six further corrections from the final cross-document consistency audit

These were produced by re-running each grep against the source tree while auditing the whole set for numeric agreement. Each had propagated into at least two documents.

| # | Circulating figure | Verified figure | How |
|---|---|---|---|
| 19 | **53** hard-coded brand-red literals across **11** files | **48** literals across **11** code files. Reproducible three ways — `#da2128` alone is **39** occurrences in 13 files; all four spellings across `src/` and `index.html` are **55** in 13 files; all six spellings across `.ts`/`.tsx`/`.css` under `src/` are **61** in 13 code files, of which 10 are the legitimate token definitions in `style\index.css` and 3 are in the dead `style\index copy.css` | `grep -rioE "da2128\|da2121\|da2020\|b81b20\|b81c22\|f0a3a6" --include=*.ts --include=*.tsx --include=*.css src` |
| 20 | The Helix schema pack is **5,596** lines | **5,383** lines across eight files, reproducible by `wc -l` and by an exact newline count. 5,596 could not be reproduced and is withdrawn | `wc -l helixdocx/schema/*.sql` → `5383 total` |
| 21 | `api/cache.py` declares **seven** routes | **Six** — `/status`, `/clear/all`, `/clear/graph/{agent_id}`, `/clear/vertex/{vertex_id}`, `/clear/user/{user_id}`, `/clear/permissions`. The seventh line commonly cited (`:13`) is the `APIRouter(...)` declaration, not a route. **Zero `Depends` on any of them** is unchanged and is the finding that matters | `grep -c "@router\." api/cache.py` → 6; `grep -c "Depends" api/cache.py` → 0 |
| 22 | **11** `--datatype-*` hues | **14** hue pairs / **28** variable names — blue, cyan, emerald, fuchsia, gray, indigo, lime, orange, pink, purple, red, rose, violet, yellow, each with a `-foreground` | `grep -o -- "--datatype-[a-zA-Z0-9-]*" index.css \| sort -u \| wc -l` → 28 |
| 23 | **18** `--ag-*` variables; **~40** `jse-*` rules | **17** `--ag-*` variables in `ag-theme-shadcn.css`; **80** distinct `--jse-*` variables across 99 declarations | `grep -o -- "--ag-…" ag-theme-shadcn.css \| sort -u \| wc -l` → 17; same form for `--jse-` → 80 |
| 24 | **Fourteen cascading** foreign keys onto the catalogue tables | **Fourteen enforced** foreign keys, of which **eleven** are `ON DELETE CASCADE`. The eleven are the ten Context Pulse foreign keys onto `connections` (`03_connect_and_pulse.sql:108, 159, 183, 207, 236, 273, 349, 373, 396, 414`) plus `06_consumption_hub_marketplace_autopilot.sql:592` onto `mcp_servers`. The other three — `04_lifecycle_and_promotion.sql:126` onto `connections`, `06_…:393` onto `model_registry_entries`, and AgentCore's nullable `guardrail_catalogue.model_registry_id` — are plain foreign keys with default `NO ACTION`. The distinction matters: the eleven leave orphans, the three lose an interlock. 03 §7.5 states it correctly and is the canonical passage | direct reading of each cited line |

---

## 12 · What document 07 supersedes in this baseline

Nothing in §§2–9 is retracted — every finding was verified against the source tree and re-verified for this revision. What changed is the **consequence** drawn from a finding, and only in the places listed here. A reader who remembers the earlier text should treat this table as the diff.

| Passage in this document | What it said or implied | What 07 rules instead |
|---|---|---|
| §2.4, on `services\schema.py` | "Adding a service requires editing `services/schema.py`, **which is exactly the file the no-break constraint forbids touching**" | The constraint is lifted. `schema.py` may be edited. 07 §1.3: "nothing may break" = no regressions, proved by expand → dual-write → dual-read → prove → cut over → contract, each step with a named flag, test and rollback |
| §3.2, on the Alembic hazards | Framed as reasons Helix must stay out of AgentCore's migration chain | Still true, and now *also* a defect list AgentCore must fix for its own sake. 07 §6.1 item 0.1 calls the boot sequence — `create_all` before Alembic, with a `DuplicateTable` fallback that `stamp("heads")` instead of running the migration — **the most important item in the document**, and gates every later phase on repairing it |
| §4.2–§4.3, the RBAC findings | Presented as reasons a shared RBAC model is expensive | 07 §3.1 moves identity, roles, the action catalogue and bindings **into** the control plane, with `platform_action_catalogue` keys namespaced `agentcore.<key>` and the root union constrained to `WHERE product = 'agentcore'`. The switch point is `get_permissions_for_role`, **not** `PermissionChecker` — 48 call sites across 19 files, sixteen of them body-level filters |
| §5, the catalogue analysis | "Do not share the table… call-via-api" for Model and MCP | **07 §3.3 as reversed by the single-database ruling: the catalogues are PHYSICALLY UNIFIED** into `platform_model_registry`, `platform_mcp_servers` and `platform_connections`, each carrying both `id uuid PRIMARY KEY` and `UNIQUE (org_id, id)` so both products' existing foreign-key styles resolve natively against one row. The intermediate ruling — governance spine plus a product-local physical serving row — is superseded. The fourteen constraints are re-verified and unchanged in count and polarity: thirteen in Helix's own pack — ten `ON DELETE CASCADE` onto `connections` in `03_connect_and_pulse.sql` (`:108, :159, :183, :207, :236, :273, :349, :373, :396, :414`), an eleventh at `04_lifecycle_and_promotion.sql:126`, and two in `06_consumption_hub_marketplace_autopilot.sql` (`:393` onto `model_registry_entries`, `:592` onto `mcp_servers`) — plus AgentCore's own `guardrail_catalogue.model_registry_id → model_registry.id` (`services/database/models/guardrail_catalogue/model.py:34`). **Every one of them was severed by a *database* boundary and none is severed by a *name prefix*, which is precisely why the split is no longer needed.** The price, stated because it is real: unifying the catalogues makes a future move of Helix to its own server *harder*, not easier — three foreign keys that cross nothing today would then cross a server boundary |
| §6.1–§6.2, the token layer | A restyle costed as an edit to AgentCore's shipped `index.css` | 07 §7.4 extracts `@pwc/design-tokens` and `@pwc/ui` rather than copy-and-converge, and forbids moving brand colour onto `--primary` — black in light, white in dark, consumed as a *neutral* (`bg-primary`/`text-primary` appear in **121** source and style files, inside the wider 3,789-occurrence / 326-file semantic-token surface of §6.1), and aliased at `style\ag-theme-shadcn.css:18` as `--ag-checkbox-checked-color: hsl(var(--primary)) !important`, which would turn every AG Grid checkbox in the product brand-coloured in one commit, unoverridably |
| §10 rows 9–12 | `share-as-is (read-only)` for identity; `call-via-api` for the catalogues | Superseded by 07 §3, as set out in the preamble to §10 above |
| The "Decisions required" list below | Items 2, 3, 4, 7 and 8 are all posed as *"…but that requires editing AgentCore, which requirement 5 forbids"* | That branch of each question is closed. The live decisions are **D19–D30 in 07**, of which D21 (publish the `role_actions` seed matrix) and D22 (ratify the catalogue placement ruling) are the two that block the most work |

---

## Decisions required

**These were written under the old constraint and are retained for the record rather than rewritten, so that the shape of the earlier argument stays visible.** Read them with this key:

- **Still live and still unruled.** Item 1 (189 / 191 / 48 tables) — the single most blocking open question in the whole set, and 07 does not resolve it. Item 10 (the PwC palette ruling and the licensed brand assets). Item 13 (funding for the missing tracks) — now **five**, not four: the lifted constraint adds the AgentCore expand-contract migration, which no earlier version of any plan could have contained, and it must not be absorbed into the control-plane track. To be answered as dependency order and effort rather than against a date, per 07 §11 and [05 §2.3](05_Build_Roadmap_and_Workstreams.md).
- **Superseded by 07's decisions D19–D30; read them there.** Item 2 → **D19** and 07 §2.2 — ~~three databases: `platform`, `agentcore`, `helix` on one Azure Flexible Server~~ **superseded by the client's single-database ruling.** There is **one** database, the existing production `agentcore`, holding all three products namespaced by table-name prefix inside `public`. What survives from the old answer, and is now doing all the work, is the process-level separation: the control plane keeps its own `MetaData()`, its own `alembic_version_platform` and advisory lock `770311`, and its own database login. See item 2 below for the fully restated ruling and [07](07_Platform_Control_Plane.md) §2.2 for the governing text. Item 3 → 07 §6.1 item 0.5, which fixes `api/cache.py` outright rather than negotiating around it. Item 4 → **D19**/**D21**: RBAC is neither "shared tables" nor "consistent mapping" but *moved*, with keys namespaced `agentcore.<key>`. Item 7 → 07 §2.2 and §7.1: one origin, path-mounted, `access_token_ag` host-only with no `domain` attribute. Item 8 → **D22**, the catalogue placement ruling.
- **Open in substance, and sharper in 07.** Item 5 (per-seat versus per-tenant entitlement) → 07 §3.1 and the `entitlement.changed` event. Item 6 (token strategy) → answered as RS256 + JWKS with the control plane as **sole issuer**, but with a hard ordering constraint in 07 §6.5 that reverses into a product-wide 401 if ignored. Item 9 (provider quota split) → still unanswered commercially, and 07's Open Questions note that until it is, allocations default to 100% AgentCore. Item 11 → **D30**.
- **Reversed outright.** Item 12 recommends "copy `components/ui` into Helix now, converge later". **07 §7.4 rules the opposite** — extract `@pwc/ui` — on the explicit ground that the copy-first recommendation was justified only by the risk of touching files AgentCore ships from, which was purely a function of the lifted constraint, and that copying guarantees the drift the client is paying to prevent.

1. **Which data model is the build target — 189, 191 or 48 tables?** A W1 deliverable produced by the plan of record (`Context_Helix_Data_Architecture`, v2.0, 48 tables) contradicts the 189-table executable pack, and the newest artefact specifies the smallest model. No track can safely persist anything until this is ruled. *Owner: architect. Needed before W3.*
2. ~~**Database topology: separate database on AgentCore's Flexible Server, separate schema, or a separate server?** Recommended: separate database with its own PgBouncer endpoint in transaction mode on 6432. A separate server removes the `azure.extensions` allowlist change from AgentCore's blast radius and should be priced. A separate *schema* survives Alembic isolation but leaves Helix exposed to `hard_delete_organization`.~~ **SUPERSEDED — the client has ruled, and this is no longer a decision.** *"Ok. Then I will proceed with 1 DB only."* **One** PostgreSQL database, the existing production `agentcore` on the existing General Purpose Azure Flexible Server, holding all three products under three table-name prefixes inside `public`. The reasoning above was sound when written and is not disowned; it is now *paid for differently*, and the four mandatory CI-tested conditions in [07](07_Platform_Control_Plane.md) §2.2 are the bill: separate version tables (`alembic_version` / `alembic_version_platform` / `alembic_version_helix`); `include_object` filters in **all three** `env.py` files, AgentCore's a deny-list on `helix_`/`platform_` and the other two allow-lists on their own prefix; separate processes with separate `MetaData()`, `sqlmodel` forbidden as a dependency of the Helix and platform packages; and per-product `GRANT`/`REVOKE` re-applied by a reconciler function each lineage calls as its last migration step. The `hard_delete_organization` exposure this item cited is now closed by condition 3 rather than by topology — Helix and platform tables never enter `SQLModel.metadata`, so the runtime sweep cannot see them. **The accepted costs are not mitigated and must not be presented as such:** the product boundary is a privilege table plus three Python functions rather than a property of the server; every new table needs its revoke; the three filters are load-bearing forever (AgentCore's failing is loud, a `RuntimeError` at boot; the other two fail quietly, as a `drop_table` in a generated script); the blast radius spans all three products; the `azure.extensions` allowlist change this item wanted to price out of AgentCore's blast radius is now **inside** it, with all six extensions installed in AgentCore's own database; and **point-in-time recovery is all-or-nothing — Helix cannot be restored to Tuesday without restoring AgentCore to Tuesday.** *And one thing genuinely remains open and blocking:* what database account AgentCore connects as in production. If it is the Flexible Server administrator, condition 4 does not hold and the tenancy guarantee cannot honestly be claimed — see Open questions below.
3. **Redis: a separate Azure Managed Redis instance, or a shared instance with a mandatory `helix:` prefix plus an approved patch to AgentCore's unauthenticated `flushdb` endpoint?** The latter requires editing AgentCore, which requirement 5 forbids without explicit sign-off. Note DB-index isolation is unavailable because cluster mode defaults on.
4. **RBAC: genuinely shared or merely consistent?** Shared means adding a nullable `product` column to `role` and `permission`, changing `_get_permissions_for_role_db()` in the same migration, scoping the `root` all-permissions query, and bumping `PERMISSION_VERSION` — all on live AgentCore tables. Consistent means two table sets and a documented mapping. These have very different blast radii. Note also that `department_admin` and `super_admin` are permission-identical, so the headline mapping maps a label, not a capability set.
5. **Do entitlements attach to the user or to the organisation** — is Helix sold per seat or per tenant? This decides whether `user_product_entitlement` or `org_product_entitlement` is the primary table, and nothing like either exists today.
6. **Token strategy: keep HS256 with a new `aud`/`products` claim, or move to RS256 + JWKS** so Helix verifies but cannot mint? The current single symmetric `SECRET_KEY` also derives the Fernet key for stored secrets, so sharing it means a Helix compromise mints AgentCore root tokens and decrypts AgentCore secrets.
7. **Where does the shared session live** — same origin with a path split, same parent domain with `COOKIE_DOMAIN` set, or a separate identity service? `access_token_ag` currently has `HttpOnly=False` and `COOKIE_DOMAIN=None`. Widening the domain widens AgentCore's XSS blast radius to Helix.
8. **Model and MCP Catalogue integration mode: call AgentCore's `/api/models/registry` and `/api/mcp/registry`, or call `model-service`/`mcp-service` directly?** Direct calls bypass all tenancy filtering and expose a route returning decrypted provider keys. Recommended: a thin tenant-filtering catalogue gateway, and no `backend_service_api_key` for Helix ever.
9. **Provider quota split.** AgentCore already runs `ratelimit:rpm:{model_id}` / `ratelimit:tpm:{model_id}` buckets from two services against one Azure OpenAI quota, with `fail_mode` open. Either the two products share one bucket namespace keyed on the same `model_id`, or the quota is split administratively per product. Doc 08's "strictly below the endpoint ceiling" guarantee fails otherwise.
10. **PwC palette ruling.** Three PwC oranges are in live official use — `#D04A02` (Office theme), `#FD5108` (logo swoosh), `#F05422` (Global publications). PwC Brand must rule which is primary, and must supply the licensed fonts, logo SVGs and dark variants. Also: does the PwC theme keep `--primary` neutral (currently black/white across 326 files) or move brand colour onto it, which would repaint those files?
11. **MiCore / Motherson brand position.** Who owns the MiCore name and the Motherson marks in the shipped AgentCore UI; whether PwC re-theming may remove them; and whether Helix may be sold into Motherson while Motherson runs AgentCore. Commercial, not engineering, and it gates requirement 6.
12. **Is the npm-workspace extraction (`@pwc/ui` + `@pwc/tokens`) funded before Helix v1, or do we copy `components/ui` into Helix and converge later?** The extraction is the single biggest AgentCore-regression risk in the programme. Recommendation: copy now, converge later; ship the token package first as an additive layer that changes nothing.
13. **Which four missing tracks are funded** — Platform Foundation (schema, RLS, migrations, CI assertions), Experience (design system, PwC tokens, shell, AgentCore restyle), Seam (common login, product picker, entitlement, non-regression) and Infrastructure (IaC, environments, observability, DR)? None appears in the plan of record. Without them, requirements 1, 3 and 6 cannot be met at any date.

---

## Open questions

- **BLOCKING · What database account does AgentCore connect as in production?** The single-database ruling promoted this from hygiene to gate. If the answer is the Azure Flexible Server administrator, condition 4 of 07 §2.2 does not hold — an administrative account reads every table in its own database regardless of grants, and `BYPASSRLS` or superuser voids `FORCE ROW LEVEL SECURITY` on every `helix_` and `platform_` table while every policy still appears in `pg_policies`. Under three databases an admin on `agentcore` was still outside `helix`; under one database there is no outside. **Until it is answered, no document in this set may claim the tenancy boundary is enforced, and the namespace-exclusive grant test passes while proving nothing.** The only checked-in evidence points the wrong way — `scripts\keyvault_master.env:6` gives `postgresql+psycopg://postgres:***@localhost:5432/agentcore`, username **`postgres`** (verified) — which is a localhost value and may not be the production string, but it is the only artefact in the repository and it names the superuser. Answered by one query against production, not by inference: `SELECT rolname, rolsuper, rolbypassrls, rolcreaterole, rolcreatedb, pg_has_role(rolname,'azure_pg_admin','member') FROM pg_roles WHERE rolname = current_user;`. **Unknown — must be verified.**
- **Does AgentCore's runtime role own the 69 existing tables, or is ownership held by a separate account?** Decides whether the ownership transfer in 07's Gate 0.5 is needed and how large it is. **Unknown — must be verified.**
- **What is the Flexible Server tier and its configured `max_connections`?** The connection budget is now shared across one server by all three products — AgentCore's 20 + 30 overflow per worker across `(cpu_count() * 2) + 1` workers, plus the control plane, plus five Helix services. The arithmetic cannot be done without the tier, and Burstable would additionally disable the built-in PgBouncer. **Unknown — must be obtained; do not invent a number.**
- **Is `ltree` permitted on this Flexible Server via the `azure.extensions` allowlist, and is the deployed pgvector ≥ 0.8?** Both extensions now land in AgentCore's own database rather than a separate one, so the change-advisory conversation is materially different from the one already filed and there is no separate database or server to fall back to. **Unknown — must be obtained.**
- **Where does the AgentCore backend actually run — Azure App Service or AKS?** Both signals are present (`agentcore-{sa,eg}.azurewebsites.net` versus `AGENTCORE_IS_POD` and "AKS Managed Identity" comments). The answer determines whether Helix gets its own Container Apps environment, its own App Service plan, or an AKS namespace. **Unknown — must be obtained from the AgentCore platform team.**
- **Where is the real deployment pipeline, and where is the missing `docker/` directory?** No IaC, no Azure deploy job, no backend or frontend Dockerfile in the checkout. **Unknown — must be obtained from the AgentCore platform team, together with the Helm chart repo that `agents.yaml` targets.**
- **Is the deployed Redis genuinely in cluster mode?** `REDIS_CLUSTER_ENABLED` defaults True in code; the actual `REDIS_CLUSTER_POLICY` in the deployed environment is **unknown — must be confirmed before any isolation design is committed.**
- **Are the credentials in `agentcore\scripts\keyvault_master.env` live?** If yes, rotation must precede any Helix work touching the vault. Note also that all three regions share the same `BACKEND_SERVICE_API_KEY` value, and that key mints a synthetic root superuser on every spoke.
- **What is the Helix Gateway's MCP transport?** AgentCore's MCP client implements SSE and STDIO only and raises "Unknown transport type" for anything else. If Helix exposes streamable-HTTP, AgentCore cannot mount it without a code change, and requirement 5 is at risk. **Unknown — must be obtained from the Gateway implementation team.**
- **What is the revocation propagation latency across the seam?** Doc 07 promises "instant per-grant revoke"; AgentCore's MCP auth is a *static* encrypted headers dict resolved from Key Vault at connect time with no OAuth flow and no refresh. **Unknown — must be measured.**
- **Which is authoritative at runtime for AgentCore RBAC — the hard-coded `ROLE_PERMISSIONS` dict or the `role`/`permission`/`role_permission` tables?** Both exist, `POST /api/roles/restore-defaults` rewrites the DB from the code constant, and `get_permissions_for_role` must be traced end to end before any mapping is signed off.
- **How many platform environments will exist, in which subscriptions and resource groups, and with which Entra app registrations?** No document specifies this. AgentCore has exactly one GitHub Environment and encodes dev/uat/prod as table names.
- **Who owns and operates the self-hosted Langfuse, at what version and what capacity?** The `agentcore\langfuse` directory is empty and gitignored, provisioning is pinned to a `LANGFUSE_SCHEMA_LOCK` fingerprint, and Doc 17 rejects Langfuse for Helix on residency grounds. The trace-store split at the AgentCore↔Helix boundary is undesigned.
- **Which Prometheus/Grafana is authoritative** — the self-hosted pair (defaults are localhost) or Azure Managed Prometheus? Helix's observability plan depends on the answer.
- **Do the BRD and ADD exist?** Neither is present at `helixdocx\` or `SemanticPlatform\`, and both are named W1 deliverables in the plan of record. Same for the Product Vision Document, Market Analysis Report, Product KPI Framework, OpenAPI specifications, Security Architecture + Access Control Matrix and CI/CD Design. **Unknown — must be obtained from the delivery lead.**
- **Have the six items in `Context_Helix_Change_Request.md` (A1–A5, Set B) been applied to the shipped schema?** A5 is self-described as "a data-disclosure bug, not a tidiness issue" — `concept_selector` is stored but never enforced at compile or query time.
- **Is `MiBuddy-Backend/` a dead placeholder or a separately-deployed live service?** It is present but empty and gitignored. If it is still deployed, it is another shared-database consumer nobody has accounted for.
- **Was Doc 10 written before or after `TECH_STACK.md`, and which does the client consider authoritative?** Both are v1.0-dated in the same pack, TECH_STACK cites Doc 10 as the standing commitment, and they contradict each other on the compute substrate (Kubernetes versus Azure Container Apps), the search/vector topology, and whether the P3 BYO-cloud commitment survives. Nobody has ruled.
