# Doc 10 · Platform Infrastructure, Scale & Reliability — full briefing for the infrastructure workstream

**Doc 10 (`C:\Users\durej\Downloads\helixdocx\helixdocx\10_Platform_Infra_Scale_and_Reliability.md`, 140 lines) is the only document in the pack that describes how Context Helix runs in production, and no discovery analyst opened it. It contains the reference deployment topology, the eight-row MVP→production migration map, a scale model with named design targets, an HA/DR/SLO section that carves out an RPO-0 exception for the Decision Ledger, an observability-and-FinOps section, four distribution editions, a platform-versioning section whose data model the SQL pack already implements, a six-step non-big-bang migration sequence, a P0–P3 infrastructure phasing, and four decisions put to leadership. It is a good document. It is also written as though the estate were greenfield, it predates `TECH_STACK.md` and is contradicted by it on the single largest question (Kubernetes vs Azure Container Apps), it contains zero cost figures against design targets 20–30× larger than the only costed scenario on disk, and its §5 P0 list cannot be delivered inside the ~20 engineer-days the live plan of record allocates to deployment and go-live. Everything below is reproduced faithfully with line citations, then reconciled against `TECH_STACK.md` (214 lines) and against AgentCore's verified actual infrastructure.**

---

## 0 · Provenance and standing

Doc 10 is v1.0-dated with the rest of the pack. `TECH_STACK.md` is a later, Azure-specific refinement that explicitly cites Doc 10 twice — §7 opens "Doc 10 commits to BYO-cloud and on-prem in P3" (TECH_STACK.md:191) and §2's IaC row reads "Doc 10's P3 BYO-cloud commitment makes every Bicep line a future rewrite" (TECH_STACK.md:41). Where they disagree, TECH_STACK is the later and more specific artefact and should generally win, **but its own internal contradictions (§ below) mean it cannot simply be stamped as authority without a ruling.**

Doc 10 §2 (lines 9–11) states the baseline: three hand-started uvicorn processes plus a Vite dev server, compiles and LLM calls inside the API process, SQLite `platform.db`, bundles as loose files on local disk, no queue/cache/object-store/search service, no containers, no CI/CD for deploys, no metrics/tracing/alerting, "backups = whatever the laptop has". **This describes the Helix POC at `C:\Users\durej\Downloads\SemanticPlatform`, not the enterprise.** AgentCore is already Postgres-backed and hard-fails without `DATABASE_URL` (`agentcore\src\backend\base\agentcore\services\settings\base.py:596-601`), already runs on Azure (Key Vault `https://micore-dev-kv1.vault.azure.net/` at `scripts\keyvault_master.env:2`; App Service origins `agentcore-sa.azurewebsites.net` / `agentcore-eg.azurewebsites.net`; AKS pod behaviour gated by `AGENTCORE_IS_POD`), already uses Azure Managed Redis with Entra streaming-token auth, already uses Azure Blob via managed identity, and already runs Prometheus/Grafana and a self-hosted Langfuse. Doc 10's §2 therefore understates the organisation's actual position by a very wide margin, and any partner-facing restatement must say so.

---

## 1 · §3.1 — Reference deployment (SaaS, Kubernetes)

Reproduced verbatim from lines 17–37:

```
                    ┌── Edge: WAF/DDoS · TLS · CDN ──┐
                    │      API Gateway / Ingress      │
        ┌───────────┴───────────┬────────────────────┴──────────┐
        │ Control-plane API     │ Consumption Gateway (Doc 07)  │   stateless,
        │ (FastAPI, HPA)        │ (separate deployment + HPA)   │   autoscaled
        └───────┬───────────────┴───────────────┬───────────────┘
                │            Queue / event backbone (Doc 05)     │
        ┌───────┴────────┬─────────────────┬────────────────────┐
        │ Compile/derive │ Connector       │ Ingestion/OCR/     │   worker pools,
        │ workers        │ runtime (sandbox)│ eval workers       │   KEDA-scaled
        └───────┬────────┴─────────────────┴────────────────────┘
   ┌────────────┼──────────────────────────────────────────────────────┐
   │ PostgreSQL (HA, RLS)  ·  Object storage (bundles/docs/versions)   │
   │ Ledger: hot in Postgres · WORM object tier, 7 yr (Docs 09/17)     │
   │ Redis (cache/sessions/rate-limits)  ·  Search+vector service      │
   │ Managed git service (per-org repos)  ·  KMS (Doc 03)              │
   └───────────────────────────────────────────────────────────────────┘
   Observability: OpenTelemetry → metrics/logs/traces stack · SIEM export
   Plus: customer-side On-Prem Connector Runtimes (Doc 04) connecting outbound-only
```

Four "key separations, each fixing a real MVP failure mode" (lines 39–43):

1. **API vs workers** — "anything >250 ms of CPU or any external call (compile, derive, LLM, connector I/O) is a queued job with progress events"; the demo's in-process compile stream becomes a job the UI subscribes to, "same UX, real spine". This threshold is echoed in the DDL: `schema/07_ledger_and_infrastructure.sql` §7.4 comment — "Anything over ~250ms of CPU or any external call becomes a job with SSE progress events, so the API stays responsive at any load."
2. **Control plane vs Gateway** — consumption traffic (agent QPS) scales independently of authoring traffic and can be region-pinned (Doc 02).
3. **Connector sandbox pool** — "untrusted-by-design (Doc 04 §3.1), egress-restricted, separately schedulable."
4. **Copilot** — "remains what it accidentally already is — a reference consumer that holds a real grant and consumes through the Gateway with no privileged path (Doc 16 §9)… origin is a scaling/product choice, not a trust boundary."

**Deployable-unit count implied: seven.** Control-plane API, Consumption Gateway, Copilot, compile/derive worker pool, connector-runtime sandbox pool, ingestion/OCR/eval worker pool, plus edge. TECH_STACK.md:210 independently names three of these as always-on (`minReplicas: 1` on API, Gateway and copilot) with "workers and Pulse ingestion scale to zero; that is where the savings are."

---

## 2 · §3.2 — The MVP → production migration map, reproduced in full

Verbatim, lines 47–56:

| Today | Becomes | Notes |
|---|---|---|
| SQLite `platform.db` | PostgreSQL (managed, HA) with RLS | The single highest-leverage change; unblocks Docs 01/02 |
| Bundles on local disk | Object storage + managed per-org git repos | Signed tags = promotion/audit spine (Doc 06) |
| In-process compile/sync | Queue + worker pools with job records & SSE progress | Preserves the live-stream UX |
| In-process retrieval | Dedicated search+vector service, per-org namespaces, per-version indexes | Warm last-N versions → instant rollback (Docs 06/07) |
| `.env` secrets | KMS-backed Secrets Service (Doc 03) | |
| Hand-started uvicorn | Containers, Helm charts, GitOps CD, blue-green for API/Gateway | |
| No telemetry | OpenTelemetry everywhere; RED+USE dashboards; per-org usage metering | Feeds Analytics *and* billing |
| Ledger rows in SQLite | Postgres (hot, 13 mo) **+ a WORM object tier with a 7-year immutability policy** (Doc 17 §D) | The only dataset carrying a *regulatory* retention obligation — so it is the only one whose storage lifecycle is a compliance control rather than a cost decision. Sizing, tiering and cross-region replication of the WORM tier are capacity planning, not an afterthought |

Row 8's cross-reference resolves: Doc 17 §D.2's telemetry table at `17_Observability_Evaluation_and_Guardrails.md:194` gives Retention as "13 mo hot / 7 yr WORM" for the Decision Ledger, 13 mo for metrics, 7–30 d for traces/logs. Row 4's "warm last-N versions" is implemented in DDL: `helix.serving_indexes` (`schema/07_ledger_and_infrastructure.sql:602`) with `state IN ('building','warm','cold','failed','evicted')` and the table comment "Last N=3 Prod versions stay warm — the same property that makes rollback instant."

---

## 3 · §3.3 — Scale model, and the design targets

Verbatim, lines 60–67:

| Axis | Driver | Mechanism |
|---|---|---|
| Gateway QPS | Agent adoption | Stateless HPA + Redis-backed rate limits + serving-index reads |
| Compile/derive throughput | Lakes × source size × change rate | KEDA worker scaling on queue depth; per-org weighted fair scheduling (Doc 02) |
| Event volume | Pulse tiers (Doc 05) | Partitioned queue topics; batch/debounce at the derivation planner |
| Storage | Documents + versions | Object-store native; lifecycle tiering for archived versions |
| LLM spend | Authoring + answering | Catalogue Hub budgets/caps (Doc 08); batch authoring windows |
| LLM throughput | Concurrent authoring + answering against a shared provider quota | Redis token buckets per (model × workspace × task slot) enforcing the **RPM/TPM limits defined in Doc 08 §3.1** — the same Redis as Gateway rate limiting, and deliberately held below the provider ceiling so the platform throttles before the provider does |

**Design targets, to be validated in P1 load tests (line 69):** 100 orgs · 1,000 workspaces · 5,000 Lakes; **10k Gateway QPS aggregate**; **50M change events/day**; a single Lake with **50k concepts and 100k documents** compiling incrementally without full rebuilds.

Line 71 is the narrative check ("a busy Monday"): at 09:00 three tenants start 50 compile jobs while agents push 2,000 questions/min; per-org fair scheduling stops Tenant A's 40 jobs starving Tenant B's 2; "if the queue ever backs up, *authoring* slows first — consumption is architecturally the last thing allowed to degrade."

**Verification of the Doc 08 cross-reference:** `08_Catalogue_Hub_Models_and_MCP.md:24` records RPM/TPM/max-concurrency "from the provider contract for this endpoint — the ceiling everything below is budgeted against", and `:59` specifies "a **token bucket per (model × workspace × slot)** — TPM counts *input + output*… The sum of workspace allocations is held **strictly below** the endpoint ceiling: the platform must hit its own limit first, because a provider-side 429 is an outage the platform cannot attribute, throttle fairly, or explain." Doc 10 §3.3 is faithful to it.

**New finding — this row collides with AgentCore.** AgentCore already runs Redis token buckets under keys `ratelimit:rpm:{model_id}` and `ratelimit:tpm:{model_id}`, with `rate_limiter.py` vendored **verbatim** into both `src\services\model-service\app\services\rate_limiter.py` (:33-36, :230-235) and `src\services\guardrails-service\app\services\rate_limiter.py` (:6-7, :258-263), carrying a header comment warning that diverging key formats would break the shared-bucket guarantee. If Helix consumes AgentCore's Model Catalogue over HTTP (the recommended integration), Helix's Doc 08 buckets and AgentCore's buckets become **two independent limiters against one Azure OpenAI provider quota** — which destroys exactly the property Doc 10 §3.3 is buying ("deliberately held below the provider ceiling"). Either the two products share one bucket namespace keyed on the same `model_id`, or the provider quota must be split administratively per product. This is unresolved in every document.

**The design targets are uncosted.** TECH_STACK §5 prices a pilot of "3–5 orgs, ~100 users" at ~$2.5–5k/month. Doc 10's target is 100 orgs. No capacity model exists on this machine — **unknown, must be obtained from a capacity model nobody has built.**

---

## 4 · §3.4 — Reliability: HA, DR, SLOs, degradation

- **HA (line 75):** "multi-AZ everything; Postgres with synchronous replica + automated failover; queue and Redis clustered; zero-downtime deploys (blue-green API/Gateway, drain-aware workers)."
- **DR (line 76):** "continuous DB PITR + cross-region object/git replication. Targets: **RPO ≤ 5 min, RTO ≤ 4 h** (standard tier); documented, *rehearsed quarterly* — a game-day, not a slide."
- **The Ledger exception (line 77), the most important paragraph in the document:** a 5-minute RPO means a failover may drop the last five minutes of writes. For every other dataset that is recoverable annoyance; for the Ledger it "silently contradicts the guarantee the rest of the pack is built on (*'append-only, unalterable even by a Super Admin'* — Doc 01 §3.3), because **a record that can be lost is not an immutable record.**" The Doc 09 hash chain makes loss *detectable* rather than silent — "necessary but not sufficient: 'we can prove entries are missing' is a weaker promise than the one made to auditors." Therefore **"ledger appends commit synchronously to the replica before the originating action is acknowledged — the action and its audit record share a fate."** Affordable because the Ledger is low-volume append-only traffic. (Cross-reference verified: `01_RBAC_and_Approval_Workflows.md:184` — "The Ledger is immutable — append-only, and unalterable **even by a Super Admin** (Doc 09).")
- **SLOs (line 78):** "Gateway availability 99.9%, p95 answer < 4 s (Doc 07); control-plane availability 99.5%; freshness SLOs per Pulse tier (Doc 05). Error budgets gate feature-vs-hardening prioritization — the honest mechanism for 'when do we slow down'."
- **Degradation ladder (line 79):** source down → context-only answers (flagged); LLM provider down → registry fallback chain (Doc 08); queue backlog → authoring throttles before Gateway degrades. "Consumption is the last thing allowed to fail."

**Two defects found in §3.4.**

*(a) Circular SLO attribution.* Doc 10:78 attributes the numbers to "(Doc 07)". `07_Consumption_and_Agent_Gateway.md:67` attributes them to "(Doc 10)": "SLOs (Doc 10): p95 search < 300 ms; p95 grounded answer < 4 s; availability 99.9% — measured and published per org." Neither is the source of record. `17_Observability_Evaluation_and_Guardrails.md:116` records the intended direction as "SLO *values* (07 §3.4 → 10 §3.4)", i.e. **Doc 07 owns them**. Doc 10 §3.4 also **omits p95 search < 300 ms**, which Doc 07:67 carries. Correct Doc 10, do not correct Doc 07.

*(b) The RPO-0 mechanism has no named target.* "Synchronously to the replica" does not say *which* replica. Azure Database for PostgreSQL Flexible Server zone-redundant HA is in-region; TECH_STACK.md:42 separately specifies a "cross-region read replica in South India" for DR and warns "Geo-restore alone will not meet RTO ≤ 4h". If the synchronous target is the in-region HA standby, Ledger RPO 0 holds against **zonal** failure only, and a regional loss can still drop ledger appends — reintroducing exactly the failure Doc 10 §3.4 argues is unacceptable. **Whether Flexible Server can synchronously commit to a cross-region replica is unknown — must be verified against Azure product documentation and confirmed with Microsoft before this SLO is published.** This is a P0 verification item, not a design detail.

---

## 5 · §3.5 — Observability & FinOps

- **Three signals, one correlation ID, end-to-end (line 83):** "a Gateway answer traces through PEP → retrieval → SQL → LLM with per-hop latency; a Pulse event traces from capture to lake commit. Ledger entries carry the trace ID — auditability and debuggability become the same motion."
- **Golden dashboards per plane (line 84):** Connect health, Pulse lag, compile queue, Gateway RED, LLM spend — "+ alert catalogue with runbooks."
- **FinOps (line 85):** "per-org cost attribution (compute-seconds, storage GB, LLM tokens, egress) rolled into Analytics; margin per org visible internally; caps enforce fairness (Doc 02). This is also the metering foundation for usage-based pricing (Doc 07 §3.5)."

**Both are already in the DDL, and the fit is exact.** `helix.cost_attribution` (`schema/07_ledger_and_infrastructure.sql:334-352`) carries precisely `compute_seconds`, `storage_gb`, `llm_tokens`, `llm_cost_usd`, `egress_gb`, `gateway_requests`, keyed `UNIQUE (org_id, workspace_id, lake_id, day)`, with the comment "Internal margin-per-org lives in a platform-only global table, never exposed to `app_rw`." `helix.ledger_entries` carries `correlation_id` and `trace_id` (`:40-41`) with `CREATE INDEX ON ledger_entries (org_id, correlation_id)` at `:57`; `decision_ledger_answers` carries `trace_id` at `:144`; `jobs` carries both at `:406-407`.

**But the trace join is only half-built.** Fact D holds: `span_id` appears **zero times** in the 5,383-line schema pack. Doc 10 §3.5's claim ("Ledger entries carry the trace ID") is satisfied at *trace* granularity; Doc 17's ledger-to-*span* join is not implementable as shipped. Add `span_id` to the ledger and gateway-request rows in the baseline migration.

---

## 6 · §3.6 — Distribution editions

Verbatim, lines 89–94, plus line 96:

| Edition | What | When |
|---|---|---|
| **SaaS (multi-tenant)** | The reference deployment above | P0–P2 |
| **Dedicated SaaS** | Same charts, isolated namespace/cluster + silo DB (Doc 02) | P2 |
| **BYO-cloud** | Customer's AWS/Azure/GCP account via the same Helm/IaC, our operators | P3 |
| **On-prem/air-gap profile** | Trimmed profile (no external SaaS deps; registry-mirrored images; self-hosted models via Doc 08) | P3, demand-gated |

"One codebase, one chart family, profiles — never forks."

---

## 7 · §3.7 — Platform versioning & migration state, and the unsolved risk

Doc 10 line 100 states the gap plainly: "Everything above versions *tenant* artifacts… Nothing versions **the platform itself**, and the question *'which Helix version is this deployment running, and which migrations have applied to it?'* has no answer today. It is owned by **Root** (Doc 01 §3.1.1) and lives on the global control plane."

Four records (lines 104–107):

| Record | Contents |
|---|---|
| **Platform release** | Semantic version, release notes, artifact digest, published-at, published-by. **One release is active at a time**, closed out when its successor publishes |
| **Schema migration state** | Every migration applied: id, checksum, applied-at, applied-by, duration. A checksum mismatch against the shipped migration set is a **hard startup failure**, not a warning |
| **Upgrade history** | From-version, to-version, outcome, rollback pointer |
| **Action catalogue version** | The persona→action mapping in force (Doc 01 §3.1.1), versioned with the release so a tenant can see which catalogue governs them and diff two versions. Never edited out of band |

Publishing is a **gated act requiring two Root operators** (line 109, Doc 01 §3.5). Current version readable by everyone; history, migration state and the publish action are Root-only (line 111). **Not in scope at P1** (line 115): per-org version pinning and staged rollout waves — "designing it before those ship would be inventing requirements."

**Good news for the workstream: this is the one part of Doc 10 that is already fully specified in executable DDL.** `schema/01_global_control_plane.sql:93-107` defines `platform_versions` with `artifact_digest text NOT NULL`, `published_by`/`approved_by` both `NOT NULL REFERENCES platform_operators(id)` and — critically — `CHECK (published_by <> approved_by)`, so **dual control is enforced by the database, not by application code**. `:109-110` gives `platform_versions_active_uk ON platform_versions ((superseded_at IS NULL)) WHERE superseded_at IS NULL`, the one-active-release invariant. `:114-121` gives `schema_migrations(id, checksum, applied_at, applied_by, duration_ms, platform_version)`. `:125-134` gives `platform_upgrades(from_version, to_version, outcome CHECK IN ('succeeded','rolled_back','failed'), rollback_of, started_at, finished_at, notes)`. `action_catalogue` exists at `:190`.

**§3.7's unsolved risk, quoted (line 113):** "Tenant artifacts are produced *under* a platform version: a release dossier, a `manifest_digest`, an eval certificate and an exported OKF bundle all encode assumptions about the code that produced them. When the platform upgrades beneath a two-year-old dossier, whether that dossier still verifies is currently **undefined**. The cheap mitigation is to stamp the producing platform version onto every signed artifact now, so the question is at least *answerable* later; the full compatibility contract — which platform versions can verify which artifact generations — is deliberately deferred rather than half-designed here."

The DDL carries the same risk as a comment at `01_global_control_plane.sql:136-143`, ending "The full compatibility contract is deferred rather than half-designed." **Action for the workstream: the cheap mitigation is a schema change, and it is not in the schema.** Adding a `produced_under_platform_version text REFERENCES platform_versions(version)` column to `release_dossiers` (`04_lifecycle_and_promotion.sql:311`), to eval certificates, and to exported OKF bundle manifests costs hours now and is un-retrofittable later — every artefact signed before the column exists is permanently unattributable. Put it in the baseline migration, before first Prod promotion. This is the highest-leverage single item in Doc 10.

**AgentCore parallel worth naming:** AgentCore already has release management — `POST ${RELEASE_API_URL}/api/releases/bump` called from CI (`agentcore\.github\workflows\release-management-bump.yml:42-53,86-92`), a `product_release` table, and a `package` inventory. It has **no** dual control, **no** artifact digest, and **no** migration-checksum enforcement. It is a precedent to point at in conversation, not a component to reuse.

---

## 8 · §4 — Migration path from today, step by step (lines 119–124)

1. **Containerize + CI/CD** — "deployable artifact before anything else."
2. **SQLite → Postgres** — "mechanical: SQLAlchemy already in place; add RLS immediately after — Doc 02."
3. **Queue + workers**, moving compile/sync/LLM jobs out of the API — "UX preserved via job-progress SSE."
4. **Object storage + managed git** for bundles; search/vector service; Redis.
5. **Observability baseline** (OTel + dashboards + alerts) — "before scale testing, not after."
6. **K8s reference deploy + blue-green + DR drills**; then load-test against §3.3 targets.

**Step 2 is the one that is not mechanical.** Doc 10 calls it "mechanical: SQLAlchemy already in place", which is true of the POC and false of the shared-infrastructure requirement. The verified obstacles, all from the reconciliation layer:

- **Alembic co-tenancy is hostile.** AgentCore's `services\database\service.py:326-350` opens a raw sync engine on *every* boot, reads all of `alembic_version`, and `DELETE`s any `version_num` not in its own `ScriptDirectory.walk_revisions()`; `services\database\utils.py:41-54` executes `DROP TABLE alembic_version` outright on two specific `CommandError` strings. AgentCore also targets the plural (`command.upgrade(cfg, "heads")` / `stamp(cfg, "heads")` at service.py:240, 252, 289, 296, 369, 375), so any foreign head visible in the same version table would be *executed* by AgentCore's boot. **Recommendation from doc 16: a separate PostgreSQL database on the same Flexible Server** — separate schema survives but leaves Helix exposed to `hard_delete_organization` (`auth\hard_delete.py:18-23`, deletes from every table in `SQLModel.metadata` carrying `org_id`) and to the fact that AgentCore almost certainly connects as the Flexible Server admin, a member of `azure_pg_admin` and typically the table owner — which voids `FORCE ROW LEVEL SECURITY` wholesale.
- **Pooling is a land-together decision.** TECH_STACK.md:21 mandates PgBouncer **transaction mode, port 6432**, "session mode is prohibited — it leaks `app.org_id` across recycled backends". AgentCore sets `prepare_threshold=None` **only** in `alembic\env.py:68,89`, never in the runtime engine's `_get_connect_args()`, so psycopg3 defaults to server-side prepared statements at runtime and **breaks under transaction pooling**. A shared pooler endpoint therefore breaks AgentCore. Give each product its own pooler endpoint.
- **Six extensions are database-wide objects.** `schema\00_conventions.sql:11-16` unconditionally creates `pgcrypto, citext, ltree, vector, btree_gin, pg_trgm`; `helix.concept_embeddings` is `vector(1536)` with per-partition HNSW (`05_graph_and_atlas.sql:263-285`) and mandates `hnsw.iterative_scan = relaxed_order`, requiring **pgvector ≥ 0.8**. AgentCore installs zero extensions (grep over its 188 Alembic revisions returns nothing). On Azure Flexible Server, `vector` and `ltree` require an `azure.extensions` allowlist change — a **server-parameter change, potentially a restart, on the server AgentCore runs on.** Named change window required.
- **Step 3 needs no broker at P0.** `helix.jobs` (`07_ledger_and_infrastructure.sql:379-420`) already implements the lease-based queue — `state IN ('queued','leased','running','succeeded','failed','dead','cancelled')`, `lease_expires_at`, `attempts`/`max_attempts`, `idempotency_key`, `correlation_id`, `trace_id`, plus `CREATE INDEX jobs_claimable ON jobs (org_id, priority, scheduled_for) WHERE state = 'queued'`. `helix.outbox` (`:489-510`) has `outbox_pending ON outbox (org_id, seq) WHERE state = 'pending'`, and `dedupe_keys` (`:513`) handles inbox dedupe. TECH_STACK.md:24 confirms: "P0 can run on Postgres `SKIP LOCKED` + leases; the schema already specifies it." **Do not adopt AgentCore's RabbitMQ** — CloudAMQP, one vhost (`yjjiilia`), five `agentcore.*` queues on the default exchange, `RABBITMQ_ENABLED` default `false`.
- **Step 4's "managed git" does not exist as a managed product.** TECH_STACK.md:39 selects "Gitea/Forgejo, self-hosted — a build, not a buy — thousands of tenant-scoped repos with signed tags", and TECH_STACK.md:213 closes: "Two things assumed free that are not: the platform-native OAuth2 token service and the per-org content git service. Neither has a managed equivalent meeting the requirements. **Budget both as components.**" AgentCore offers nothing here — `services\git_manifest.py` pushes a single `agents.yaml` to GitHub/ADO via PAT; that is a file push, not a git server. The DDL side is ready (`helix.git_repositories`, `07:581-600`, `UNIQUE (org_id, lake_id)`, `signing_key_ref text NOT NULL`).
- **Step 4's "search/vector service" is contradicted.** See §10 below.

---

## 9 · §5 — Infrastructure phasing, P0 to P3 (lines 128–131)

- **P0:** steps 1–3 above + observability baseline; single-region HA; backups with tested restore; **platform version + migration-state records with checksum enforcement at startup (§3.7)**.
- **P1:** steps 4–6; KEDA scaling; SLOs published; first game-day; load tests at target scale.
- **P2:** dedicated-SaaS edition; region pinning (Doc 02); FinOps attribution GA; error-budget process operating.
- **P3:** BYO-cloud + air-gap profiles; multi-region active/standby Gateway; predictive capacity management.

**Reconciliation with the plan of record is the uncomfortable part.** `C:\Users\durej\Downloads\SemanticPlatform\Overall_Project_Dev_Plan.xlsx` has zero infrastructure line items; its W7 (31 Aug – 4 Sep) contains "Deployment to production" and "Go-live & cutover" inside ~20 engineer-days of test/deploy. Doc 10 §5's P0 alone is: containerise every one of the ~7 deployable units, build a CI/CD pipeline that does not exist in any form (AgentCore's 35 workflows are dormant and contain **zero** Azure deploy steps), stand up Postgres with RLS and the tenancy conformance suite, move compile/derive/LLM off the request path, land an OTel baseline with dashboards and an alert catalogue, configure single-region HA, prove a restore, and implement checksum-enforced migration state with a hard startup failure. Dossier 17 bands the infrastructure workstream as **L (16–40 engineer-weeks)**. **State the arithmetic beside the plan's own column; do not editorialise it.**

Note also that Doc 10's P0–P3 carry no dates and no named engineers, so they cannot be merged into the spreadsheet without an explicit phase→week mapping that someone must author.

---

## 10 · §6 — The four decisions, quoted verbatim (lines 137–140)

| # | Decision | Options | Recommendation |
|---|---|---|---|
| 1 | Primary cloud for the SaaS reference | AWS vs Azure vs GCP | Choose by first-customer gravity + team skill; keep IaC cloud-thin (managed Postgres/queue/object-store equivalents exist everywhere) |
| 2 | Queue technology | Managed cloud-native vs Kafka-class vs Postgres-backed to start | Start managed cloud-native (or Postgres-backed at P0 scale) behind an interface; adopt Kafka-class only when Pulse volumes demand it |
| 3 | Search/vector engine | Managed service vs self-hosted OSS | Managed at P1 (velocity), revisit at P3 for BYO/air-gap parity |
| 4 | SLO commitments in contracts | Publish targets vs contract-grade SLAs from day one | Publish targets in P1; contract SLAs from P2 with one quarter of evidence |

**Status of each, given later evidence:**

- **Decision 1 is closed in fact, not in writing.** TECH_STACK is titled "Tech Stack — Enterprise (Azure)" and selects Central India (the only Indian region with availability zones) paired with South India (TECH_STACK.md:44). AgentCore is already Azure end to end. The client requirement to reuse shared infrastructure closes it further. **Record it as decided: Azure. Doc 10 §6 row 1 should be struck.**
- **Decision 2 is answered by TECH_STACK.md:24** — Service Bus (commands) + Event Hubs (Pulse stream), with Postgres `SKIP LOCKED` at P0. Consistent with Doc 10's own recommendation. **Effectively closed.**
- **Decision 3 is answered in a way Doc 10 did not anticipate.** TECH_STACK.md:22 selects **pgvector on the same Postgres server with HNSW**, "No second store (Doc 11 §3.6)", `pg_diskann` optional at scale; and TECH_STACK.md:107 explicitly *declines* "Azure AI Search as a vector store (Doc 11: one database)". Doc 10's option set — "Managed service vs self-hosted OSS" — **does not contain the chosen answer**, and Doc 10 §3.1/§3.2 describe a "dedicated search+vector service" as a distinct box in the topology. **This is a genuine, unresolved architectural conflict, not a wording difference**, and it changes the deployable-unit count, the §3.3 Gateway QPS mechanism ("serving-index reads"), the Postgres sizing, and the P3 air-gap story. Rule on it before any load-test plan is written.
- **Decision 4 remains genuinely open** and is a commercial/legal decision, not an engineering one.

---

## 11 · Where Doc 10 conflicts with TECH_STACK.md

| # | Doc 10 says | TECH_STACK.md says | Severity |
|---|---|---|---|
| C1 | §3.1 heading: "Reference deployment (SaaS, **Kubernetes**)"; §4 step 6 "K8s reference deploy"; §3.2 row 6 "Containers, **Helm charts**, GitOps CD"; §3.6 "one **chart family**" | §1 "**You do not need AKS**"; §2 Compute = **Azure Container Apps**, workload-profiles environment; §3 "**Treat AKS as a documented escape hatch, not a plan**"; only per-tenant node isolation and kernel-level control force AKS, "neither is on the current roadmap" | **Blocking.** Different compute substrate, different deployment artefact, different CD tooling. Everything in §4 step 1 and §5 P0 depends on the answer |
| C2 | §3.6 BYO-cloud P3: "Customer's **AWS/Azure/GCP** account via the same Helm/IaC" | Compute substrate is Azure Container Apps, an Azure-only product; §7 keeps five interfaces portable but the *host* is not one of them | **Blocking strategic contradiction.** TECH_STACK's ACA→AKS escape hatch is costed at "~2–4 weeks of platform work" — that is ACA→AKS *on Azure*, not ACA→AWS. Choosing ACA makes Doc 10 §3.6's P3 BYO-cloud commitment undeliverable without a second deployment artefact. Either drop "one chart family, never forks" or drop ACA |
| C3 | §3.1/§3.2 "Search+vector service", "Dedicated search+vector service"; §6 Decision 3 open | §2 pgvector on the same server; §5 declines Azure AI Search as a vector store | **Blocking.** See §10 above |
| C4 | §3.2 row 2 / §3.1 "**Managed** git service (per-org repos)" | §2 "Gitea/Forgejo, **self-hosted** — a build, not a buy"; §8 "budget both as components" | **Major.** Doc 10 implies a purchase; TECH_STACK says a build. Cost and schedule impact is real and unbudgeted |
| C5 | §3.5 "OpenTelemetry → metrics/logs/traces stack" (unspecified) | §2 names three distinct backends: Azure Monitor managed Prometheus + Managed Grafana (metrics), **Loki on ACA/AKS backed by Blob** ("Not Log Analytics at volume — ~$2.30/GB will exceed your compute bill"), **ClickHouse Cloud** (traces + `gateway_requests` + FinOps rollups, "Not ADX/Fabric") | **Moderate.** Not a contradiction, a completion. Adopt TECH_STACK's naming |
| C6 | §3.5 silent on content in telemetry | §4.6: three Azure services capture prompts into telemetry (App Insights auto-instrumentation, APIM GenAI-gateway LLM logging, Azure OpenAI diagnostic settings with payload logging); any one "breaks Doc 17's content ban and reclassifies the trace store from `operational_metadata` to `content`, turning a lawful managed backend into a residency violation" | **Major omission in Doc 10.** These are marketed as observability improvements and will be switched on by a well-meaning engineer. Must be an explicit P0 guardrail with an IaC assertion |
| C7 | §3.1 "API Gateway / Ingress" box at the edge | §2 "API management: **Skip at pilot** — Doc 07's enforcement point does concept-level masking no gateway product can express"; §5 declines "APIM as the policy layer" | **Minor but load-bearing.** Read Doc 10's box as Front Door + ingress only. Do not procure APIM |
| C8 | §3.4 "Postgres with **synchronous replica** + automated failover"; Ledger "commit synchronously to the replica" | §2 Database: Flexible Server GP, **zone-redundant HA**; Backup & DR: PITR + **cross-region read replica** in South India | **Major.** Which replica the Ledger commits to is unstated in both. Zonal-only RPO 0 does not deliver the guarantee §3.4 argues for. **Unknown — must be verified with Microsoft** |
| C9 | No cost figures anywhere | §5 prices a 3–5 org pilot at ~$2.5–5k/month, Postgres GP + zone-redundant HA at $700–1,000 (HA doubles compute), and warns "Compute is not your main bill" | **Moderate.** Doc 10's design targets (100 orgs) are 20–30× the only costed scenario and no capacity model exists |
| C10 | §5 P0 "backups with tested restore" | §6.4 mandates a **tenancy conformance suite** written before choosing any host, asserting `relforcerowsecurity`, `rolbypassrls=false`, non-ownership, `security_invoker` views, zero-row cross-org reads, and that `app.org_id` does not survive a pooled connection | **Moderate omission in Doc 10.** The conformance suite is P0 infrastructure work Doc 10 never mentions and TECH_STACK.md:208 calls step 2 of "do this first" |
| C11 | §2 baseline: SQLite on a workstation | §6.1–6.5 specify a whole dev-environment strategy (local Postgres+pgvector primary, Neon as shared/CI target with the `neon_superuser`/`BYPASSRLS` landmine, Azure $200 credit spent in one 2–3 day burst late in P0) | **Moderate omission.** Doc 10 has no dev/CI environment plan at all |

**A contradiction internal to TECH_STACK itself, which the workstream must resolve:** §2 selects **Argo CD** for CD (TECH_STACK.md:40) while §1/§3 remove Kubernetes. Argo CD is a Kubernetes-native GitOps controller; §3 says it "runs fine as an ACA app", which is true of the process but does not give it anything to reconcile against, since ACA apps are not Kubernetes resources. **The CD mechanism for Azure Container Apps is unspecified — must be decided (GitHub Actions + `az containerapp` revisions, or ACA's own GitHub Actions integration, or a Kubernetes substrate after all).** This blocks §4 step 1.

---

## 12 · Where Doc 10 conflicts with AgentCore's actual infrastructure

| Doc 10 assumption | AgentCore reality | Consequence |
|---|---|---|
| "PostgreSQL (HA, RLS)" as a clean shared substrate | Zero RLS anywhere in AgentCore (repo-wide grep for `ROW LEVEL SECURITY\|set_config\|current_setting\|CREATE POLICY` returns nothing); runs `create_all` **and** `alembic upgrade heads` from inside the request-serving process at boot, so its runtime role owns `public`; 188 Alembic revisions, one lineage, default `alembic_version`, no `include_schemas` | **Separate database on the shared Flexible Server.** Helix objects owned by `helix_owner`, served by `app_rw` (`NOBYPASSRLS`), separate `script_location`, `version_table='alembic_version_helix'`, `version_table_schema`, its own `MetaData` (never `sqlmodel.SQLModel.metadata`), an `include_object` callback, and a **distinct `pg_advisory_xact_lock` id — not 112233**, or a slow Helix migration times out an AgentCore deployment under its 60 s `lock_timeout` (`alembic\env.py:93-95`) |
| "Redis (cache/sessions/rate-limits)" as a shared box | `DELETE /api/cache/clear/all` → `CacheService.clear()` → `client.flushdb()` (`api\cache.py:58-77`; `services\cache\service.py:427-432`), and **`api/cache.py` has no `Depends` of any kind on any route** — it is an unauthenticated total wipe, mounted at `api\router.py:88`. `REDIS_CLUSTER_ENABLED` defaults **True** (`redis_client.py:39`) and `db=` is only passed on the non-cluster path (`:206`), so DB-index isolation is unavailable. Keys are unprefixed: `role:v22:{role}`, `user:{id}`, `ratelimit:rpm:{model_id}`, `auth:blocked:email:*` | **Separate Azure Managed Redis instance for Helix.** The flushdb hole cannot be closed without editing AgentCore, which requirement 5 forbids by default. If cost forbids a second instance, a hard `helix:` key prefix plus an explicit, approved patch to `clear_all_cache` |
| "Object storage (bundles/docs/versions)" + "WORM object tier, 7 yr" | Cleanest share. `azure.storage.blob.aio` + `DefaultAzureCredential` (`services\storage\azure.py:14-46`); three containers, all env-driven; `_ensure_container_exists` auto-creates on any failure (`:54-63`) | **Same storage account, separate containers.** Scope Helix's managed identity at **container** level, not account level. The Blob immutability (WORM) policy goes on a **Helix-only ledger container** — never a shared one. Note `helix.object_store_refs` enforces `CHECK (key LIKE 'org/' \|\| org_id::text \|\| '/%')` (`07:575`ish), structurally stronger than AgentCore's `{agent_id}/{file_name}` layout |
| "Queue / event backbone" | RabbitMQ/CloudAMQP, single vhost `yjjiilia`, five `agentcore.*` queues on the default exchange, `RABBITMQ_ENABLED` default false | **Do not touch it.** Helix uses `helix.jobs`/`outbox` at P0, Service Bus + Event Hubs later |
| "Managed git service (per-org repos)" | `services\git_manifest.py` pushes one `agents.yaml` to GitHub/ADO via PAT | **Nothing to reuse.** Net-new build |
| §3.5 "three signals, one correlation ID" | AgentCore's Langfuse traces carry prompt and completion content **by design**: `ObservationItem.input: Any \| None` / `output: Any \| None` (`api\observability\models.py:40-41`), populated at `services\tracing\langfuse.py:381,421`. Doc 17:56 rejects hosted Langfuse on residency grounds and :743 rejects self-hosted Langfuse "not even as a stopgap" | **Two trace backends, unified at most at the Grafana dashboard layer.** There is no one-pane-of-glass that satisfies both products |
| §3.5 dashboards | AgentCore metrics are `agentcore_`-prefixed (`agentcore_api_errors_total`) but its PromQL panels are **unlabelled** (`sum(rate(http_server_requests_total[5m]))`) | Set `OTEL_SERVICE_NAME=helix`, prefix custom metrics `helix_`, and **add a `product=` label selector to AgentCore's existing PromQL before Helix emits its first metric** — otherwise Helix traffic silently distorts AgentCore's SLO panels. This is a change to AgentCore's Grafana JSON, not its code |
| §4 step 1 "Containerize + CI/CD" as a first step that inherits something | Exactly **six** Dockerfiles exist (the six microservices); **no** backend or frontend Dockerfile (`docker/` directory absent, though `docker-build.yml:158,164,169,174,179,268,272` references six files inside it); **no** compose, Terraform, Bicep, Helm chart, k8s manifest or `azure-pipelines.yml` anywhere; **zero** Azure deploy actions in `.github/`; images go to Docker Hub `cloudgeometry/agentcore*` and `ghcr.io` — **no Azure Container Registry anywhere**; and the 35 workflows are dormant because `agentcore/.github` sits one level below the repo root | **Helix CI/CD is 100% net-new.** It also means Helix cannot break AgentCore CI by existing — verified: `agentcore/.github/changes-filter.yaml` scopes to `src/backend/**` and `src/frontend/**`. A container registry must be chosen (ACR is the obvious answer and is currently used by neither product) |
| §3.3 LLM throughput row | AgentCore already runs `ratelimit:rpm:{model_id}` / `ratelimit:tpm:{model_id}` buckets from two services against the same provider | Two independent limiters against one quota. **Unresolved; see §3 above** |
| Python runtime | Root `pyproject` requires `>=3.10,<3.13`; `docker-build.yml` pins `PYTHON_VERSION` 3.13; the six service Dockerfiles use `python:3.11-slim` | Pin Helix to `python:3.11-slim` to match what actually runs |

---

## 13 · What Doc 10 does not cover at all — net-new scope for this workstream

Doc 10 is 140 lines and its silences matter as much as its content. None of the following appears anywhere in it, and none appears in TECH_STACK either unless noted:

**Network design** — no VNet/subnet plan, no private-endpoint topology, no egress control, despite §3.1's "egress-restricted" connector sandbox and TECH_STACK §4.3's requirement for an **Azure Firewall FQDN allowlist per region** to back the regional-deployment guarantee ("code is a promise, network policy is a control"). TECH_STACK §4.7 adds that private endpoints trigger the ACA Dedicated Plan Management fee while VNet integration alone (min /27 subnet) does not — a cost/architecture coupling nobody has priced.

**Environment count and topology** — Doc 06 makes dev/uat/prod a *product* concept; Doc 10 never says how many *platform* environments exist, nor how they map to Azure subscriptions, resource groups or Entra app registrations. AgentCore has exactly one GitHub Environment (`release-management`) and encodes dev/uat/prod as **table names** (`agent_deployment_uat`, `conversation_prod`, `transaction_uat`). **Unknown — must be obtained from the AgentCore platform team.**

**Workload identity model** — which managed identities exist, what RBAC role assignments they hold, and how Key Vault is split. TECH_STACK §4.5 is emphatic: purge protection on the per-org KEK vault makes Doc 03's cryptographic erasure impossible for 7–90 days while looking correct; storage and Postgres CMK *require* purge protection; therefore **split into a platform vault (protection on) and per-org KEK vaults (protection off, 7-day soft-delete floor)**, and state the soft-delete horizon on the deletion certificate. Doc 10 §3.1 shows one "KMS" box.

**Frontend hosting** — Doc 10's topology has a CDN at the edge and nothing else. The SPA build, the common login shell, the product picker and the 223-screen frontend have no infrastructure home in any document.

**Gating lead-time items** — TECH_STACK §4.4: without approved **Modified Abuse Monitoring**, Azure OpenAI retains prompts for 30 days, the Doc 08 registry entry cannot carry zero-retention terms, and under Doc 02 §3.7 it may not serve content-classed prompts *at all* — "i.e. anything the product does. **File the application before P0.** It is a gating dependency with lead time, not paperwork." Also §4.3: "Global Standard" and "DataZone" Azure OpenAI deployments route out of region by design and are indistinguishable in application code. Doc 10 mentions neither. **These belong at the top of the infrastructure task list, dated, with an owner.**

**Load-test tooling** — §5 P1 says "load tests at target scale" and names no tool, no harness, no dataset generator, and no environment to run them in. A 10k-QPS Gateway test and a 50M-events/day Pulse test are themselves multi-week builds.

**Secrets rotation cadence** — and, urgently, the fact that `agentcore\scripts\keyvault_master.env` is a committed plaintext file containing live-looking Pinecone, Neo4j, Azure AI Search, Grafana, ADO PAT, CloudAMQP and Fernet credentials. Rotation must precede any Helix work that touches the vault. Helix must never adopt this seeding pattern.

**Data migration** — the plan of record has no line item and Doc 10 has no section. If any POC or pilot data must move, it is unbudgeted.

---

## 14 · The concrete P0 infrastructure task list this document implies

Sequenced by dependency, cross-referencing §4 and §5. Items marked ⚠ are gating with external lead time.

1. ⚠ **File the Azure OpenAI Modified Abuse Monitoring application** and verify model availability in Central India (TECH_STACK §4.4, §6.3 item 3, §8 item 5). Weeks of lead time; blocks content-classed serving entirely.
2. ⚠ **Raise the `azure.extensions` allowlist change** for `vector, ltree, citext, pgcrypto, btree_gin, pg_trgm` and confirm the deployed pgvector minor version ≥ 0.8 on the target server, with a named change window agreed with the AgentCore team.
3. **Rule on the compute substrate** (C1) and, consequentially, on the CD mechanism and on whether §3.6's BYO-cloud commitment survives (C2).
4. **Rule on the search/vector topology** (C3) — pgvector-in-Postgres or a separate service. Blocks Postgres sizing and the load-test plan.
5. **Fix the five verified SQL defects** so the schema executes at all: `04_lifecycle_and_promotion.sql:98` ALTER before CREATE at `:514`; the `stage` indexes at `05_graph_and_atlas.sql:157` and in `03_connect_and_pulse.sql`; the unescaped quote at `02_identity_approvals_secrets.sql:386`; and `security_invoker` on the five `ci_*` views. Add the missing `workload_class` and `span_id` identifiers.
6. **Write the tenancy conformance suite** (TECH_STACK §6.4) before choosing any host; run it against local Postgres, Neon and Azure. It is production code.
7. **Land the database topology**: separate Helix database on the shared Flexible Server (General Purpose, never Burstable), its own PgBouncer endpoint on 6432 in transaction mode, `helix_owner` / `app_rw` / `app_secrets` / `app_ro` roles, `FORCE ROW LEVEL SECURITY` — Doc 02 says these land together or not at all.
8. **Alembic isolation**: own `script_location`, `version_table='alembic_version_helix'`, `version_table_schema`, own `MetaData`, `include_object` guard, distinct advisory-lock id. Re-derive the 189-table DDL as a baseline revision — this is a **port**, not a reuse.
9. **Implement §3.7 platform-version records** — the DDL exists (`01_global_control_plane.sql:93-134`); build the startup checksum check that **hard-fails**, the dual-control publish path, and the read-only current-version endpoint.
10. **Add `produced_under_platform_version` to every signed artefact** (release dossiers, eval certificates, exported OKF bundles) in the baseline migration. Un-retrofittable.
11. **Containerise the ~7 deployable units** on `python:3.11-slim`; choose and stand up a container registry.
12. **Build Helix CI/CD from scratch** — nothing in AgentCore's 35 dormant workflows deploys anything.
13. **Redis**: provision a separate Azure Managed Redis instance; reuse `AzureEntraRedisCredentialProvider` code verbatim; enforce a `helix:` prefix with a CI lint check regardless.
14. **Blob**: Helix-only containers on the shared account, container-scoped managed-identity assignment, immutability policy on the ledger container only.
15. **Observability baseline before scale testing** (§4 step 5): OTLP → managed Prometheus/Grafana + Loki + ClickHouse; `OTEL_SERVICE_NAME=helix`; **content scrubbing in the OTel SDK before the span leaves the process**; and disable App Insights auto-instrumentation, APIM GenAI logging and Azure OpenAI payload diagnostics as an IaC assertion (C6).
16. **Add a `product=` label selector to AgentCore's existing Grafana PromQL** before Helix emits a metric.
17. **Backups with tested restore**, plus the first DR rehearsal scheduled (§3.4 "a game-day, not a slide").

---

## Decisions required

1. **Compute substrate: Kubernetes (Doc 10 §3.1/§4/§5) or Azure Container Apps (TECH_STACK §1/§2/§3)?** This is the single largest open question in the infrastructure workstream. It determines the deployment artefact, the CD tool, the KEDA scaler set, and whether §3.6's "one chart family" survives.
2. **Does the P3 BYO-cloud/air-gap commitment (§3.6) survive an Azure-only compute substrate?** If yes, a second deployment artefact must be budgeted now. If no, Doc 10 §3.6 rows 3 and 4 must be struck or re-scoped, and TECH_STACK §7's five portability interfaces re-justified on narrower grounds.
3. **Search and vector: pgvector in the Helix Postgres, or a dedicated search+vector service?** Doc 10 §6 Decision 3's option set does not contain TECH_STACK's answer. Blocks Postgres sizing and the load-test plan.
4. **Database topology: separate database on AgentCore's Flexible Server, separate schema, or a separate server entirely?** Recommended: separate database, own pooler endpoint. A separate server removes the extension-allowlist change from AgentCore's blast radius and should be priced.
5. **Redis: separate instance, or shared instance with a mandatory `helix:` prefix plus an approved patch to AgentCore's unauthenticated `flushdb` endpoint?** The latter requires editing AgentCore, which requirement 5 forbids without explicit sign-off.
6. **Ledger RPO 0: which replica does the synchronous commit target, and does the platform accept zonal-only protection?** If regional protection is required, the mechanism is currently unknown and may not exist as a managed feature.
7. **Doc 10 §6 Decision 4 (contract-grade SLAs) stands unanswered** — publish targets at P1 and contract from P2 with a quarter of evidence, per Doc 10's own recommendation, or commit earlier? Commercial call.
8. **Provider quota split**: does Helix share AgentCore's Azure OpenAI RPM/TPM bucket namespace, or does the quota get split administratively per product? Doc 08's "strictly below the endpoint ceiling" guarantee fails otherwise.
9. **Formally close Doc 10 §6 Decision 1** (Azure) and Decision 2 (Service Bus + Event Hubs, Postgres `SKIP LOCKED` at P0) in writing, so the pack stops presenting settled matters as open.
10. **How does Doc 10 §5's P0–P3 map onto `Overall_Project_Dev_Plan.xlsx`?** The spreadsheet has zero infrastructure line items and ~20 engineer-days for test/deploy/go-live against a P0 list sized at L (16–40 engineer-weeks). Someone must own the reconciliation, and it must be one document, not two.

## Open questions

- **Where does the AgentCore backend actually run — Azure App Service or AKS?** Both signals are present (`agentcore-{sa,eg}.azurewebsites.net` vs `AGENTCORE_IS_POD` and "auth via AKS Managed Identity" comments). The answer determines whether Helix gets its own ACA environment, its own App Service plan, or an AKS namespace. **Unknown — must be obtained from the AgentCore platform team.**
- **Where is the real deployment pipeline?** No IaC, no Azure deploy job, no `docker/` directory in the checkout. **Unknown — must be obtained from the AgentCore platform team, together with the missing Dockerfiles and the Helm chart repo that `agents.yaml` targets.**
- **Is the deployed Redis genuinely in cluster mode?** `REDIS_CLUSTER_ENABLED` defaults True in code; the actual `REDIS_CLUSTER_POLICY` in the deployed environment is **unknown — must be confirmed before any isolation design is committed.**
- **Are the credentials in `agentcore\scripts\keyvault_master.env` live?** If yes, rotation precedes all Helix work touching the vault.
- **How many platform environments (dev/staging/prod) will exist, in which subscriptions and resource groups, and with which Entra app registrations?** No document specifies this.
- **What is the CD mechanism for Azure Container Apps** if Argo CD is not reconciling Kubernetes resources? TECH_STACK selects Argo CD and simultaneously removes Kubernetes.
- **Can Azure Database for PostgreSQL Flexible Server synchronously commit to a cross-region replica?** Load-bearing for the Ledger RPO-0 guarantee. **Unknown — must be verified with Microsoft.**
- **What is the capacity and cost model at the §3.3 design targets** (100 orgs, 10k Gateway QPS, 50M events/day)? Only a 3–5 org pilot is costed. **Unknown — must be built.**
- **Which Prometheus/Grafana is authoritative** — the self-hosted pair (defaults are localhost) or Azure Managed Prometheus? Helix's observability plan depends on it.
- **Who owns the "full compatibility contract"** deferred in §3.7 — which platform versions can verify which artefact generations — and when does it become due? Doc 10 says "deliberately deferred rather than half-designed"; the deferral needs a date, or it becomes the two-year-old dossier that will not verify.
- **What is the intended trace-store split at the point where a Gateway answer crosses into AgentCore** (if Helix is invoked from an AgentCore agent per `Adoption_Workflows.md`'s six invocation points)? Doc 17 bans content in Helix's trace store; AgentCore's Langfuse captures it. The correlation ID crosses the boundary; the content must not.
- **Was Doc 10 written before or after TECH_STACK.md, and which does the client consider authoritative?** Both are v1.0-dated in the same pack, and TECH_STACK cites Doc 10 as though Doc 10 were the standing commitment. Nobody has ruled.