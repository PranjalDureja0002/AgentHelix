# Workstream GATE · Consumption Gateway, Marketplace, and the Cross-Product Integration Layer

This is the workstream that makes the two products worth more together than apart, and it is also the
one the client named explicitly as a requirement of this plan. It has two halves. **Half one** puts a
first-class *Helix Context* node on the AgentCore reactflow canvas, so a low-code builder drags one
component onto a flow, picks a Context Product from a dropdown, and their agent starts answering from
governed, masked, cited, ledgered context. **Half two** opens the same door to everything that is not
AgentCore — a spec-compliant MCP server on the Helix Gateway, a one-command install into VS Code,
Claude Code, Codex and Cursor, and a REST/SDK path for LangGraph, AutoGen and CrewAI. Underneath both
sits the Gateway on port 8101: OAuth 2.0 client-credentials, scoped expiring tokens, grants that carry
masking policy and row filters, honest quotas, instant revocation, Test-pinned UAT grants, and the
single audited module through which cross-organisation content may ever be returned. Around it sits
the Internal Exchange, the Consumer Registry, Context Packs, and the Playground — which is a lens, not
a place.

One boundary rule governs everything below and is repeated wherever it bites: **an AgentCore agent that
consumes Helix appears in Helix as exactly one row in `helix_consumers`, and nothing else.** The flow,
its nodes, its runs, its owner, its tenant — none of it is ever written into a `helix_` table. That
single row, carrying an opaque external reference string and no foreign key, is the entire surface area
between the two products. It is what allows PwC India to sell Helix without AgentCore, AgentCore
without Helix, and both together, from one codebase and one database.

---

## Budget — the honest arithmetic

GATE runs in Sprint 3 (Mon 7 Sep – Tue 15 Sep, 7 working days) with an integration spike carved out of
Sprint 2 (Mon 24 Aug – Fri 4 Sep) so that the AgentCore-consumes-Helix story is live on the demo floor
on Friday 4 September.

| Source of capacity | Days |
|---|---|
| ADITYA · Sprint 2 carve-out from PLAT | 2.0 |
| PRANJAL · Sprint 2 carve-out from AUTO | 3.0 |
| ADITYA · Sprint 3 (7 days, split LIFE 3.0 / GATE 4.0) | 4.0 |
| PRANJAL · Sprint 3 (7 days, all GATE) | 7.0 |
| **Available to GATE** | **16.0** |

| Demand | Days |
|---|---|
| Sprint 2 spike (GATE-01, GATE-02) | 5.0 |
| Sprint 3 ADITYA-owned (GATE-03…07) | 9.5 |
| Sprint 3 PRANJAL-owned (GATE-08…16) | 15.5 |
| Shared (GATE-17) | 1.5 |
| **Required by the specification below** | **31.5** |

**Overflow: 31.5 − 16.0 = 15.5 engineer-days. GATE is over budget by 97 %.** This is not a scoping
opinion; it is what happens when 33 screens, a new OAuth service, a policy enforcement point, an MCP
server, four IDE installers, a cross-tenant sharing broker, a marketplace and a pack format are asked
of two developers for seven days. Stating it is more useful than fitting it.

The recommended response is a **cut line**, not a compression. Every task below is marked **MUST** or
**SPRINT 4**.

| Cut line | Tasks | Days | Owner balance |
|---|---|---|---|
| **MUST — ships by Tue 15 Sep** | GATE-01, 02, 03, 04, 05, 08, 09, 10 (two clients only), 17 (reduced to 1.0) | 16.0 | ADITYA 6.0 · PRANJAL 10.0 |
| **SPRINT 4 — Wed 16 Sep – Fri 25 Sep, 8 working days × 2 devs = 16.0 days** | GATE-06, 07, 10 (remaining two clients), 11, 12, 13, 14, 15, 16, 17 (remainder) | 15.5 | 0.5 days slack |

Two reassignments make the MUST subset balance: **GATE-05 moves from ADITYA to PRANJAL** (revocation
and kill-switch are a floor-level control and must not be the thing that slips), and **0.5 days of
GATE-04 moves to PRANJAL**. If the client will not fund a Sprint 4, the honest alternative is to drop
the Marketplace half entirely (GATE-12, 13, 14, 15, 16 = 8.5 days) and ship the Gateway and integration
half complete — a working door with no shop, rather than a shop with a door that leaks.

---

## Task summary

| ID | Title | Owner | Sprint | Days | Depends on | Cut line |
|---|---|---|---|---|---|---|
| GATE-01 | Helix Gateway service skeleton on 8101 + consumer/grant/token schema | ADITYA | 2 · 24 Aug–4 Sep | 2.0 | FND-03, FND-04, FND-06 | MUST |
| GATE-02 | AgentCore *Helix Context* canvas node — integration spike | PRANJAL | 2 · 24 Aug–4 Sep | 3.0 | GATE-01 | MUST |
| GATE-03 | OAuth 2.0 client-credentials token service + AgentCore token broker | ADITYA | 3 · 7–15 Sep | 1.5 | GATE-01 | MUST |
| GATE-04 | Policy Enforcement Point — masking, row filters, quotas, stage pinning | ADITYA | 3 · 7–15 Sep | 2.5 | GATE-03 | MUST |
| GATE-05 | Revocation, kill-switch, and Test-pinned UAT grants | PRANJAL | 3 · 7–15 Sep | 1.0 | GATE-04 | MUST |
| GATE-06 | Cross-organisation sharing — the one door | ADITYA | 3 · 7–15 Sep | 2.5 | GATE-04 | SPRINT 4 |
| GATE-07 | Gateway & Grants screens — group J, 11 screens | ADITYA | 3 · 7–15 Sep | 2.0 | GATE-04, GATE-05 | SPRINT 4 |
| GATE-08 | Helix node hardening — grant resolution, error paths, invocation-point map | PRANJAL | 3 · 7–15 Sep | 2.0 | GATE-02, GATE-04 | MUST |
| GATE-09 | Spec-compliant MCP server at `/mcp` on 8101 | PRANJAL | 3 · 7–15 Sep | 2.0 | GATE-04 | MUST |
| GATE-10 | `helix install` — Claude Code, Cursor, VS Code, Codex | PRANJAL | 3 · 7–15 Sep | 1.5 | GATE-09 | MUST (2 clients) |
| GATE-11 | REST v2 contract + Python/TypeScript SDK + framework recipes | PRANJAL | 3 · 7–15 Sep | 1.5 | GATE-04 | SPRINT 4 |
| GATE-12 | Internal Exchange + Consumer Registry — group P, 11 screens | PRANJAL | 3 · 7–15 Sep | 2.5 | GATE-05, GATE-07 | SPRINT 4 |
| GATE-13 | Context Pack format, signing, install-as-proposals, agent-bundle export | PRANJAL | 3 · 7–15 Sep | 2.0 | GATE-12 | SPRINT 4 |
| GATE-14 | Context Playground as a lens — group K, 4 screens | PRANJAL | 3 · 7–15 Sep | 1.5 | GATE-04 | SPRINT 4 |
| GATE-15 | Copilot on 8104 as the reference consumer | PRANJAL | 3 · 7–15 Sep | 1.0 | GATE-03, GATE-04 | SPRINT 4 |
| GATE-16 | New Consumer Surfaces — group R, 7 screens | PRANJAL | 3 · 7–15 Sep | 1.5 | GATE-04 | SPRINT 4 |
| GATE-17 | Cross-product integration tests, CI boundary rules, demo script | ADITYA + PRANJAL | 3 · 7–15 Sep | 1.5 | all | MUST (1.0) |
| **GATE-18** | **OKF v0.2 Context Bundle export — what travels, what never does** | PRANJAL | **2 · 24 Aug–4 Sep** | 1.5 | GRAPH-05, GRAPH-06 | **DEMO** |
| **GATE-19** | **`helix-bundle-server` — the offline MCP server (okf-mcp fork)** | PRANJAL | **2 · 24 Aug–4 Sep** | 1.5 | GATE-18 | **DEMO** |
| **GATE-20** | **Bundle expiry, staleness and the honesty screen** | PRANJAL | 3 · 7–15 Sep | 0.75 | GATE-18, GATE-19 | MUST |

---

## The boundary — read this before writing any code

Helix holds **one row per consuming agent** in `helix_consumers`. That row is created when a Creator
proposes a consumer and a Workspace Admin approves it. It carries:

| Column | Type | Note |
|---|---|---|
| `id` | `uuid` PK | |
| `org_id` | `uuid` | part of `UNIQUE (org_id, id)` so Helix composite FKs can reference it |
| `name` | `text` | e.g. `invoice-workflow-agent` |
| `kind` | `text` CHECK IN (`agentcore_agent`,`external_agent`,`copilot`,`sdk_client`,`mcp_client`,`playground`) | |
| `external_ref` | `text` NULL | **an opaque string.** For `kind='agentcore_agent'` it holds the AgentCore flow id. **No foreign key. Helix never dereferences it.** |
| `owning_workspace_id` | `uuid` | |
| `owner_user_id` | `uuid` | the human accountable for the robot |
| `client_id` | `text` UNIQUE | |
| `client_secret_hash` | `text` | argon2id |
| `status` | `text` CHECK IN (`proposed`,`approved`,`suspended`,`revoked`) | |
| `created_by` / `approved_by` | `uuid` | `CHECK (approved_by IS NULL OR approved_by <> created_by)` — maker ≠ checker at the storage layer |
| `created_at` / `approved_at` / `revoked_at` | `timestamptz` | |

**Never written to Helix:** the flow definition, node graph, run history, AgentCore users, projects,
folders, or API keys. **Never written to AgentCore:** Helix concepts, lakes, products, versions, grants
or ledger entries. The two products meet in exactly one place — an HTTP call from the AgentCore backend
on 7860 to the Helix Gateway on 8101 carrying a bearer token — and at exactly one row. GATE-17 enforces
this with CI rules rather than trusting prose.

---

## Verified AgentCore facts this workstream builds on

Every path below was confirmed by inspection of the tree at `agentcore/` on 29 July 2026. Nothing here
is assumed.

| Fact | Location |
|---|---|
| Backend components live one folder per category | `agentcore/src/backend/base/agentcore/components/<category>/` |
| Existing category folders include `mcp`, `GraphRAG`, `Guardrails`, `HumanInTheLoop`, `logic`, `agents`, `triggers` | same |
| A category is registered in two places: the `_dynamic_imports` dict and the `__all__` list | `agentcore/src/backend/base/agentcore/components/__init__.py` |
| Canvas node base classes | `custom/custom_node/node.py:95` → `class Node(ExecutableNode)`; `custom/custom_node/node_with_cache.py` → `NodeWithCache` |
| Reference node with a server dropdown and dynamic tool list | `components/mcp/mcp_node.py` → `class MCPToolsNode(NodeWithCache)`, `display_name = "MCP Connector"`, `name = "MCPTools"`, `icon = "Server"` |
| Dynamic dropdown repopulation hook | `components/mcp/mcp_node.py:254` → `async def update_build_config(self, build_config, field_value, field_name)` |
| Reference node with typed handles and multiple outputs | `components/GraphRAG/graph_rag_retriever.py` → `class GraphRAGRetrieverComponent(Node)`, `icon = "Combine"` |
| Input classes are exported from | `agentcore/src/backend/base/agentcore/io/__init__.py` (`DropdownInput`, `MessageTextInput`, `MultilineInput`, `HandleInput`, `BoolInput`, `IntInput`, `SecretStrInput`, `Output`, …) |
| `McpInput` field type | `agentcore/src/backend/base/agentcore/inputs/inputs.py:629` |
| Frontend-node template scaffolding | `agentcore/src/backend/base/agentcore/template/frontend_node/{base.py,constants.py,custom_components.py}` |
| Component type dictionary served to the canvas | `agentcore/src/backend/base/agentcore/interface/components.py:190` `get_and_cache_all_types_dict`; built by `custom/utils.py:700` `get_all_types_dict` |
| Component search path setting | `agentcore/src/backend/base/agentcore/services/settings/base.py:206` `components_path` |
| Sidebar categories, ordered, with display name and icon | `agentcore/src/frontend/src/utils/styleUtils.ts:216` `export const SIDEBAR_CATEGORIES` |
| Canvas sidebar implementation | `agentcore/src/frontend/src/pages/AgentBuilderPage/components/agentSidebarComponent/` |
| All API routers mount under one prefix | `agentcore/src/backend/base/agentcore/api/router.py:57` `APIRouter(prefix="/api")` |
| Sub-router prefix convention | `api/mcp_registry.py:52` `APIRouter(prefix="/mcp/registry")` → full path `/api/mcp/registry` |
| Existing HITL node and API | `components/HumanInTheLoop/human_approval.py`; `api/human_in_loop.py:48` `APIRouter(prefix="/v1/hitl")` |
| Existing secret storage for flow credentials | `agentcore/src/backend/base/agentcore/api/variable.py` |

**Monorepo layout assumption.** Paths of the form `helix/services/gateway/…` assume the Sprint 0
monorepo layout (FND-02) places the three products at `agentcore/`, `helix/`, `platform/`, consistent
with the ruling that `model-service` and `mcp-service` move to `platform/services/`. If FND-02 chose a
different root layout, every `helix/` path below shifts by one segment and nothing else changes.

---

## The runtime call path, hop by hop, with a latency budget

The published SLO is **p95 grounded answer < 4 000 ms** and **p95 search < 300 ms**. Every hop below
gets a named budget so that a regression is attributable to a service rather than argued about. The
budget is asserted in CI by GATE-17's `test_latency_budget.py`, which runs the path against seeded
fixtures and fails if any hop exceeds its allowance by more than 25 %.

| # | Hop | Where | p95 budget |
|---|---|---|---|
| 1 | Canvas node executes inside the flow graph | AgentCore backend, in-process | 5 ms |
| 2 | AgentCore backend → Helix Gateway over local nginx | 7860 → 80 → 8101 | 15 ms |
| 3 | Auth — JWT verify, `jti` revocation check, grant load (LRU-cached 60 s) | Gateway 8101 | 20 ms |
| 4 | PEP — compile masking policy, inject row/scope filters, decrement quota | Gateway 8101 | 25 ms |
| 5 | Retrieval against the per-version serving index | Helix core 8100 | 300 ms |
| 6 | Graph walk (concept neighbourhood, N hops) | Helix core 8100 | 250 ms |
| 7 | Governed SQL to the customer source, read-only, circuit-breakered | source system | 800 ms |
| 8 | Synthesis with the org's configured model | via `platform/services/model-service` 8001 | 2 000 ms |
| 9 | Guardrails evaluation on the draft answer | guardrails-service 8005 | 150 ms |
| 10 | Ledger write | Helix core 8100, **fire-and-forget, off the critical path** | 0 ms on path (30 ms async) |
| 11 | Response marshalled back to the canvas node | 8101 → 7860 | 20 ms |
| | **Total on the critical path** | | **3 585 ms** |
| | **Headroom against the 4 000 ms SLO** | | **415 ms** |

Hop 7 is the only hop permitted to be skipped. When the circuit breaker around the customer source is
open, the Gateway returns a context-only answer with `policy_actions` carrying
`{"type":"degraded","reason":"live_data_unavailable"}` and the canvas node paints an amber chip. It
never fabricates and never fails silently.

## The governed answer object

One contract, served identically by REST, MCP and the canvas node. The wire field is `environment`
even though the concept is now the version **stage** — renaming a published response field breaks every
consumer that parses it, so the prose says stage and the wire says `environment`.

```json
{
  "outcome": "answer",
  "answer": "Grade G6 average total compensation sits in band Rs 18-22 L.",
  "generating_sql": "SELECT AVG(total_comp) FROM hr.employee WHERE grade = 'G6' AND region = 'EU'",
  "citations": [
    {"concept_path": "Compensation/Grade/G6", "concept_version": "2.1", "product_version": "1.3"},
    {"concept_path": "Policy/DelegationOfAuthority", "concept_version": "2.1", "product_version": "1.3"}
  ],
  "confidence": 0.87,
  "policy_actions": [
    {"type": "mask", "field": "total_comp", "action": "generalise_to_band"},
    {"type": "row_filter", "expression": "region = 'EU'"}
  ],
  "product": {"id": "...", "name": "Workforce Q&A", "version": "1.3"},
  "environment": "production",
  "lifecycle": {"state": "active"},
  "coverage": {"lake": "hr-core", "related_context_without_grant": null},
  "ledger_id": "01J..."
}
```

`outcome` has three values, never two: `answer`, `no_grounded_answer`, `clarification_needed`. On a
deprecated product `lifecycle` becomes
`{"state":"deprecated","sunset_date":"2026-11-12","successor":"Workforce Q&A v2"}`; after sunset the
call returns **410 Gone** carrying the same successor pointer, never a bare 404.

## Personas across this workstream

The client asked for every persona, their integration, smoke testing and validation. This table is the
index; each task's subtasks carry the concrete per-persona work.

| Identity | Gateway (J) | Marketplace (P) | Playground (K) | Consumer surfaces (R) |
|---|---|---|---|---|
| **Super Admin** | org kill-switch; both sides of a cross-org share; residency-family policy; token-lifetime ceiling | minimum installable certification tier; install-approval routing | may open any lens in the org | sees every answer surface |
| **Domain Admin** | read-only view of all grants in the domain; may escalate but not approve a Prod grant outside their workspace | may publish a listing on behalf of a workspace in the domain | lens on any lake in the domain | — |
| **Workspace Admin** | approves consumer registration; approves the first grant to a new consumer; revokes; rotates credentials | approves inbound access requests to this workspace's products | lens on own workspace | — |
| **Creator** | proposes a consumer; requests a grant; **cannot approve either** | files an access request; publishes a listing as a proposal | lens acting as any consumer holding a grant | — |
| **Reviewer** | may approve **Test-pinned** grants for org-internal consumers (delegated default); **never** a Prod grant | reviews a listing before publication | lens; runs attachable as evaluation evidence **unless the Reviewer authored the version** | — |
| **Consumer** | no Gateway seat by default | browses the exchange; files access requests | no | answer card, citations, deprecation banner, feedback, clarification |
| **Service Account** *(non-persona)* | **is** the `helix_consumers` row; API-only; no UI login | listed in the Consumer Registry | is what a lens *acts as* | — |
| **Root** *(non-persona)* | break-glass revoke only; ledgered with `actor_kind='root'`; **may not approve anything** | — | — | — |
| **Autopilot** *(non-persona)* | may **propose** a grant renewal before TTL expiry; may never approve, mint or revoke | may propose a listing refresh | — | — |

### The four floors, and where each is enforced in GATE

| Floor | Enforcement |
|---|---|
| maker ≠ checker | `CHECK (approved_by <> created_by)` on `helix_consumers` and `helix_grants`; API returns 409 `self_approval_forbidden` |
| the ledger is immutable | the gateway DB role holds `INSERT` only on `helix_ledger_entries`; `REVOKE UPDATE, DELETE` asserted by a CI query |
| one live binding per person | `CREATE UNIQUE INDEX … ON helix_grants (org_id, consumer_id, product_id, stage) WHERE status = 'active'` |
| nobody grades their own release | a Playground run whose acting human equals the version's author is stored `self_authored = true` and rejected by the evaluation-evidence attachment API |

---

# Task detail

### GATE-01 · Helix Gateway service skeleton on 8101 and the consumer/grant/token schema

| | |
|---|---|
| **Owner** | ADITYA |
| **Sprint** | 2 · Mon 24 Aug – Fri 4 Sep 2026 |
| **Effort** | 2.0 engineer-days |
| **Depends on** | FND-03 (Alembic three-head split), FND-04 (`/platform/v1` contract + mock), FND-06 (nginx dev routing) |
| **Blocks** | GATE-02, GATE-03, GATE-04 |
| **Screens** | backend only |
| **Tables** | creates `helix_consumers`, `helix_grants`, `helix_masking_policies`, `helix_access_tokens`, `helix_quota_counters`, `helix_consumer_usage_daily` |

The Gateway is a separate FastAPI process on 8101 with its own `MetaData()` — never
`sqlmodel.SQLModel.metadata` — and its own Alembic head `alembic_version_helix` with advisory lock
`880412`. It exists before anything can consume, so it is the first thing built, and it is built in
Sprint 2 rather than Sprint 3 so the 4 September demo has a real door rather than a stub. Schema design
against a shared production database does not compress; two days is the honest number for six tables
with composite uniqueness, partial unique indexes and check constraints, plus the service skeleton.

**Subtasks**

- **GATE-01.1** — Service skeleton at `helix/services/gateway/`
  - GATE-01.1.a — `helix/services/gateway/app/main.py`: FastAPI app, `uvicorn` on `0.0.0.0:8101`, root router `APIRouter(prefix="/gateway/v1")`, an unprefixed `/oauth` router, an unprefixed `/v2/consume` router, and a reserved `/mcp` mount point for GATE-09.
  - GATE-01.1.b — `helix/services/gateway/app/db/session.py`: async engine against the existing `agentcore` database on the existing Azure Flexible Server, using a dedicated role `helix_gateway`. Declare `metadata = MetaData()` explicitly at module scope and add a module-level assertion that `metadata is not sqlmodel.SQLModel.metadata`, so a careless import fails at boot rather than in production.
  - GATE-01.1.c — `helix/services/gateway/app/health.py`: `GET /healthz` (liveness, no DB) and `GET /readyz` (DB round-trip plus reachability of Helix core 8100). Both answer in under 50 ms.
  - GATE-01.1.d — `helix/services/gateway/Dockerfile`, the `docker-compose` service entry exposing 8101, and nginx `location /gateway/`, `location /oauth/`, `location /v2/`, `location /mcp` blocks proxying to `helix-gateway:8101` in the dev config created by FND-06.
  - GATE-01.1.e — `helix/services/gateway/alembic/env.py`: set `version_table = "alembic_version_helix"` and set `include_object` to consider only tables whose name starts with `helix_`. Without this filter the autogenerate will propose dropping 69 AgentCore tables and ~54 `platform_` tables.
  - GATE-01.1.f — Wrap the migration entry point in `pg_advisory_lock(880412)` / `pg_advisory_unlock(880412)` so two gateway replicas cannot migrate concurrently.
- **GATE-01.2** — Migration `helix_gateway_0001_consumers_and_grants`
  - GATE-01.2.a — `helix_consumers` exactly as specified in "The boundary" above, plus `UNIQUE (org_id, id)` and `CHECK (approved_by IS NULL OR approved_by <> created_by)`.
  - GATE-01.2.b — `helix_grants`: `id uuid PK`, `org_id uuid`, `consumer_id uuid`, `product_id uuid`, `product_version_id uuid NULL` (NULL means follow the live version for the stage), `stage text CHECK IN ('test','prod')`, `scopes text[]` drawn from `answer:read`, `search:read`, `concept:read`, `index:read`, `data:query`, `feedback:write`; `masking_policy_id uuid NULL`, `row_filters jsonb NOT NULL DEFAULT '[]'`, `quota_qps int`, `quota_daily_answers int`, `expires_at timestamptz NOT NULL`, `status text CHECK IN ('proposed','active','suspended','revoked','expired')`, `cross_org boolean NOT NULL DEFAULT false`, `peer_org_id uuid NULL`, `created_by`, `approved_by`, `CHECK (approved_by IS NULL OR approved_by <> created_by)`, `UNIQUE (org_id, id)`.
  - GATE-01.2.c — `CREATE UNIQUE INDEX ix_helix_grants_one_live ON helix_grants (org_id, consumer_id, product_id, stage) WHERE status = 'active';`
  - GATE-01.2.d — `CHECK (NOT cross_org OR peer_org_id IS NOT NULL)` and `CHECK (NOT cross_org OR product_version_id IS NOT NULL)` — a cross-org grant is always pinned to an exact version, never to "live".
  - GATE-01.2.e — `helix_masking_policies`: `id`, `org_id`, `name`, `rules jsonb` where each rule is `{"selector":"<concept path or field glob>","sensitivity":"public|internal|confidential|pii","action":"mask|redact|generalise|deny","params":{}}`, `created_by`, `created_at`, `UNIQUE (org_id, id)`.
  - GATE-01.2.f — `helix_access_tokens`: `jti uuid PK`, `org_id`, `consumer_id`, `grant_ids uuid[]`, `stage`, `issued_at`, `expires_at`, `revoked_at NULL`, `revoked_by NULL`, `revoke_reason NULL`; index on `(consumer_id, expires_at)` plus a partial index `WHERE revoked_at IS NOT NULL`.
  - GATE-01.2.g — `helix_quota_counters`: `org_id`, `consumer_id`, `grant_id`, `window_date date`, `answers_used int`, `tokens_used bigint`, `PRIMARY KEY (grant_id, window_date)`. Daily windows use the org's configured timezone, not UTC — an Indian tenant's day resets at midnight IST.
  - GATE-01.2.h — `helix_consumer_usage_daily`: `consumer_id`, `usage_date`, `calls int`, `answers int`, `refusals int`, `p95_latency_ms int`, `last_call_at timestamptz`, `PRIMARY KEY (consumer_id, usage_date)`. This is what the Consumer Registry and the retirement migration tracker read; `last_call_at` is the column that distinguishes a consumer worth chasing from one that quietly stopped calling six weeks ago.
- **GATE-01.3** — Grants and permissions
  - GATE-01.3.a — `REVOKE ALL ON ALL TABLES IN SCHEMA public FROM helix_gateway;` first.
  - GATE-01.3.b — `GRANT SELECT, INSERT, UPDATE ON helix_consumers, helix_grants, helix_masking_policies, helix_access_tokens, helix_quota_counters, helix_consumer_usage_daily TO helix_gateway;`
  - GATE-01.3.c — `GRANT INSERT ON helix_ledger_entries TO helix_gateway;` then `REVOKE UPDATE, DELETE ON helix_ledger_entries FROM helix_gateway;` — the ledger floor, enforced by the database rather than by discipline. *(`helix_ledger_entries` is owned by the Lifecycle/Observability workstream; if that workstream names it differently the grant statement must follow — unknown until WS 08 lands, see Open questions.)*
- **GATE-01.4** — Contract and seed
  - GATE-01.4.a — Publish `helix/services/gateway/openapi/gateway-v1.yaml` covering `/oauth/token`, `/gateway/v1/consumers`, `/gateway/v1/grants`, `/v2/consume/ask`, `/v2/consume/search`, `/v2/consume/concept`, `/v2/consume/index`, `/v2/consume/answers/{ledger_id}/feedback`. Register it with the FND-04 mock server so GATE-02 can start against the mock on 24 August rather than waiting for the real service.
  - GATE-01.4.b — `helix/services/gateway/seeds/demo_consumers.sql`: three approved consumers in the demo org — `invoice-workflow-agent` (`kind='agentcore_agent'`), `helix-copilot` (`kind='copilot'`), `claude-code-dev` (`kind='mcp_client'`) — each with a Test-pinned and a Prod grant, and two masking policies named `hr-full` and `manager-banded`.

**Acceptance criteria**
- `docker compose up helix-gateway` starts the process on 8101 and `GET http://localhost/gateway/v1/healthz` returns `200 {"status":"ok"}` through nginx.
- `alembic upgrade head` creates exactly six tables, every one prefixed `helix_`, and writes one row to `alembic_version_helix`; `alembic_version` and `alembic_version_platform` are untouched.
- The AgentCore backend boots immediately afterwards — `command.check()` at `services/database/service.py:284` does not raise.
- `psql -U helix_gateway -c "SELECT 1 FROM flow LIMIT 1"` fails with `permission denied for table flow`.
- `psql -U helix_gateway -c "DELETE FROM helix_ledger_entries"` fails with `permission denied`.
- A second `helix_grants` row with the same `(org_id, consumer_id, product_id, stage)` and `status='active'` raises a unique violation.
- A `helix_consumers` row with `approved_by = created_by` raises a check violation.
- The seeded demo org has 3 consumers, 6 grants and 2 masking policies.

**Smoke tests**
```bash
# 1 · migration lands on its own head and touches nothing else
alembic -c helix/services/gateway/alembic.ini upgrade head
psql "$DATABASE_URL" -c "SELECT version_num FROM alembic_version_helix;"
psql "$DATABASE_URL" -c "SELECT count(*) FROM information_schema.tables
                         WHERE table_schema='public' AND table_name LIKE 'helix\_%';"
# PASS: exactly one row in alembic_version_helix; count = 6 after this migration

# 2 · AgentCore still boots after the Helix migration — the RuntimeError guard
python -m agentcore run --host 0.0.0.0 --port 7860 &
sleep 25 && curl -sf http://localhost:7860/health_check && echo "AGENTCORE OK"
# PASS: prints AGENTCORE OK.  FAIL: RuntimeError from command.check() => include_object is missing

# 3 · role isolation
psql "postgresql://helix_gateway:***@$PGHOST/agentcore" -c "SELECT 1 FROM flow LIMIT 1;" 2>&1 \
  | grep -q "permission denied" && echo "ISOLATION OK"

# 4 · the maker-checker floor
psql "$DATABASE_URL" -c "INSERT INTO helix_consumers
  (id,org_id,name,kind,client_id,status,created_by,approved_by)
  VALUES (gen_random_uuid(),'11111111-1111-1111-1111-111111111111','x','external_agent','x','approved',
          '22222222-2222-2222-2222-222222222222','22222222-2222-2222-2222-222222222222');" 2>&1 \
  | grep -q "violates check constraint" && echo "MAKER-CHECKER OK"
```

**Done when** — the Gateway answers a health check on port 8101 through the dev nginx, its six tables
exist under the `helix_` prefix on their own Alembic head, AgentCore still starts, and the gateway
database role provably cannot read an AgentCore table or delete a ledger row.

---

### GATE-02 · AgentCore *Helix Context* canvas node — the integration spike

| | |
|---|---|
| **Owner** | PRANJAL |
| **Sprint** | 2 · Mon 24 Aug – Fri 4 Sep 2026 |
| **Effort** | 3.0 engineer-days |
| **Depends on** | GATE-01 (may start against the FND-04 mock on 24 Aug) |
| **Blocks** | GATE-08, GATE-17 |
| **Screens** | AgentCore canvas — component sidebar entry, node body, node settings drawer (all inside the existing `AgentBuilderPage`) |
| **Tables** | none in Helix; none in AgentCore. One `helix_consumers` row is *created by the flow author through the API*, not by a migration |

This is the demo. On Friday 4 September a builder drags **Helix Context** out of the AgentCore
component sidebar, drops it on the canvas, picks *Workforce Q&A* from a dropdown, wires it into a
prompt, runs the flow, and gets a masked, cited, ledgered answer back. Everything else in this
workstream exists to make that one gesture honest. The node is additive to AgentCore — a new component
folder, two lines in a registry dict, one entry in a sidebar constant — so it needs no expand-contract
dance; nothing existing is renamed, moved or dual-written.

**Subtasks**

- **GATE-02.1** — The component module
  - GATE-02.1.a — Create `agentcore/src/backend/base/agentcore/components/helix/__init__.py` exporting `HelixContextNode`, mirroring `components/mcp/__init__.py` (which is exactly `from .mcp_node import MCPToolsNode` / `__all__ = ["MCPToolsNode"]`).
  - GATE-02.1.b — Create `agentcore/src/backend/base/agentcore/components/helix/helix_context.py` with `class HelixContextNode(NodeWithCache)`, importing `NodeWithCache` from `agentcore.custom.custom_node.node_with_cache` exactly as `components/mcp/mcp_node.py` does. Set `display_name = "Helix Context"`, `name = "HelixContext"`, `description = "Ask a governed Context Product a question and get a cited, masked answer."`, `icon = "Server"` *(reuse of the verified icon key already used by `MCPToolsNode`; a bespoke Helix glyph is deferred — see Open questions)*, `documentation = "https://<docs-host>/helix/canvas-node"`.
  - GATE-02.1.c — Set `default_keys = ["code", "_type", "tool_mode", "tool_placeholder", "consumer", "product", "mode"]`, following the `MCPToolsNode.default_keys` pattern so the node collapses to a clean face on the canvas.
  - GATE-02.1.d — Register the folder in `agentcore/src/backend/base/agentcore/components/__init__.py`: add `"helix": "agentcore.components.helix"` to `_dynamic_imports`, add `helix` to the `TYPE_CHECKING` import block, and add `"helix"` to `__all__`. All three or the category will not appear.
- **GATE-02.2** — Inputs (the node's build config)
  - GATE-02.2.a — `DropdownInput(name="consumer", display_name="Consume as", info="The Helix service account this flow consumes with. Ask your Workspace Admin to register one.", real_time_refresh=True, required=True)`.
  - GATE-02.2.b — `DropdownInput(name="product", display_name="Context Product", info="Only products this consumer holds a grant on are listed.", real_time_refresh=True, required=True)`.
  - GATE-02.2.c — `DropdownInput(name="stage", display_name="Stage", options=["prod","test"], value="prod", real_time_refresh=True)` — a Test-pinned grant structurally cannot read Prod and vice versa; the dropdown makes the choice visible rather than implicit.
  - GATE-02.2.d — `DropdownInput(name="version_pin", display_name="Version", info="Live follows the stage's current version; pinning freezes the answer contract.", value="live", real_time_refresh=True)`.
  - GATE-02.2.e — `DropdownInput(name="mode", display_name="Mode", options=["ask","search","get_concept","index","query_data"], value="ask", real_time_refresh=True)` — `ask` is Mode 1 room-service; the rest are Mode 2 primitives.
  - GATE-02.2.f — `MessageTextInput(name="question", display_name="Question", tool_mode=True, info="The plain question. Templated from upstream nodes with {variables}.")`, shown only when `mode == "ask"`.
  - GATE-02.2.g — `MessageTextInput(name="concept_path", display_name="Concept Path")`, shown only when `mode == "get_concept"`; `MessageTextInput(name="query", display_name="Query")` shown only when `mode in ("search","query_data")`.
  - GATE-02.2.h — `DropdownInput(name="on_unavailable", display_name="If Helix is unavailable", options=["fail_closed","context_only","empty_answer"], value="fail_closed")` — default is fail closed, because an agent that silently proceeds without its rulebook is worse than one that stops.
  - GATE-02.2.i — `IntInput(name="timeout_seconds", display_name="Timeout", value=30)`; `BoolInput(name="include_citations", display_name="Return citations", value=True)`; `BoolInput(name="tool_mode", display_name="Expose as agent tool", value=False)` so the node can be attached to an Agent node as a callable tool rather than run inline.
- **GATE-02.3** — Outputs (typed handles)
  - GATE-02.3.a — `Output(name="answer", display_name="Answer", method="build_answer")` returning `Message`.
  - GATE-02.3.b — `Output(name="context", display_name="Governed Context", method="build_context")` returning `Data` — the retrieved concepts, for Mode 2 builders who want to synthesise themselves.
  - GATE-02.3.c — `Output(name="citations", display_name="Citations", method="build_citations")` returning `DataFrame` with columns `concept_path`, `concept_version`, `product_version`.
  - GATE-02.3.d — `Output(name="outcome", display_name="Outcome", method="build_outcome")` returning `Message` carrying one of `answer` / `no_grounded_answer` / `clarification_needed`, so a builder can wire a fallback branch off a refusal instead of discovering it in the answer text.
  - GATE-02.3.e — `Output(name="ledger_ref", display_name="Ledger Reference", method="build_ledger_ref")` returning `Message` with the `ledger_id`, so downstream HITL and audit nodes can carry the audit handle forward.
- **GATE-02.4** — Build-time grant resolution (`update_build_config`)
  - GATE-02.4.a — Implement `async def update_build_config(self, build_config, field_value, field_name)` following `components/mcp/mcp_node.py:254`. On `field_name == "consumer"`, call the AgentCore-side proxy `GET /api/helix/consumers` and set `build_config["consumer"]["options"]`.
  - GATE-02.4.b — On `field_name in ("consumer","stage")`, call `GET /api/helix/consumers/{id}/grants?stage=<stage>` and set `build_config["product"]["options"]` to the granted product names, with `options_metadata` carrying `{"expires_in_days": n, "scopes": [...], "masking": "manager-banded"}` so the builder sees what they are wiring into before they run it.
  - GATE-02.4.c — When the grant list is empty, set `build_config["product"]["options"] = []`, `build_config["product"]["placeholder"] = "No grants — request access in Helix"`, and surface a `LinkInput`-style helper pointing at `http://localhost:3200/exchange/request?consumer=<id>`. An empty dropdown with no explanation is the most common cause of a support ticket in this shape of feature.
  - GATE-02.4.d — On `field_name == "product"`, populate `version_pin` options with `live` plus the product's Prod version list from `GET /api/helix/products/{id}/versions`.
  - GATE-02.4.e — On `field_name == "mode"`, toggle `show` on `question`, `concept_path` and `query` so the node face only ever shows the fields that mode uses.
  - GATE-02.4.f — Build time never touches data. The proxy returns product ids, names, scopes, TTL and masking-policy names only. Assert this in a test that fails if the build-time response body contains any key from the answer contract.
- **GATE-02.5** — The AgentCore-side proxy and token broker
  - GATE-02.5.a — New router `agentcore/src/backend/base/agentcore/api/helix.py` with `router = APIRouter(prefix="/helix", tags=["Helix"])`, mounted in `api/router.py` alongside the existing `include_router` calls, giving full paths under the verified `/api` prefix: `/api/helix/consumers`, `/api/helix/consumers/{id}/grants`, `/api/helix/products/{id}/versions`, `/api/helix/token`, `/api/helix/ask`.
  - GATE-02.5.b — The consumer's `client_id` and `client_secret` are stored in AgentCore's existing per-user variable store (`api/variable.py`) as `HELIX_CLIENT_ID` / `HELIX_CLIENT_SECRET`, scoped to the flow's owner. The node never receives the secret; it receives a short-lived token.
  - GATE-02.5.c — `POST /api/helix/token` performs OAuth 2.0 client-credentials against `POST http://helix-gateway:8101/oauth/token`, caches the access token in AgentCore's cache service keyed `(consumer_id, stage)` with a five-minute expiry safety margin, and returns it to the node.
  - GATE-02.5.d — Every proxy endpoint requires an authenticated AgentCore user. **Explicitly reject the synthetic root path**: `auth/utils.py:76-100` returns a non-persisted `User(id=all-zeros, is_superuser=True, role=root)` on the generic `get_current_user` path; `api/helix.py` must reject a caller whose `id` is the all-zeros UUID with `403 synthetic_principal_forbidden`. A synthetic root superuser must not be able to mint a Helix token.
- **GATE-02.6** — Frontend surfacing
  - GATE-02.6.a — Add `{ display_name: "Helix", name: "helix", icon: "Server" }` to `SIDEBAR_CATEGORIES` in `agentcore/src/frontend/src/utils/styleUtils.ts` (verified at line 216), positioned immediately after the `MCP` entry so the two governed-integration categories sit together.
  - GATE-02.6.b — Confirm the node renders in `pages/AgentBuilderPage/components/agentSidebarComponent/components/sidebarItemsList` with no bespoke code — the category is data-driven off `get_and_cache_all_types_dict` (`interface/components.py:190`). If it does not appear, the cause is a missing entry in one of the three registration points in GATE-02.1.d, not a frontend bug.
  - GATE-02.6.c — Add the node to the search index used by `sidebarFilterComponent` by ensuring `description` and `display_name` contain the words "Helix", "context", "governed", "cited".
- **GATE-02.7** — The demo flow
  - GATE-02.7.a — Author a starter flow JSON at `agentcore/src/backend/base/agentcore/initial_setup/starter_projects/helix_context_demo.json` *(directory name to be confirmed against the existing starter-project loader — `api/starter_projects.py` exists; the on-disk folder is unknown and must be verified)* wiring: Chat Input → **Helix Context** (mode `ask`) → Prompt → Agent → Chat Output, with the `citations` handle wired into a second Chat Output so the demo shows the citations beside the answer.
  - GATE-02.7.b — Script the demo: register `invoice-workflow-agent`, approve it as Workspace Admin, request and approve a Prod grant with the `manager-banded` masking policy, open the canvas, drop the node, pick the product, run, show the banded salary answer, then open the Helix ledger entry that the run wrote and show the same `ledger_id` the node emitted.

**Acceptance criteria**
- `Helix` appears as a category in the AgentCore component sidebar with one component, *Helix Context*.
- Dropping the node and selecting a consumer repopulates the Context Product dropdown with only the products that consumer holds a live grant on; a consumer with no grants shows the placeholder "No grants — request access in Helix".
- Running the demo flow returns a `Message` on the `answer` handle, a non-empty `DataFrame` on `citations`, and a `ledger_id` on `ledger_ref`.
- The `ledger_id` returned to the canvas resolves to exactly one row in `helix_ledger_entries` whose `consumer_id` is the `invoice-workflow-agent` row.
- Selecting `stage = test` and running against a Prod-only grant returns `403 stage_mismatch` and the node body shows "This grant is pinned to Prod".
- `SELECT count(*) FROM helix_consumers WHERE external_ref IS NOT NULL` equals the number of AgentCore flows that have consumed — and no other `helix_` table contains any AgentCore identifier.
- The AgentCore backend starts with the new component folder present and `command.check()` does not raise.

**Smoke tests**
```bash
# 1 · the component is registered and served to the canvas
curl -s http://localhost:7860/api/v1/all | python -c "import sys,json; d=json.load(sys.stdin); print('helix' in d, list(d.get('helix',{}).keys()))"
# PASS: True ['HelixContext']

# 2 · build-time grant resolution returns products and no data
curl -s -H "Authorization: Bearer $AC_TOKEN" \
  "http://localhost:7860/api/helix/consumers/$CONSUMER_ID/grants?stage=prod" | tee /tmp/grants.json
python - <<'PY'
import json; b=json.load(open('/tmp/grants.json'))
forbidden={'answer','generating_sql','citations','confidence','ledger_id'}
assert not (forbidden & set(json.dumps(b).lower().split('"'))), "build time leaked answer data"
print("BUILD-TIME CLEAN", [g['product_name'] for g in b])
PY

# 3 · the synthetic root superuser cannot mint a Helix token
curl -s -o /dev/null -w "%{http_code}\n" -X POST http://localhost:7860/api/helix/token \
  -H "Authorization: Bearer $SYNTHETIC_ROOT_TOKEN"
# PASS: 403

# 4 · end-to-end on the canvas
curl -s -X POST http://localhost:7860/api/v1/run/$DEMO_FLOW_ID \
  -H "Content-Type: application/json" -H "Authorization: Bearer $AC_TOKEN" \
  -d '{"input_value":"Can Grade G6 approve Rs 9,00,000?","output_type":"chat"}' | tee /tmp/run.json
LEDGER=$(python -c "import json;print(json.load(open('/tmp/run.json'))['outputs'][0]['ledger_id'])")
psql "$DATABASE_URL" -c "SELECT consumer_id, product_version FROM helix_ledger_entries WHERE id='$LEDGER';"
# PASS: exactly one row, consumer_id = invoice-workflow-agent
```

**Done when** — a person who has never seen the codebase can drag *Helix Context* onto an AgentCore
canvas, choose a Context Product from a dropdown, run the flow, read a masked answer with its
citations, and click through to the ledger entry that recorded it.

---

### GATE-03 · OAuth 2.0 client-credentials token service and the AgentCore token broker

| | |
|---|---|
| **Owner** | ADITYA |
| **Sprint** | 3 · Mon 7 Sep – Tue 15 Sep 2026 |
| **Effort** | 1.5 engineer-days |
| **Depends on** | GATE-01 |
| **Blocks** | GATE-04, GATE-05, GATE-09, GATE-15 |
| **Screens** | backend only |
| **Tables** | writes `helix_access_tokens`; reads `helix_consumers`, `helix_grants` |

Service accounts are created in the platform's own console and tokens are minted by the platform's own
token service — no Azure or Entra app registration, no cloud-portal dependency. A consumer needs
exactly one thing: outbound HTTPS to the Gateway. That is what makes an agent on a VM, an on-prem box,
another cloud or a laptop consume identically, and it is why this cannot be delegated to the enterprise
IdP, which authenticates humans.

**Subtasks**

- **GATE-03.1** — The token endpoint
  - GATE-03.1.a — `POST /oauth/token` accepting `grant_type=client_credentials`, `client_id`, `client_secret`, and an optional `scope` and `stage`. Reject any other `grant_type` with `400 unsupported_grant_type`.
  - GATE-03.1.b — Verify `client_secret` against `helix_consumers.client_secret_hash` (argon2id). Constant-time comparison; on failure return `401 invalid_client` with no distinction between unknown client and wrong secret, and rate-limit failures per `client_id` at 5 per minute.
  - GATE-03.1.c — Reject a consumer whose `status` is not `approved` with `403 consumer_not_approved`, naming the current status in the error body so the owner knows whether to chase an approval or a reinstatement.
  - GATE-03.1.d — Load the consumer's live grants for the requested `stage`. If none, return `403 no_active_grant`. If the requested `scope` exceeds the union of granted scopes, narrow silently to the intersection and return the effective scope in the response — never widen.
  - GATE-03.1.e — Mint a signed JWT: `iss` the gateway URL, `sub` the consumer id, `aud` `helix-gateway`, `jti` a fresh uuid, `exp` now + 1 hour (default; configurable **down** but never above 24 hours), custom claims `org_id`, `stage`, `scope`, `grant_ids`, `kind`. Persist the `jti` row to `helix_access_tokens` — the persisted row is what makes revocation instant.
  - GATE-03.1.f — Signing keys live in the platform secret store with a `kid` header and a two-key rotation window; publish `GET /oauth/jwks.json` so the MCP server and SDKs can verify offline.
- **GATE-03.2** — Verification middleware
  - GATE-03.2.a — `helix/services/gateway/app/auth/verify.py`: verify signature, `exp`, `aud`, then look up `helix_access_tokens.revoked_at` and the status of every id in `grant_ids`. A token whose grant was revoked one second ago must fail — expiry alone is not revocation.
  - GATE-03.2.b — Cache the grant lookup for 60 seconds keyed by `jti`, but **bust the cache synchronously on revoke** via an in-process pub/sub channel plus a `helix_access_tokens.revoked_at` re-read whenever the cached entry is older than 5 seconds. Sixty seconds of stale authorisation is not acceptable for a kill-switch.
  - GATE-03.2.c — Attach a `RequestContext` object to every request carrying `org_id`, `consumer_id`, `stage`, `scope`, `grant`, `caller_org_id`. Downstream code reads only from this object; nothing reads the raw JWT again.
- **GATE-03.3** — Legacy static share tokens
  - GATE-03.3.a — Accept a legacy static share token on `/v2/consume/*` only, mapped to a synthetic grant, and stamp every such response header `Deprecation: true` and `Sunset: <date>`.
  - GATE-03.3.b — Ledger every legacy-token call with `auth_tier='legacy_static'` so the migration report is a query, not a survey.
- **GATE-03.4** — The AgentCore token broker (the other side of GATE-02.5.c)
  - GATE-03.4.a — Cache keyed `(consumer_id, stage)` in AgentCore's cache service; refresh at 55 minutes; never write the token to the flow definition, the run record, or a log line.
  - GATE-03.4.b — On `401 invalid_token` from the Gateway, purge the cache entry and retry exactly once; a second 401 surfaces to the builder as "Helix credentials rejected — the grant may have been revoked".
- **GATE-03.5** — Per-persona validation
  - GATE-03.5.a — Table-driven test asserting: Super Admin may set the org token-lifetime ceiling; Workspace Admin may rotate a consumer's secret; Creator may not rotate; Reviewer may not mint; Root may revoke but not mint; Autopilot may neither mint nor revoke.

**Acceptance criteria**
- A valid `client_credentials` request returns a JWT with `exp − iat == 3600` and a `jti` present in `helix_access_tokens`.
- Setting the org ceiling to 900 s causes new tokens to carry `exp − iat == 900`; a request for 86 401 s is clamped to the ceiling, never granted.
- A token minted for a consumer whose grant is then revoked fails on the very next call with `401 grant_revoked` in under 5 seconds.
- Requesting `scope=data:query` on a grant that lacks it returns a token whose `scope` claim omits `data:query`; the response body reports the effective scope.
- `GET /oauth/jwks.json` returns two keys during a rotation window and verifies a token signed by either.
- A legacy static token still works and its response carries `Deprecation: true`.

**Smoke tests**
```bash
# 1 · mint
TOKEN=$(curl -s -X POST http://localhost/oauth/token \
  -d grant_type=client_credentials -d client_id=$CID -d client_secret=$CSEC -d stage=prod \
  | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")
python -c "import jwt,sys;d=jwt.decode('$TOKEN',options={'verify_signature':False});print(d['exp']-d['iat'],d['scope'],d['stage'])"
# PASS: 3600 ['answer:read','search:read'] prod

# 2 · revocation beats expiry
curl -s -X POST http://localhost/gateway/v1/grants/$GRANT_ID/revoke -H "Authorization: Bearer $ADMIN"
sleep 5
curl -s -o /dev/null -w "%{http_code}\n" -X POST http://localhost/v2/consume/ask \
  -H "Authorization: Bearer $TOKEN" -d '{"question":"anything"}'
# PASS: 401

# 3 · scopes narrow, never widen
curl -s -X POST http://localhost/oauth/token -d grant_type=client_credentials \
  -d client_id=$CID -d client_secret=$CSEC -d scope="answer:read data:query" \
  | python -c "import sys,json;print(json.load(sys.stdin)['scope'])"
# PASS: "answer:read"  (data:query silently dropped, not granted)

# 4 · persona matrix
pytest helix/services/gateway/tests/test_token_personas.py -q
# PASS: 9 passed  (one per identity in the persona table)
```

**Done when** — every consumer in the system authenticates with a client id and secret it obtained from
the Helix console, receives a one-hour token, and stops working within five seconds of a Workspace
Admin clicking revoke.

---

### GATE-04 · The Policy Enforcement Point — masking, row filters, quotas, stage pinning

| | |
|---|---|
| **Owner** | ADITYA (2.0) + PRANJAL (0.5, see the cut-line reassignment) |
| **Sprint** | 3 · Mon 7 Sep – Tue 15 Sep 2026 |
| **Effort** | 2.5 engineer-days |
| **Depends on** | GATE-03 |
| **Blocks** | GATE-05, GATE-06, GATE-07, GATE-08, GATE-09, GATE-11, GATE-14, GATE-15, GATE-16 |
| **Screens** | backend only |
| **Tables** | reads `helix_grants`, `helix_masking_policies`; writes `helix_quota_counters`, `helix_consumer_usage_daily`, `helix_ledger_entries` |

Every request passes one enforcement point before it touches a Lake. If masking lives in the answer
path rather than at the door, then a second surface — MCP, the SDK, the playground, the copilot —
inherits nothing, and the governance story is only as strong as the last surface someone remembered.
This is the single most important backend task in the workstream and it is deliberately the one with
the most days on it.

**Subtasks**

- **GATE-04.1** — The PEP pipeline
  - GATE-04.1.a — `helix/services/gateway/app/pep/pipeline.py` exposing one function `async def enforce(ctx: RequestContext, request: ConsumeRequest) -> EnforcedPlan`. Every consumption route — REST, MCP, playground, copilot — calls this and only this. A CI rule (GATE-17) asserts no route reaches the Helix core client without an `EnforcedPlan`.
  - GATE-04.1.b — Ordered stages: `authorise_scope` → `pin_stage` → `resolve_version` → `check_quota` → `compile_masking` → `compile_row_filters` → `shield` → dispatch → `apply_response_masking` → `guardrails` → `ledger`. Each stage emits a `policy_action` entry so the answer contract can report exactly what was done to it.
- **GATE-04.2** — Scope authorisation
  - GATE-04.2.a — Map route to required scope: `/v2/consume/ask` → `answer:read`; `/search` → `search:read`; `/concept` → `concept:read`; `/index` → `index:read`; `/query` → `data:query`; feedback → `feedback:write`.
  - GATE-04.2.b — Missing scope returns `403 insufficient_scope` with `WWW-Authenticate: Bearer scope="data:query"` and a body naming which grant would need to be widened and who may approve it.
- **GATE-04.3** — Stage pinning
  - GATE-04.3.a — A Prod token may resolve only Prod versions; a Test token only Test. Cross-stage resolution raises `403 stage_mismatch` before any retrieval runs.
  - GATE-04.3.b — Every answer served from a Test grant carries `"environment": "candidate"` on the wire, so a UAT answer can never be mistaken for production truth by a downstream system that only reads JSON.
- **GATE-04.4** — Version resolution and lifecycle
  - GATE-04.4.a — `product_version_id IS NULL` resolves to the live version for the stage; a pinned grant resolves to exactly that version and ignores promotions.
  - GATE-04.4.b — If the resolved version's product is deprecated, attach `lifecycle: {state, sunset_date, successor}` to the response. After `sunset_date`, return `410 Gone` with the same successor pointer.
  - GATE-04.4.c — Refuse to *renew* or *issue* a grant against a deprecated product past its sunset date — `409 product_sunset`, successor named. Long-lived and renewable is a property of an active product; retirement is precisely the event that ends renewal.
- **GATE-04.5** — Masking
  - GATE-04.5.a — `helix/services/gateway/app/pep/masking.py` compiles `helix_masking_policies.rules` into a matcher keyed by concept path glob and sensitivity tag (`public`/`internal`/`confidential`/`pii`), producing one of four actions: `mask` (replace with a token), `redact` (remove the field entirely), `generalise` (band a number, coarsen a date, region-ise a location), `deny` (refuse the whole request with `403 masked_concept_required`).
  - GATE-04.5.b — Masking applies **during retrieval**, not after synthesis. The model must never see the unmasked value, or a paraphrase leaks what the mask removed. This is the single most testable claim in the workstream: `test_model_never_sees_masked_value.py` asserts the prompt sent to model-service on 8001 contains no unmasked salary figure.
    Row filters (GATE-04.6) are injected into the governed SQL before execution for the same reason.
  - GATE-04.5.c — Every applied rule appends `{"type":"mask","field":…,"action":…}` to `policy_actions`, so the consumer is told what was done rather than silently handed a partial truth.
  - GATE-04.5.d — Retrieval and search caches key on `(product_id, version_id, consumer_policy_hash)` where the hash covers the compiled masking policy and row filters. A masked and an unmasked consumer must never share a cache entry — the test seeds two consumers on one product and asserts distinct cache keys.
- **GATE-04.6** — Row and scope filters
  - GATE-04.6.a — `row_filters` is a list of attribute rules, not a DSL: `{"field":"region","op":"eq","value":"EU"}`, `{"field":"department","op":"in","value":"$consumer.departments"}`. Attribute rules first; a policy language only if a real tenant outgrows them.
  - GATE-04.6.b — Filters are compiled to parameterised SQL predicates and injected into the governed SQL by the query builder, never string-concatenated. A test feeds `value = "'; DROP TABLE …"` and asserts the generated SQL parameterises it.
  - GATE-04.6.c — `$consumer.<attr>` placeholders resolve from the grant, and — where an on-behalf-of claim is present — `$user.<attr>` resolves from the verified end-user claim. Absent claim plus a `$user.` reference is a `403 on_behalf_of_required`, never a silently unfiltered query.
- **GATE-04.7** — Quotas and honest 429s
  - GATE-04.7.a — Two limits per grant: `quota_qps` (token bucket, in-memory per replica with a Redis-backed shared counter — the store is unknown until FND infrastructure lands and must be verified) and `quota_daily_answers` (a `helix_quota_counters` row per `(grant_id, window_date)` in the org's timezone).
  - GATE-04.7.b — An org-level aggregate cap protects against a single noisy consumer starving its neighbours; exceeding it returns 429 attributed to the org, not to the consumer, so the operator debugs the right thing.
  - GATE-04.7.c — A 429 always carries `Retry-After` in seconds, `X-Helix-Quota-Limit`, `X-Helix-Quota-Remaining`, `X-Helix-Quota-Reset` (RFC 3339), and a body naming which limit was hit. A 429 with no retry hint is a bug, asserted as such in test.
  - GATE-04.7.d — Quota consumption is recorded even on a refusal outcome — a `no_grounded_answer` still cost a retrieval and a model call.
- **GATE-04.8** — Anti-Pattern Shield and guardrails
  - GATE-04.8.a — The shield stays in-path and is **versioned with the product**, so promoting a version pins the shield rules that were tested with it. Resolve the shield ruleset from the resolved version, never from "latest".
  - GATE-04.8.b — Call guardrails-service on 8005 on the draft answer; a guardrail block converts the outcome to `no_grounded_answer` with `policy_actions` naming the guardrail, and is ledgered as a refusal, not as an error.
- **GATE-04.9** — Ledger write
  - GATE-04.9.a — One append-only entry per request carrying: consumer id, on-behalf-of user if present, question, product and version, stage, generating SQL, citations, masking and filter actions, outcome, confidence, latency per hop, quota state, trace id, and `auth_tier`.
  - GATE-04.9.b — The write is fire-and-forget off the critical path but **at-least-once**: a failed write retries to a durable outbox. An answer that was served but not ledgered is a compliance incident; the outbox depth is an alert.

**Acceptance criteria**
- Two consumers on the same product and the same question receive different answers — one exact, one banded — with no code path outside `pep/pipeline.py` involved.
- The prompt sent to model-service for the banded consumer contains no unmasked salary figure (asserted by capturing the outbound request).
- A grant carrying `region = 'EU'` produces governed SQL containing a parameterised `region = $1` predicate, and the returned rows contain no non-EU row.
- The 1 001st answer of the day on a 1 000-answer grant returns `429` with `Retry-After` and `X-Helix-Quota-Reset` set to the next midnight in the org's timezone.
- A Test-pinned token asking for a Prod version returns `403 stage_mismatch` before any retrieval.
- A deprecated product answers with a `lifecycle` block; after `sunset_date` the same call returns `410` naming the successor.
- Every one of the six outcomes above appears as a row in `helix_ledger_entries`; the count of ledger rows equals the count of consumption requests, refusals included.

**Smoke tests**
```bash
# 1 · one lake, two lawful views
for T in $HR_FULL_TOKEN $MANAGER_BANDED_TOKEN; do
  curl -s -X POST http://localhost/v2/consume/ask -H "Authorization: Bearer $T" \
    -d '{"question":"What is the average salary in Grade G6?"}' \
    | python -c "import sys,json;d=json.load(sys.stdin);print(d['answer'][:60],'|',d['policy_actions'])"
done
# PASS: line 1 exact figure, policy_actions []; line 2 a band, policy_actions [{'type':'mask',...}]

# 2 · the model never sees the unmasked value
pytest helix/services/gateway/tests/test_model_never_sees_masked_value.py -q
# PASS: 1 passed

# 3 · honest 429
for i in $(seq 1 1001); do curl -s -o /dev/null -X POST http://localhost/v2/consume/ask \
  -H "Authorization: Bearer $CAPPED_TOKEN" -d '{"question":"ping"}'; done
curl -si -X POST http://localhost/v2/consume/ask -H "Authorization: Bearer $CAPPED_TOKEN" \
  -d '{"question":"ping"}' | egrep -i "^HTTP|Retry-After|X-Helix-Quota"
# PASS: HTTP/1.1 429 ; Retry-After: <seconds> ; X-Helix-Quota-Reset: <next local midnight>

# 4 · row filters are parameterised, not concatenated
pytest helix/services/gateway/tests/test_row_filter_injection.py -q
# PASS: 4 passed (eq, in, $consumer, sql-injection attempt)

# 5 · ledger completeness
psql "$DATABASE_URL" -c "SELECT (SELECT count(*) FROM helix_ledger_entries WHERE created_at > now()-interval '10 min')
                              = (SELECT count(*) FROM helix_consumer_usage_daily_events_today) AS balanced;"
# PASS: balanced = t
```

**Done when** — the same product, asked the same question by two differently-granted consumers, returns
two lawfully different answers, each one explaining in `policy_actions` exactly what the door did to it,
and both appearing in the ledger.

---

### GATE-05 · Revocation, kill-switch, and Test-pinned UAT grants

| | |
|---|---|
| **Owner** | PRANJAL *(reassigned from ADITYA to balance the MUST subset)* |
| **Sprint** | 3 · Mon 7 Sep – Tue 15 Sep 2026 |
| **Effort** | 1.0 engineer-days |
| **Depends on** | GATE-04 |
| **Blocks** | GATE-07, GATE-12 |
| **Screens** | backend only (the screens are GATE-07.4 and GATE-07.8) |
| **Tables** | updates `helix_grants`, `helix_access_tokens`; writes `helix_ledger_entries` |

Sharing is per-version, not Prod-only. On promotion to Test a candidate becomes shareable with
Test-pinned credentials so consuming teams integrate their *real* agents against it before release —
and those credentials expire at promotion, which is the whole point. Revocation is the other half: a
grant that cannot be killed in one click is not a grant, it is a giveaway.

**Subtasks**

- **GATE-05.1** — Grant revocation
  - GATE-05.1.a — `POST /gateway/v1/grants/{id}/revoke` with a required `reason`. Sets `helix_grants.status='revoked'`, sets `revoked_at` on every `helix_access_tokens` row whose `grant_ids` contains the grant, and publishes a cache-bust on the in-process channel.
  - GATE-05.1.b — Authorisation: Workspace Admin of the owning workspace, Super Admin, or Root (break-glass). Creator and Reviewer receive `403`. Autopilot receives `403 autopilot_may_not_revoke`.
  - GATE-05.1.c — Two ledger entries: one `grant_revoked` in the producer org, and — if `cross_org` — one in the peer org sharing the same `grant_id`.
- **GATE-05.2** — Org kill-switch ("unshare now")
  - GATE-05.2.a — `POST /gateway/v1/products/{id}/kill-switch` revokes every grant on a product across all consumers in one transaction, and invalidates every cached credential.
  - GATE-05.2.b — Super Admin only. The confirmation payload must echo the count of consumers about to be cut off; the API rejects the call if the echoed count does not match the server's count, so nobody fires it on stale information.
  - GATE-05.2.c — Fan-out notification to every affected consumer's owner, with the reason string.
- **GATE-05.3** — Test-pinned UAT grants
  - GATE-05.3.a — Creating a grant with `stage='test'` defaults `expires_at` to now + 14 days and `quota_daily_answers` to the low tier.
  - GATE-05.3.b — Approval is the same share gate with a lighter default: Workspace Admin, delegable to Reviewer for org-internal consumers. A cross-org Test grant still requires the full three-approval path of GATE-06 — lighter approval never crosses a tenant boundary.
  - GATE-05.3.c — On promotion of the pinned version to Prod, a listener expires every Test grant on that version (`status='expired'`) and notifies the consumer's owner with the Prod grant-request link.
  - GATE-05.3.d — A Test grant answers with `"environment": "candidate"` (GATE-04.3.b) and its Consumer Registry row is badged Test.
- **GATE-05.4** — Suspension and reinstatement
  - GATE-05.4.a — `status='suspended'` is reversible and used for anomaly response (a consumer at 100× baseline); `revoked` is terminal. Reinstating a suspended grant does not require re-approval; un-revoking is impossible by design and the API has no route for it.
- **GATE-05.5** — Anomaly hook
  - GATE-05.5.a — A daily job compares `helix_consumer_usage_daily.calls` against the trailing 14-day median and raises an alert at 10× and an auto-suspend proposal at 100×. The auto-suspend is a **proposal** requiring a human click — Autopilot never suspends by itself.

**Acceptance criteria**
- Revoking a grant kills every live token derived from it within 5 seconds, measured by a client polling in a loop.
- The kill-switch with a mismatched consumer count returns `409 stale_count` and changes nothing.
- A Test grant created today has `expires_at` 14 days out and is badged `candidate` on the wire.
- Promoting the pinned version expires the Test grant and the next call returns `401 grant_expired` with the Prod-request link in the body.
- Creator and Reviewer receive `403` on revoke; Root's revoke is ledgered with `actor_kind='root'`.
- A revoked grant has no route back; `POST …/reinstate` on a revoked grant returns `404`.

**Smoke tests**
```bash
# 1 · revoke beats a live token in under five seconds
( while true; do curl -s -o /dev/null -w "%{http_code} " -X POST http://localhost/v2/consume/ask \
   -H "Authorization: Bearer $TOKEN" -d '{"question":"ping"}'; sleep 1; done ) &
curl -s -X POST http://localhost/gateway/v1/grants/$GRANT/revoke -H "Authorization: Bearer $WSADMIN" \
  -d '{"reason":"smoke test"}'
# PASS: the 200 stream turns to 401 within five printed codes

# 2 · the kill-switch refuses to fire on stale information
curl -s -o /dev/null -w "%{http_code}\n" -X POST http://localhost/gateway/v1/products/$PID/kill-switch \
  -H "Authorization: Bearer $SUPERADMIN" -d '{"reason":"incident","expected_consumer_count":99}'
# PASS: 409

# 3 · Test grants expire at promotion
psql "$DATABASE_URL" -c "SELECT status FROM helix_grants WHERE id='$TEST_GRANT';"   # active
curl -s -X POST http://localhost:8100/internal/versions/$VER/promote -H "Authorization: Bearer $ADMIN"
psql "$DATABASE_URL" -c "SELECT status FROM helix_grants WHERE id='$TEST_GRANT';"   # expired
# PASS: active -> expired

# 4 · persona matrix
pytest helix/services/gateway/tests/test_revocation_personas.py -q
# PASS: 9 passed
```

**Done when** — a Workspace Admin can end a consumer's access in one click and prove within five seconds
that it is over, and a UAT grant cannot outlive the promotion of the candidate it was issued against.

---

### GATE-06 · Cross-organisation sharing — the one door

| | |
|---|---|
| **Owner** | ADITYA |
| **Sprint** | 3 · Mon 7 Sep – Tue 15 Sep 2026 |
| **Effort** | 2.5 engineer-days |
| **Depends on** | GATE-04 |
| **Blocks** | GATE-07.10, GATE-12.4 |
| **Screens** | backend + the cross-org wizard and tracker in GATE-07 |
| **Tables** | creates `helix_cross_org_shares`, `helix_synthetic_principals`; updates `helix_grants` |

This is the highest-value target in the system and it must be treated as such. One organisation's
context reaching another organisation's agent is the feature that makes a consultancy-built platform
saleable across a client's supply chain — and it is also the single failure that would end the product.
The design therefore has one door, one module, one CI rule, and three approvals across two tenants.

The mechanism: a cross-org share **executes in the producer's context** through a **synthetic,
non-loginable principal** scoped to exactly the granted version. The consumer never obtains a session,
a role, or a row in the producer org. Retrieval, graph walk and governed SQL all run as the producer;
only the finished, masked answer crosses the boundary.

**Subtasks**

- **GATE-06.1** — Schema
  - GATE-06.1.a — `helix_synthetic_principals`: `id uuid PK`, `producer_org_id uuid NOT NULL`, `consumer_org_id uuid NOT NULL`, `grant_id uuid NOT NULL`, `product_version_id uuid NOT NULL`, `created_at`, `revoked_at NULL`, `can_login boolean NOT NULL DEFAULT false CHECK (can_login = false)`. The check constraint is not decorative — it makes "non-loginable" a property the database refuses to relax.
  - GATE-06.1.b — The principal is scoped to a **version**, not a product. A new product version requires a new principal and therefore a new approval round. `UNIQUE (grant_id, product_version_id)`.
  - GATE-06.1.c — `helix_synthetic_principals` rows must not appear in `helix_users`; a CI query asserts `SELECT count(*) FROM helix_users u JOIN helix_synthetic_principals p ON u.id = p.id` is zero.
  - GATE-06.1.d — `helix_cross_org_shares`: `id`, `grant_id`, `producer_org_id`, `consumer_org_id`, `residency_family text`, `status text CHECK IN ('proposed','approved_1','approved_2','active','revoked')`, `approval_1_by/at` (producer Workspace Admin), `approval_2_by/at` (producer Super Admin), `approval_3_by/at` (consumer Super Admin), `created_by`, and `CHECK (created_by NOT IN (approval_1_by, approval_2_by, approval_3_by))`.
- **GATE-06.2** — The residency gate
  - GATE-06.2.a — A cross-org share is **refused at creation** unless both organisations share a residency family. Read `residency_family` from the tenancy workstream's organisation table *(exact table and column name unknown — must be verified against WS Tenancy; see Open questions)*. Mismatch returns `422 residency_family_mismatch` naming both families.
  - GATE-06.2.b — The check runs at creation **and again at every token mint**, because a tenant can be migrated between residency families after a share is approved. A share whose residency has drifted is auto-suspended and its owner notified.
- **GATE-06.3** — The three approvals
  - GATE-06.3.a — Approval 1: producer **Workspace Admin** — "this consumer may read my workspace's product".
  - GATE-06.3.b — Approval 2: producer **Super Admin** — "my organisation accepts this content leaving it".
  - GATE-06.3.c — Approval 3: consumer **Super Admin** — "my organisation accepts this content entering it, with the obligations attached".
  - GATE-06.3.d — Order is enforced; approval 3 cannot precede approval 2. Each approval writes a ledger entry in its own org. Any approver may reject, which returns the share to `proposed` with the rejection reason and notifies the proposer.
  - GATE-06.3.e — The proposer may not be any of the three approvers (the check constraint in GATE-06.1.d), and Root may not stand in for any of them.
- **GATE-06.4** — The one module
  - GATE-06.4.a — `helix/services/gateway/app/crossorg/broker.py` is the **only** module in the entire Helix codebase permitted to construct a query context whose `org_id` differs from `ctx.caller_org_id`. It exposes exactly one public function: `async def assume_producer_context(share_id, version_id) -> RequestContext`.
  - GATE-06.4.b — Every other module obtains its context from `RequestContext` and a shared helper that raises `CrossOrgViolation` if asked to build a context for a foreign org.
  - GATE-06.4.c — The broker refuses if: the share is not `active`; the residency families differ; the requested version is not the granted version; the principal is revoked; the grant is expired.
  - GATE-06.4.d — Masking for a cross-org grant is compiled from the **producer's** masking policy for that consumer. The consumer org's own policies have no authority over the producer's content.
- **GATE-06.5** — Two ledger writes, one grant id
  - GATE-06.5.a — Every cross-org answer writes two `helix_ledger_entries` rows: one with `org_id = producer_org_id`, one with `org_id = consumer_org_id`, both carrying the same `grant_id` and `cross_org = true` and the same `correlation_id`.
  - GATE-06.5.b — The consumer-side row omits the generating SQL and the producer's internal concept ids; it carries the answer, the citations by public concept path, the product version and the policy actions. Both orgs can audit the same event without either learning something it should not.
  - GATE-06.5.c — A test asserts the two rows always appear together: killing the producer-side write must roll back or retry both, never leave one.
- **GATE-06.6** — The CI rule
  - GATE-06.6.a — `helix/tests/ci/test_cross_org_single_door.py` walks the AST of every file under `helix/services/` and `helix/core/`, collecting every assignment or keyword argument named `org_id`, `producer_org_id` or `tenant_id` whose value is not derived from `ctx.caller_org_id`. The allowlist contains exactly one path: `helix/services/gateway/app/crossorg/broker.py`. Any other hit fails the build with the file and line.
  - GATE-06.6.b — A runtime companion test instantiates every repository class and asserts that asking it for a foreign org raises `CrossOrgViolation`.
  - GATE-06.6.c — The allowlist lives in the test file, not in configuration, so widening it requires a code review on a file whose name says what it protects.

**Acceptance criteria**
- Creating a cross-org share between orgs in different residency families returns `422` and writes no row.
- A share requires exactly three approvals in order; attempting approval 3 before approval 2 returns `409 approval_out_of_order`.
- The proposer cannot be an approver — `409 self_approval_forbidden`.
- The synthetic principal cannot log in: `POST /auth/login` with its id returns `401` and the row fails a `can_login = true` update with a check violation.
- A cross-org answer produces exactly two ledger rows with the same `grant_id`, one per org; the consumer-side row contains no `generating_sql`.
- Promoting a new product version does **not** widen the share — the consumer continues to read the granted version until a new share is approved.
- `pytest helix/tests/ci/test_cross_org_single_door.py` passes, and deliberately adding a foreign-org context construction anywhere else fails it.

**Smoke tests**
```bash
# 1 · residency gate
curl -s -o /dev/null -w "%{http_code}\n" -X POST http://localhost/gateway/v1/cross-org-shares \
  -H "Authorization: Bearer $PRODUCER_WSADMIN" \
  -d '{"product_version_id":"'$VER'","consumer_org_id":"'$OTHER_REGION_ORG'"}'
# PASS: 422 residency_family_mismatch

# 2 · three approvals, in order
curl -s -X POST .../cross-org-shares/$S/approve -H "Authorization: Bearer $CONSUMER_SUPERADMIN"
# PASS: 409 approval_out_of_order   (approval 3 attempted first)

# 3 · the synthetic principal is not a user
psql "$DATABASE_URL" -c "UPDATE helix_synthetic_principals SET can_login = true WHERE id='$PID';"
# PASS: ERROR: new row violates check constraint
psql "$DATABASE_URL" -c "SELECT count(*) FROM helix_users u JOIN helix_synthetic_principals p ON u.id=p.id;"
# PASS: 0

# 4 · two ledger writes, one grant id
curl -s -X POST http://localhost/v2/consume/ask -H "Authorization: Bearer $CROSS_ORG_TOKEN" -d '{"question":"..."}'
psql "$DATABASE_URL" -c "SELECT org_id, cross_org, generating_sql IS NOT NULL AS has_sql
                         FROM helix_ledger_entries WHERE grant_id='$GRANT' ORDER BY org_id;"
# PASS: two rows, cross_org = t on both, has_sql = t on the producer row and f on the consumer row

# 5 · the one-door rule holds
pytest helix/tests/ci/test_cross_org_single_door.py -q
# PASS: 2 passed.  Then add `org_id=other_org` to any file under helix/services/ and re-run: FAIL with path+line
```

**Done when** — one organisation's agent can read another organisation's context product, three named
people across two tenants approved it, both organisations can audit the same call from their own ledger,
and a single CI test proves no other code path in the product can ever return another organisation's
content.

---

### GATE-07 · Gateway & Grants screens — Group J, 11 screens

| | |
|---|---|
| **Owner** | ADITYA |
| **Sprint** | 3 · Mon 7 Sep – Tue 15 Sep 2026 |
| **Effort** | 2.0 engineer-days |
| **Depends on** | GATE-04, GATE-05, GATE-06; the Helix app shell, navigation and shared design tokens from the Frontend workstream |
| **Blocks** | GATE-12 |
| **Screens** | 11 — Consumers list, Consumer registration, Registration approval, Grants list, Grant editor, Grant approval, Credentials, Revocation & kill-switch, Quota & usage, Cross-org share wizard, Cross-org approval tracker |
| **Tables** | none new |

These live under the **Operations** navigation area of the Helix frontend on 3200. They are the
administrative face of everything GATE-03 to GATE-06 built. The estimate assumes the shared design-token
package exists and is expressed in **px, not rem** — AgentCore sets `html { font-size: 14.5px }`, so a
rem-based token package silently rescales every Helix control the moment the two apps share a stylesheet.

**Subtasks**

- **GATE-07.1** — `ConsumersList` (`helix/frontend/src/pages/Operations/Consumers/ConsumersList.tsx`)
  - GATE-07.1.a — Columns: name, kind badge (`agentcore_agent` renders an AgentCore glyph), owning workspace, owner, status, grants count, last call, actions.
  - GATE-07.1.b — Filters: status, kind, workspace, stage, "no call in 30 days".
  - GATE-07.1.c — Empty state: "No consumers yet. A consumer is an ID card for a robot — register one, and a Workspace Admin approves it." with a primary action visible only to Creator and above.
  - GATE-07.1.d — Persona rendering: Creator sees Register; Workspace Admin additionally sees Approve/Revoke; Domain Admin sees all workspaces read-only; Consumer sees a 403 empty state naming who to ask.
- **GATE-07.2** — `ConsumerRegistration` — a two-step form (identity, then ownership) ending in a proposal, never a direct write. Shows the exact approval that will be required and who holds it.
- **GATE-07.3** — `RegistrationApproval` — the Workspace Admin's inbox item: proposer, purpose, owner, requested kind, and an explicit "you are accepting accountability for this robot" confirmation. Self-approval is not rendered as a disabled button; the item does not appear in the proposer's own inbox at all.
- **GATE-07.4** — `GrantsList` — grouped by product, badged by stage, with TTL countdown chips that turn amber at 14 days and red at 3. A grant inside 3 days of expiry sorts to the top.
- **GATE-07.5** — `GrantEditor` — scopes as checkboxes with plain-English descriptions, masking policy picker with a live preview against a sample answer, row-filter builder (attribute rules only: field, operator, value or `$consumer.attr`), TTL, quotas. A diff panel shows what changes relative to the current grant so an approver reviews a delta, not a form.
- **GATE-07.6** — `GrantApproval` — shows the requesting consumer's registry card (30-day usage, last call, other grants) beside the requested scopes, so the approver decides with context. Prod grants show the full gate; Test grants show the lighter gate and say so.
- **GATE-07.7** — `Credentials` — client id always visible; client secret revealed exactly once at creation with a copy button and a "you will not see this again" warning; rotate produces a new secret and shows both overlap windows. Reveal is ledgered.
- **GATE-07.8** — `RevocationAndKillSwitch` — per-grant revoke with a mandatory reason, and the product-level kill-switch behind a typed confirmation that requires the operator to type the consumer count shown on screen (feeding GATE-05.2.b's stale-count check).
- **GATE-07.9** — `QuotaAndUsage` — per-consumer sparkline of calls, answers and refusals; today's quota consumption with the reset time in the org's timezone; the 429 count as a first-class number, because a consumer being throttled and nobody noticing is the quiet failure mode.
- **GATE-07.10** — `CrossOrgShareWizard` — four steps: pick version (pinning is mandatory and the UI has no "live" option), pick peer org (list filtered to the same residency family, with the excluded orgs shown greyed and labelled with their family so the operator understands the refusal), set masking and filters, review. The review step names all three approvers by name before submission.
- **GATE-07.11** — `CrossOrgApprovalTracker` — a three-lane tracker showing which of the three approvals has landed, in which org, when, and by whom; rejection shows the reason inline.

**Acceptance criteria**
- All 11 routes render under Operations with correct persona gating; a Consumer hitting any of them sees a 403 empty state naming the role that could help.
- Every list has a distinct empty state, loading skeleton and error state — no spinner-forever, no blank page.
- The client secret is rendered exactly once and never returned by any subsequent GET (asserted in test against the API, not just the UI).
- A Creator's own registration proposal does not appear in that Creator's approval inbox.
- The kill-switch cannot be fired without typing the exact consumer count.
- The cross-org wizard offers no unpinned version and no peer org outside the residency family.
- Design tokens resolve in px; a rendered control measured at the default zoom matches the token spec within 1 px in both the Helix app and the shell.

**Smoke tests**
```bash
cd helix/frontend && npm run test -- --run src/pages/Operations
# PASS: all suites green, including the persona-gating table test (6 personas x 11 screens)

npx playwright test e2e/gateway-screens.spec.ts
# PASS: 11 route smoke tests, 6 persona gating tests, 3 empty-state tests, 1 secret-reveal-once test

# secret is never re-served
curl -s -H "Authorization: Bearer $WSADMIN" http://localhost/gateway/v1/consumers/$CID \
  | grep -qi "client_secret\"" && echo "FAIL: secret re-served" || echo "SECRET NOT RE-SERVED"
```

**Done when** — a Workspace Admin can register a consumer, approve it, grant it scoped and masked
access with a TTL and a quota, watch its usage, and revoke it, without a developer touching the
database.

---

### GATE-08 · Helix node hardening — grant resolution, error paths, and the six invocation points

| | |
|---|---|
| **Owner** | PRANJAL |
| **Sprint** | 3 · Mon 7 Sep – Tue 15 Sep 2026 |
| **Effort** | 2.0 engineer-days |
| **Depends on** | GATE-02, GATE-04 |
| **Blocks** | GATE-17 |
| **Screens** | AgentCore canvas node states (5 error and degraded states, 1 empty state) |
| **Tables** | none |

The spike proved the happy path on 4 September. This task makes it survivable: what the *agent builder*
sees when the grant expired overnight, when the product was deprecated last week, when Helix is down,
when the quota ran out at 3 p.m., and when the honest answer is that there is no grounded answer. An
integration whose failure modes are undesigned is a support queue, not a product.

**Subtasks**

- **GATE-08.1** — Error and degraded paths, each with a designed builder experience

  | Condition | Wire | What the builder sees on the canvas |
  |---|---|---|
  | Grant expired | `401 grant_expired` | Node border red; body reads "Grant on *Workforce Q&A* expired 12 Sep. Request renewal →" with a deep link to `/exchange/request?consumer=…&product=…`. The flow build fails at this node, not three nodes later. |
  | Grant revoked | `401 grant_revoked` | Same treatment, different copy: "Access was revoked by <approver> on <date>. Reason: <reason>." The reason is shown because a builder who does not know why will simply ask for it again. |
  | Product deprecated | `200` + `lifecycle` | Answer still returned; an amber chip on the node reads "deprecated · sunset 12 Nov 2026 · successor *Workforce Q&A v2*" and a one-click action rewires the node to the successor product. |
  | Product past sunset | `410 Gone` | Node red; "This product was retired on 12 Nov 2026. Successor: *Workforce Q&A v2* → switch". Never a bare 404. |
  | Helix unavailable | `503` / connect timeout | Behaviour follows the `on_unavailable` input: `fail_closed` (default) stops the run with "Helix Gateway unreachable — this node is set to fail closed"; `context_only` proceeds with an empty context and stamps the output `degraded=true`; `empty_answer` emits an empty answer on the `outcome` handle so a builder can branch. |
  | Live source unavailable | `200` + `policy_actions: degraded` | Amber chip "answered from context only — live data unavailable"; the answer is still cited. |
  | Quota exceeded | `429` + `Retry-After` | Node shows "1 000 / 1 000 daily answers used · resets 00:00 IST". At run time the node retries once if `Retry-After` ≤ 30 s, otherwise fails with the reset time in the message. |
  | Ungrounded refusal | `200`, `outcome=no_grounded_answer` | `answer` handle emits empty; `outcome` handle emits `no_grounded_answer`; amber chip "no grounded answer — 3 concepts consulted"; the citations handle still carries what *was* consulted, so the builder can see whether the product simply lacks the concept. |
  | Clarification needed | `200`, `outcome=clarification_needed` | The `outcome` handle carries the candidates (e.g. *Annual Bonus* vs *Joining Bonus*); the builder wires them into a HITL or a disambiguation prompt. |
  | No grant at all | build-time | Product dropdown empty with "No grants — request access in Helix" and the request link (GATE-02.4.c). |

  - GATE-08.1.a — Implement each as a distinct exception class in `components/helix/errors.py` mapped to node status and message; no generic `except Exception` swallowing.
  - GATE-08.1.b — Every failure logs the `ledger_id` when one exists, so a builder's screenshot is enough for support to find the exact call.
- **GATE-08.2** — Build-time versus run-time grant resolution, stated precisely
  - GATE-08.2.a — **Build time** (canvas, `update_build_config`): the AgentCore backend calls the Gateway with the *flow owner's* AgentCore session, proxied through `/api/helix/…`. It returns grant metadata only — product id, name, scopes, TTL, masking-policy name. No token is minted, nothing is ledgered as a consumption event, and no answer data can be returned.
  - GATE-08.2.b — **Run time** (flow execution): the node asks the AgentCore token broker for a token for `(consumer, stage)`; the broker mints or reuses a cached one-hour token; the node calls the Gateway with it. The node never holds the client secret, and the token is never written into the flow definition or the run record.
  - GATE-08.2.c — A grant that was valid at build time and revoked before run time fails at run time with `401 grant_revoked` — build-time validity is never cached as run-time authorisation. A test asserts exactly this sequence.
  - GATE-08.2.d — Exporting a flow that contains a Helix Context node exports the consumer *name* and product *name*, never the ids or the secret. Importing it into another org leaves the node unconfigured with "select a consumer" rather than silently binding to a stranger's grant.
- **GATE-08.3** — `helix_consumers` gets one row per consuming agent, and nothing else
  - GATE-08.3.a — When a flow first consumes, the AgentCore backend supplies `external_ref = <flow_id>` on the consumer registration request. Helix stores the string. It never calls back, never joins, never resolves it.
  - GATE-08.3.b — Two flows sharing one service account share one `helix_consumers` row; the registry shows the consumer, not the flows. If a team wants per-flow attribution they register per-flow consumers — that is a governance choice, not a schema feature.
  - GATE-08.3.c — Deleting a flow in AgentCore does **not** delete the Helix consumer. The consumer is revoked by a Workspace Admin in Helix, deliberately, and the orphan shows in the registry as "no call in N days". Cascading a delete across the product boundary is exactly the coupling this design refuses.
- **GATE-08.4** — The six AgentCore invocation points, mapped explicitly

  | Point | Status in this window | Where it lands |
  |---|---|---|
  | **ENRICH** — pull governed context into a prompt | **In scope.** | The `context` and `answer` handles of the Helix Context node feed a Prompt or Agent node. Shipped in GATE-02; hardened here. |
  | **VALIDATE** — check a fact or a rule before proceeding | **In scope, thin.** | Mode `ask` with a rule-shaped question returns `outcome` + `confidence` + citations; the builder wires `outcome` into the existing conditional router in `components/logic/`. GATE-08.4.a ships a documented starter flow, not a new component. |
  | **ROUTE** — send work down a branch based on the answer | **In scope, zero new code.** | The `outcome` handle plus AgentCore's existing `components/logic/` conditional router. GATE-08.4.b ships the recipe. |
  | **HITL** — put a human in front of the exception | **In scope, integration only.** | AgentCore already has `components/HumanInTheLoop/human_approval.py` and `api/human_in_loop.py` (verified, prefix `/v1/hitl`). GATE-08.4.c passes the Helix `citations` and `ledger_ref` into the approval payload so the human sees the rule and the evidence, not just the request. No new HITL machinery is built. |
  | **DECIDE** — evaluate a Decision Rule and return a verdict | **Out of scope for this window.** | A Decision Rule *evaluates*; that evaluator belongs to the Composer/Atlas concept model and does not exist yet. Building a DECIDE node against a `ask`-shaped endpoint would ship a decision surface with no rule engine behind it, which is worse than not shipping it. Deferred until the Decision Rule concept type is promotable. |
  | **OBSERVE** — see consumption in the operator's dashboards | **Partly in scope: one field.** | AgentCore has its own observability under `api/observability/` and `api/metrics_dashboard.py`. GATE-08.4.d propagates `ledger_id` into the AgentCore trace/span attributes so the two observability planes can be joined on one key. Building a shared dashboard is out of scope for this window and belongs to the Observability workstream. |

  - GATE-08.4.a — Starter flow `helix_validate_demo.json`: Helix Context (`ask`) → conditional router on `outcome` → two Chat Outputs.
  - GATE-08.4.b — Documented recipe in `docs/helix-node-recipes.md` covering ENRICH, VALIDATE and ROUTE with screenshots of the wiring.
  - GATE-08.4.c — Extend the HITL approval payload builder to accept `citations` (DataFrame) and `ledger_ref` (Message) and render them in the approval card.
  - GATE-08.4.d — Set `helix.ledger_id`, `helix.product_version` and `helix.outcome` as span attributes on the AgentCore trace for the node's execution.
- **GATE-08.5** — Tests
  - GATE-08.5.a — One test per row of the GATE-08.1 table, driving the Gateway to return that condition and asserting the node's status, message and handle values.
  - GATE-08.5.b — A test asserting no `helix_` table other than `helix_consumers` contains any AgentCore identifier: for every `helix_` table, assert no column value matches a known AgentCore flow id.

**Acceptance criteria**
- Each of the nine conditions in GATE-08.1 produces its specified node state, message and handle values.
- A grant revoked between build and run fails at run with `401 grant_revoked`, not with a cached success.
- Exporting and re-importing a flow into another org leaves the node unconfigured; it never binds to a foreign grant.
- Deleting an AgentCore flow leaves the `helix_consumers` row intact and visible in the registry.
- The DECIDE point is documented as out of scope with its reason in `docs/helix-node-recipes.md`; a reviewer can find the sentence.
- An AgentCore trace span for a Helix node execution carries `helix.ledger_id` matching the row in `helix_ledger_entries`.

**Smoke tests**
```bash
pytest agentcore/src/backend/tests/components/helix/test_error_paths.py -q
# PASS: 9 passed  (one per row of the GATE-08.1 table)

pytest helix/tests/boundary/test_no_agentcore_ids_in_helix.py -q
# PASS: 1 passed — the only match is helix_consumers.external_ref

# revoked between build and run
curl -s -X POST http://localhost/gateway/v1/grants/$G/revoke -H "Authorization: Bearer $WSADMIN" -d '{"reason":"t"}'
curl -s -X POST http://localhost:7860/api/v1/run/$FLOW -H "Authorization: Bearer $AC" -d '{"input_value":"x"}' \
  | grep -q "grant_revoked" && echo "RUNTIME REVOCATION OK"

# the trace join key
curl -s "http://localhost:7860/api/observability/traces/$RUN_ID" | grep -o "helix.ledger_id[^,]*"
# PASS: prints the same ledger id the node returned
```

**Done when** — every way this integration can fail has a designed message on the canvas that tells the
builder what happened and what to do about it, and the only trace of AgentCore inside Helix is still one
row in `helix_consumers`.

---

### GATE-09 · Spec-compliant MCP server at `/mcp` on the Gateway

| | |
|---|---|
| **Owner** | PRANJAL |
| **Sprint** | 3 · Mon 7 Sep – Tue 15 Sep 2026 |
| **Effort** | 2.0 engineer-days |
| **Depends on** | GATE-04 |
| **Blocks** | GATE-10, GATE-11 |
| **Screens** | backend only |
| **Tables** | writes `helix_ledger_entries` (one entry per tool call) |

MCP is the strategic bet: any agent framework speaks it, and mounting an endpoint auto-discovers tool
names and descriptions, so the tool description *is* the prompting and we write it. The server is
co-equal with REST, not a bolt-on, and it goes through the same Policy Enforcement Point — a tool call
that bypassed the PEP would be a second, ungoverned door.

**Subtasks**

- **GATE-09.1** — Transport and handshake
  - GATE-09.1.a — Mount at `POST /mcp` (streamable HTTP) with `GET /mcp` for the server-to-client stream, on the same 8101 process. Reuse the reservation made in GATE-01.1.a.
  - GATE-09.1.b — Implement `initialize`, `tools/list`, `tools/call`, and `ping`. Advertise only the `tools` capability — no `resources`, no `prompts`, no `sampling` in this window; a server that advertises a capability it does not enforce is worse than one that advertises less.
  - GATE-09.1.c — Pin the protocol version string to the version implemented by the chosen MCP SDK and echo it in the `MCP-Protocol-Version` response header. **The exact version string and the SDK choice are unknown — must be verified on day 1 against the installed SDK; see Open questions.** Reject a client requesting an unsupported version with the standard version-negotiation error rather than guessing.
- **GATE-09.2** — Authentication
  - GATE-09.2.a — Bearer token from GATE-03 on every request, including `initialize`. An unauthenticated `tools/list` returns `401` — the tool catalogue itself is scoped to the grant, because listing a tool the caller cannot use is an information leak about the producer's products.
  - GATE-09.2.b — Serve `GET /.well-known/oauth-protected-resource` describing the token endpoint, so clients that implement the MCP authorization flow can discover it. *(Exact metadata field names to be verified against the specification version pinned in GATE-09.1.c.)*
  - GATE-09.2.c — Per-consumer MCP credentials — never the product token. A legacy static share token is rejected on `/mcp` with `401 legacy_token_not_supported_on_mcp`; MCP is a new surface and does not inherit the deprecated tier.
- **GATE-09.3** — The tool set (read-only, plus two governed writes)

  | Tool | Scope required | Behaviour |
  |---|---|---|
  | `list_products` | `index:read` | Products this token holds a grant on, with version, lifecycle and certification. |
  | `index` | `index:read` | The product's table of contents — where the bundle's index surfaces as an operation, never a file. |
  | `search` | `search:read` | Semantic search over the granted version; returns concept paths and snippets, masked. |
  | `get_concept` | `concept:read` | One concept by path, at the granted version, masked. |
  | `traverse` | `concept:read` | **Follow the typed edges out from a concept** — the primitive that lets a self-navigating agent walk the graph rather than parse links out of markdown. Returns typed, directional edges with their family, honouring the granted version and masking. Without this tool an agent can browse but not walk, and the typed-edge layer is invisible to it. |
| `ask` | `answer:read` | Mode 1 room service: full server-side pipeline, returns the governed answer object. |
  | `query_data` | `data:query` | Governed SQL against the source with row filters injected; returns rows, masked. |
  | `rate_answer` | `feedback:write` | `{ledger_id, vote: up|down, reason?}` — a signal, never an edit. Written as a `feedback_event`. |
  | `request_access` | none (proposal only) | Files an access request into the internal exchange for a product the caller has **no** grant on. Creates a proposal; the owning Workspace Admin approves in Helix. It cannot grant anything. |

  - GATE-09.3.a — Every tool's `description` is written as prompting: it says when to call the tool, what it returns, and that answers are cited. This text is the integration for most consumers, so it is reviewed like copy, not like a docstring.
  - GATE-09.3.b — Tool input schemas are generated from the same Pydantic models the REST routes use, so the two surfaces cannot drift.
  - GATE-09.3.c — Tool schemas are **versioned with the product**: `tools/list` embeds the granted product version in each tool's description and in an `x-helix-product-version` annotation, so a client can tell that the tool changed when the product was promoted.
  - GATE-09.3.d — `request_access` is the only tool that writes, and it writes a proposal. A CI test asserts the MCP router imports no repository capable of writing `helix_concepts`, `helix_grants` or `helix_products` directly.
- **GATE-09.4** — Governance parity
  - GATE-09.4.a — Every `tools/call` goes through `pep.enforce()`. A test enumerates the tool list and asserts each one's handler is reached only via the PEP.
  - GATE-09.4.b — Every tool call writes a ledger entry with `surface='mcp'` and the tool name. The count of ledger entries with `surface='mcp'` equals the count of `tools/call` requests.
  - GATE-09.4.c — Quota and 429 semantics are identical to REST; the MCP error payload carries the retry hint in its `data` field because MCP has no HTTP headers at the tool layer.
- **GATE-09.5** — Robustness
  - GATE-09.5.a — Idempotency: `ask` accepts an optional idempotency key and returns the cached governed answer object (including the original `ledger_id`) on a repeat within 10 minutes.
  - GATE-09.5.b — Cancellation: a client disconnect cancels the in-flight retrieval and the model call rather than orphaning them.
  - GATE-09.5.c — A conformance test suite runs the official MCP inspector or an equivalent client against the server and asserts a clean handshake, a valid tool list, and a successful call.

**Acceptance criteria**
- An MCP client with a valid token completes `initialize`, receives eight tools from `tools/list`, and gets a governed answer object from `tools/call ask`.
- `tools/list` without a token returns `401`; with a token holding only `answer:read` it returns only the tools that scope permits plus `request_access`.
- A `tools/call ask` and an equivalent `POST /v2/consume/ask` return byte-identical answer objects apart from `ledger_id`.
- Each `tools/call` produces exactly one `helix_ledger_entries` row with `surface='mcp'`.
- `request_access` on a product with no grant creates a proposal and returns no product content.
- A legacy static token is rejected on `/mcp`.

**Smoke tests**
```bash
# 1 · handshake and tool list
npx @modelcontextprotocol/inspector --cli http://localhost/mcp \
  --header "Authorization: Bearer $TOKEN" --method tools/list | python -m json.tool | grep '"name"'
# PASS: eight tool names

# 2 · unauthenticated listing is refused
curl -s -o /dev/null -w "%{http_code}\n" -X POST http://localhost/mcp \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
# PASS: 401

# 3 · MCP and REST agree
diff <(curl -s -X POST http://localhost/mcp -H "Authorization: Bearer $TOKEN" \
        -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"ask","arguments":{"question":"Q"}}}' \
        | python -c "import sys,json;d=json.load(sys.stdin);d=json.loads(d['result']['content'][0]['text']);d.pop('ledger_id');print(json.dumps(d,sort_keys=True))") \
     <(curl -s -X POST http://localhost/v2/consume/ask -H "Authorization: Bearer $TOKEN" -d '{"question":"Q"}' \
        | python -c "import sys,json;d=json.load(sys.stdin);d.pop('ledger_id');print(json.dumps(d,sort_keys=True))")
# PASS: no output

# 4 · every tool call is ledgered
psql "$DATABASE_URL" -c "SELECT tool_name, count(*) FROM helix_ledger_entries
                         WHERE surface='mcp' AND created_at > now()-interval '5 min' GROUP BY 1;"
# PASS: counts match the calls just made

# 5 · the write boundary
pytest helix/services/gateway/tests/test_mcp_is_read_only.py -q
# PASS: 1 passed
```

**Done when** — any MCP-speaking agent framework can mount `https://<host>/mcp`, discover eight tools
whose descriptions tell it how to behave, and get cited, masked, ledgered answers under exactly the same
policy the REST surface enforces.

---

### GATE-10 · `helix install` — one command into Claude Code, Cursor, VS Code and Codex

| | |
|---|---|
| **Owner** | PRANJAL |
| **Sprint** | 3 · Mon 7 Sep – Tue 15 Sep 2026 |
| **Effort** | 1.5 engineer-days (0.9 for the two MUST clients, 0.6 for the remaining two in Sprint 4) |
| **Depends on** | GATE-09 |
| **Blocks** | nothing |
| **Screens** | one — the "Connect your IDE" panel on a product listing (counted in GATE-12) |
| **Tables** | none |

The last mile of developer experience is a solved pattern in the agent-tooling ecosystem, and we adopt
it rather than invent it. A developer building on a context product should consume it from inside their
editor — token-authenticated, masked and ledgered like any other consumer. The design rule that governs
every client below: **no plaintext secret is ever written to a config file.** The config carries the
gateway URL and the client id; the secret goes to the operating system's credential store.

**Subtasks**

- **GATE-10.1** — The CLI
  - GATE-10.1.a — `helix/cli/` — a Python package published to the org's internal index as `helix-cli`, entry point `helix`. Commands: `helix login`, `helix install <client>`, `helix token`, `helix mcp-proxy`, `helix status`, `helix uninstall <client>`.
  - GATE-10.1.b — `helix login --gateway <url> --client-id <id>` prompts for the secret once, verifies it by minting a token, and stores it via the `keyring` library — macOS Keychain, Windows Credential Manager, or Secret Service on Linux. It writes nothing sensitive to disk. If no keyring backend is available it refuses and says so rather than silently falling back to a file.
  - GATE-10.1.c — `helix token` prints a fresh one-hour access token to stdout, for clients that read a bearer from an environment variable.
  - GATE-10.1.d — `helix mcp-proxy` runs a local stdio-to-HTTP MCP bridge that mints and refreshes tokens itself, for clients whose MCP config supports a `command` transport but not header injection. This is the path that keeps secrets out of config files for clients that would otherwise demand one.
  - GATE-10.1.e — `helix status` prints: gateway reachable, token valid until, grants held (product, version, stage, TTL), quota remaining today. This is the first thing support asks for.
- **GATE-10.2** — Claude Code **(MUST)**
  - GATE-10.2.a — `helix install claude-code` shells out to `claude mcp add --transport http helix <gateway>/mcp --header "Authorization: Bearer $(helix token)"` for user scope, or writes a project-scoped `.mcp.json` in the current directory when `--project` is passed.
  - GATE-10.2.b — Project scope writes `.mcp.json` with a `helix` server entry using the `command` transport pointing at `helix mcp-proxy`, so the checked-in file contains no credential and is safe to commit.
  - GATE-10.2.c — Also install a usage skill describing when to call the Helix tools, so the coding agent knows the tool exists without the developer prompting it.
  - GATE-10.2.d — **The user-scope config file path must be verified against the installed CLI version on day 1.** A stale path is a blocking bug, not a documentation fix — see Open questions.
- **GATE-10.3** — Cursor **(MUST)**
  - GATE-10.3.a — `helix install cursor` writes a `helix` entry into the user-scope `mcp.json` under the Cursor configuration directory, or `.cursor/mcp.json` in the project when `--project` is passed.
  - GATE-10.3.b — Use the `command` transport pointing at `helix mcp-proxy` so no token lands in the file.
  - GATE-10.3.c — Verify the exact configuration directory against the installed Cursor version before shipping; see Open questions.
- **GATE-10.4** — VS Code *(Sprint 4)*
  - GATE-10.4.a — `helix install vscode` writes a workspace `.vscode/mcp.json` entry, and offers `--user` for the user-level MCP configuration.
  - GATE-10.4.b — Prefer the documented CLI affordance (`code --add-mcp '<json>'`) where the installed VS Code build supports it, falling back to a direct file write. Detect, do not assume.
- **GATE-10.5** — Codex *(Sprint 4)*
  - GATE-10.5.a — `helix install codex` adds an `[mcp_servers.helix]` block to the Codex `config.toml` under the user's Codex configuration directory, using the `command` transport to `helix mcp-proxy`.
  - GATE-10.5.b — TOML editing must be idempotent and must preserve unrelated blocks and comments — parse and re-emit, never append blindly.
- **GATE-10.6** — Shared installer behaviour
  - GATE-10.6.a — Every installer is idempotent: running it twice leaves one `helix` entry, not two.
  - GATE-10.6.b — Every installer backs up the target file to `<file>.helix-backup-<timestamp>` before its first write.
  - GATE-10.6.c — `helix uninstall <client>` removes only the `helix` entry and leaves every other server untouched.
  - GATE-10.6.d — Every installer prints, on success, the exact file it wrote and the exact entry it added. A tool that edits a developer's configuration silently will be uninstalled by that developer.
  - GATE-10.6.e — The installer refuses to run if `helix status` reports no grants: installing a door to a room you cannot enter produces a confusing first experience. It prints the request-access link instead.

**Acceptance criteria**
- For each supported client: after `helix install <client>`, the client lists the Helix tools, and a question asked in that client returns a cited answer that appears in `helix_ledger_entries` with `surface='mcp'`.
- No configuration file written by any installer contains the client secret; `grep -r "$CLIENT_SECRET"` across the user's home directory returns nothing.
- Running any installer twice produces exactly one `helix` entry.
- `helix uninstall` leaves every non-Helix server entry byte-identical.
- `helix status` prints gateway reachability, token expiry, grants and remaining quota.
- Installing with no grants prints the request-access link and exits non-zero without writing a file.

**Smoke tests**
```bash
# 1 · install and prove the round trip (repeat per client)
helix login --gateway http://localhost --client-id $CID
helix install claude-code --project
cat .mcp.json                 # PASS: one "helix" entry, command transport, no secret
grep -R "$CLIENT_SECRET" "$HOME" 2>/dev/null | head   # PASS: no output

# 2 · the client actually sees the tools
claude mcp list | grep -i helix                        # PASS: helix listed, connected

# 3 · idempotency and clean removal
cp .mcp.json /tmp/before.json
helix install claude-code --project && python -c "import json;d=json.load(open('.mcp.json'));print(list(d['mcpServers']))"
# PASS: 'helix' appears exactly once
helix uninstall claude-code --project
diff <(python -c "import json;d=json.load(open('/tmp/before.json'));d['mcpServers'].pop('helix',None);print(json.dumps(d,sort_keys=True))") \
     <(python -c "import json;d=json.load(open('.mcp.json'));print(json.dumps(d,sort_keys=True))")
# PASS: no output

# 4 · status
helix status
# PASS: prints gateway OK, token valid until <ts>, 2 grants, 987/1000 answers remaining today

# 5 · refusal when there is nothing to consume
helix install cursor            # with a consumer holding zero grants
# PASS: exit code 1 and a printed request-access URL; no file written
```

**Done when** — a developer with a client id runs two commands and their editor can ask a governed
question of a Context Product, with no secret written to any file they might commit.

---

### GATE-11 · REST v2 contract, Python and TypeScript SDKs, and framework recipes

| | |
|---|---|
| **Owner** | PRANJAL |
| **Sprint** | 3 · Mon 7 Sep – Tue 15 Sep 2026 *(SPRINT 4)* |
| **Effort** | 1.5 engineer-days |
| **Depends on** | GATE-04 |
| **Blocks** | nothing |
| **Screens** | backend + generated documentation |
| **Tables** | none |

Thin clients exist to make the governed path the lazy path. If wiring an SDK is harder than wiring a
raw HTTP call with a static token, developers will find the static token. Everything here is therefore
measured in lines-of-integration, not in features.

**Subtasks**

- **GATE-11.1** — REST v2 surface
  - GATE-11.1.a — Versioned routes under `/v2/consume/`: `ask`, `search`, `concept`, `index`, `query`, `answers/{ledger_id}/feedback`, `products`.
  - GATE-11.1.b — Idempotency keys on `ask` and `query` — a repeated key within 10 minutes returns the original governed answer object including its original `ledger_id`.
  - GATE-11.1.c — Server-sent-events streaming on `ask` when `Accept: text/event-stream`; the terminal event carries the full answer object so a streaming consumer still receives citations and `ledger_id`.
  - GATE-11.1.d — Cursor pagination on `search` and `products`.
  - GATE-11.1.e — Deprecation policy: every response carries `X-Helix-API-Version`; a route scheduled for removal carries `Deprecation` and `Sunset` headers for at least 90 days before it stops answering.
- **GATE-11.2** — Python SDK
  - GATE-11.2.a — `helix/sdk/python/` published as `helix-context`. `client = HelixClient(gateway=…, client_id=…, client_secret=…)`; `client.ask("…")` returns a typed `Answer` dataclass with `answer`, `citations: list[Citation]`, `confidence`, `policy_actions`, `lifecycle`, `ledger_id`.
  - GATE-11.2.b — Automatic token minting and refresh; exponential backoff honouring `Retry-After` on 429; a typed `GrantExpired`, `QuotaExceeded`, `ProductSunset` exception hierarchy so callers branch on type rather than parse strings.
  - GATE-11.2.c — A `lifecycle` warning is emitted through the standard `warnings` module when a deprecated product answers, so a consuming team's CI can be configured to fail on it.
- **GATE-11.3** — TypeScript SDK
  - GATE-11.3.a — `helix/sdk/typescript/` published as `@helix/context`, same shape, types generated from the OpenAPI document so the two SDKs cannot drift from the contract or from each other.
- **GATE-11.4** — Framework recipes
  - GATE-11.4.a — **LangGraph** — `helix/sdk/python/recipes/langgraph_tool.py`: a `StructuredTool` wrapping `client.ask`, plus a ten-line graph showing the invoice-approval pattern (invoice arrives → ask "can this grade approve this amount?" → route).
  - GATE-11.4.b — **AutoGen** — a function-tool registration snippet with the same tool description text used by the MCP server, so behaviour is identical across surfaces.
  - GATE-11.4.c — **CrewAI** — a `BaseTool` subclass, with the citation list surfaced into the crew's output so a CrewAI run is auditable.
  - GATE-11.4.d — Each recipe ships as a runnable example against the seeded demo org and is executed in CI. A recipe that has never been run is a liability.
- **GATE-11.5** — Answer feedback
  - GATE-11.5.a — `POST /v2/consume/answers/{ledger_id}/feedback` accepting `{vote: up|down, reason?}`, written as a `feedback_event` payload keyed to the `ledger_id` that already pins version, citations, persona and maskings. One field over existing state — no new capture.
  - GATE-11.5.b — The vote is a signal, never an edit: the feedback route holds no write permission on any concept or product table, asserted by a test.

**Acceptance criteria**
- A LangGraph agent integrates in under 15 lines and its answers carry citations.
- The Python and TypeScript SDKs are generated from, and validated against, the same OpenAPI document; a contract change that breaks either fails CI.
- A repeated `ask` with the same idempotency key returns the same `ledger_id`.
- A 429 is retried automatically with the server's `Retry-After`, and a `QuotaExceeded` is raised only after the retry budget is spent.
- A deprecated product raises a Python warning and sets `lifecycle.state` in both SDKs.
- All three framework recipes run green in CI against the seeded demo org.

**Smoke tests**
```bash
pip install -e helix/sdk/python && python - <<'PY'
from helix_context import HelixClient
c = HelixClient.from_env()
a = c.ask("Can Grade G6 approve Rs 9,00,000?")
print(a.answer[:60], len(a.citations), a.lifecycle.state, a.ledger_id)
PY
# PASS: an answer, >=1 citation, 'active', a ledger id

pytest helix/sdk/python/recipes/tests -q      # PASS: 3 passed (langgraph, autogen, crewai)
cd helix/sdk/typescript && npm test           # PASS: contract tests green
npx @redocly/cli lint helix/services/gateway/openapi/gateway-v1.yaml   # PASS: no errors
```

**Done when** — a team using LangGraph, AutoGen or CrewAI can add governed context to their agent by
copying one runnable file, and the answer they get back carries its citations and its ledger reference.

---

### GATE-12 · Internal Exchange and Consumer Registry — Group P, 11 screens

| | |
|---|---|
| **Owner** | PRANJAL |
| **Sprint** | 3 · Mon 7 Sep – Tue 15 Sep 2026 *(SPRINT 4)* |
| **Effort** | 2.5 engineer-days |
| **Depends on** | GATE-05, GATE-07 |
| **Blocks** | GATE-13 |
| **Screens** | 11 — Exchange browse, Listing detail, Version history, Request access, My requests, Owner request inbox, Consumer Registry list, Consumer detail, Migration tracker, Pack catalogue, Pack install result |
| **Tables** | creates `helix_listings`, `helix_listing_versions`, `helix_access_requests` |

The confusion to kill first: **the Marketplace is the shop and the Catalogue Hub is the shelf.** The
shop finds, distributes and monetises; the shelf approves, configures and operates. Nothing executes
from the shop and nothing is sold from the shelf. The acquisition pipeline is one-directional: browse a
listing → install or request → it lands as a **proposed** entry in its governing home → approval →
configured → runs.

At launch the Marketplace is exactly two things: **Context Packs** and the **internal context exchange
plus Consumer Registry**. Third-party connector, skill and MCP-server storefronts are a demand-gated
future play; those shelves stay empty at zero cost until an ecosystem materialises.

**Subtasks**

- **GATE-12.1** — Schema
  - GATE-12.1.a — `helix_listings`: `id`, `org_id`, `product_id`, `scope text CHECK IN ('internal','external')`, `title`, `summary`, `owner_user_id`, `status CHECK IN ('draft','proposed','published','withdrawn')`, `created_by`, `approved_by`, `CHECK (approved_by IS NULL OR approved_by <> created_by)`, `UNIQUE (org_id, id)`.
  - GATE-12.1.b — `helix_listing_versions`: `listing_id`, `product_version_id`, `state CHECK IN ('active','deprecated','sunset','archived')`, `promoted_at`, `promoted_by`, `eval_pass_rate numeric`, `certification_pct numeric`, `changelog_url`.
  - GATE-12.1.c — `helix_access_requests`: `id`, `org_id`, `listing_id`, `requesting_consumer_id`, `requested_by`, `requested_scopes text[]`, `justification text NOT NULL`, `stage`, `status CHECK IN ('open','approved','rejected','withdrawn')`, `decided_by`, `decided_at`, `decision_reason`, `origin CHECK IN ('ui','mcp_tool','sdk')`, `CHECK (decided_by IS NULL OR decided_by <> requested_by)`.
- **GATE-12.2** — Listing anatomy (the five sections every internal listing displays)

  | Section | Contents |
  |---|---|
  | **Live version** | The version currently serving Prod, its promotion date and approver, link to the changelog |
  | **Version history** | Prior versions with state — `active` / `deprecated (sunset date set)` / `sunset (grants expired, successor named)` / `archived` — each with its eval certificate |
  | **Provenance** | Created by, Product Owner, Reviewers and stewards, owning workspace and domain |
  | **Trust signals** | Certification %, golden-eval pass rate, freshness SLO and the *actual* achieved freshness, sensitivity profile |
  | **Consumption** | Consumer count, request-access action routing to the owner's approval, and the agent-bundle export offered alongside live grants |

  - GATE-12.2.a — Achieved freshness is shown beside the promised SLO, not instead of it. A listing that claims "live" and achieves six hours is a listing that will lose a customer; showing both makes the owner fix it.
  - GATE-12.2.b — Discoverability respects *discoverable-but-not-readable*: a listing may be visible to a workspace that holds no grant, and the detail page then shows the anatomy but no concept content.
- **GATE-12.3** — Request → grant
  - GATE-12.3.a — `RequestAccess` collects consumer, scopes, stage, justification (mandatory, free text) and desired TTL, then creates a `helix_access_requests` row and routes it to the owning workspace's admin.
  - GATE-12.3.b — Requests can arrive from inside a coding session via the `request_access` MCP tool (GATE-09.3) with `origin='mcp_tool'`. Same exchange, same owner approval, no side door. The owner's inbox shows the origin so an agent-filed request is visibly an agent-filed request.
  - GATE-12.3.c — Approval creates the grant through the GATE-04 grant API — the exchange never writes `helix_grants` directly, so masking, TTL and quota defaults are applied by one code path.
  - GATE-12.3.d — Rejection requires a reason and notifies the requester; the request remains in `My requests` with the reason, so nobody re-files the same request blind.
  - GATE-12.3.e — A cross-org request routes into the GATE-06 three-approval flow instead of the single-approval flow, and the UI says so before submission.
- **GATE-12.4** — The Consumer Registry
  - GATE-12.4.a — Built entirely from data the Gateway already holds — grants, tokens, ledger. No new capture. Columns: consumer name, kind, owning team, products and **versions** consumed, stage, 30-day usage, **last call timestamp**, grant TTL and status, one-click revoke.
  - GATE-12.4.b — `ConsumerDetail` shows the grant history, the 30-day usage sparkline, the refusal rate, the mask-hit rate, and every ledger entry filtered to that consumer.
  - GATE-12.4.c — **Migration tracker mode**: during a retirement the same page gains a per-consumer migration status — `not started` / `migrating` / `moved` / `dormant`. `dormant` is computed from `last_call_at`, and it is the whole point: a consumer that stopped calling six weeks ago must not be chased like one that is still on the old version. Thirty-day usage alone cannot make that distinction.
  - GATE-12.4.d — The registry is deliberately **not** an agent marketplace. It catalogues consumption. The platform never builds or hosts the agent; it serves the context. The one agent-adjacent thing offered is a certified reference-consumer template — the wiring, never the agent.
- **GATE-12.5** — Screens and states
  - GATE-12.5.a — `ExchangeBrowse` with search, domain and workspace filters, trust-signal sort, and an empty state that explains what a listing is.
  - GATE-12.5.b — `ListingDetail` implementing the five-section anatomy; `VersionHistory` as a lineage rail with each version's eval certificate.
  - GATE-12.5.c — `MyRequests` (requester view) and `OwnerRequestInbox` (approver view, with the maker-checker suppression of one's own requests).
  - GATE-12.5.d — `ConsumerRegistryList`, `ConsumerDetail`, `MigrationTracker`.
  - GATE-12.5.e — `PackCatalogue` and `PackInstallResult` (the install-as-proposals summary — accepted, edited, rejected counts), which GATE-13 fills with behaviour.
  - GATE-12.5.f — Persona gating: Consumer may browse and request; Creator may request and propose a listing; Reviewer may review a listing before publication; Workspace Admin approves requests to its own products; Domain Admin sees the domain; Super Admin sets the minimum installable certification tier and the install-approval routing.

**Acceptance criteria**
- A listing detail page shows all five anatomy sections, including achieved freshness beside the promised SLO.
- A Creator requests access, a Workspace Admin approves, and a grant appears — created through the grant API, verified by the presence of default masking and quota values.
- The requester cannot see their own request in the approval inbox.
- An `origin='mcp_tool'` request is visibly badged as agent-filed in the owner's inbox.
- The Consumer Registry lists every consumer with product **and version**, stage, 30-day usage and last-call timestamp; a consumer with no call in 45 days is badged `dormant` in migration-tracker mode.
- One-click revoke from the registry ends access within 5 seconds (the GATE-05 path, called from here).
- A discoverable-but-not-readable listing shows its anatomy and no concept content.

**Smoke tests**
```bash
npx playwright test e2e/exchange.spec.ts
# PASS: browse -> listing -> request -> approve -> grant visible; 6 persona gating cases

# the exchange never writes grants directly
pytest helix/tests/boundary/test_exchange_uses_grant_api.py -q
# PASS: 1 passed  (the exchange module imports no grants repository)

# dormant detection
psql "$DATABASE_URL" -c "UPDATE helix_consumer_usage_daily SET last_call_at = now() - interval '45 days'
                         WHERE consumer_id='$CID';"
curl -s -H "Authorization: Bearer $WSADMIN" "http://localhost/gateway/v1/registry?mode=migration" \
  | python -c "import sys,json;print([c['migration_status'] for c in json.load(sys.stdin) if c['id']=='$CID'])"
# PASS: ['dormant']
```

**Done when** — a team can find another team's context product on a shelf, see who owns it and how well
it scores, ask for access with a reason, and be granted it by the owner in one click; and when
leadership asks who is using HR's context and on what version, the answer is a page rather than an
investigation.

---

### GATE-13 · Context Pack format, signing, install-as-proposals, and the agent-bundle export

| | |
|---|---|
| **Owner** | PRANJAL |
| **Sprint** | 3 · Mon 7 Sep – Tue 15 Sep 2026 *(SPRINT 4)* |
| **Effort** | 2.0 engineer-days |
| **Depends on** | GATE-12; the proposal machinery from the Composer/Atlas workstream |
| **Blocks** | nothing |
| **Screens** | 2 of GATE-12's 11 (Pack catalogue, Pack install result) |
| **Tables** | creates `helix_packs`, `helix_pack_installs` |

A pack is an installable bundle of governed meaning — *shape without data*. Install is **scaffold, not
overwrite**: a pack lands in a Lake as proposed concepts, the mapper binds template slots to the
customer's actual schema, and stewards accept per item. A pack never silently asserts truth; it
accelerates the path to *the customer's* truth. This is the flagship listing and the structural PwC
advantage — decades of codified industry knowledge become sellable content that competitors cannot
copy by writing code.

**Subtasks**

- **GATE-13.1** — The pack format
  - GATE-13.1.a — A pack is a zip with a fixed layout:
    ```
    pack.zip
      manifest.yaml        # name, semver, publisher identity, compatibility matrix, signature ref
      content/
        types.yaml         # type registry extensions, e.g. Regulation, Control, Claim, Policy-Term
        glossary.yaml      # canonical definitions with descriptions
        entities.yaml
        metrics.yaml       # formulas with slots: "Attrition % = f(<employee_table>)"
        rules.yaml         # business rules and anti-patterns
        taxonomies.yaml    # expected policy families + extraction hints
        mapping_hints.yaml # common source schemas (SAP HCM, Workday, Oracle) -> concepts
      evals/
        golden_suite.yaml  # the pack's own acceptance tests
      SIGNATURE            # detached signature over a canonical digest of manifest + content + evals
    ```
  - GATE-13.1.b — `helix_packs`: `id`, `name`, `version semver`, `publisher_org_id`, `certification_tier CHECK IN ('community','verified','certified','pwc_authored')`, `signature`, `digest`, `manifest jsonb`.
  - GATE-13.1.c — `helix_pack_installs`: `id`, `org_id`, `pack_id`, `lake_id`, `installed_by`, `installed_at`, `proposals_created int`, `proposals_accepted int`, `proposals_rejected int`, `slots_bound int`, `slots_unbound int`, `eval_pass_rate numeric`.
  - GATE-13.1.d — The same format is used internally for promotion artefacts, so the marketplace format and the release format are one format rather than two that drift.
- **GATE-13.2** — Signing and verification
  - GATE-13.2.a — Canonical digest over `manifest.yaml` + every file under `content/` and `evals/`, in sorted path order, so a re-zip does not change the digest.
  - GATE-13.2.b — Verify the signature and the publisher identity on import; refuse an unsigned pack unless the org has explicitly lowered its minimum installable tier.
  - GATE-13.2.c — Tenant admins set the minimum installable certification tier; the default is `certified` and above. An install below the tier is refused with the tier named.
- **GATE-13.3** — Install as proposals, never as direct writes
  - GATE-13.3.a — Every item in `content/` becomes a row in the proposal table owned by the Composer/Atlas workstream, with `status='proposed'` and `source='pack:<name>@<version>'`. *(Exact proposal table name unknown — must be verified against WS Autopilot/Composer; see Open questions.)*
  - GATE-13.3.b — The installer module holds no write capability on the concept tables. A CI test asserts it imports no repository that can write concepts directly — the same shape of rule as the cross-org single-door test, and for the same reason.
  - GATE-13.3.c — Slot binding: the mapper reads the lake's discovered schema and binds `<employee_table>` to the customer's actual table, flagging every slot it could not match rather than guessing. Unbound slots are surfaced as their own review queue.
  - GATE-13.3.d — After acceptance, the pack's golden suite runs and its pass rate is written to `helix_pack_installs.eval_pass_rate`. Packs prove themselves on install.
  - GATE-13.3.e — `PackInstallResult` reports: proposals created, accepted, edited, rejected; slots bound and unbound; eval pass rate; and a deep link into the review queue.
- **GATE-13.4** — The agent-bundle (SKILL.md) export
  - GATE-13.4.a — A product exports as an Agent Skills bundle: `skill_index.md` (the registry), one `SKILL.md` per capability sourced verbatim from governed concepts and citing its concept path and product version, per-entity semantic-model YAML, and a persona scaffold.
  - GATE-13.4.b — Three rules keep it honest: the bundle is a version-stamped snapshot with the product version in every file; every skill links back to its live concept URL; and bundles regenerate on release via the changelog webhook.
  - GATE-13.4.c — The consumption playbook — the product's ordered *how to walk this context* section — becomes `skill_index.md`'s canonical order over the exported Skills.
  - GATE-13.4.d — Export rides the same approval gate as the raw zip. The bundle carries the files but none of the machinery: retrieval, masking, governed SQL, citations and revocation all die at the platform boundary. The export screen says this in plain words, because a consumer who does not understand it will treat a snapshot as a service.
- **GATE-13.5** — Divergence-safe updates *(deferred beyond this window, specified so the format supports it)*
  - GATE-13.5.a — The digest and per-item provenance recorded at install are what make a later three-way merge possible. Record them now even though the merge ships later; retrofitting provenance onto already-installed packs is not possible.

**Acceptance criteria**
- A signed pack installs into a lake producing N proposals and zero direct concept writes.
- An unsigned pack is refused when the org's minimum tier is `certified`.
- Re-zipping an unchanged pack produces the same digest.
- Unbound slots appear in their own queue with the slot name and the reason.
- The pack's golden suite runs after acceptance and its pass rate is stored and displayed.
- An exported agent bundle carries the product version in every file and a live concept URL in every `SKILL.md`.
- `pytest helix/tests/boundary/test_pack_install_is_proposals_only.py` passes.

**Smoke tests**
```bash
helix pack verify fixtures/hr-workforce-2.0.zip     # PASS: signature valid, tier certified, digest <hash>
helix pack install fixtures/hr-workforce-2.0.zip --lake $LAKE_ID
psql "$DATABASE_URL" -c "SELECT proposals_created, slots_bound, slots_unbound FROM helix_pack_installs
                         ORDER BY installed_at DESC LIMIT 1;"
# PASS: 61 proposals created, 9 slots bound, 3 unbound

psql "$DATABASE_URL" -c "SELECT count(*) FROM helix_concepts WHERE source LIKE 'pack:%' AND status <> 'proposed';"
# PASS: 0 — nothing was written directly

zip -r /tmp/rezip.zip . && helix pack digest /tmp/rezip.zip   # PASS: identical digest
pytest helix/tests/boundary/test_pack_install_is_proposals_only.py -q   # PASS: 1 passed
```

**Done when** — a client can install a PwC-authored HR pack into a lake, review its proposals item by
item, watch its own golden suite pass, and know that every accepted concept is theirs rather than a
vendor's static template.

---

### GATE-14 · The Context Playground as a lens — Group K, 4 screens

| | |
|---|---|
| **Owner** | PRANJAL |
| **Sprint** | 3 · Mon 7 Sep – Tue 15 Sep 2026 *(SPRINT 4)* |
| **Effort** | 1.5 engineer-days |
| **Depends on** | GATE-04 |
| **Blocks** | nothing |
| **Screens** | 4 — Playground tab on a lake, Playground tab on a product, Reproduce-from-ledger, Two-consumer comparison |
| **Tables** | creates `helix_playground_runs` |

The Playground is a **lens, not a place**. It has no top-level navigation entry, because a testing
surface that lives somewhere separate becomes a place where governance does not apply. It is a tab on a
lake, a tab on a product, and a deep link from a ledger entry. And it acts **as a chosen consumer, not
as you** — there is no "run as me" option anywhere in it. A person testing with their own privileges
learns nothing about what their consumer will actually see, which is precisely the question the
Playground exists to answer.

**Subtasks**

- **GATE-14.1** — The lens component
  - GATE-14.1.a — `helix/frontend/src/features/playground/PlaygroundLens.tsx` taking props `{ lakeId?, productId?, versionId?, consumerId?, question?, ledgerId? }` and rendering: a mandatory consumer picker, a stage and version picker, a question box, and a result pane.
  - GATE-14.1.b — The consumer picker lists only consumers holding a live grant on the selected product, plus the special `playground` consumer kind for lakes with no product yet. It has no "myself" entry, and the component throws in development if rendered without a consumer.
  - GATE-14.1.c — A persistent banner above the result reads "answering as **invoice-workflow-agent** · salaries banded · PII redacted · Prod v1.3". The masking summary is rendered from the same compiled policy the PEP used, not from a separate description that could drift.
- **GATE-14.2** — The three hosts
  - GATE-14.2.a — Lake detail tab: `helix/frontend/src/pages/Lakes/LakeDetail/tabs/PlaygroundTab.tsx`.
  - GATE-14.2.b — Product detail tab: `helix/frontend/src/pages/Catalogue/ProductDetail/tabs/PlaygroundTab.tsx`.
  - GATE-14.2.c — Ledger entry action: a **Reproduce** button on `/ledger/{ledger_id}` opens the lens preloaded with the exact consumer, product version, stage, masking policy and question from that entry. This is how a reported wrong answer gets investigated — the reporter's exact conditions, replayed, without asking them to describe what they did.
- **GATE-14.3** — Governance parity
  - GATE-14.3.a — Playground requests go through the same `/v2/consume/ask` route and the same PEP. There is no internal bypass, and a test asserts the playground client constructs no request the SDK could not construct.
  - GATE-14.3.b — Every run is ledgered with `surface='playground'`, `actor=<human user id>`, `acting_as=<consumer id>`. Both identities are recorded because "who ran it" and "as whom" are different questions and an auditor will ask both.
  - GATE-14.3.c — Playground runs consume the consumer's quota. If they did not, the Playground would be a quota bypass, and quota bypasses are how load tests become incidents.
  - GATE-14.3.d — `helix_playground_runs`: `id`, `org_id`, `ledger_id`, `actor_user_id`, `consumer_id`, `product_version_id`, `question`, `outcome`, `self_authored boolean`, `created_at`.
  - GATE-14.3.e — `self_authored` is set true when the acting human authored the product version being tested. The evaluation-evidence attachment API rejects a self-authored run — nobody grades their own release.
- **GATE-14.4** — Two-consumer comparison
  - GATE-14.4.a — A side-by-side view running one question as two different consumers, showing both answers, both `policy_actions` lists and a diff of the citations. This is the fastest way to demonstrate "one lake, two lawful views" to a sceptical client, and the fastest way for an admin to verify a masking policy actually masks.
  - GATE-14.4.b — Both runs are ledgered separately; the comparison view is a rendering, not a special execution mode.
- **GATE-14.5** — States
  - GATE-14.5.a — Empty (no consumer chosen — the primary state, with an explanation of why there is no "as me"), loading with the hop-by-hop progress from the GATE-04 pipeline stages, refusal (`no_grounded_answer` with what *was* consulted), clarification (candidates as clickable chips), quota exceeded, Helix degraded.

**Acceptance criteria**
- The Playground has no top-level navigation entry; it is reachable only from a lake tab, a product tab, or a ledger entry.
- The lens cannot be used without choosing a consumer; no code path runs a query with the human's own privileges.
- A run from the Playground produces a ledger entry with both `actor` and `acting_as` populated and `surface='playground'`.
- Reproduce-from-ledger preloads consumer, version, stage and question, and reproduces the original outcome for an unchanged version.
- Playground runs decrement the consumer's daily quota.
- A run whose actor authored the version is stored `self_authored=true` and is rejected by the evaluation-evidence attachment API with `409 self_authored_evidence`.
- Two-consumer comparison shows different `policy_actions` for a masked and an unmasked grant.

**Smoke tests**
```bash
npx playwright test e2e/playground-lens.spec.ts
# PASS: 4 route tests, 1 no-consumer-guard test, 1 reproduce test, 1 comparison test

psql "$DATABASE_URL" -c "SELECT surface, actor_user_id IS NOT NULL AS has_actor, acting_as IS NOT NULL AS has_consumer
                         FROM helix_ledger_entries WHERE surface='playground' ORDER BY created_at DESC LIMIT 1;"
# PASS: playground | t | t

pytest helix/tests/test_self_authored_evidence.py -q
# PASS: 1 passed
```

**Done when** — an admin investigating a reported wrong answer can open the ledger entry, click
Reproduce, and see exactly what that consumer saw, under that consumer's masking, at that version.

---

### GATE-15 · The Copilot on 8104 as the reference consumer

| | |
|---|---|
| **Owner** | PRANJAL |
| **Sprint** | 3 · Mon 7 Sep – Tue 15 Sep 2026 *(SPRINT 4)* |
| **Effort** | 1.0 engineer-days |
| **Depends on** | GATE-03, GATE-04 |
| **Blocks** | nothing |
| **Screens** | none new (the Copilot's own screens belong to the Frontend workstream) |
| **Tables** | one seeded `helix_consumers` row |

The Copilot moves to a registered client and becomes the reference consumer and the proof the developer
experience is good. It runs on its own port, 8104, as a **separate origin** — which is the point. If the
Copilot could reach Helix by sharing a session cookie with the Helix frontend on 3200, it would be
consuming through a door no external agent has, and every claim about the consumption path being
uniform would be false.

**Subtasks**

- **GATE-15.1** — Registration and grant
  - GATE-15.1.a — Seed `helix-copilot` as a `helix_consumers` row with `kind='copilot'`, owned by the platform workspace, approved by a named Super Admin in the seed so the maker-checker constraint is satisfied by real data rather than a bypass.
  - GATE-15.1.b — Grant it `answer:read, search:read, concept:read, index:read, feedback:write` on the demo products, with a masking policy — the Copilot is not privileged.
- **GATE-15.2** — Separate origin, no shared session
  - GATE-15.2.a — The Copilot service runs on 8104 behind nginx at a distinct path; its browser origin differs from the Helix frontend on 3200.
  - GATE-15.2.b — The Copilot authenticates to the Gateway with a bearer token minted from its own client credentials, server-side. **No cookie from the Helix session is ever forwarded to 8101.** A test asserts the outbound request to the Gateway carries `Authorization` and no `Cookie` header.
  - GATE-15.2.c — The Gateway's CORS policy does not include the Copilot origin for credentialed requests; the Copilot's calls are server-to-server, and if a browser-side call is ever added it must obtain its own token like anyone else.
- **GATE-15.3** — On-behalf-of
  - GATE-15.3.a — The Copilot's token carries a verified end-user claim so the ledger records both the agent and the human, closing the honesty gap between "consumer" and "persona".
  - GATE-15.3.b — Row filters referencing `$user.*` resolve from that claim; absent the claim, a `$user.*` filter is a hard `403` rather than an unfiltered query.
- **GATE-15.4** — Mode 2 reference implementation
  - GATE-15.4.a — The Copilot uses the primitives — `index`, `search`, `get_concept` — and synthesises with its own prompt, because it is the worked example of Mode 2 and the thing power users will copy. It is roughly eighty lines and that number is a design constraint, not an accident.
  - GATE-15.4.b — Publish the Copilot's retrieval loop as the reference sample in the SDK documentation.
- **GATE-15.5** — It is not special
  - GATE-15.5.a — The Copilot is subject to quota and gets 429'd like anyone; a test drives it past its daily cap and asserts the user-facing message names the reset time.
  - GATE-15.5.b — Revoking the Copilot's grant breaks the Copilot within five seconds. A test asserts exactly this, because the day the Copilot has a back door is the day the governance story stops being true.
  - GATE-15.5.c — The Copilot appears in the Consumer Registry alongside every other consumer, with its own usage, last-call timestamp and revoke button.

**Acceptance criteria**
- The Copilot answers only through `/v2/consume/*` with a bearer token; no request from 8104 to 8101 carries a cookie.
- The Copilot's ledger entries carry both `consumer_id = helix-copilot` and the on-behalf-of user id.
- Driving the Copilot past its daily cap produces a user-visible message naming the reset time.
- Revoking the Copilot's grant breaks it within 5 seconds.
- The Copilot appears in the Consumer Registry with a working revoke button.
- The Copilot's masking policy is non-empty — it sees a masked view, not a privileged one.

**Smoke tests**
```bash
pytest helix/services/copilot/tests/test_no_cookie_to_gateway.py -q
# PASS: 1 passed

psql "$DATABASE_URL" -c "SELECT consumer_id, on_behalf_of_user_id FROM helix_ledger_entries
                         WHERE surface='copilot' ORDER BY created_at DESC LIMIT 1;"
# PASS: both columns populated

curl -s -X POST http://localhost/gateway/v1/grants/$COPILOT_GRANT/revoke \
  -H "Authorization: Bearer $SUPERADMIN" -d '{"reason":"smoke"}'
sleep 5 && curl -s http://localhost:8104/api/chat -d '{"message":"hi"}' | grep -qi "access" && echo "COPILOT BROKEN AS EXPECTED"
```

**Done when** — the Copilot is indistinguishable from any other consumer in the Consumer Registry, and
revoking its grant stops it working just as fast as it would stop a stranger's agent.

---

### GATE-16 · New Consumer Surfaces — Group R, 7 screens

| | |
|---|---|
| **Owner** | PRANJAL |
| **Sprint** | 3 · Mon 7 Sep – Tue 15 Sep 2026 *(SPRINT 4)* |
| **Effort** | 1.5 engineer-days |
| **Depends on** | GATE-04 |
| **Blocks** | nothing |
| **Screens** | 7 — Answer card, Citation drill-down, Deprecation banner, Quota & retry surface, Feedback widget, Clarification prompt, Coverage note |
| **Tables** | none |

These are the seven components every consuming surface renders — the Copilot, the Playground, the
listing preview, and any first-party UI a client builds on the SDK. They are built once, in a shared
package, because seven copies of a citation renderer is how a product ends up with six of them wrong.

**Subtasks**

- **GATE-16.1** — `AnswerCard` — the answer, the confidence, the product and version served, and the
  `policy_actions` summary rendered as plain English ("salary figures shown as bands", "results limited
  to your region"), never as raw JSON. A consumer who is not told what was done to their answer will
  assume nothing was.
- **GATE-16.2** — `CitationList` and `CitationDrillDown` — each citation shows concept path and version;
  clicking opens the concept at that exact version, not at head. A citation that resolves to a changed
  concept is not a citation.
- **GATE-16.3** — `DeprecationBanner` — renders `lifecycle` when `state != 'active'`: the sunset date,
  the days remaining, the successor, and a one-click switch action where the caller supports it. Post
  sunset, the same component renders the 410 state with the successor pointer. A retirement announced
  only by email is not a retirement; the answer itself must say it is on a clock, because the consumer
  reading it is a machine and email is not its inbox.
- **GATE-16.4** — `QuotaSurface` — remaining answers today, the reset time in the org's timezone, and on
  a 429 the honest retry hint. Never an unexplained failure.
- **GATE-16.5** — `FeedbackWidget` — thumbs up and down keyed to the `ledger_id`, with an optional
  reason on a down-vote. The vote is a signal, never an edit: down-votes cluster into evaluation-case
  candidates. The widget makes no promise that the answer will change.
- **GATE-16.6** — `ClarificationPrompt` — renders the `clarification_needed` outcome as selectable
  candidate chips ("did you mean *Annual Bonus* or *Joining Bonus*?"), re-asking with the chosen concept.
  A wrong answer costs trust; a good question earns it.
- **GATE-16.7** — `CoverageNote` — renders the `coverage` block: the lake and version answered from and,
  where discoverability rules permit, a note that related context exists in a product the consumer holds
  no grant for, with a request-access link. Every disclosure respects the discoverable-but-not-readable
  default; the note names the product, never its content.
- **GATE-16.8** — Shared package and tokens
  - GATE-16.8.a — Ship as `helix/frontend/src/features/consume/` exported through the shared design-token package, so the Copilot on 8104 and the Helix app on 3200 render identically.
  - GATE-16.8.b — Tokens in **px**, not rem — AgentCore sets `html { font-size: 14.5px }` and a rem-based component embedded in an AgentCore surface would silently shrink.
  - GATE-16.8.c — Every component has a Storybook entry covering its loading, empty, error and degraded states, because these are the states nobody builds and everybody sees.

**Acceptance criteria**
- All seven components render from a single governed answer object with no additional API calls except the citation drill-down.
- `policy_actions` render as sentences; no raw JSON appears in any consumer surface.
- A citation opens the concept at the cited version.
- A deprecated product renders the banner with days remaining and the successor.
- A 429 renders the reset time rather than a generic error.
- A down-vote writes a `feedback_event` keyed to the `ledger_id` and changes no concept.
- The coverage note names a product the consumer cannot read, without revealing any of its content.
- Rendered control sizes match the token spec within 1 px at default zoom in both the Helix app and an AgentCore-hosted context.

**Smoke tests**
```bash
cd helix/frontend && npm run storybook:test
# PASS: 7 components x 4 states = 28 stories green

npx playwright test e2e/consumer-surfaces.spec.ts
# PASS: answer, citation drill-down, deprecation, 429, feedback, clarification, coverage

curl -s -X POST http://localhost/v2/consume/answers/$LEDGER/feedback \
  -H "Authorization: Bearer $TOKEN" -d '{"vote":"down","reason":"stale policy"}'
psql "$DATABASE_URL" -c "SELECT payload->>'vote' FROM helix_ledger_entries WHERE entry_type='feedback_event'
                         ORDER BY created_at DESC LIMIT 1;"
# PASS: down
```

**Done when** — every surface that shows a Helix answer shows it the same way, and a consumer can always
see what was done to their answer, where it came from, and whether the product is on a clock.

---

### GATE-17 · Cross-product integration tests, CI boundary rules, and the demo script

| | |
|---|---|
| **Owner** | ADITYA + PRANJAL |
| **Sprint** | 3 · Mon 7 Sep – Tue 15 Sep 2026 |
| **Effort** | 1.5 engineer-days (1.0 in the MUST subset) |
| **Depends on** | all GATE tasks |
| **Blocks** | nothing |
| **Screens** | none |
| **Tables** | none |

The client named the integration as a requirement of this plan. This task is what proves it holds after
the demo — the tests that fail loudly the day someone couples the two products by accident.

**Subtasks**

- **GATE-17.1** — The four CI boundary rules
  - GATE-17.1.a — **No foreign keys across the product boundary.** Query `information_schema` for every FK whose referencing table starts with `helix_` and whose referenced table does not, and vice versa. Expected result: zero rows. AgentCore's 69 unprefixed tables and Helix's tables must never be joined by a constraint.
  - GATE-17.1.b — **One row per consuming agent.** For every `helix_` table other than `helix_consumers`, assert no column contains a value matching a known AgentCore flow id from the fixture. The only permitted match is `helix_consumers.external_ref`.
  - GATE-17.1.c — **One door for cross-org** (the GATE-06.6 AST rule, run here as part of the suite).
  - GATE-17.1.d — **One door for consumption.** Assert every route on the Gateway that can reach the Helix core client passes through `pep.enforce()`. Implemented by importing the FastAPI app, walking `app.routes`, and asserting the dependency chain of each consumption route contains the PEP dependency.
- **GATE-17.2** — The end-to-end integration suite
  - GATE-17.2.a — `helix/tests/integration/test_agentcore_consumes_helix.py`: register a consumer → approve → grant → build a flow with the Helix node → run it → assert the answer, the citations, and exactly one ledger row.
  - GATE-17.2.b — `test_mcp_client_consumes_helix.py`: mint a token → MCP handshake → `tools/call ask` → assert parity with REST and exactly one ledger row.
  - GATE-17.2.c — `test_cross_org_answer.py`: three approvals → answer → two ledger rows sharing one `grant_id`.
  - GATE-17.2.d — `test_revocation_kills_everything.py`: one revoke, then assert the canvas node, the MCP client, the SDK and the Copilot all fail within 5 seconds. Four surfaces, one revoke, one test.
  - GATE-17.2.e — `test_latency_budget.py`: assert each hop of the GATE-04 pipeline stays inside its stated budget, with the totals reported in the CI log so a regression is visible before it is felt.
- **GATE-17.3** — AgentCore regression guard
  - GATE-17.3.a — A CI job that runs the Helix migrations and then boots AgentCore, asserting it starts. `services/database/service.py:284`, `:301` and `:360` run `command.check()`, and a mismatch raises `RuntimeError` and halts startup — so this job is the difference between finding out in CI and finding out in Motherson's production.
  - GATE-17.3.b — A test asserting AgentCore's `env.py` gained an `include_object` filter (it currently has none, verified) and that the filter excludes both `helix_` and `platform_` names.
  - GATE-17.3.c — A test asserting `services/database/utils.py:53` (`DROP TABLE alembic_version` on two error strings) can never fire against `alembic_version_helix` — the Helix head must not be reachable by that code path.
- **GATE-17.4** — The demo script
  - GATE-17.4.a — A scripted 8-minute walk-through for 4 September: register `invoice-workflow-agent`, approve as Workspace Admin, grant with `manager-banded` masking, open the AgentCore canvas, drag *Helix Context*, pick *Workforce Q&A*, run, show the banded answer with citations, open the ledger entry, click Reproduce in the Playground, then revoke the grant and re-run to show it fail. The revoke at the end is the most persuasive thirty seconds in the demo.
  - GATE-17.4.b — A seeded, resettable demo environment: one command tears down and re-seeds consumers, grants, masking policies and the demo flow, so the demo can be run twice in a row.

**Acceptance criteria**
- All four CI boundary rules pass, and each fails when deliberately violated in a scratch branch.
- The five integration tests pass end to end against a freshly seeded environment.
- The AgentCore-boots-after-Helix-migration job passes.
- The demo script runs start to finish in under 8 minutes, twice in a row, after a single reset command.

**Smoke tests**
```bash
pytest helix/tests/ci -q && pytest helix/tests/integration -q
# PASS: 4 boundary rules, 5 integration tests

psql "$DATABASE_URL" -t -c "
  SELECT count(*) FROM information_schema.table_constraints tc
  JOIN information_schema.constraint_column_usage ccu ON tc.constraint_name = ccu.constraint_name
  WHERE tc.constraint_type='FOREIGN KEY'
    AND ( (tc.table_name LIKE 'helix\_%') <> (ccu.table_name LIKE 'helix\_%') );"
# PASS: 0

bash scripts/demo/reset.sh && bash scripts/demo/run.sh --dry-run
# PASS: every step green, total elapsed under 8 minutes
```

**Done when** — a reviewer can run one command and see that the two products are integrated where they
should be and separable everywhere else, and the demo can be run twice in a row without a developer in
the room.

---

## Exported mode — the offline Context Bundle and its MCP server

> **Terminology, to avoid a collision.** Doc 07 already uses *Mode 1* and *Mode 2* for something else — Mode 1 is `ask` (the platform reasons for you) and Mode 2 is the raw primitives (you reason yourself). Both of those are **connected**. This section is about a different axis entirely: connected versus exported. The three access paths are set out in full at the end of this section.


Everything above this section is **connected mode**: a live, governed answer served from 8101, where every call is authenticated, masked, attested, refusable and recorded. That is the product.

**Exported mode is a second delivery shape we have not previously specified**, and it exists because three real situations need it. It became buildable at low cost because Google shipped OKF v0.2 with a trust layer, and because a working MIT-licensed OKF MCP server already exists to fork.

### The two delivery shapes, and the line between them

| | **Connected** | **Exported** |
|---|---|---|
| Where it runs | Helix Gateway, port 8101 | The customer's own machine or network |
| Transport | HTTP + MCP + REST | **stdio MCP** — the file *is* the service |
| Authorisation | Per call: token, grant, masking, row filters, quotas | **At export time, once** |
| Live data | Governed SQL to the source, in place | **None. Meaning only** |
| Attestation | Per call, refuses on failure | **Unavailable — no executor, no receipt** |
| Revocation | Instant, per consumer | **Impossible — you cannot recall a file** |
| Ledger | Every answer recorded | **Nothing recorded** |
| Governance lives | In the runtime | **In the export decision and the expiry** |

> **The one sentence that must appear on the export screen:** *an exported bundle carries the meaning and the trust **metadata**, but not the trust **enforcement**.*

A reader can see that a concept was human-reviewed on 1 July and goes stale on 31 December. Nothing stops them opening it on 1 January. That is the trade, and it is acceptable **only** because the bundle self-describes its own decay — which is exactly what OKF v0.2's `verified`, `status` and `stale_after` were designed for.

### Why build it

**1 · Air-gapped and BYO-cloud customers.** A buyer who cannot reach our Gateway can still receive governed meaning. This is the only delivery shape that works for them.

**2 · IDE-native development, without a network round-trip.** A developer with an exported bundle in their repository gets the concepts alongside their code, diffable in git, navigable by their coding agent with no credentials and no latency. This is OKF's original progressive-disclosure model, used as intended.

**3 · It de-risks the 4 September demo — and this is the scheduling argument.**

GATE-09 and GATE-10 build the hosted MCP endpoint and the four IDE installs. Both sit in **Sprint 3, after the demo.** So as the plan stands, the demo cannot show a developer asking the business a question from inside their IDE — the most vivid proof that this is agent-native infrastructure rather than another web app.

**Exported mode can show it on 4 September for roughly three engineer-days**, because it needs no Gateway, no OAuth, no PEP and no ledger. Export a lake, run the local server, install into Claude Code, ask a question. The same export machinery is needed later anyway for GATE-13's pack format.

That is why GATE-18 and GATE-19 are marked **Sprint 2 / DEMO** rather than deferred with the rest of the optional scope. Doing them early costs nothing extra and buys the demo its strongest moment.

### On forking `okf-mcp`

An existing implementation was assessed rather than assumed. `@mfdaves/okf-mcp` v0.3.3 — **MIT licensed, one runtime dependency (`js-yaml`), 86 KB of tests including a dedicated hardening suite.** Clean provenance, unlike some other code in this programme.

**Take:** the JSON-RPC stdio implementation, protocol-version negotiation, envelope validation before dispatch, the tool-catalog shape grouped by intent, the MCP annotations (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`), and the hardening tests.

**Take one rule verbatim, because it is the bug most MCP servers ship with:** *"Tool discovery and direct invocation use the same capability checks, so a hidden tool also fails when called by name."*

**Replace:** it is OKF v0.1 — grepped and confirmed to contain zero occurrences of `stale_after`, `verified`, `attester`, `executor` or `Attested`. It also carries typed `relations` in frontmatter, which is its own non-standard extension, not part of v0.2.

**Strip entirely:** the authoring and write path. A customer bundle is read-only, full stop. `src/authoring.js`, `src/store.js` and the HTTP authoring API do not travel.

---

### GATE-18 · OKF v0.2 Context Bundle export — what travels, what never does

| | |
|---|---|
| **Owner** | PRANJAL |
| **Sprint** | **2 · 24 Aug – 4 Sep** *(pulled forward to serve the demo)* |
| **Effort** | 1.5 engineer-days |
| **Depends on** | GRAPH-05 (OKF writer), GRAPH-06 (trust families) |
| **Blocks** | GATE-19, GATE-20 |
| **Screens** | 1 — the export dialogue, in Operations |
| **Tables** | creates `helix_bundle_exports` |

Turn a published Context Product into a signed, self-describing, expiring OKF v0.2 bundle. **The hard part is not writing the files — it is deciding, defensibly, what may never leave.**

**Subtasks**

- **GATE-18.1** — What travels
  - GATE-18.1.a — Every concept in the product's selector, at the **frozen product version's record-time coordinate** — not the live lake
  - GATE-18.1.b — The full v0.2 trust frontmatter on every concept: `sources` with credibility signals, `generated`, `verified`, `status`, `stale_after`
  - GATE-18.1.c — The `not:` anti-definitions — *"attrition is not turnover"* is exactly the correction an offline reader most needs
  - GATE-18.1.d — Per-directory `index.md` and a bundle `log.md`, so progressive disclosure works on disk
  - GATE-18.1.e — `okf_version: "0.2"` in the bundle-root `index.md`
- **GATE-18.2** — What never travels, enforced by an allow-list rather than a deny-list
  - GATE-18.2.a — **Live source data.** Free by construction — the graph holds meaning, never rows — but assert it with a test rather than trusting the architecture
  - GATE-18.2.b — Secrets, connection strings, credentials of any kind
  - GATE-18.2.c — Any concept outside the grant's scope
  - GATE-18.2.d — Concept bodies at `sensitivity: pii`; `confidential` requires an explicit per-export approval
  - GATE-18.2.e — Anything not `status: stable`. Draft concepts do not leave the building
  - GATE-18.2.f — Executor and attester **credentials and connection details**, always
- **GATE-18.3** — **The Attested Computation trap, and how to close it**
  - GATE-18.3.a — The computation concept *does* export — the SQL is meaning, and a reader benefits from seeing exactly how a number is defined
  - GATE-18.3.b — But it **cannot attest offline**: there is no executor, no receipt and no gate. A reader who sees `type: Attested Computation` will reasonably assume any number they derive from it is attested. **It is not**
  - GATE-18.3.c — Every exported computation carries `attestation: unavailable-offline` in its frontmatter and a body banner saying so in plain words
  - GATE-18.3.d — The exported computation links back to its live Gateway URL, so a reader who needs an attested number knows exactly where to get one
- **GATE-18.4** — Signing and manifest — reuse GATE-13.2's canonical-digest machinery so the pack format and the bundle format are one format, not two that drift
  - GATE-18.4.a — `bundle_expires` in the manifest — a hard date, distinct from any concept's `stale_after`
  - GATE-18.4.b — Product name, version, export timestamp, exporting actor, and the grant the export was made under
- **GATE-18.5** — Export is a **gated, ledgered data-egress event**, not a download button
  - GATE-18.5.a — Rides the same approval gate as the raw zip in GATE-13.4.d
  - GATE-18.5.b — A row in `helix_bundle_exports` and a ledger entry: who, what, which version, which grant, when it expires
  - GATE-18.5.c — The export dialogue states the connected/exported difference in plain words **before** the button, not in a footnote after it

**Acceptance criteria**
- An exported bundle contains zero rows of source data, verified by a test that greps the output for known fixture values.
- A `pii`-sensitivity concept body does not appear in the export; its title and type do.
- Every exported Attested Computation carries `attestation: unavailable-offline`.
- The bundle round-trips through the GRAPH-05 reader with no loss.
- Exporting without approval fails; every export appears in the ledger.

**Smoke tests**
```bash
pytest helix/core/tests/export/test_bundle_export.py -v
python -m helix.okf validate ./exports/hr-ops-v1.4/
grep -rE "(9876543210|Priyanka Menon)" ./exports/hr-ops-v1.4/   # PASS: no matches
# PASS: conformance clean; 0 source rows; pii bodies absent
```

**Done when** — a steward exports a published product, and a security reviewer can confirm from the output alone that no customer data left the platform.

---

### GATE-19 · `helix-bundle-server` — the offline MCP server

| | |
|---|---|
| **Owner** | PRANJAL |
| **Sprint** | **2 · 24 Aug – 4 Sep** *(pulled forward to serve the demo)* |
| **Effort** | 1.5 engineer-days |
| **Depends on** | GATE-18 |
| **Blocks** | GATE-20 |
| **Screens** | none — a CLI |

A read-only stdio MCP server that serves an exported bundle from disk. Forked from `@mfdaves/okf-mcp` (MIT), upgraded to v0.2, stripped of every write path.

**Subtasks**

- **GATE-19.1** — The fork
  - GATE-19.1.a — Fork at v0.3.3 into `helix/tools/bundle-server/`. **Retain the MIT copyright and permission notice** — the obligation is one file and we are not repeating a mistake made elsewhere in this programme
  - GATE-19.1.b — Record the forked commit and the divergence list in `FORK.md`, so a future upstream merge is possible
  - GATE-19.1.c — **Delete `src/authoring.js`, `src/store.js`, `src/http-server.js` and every proposal path.** A customer bundle is read-only. Assert it with a test that fails the build if a write capability is reintroduced
- **GATE-19.2** — Upgrade v0.1 → v0.2
  - GATE-19.2.a — Parse and surface `sources`, `generated`, `verified`, `status`, `stale_after`
  - GATE-19.2.b — Derive and expose the **trust tier** — unverified / machine-confirmed / human-reviewed — keyed on the `human:` actor prefix
  - GATE-19.2.c — Drop its non-standard frontmatter `relations`; v0.2 links are markdown links, and our typed edges do not survive export anyway
  - GATE-19.2.d — Honour permissive conformance — never reject a concept for a missing optional field
- **GATE-19.3** — The tool surface, deliberately smaller than the Gateway's
  - GATE-19.3.a — `list_concepts` · `get_concept` · `search_concepts` · `neighbors` — discovery and navigation only
  - GATE-19.3.b — Every tool annotated `readOnlyHint: true`, `destructiveHint: false`, `openWorldHint: false`
  - GATE-19.3.c — **Adopt the rule verbatim: discovery and direct invocation share one capability check, so a hidden tool also fails when called by name**
  - GATE-19.3.d — Every returned concept carries its trust tier, `status` and `stale_after` in the response, so an agent can reason about how much to rely on it
- **GATE-19.4** — Expiry enforcement — GATE-20
- **GATE-19.5** — Packaging: `npx @pwc/helix-bundle-server ./my-bundle`, plus a one-line install into Claude Code, Cursor and VS Code reusing GATE-10's config writers
- **GATE-19.6** — Port the upstream hardening tests and add ours: no write path, expiry refusal, no network calls

**Acceptance criteria**
- The server starts against an exported bundle and answers `list_concepts` with no credentials and no network.
- Every tool reports `readOnlyHint: true`; no tool can write.
- A tool hidden by capability also fails when invoked directly by name.
- Zero outbound network calls, asserted by test.
- The MIT notice is present in the forked tree.

**Smoke tests**
```bash
npx @pwc/helix-bundle-server ./exports/hr-ops-v1.4 --selftest
npm --prefix helix/tools/bundle-server test
# PASS: 4 tools, all read-only; 0 network calls; hidden-tool-by-name refused
```

**Done when** — a developer runs one command against an exported bundle and their coding agent can ask the business a question with no platform access at all.

---

### GATE-20 · Bundle expiry, staleness and the honesty screen

| | |
|---|---|
| **Owner** | PRANJAL |
| **Sprint** | 3 · 7–15 Sep |
| **Effort** | 0.75 engineer-days |
| **Depends on** | GATE-18, GATE-19 |
| **Blocks** | nothing |

**You cannot revoke a file.** This task is the governance answer to that, and without it exported mode should not ship.

**Subtasks**

- **GATE-20.1** — Two decay mechanisms, doing different jobs
  - GATE-20.1.a — **Per concept: `stale_after`.** Soft and honest. The server serves the concept and marks it stale, because a stale definition is often still the right one and refusing it would be worse than flagging it
  - GATE-20.1.b — **Per bundle: `bundle_expires`.** Hard. Past it the server **refuses to serve anything** and prints how to obtain a fresh export. This is what makes an export time-boxed rather than permanent
- **GATE-20.2** — Default expiry of 90 days, settable per export, with a ceiling a Workspace Admin cannot exceed without a Super Admin approval
- **GATE-20.3** — The refusal is helpful, not cryptic: name the product, the version, the expiry date, and the command to request a new one
- **GATE-20.4** — **The honesty screen**, shown before any export completes, in plain words:
  - GATE-20.4.a — *"This bundle carries meaning, not data. No customer records leave the platform."*
  - GATE-20.4.b — *"Masking, live figures, attestation and revocation stay behind. A number you compute from an exported computation is **not** attested."*
  - GATE-20.4.c — *"It expires on «date». After that the server stops answering."*
  - GATE-20.4.d — *"Once exported, it cannot be recalled. Export only to a party you would send the underlying policy documents to."*
- **GATE-20.5** — A standing register of live exports — product, version, recipient, expiry, days remaining — so an admin can see what is out in the world, even though they cannot pull it back

**Acceptance criteria**
- A bundle past `bundle_expires` refuses every tool call, naming the date and the remedy.
- A concept past its own `stale_after` is served **with** a staleness marker, not withheld.
- The honesty screen is un-dismissable and appears before the export button, not after.
- The export register shows every live bundle with its remaining days.

**Smoke tests**
```bash
npm --prefix helix/tools/bundle-server test -- expiry
pytest helix/core/tests/export/test_export_register.py -v
# PASS: expired bundle refuses all calls; stale concept served with marker
```

**Done when** — an expired bundle stops answering on its own, and an admin can see every bundle still in circulation.

---

### The three access paths, in full

All three read the **same concepts**. There is no second copy and no separate store.

| | Who navigates | Governed | Live data | Attestation | Typed edges | Where it runs |
|---|---|---|---|---|---|---|
| **A · `ask`** | The platform | Per call | ✅ governed SQL | ✅ | server-side | Gateway 8101 |
| **B · Primitives** — `index` · `search` · `get_concept` · `traverse` | **The agent itself** | Per call | ✅ via `query_data` | ✅ | ✅ **via `traverse`** | Gateway 8101 |
| **C · Exported bundle** | The agent, on files | **At export only** | ❌ none | ❌ unavailable | ❌ **flattened to untyped links** | The customer's machine |

**Path B is OKF-native browsing through the governed door.** The agent walks the index and follows the links itself — exactly the progressive-disclosure model — but every hop still passes the Policy Enforcement Point, still gets masked, and still lands in the ledger. It is the right path for a power user who wants to reason in their own model rather than accept ours.

**Path C is the same browsing with no door at all.** That is the trade, and it is why exported bundles expire.

The one thing path B has that path C cannot: **typed edges.** `traverse` returns `governs`, `supersedes`, `grounded_in` with their families intact. An exported bundle has only markdown links, which OKF v0.2 §6.1 defines as untyped — so the reasoning layer flattens on the way out, exactly as recorded in the GRAPH workstream §1.1.

---

**Budget impact:** GATE-18, 19 and 20 add **3.75 engineer-days**, taking the workstream from 31.5 to 35.25. GATE-18 and GATE-19 (3.0 days) move **into Sprint 2** because they serve the demo; they consume 3.0 of PRANJAL's Sprint 2 days and must be traded against AUTO scope. GATE-20 (0.75) sits in Sprint 3 as MUST — exported mode must not ship without expiry.

---

## Risks specific to this workstream

**1 · The budget is the risk.** GATE needs 31.5 engineer-days and has 16.0. Every other risk on this
list is downstream of that arithmetic. The mitigation is the published cut line, not optimism. If the
cut line is not agreed by the start of Sprint 3 (Mon 7 Sep), the two developers will start at the top of
the list and stop when the sprint ends, which will leave the Marketplace half half-built — the worst of
the available outcomes.

**2 · GATE depends on services that are being built at the same time.** The Gateway is a policy layer
over retrieval, graph walk, governed SQL and guardrails, all of which belong to other tracks and all of
which land in the same window. If Helix core on 8100 does not expose a stable internal answer endpoint
by Monday 7 September, GATE-04 cannot be integration-tested and slips wholesale. Mitigation: the FND-04
mock contract must cover the *internal* core endpoint as well as the public platform one, and GATE-01.4.a
registers the gateway contract with it, so GATE builds against the mock from 24 August.

**3 · The demo depends on a component registration in a live product.** GATE-02 adds a category to
AgentCore's component registry and a row to `SIDEBAR_CATEGORIES`. If either registration is incomplete,
the node simply does not appear and the failure is silent — there is no error, just an absent category.
This is a five-minute bug that costs a demo. Mitigation: GATE-02's first smoke test asserts the
component appears in `/api/v1/all` before any UI work begins.

**4 · Masking after synthesis would be a data-protection incident.** GATE-04.5.b requires masking
during retrieval, before the model sees the value. The tempting shortcut — synthesise, then redact the
output — leaks through paraphrase and is very hard to detect in review. The named test
`test_model_never_sees_masked_value.py` exists specifically because this is the mistake a hurried
developer makes at the end of a sprint.

**5 · Cross-org sharing is the one feature that can end the product.** A single leak of one client's
context into another client's agent is not a bug report; it is the end of the commercial relationship
and probably of the product. GATE-06 confines the capability to one module and one CI rule. The residual
risk is that a future developer widens the allowlist to unblock themselves. Mitigation: the allowlist
lives in the test file rather than in configuration, so widening it requires editing a file whose name
says what it protects — and the review of that diff is a named responsibility of the platform lead.

**6 · The synthetic root superuser.** `auth/utils.py:76-100` returns a non-persisted
`User(id=all-zeros, is_superuser=True, role=root)` on the generic `get_current_user` path. If the
AgentCore→Helix proxy accepts that principal, any caller reaching that code path can mint a Helix token
with superuser standing. GATE-02.5.d rejects the all-zeros id explicitly and GATE-02's smoke test 3
asserts a 403. This must not be softened.

**7 · Quota state is shared mutable state across replicas.** `quota_qps` needs a shared counter; the
store (Redis or otherwise) is not yet decided by the foundation tracks. A per-replica in-memory bucket
silently multiplies the effective limit by the replica count, which is the kind of bug that only shows
up under the load it was meant to prevent. Flagged in Open questions; until resolved, the daily
`helix_quota_counters` limit (which is in Postgres and therefore correct) is the enforceable one and the
QPS limit must be treated as advisory.

**8 · IDE configuration paths move.** GATE-10 writes into four third-party clients whose configuration
locations change between releases. A stale path produces an installer that reports success and does
nothing. Mitigation: every installer verifies its write by reading the file back and then asking the
client to list servers where a CLI affordance exists; and GATE-10.6.d prints the exact file written, so
a wrong path is visible to the developer immediately.

**9 · The ledger is on the critical path for compliance but off it for latency.** GATE-04.9.b makes the
write fire-and-forget with a durable outbox. If the outbox is not monitored, answers can be served and
never ledgered, and nobody will notice until an audit. The outbox depth must be an alert from day one,
not a dashboard nobody opens.

**10 · Three frontends, one token package.** GATE-07, GATE-12, GATE-14 and GATE-16 all consume shared
design tokens. If those tokens are expressed in rem, every Helix control silently rescales wherever it
shares a document with AgentCore's `html { font-size: 14.5px }`. The px requirement is stated in four
separate tasks because it is the kind of thing that gets "fixed" by someone who does not know why.

**11 · Static share tokens have to actually die.** Carrying both the legacy static tier and OAuth
forever doubles the attack surface. GATE-03.3 keeps the legacy tier working and marks every use, which
makes the migration measurable — but only if someone runs the query. The sunset date must be set at the
same time the tier is built, not later.

**12 · Two owners, one workstream, sequential dependencies.** ADITYA owns the Gateway and PRANJAL owns
everything that consumes it, and PRANJAL's tasks depend on ADITYA's. If GATE-04 slips two days, six of
PRANJAL's tasks slip with it in a seven-day sprint. Mitigation: GATE-01.4.a's mock contract lets PRANJAL
build against the contract rather than the implementation, and GATE-09, GATE-10 and GATE-16 are written
to be testable against the mock.

---

## Open questions

Each of these is a real unknown. None of them is guessed at anywhere above; where they appear in a task
they are marked "unknown — must be verified".

| # | Question | Who answers | Needed by |
|---|---|---|---|
| 1 | **The exact name of the Helix ledger table.** GATE-01.3.c grants `INSERT` on `helix_ledger_entries` and eight tasks write to it. The table is owned by the Lifecycle/Observability workstream. If it is named differently, every grant statement, test and query above must follow. | WS 08 owner (AMAN) | 7 Sep, before GATE-01 merges |
| 2 | **The exact name of the proposal table** that pack installs and MCP `request_access` write into. GATE-13.3.a and GATE-09.3 both depend on it. It belongs to the Composer/Autopilot workstream. | WS 07 owner (PRANJAL, in his AUTO capacity) | 7 Sep |
| 3 | **The organisation table and residency-family column.** GATE-06.2.a refuses a cross-org share unless both orgs share a residency family. The organisation table belongs to the Tenancy workstream and its column name is unknown. | Tenancy owner | 9 Sep, before GATE-06 |
| 4 | **The MCP SDK choice and the protocol version string.** GATE-09.1.c pins `MCP-Protocol-Version` to whatever the chosen SDK implements. Guessing a version string produces a server that fails negotiation against real clients. The `/.well-known/oauth-protected-resource` metadata field names depend on the same decision. | PRANJAL, day 1 of Sprint 3 | 7 Sep |
| 5 | **The shared quota counter store.** GATE-04.7.a needs a shared counter for `quota_qps` across gateway replicas. Whether Redis is part of the platform infrastructure is a foundation decision not visible from here. Until answered, the QPS limit is advisory and only the Postgres daily limit is enforceable. | Foundation / infrastructure owner | 8 Sep |
| 6 | **The AgentCore starter-projects on-disk directory.** GATE-02.7.a ships a demo flow. `api/starter_projects.py` exists (verified), but the folder it reads from was not confirmed. | PRANJAL, by inspection | 26 Aug |
| 7 | **A Helix glyph in the AgentCore icon registry.** GATE-02.1.b reuses the verified icon key `"Server"` because inventing an icon name produces a blank node. Adding a bespoke glyph requires knowing the icon registry's location and registration mechanism, which was not verified. | Frontend workstream | Sprint 4 |
| 8 | **The four IDE configuration file locations**, per installed client version: Claude Code user scope, Cursor user scope, VS Code user scope, Codex `config.toml` location. GATE-10 states the target for each and requires day-1 verification against the installed client. A stale path is a blocking bug, not a documentation fix. | PRANJAL, day 1 of GATE-10 | 11 Sep |
| 9 | **Token lifetime default and ceiling.** The recommendation is 1 hour with re-auth via client credentials, configurable down but never above 24 hours. This needs a client sign-off, because it is the number a security review will ask about first. | Client security review | 7 Sep |
| 10 | **Static share-token sunset date.** The recommendation is a hard cutoff with a 90-day migration window. The date must be set when the legacy tier is built (GATE-03.3), not afterwards. | Product owner | 9 Sep |
| 11 | **Minimum installable certification tier default.** The recommendation is `certified` and above, loosenable by a tenant admin. Confirm before GATE-13.2.c. | Product owner | Sprint 4 |
| 12 | **Whether a Sprint 4 window (16–25 Sep) exists.** The entire cut line depends on it. If it does not, the recommendation is to drop GATE-12 through GATE-16 (8.5 days) and ship the Gateway and integration half complete rather than both halves partial. | Delivery lead | **Before Sprint 3 starts, 7 Sep** |
| 13 | **Whether the Gateway and Helix core share a process in dev.** The port allocation says 8100 and 8101 are distinct, and GATE assumes two processes. If FND chose to co-host them in development, the nginx routing in GATE-01.1.d changes. | Foundation owner | 24 Aug |
| 14 | **On-behalf-of claim verification.** GATE-15.3.a has the Copilot carry a verified end-user claim. How that claim is verified — a signed assertion from the Helix session service, or a token exchange — is an identity-workstream decision. | Identity/Access owner | Sprint 4 |
