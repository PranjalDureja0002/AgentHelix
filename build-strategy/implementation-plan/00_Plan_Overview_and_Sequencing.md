# 00 · Plan Overview and Sequencing — the spine

**This document sets the sequence every other author in this plan must obey. It fixes the calendar, names the one end-to-end golden thread that must run on Friday 4 September, explains why Sprint 0 cannot be parallelised and how the contract-first unlock buys the parallelism back on 10 August, assigns the workstream prefixes, publishes the cross-track dependency register with land-by dates, names the critical path, and does the burn-down arithmetic in the open. The arithmetic does not come out well and this document does not pretend otherwise: 170 engineer-days against a P0 that the programme's own sizing puts at 161–230 compressed engineer-days is a plan with between +6 and −63 days of headroom, and the golden-thread critical path finishes Friday 4 September with approximately one day of slack. Both numbers are shown with their working. Where this document and [07 · The Target Architecture](../07_Platform_Control_Plane.md) disagree, 07 governs.**

---

## 1 · The calendar

Fixed. Not negotiable by any workstream author. Every date below is a working day; every "day" in an effort estimate is one engineer-day.

| Sprint | Dates | Working days | Engineer-days | What it delivers |
|---|---|---:|---:|---|
| **0 · FOUNDATION** | Thu 30 Jul – Fri 7 Aug 2026 | 7 | 35 | Monorepo, AgentCore boot repairs, the `/platform/v1` contract and its mock, the executable Helix schema, the `platform_` namespace, design tokens, the three-frontend scaffold, the local nginx origin, and the non-regression baseline. **All five developers on one track. No feature output.** |
| **1 · SPINE** | Mon 10 Aug – Fri 21 Aug 2026 | 10 | 50 | Parallel tracks begin against the mock. Identity, bindings, `/me/capabilities`, the approval engine, the unified catalogues, AgentCore decoupling surgery, the ontology and type registry, bitemporal concepts and edges, the P0 chrome. |
| **2 · THREAD** | Mon 24 Aug – **Fri 4 Sep 2026** | 10 | 50 | Connect and Pulse, Atlas curation surfaces, the promotion state machine and its gates, the Gateway grant and PEP, the AgentCore canvas nodes. **Ends at the PRODUCT DEMO on Fri 4 Sep.** |
| **3 · CLOSE** | Mon 7 Sep – Tue 15 Sep 2026 | 7 | 35 | Completion, integration, hardening, the expand-contract steps that must not be rushed, documentation, and the handover pack. |
| | | **34** | **170** | |

### 1.1 The working-day index

Every land-by date in §4 is stated as a calendar date and as a working-day index, because a Gantt chart loses the second one and dependency slippage is measured in working days, not weekends.

| D | Date | D | Date | D | Date | D | Date |
|---:|---|---:|---|---:|---|---:|---|
| 1 | Thu 30 Jul | 10 | Wed 12 Aug | 19 | Tue 25 Aug | 28 | Mon 7 Sep |
| 2 | Fri 31 Jul | 11 | Thu 13 Aug | 20 | Wed 26 Aug | 29 | Tue 8 Sep |
| 3 | Mon 3 Aug | 12 | Fri 14 Aug | 21 | Thu 27 Aug | 30 | Wed 9 Sep |
| 4 | Tue 4 Aug | 13 | Mon 17 Aug | 22 | Fri 28 Aug | 31 | Thu 10 Sep |
| 5 | Wed 5 Aug | 14 | Tue 18 Aug | 23 | Mon 31 Aug | 32 | Fri 11 Sep |
| 6 | Thu 6 Aug | 15 | Wed 19 Aug | 24 | Tue 1 Sep | 33 | Mon 14 Sep |
| 7 | **Fri 7 Aug · GATE A** | 16 | Thu 20 Aug | 25 | Wed 2 Sep | 34 | **Tue 15 Sep · CLOSE** |
| 8 | Mon 10 Aug | 17 | **Fri 21 Aug · GATE B** | 26 | Thu 3 Sep · **GATE C** | | |
| 9 | Tue 11 Aug | 18 | Mon 24 Aug | 27 | **Fri 4 Sep · DEMO** | | |

15 August 2026 (Indian Independence Day) falls on a Saturday and costs the plan nothing. **The remainder of the PwC India holiday calendar for this window has not been checked and is an open question** — one public holiday landing on a working day removes five engineer-days from a budget that has six.

---

## 2 · The demo — Friday 4 September, and exactly what must be demoable

One partner, one screen, one uninterrupted thread, twelve minutes. **Not a tour of screens. One story, told once, that could not be told before this programme existed.**

The thesis, stated in a single sentence at the start and proved at the end: *change a governed business rule in Context Helix, take it through two approvals and three gates, and an unchanged, un-redeployed AgentCore agent behaves differently on its next run — with a full audit trail on both sides.*

### 2.1 The click path, in order, with the exact screens

Screen names below are quoted from the 223-screen inventory in `16_Product_UIUX_Strategy_and_Platform_Design.md` §6. Group letters are that inventory's groups.

**Act 0 · One login, two products** *(90 seconds)*

1. Browse **`http://localhost`** — port 80, through the local nginx of `clarifications2.0.md` Part 6. In production this is `https://coreplatform.pwc.com`. One origin is the whole mechanism: `access_token_ag` is set with `path: "/"`, `sameSite: "lax"` and **no `domain` attribute**, so the session travels between products as ordinary navigation.
2. **Sign-in / SSO & Step-up MFA** *(group B, P0)* on the shell at `:3100`. Entra OIDC through the existing `POST /api/azure/sso` verification path, now issuing an RS256 token minted by the control plane on `:8007`.
3. **Product Picker** *(shell)* — two tiles, rendered from `GET /platform/v1/me/entitlements`. A product the org is not entitled to is **omitted, never greyed**; existence does not leak.

**Act 1 · AgentCore, still working, and better than it was** *(90 seconds)*

4. Click the AgentCore tile → `/app` → the AgentCore SPA on `:3000`. **No second login.** Open an existing published flow on the `@xyflow` canvas and press Run. It answers.
5. On the canvas, open the Registry Model node's dropdown. The option string is still `"Claude Opus 4.7 | claude-opus-4-7 | <uuid>"` — the format `components/models/registry_model.py:56-59` serialises into saved flow JSON — but it is now served by `GET /platform/v1/orgs/{org}/model-groups?kind=generation&lifecycle_state=active&product_view=agentcore`. **One onboarding act, two products.** Nothing in the saved flow changed.
6. Open AgentCore's sidebar and show the **Administration** group, which appears in AgentCore for the first time, carrying **Domain & Workspace Management** *(group C, P0)* and **Users & Identity Directory** *(group B, P0)* — two screens that **do not exist anywhere in AgentCore's `routes.tsx` today**. Say the line out loud: *the control plane is not taking a capability away from AgentCore, it is giving it one it has never had.*

**Act 2 · Helix — workspace, source, lake** *(4 minutes)*

7. Return to `/`, click the Helix tile → `/helix` → the Helix SPA on `:3200`.
8. Administration → **Domain & Workspace Management** *(C, P0)* → **Create workspace** `PwC-HC1-Ext` → `POST /platform/v1/orgs/{org_id}/workspaces`. This is the client's own scenario and the most demonstrable single win of the programme: **AgentCore has never had a create-department API** — `api/organizations.py` and `api/departments.py` expose one `@router.delete` each.
9. Administration → **Role Binding Editor** *(B, P0)* → bind one developer at `org.pwc.hc1_ext` from a **binding template**, so one act grants AgentCore `creator` and Helix `creator` + `context_engineer` together. Show the acting-binding chip in the 48px chrome change to match.
10. Catalogue → Connect → **Guided Connection Creation Wizard** *(D, P1)* → a PostgreSQL source → the credential is saved through the write-only **Credentials & Secrets Panel** *(D, P0)* → `POST /platform/v1/orgs/{org}/connections` then `:test` → green. Show `permitted_operations = {select}` and `read_only_verified = true` on the connection detail: read-only is a constraint the database enforces, not a promise the documentation makes.
11. Lakes → **Composer / Lake Portfolio** *(E, P0)* → New Lake → **Autopilot Brief** *(E, P1)*: state the intent in prose. → **Composition Plan Review & Approval** *(E, P1)* renders the plan as a reviewable artefact, including its explicit **`will_not_do`** list. Approve. → **Staged Compile Execution Stream** *(E, P1)* narrates EXTRACT → RECONCILE → MEDIATE → UNIFY.

**Act 3 · Curate — the rule that the whole demo turns on** *(2 minutes)*

12. Lakes → Atlas tab → **Atlas Workbench** *(G, P1)* → find the three-way-match Business Rule → open the **Business Rule structured editor** *(G, P1)*. **No YAML anywhere on the screen.** Change the price tolerance from **±2% to ±1%**. Save as a change proposal.
13. **Steward Review Queue** *(G, P1)* → a **different** human reviews the semantic diff and approves. Maker ≠ checker is enforced by `CHECK (approver_user_id <> actor_user_id)` in the database, not by a UI rule — try it as the same user and show the refusal.

**Act 4 · Promote — Dev → Test → Prod through real gates** *(2 minutes)*

14. Operations → **Promotion Request Wizard** *(I, P1)* → Dev → Test. → **Promotion Run Detail** *(I, P1)* walks `REQUESTED → FROZEN → RUNNING_GATES → AWAITING_APPROVAL`.
15. **Gate Reports — Conformance** and **Gate Reports — Evaluation / Certificate** *(I, P1)* render. The eval certificate carries **`n` and its Wilson lower bound**, never a bare percentage.
16. The Workspace Admin's **My Work** *(A, P1)* → **Approvals Inbox** *(B, P0)* → **Approval Request Detail** *(B, P0)* → Approve. `MATERIALIZING → PROMOTED`. Repeat Test → Prod.
17. **Publish Product Flow** *(I, P1)* → the Context Product `p2p-invoice-context v1.0.0` is live in Prod.

**Act 5 · Consume it twice — and this is the product** *(3 minutes)*

18. **Share Grant Editor** *(I, P1)* → grant to the Copilot consumer → **Copilot** *(K)* on `:8104` → ask *"what price tolerance applies to this supplier?"* → a grounded answer carrying `citations[]` (concept path + version), `confidence`, `policy_actions[]`, `product_version_served` and `ledger_id`.
19. **Consumer Registry** *(J, P1)* → the AgentCore agent is listed as a registered consumer with its grant and its `last_call`.
20. Return to `/app`. **The same flow. Not edited. Not redeployed.** Open its `HelixContextQuery` node and its `HumanApprovalComponent` with `trigger_mode = "Governed (Helix)"` — and show that its `business_rules` `TableInput` is **empty and hidden**. Press Run on an invoice that passed at ±2%. It now routes to `approve`.
21. Observability & Governance → **Decision Ledger** *(L, P0)* → the entry, carrying the same `ledger_id` the Copilot answer carried, hash-chained, with `actor` = the agent's service account and `act.sub` = the human it acted for.

**The closing sentence.** *"Nothing on that canvas changed. No redeploy, no edit, no restart. A governed rule changed in Helix, passed two approvals and three gates, and the agent behaved differently on its next run. That empty business-rules table is the entire product."*

### 2.2 The demo checklist — what must be true, who proves it, and when

Every row is a binary. A red row on Thursday 3 September is a scope cut, not a Friday-morning fix.

| # | Must be true on 4 Sep | Prefix · owner | Proved at |
|---:|---|---|---|
| 1 | One login serves both products through the local nginx origin; no second sign-in | FE · Pranjal | Gate B |
| 2 | Product picker driven by verified entitlement claims, unentitled product omitted | PLAT · Aditya | Gate B |
| 3 | An existing AgentCore flow runs unchanged, with G1/G2/G3 at zero divergence | DECO · Basu | Gate B |
| 4 | The Registry Model dropdown is served from `platform_model_groups` | DECO · Basu | Gate C |
| 5 | `POST /platform/v1/orgs/{org}/workspaces` creates a workspace visible in both products | PLAT · Aditya | Gate B |
| 6 | A binding template grants AgentCore and Helix authority in one act | PLAT · Aditya | Gate C |
| 7 | A PostgreSQL connection is created, tested and shows `permitted_operations = {select}` | CONN · Basu | Gate C |
| 8 | A lake compiles through all four staged-compile phases from an approved plan | AUTO · Pranjal | Gate C |
| 9 | A Business Rule is edited in a structured editor with no YAML on screen | ATLAS · Aman | Gate C |
| 10 | Maker ≠ checker refuses a self-approval, in the database | PLAT · Aditya | Gate B |
| 11 | `Promote()` completes all six states with a conformance and an eval gate report | LIFE · Aman | Gate C |
| 12 | The eval certificate displays `n` and a Wilson lower bound, never a bare percentage | LIFE · Aman | Gate C |
| 13 | A Context Product publishes and a grant is issued to two distinct consumers | GATE · Pranjal | Gate C |
| 14 | The Copilot answer carries citations, confidence, policy actions, version and `ledger_id` | GATE · Pranjal | Gate C |
| 15 | The AgentCore flow's `HelixContextQuery` node returns the changed rule with no redeploy | GATE · Pranjal | Gate C |
| 16 | `HumanApprovalComponent` runs with an **empty, hidden** `business_rules` table | GATE · Pranjal | Gate C |
| 17 | The Decision Ledger entry joins to the Copilot answer by `ledger_id` and is hash-chained | LIFE · Aman | Gate C |
| 18 | The whole thread runs twice in a row, from a cold `docker compose up`, unattended | FND · all | Gate C |

Row 18 is the one that gets skipped and the one that decides whether the demo happens. It is a named FND task and it is rehearsed on Thursday 3 September, not on Friday morning.

---

## 3 · Why Sprint 0 is not parallel

Five developers working in parallel from Thursday 30 July would produce five branches that cannot merge, cannot authenticate and cannot persist. That is not a scheduling preference; it is three physical blockers, each of which has been verified by opening the files.

### 3.1 Blocker one — the monorepo does not exist

There is no `CorePlatform/` repository root today. What exists is `agentcore/`, and `.github` sits at **`agentcore/.github`**, one level below where GitHub Actions reads from, which is why all 31 workflow files are dormant. There is no `platform/`, no `helix/`, no `shared/`, no `deploy/ports.yaml`. Until the tree of `clarifications2.0.md` Part 3 exists, two developers cannot open a pull request against each other's code, CI cannot run, and the ports allocation is prose rather than a gate.

Three consequences that make this a hard blocker rather than an inconvenience:

- **The two microservice folder moves must happen now or never cheaply.** A recursive grep across all six service trees for `agentcore.` returns nothing — every internal import is `from app.…`, the Dockerfile sets `WORKDIR /app`, the entrypoint is `app.main:app`. `model-service` and `mcp-service` move to `platform/services/` as two `git mv` commands and nothing else, keeping ports **8001** and **8002**. A grep across all 31 workflow files for `src/services`, `model-service` or `mcp-service` returns **zero matches**, so the move has **zero CI blast radius at this moment**. The instant those workflows are hoisted to the root and given path filters, they will be written against whatever paths exist then, and the same move costs a pipeline rewrite plus a coordinated cutover.
- **`deploy/ports.yaml` must exist before any second service binds a socket.** Nineteen processes across four bands; a collision discovered on 3 September is a demo failure.
- **The dev nginx origin must exist before any frontend work starts.** Three Vite servers on their own ports produce a login that does not carry across products, and the resulting bug *is the system working as designed*. Every frontend hour spent before nginx is in place is an hour spent on the wrong origin.

### 3.2 Blocker two — nothing can authenticate, because the control plane does not exist

Both products call the control plane on `:8007` to validate a token. It does not exist. Neither does `platform_persons`, `platform_org_identities`, `platform_role_bindings`, the `ltree` scope tree, the RS256 JWKS endpoint, or `GET /platform/v1/me/capabilities`.

That matters more than "a service is missing", because **Doc 16 states the rendering rule as law**: *a page renders iff the subject is allowed one of its required actions — never `if (role === 'x')`.* A screen built before `/me/capabilities` exists is a screen built against a role string, and it gets rebuilt. Group B alone holds **13 of the 39 P0 screens** for exactly this reason.

It also matters because of the boot ordering: **the control plane must be up before either product**. If AgentCore starts first, a fresh login fails until 8007 answers.

### 3.3 Blocker three — no schema exists, in either namespace

- The Helix pack at `helixdocx/helixdocx/schema/` is eight files, 5,383 lines, **189 `CREATE TABLE` statements — and it does not execute top to bottom.** Five confirmed defects: a forward-referencing `ALTER TABLE … ADD CONSTRAINT` at `04_lifecycle_and_promotion.sql:98` against a table created at `:514`; two indexes on a `stage` column that `concepts` and `derivation_jobs` do not have; an unescaped apostrophe inside a single-quoted `COMMENT ON TABLE` body at `02_identity_approvals_secrets.sql:386`; and five `ci_*` assertion views lacking `WITH (security_invoker = true)`, so `ci_views_without_security_invoker` returns itself and its four siblings and fails CI on a clean install. Two identifiers the design depends on — `span_id` and `workload_class` — appear **zero times** in all 5,383 lines, and neither is retrofittable for historical attribution.
- The whole pack needs the mechanical `helix_` prefix rewrite: 189 tables, thirteen composite foreign keys, five helper functions, nine domains, the deletion of `CREATE SCHEMA helix` and its `SET search_path`, and the rename of the three generic roles to `helix_app_rw` / `helix_app_secrets` / `helix_app_ro`.
- The `platform_` namespace — roughly 54 tables — has no DDL at all.
- **And there is a change AgentCore must ship in production before a single foreign table exists.** `alembic/env.py` sets no `include_object` — verified, `grep -c include_object` returns **0**. `command.check()` is called at `services/database/service.py:284`, `:301` and `:360`, and `_run_migrations` converts a mismatch into `RuntimeError("There's a mismatch between the models and the database.")` at `:305`, **halting production startup**. The first boot after any `helix_` or `platform_` table appears sees roughly 115 tables absent from `SQLModel.metadata`, reports them as diffs, and AgentCore does not start. The filter is a ten-line, additive, no-op deny-list — and it must soak in production before anything else in this programme begins.

Alongside it, the boot repairs of `07 §6.1` item 0.1, verified by reading `services/database/utils.py:18-56`: `create_db_and_tables_with_retry()` runs **before** `check_schema_health()` and `run_migrations()`, and the error path executes **`DROP TABLE alembic_version`** outright on two specific `CommandError` strings. This programme ships roughly twenty revisions carrying data backfills onto that boot sequence. Without the repair, a migration can be marked applied without ever executing, and the data loss is discovered months later.

### 3.4 The contract-first unlock — how the parallelism is bought back

The three blockers say Sprint 0 must be serial. They do **not** say Sprint 1 must wait for the control plane to be *finished*. The unlock is that four workstreams need the control plane's **contract**, not its **implementation**.

**Ship the contract and a mock server in Sprint 0, and everything downstream builds against the mock from 10 August while the real control plane lands beside it.**

Mechanically:

1. **`FND-05` freezes `/platform/v1` as an OpenAPI 3.1 document** — every path in `07 §4`: `/oauth/token`, `/introspect`, `/.well-known/jwks.json`, `/me`, `/me/capabilities`, `/me/entitlements`, `/access:check`, the tenancy and identity administration set, the four catalogue sets, approvals, secrets, ledger, `/events`, `/orgs/{org}/catalogue-epoch`. It is committed as **`contract.lock.json` in all three repositories** and diffed in CI, so a breaking change cannot merge silently. Every response carries `X-Platform-Contract: 1`.
2. **A Prism mock server runs on `:8107`** from that document, with a seeded fixture set: two organisations, one domain, three workspaces, six personas plus a service account and a break-glass operator, and the six live-vocabulary edge cases the migration must survive — a user whose scalar role disagrees with their membership `role_id`, a user with zero active org memberships, a `model_registry` row with `org_id IS NULL`, a suspended-then-reactivated org, a department with no admin, and an org membership in `pending` state.
3. **`pcp-client` and `pcp-client-ts` ship as stubs against the mock on day 7**, with the four-level cache shape already in place (L0 in-process LRU keyed on `cap_epoch` and `catalogue_epoch` → L1 product-namespaced Redis → L2 direct SQL read of `platform_` tables → L3 HTTP), so switching from mock to real is a base-URL change and not a refactor.
4. **The frontends bind to `pcp-client-ts` from day 8, never to `fetch`.** A CI grep asserts no component calls `/platform/v1` directly.
5. **A daily contract-conformance job** runs the real control plane's responses against the same OpenAPI document from the day it first answers, so divergence is caught the day it appears rather than at integration.

What the mock buys, precisely: **Aman, Pranjal and Basu do not wait on Aditya.** Without it, three of five developers idle for the first week of Sprint 1 and the programme loses fifteen engineer-days it does not have.

What the mock does **not** buy, and no author may assume otherwise:

- It does not prove RLS. `platform_current_org()` fails closed with SQLSTATE `28000`, and a mock never raises it. Every direct-read path must be tested against the real namespace before Gate B.
- It does not prove maker ≠ checker, last-admin protection, no-self-elevation or the append-only history trigger. Those are database triggers; a mock has no triggers. They are proved at Gate B against the real `platform_role_bindings`.
- It does not prove token lifetime, revocation latency or degraded refresh.
- It does not prove the RS256 audience behaviour. `jwt.decode` at `services/auth/utils.py:177` passes no `audience=` and no `verify_aud: False`, so a token carrying an unrecognised `aud` is rejected and the surrounding `except JWTError` turns that into a blanket 401 on **every request**. The dual verifier ships as a pure no-op release **before** minting moves. Reversing that order 401s the entire product.

---

## 4 · The track map

Five developers, four sprints, by prefix and day count. Every cell is engineer-days.

### 4.1 The grid

| | **Sprint 0**<br>7 d · 30 Jul–7 Aug | **Sprint 1**<br>10 d · 10–21 Aug | **Sprint 2**<br>10 d · 24 Aug–4 Sep | **Sprint 3**<br>7 d · 7–15 Sep | Total |
|---|---|---|---|---|---:|
| **ADITYA**<br>*governance → platform* | **FND** 7.0<br>DB facts · `/platform/v1` contract + mock · `platform_` namespace start · G1 baseline | **PLAT** 10.0<br>namespace, roles, RLS · identity + bindings · `/me/capabilities` · approval engine | **PLAT** 10.0<br>catalogue unification · tokens + sessions · secrets · entitlements · My Work | **PLAT** 7.0<br>recertification · delegation · break-glass · tenancy hardening | **34.0** |
| **AMAN**<br>*graph, Atlas, evals* | **FND** 7.0<br>schema pack executable · `helix_` prefix rewrite · Helix Alembic lineage · tenancy conformance suite | **ATLAS** 10.0<br>bitemporal concepts + edges · pgvector serving · Atlas Workbench shell · structured editors | **ATLAS** 5.0 · **LIFE** 5.0<br>Steward Review Queue · semantic diff · promotion state machine · gate reports | **LIFE** 7.0<br>eval harness + certificates · Decision Ledger · OTel spine · hardening | **34.0** |
| **BASU**<br>*decoupling → Connect* | **FND** 7.0<br>monorepo + ports · `include_object` alone · Gate 0 boot repairs · G2/G3 baseline | **DECO** 10.0<br>microservice moves · shadow authorisation · writer flip · facade · Langfuse decouple | **CONN** 10.0<br>connector SPI · PostgreSQL connector · connection lifecycle · Pulse T2/T4 | **CONN** 4.0 · **DECO** 3.0<br>freshness SLOs · DLQ + replay · org context `set_config` · contract steps | **34.0** |
| **PRANJAL**<br>*ontology, Autopilot, integration* | **FND** 7.0<br>design tokens · three-frontend scaffold · nginx origin · shell + product picker · nav registry | **GRAPH** 6.0 · **FE** 4.0<br>type registry · typed edge vocabulary · executable rule schema · 48px chrome | **AUTO** 6.0 · **GATE** 4.0<br>Composer · Autopilot plan · Catalogue Hub · Consumer Registry · grant + PEP | **GATE** 7.0<br>four canvas nodes · marketplace skeleton · integration rehearsal | **34.0** |
| **ATHER**<br>*new joiner* | **FND** 7.0<br>**ramp 3.0** · dev compose · 10-process smoke script · pairing | **PLAT** 10.0<br>*paired with Aditya* — action catalogue · role seeds · admin screens B/C · access-denied states | **CONN** 10.0<br>*joins Basu* — connector certification tests · health board · schema-drift detection | **CONN** 7.0<br>error-queue tuning · backfill + replay · connector docs · smoke suites | **34.0** |
| **Total** | **35.0** | **50.0** | **50.0** | **35.0** | **170.0** |

### 4.2 Ather — the ramp, and why the Sprint 1 pairing is the right onboarding

Ather joins on 30 July with no context on either product. **Three days of Sprint 0 are budgeted as ramp and produce nothing**, and that is stated as a cost rather than hidden inside a task.

- **Sprint 0, days 1–3 · ramp (3.0 d).** Read `01_As_Is_Baseline.md`, `07_Platform_Control_Plane.md` and `clarifications2.0.md`; stand up all nineteen processes locally at least once; walk one AgentCore agent end to end on the canvas; walk the Helix schema pack file by file. Deliverable: a written list of every question the documents did not answer, which becomes input to the Sprint 0 open-questions review.
- **Sprint 0, days 4–7 · dev environment (4.0 d).** `deploy/compose/` for the ten-process minimum, the startup-order script, and the cold-start smoke test. This is real, needed work with a hard boundary and an obvious pass condition, which is what a first task should be.
- **Sprint 1 · paired with Aditya on PLAT (10.0 d).** Deliberate. The platform extraction is the most **structured and well-specified** work in the programme — the action catalogue is a namespaced enumeration of `permission.key` rows, the role seeds are a published matrix, the group B and C admin screens have named purposes and named personas, and the access-denied and empty states are specified down to the reason code. Specified work with a senior partner on the same track is correct onboarding; unspecified work alone is not.
- **Sprint 2–3 · joins Basu on CONN (17.0 d).** By 24 August Ather knows the platform contract from the inside, which is exactly what connector work consumes — connection usage scoping, credential brokering through `:broker`, health, and the approval gate on a new connection.

**The pairing is a real cost to Aditya and it is not free.** Aditya's Sprint 1 output is reduced by roughly 1.5 engineer-days of explanation and review, which is absorbed inside PLAT's Sprint 1 budget and is why PLAT's Sprint 1 scope stops at the approval engine rather than reaching the catalogues.

### 4.3 The four ownership seams that must not blur

Five people, ten workstreams. Four boundaries are load-bearing and every author must respect them.

| Seam | Left side | Right side | The rule |
|---|---|---|---|
| **PLAT ↔ GATE** | Aditya owns token issuance, service accounts, approval routing, grant **approval** | Pranjal owns the grant **policy**, the PEP, masking and row filters, the consumer registry, the canvas nodes | The control plane is the **sole issuer** of every token. GATE never mints. GATE calls `POST /platform/v1/oauth/token` with client credentials, never a user token |
| **PLAT ↔ DECO** | Aditya owns `platform_*` and is its **only writer** | Basu owns everything unprefixed and the expand-contract mechanics | No product ever writes another product's tables. AgentCore reads `platform_` over **L3 HTTP** until `set_config('app.org_id', …)` lands, because a repo-wide grep for `set_config`, `current_setting`, `ROW LEVEL SECURITY` and `CREATE POLICY` across the AgentCore backend returns nothing |
| **GRAPH ↔ ATLAS** | Pranjal owns the **type system** — node/edge types, constraints, the registry, executable rule schema | Aman owns the **instances** — concepts, edges, bitemporality, retrieval, and every editing surface | A type change is approval-gated and versioned; an instance change is a change proposal. The registry digest is pinned into the promotion manifest, which is why GRAPH must land before LIFE |
| **CONN ↔ PLAT** | Basu owns `helix_cdc_slots`, `helix_change_events`, `helix_capture_watermarks` and the other Pulse tables | Aditya owns `platform_connections` | Ten Pulse tables carry `FOREIGN KEY (org_id, connection_id) REFERENCES platform_connections (org_id, id) ON DELETE CASCADE`. **The parent must exist before the children.** This is the one genuine cross-lineage ordering constraint in the programme |

---

## 5 · The dependency graph

This is the single most useful artefact in the plan. Read the diagram for shape and the table for commitments.

### 5.1 Workstream-level dependencies

```mermaid
graph TD
    subgraph S0["SPRINT 0 · 30 Jul – 7 Aug · FOUNDATION"]
        FND1["FND-01 monorepo, ports.yaml<br/>two git mv, CI hoist"]
        FND2["FND-02 AgentCore include_object<br/>ALONE, then soak"]
        FND3["FND-03 AgentCore Gate 0<br/>boot repairs"]
        FND4["FND-04 production DB facts<br/>account · tier · max_connections"]
        FND5["FND-05 /platform/v1 contract<br/>+ Prism mock :8107"]
        FND6["FND-06 platform_ namespace<br/>roles · FORCE RLS · 9 CI tests"]
        FND7["FND-07 Helix pack executable<br/>+ helix_ prefix rewrite"]
        FND8["FND-08 Helix Alembic lineage<br/>+ tenancy conformance suite"]
        FND9["FND-09 design tokens<br/>3 frontends · nginx origin"]
        FND10["FND-10 shell · picker<br/>nav registry · route contract"]
        FND13["FND-13 G1/G2/G3<br/>non-regression baseline"]
    end

    subgraph S1["SPRINT 1 · 10 – 21 Aug · SPINE"]
        PLAT_A["PLAT identity · bindings<br/>/me/capabilities"]
        PLAT_B["PLAT approval engine<br/>maker != checker"]
        DECO_A["DECO microservice moves<br/>shadow authz · writer flip"]
        GRAPH_A["GRAPH type registry<br/>typed edge vocabulary"]
        ATLAS_A["ATLAS bitemporal<br/>concepts · edges · pgvector"]
        FE_A["FE 48px chrome<br/>scope switcher · stage header"]
    end

    subgraph S2["SPRINT 2 · 24 Aug – 4 Sep · THREAD"]
        PLAT_C["PLAT catalogue unification<br/>platform_connections/model_groups"]
        PLAT_D["PLAT tokens · sessions<br/>dual verifier then minting"]
        CONN_A["CONN SPI · PostgreSQL connector<br/>connection lifecycle"]
        CONN_B["CONN Pulse T2/T4<br/>change events · watermarks"]
        ATLAS_B["ATLAS Workbench · editors<br/>Steward Review Queue"]
        LIFE_A["LIFE promotion state machine<br/>6 states · gate reports"]
        AUTO_A["AUTO Composer · Autopilot plan<br/>Catalogue Hub"]
        GATE_A["GATE grant · PEP<br/>Consumer Registry"]
        GATE_B["GATE 4 canvas nodes<br/>HelixContextQuery et al"]
        DEMO(["DEMO · Fri 4 Sep"])
    end

    subgraph S3["SPRINT 3 · 7 – 15 Sep · CLOSE"]
        DECO_B["DECO set_config org context<br/>+ contract steps"]
        LIFE_B["LIFE eval harness<br/>ledger · OTel spine"]
        PLAT_E["PLAT recertification<br/>delegation · break-glass"]
        CONN_C["CONN DLQ · replay<br/>freshness SLOs"]
        GATE_C["GATE marketplace<br/>integration hardening"]
    end

    FND2 --> FND6
    FND4 --> FND6
    FND1 --> FND5
    FND1 --> FND9
    FND1 --> FND7
    FND3 --> FND13
    FND7 --> FND8
    FND9 --> FND10
    FND5 --> PLAT_A
    FND6 --> PLAT_A
    FND8 --> ATLAS_A
    FND10 --> FE_A
    FND13 --> DECO_A

    FND5 -.mock unblocks.-> ATLAS_A
    FND5 -.mock unblocks.-> GRAPH_A
    FND5 -.mock unblocks.-> DECO_A
    FND5 -.mock unblocks.-> FE_A

    PLAT_A --> PLAT_B
    PLAT_A --> DECO_A
    PLAT_A --> FE_A
    PLAT_B --> LIFE_A
    PLAT_B --> PLAT_C
    PLAT_C --> CONN_A
    PLAT_C --> AUTO_A
    PLAT_A --> PLAT_D
    PLAT_D --> GATE_A

    GRAPH_A --> ATLAS_B
    GRAPH_A --> LIFE_A
    ATLAS_A --> ATLAS_B
    ATLAS_A --> GATE_A
    CONN_A --> CONN_B
    CONN_A --> AUTO_A
    AUTO_A --> ATLAS_B
    ATLAS_B --> LIFE_A
    LIFE_A --> GATE_A
    GATE_A --> GATE_B
    DECO_A --> GATE_B

    GATE_B --> DEMO
    LIFE_A --> DEMO
    ATLAS_B --> DEMO
    CONN_A --> DEMO
    FE_A --> DEMO

    DEMO --> DECO_B
    DEMO --> LIFE_B
    DEMO --> PLAT_E
    DEMO --> CONN_C
    DEMO --> GATE_C
    PLAT_C --> DECO_B

    style FND2 fill:#D04A02,color:#fff
    style FND5 fill:#D04A02,color:#fff
    style PLAT_A fill:#D04A02,color:#fff
    style PLAT_B fill:#D04A02,color:#fff
    style LIFE_A fill:#D04A02,color:#fff
    style GATE_A fill:#D04A02,color:#fff
    style GATE_B fill:#D04A02,color:#fff
    style DEMO fill:#D04A02,color:#fff
```

Orange nodes are the critical path of §6.

### 5.2 The cross-track dependency register

**Every dependency that crosses a developer boundary.** Within-track dependencies are the owning author's problem and are not listed. "Land by" is the last working day on which the blocking task can complete without moving the blocked task's start. A blocking task that slips past its land-by date is a stand-up escalation the same morning, not a sprint-review discussion.

| # | Blocking task | Owner | Blocked task | Owner | Land by | What breaks if it slips |
|---:|---|---|---|---|---|---|
| X1 | `FND-01` monorepo root, `deploy/ports.yaml`, `.github` hoisted, two `git mv` | Basu | everything, all tracks | all | **D2 · Fri 31 Jul** | Nobody can open a merging PR. Five branches diverge |
| X2 | `FND-02` AgentCore `include_object` deny-list, shipped **alone**, soaking in production | Basu | `FND-06` first `platform_` table | Aditya | **D3 · Mon 3 Aug** | The first foreign table halts AgentCore's production boot with `RuntimeError` on the next restart |
| X3 | `FND-04` `pg_roles` answer for the production AgentCore login | Aditya | `FND-06`, and every tenancy claim in the programme | Aditya | **D2 · Fri 31 Jul** | If AgentCore connects as the Flexible Server administrator, every grant test passes while proving nothing. Remediation is 1–3 days and must be inside Sprint 0 |
| X4 | `FND-04` Flexible Server tier + configured `max_connections` | Aditya | `FND-06`, `FND-08`, all pooler configuration | Aditya, Aman | **D2 · Fri 31 Jul** | A Burstable tier disables the built-in PgBouncer and forces session-mode pooling, which leaks `app.org_id` across recycled backends. Helix cannot share such a server at all |
| X5 | `FND-04` `azure.extensions` allowlist raised for `vector, ltree, citext, pgcrypto, btree_gin, pg_trgm` | Aditya | `FND-06`, `FND-07` | Aditya, Aman | **D1 · Thu 30 Jul** *(file it; the change window is external lead time)* | No `ltree`, no `scope_path`; no `vector`, no pgvector serving. This is a server-parameter change on a server AgentCore also runs on |
| X6 | `FND-05` `/platform/v1` OpenAPI frozen as `contract.lock.json` + Prism mock on `:8107` | Aditya | `ATLAS`, `GRAPH`, `DECO`, `FE`, `AUTO` — all Sprint 1 starts | Aman, Pranjal, Basu | **D7 · Fri 7 Aug** | Three of five developers idle for the first week of Sprint 1. Fifteen engineer-days lost from a budget with six |
| X7 | `FND-06` `platform_` namespace, four roles, `FORCE RLS`, nine CI tests, `alembic_version_platform`, lock `770311` | Aditya | `PLAT` everything; `FND-08`'s cross-namespace conformance run | Aditya, Aman | **D9 · Tue 11 Aug** | No control-plane table can be created. The nine CI tests must land **before** the things they guard, or they are tests written to pass |
| X8 | `FND-07` Helix pack executes clean; `helix_` prefix rewrite complete; `span_id`, `workload_class`, `produced_under_platform_version` added | Aman | `ATLAS`, `CONN`, `GRAPH`, `LIFE` — every Helix table | Aman, Basu, Pranjal | **D7 · Fri 7 Aug** | No Helix track can persist a row. All three of those columns are un-retrofittable for historical attribution |
| X9 | `FND-08` Helix Alembic lineage: `alembic_version_helix`, `helix_include_object` allow-list, lock `880412`, private `MetaData()` on a 2.0 `DeclarativeBase`, `sqlmodel` absent from `pyproject.toml` | Aman | every Helix migration in every track | all | **D8 · Mon 10 Aug** | A generated script writes `op.drop_table()` for foreign tables. AgentCore's filter fails loudly; Helix's fails **quietly** |
| X10 | `FND-09` `@pwc/design-tokens` published in **px, never rem** (AgentCore's `html` sets `font-size: 14.5px`); `--datatype-*`, `--jse-*`, `--node-*`, `--status-*` and the AG Grid theme excluded, CI-gated | Pranjal | every screen in every track | all | **D5 · Wed 5 Aug** | Screens are built on tokens that change under them. A rem-based scale silently rescales all of AgentCore |
| X11 | `FND-09` local nginx origin on `:80` proxying `/`, `/app/`, `/helix/`, `/platform/v1/`, `/api/`, `/helix/api/` | Pranjal | all frontend work; the demo's Act 0 | all | **D5 · Wed 5 Aug** | Three Vite servers on three ports produce a login that does not carry across products |
| X12 | `FND-10` `NavItem[]` route registry replacing the 791-line `sideBarFolderButtons`; `rootVisiblePermissions` retired | Pranjal | `FE`, `PLAT` admin screens, `AUTO` catalogue screens | Pranjal, Aditya | **D7 · Fri 7 Aug** | Two divergent authorisation models coexist — root sees six sidebar items while `ProtectedPermissionRoute` grants it every route |
| X13 | `FND-13` G1 per-subject authorisation matrix over a **production restore** | Aditya + Basu | `DECO` shadow authorisation and every later AgentCore change | Basu | **D7 · Fri 7 Aug** | Non-regression becomes an assertion instead of evidence. A role×permission matrix is blind to scope and to binding divergence |
| X14 | `FND-13` G2 endpoint reachability **plus returned id-set diff**, G3 recorded request/response pairs | Basu | `DECO` writer flip, `PLAT` facade | Basu, Aditya | **D7 · Fri 7 Aug** | A handler returning `200 []` because its permission list collapsed passes a status-code assertion perfectly |
| X15 | `PLAT` identity, `platform_role_bindings` with all four structural triggers, `/me/capabilities` **against the real namespace** | Aditya | `FE` 48px chrome scope switcher; every route guard in every product | Pranjal, all | **D13 · Mon 17 Aug** | Screens ship against the mock's answers and are never proved against RLS, triggers, or SQLSTATE `28000` |
| X16 | `PLAT` approval engine: role-queue routing, claim/release/timeout, `bound_to` digest binding, staleness invalidation, `CHECK (approver_user_id <> actor_user_id)` | Aditya | `LIFE` promotion gates; `CONN` connection approval; `GRAPH` type-registry approval; `AUTO` plan approval | Aman, Basu, Pranjal | **D17 · Fri 21 Aug** | Four workstreams stub their own approval, and the programme ships four approval models — which is exactly what AgentCore already has and what this programme exists to remove |
| X17 | `PLAT` `platform_connections` created with **both** `id uuid PRIMARY KEY` and `UNIQUE (org_id, id)` | Aditya | `CONN` — ten Pulse tables carry `FOREIGN KEY (org_id, connection_id) REFERENCES platform_connections (org_id, id) ON DELETE CASCADE` | Basu | **D18 · Mon 24 Aug** | Basu cannot create a single Pulse table. This is the one genuine cross-lineage ordering constraint in the programme |
| X18 | `PLAT` `platform_model_groups` + `platform_model_endpoints`, with `model_registry.org_id` made `NOT NULL` first | Aditya | `AUTO` Catalogue Hub and task-slot mapping; `DECO` catalogue expand step; `LIFE` manifest model pinning | Pranjal, Basu, Aman | **D19 · Tue 25 Aug** | The canvas dropdown cannot be repointed, so demo checklist row 4 fails |
| X19 | `PLAT` dual verifier shipped as a **pure no-op release** (RS256/JWKS with `audience="agentcore"` first, HS256 fallback behind `LEGACY_HS256_ACCEPT`) | Aditya | `PLAT` control-plane minting; `GATE` client-credentials token for the canvas nodes | Aditya, Pranjal | **D20 · Wed 26 Aug** | Reversing this order 401s **every request in the product**. `jwt.decode` at `services/auth/utils.py:177` passes no `audience=` |
| X20 | `PLAT` service accounts + `POST /platform/v1/oauth/token` client-credentials grant | Aditya | `GATE` canvas nodes; `GATE` Consumer Registry | Pranjal | **D22 · Fri 28 Aug** | The canvas node has no way to authenticate that is not a user token, and a user token on a machine path is the thing the design forbids |
| X21 | `DECO` `_ensure_langfuse_org_admin_binding` decoupled at **all four** call sites (`add_user` once, `update_user` twice, plus the create path) | Basu | `PLAT` `POST /api/v1/users/` facade | Aditya | **D15 · Wed 19 Aug** | Decoupling only the create path leaves two consistency models for one side effect, which is worse than either alone |
| X22 | `DECO` `DEPT_ADMIN_FROM_BINDINGS` + `department.admin_user_id` made NULLABLE | Basu | `PLAT` `POST /platform/v1/orgs/{org}/workspaces` enabled | Aditya | **D14 · Tue 18 Aug** | `_resolve_department_admin_user_id` raises `400 "No department admin configured"`. The first workspace created without an admin wedges the outbox consumer on a poison message with no approval path at all |
| X23 | `DECO` `hard_delete.py`'s three runtime `SQLModel.metadata` scans replaced with checked-in explicit lists (shipped in `FND-03`) | Basu | `PLAT` adding `user.org_id` | Aditya | **D7 · Fri 7 Aug** | The instant `user.org_id` exists, `hard_delete_organization` issues `DELETE FROM "user" WHERE org_id = :org` — unconditionally, bypassing `delete_member_users` and `skip_user_ids`, deleting the acting operator's own row |
| X24 | `GRAPH` type registry + typed edge vocabulary + `type_constraints` | Pranjal | `ATLAS` structured editors and conformance surfacing; `LIFE` conformance gate | Aman | **D17 · Fri 21 Aug** | The conformance gate has nothing to check against, so the promotion gate reports render empty and demo checklist row 11 is theatre |
| X25 | `GRAPH` executable Decision Rule schema | Pranjal | `ATLAS` Business Rule structured editor; `GATE` `HelixGovernedDecision` node | Aman, Pranjal | **D17 · Fri 21 Aug** | The tolerance the entire demo turns on has no schema to be edited in |
| X26 | `ATLAS` bitemporal `helix_concepts` / `helix_edges` with `effective_from/to` + `recorded_from/to`, and the seed + edge-walk serving path on pgvector | Aman | `GATE` retrieval behind the PEP; `LIFE` manifest `lake_tree_ref` | Pranjal, Aman | **D17 · Fri 21 Aug** | There is nothing to serve. Bitemporality is not retrofittable — rows written before the columns exist are permanently unattributable |
| X27 | `CONN` connection lifecycle: create → approve → test → active, with `permitted_operations text[] NOT NULL DEFAULT '{select}'` | Basu | `AUTO` Composer compile source binding; demo Act 2 step 10 | Pranjal | **D21 · Thu 27 Aug** | No source, no lake, no demo |
| X28 | `AUTO` staged compile EXTRACT → RECONCILE → MEDIATE → UNIFY producing real concepts | Pranjal | `ATLAS` Workbench has content to curate; `LIFE` has a version to promote | Aman | **D22 · Fri 28 Aug** | Atlas and Release demo against fixtures, which a partner will notice |
| X29 | `LIFE` `Promote()` state machine reaching `PROMOTED`, with `manifest_digest` over a stored diffable manifest | Aman | `GATE` grant issuance against a Prod product version | Pranjal | **D24 · Tue 1 Sep** | There is no Prod version to grant against. Demo Acts 4 and 5 both fail |
| X30 | `GATE` grant + one PEP with masking, row filters, stage pinning and revocation | Pranjal | `GATE` canvas nodes; Copilot consumption | Pranjal | **D25 · Wed 2 Sep** | Two consumers cannot be shown reading one product through different policies, which is the second half of the thesis |
| X31 | `GATE` `HelixContextQuery` + extended `HumanApprovalComponent` with `trigger_mode = "Governed (Helix)"` | Pranjal | the demo's closing act | all | **D26 · Thu 3 Sep** | The demo has no ending. This is the last task on the critical path and it has one day of float |
| X32 | `FND-15` cold-start rehearsal: the full thread twice from `docker compose up`, unattended | all | the demo itself | all | **D26 · Thu 3 Sep** | The programme discovers on Friday morning what it could have discovered on Thursday |
| X33 | `PLAT` `platform_` `SELECT`-only allow-list granted to product roles, with RLS policies admitting those roles under `org_id = platform_current_org()` | Aditya | `DECO` L2 direct reads; `CONN` and `ATLAS` direct catalogue reads | Basu, Aman | **D20 · Wed 26 Aug** | A grant without a matching policy returns **zero rows** and presents as missing data, which is the hardest failure in this design to diagnose |
| X34 | `DECO` `SELECT set_config('app.org_id', $1, true)` per request transaction | Basu | AgentCore's L2 direct reads of `platform_` catalogues | Basu | **D31 · Thu 10 Sep** *(Sprint 3 — deliberately after the demo)* | Nothing before the demo. AgentCore reads the catalogue over L3 HTTP until this lands, which is the ruled behaviour, not a workaround |
| X35 | `FND-14` `agentcore/scripts/keyvault_master.env` rotation — **owned by the AgentCore team, not this programme** | AgentCore team | any Helix or platform work touching Azure Key Vault | Aditya | **D7 · Fri 7 Aug** | 27 real secret values across 18 commits since 14 Mar 2026, including the HS256 signing key that also seeds the Fernet credential-encryption derivation. **Rotation must precede deletion.** Track it; do not absorb it |

### 5.3 Dependencies that look real and are not — do not build a gate for these

| Non-dependency | Why authors keep asserting it | The truth |
|---|---|---|
| "Helix needs `mcp-service`" | It moves to `platform/services/` in Sprint 0 | Helix does **not** consume `mcp-service` before P3. The move is catalogue co-location and drift removal only |
| "The catalogues need an outbox and a reconciliation loop" | It was true under three databases | Superseded. The catalogues are **physically unified**; both products hold real foreign keys into one table. No epoch, no outbox, no reconciliation |
| "L2 projection tables must be built per product" | Earlier editions of 07 §9 said so | The five `cp_*` projection tables are **deleted from the plan**. L2 is a direct SQL read of `platform_` rows in the same database |
| "Helix must wait for AgentCore's contract phase" | Drops feel like blockers | Contract is the **last** step and only for AgentCore's own tables. Helix's foreign keys point at `platform_` parents, which exist from Sprint 2 |
| "AgentCore's `organization` / `department` / `user` projections go away" | They are described near the L2 discussion | They are **not** L2 and they stay. 61 AgentCore tables carry `org_id` and ~66 FK columns point at `user.id` — a referential-integrity reason, not a caching one |
| "The Anti-Pattern Shield reuses `guardrails-service`" | Both are called guardrails | `helix_shield_rulesets.lake_id` is `NOT NULL` and its rules compile from `Anti-Pattern` concepts in the ontology. AgentCore has no lakes, no ontology, no concepts. **Zero reuse** |

---

## 6 · The critical path

### 6.1 The chain, task by task

The longest chain that must complete before the demo can be given. Durations are engineer-days of work on the chain itself, not calendar elapsed.

| Step | Task | Owner | Days | Earliest start | Earliest finish |
|---:|---|---|---:|---|---|
| 1 | `FND-01` monorepo, ports registry, `.github` hoist, two `git mv` | Basu | 2.0 | D1 · 30 Jul | D2 · 31 Jul |
| 2 | `FND-05` `/platform/v1` OpenAPI frozen + Prism mock + `contract.lock.json` | Aditya | 3.0 | D3 · 3 Aug | D5 · 5 Aug |
| 3 | `FND-06` `platform_` namespace, roles, `FORCE RLS`, nine CI tests, lineage | Aditya | 3.5 | D5 · 5 Aug | D9 · 11 Aug |
| 4 | `PLAT` identity, `platform_role_bindings` + four triggers, `/me/capabilities` | Aditya | 5.0 | D9 · 11 Aug | D13 · 17 Aug |
| 5 | `PLAT` approval engine, role-queue routing, digest binding, staleness | Aditya | 4.0 | D14 · 18 Aug | D17 · 21 Aug |
| 6 | `LIFE` `Promote()` six-state machine + `manifest_digest` | Aman | 4.0 | D18 · 24 Aug | D21 · 27 Aug |
| 7 | `LIFE` gate reports — conformance, evaluation certificate, coverage | Aman | 2.5 | D22 · 28 Aug | D24 · 1 Sep |
| 8 | `GATE` grant + one PEP + Consumer Registry | Pranjal | 3.0 | D23 · 31 Aug | D25 · 2 Sep |
| 9 | `GATE` `HelixContextQuery` + extended `HumanApprovalComponent` | Pranjal | 1.5 | D25 · 2 Sep | D26 · 3 Sep |
| 10 | `FND-15` cold-start rehearsal, thread run twice unattended | all | 0.5 | D26 · 3 Sep | D26 · 3 Sep |
| | **Chain total** | | **29.0** | **D1 · 30 Jul** | **D26 · 3 Sep** |

**Duration 29.0 engineer-days of chained work, occupying 26 of the 27 working days available before the demo. Total slack: 1.0 working day.**

That slack is not a buffer. It is the rounding error on a chain of ten estimates.

### 6.2 The arithmetic that produced that number, stated openly

The naïve chain — before the contract-first unlock and before two deliberate compressions — is longer than the calendar:

```
  FND-01  monorepo                                       2.0
  FND-05  contract + mock                                3.0
  FND-06  platform_ namespace                            3.5
  PLAT    identity + bindings + /me/capabilities         5.0
  PLAT    approval engine                                4.0
  PLAT    catalogue unification (platform_connections)   3.0
  CONN    connection lifecycle                           3.0
  AUTO    staged compile                                 3.0
  ATLAS   Workbench + structured editors                 3.0
  LIFE    promotion state machine                        4.0
  LIFE    gate reports                                   2.5
  GATE    grant + PEP                                    3.0
  GATE    four canvas nodes                              3.0
  FND-15  rehearsal                                      0.5
                                                       ─────
  NAÏVE CHAIN                                           42.5 engineer-days
  Working days available before the demo                27.0
  OVERRUN                                              −15.5 days
```

Three interventions close the gap, and each is a real decision with a real cost:

1. **Contract-first (−9.0).** `CONN`, `AUTO` and `ATLAS` do not wait for the control plane's implementation, only for its contract. Their chain segments run **in parallel with** PLAT's Sprint 1 rather than after it, against the Prism mock. This removes `CONN`, `AUTO` and `ATLAS` from the chain entirely — they become parallel feeders that must merely *finish* by D22, not *start* after D17. **Cost:** three workstreams are proved against a mock until Gate B, and the mock proves nothing about RLS, triggers or token behaviour.
2. **`platform_connections` lands inside `FND-06`, not in Sprint 2 (−3.0).** The catalogue table shells — `platform_connections`, `platform_model_groups`, `platform_model_endpoints`, `platform_mcp_servers`, each carrying both `id uuid PRIMARY KEY` and `UNIQUE (org_id, id)` — are created **empty** in Sprint 0 as part of the namespace, so Basu's ten Pulse foreign keys have a parent from D9. Only the **backfill and the writer flip** wait for Sprint 2. **Cost:** an empty table exists for two weeks with no writer, which CI must assert is intentional rather than a mistake.
3. **The demo ships two canvas nodes, not four (−1.5).** `HelixContextQuery` and the extended `HumanApprovalComponent` are the demo. `HelixGovernedDecision` and `HelixLedgerWrite` move to Sprint 3. **Cost:** the demo shows governed *context* changing an agent's behaviour, not a governed *decision verdict*. That is still the thesis, and the empty `business_rules` table still carries it. **This is a scope cut and it is recorded as one.**

```
  42.5  naïve chain
  −9.0  contract-first parallelisation
  −3.0  catalogue shells land in Sprint 0
  −1.5  two canvas nodes instead of four
  ─────
  29.0  chained days
  27.0  working days available (D1 to D27, demo on D27, chain must finish D26)
   1.0  SLACK
```

### 6.3 The near-critical chains — one day behind, and they will bite

Three chains sit within two days of critical. A slip on any of them promotes it to critical and consumes the one day of slack.

| Chain | Float | Fails if |
|---|---:|---|
| `FND-01` → `FND-09` tokens + nginx → `FND-10` shell + picker → `FE` 48px chrome → every screen | 1.5 d | Design-token rulings arrive late. The PwC orange is an **external** decision with no engineering lever, and `--datatype-*` / `--jse-*` / AG Grid exclusions must be right first time |
| `FND-02` soak → `FND-13` G1/G2/G3 baseline → `DECO` shadow authorisation → `DECO` writer flip → demo checklist row 3 | 2.0 d | The G1 matrix cannot be built because no production restore is available. **A restore is a prerequisite, not a test artefact, and nobody currently owns providing it** |
| `FND-07` pack executable → `FND-08` Helix lineage → `ATLAS` bitemporal → `ATLAS` Workbench → demo Act 3 | 2.0 d | The 189/191/48 data-model ruling has not been signed. Nothing can safely persist until it is, and the rework cost grows with row volume, not with elapsed days |

### 6.4 The two things that can consume the entire slack in one morning

- **`FND-04` returns the wrong answer.** If AgentCore connects to production as the Flexible Server administrator — and the only checked-in evidence, `scripts/keyvault_master.env:6`, names username `postgres` — then remediation is 1–3 engineer-days *inside Sprint 0*: create `agentcore_app` as `LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEROLE NOCREATEDB`, transfer ownership of the 69 existing tables, repoint the connection string, and install the `ddl_command_end` event trigger that rejects a prefixed table name created by the wrong role. **This is why `FND-04` runs on day 1 and not day 5.**
- **`FND-02`'s soak is cut short.** The filter is a no-op while no foreign table exists, so the temptation to declare it soaked after a day is strong. It must be in production across at least one real restart cycle before `FND-06` creates the first `platform_` table. If Gate A cannot show that restart, `FND-06` slips to Sprint 1 and the whole chain moves right by two days — which is more slack than exists.

---

## 7 · The honest burn-down

### 7.1 What is actually available

```
  34 working days  ×  5 developers                              =  170.0 engineer-days
  − Sprint 0 (7 d × 5), which produces foundation, not features =  − 35.0
  ───────────────────────────────────────────────────────────────────────────
    Nominal feature capacity, Sprints 1–3                       =  135.0
  − weekly integration checkpoint (0.25 d × 5 people × 5 weeks)  =  −  6.25
  − three phase-gate reviews (0.5 d × 5 people × 3)              =  −  7.5
  − demo rehearsal and dry run, Thu 3 Sep (1.0 d × 5)            =  −  5.0
  ───────────────────────────────────────────────────────────────────────────
    NET CONSTRUCTION CAPACITY, Sprints 1–3                      =  116.25 engineer-days
```

Sprint 0's 35 days are not wasted — roughly 32 of them (35 minus Ather's 3-day ramp) are P0 spine work: the executable schema, the `platform_` namespace, the tenancy conformance suite, the contract, the tokens, the shell. So the honest **total P0-applicable output** of the programme is:

```
  32.0  Sprint 0 spine output
+ 116.25  Sprints 1–3 construction
  ──────
  148.25 engineer-days of P0-applicable output
```

### 7.2 What is being asked for

| Demand | Quantity | Source |
|---|---:|---|
| Screens specified | 223 | `16_…§6` — 8 exist · 32 partial · **183 net-new** |
| P0 screens | 39 | same |
| P1 screens | 90 | same |
| New tables — platform namespace | ~54 | `07 §3.3` recount |
| New tables — Helix namespace | ~61 | same |
| New tables total | **~115** | AgentCore's ~67 already exist |
| AgentCore live surgery | 7 phases, ~20 revisions with backfills, 3 regression harnesses, 8 named flags | `07 §6` |
| Integration layer | 4 canvas nodes, 1 PEP, `pcp-client` × 2 languages, 3 frontends on shared tokens | `07 §7.5`, `clarifications2.0` Part 4 |

### 7.3 The arithmetic, done in the open

The programme's own sizing puts **P0 alone at 350–500 engineer-days** (`05 §8.2`), against a plan of record that funded 106. That figure was produced without assuming AI-assisted development. The brief for this plan rules that estimates assume Claude Code or Codex, that **UI scaffolding compresses 3–5×**, and that **schema design, expand-contract migration against a live production database, cross-product integration and test authoring do not**. Applying that ruling honestly rather than uniformly:

```
  P0 as sized, uncompressed                                350 – 500 engineer-days

  Split by compressibility (P0 is roughly half UI, half spine):
    UI and screen construction        ≈ 50%   175 – 250 d   ÷ 4   =  44 –  63 d
    Schema, tenancy, RLS, migrations  ≈ 20%    70 – 100 d   ÷ 1.3 =  54 –  77 d
    Approval engine, tokens, sessions ≈ 15%    53 –  75 d   ÷ 2   =  27 –  38 d
    AgentCore expand-contract surgery ≈  8%    28 –  40 d   ÷ 1.0 =  28 –  40 d
    Test authoring and harnesses      ≈  7%    25 –  35 d   ÷ 1.3 =  19 –  27 d
                                                                    ───────────
  P0, COMPRESSED                                            172 – 245 engineer-days

  Available, P0-applicable                                        148.25
                                                                    ───────────
  DEFICIT                                                    −24 to −97 days
                                                             (−14% to −40%)
```

**P0 does not fit. Not at the optimistic end, not at the pessimistic end.** The best case is a 24-day shortfall — one developer for five working weeks. The worst case is 97 days, which is nearly three developers for the whole programme.

### 7.4 Which priority bands fit — the answer, plainly

**The working hypothesis in circulation is that P0 + P1 = 129 screens fits. It does not, and it is not close.**

| Band | Screens | Fits? | Evidence |
|---|---:|---|---|
| **The golden thread** — the ~35 screens of §2.1 plus the spine beneath them | ~35 | **Yes, with ~1 day of slack** | §6.1's chain finishes D26 of 27 |
| **P0 · Trust Foundations** | 39 | **No — 14% to 40% short** | §7.3 |
| **P0 + P1** | 129 | **No — not by a factor of two.** P1 is 90 further screens including Release's 24 and Atlas's 23, the two largest functional builds in the product | `05 §8.2`, `16 §6` |
| **P2, P3** | 94 | Out of scope at any reading | — |

To be explicit about what a 148-day budget buys: **the golden thread, the spine beneath it, and roughly 60–75% of P0's remaining screens — with P1 at zero.** Anyone reading this plan as "we deliver P0 and P1 by 15 September" is reading it wrong, and the arithmetic above is the reason.

### 7.5 What is proposed to be cut, and what must not be

Because a deficit stated without a cut list is a deficit stated for someone else to resolve.

**Cut from the 15 September scope, explicitly:**

| Cut | Days recovered | Consequence |
|---|---:|---|
| `HelixGovernedDecision` and `HelixLedgerWrite` canvas nodes → Sprint 3 stretch | 1.5 | The demo shows governed *context*, not a governed *verdict* |
| Pulse capture tiers T1 (log-based CDC), T3 (webhooks), T5 (snapshot diff), T6 (document events) — ship T2 and T4 only | 8.0 | Two of six tiers. Each connection must display its actual tier, never a claimed one |
| Atlas: 16 of 23 screens | 12.0 | Workbench, Business Glossary Face, three structured editors, Steward Review Queue and Provenance Panel ship. Bulk ops, CSV round-trip, certification manager, quality scorecards, AI curation assist do not |
| Release: 17 of 24 screens | 14.0 | Wizard, Run Detail, three Gate Reports, Publish Product Flow and Rollback Console ship. Freeze windows, canary, deprecation manager, dossier viewer do not |
| Marketplace and Context Packs entirely | 6.0 | P2/P3 anyway. Late and separable |
| Learning Loop entirely | 5.0 | P2. It is the workstream most likely to be cut and the one carrying the compounding story — say so when cutting it |
| Recertification campaigns, delegation, handover queue | 4.0 | P1/P2 governance depth. The floors survive; the campaigns do not |
| SCIM provisioning and group→binding mapping | 3.0 | P0 in the inventory. Bindings are created by hand until it lands |
| **Total recovered** | **53.5** | |

That closes the optimistic-end deficit (−24) with 29 days to spare and closes roughly half of the pessimistic-end deficit (−97). **It does not close the pessimistic case, and no cut list of defensible size does.**

**Must not be cut, at any price, because none of it is retrofittable:**

- `FORCE ROW LEVEL SECURITY`, `helix_current_org()` / `platform_current_org()` failing closed on SQLSTATE `28000`, and composite `(org_id, id)` foreign keys. Partial tenancy is worse than none, because it looks configured while being void.
- Bitemporality on concepts and edges — `effective_from/to` plus `recorded_from/to`. Rows written before the columns exist are permanently unattributable.
- `span_id`, `workload_class` and `produced_under_platform_version` in the baseline migration. Same reason.
- The hash chain on `helix_ledger_entries`, and its INSERT-only enforcement through revoked privileges **and** a refusing trigger.
- Maker ≠ checker in the database, one live binding per person, and the immutability of a resolved approval.
- The four single-database conditions and their nine CI tests, landed **before** the things they guard exist.
- G1, G2 and G3 against a production restore. Without them, "no regressions" is an assertion, not evidence.

### 7.6 The three options, priced

Presented as arithmetic so leadership chooses rather than discovers.

| Option | What it means | Cost | Recommendation |
|---|---|---|---|
| **A · Extend** | Add three sprints (Wed 16 Sep – Fri 30 Oct 2026, ~30 working days × 5) | **+150 engineer-days.** Closes the pessimistic case with 53 days of margin and delivers P0 complete plus roughly a third of P1 | **Preferred.** It is the only option that delivers what the documents specify |
| **B · Cut** | Ship the golden thread plus ~60–75% of P0 by 15 September; re-label the outcome | **0 days.** Delivers a demonstrable, coherent, non-regressive slice on a spine everything else builds on. **Re-label "Deployment to production" as *internal pilot*** — against 4–6% of the specified product, the current label is a naming problem that downstream activities key off | **Acceptable, and it is what this plan assumes unless told otherwise.** §7.5 is the cut list |
| **C · Add people** | Two more engineers: a frontend / design-system lead and a platform / infrastructure engineer | **+68 gross engineer-days, −10 to −15 in ramp and supervision, ≈ +53 net.** Both roles are named as unstaffed in `05 §8.1` | **Only in combination with A.** Adding people on 30 July to a 34-day programme with a Sprint 0 that is already serial recovers less than it costs; adding them for an extended run recovers fully |

**Not defensible: leaving both the allocation and the label as they are.**

---

## 8 · The workstream register

**These prefixes are binding.** Every task id in every document of this plan is `<PREFIX>-<nn>`, and every cross-reference uses these ids. No author may invent a prefix.

| Prefix | Workstream | Owner | Sprints | Days | Document |
|---|---|---|---|---:|---|
| **FND** | **Sprint 0 foundation** — monorepo, ports, `.github` hoist, two microservice moves, AgentCore `include_object` and Gate 0 boot repairs, production database facts, `/platform/v1` contract + mock, `platform_` namespace, Helix schema pack + prefix rewrite + lineage, tenancy conformance suite, design tokens, three-frontend scaffold, nginx origin, shell + product picker, G1/G2/G3 baseline, dev compose | **all five** | 0 | **35.0** | **this document, §10** |
| **PLAT** | **Platform Control Plane** — `platform_` tables, four roles, `FORCE RLS`, `ltree` scope tree, persons and org identities, `platform_role_bindings` with all four structural triggers, the namespaced action catalogue, `/me/capabilities`, the approval engine, sessions and RS256 token issuance, secrets with per-org KEKs, entitlements, the unified catalogues, the ledger spine, the outbox, `pcp-client`, and the ~36-screen shared administration surface | **Aditya**<br>*(+ Ather, S1)* | 1–3 | **27.0**<br>*+10.0 Ather* | `01_PLAT_Platform_Control_Plane.md` |
| **DECO** | **AgentCore decoupling surgery** — the expand-contract migration in seven phases: microservice relocation, shadow authorisation at `get_permissions_for_role`, the writer flip and the `POST /api/v1/users/` facade, Langfuse decoupling at all four call sites, the dual verifier and token cutover, the catalogue expand/flip/contract, `set_config` org context, and non-regression evidence at every flag position | **Basu** | 1, 3 | **13.0** | `02_DECO_AgentCore_Decoupling.md` |
| **CONN** | **Context Connect & Context Pulse** — the connector SPI (`manifest / auth / test() / discover() / profile() / read(spec) / capture() / health()`), capability flags, the sandboxed worker runtime, the PostgreSQL and generic-REST connectors, connection lifecycle and usage scoping, credential brokering, the health board, and Pulse tiers T2 and T4 with the change-event envelope, watermarks, DLQ, replay and freshness SLOs | **Basu**<br>*(+ Ather, S2–3)* | 2–3 | **14.0**<br>*+17.0 Ather* | `03_CONN_Connect_and_Pulse.md` |
| **GRAPH** | **Ontology and type system** — the approval-gated node and edge type registry with SHACL-style `type_constraints` and a pinnable registry digest, the typed edge vocabulary, source-wise sub-ontologies, the Reconciliation Agent's matchers and proposals, and the executable Decision Rule schema | **Pranjal** | 1 | **6.0** | `04_GRAPH_Ontology_and_Type_System.md` |
| **ATLAS** | **Bitemporality, retrieval and the stewardship workbench** — `effective_from/to` + `recorded_from/to` on concepts and edges, as-of resolution, the seed + edge-walk serving path on pgvector, the Atlas Workbench and Business Glossary Face, per-type structured editors with no YAML, the Steward Review Queue, change proposals with semantic diff, HITL reconciliation surfaces, the provenance panel and the document side-by-side viewer | **Aman** | 1–2 | **15.0** | `05_ATLAS_Graph_Retrieval_and_Stewardship.md` |
| **AUTO** | **Autopilot, Composer and Catalogue Hub** — BRIEF → PLAN → APPROVE → EXECUTE, the Composition Plan as a reviewable artefact with `will_not_do` and a per-item `deterministic` flag, the staged compile EXTRACT → RECONCILE → MEDIATE → UNIFY, the mediation checkpoint, session memory, and the Catalogue Hub's model registry view, task-slot routing and budgets | **Pranjal** | 2 | **6.0** | `06_AUTO_Autopilot_Composer_Catalogue.md` |
| **LIFE** | **Lifecycle, promotion, evaluation and observability** — the six-state `Promote()` machine with `REJECTED` and `ERRORED` as distinct terminals, `manifest_digest` over a stored diffable manifest, the gate matrix (conformance, evaluation certificate, coverage), the immutable release dossier, rollback as a pointer move with quarantine, the judge-based eval harness with `n` and Wilson lower bounds, the hash-chained Decision Ledger, and the content-free OTel spine | **Aman** | 2–3 | **12.0** | `07_LIFE_Lifecycle_Promotion_Assurance.md` |
| **GATE** | **Consumption Gateway, marketplace and the AgentCore integration** — grants scoped to org × product × stage × scope set with stage pinning and instant revocation, **one** Policy Enforcement Point with six controls, the fixed answer contract, the Consumer Registry, the four first-class Helix nodes on the AgentCore canvas, and the internal context exchange | **Pranjal** | 2–3 | **11.0** | `08_GATE_Consumption_and_Integration.md` |
| **FE** | **Frontend and design system** — `@pwc/design-tokens` in px, the `@pwc/ui` extraction of the 39 `components/ui/*`, `@pwc/platform-screens` as a route subtree spliced into both product routers, the 48px chrome with scope switcher, stage selector, acting-binding chip and dual-attribution stamp, the AgentCore restyle, and the Storybook + Playwright visual-regression baselines | **Pranjal**<br>*then distributed* | 0–1<br>*then in-track* | **4.0**<br>*+ in-track* | `09_FE_Design_System_and_Shell.md` |

**Total: 35.0 (FND) + 135.0 (Sprints 1–3) = 170.0 engineer-days.** The register balances to the budget exactly, which is the point at which it stops being reassuring and starts being a warning: a plan that balances to the last day has no capacity for anything it did not foresee.

### 8.1 One decision this register makes, stated so it is not discovered later

**There is no dedicated frontend owner, and 183 net-new screens are assigned to five backend engineers.** `05 §8.1` names a frontend and design-system lead as a role the plan does not staff, and the only frontend statement in the client's plan of record is a spreadsheet cell comment: *"Frontend and backend are combined into one full-stack scope — each resource delivers UI/UX and backend together for their track, per current AI-assisted (vibe-coding) development approach."*

This register **ratifies that assumption explicitly rather than inheriting it silently**, on one condition: `FE` front-loads the shared substrate — tokens, the `NavItem[]` route contract, the 48px chrome, the visual-regression baselines — into Sprint 0 and Sprint 1 under one owner, after which each track builds its own screens on it. That is the only shape that fits five people. It is recorded as decision, cost and risk in §11, and if the assumption is wrong the burn-down of §7 is optimistic by the whole UI figure.

### 8.2 Reconciliation with the previous Helix-only assignments

The plan-of-record tracks were sound. They simply did not account for AgentCore. Here is what moved and why, so nobody has to reconstruct it.

| Developer | Previous scope | Now | Why |
|---|---|---|---|
| **Aditya** | RBAC · Approval Engine · Lifecycle & environments · Consumption Gateway · Tenancy & credentials · Governance hardening | **PLAT** entire | His original scope **is** the platform control plane. Lifecycle moves to Aman because promotion gates consume eval certificates; the Gateway moves to Pranjal because the PEP sits beside the AgentCore integration. Aditya keeps token issuance, service accounts and grant *approval* |
| **Aman** | Bitemporal + graph retrieval · Context format enhancements · Atlas workbench · HITL reconciliation · Evaluations & Observability · hardening | **ATLAS** + **LIFE** | Unchanged in substance, plus the promotion pipeline — which is where his evaluation harness is consumed, and splitting the gate from the thing it gates was never defensible |
| **Basu** | Connector SDK · Connector wave · Pulse backbone · Pulse capture & freshness · Connector hardening | **DECO** first, then **CONN** | The decoupling surgery is new work created by the lifted constraint, it is on nobody else's track, and it must precede everything that claims non-regression. His connector scope survives, compressed to tiers T2 and T4 and to the PostgreSQL and REST connectors |
| **Pranjal** | Context Graph semantic core · Autopilot · Catalogue Hub · Marketplace & Use-Case Hub · Autopilot & surfaces hardening | **GRAPH** + **AUTO** + **GATE** + **FE** | Substantially unchanged. The additions are the frontend substrate — because "Platform Surfaces" was already his and the chrome *is* the platform surface — and the AgentCore-consumes-Helix integration, which is the same seam as the Catalogue Hub viewed from the other side |
| **Ather** | *did not exist in the plan of record* | ramp → **PLAT** → **CONN** | New joiner. Three days of ramp, one sprint of well-specified paired work, then the connector track where the platform contract he has just learned is the thing being consumed |

---

## 9 · Ceremony and gates

### 9.1 Daily stand-up — 09:30 IST, 12 minutes, hard stop

Not a status round. Three questions, and the third is the only one that matters.

1. What landed since yesterday, named as a task id.
2. What lands today, named as a task id.
3. **Am I blocking, or blocked by, another track?** Answered against the §5.2 register by number — "I am X17, it lands Monday" — never in prose.

Two standing rules:

- **Any dependency in §5.2 that will miss its land-by date is raised the morning it becomes known, not on the day it is due.** A land-by date missed silently costs the receiving track a day of rework on top of the day of waiting.
- **The three regression harness numbers are read aloud every Monday**: G1 divergence count, G2 divergence count, G3 divergence count. All three must read zero. A non-zero number that has been non-zero for two consecutive Mondays is a gate failure ahead of schedule and is escalated as one.

### 9.2 Weekly integration checkpoint — Thursday, 15:00 IST, 90 minutes

Five weeks: 13 Aug, 20 Aug, 27 Aug, 3 Sep (which is Gate C), 10 Sep. Budgeted at 0.25 engineer-days per person per week in §7.1.

The agenda is fixed and is a *demonstration*, never a report:

1. **`docker compose up` from cold, all ten minimum processes, on one machine.** If it does not come up, the checkpoint stops and becomes a fix session. Nothing else is discussed.
2. **The golden thread is walked as far as it currently goes**, by whoever owns the furthest-along step, on the shared environment — not on a developer's laptop, not against fixtures.
3. **The contract-conformance job's output**: the real control plane's responses diffed against `contract.lock.json`. Any divergence is resolved before the room leaves.
4. **The §5.2 register is walked top to bottom**, and every row whose land-by date falls in the next seven days is confirmed or escalated.
5. **The burn-down is redrawn** — actual days consumed against §7.1 — and the cut list of §7.5 is re-cut if it has moved.

### 9.3 The three phase gates

Each gate is demonstrated, not asserted. A criterion a reviewer cannot answer yes or no to without judgement is not a criterion and has been rewritten until it is one.

---

#### **GATE A · Foundation Closed — Friday 7 August, D7**

*Chair: architect. Duration 3 hours. All five developers present.*

| # | Exit criterion — testable |
|---:|---|
| A1 | The `CorePlatform/` tree of `clarifications2.0.md` Part 3 exists. `.github/workflows/` is at the repository root with per-product path filters, and at least one workflow has **run green** in GitHub Actions |
| A2 | `platform/services/model-service/` and `platform/services/mcp-service/` exist. `POST http://localhost:8001/v1/chat/completions` returns a completion, and one published AgentCore agent runs end to end. **This is a release blocker, not a smoke test** — `components/models/registry_model.py:4` states "No provider SDKs are imported here" and there is no fallback path anywhere |
| A3 | `deploy/ports.yaml` exists and its CI gate passes, asserting Dockerfile `EXPOSE` == Dockerfile `CMD --port` == `app/config.py` default == `ports.yaml` for all six services, **and** that every `*_service_url` in `services/settings/base.py` has a row. The two stale docstrings (guardrails documented at 8003, `rag_service_url` at 8005 with no folder behind it) are fixed |
| A4 | AgentCore's `include_object` deny-list is **in production** and has survived at least one full restart cycle. `grep -c include_object agentcore/alembic/env.py` returns ≥ 2 — it is passed in **both** `run_migrations_offline()` and `_do_run_migrations()` |
| A5 | `AGENTCORE_MANAGE_SCHEMA_ON_BOOT` gates both `create_db_and_tables()` and `run_migrations()`; **both** `command.stamp("heads")` fallbacks are deleted; `_check_schema_health` iterates `SQLModel.metadata.sorted_tables` rather than a three-entry hardcoded map; all three `hard_delete.py` runtime metadata scans are replaced with checked-in explicit lists plus a CI test that recomputes each scan and fails on an unlisted table |
| A6 | `SELECT rolname, rolsuper, rolbypassrls, rolcreaterole, rolcreatedb, pg_has_role(rolname,'azure_pg_admin','member') FROM pg_roles WHERE rolname = current_user;` has been **run against production** and its output is checked into `docs/`. If remediation was required it has shipped, including the `ddl_command_end` event trigger |
| A7 | The Flexible Server tier, its configured `max_connections`, the deployed `REDIS_CLUSTER_POLICY`, the production values of `OBS_PROVISIONING_ENABLED` and `PLATFORM_ROOT_EMAIL`, and whether AgentCore's runtime role owns the 69 tables are all **recorded as measured values**, not inferred. The connection-budget arithmetic is written down against the actual tier |
| A8 | `contract.lock.json` is committed to all three repositories, byte-identical, and the CI diff job fails on modification. The Prism mock answers every path in `07 §4` on `:8107` with the seeded fixture set |
| A9 | The Helix schema pack executes top to bottom against PostgreSQL 16 + pgvector ≥ 0.8, every `CREATE TABLE` carries the `helix_` prefix, `CREATE SCHEMA helix` and `SET search_path` are gone, and **all five `ci_*` assertion views return zero rows** |
| A10 | `span_id`, `workload_class` and `produced_under_platform_version` exist in the baseline migration. `grep -c` for each returns > 0 |
| A11 | The `platform_` namespace exists: ~54 tables, four roles, `FORCE ROW LEVEL SECURITY` on every tenant table, fail-closed `platform_current_org()`, `alembic_version_platform`, `platform_include_object`, advisory lock `770311`, and the four catalogue shells carrying both `id uuid PRIMARY KEY` and `UNIQUE (org_id, id)` |
| A12 | **AgentCore restarts and boots** against a database containing `helix_` and `platform_` tables and both foreign version tables. This is the single most important criterion at this gate, because its failure mode is production refusing to start |
| A13 | All nine single-database CI tests are green: `test_version_tables_are_distinct`, `test_agentcore_boots_with_foreign_tables`, `test_autogenerate_emits_no_foreign_drop`, `test_metadata_registries_are_disjoint`, `test_no_sqlmodel_in_helix_or_platform`, `test_grants_are_namespace_exclusive`, `test_no_role_is_privileged`, `test_force_rls_on_every_tenant_table`, `test_no_foreign_data_wrapper` |
| A14 | `alembic revision --autogenerate` in **each** of the three lineages emits no `drop_table` naming a table outside its own namespace |
| A15 | `@pwc/design-tokens` is published, expressed in **px**, and a CI gate asserts the `--datatype-*` (14 hue pairs / 28 names), `--status-*`, `--node-selected`, the 80 `--jse-*` variables and `ag-theme-shadcn.css` are byte-unchanged from baseline **in both themes** |
| A16 | `http://localhost` serves the shell; `/app` serves AgentCore; `/helix` serves Helix; one login carries across all three without a second sign-in |
| A17 | G1 (per-subject, every row of `public."user"` on a production restore), G2 (reachability plus returned id-set diff) and G3 (recorded request/response pairs, including the create-or-**reactivate** org branch with its owner reassignment) are captured and stored as the baseline |
| A18 | `agentcore/scripts/keyvault_master.env` rotation status is reported by the AgentCore team, with a named owner and a date. **Rotation precedes deletion** |

**If Gate A fails:** the failing criterion's owner gets Monday 10 August and Tuesday 11 August to close it, and **Sprint 1 starts anyway for every track not blocked by that criterion.** A4, A6, A9, A11 and A12 are the exceptions — if any of those five is red, **the affected track does not start**, because starting it means building on a premise that has not been verified. A failure of A12 stops the entire programme until it is green, without exception.

---

#### **GATE B · Spine Live — Friday 21 August, D17**

*Chair: architect. Duration 3 hours.*

| # | Exit criterion — testable |
|---:|---|
| B1 | `GET /platform/v1/me/capabilities?product=&scope_path=` answers from the **real** namespace, not the mock, and drives navigation for the P0 screen set. **A repository-wide grep of all three frontends returns zero `role ===` comparisons** |
| B2 | A user with no binding at a scope **cannot see that scope in the switcher** — omitted, not disabled, not greyed |
| B3 | `platform_role_bindings` ships all four structural triggers, each demonstrated by attempting the violation: no-self-elevation (`granted_by` must hold the grant capability at a strict ancestor scope), last-admin protection, the append-only history trigger, and revocation-enqueues-session-invalidation. Plus the partial unique index enforcing one live binding per `(org, subject, role, scope)` |
| B4 | `app.org_id` provably does not survive a pooled connection: set the context, return the connection, query on a recycled backend, and fail closed with SQLSTATE `28000` |
| B5 | The nine-surface isolation fixture passes — database rows, object-storage prefixes, vector namespaces, cache keys, queue envelopes, export bundles, ledger reads, error text and IDs, cross-org grants — **including the two-workspaces-within-one-org case**, and a valid-but-foreign ID returns the same 404 shape *and* within a bounded time delta as a nonexistent one |
| B6 | Every gated action in the P0 set routes through **one** approval engine. A maker cannot approve their own request **even through a delegate**, and the engine escalates rather than permitting |
| B7 | An approval invalidates automatically when its `bound_to` digest changes, demonstrated end to end on a real artefact |
| B8 | `POST /platform/v1/orgs/{org}/workspaces` creates a workspace that appears in **both** products without a second act, and `DEPT_ADMIN_FROM_BINDINGS` plus the `department.admin_user_id` NULLABLE migration shipped **before** it was enabled |
| B9 | `AUTHZ_SOURCE=shadow` has run against production traffic for at least three working days with a **zero** mismatch counter, and G2 proves every role and every route in `api/router.py` was exercised |
| B10 | The dual token verifier is shipped as a **pure no-op release** — RS256/JWKS with `audience="agentcore"` first, HS256 fallback behind `LEGACY_HS256_ACCEPT`, still minting HS256 without `aud`. Minting has **not** moved yet |
| B11 | An RS256 token for a deactivated user 401s within **one request**, not one cache TTL — proving both verifier branches call one shared post-decode function |
| B12 | The 48px chrome renders on every authenticated screen with scope breadcrumb, scope switcher, stage selector, ⌘K, acting-binding chip and the dual-attribution stamp. **48px, not 56px** — measured against `appHeaderComponent`'s shipped `h-[48px]` |
| B13 | Storybook plus Playwright visual-regression baselines exist for all 39 `components/ui/*` and the top 25 screens, **in both themes** (`index.html` ships `class="dark"` by default), and are green |
| B14 | `helix_concepts` and `helix_edges` carry `effective_from/to` and `recorded_from/to`, and an `as_of` query resolves to the versions then in force |
| B15 | The type registry and typed edge vocabulary exist, are approval-gated, and produce a pinnable registry digest |
| B16 | G1, G2 and G3 all read **zero** divergence at the current flag position |
| B17 | Both single-product entitlement configurations pass CI. Helix builds with the AgentCore packages **absent from the workspace entirely**, and the strings "AgentCore" and "MiCore" appear nowhere in the Helix bundle |

**If Gate B fails:** B1, B3, B4, B5, B6 and B16 are **hard stops for the tracks that consume them** — no screen may be built against an authorisation model that has not been proved, and no second tenant may exist before the isolation fixture passes. B9's mismatch counter being non-zero is not a failure to be argued past; it means the shadow window restarts. B10 failing does not stop Sprint 2, but it **does** stop the token cutover, which pushes X19 and X20 right and eats the entire critical-path slack — that is the trade, and the room decides it explicitly.

---

#### **GATE C · Demo Ready — Thursday 3 September, D26**

*Chair: delivery lead. Duration 4 hours. Deliberately one day before the demo, so a red gate has a working day of runway rather than a morning of panic.*

| # | Exit criterion — testable |
|---:|---|
| C1 | The full §2.1 click path runs **twice consecutively, unattended, from a cold `docker compose up`**, on the demo machine, in under fifteen minutes each time |
| C2 | Every one of the eighteen rows in the §2.2 checklist is green, with the owner present and able to demonstrate it |
| C3 | One AgentCore flow runs unchanged and G1/G2/G3 all read zero divergence at the demo flag position |
| C4 | The Registry Model canvas dropdown is served from `platform_model_groups` and the emitted string still parses at `build_model` `parts[2]` — proving the **id-preserving** backfill worked and no saved flow is orphaned |
| C5 | The three-way-match tolerance is changed in Helix, passes a **second-human** approval, promotes Dev → Test → Prod through real gates, and the unchanged AgentCore flow behaves differently on its next run — **with zero redeploy and zero canvas edit** |
| C6 | `HumanApprovalComponent` runs in `trigger_mode = "Governed (Helix)"` with `business_rules` **empty and hidden** |
| C7 | The Copilot answer and the Decision Ledger entry share one `ledger_id`, and the ledger row is hash-chained and INSERT-only through both revoked privileges and a refusing trigger |
| C8 | Two consumers read one Context Product through different masking policies, and the cache keyed by `(product, version, consumer-policy-hash)` proves they never share an entry |
| C9 | Every displayed evaluation figure carries its `n` and confidence interval. **A bare percentage anywhere on screen fails this gate** |
| C10 | A grant revocation fails a live consumer closed within one token lifetime, measured, not asserted |
| C11 | The demo has a **fallback recording** of the full thread, made on 3 September, and the presenter has watched it |

**If Gate C fails:** the failing act is **cut from the demo script on Thursday afternoon**, and the narrative is re-cut around what works. It is never patched on Friday morning. The demo is a proof of what exists, and a demo that requires a Friday-morning fix is a demo of something that does not exist. C1, C3 and C5 are non-negotiable — if any of those three is red, the demo is rescheduled and that is reported to the partner on Thursday, not discovered on Friday.

---

### 9.4 Programme close — Tuesday 15 September, D34

Not a gate; a handover. The deliverable is a written statement of exactly what shipped against §7.4's bands, the residual cut list of §7.5, the open questions of §11 with their current answers, and the measured burn-down against §7.1. **It is the input to the extend-or-re-plan decision of §7.6, and it is written whether or not anyone asks for it.**

---

## 10 · Definition of Done

**Applies to every task in every document of this plan, without exception and without negotiation.** A task that satisfies eight of these nine is not done; it is nearly done, which is a different and much less useful state.

1. **Code merged to the mainline**, through a pull request with at least one review from a developer who is not the author. Self-merge is permitted only for `FND-12` (Ather's ramp) because it produces no code.
2. **Migration reversible.** Every Alembic revision has a `downgrade()` that has been **executed**, not merely written — `alembic upgrade head && alembic downgrade -1 && alembic upgrade head` runs clean in CI. The only exceptions are the two contract steps in `DECO`, which are irreversible by design, are gated on a flat `pg_stat_user_tables` counter rather than a date, and are individually signed off by the architect. **Every AgentCore schema change ships its SQLModel change and its Alembic migration in the same commit** — `command.check()` raises on any diff in either direction and `service.py:305` converts that to `RuntimeError`, halting production startup.
3. **Tests green in CI**, including: the nine single-database conditions tests; the tenancy conformance suite over the nine surfaces with the intra-org case; `alembic check` clean on both an empty database and a production restore; `alembic heads` returning exactly one revision; and the task's own new tests. **A task that adds a table adds its RLS policy test in the same pull request.**
4. **Non-regression suite passing.** G1 per-subject authorisation matrix, G2 endpoint reachability plus returned id-set diff, and G3 response-shape snapshots all read **zero divergence** at every flag position the task touches. Status-code parity alone is not acceptable; `200 []` from a collapsed permission list passes a status assertion perfectly.
5. **Screen matches the design tokens.** No hex literal in any component; the Playwright visual-regression baseline is updated deliberately and reviewed, in **both** themes; the CI gate asserting `--datatype-*`, `--jse-*`, `--node-*`, `--status-*` and `ag-theme-shadcn.css` are unchanged from baseline is green; and the emitted production CSS is grepped for a known package-only class, because `tailwind.config.mjs` globs `./src/**` only and a package outside it renders **unstyled in production builds only**.
6. **Authorisation is a capability check, never a role string.** The screen resolves through `/me/capabilities`; a grep of the diff for `role ===`, `role ==` or `user.role` returns nothing new.
7. **Every error path, empty state and denial is implemented**, not deferred. Errors are `{"error":{"code","reason_code","message","retry_after_s","correlation_id"}}` — never a bare 500, never a silent empty list. A denial returns a machine-readable reason and the remediation path, and renders the **Access Denied / Insufficient Scope** screen rather than a dead end.
8. **Ledgered where it should be.** Every gated action, every approval decision, every break-glass use and every platform-operator read writes a ledger entry with its actor, its `act.sub` where one applies, its reason code and its outcome.
9. **Documented in the same pull request** — the API surface in the OpenAPI document if it changed (and `contract.lock.json` regenerated and diffed), the table in the data dictionary if one was added, the flag in the flag register with its default, its rollback and its removal condition, and one paragraph in the task's own document describing what was actually built where it differs from what was planned.

**And one rule that sits above all nine:** *every change to AgentCore uses expand-contract — add, dual-write, backfill, dual-read, prove, cut over, contract. Never a big-bang rename.* AgentCore is live and serving a customer. A task that proposes a rename, a drop or a cutover without its preceding dual-read window and its zero-valued metric is not done and is not mergeable, regardless of how well it is written.

---

## 11 · The FND workstream — Sprint 0, in full

Sprint 0 belongs to no single track, so it is specified here rather than in a track document. **Fifteen tasks, 35.0 engineer-days, Thursday 30 July to Friday 7 August.** Every task below is executable as written by a developer or a coding agent on the morning of 30 July.

---

### FND-01 · Monorepo root, ports registry, CI hoist, and the two microservice moves

| | |
|---|---|
| **Owner** | Basu |
| **Sprint** | 0 · Thu 30 Jul – Fri 7 Aug 2026 |
| **Effort** | 2.0 engineer-days |
| **Depends on** | none |
| **Blocks** | FND-05, FND-07, FND-09, FND-11, and every task in every workstream |
| **Screens** | backend only |
| **Tables** | none |

Nothing merges until this exists. The repository today is `agentcore/` with `.github` one level below the root, which is why all 31 workflow files are dormant. This task creates the `CorePlatform/` tree of `clarifications2.0.md` Part 3, hoists `.github` to the root with per-product path filters, commits `deploy/ports.yaml` with its CI gate, and executes the two microservice folder moves **while they still cost nothing** — a grep across all 31 workflow files for `src/services`, `model-service` or `mcp-service` returns zero matches today, so the move has zero CI blast radius at this exact moment and never will again.

**Subtasks**

- **FND-01.1** — Create the repository tree
  - FND-01.1.a — Create `platform/backend/`, `platform/services/`, `platform/shell/`, `helix/core/`, `helix/gateway/`, `helix/workers/`, `helix/sandbox/`, `helix/copilot/`, `helix/frontend/`, `shared/pcp-client/`, `shared/pcp-client-ts/`, `shared/design-tokens/`, `shared/db-conventions/`, `deploy/helm/`, `deploy/compose/`, `deploy/terraform/`, `docs/`. Each backend unit gets its own `pyproject.toml`, `uv.lock` and `Dockerfile` — the existing `src/services/` pattern, which is what makes partial shipping possible.
  - FND-01.1.b — Move the seven strategy documents (`00`–`07`, `User-Journey.md`, `clarifications2.0.md`, `infra_decisions.md`, `new_clarifications.md`) into `docs/`, and this implementation plan into `docs/implementation-plan/`.
  - FND-01.1.c — Add `platform/backend/pyproject.toml` with **`sqlmodel` deliberately absent**, and a comment naming condition 3 of `07 §6.2a` as the reason. Same for `helix/core/pyproject.toml`.
- **FND-01.2** — Move `model-service` and `mcp-service`
  - FND-01.2.a — `git mv agentcore/src/services/model-service platform/services/model-service`. **Commit alone.** Verify `grep -rn "agentcore\." platform/services/model-service/` returns nothing.
  - FND-01.2.b — Confirm the image name, the Container App name, the ingress, `MODEL_SERVICE_URL`, `MCP_SERVICE_URL`, port 8001/8002 and the `x-api-key` are all unchanged. **AgentCore must have no way to observe that the folder moved.**
  - FND-01.2.c — `git mv agentcore/src/services/mcp-service platform/services/mcp-service` as a **separate commit**. Do not move both in one commit — model-service is on the critical path of every AgentCore agent run and unambiguous attribution matters if something breaks.
  - FND-01.2.d — Record decision C10 explicitly in `docs/decisions.md`: all five database-backed services call `sync_packages_to_db()` at startup, writing the AgentCore-owned `package` and `product_release` tables, and the call is wrapped in `try/except` so a moved service that loses that write **fails silently**. Grant the platform role a documented, single-line, test-asserted `INSERT`/`UPDATE` exception now; move the inventory to `platform_package` at P1.
- **FND-01.3** — `deploy/ports.yaml` and its gate
  - FND-01.3.a — Write `ports.yaml` with one row per process: `agentcore-backend 7860`, `model-service 8001`, `mcp-service 8002`, `pinecone-service 8003`, `graph-rag-service 8004`, `guardrails-service 8005`, `region-gateway 8006`, `platform-api 8007`, `helix-core 8100`, `helix-gateway 8101`, `helix-workers 8102`, `helix-sandbox 8103`, `helix-copilot 8104`, `platform-mock 8107`, `agentcore-frontend 3000`, `shell 3100`, `helix-frontend 3200`, `nginx 80`.
  - FND-01.3.b — Write `.github/workflows/ports-gate.yml` asserting, for all six existing services, that Dockerfile `EXPOSE` == Dockerfile `CMD --port` == `app/config.py` `port: int` default == the `ports.yaml` row — **and** that every `*_service_url` in `agentcore/src/backend/base/agentcore/services/settings/base.py` has a matching row.
  - FND-01.3.c — Fix the two live docstring bugs in `settings/base.py`: `guardrails_service_url` is documented as `http://localhost:8003` when guardrails listens on **8005**, and `rag_service_url` is documented as `http://localhost:8005` — guardrails' actual port — for a service with no folder, no Dockerfile and no port at all.
- **FND-01.4** — Hoist CI
  - FND-01.4.a — `git mv agentcore/.github .github`.
  - FND-01.4.b — Add `paths:` filters to all 31 workflows so Helix work cannot fail an AgentCore build and vice versa: AgentCore workflows filter on `agentcore/**`, platform on `platform/**` and `shared/**`, Helix on `helix/**` and `shared/**`.
  - FND-01.4.c — Add an **import-boundary gate**: no file under `platform/` may import `agentcore.*` or `helix.*`; no file under `helix/` may import `agentcore.*`. Fail the build.
  - FND-01.4.d — Prove at least one workflow runs green in the GitHub Actions UI. A hoisted-but-never-run workflow is the same as a dormant one.

**Acceptance criteria**
- `ls CorePlatform/` shows `platform/ agentcore/ helix/ shared/ deploy/ docs/ .github/` and nothing else at the root.
- `platform/services/model-service/` and `platform/services/mcp-service/` exist; `agentcore/src/services/` contains exactly four folders.
- `grep -rn "agentcore\." platform/services/` returns zero lines.
- `grep -rn "sqlmodel" platform/backend/pyproject.toml helix/core/pyproject.toml` returns zero lines.
- The ports gate workflow has run and passed in GitHub Actions, and its run URL is recorded in the pull request.
- The import-boundary gate fails a deliberately-introduced `from agentcore.services import x` in `platform/backend/app/` and passes with it removed.

**Smoke tests**
```bash
# 1 · the moved services still build and run on their original ports
cd platform/services/model-service && docker build -t ms:fnd01 . && \
  docker run -d -p 8001:8001 --name ms ms:fnd01
curl -sf -X POST http://localhost:8001/v1/chat/completions \
  -H 'x-api-key: '"$MODEL_SERVICE_API_KEY" \
  -H 'content-type: application/json' \
  -d '{"model":"<a registry uuid>","messages":[{"role":"user","content":"ping"}]}' \
  | jq -e '.choices[0].message.content' && echo "PASS: inference reachable after move"

# 2 · the ports gate agrees with the code, three ways, for all six services
for s in model-service:8001 mcp-service:8002 pinecone-service:8003 \
         graph-rag-service:8004 guardrails-service:8005 region-gateway:8006; do
  n=${s%%:*}; p=${s##*:}
  d=$(find . -path "*/$n/Dockerfile" | head -1)
  grep -q "EXPOSE $p" "$d" && grep -q -- "--port.*$p" "$d" \
    && grep -q "$p" "$(dirname "$d")/app/config.py" \
    && grep -q "$n" deploy/ports.yaml \
    && echo "PASS $n=$p" || echo "FAIL $n"
done
# PASS on all six lines. Any FAIL blocks the gate.

# 3 · CI is genuinely on
gh run list --limit 5 --json name,conclusion,path \
  | jq -e '.[] | select(.conclusion=="success")' && echo "PASS: a workflow ran green"
```

**Done when** — the repository has one root, CI runs from it, `deploy/ports.yaml` is enforced by a green gate, and `model-service` answers an inference request from its new folder on port 8001.

---

### FND-02 · AgentCore `include_object` deny-list — shipped alone, then soaked

| | |
|---|---|
| **Owner** | Basu |
| **Sprint** | 0 · Thu 30 Jul – Mon 3 Aug 2026 |
| **Effort** | 1.0 engineer-day |
| **Depends on** | none — this may start before FND-01 and should |
| **Blocks** | FND-06 (X2), and therefore every `platform_` and `helix_` table in the programme |
| **Screens** | backend only |
| **Tables** | none |

The single lowest-risk, highest-value change in the entire programme, and the one that must ship first and alone. Verified: `grep -c include_object agentcore/src/backend/base/agentcore/alembic/env.py` returns **0**. `command.check()` is called at `services/database/service.py:284`, `:301` and `:360`, and `_run_migrations` converts any diff into `RuntimeError("There's a mismatch between the models and the database.")` at `:305`, **halting production startup**. The first boot after any `helix_` or `platform_` table exists sees roughly 115 unrecognised tables and AgentCore does not start. The filter is a pure no-op while no foreign table exists — nothing in the database starts with either prefix today — so it carries no behavioural risk at all, which is exactly why it ships on its own and soaks before anything else begins.

**Subtasks**

- **FND-02.1** — Write the deny-list filter
  - FND-02.1.a — Add `_FOREIGN_PREFIXES = ("helix_", "platform_")` and `_FOREIGN_VERSION_TABLES = {"alembic_version_platform", "alembic_version_helix"}` to `alembic/env.py`.
  - FND-02.1.b — Implement `agentcore_include_object(obj, name, type_, reflected, compare_to)` returning `False` for anything whose owning table name is in `_FOREIGN_VERSION_TABLES` or starts with a foreign prefix, and folding in the existing `LEGACY_RETAINED_OBJECTS` set. **Deny-list polarity is deliberate and load-bearing**: AgentCore's table set is open and unprefixed, so every future AgentCore table is included automatically with no filter edit, ever.
  - FND-02.1.c — Handle non-table objects: for indexes, constraints, columns and unique constraints, resolve the owning table via `getattr(getattr(obj, "table", None), "name", "")`. A filter that only inspects `type_ == "table"` lets a foreign index through.
- **FND-02.2** — Install it in **both** configure sites
  - FND-02.2.a — Pass `include_object=agentcore_include_object` in `run_migrations_offline()` (≈ line 62).
  - FND-02.2.b — Pass it again in `_do_run_migrations()` (≈ line 87). The file configures each separately; **a filter installed in only one of them is a filter that works until somebody runs offline mode.**
  - FND-02.2.c — Do not touch `version_table`. AgentCore keeps Alembic's default `alembic_version`, and that is condition 1 working correctly rather than an omission. Set `version_table_schema="public"` explicitly so a future `search_path` change cannot relocate it.
- **FND-02.3** — Prove it, in CI, before it ships
  - FND-02.3.a — Write `test_agentcore_boots_with_foreign_tables`: create `helix_probe`, `platform_probe` and `alembic_version_helix` in a test database, then assert `command.check(cfg)` does **not** raise.
  - FND-02.3.b — Write `test_autogenerate_emits_no_foreign_drop`: run `alembic revision --autogenerate` with the same foreign tables present and assert the generated script contains no `drop_table` naming any of them.
  - FND-02.3.c — Assert the reverse holds: a genuinely missing AgentCore table **is** still reported, so the filter has not been widened into a blindfold.
- **FND-02.4** — Ship and soak
  - FND-02.4.a — One commit, containing nothing else. No refactor, no tidy-up, no adjacent fix.
  - FND-02.4.b — Deploy to production and record the deploy timestamp in `docs/decisions.md`.
  - FND-02.4.c — Force at least one full pod restart and record the boot log line proving `command.check()` passed. **The soak is not "time elapsed"; it is "a restart happened and the product came back".**

**Acceptance criteria**
- `grep -c include_object agentcore/src/backend/base/agentcore/alembic/env.py` returns **≥ 2**.
- Both new CI tests are green.
- The change is one commit whose diff touches exactly one file plus the two test files.
- A production restart after deploy is evidenced by a timestamped log line, checked into `docs/`.
- AgentCore's existing test suite passes unchanged.

**Smoke tests**
```bash
# with foreign tables present, AgentCore's schema check must NOT raise
psql "$AGENTCORE_DSN" -c "CREATE TABLE IF NOT EXISTS helix_probe(id int);
                          CREATE TABLE IF NOT EXISTS platform_probe(id int);
                          CREATE TABLE IF NOT EXISTS alembic_version_helix(version_num varchar(32));"
cd agentcore/src/backend/base/agentcore && python - <<'PY'
from alembic import command
from alembic.config import Config
cfg = Config("alembic.ini")
command.check(cfg)          # must not raise
print("PASS: check() clean with foreign tables present")
PY

# autogenerate must not propose dropping them
alembic revision --autogenerate -m "probe" >/dev/null
! grep -E "drop_table\('(helix_|platform_)" alembic/versions/*probe*.py \
  && echo "PASS: no foreign drop_table emitted"
git checkout -- alembic/versions/ && psql "$AGENTCORE_DSN" \
  -c "DROP TABLE helix_probe, platform_probe, alembic_version_helix;"
```

**Done when** — the filter is running in production, AgentCore has restarted at least once since it deployed, and the restart is evidenced by a checked-in log line.

---

### FND-03 · AgentCore Gate 0 — the boot repairs

| | |
|---|---|
| **Owner** | Basu |
| **Sprint** | 0 · Mon 3 Aug – Wed 5 Aug 2026 |
| **Effort** | 2.5 engineer-days |
| **Depends on** | FND-02 (must be a separate, later commit) |
| **Blocks** | FND-13, X23 (`user.org_id`), every migration in the programme carrying a backfill |
| **Screens** | backend only |
| **Tables** | none created; `hard_delete` behaviour changed |

Six live AgentCore defects, every one of which would need fixing anyway, and three of which make every later migration in this programme one restart away from being silently skipped. Verified by reading `services/database/utils.py:18-56`: `create_db_and_tables_with_retry()` runs **before** `check_schema_health()` and `run_migrations()`, and the error path executes **`DROP TABLE alembic_version`** outright when the exception text contains `overlaps with other requested revisions` or `Can't locate revision identified by`. This programme ships roughly twenty revisions carrying data backfills onto that sequence.

**Subtasks**

- **FND-03.1** — The boot sequence
  - FND-03.1.a — Add `AGENTCORE_MANAGE_SCHEMA_ON_BOOT`, defaulting `true` (today's behaviour), gating **both** `create_db_and_tables()` and `run_migrations()` in `initialize_database`. Set `false` in the deployment; run migrations from an init container.
  - FND-03.1.b — **Delete both `command.stamp(alembic_cfg, "heads")` fallbacks** — the `DuplicateTable` branch in `init_alembic` and the bare `except Exception` in `_run_migrations`. Replace each with a hard failure carrying the original exception. Both currently convert a schema error into silent data loss.
  - FND-03.1.c — Delete the `DROP TABLE alembic_version` recovery path at `utils.py:53`, or gate it behind an explicit `AGENTCORE_ALLOW_ALEMBIC_RESET` defaulting `false`. It targets `heads` (plural), so a stray revision row is *executed* rather than reported.
  - FND-03.1.d — Add the programme rule to `CONTRIBUTING.md`: **no migration in this programme may carry a data backfill.** Backfills run as separate idempotent one-shot Jobs keyed on a watermark table, with an explicit `statement_timeout`, never from the request-serving process.
- **FND-03.2** — `_check_schema_health` de-hardcoded
  - FND-03.2.a — Replace the three-entry `model_mapping` at `service.py:198-229` naming `models.Agent`, `models.User` and `models.ModelRegistry` with an iteration over `SQLModel.metadata.sorted_tables`, so it cannot go stale. Deleting the `ModelRegistry` class in a later catalogue step would otherwise stop production booting.
  - FND-03.2.b — Make `check_schema_health` consume its return value. Today it is discarded, so the function only ever fails by raising.
- **FND-03.3** — `hard_delete.py`'s three runtime metadata scans
  - FND-03.3.a — Replace `_delete_org_scoped_rows`' runtime scan of `SQLModel.metadata.sorted_tables` for an `org_id` column with a checked-in explicit list at `agentcore/services/auth/_delete_tables.py`. **This is a hard prerequisite for `user.org_id`, with no exceptions and no flags:** the instant that column exists, `hard_delete_organization` begins issuing `DELETE FROM "user" WHERE org_id = :org`, unconditionally, bypassing the `delete_member_users` flag and the `skip_user_ids` set, and deleting the acting operator's own row.
  - FND-03.3.b — Replace the second scan the same way.
  - FND-03.3.c — Replace `hard_delete_user`'s third scan — which walks every table for FK columns onto `user.id` and deletes the non-nullable ones — with a checked-in list plus an explicit `EXCLUDED` set.
  - FND-03.3.d — Write `test_hard_delete_lists_are_complete`, which recomputes each of the three scans at test time and fails when a table appears that is in neither the list nor `EXCLUDED`. This same list becomes the input to `agentcore_reconcile_grants()` in FND-06, so it is now the only human-maintained enumeration of AgentCore's tables.
  - FND-03.3.e — Note in the list's header comment that `organization.owner_user_id` and `created_by` are both `NOT NULL` FKs to `user.id`, so deleting whichever user owns a reserved org row destroys the org.
- **FND-03.4** — The five security prerequisites
  - FND-03.4.a — `api/cache.py`: six routes (`grep -c "@router\." api/cache.py` → 6) with **zero** `Depends` (`grep -c "Depends"` → 0). Add an auth dependency to all six, and replace `DELETE /cache/clear/all`'s `flushdb()` — which targets the same Redis holding sessions, the RBAC permission cache, token-revocation watermarks and the identity blocklist — with `SCAN`+`DEL` over an explicit prefix allowlist that **excludes `auth:*` unconditionally, for every caller including root**. Until this lands, no Redis may be shared.
  - FND-03.4.b — `PATCH /api/users/{id}`: lift the assignable-role gate and the `is_superuser` recompute out of the `if update_password:` block. A PATCH changing `role` without sending a password currently skips both — a privilege-escalation path, and the mechanical source of the `role`↔`is_superuser` divergence the binding backfill would otherwise faithfully replicate.
  - FND-03.4.c — `clear_permission_cache` deletes `f"role:{role.lower()}"` while the real key is `f"role:{PERMISSION_VERSION}:{role}"`, and iterates a hardcoded `["admin","manager","developer","viewer"]`, three of which are not roles in this product. Fix the key, drive the list from the real role set, and add the CI rule: **every migration touching `role`, `permission` or `role_permission` bumps `PERMISSION_VERSION` in the same commit.**
  - FND-03.4.d — Delete the duplicate `department_name` declaration on `User` (declared twice — line 38 and the indexed line 44) and the dead `require_permission` helper in `utils.py`.
  - FND-03.4.e — Replace the five `print()` statements in `decorators.py` leaking usernames, roles and full permission lists to stdout with structured logging.
- **FND-03.5** — CI drift gates
  - FND-03.5.a — Empty database → `alembic upgrade head` → `alembic check` clean.
  - FND-03.5.b — Production restore → `alembic upgrade head` → `alembic check` clean.
  - FND-03.5.c — `alembic heads` returns exactly one revision. Baseline today: 188 revisions, 1 head, 4 bases, 39 merge revisions, 0 dangling parents.

**Acceptance criteria**
- Booting against a database one revision behind, with a new table present in `SQLModel.metadata`, advances `alembic_version` **and** a sentinel row written by the migration's data step exists. Today this test fails; after this task it passes.
- `grep -rn 'stamp(' agentcore/src/backend/base/agentcore/services/database/` returns zero lines.
- `grep -c "Depends" agentcore/src/backend/base/agentcore/api/v1/cache.py` returns 6.
- `flushdb` appears nowhere in the AgentCore backend.
- `test_hard_delete_lists_are_complete` is green, and fails when a table is added to the model without being added to the list.
- A `PATCH /api/users/{id}` sending only `{"role":"super_admin"}` is rejected for a caller not entitled to assign that role.
- All three CI drift gates are green.

**Smoke tests**
```bash
# the migration-silently-skipped scenario, which fails today and must pass after
psql "$TEST_DSN" -c "DELETE FROM alembic_version;"
psql "$TEST_DSN" -c "INSERT INTO alembic_version VALUES ('<head-minus-1>');"
AGENTCORE_MANAGE_SCHEMA_ON_BOOT=false alembic upgrade head
psql -tA "$TEST_DSN" -c "SELECT version_num FROM alembic_version;"        # == head
psql -tA "$TEST_DSN" -c "SELECT count(*) FROM <sentinel_table>;"          # > 0
# PASS requires BOTH. Head alone means the revision was stamped, not run.

# the cache routes are no longer anonymous
curl -s -o /dev/null -w '%{http_code}\n' -X DELETE http://localhost:7860/api/v1/cache/clear/all
# expect 401. Today this returns 200 and flushes the session store.

# auth keys survive a scoped clear
redis-cli SET auth:probe 1 >/dev/null
curl -s -X DELETE http://localhost:7860/api/v1/cache/clear/all -H "Authorization: Bearer $ROOT_TOKEN" >/dev/null
[ "$(redis-cli EXISTS auth:probe)" = "1" ] && echo "PASS: auth:* survived"
```

**Done when** — a migration carrying a data step can no longer be marked applied without executing, the six cache routes require authentication, and the three `hard_delete` metadata scans are checked-in lists guarded by a failing-on-drift test.

---

### FND-04 · The production facts — measured, not inferred

| | |
|---|---|
| **Owner** | Aditya |
| **Sprint** | 0 · Thu 30 Jul – Fri 31 Jul 2026 |
| **Effort** | 1.0 engineer-day *(plus 1.0–3.0 contingency if remediation is required)* |
| **Depends on** | none — this runs on day 1 |
| **Blocks** | FND-06, FND-08, and **every claim of tenancy anywhere in this programme** |
| **Screens** | backend only |
| **Tables** | none |

Six production values are currently unknown, and four of them are load-bearing. The most severe is blocking: **if AgentCore connects to production as the Flexible Server administrator, condition 4 of `07 §6.2a` does not hold**, an administrative account with `CREATEROLE` can grant itself membership of `helix_owner`, a `BYPASSRLS` account voids `FORCE ROW LEVEL SECURITY` on every `helix_` and `platform_` table while every policy still appears to exist, and every isolation test in the programme passes while proving nothing. Under three databases this was survivable; under one it is not. The only checked-in evidence points the wrong way: `scripts/keyvault_master.env:6` gives `postgresql+psycopg://postgres:***@localhost:5432/agentcore` — **username `postgres`**, verified.

**Subtasks**

- **FND-04.1** — The account question, and remediation if needed
  - FND-04.1.a — Run, against production, as the account AgentCore uses: `SELECT rolname, rolsuper, rolbypassrls, rolcreaterole, rolcreatedb, pg_has_role(rolname,'azure_pg_admin','member') FROM pg_roles WHERE rolname = current_user;`. Commit the output verbatim to `docs/production-facts.md` with a timestamp.
  - FND-04.1.b — Establish separately whether that account **owns** the 69 existing tables: `SELECT tableowner, count(*) FROM pg_tables WHERE schemaname='public' GROUP BY 1;`. This determines how large a remediation is.
  - FND-04.1.c — If remediation is required: `CREATE ROLE agentcore_app LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEROLE NOCREATEDB`, transfer ownership of the 69 tables to it, grant it `CREATE ON SCHEMA public` (AgentCore runs `create_all` and `alembic upgrade heads` from inside the request-serving process), and repoint the connection string. **Reversible by repointing it back.**
  - FND-04.1.d — Install the `ddl_command_end` event trigger rejecting a `helix_`- or `platform_`-prefixed table created by the wrong role. This is the **one** place the product boundary regains a structural enforcement mechanism, and it guards namespace ownership, not reads.
- **FND-04.2** — Capacity and topology
  - FND-04.2.a — Record the Flexible Server tier. **A Burstable tier disables the built-in PgBouncer** and forces session-mode pooling, which leaks `app.org_id` across recycled backends; Helix cannot share such a server at all. If the answer is Burstable, this becomes a blocking escalation on day 1, not a note.
  - FND-04.2.b — Record `SHOW max_connections;` and do the arithmetic in writing: AgentCore's pool (20 + 30 overflow per worker × `(cpu_count()*2)+1` workers), plus the control plane, plus five Helix services, plus the two moved microservices. **No number is invented; the arithmetic is done against the measured value or it is not done.**
  - FND-04.2.c — Confirm `pgvector` availability and version — **≥ 0.8 is a hard floor**, because `hnsw.iterative_scan = relaxed_order` is required when an RLS predicate applies after the ANN index scan.
  - FND-04.2.d — File the `azure.extensions` allowlist change for `vector, ltree, citext, pgcrypto, btree_gin, pg_trgm`. This is a server-parameter change, possibly a restart, **on a server AgentCore also runs on** — a different change-advisory conversation from the one already filed. File it on day 1; it has external lead time.
  - FND-04.2.e — Record `REDIS_CLUSTER_POLICY` from the deployment. `_redis_cluster_enabled` documents *"Default: True (OSS cluster behavior)"*. If cluster is on, the byte-identical rate-limit key trick is abandoned and a hash tag (`ratelimit:{<endpoint_id>}:rpm`) is adopted from the start, because a multi-key Lua script whose keys share no hash tag returns `CROSSSLOT` and `fail_mode` defaults to `"open"` — unlimited spend across both products.
- **FND-04.3** — The two configuration values that must be read rather than guessed
  - FND-04.3.a — Read `OBS_PROVISIONING_ENABLED` from the deployment. The Langfuse decoupling of X21 is a no-op at its default `"false"` and a live behaviour change otherwise.
  - FND-04.3.b — Read `PLATFORM_ROOT_EMAIL` from the deployment. It is a bootstrap backdoor keyed on a mutable env string with no expiry and no ledger, and it becomes a `break_glass` operator row with mandatory expiry.
- **FND-04.4** — Publish
  - FND-04.4.a — Write `docs/production-facts.md` with one row per fact: the value, the query or file it came from, the date, and the person who ran it. **Anything not measured is written as "unknown — must be verified", never as a plausible default.**
  - FND-04.4.b — Raise every red answer at the 31 July stand-up, not at Gate A.

**Acceptance criteria**
- `docs/production-facts.md` exists and contains a measured value or an explicit "unknown" for all eleven facts: the connecting role and its five privilege flags, table ownership, server tier, `max_connections`, pgvector version, extension allowlist status, Redis cluster policy, `OBS_PROVISIONING_ENABLED`, `PLATFORM_ROOT_EMAIL`, and whether remediation was required.
- If the connecting role is superuser, `BYPASSRLS`, `CREATEROLE` or an `azure_pg_admin` member, a remediation plan with a date exists and is signed by the architect.
- The `azure.extensions` change request has a ticket number recorded.

**Smoke tests**
```bash
# the blocking query, run as AgentCore's own production account
psql "$AGENTCORE_PROD_DSN" -tA -c \
 "SELECT rolname, rolsuper, rolbypassrls, rolcreaterole, rolcreatedb,
         pg_has_role(rolname,'azure_pg_admin','member')
  FROM pg_roles WHERE rolname = current_user;"
# PASS  = f|f|f|f|f  → condition 4 can hold
# BLOCK = any t      → remediation required before ANY tenancy claim ships

psql "$AGENTCORE_PROD_DSN" -tA -c "SHOW max_connections;"
psql "$AGENTCORE_PROD_DSN" -tA -c \
 "SELECT extname, extversion FROM pg_extension ORDER BY 1;"
psql "$AGENTCORE_PROD_DSN" -tA -c \
 "SELECT name, default_version, installed_version FROM pg_available_extensions
  WHERE name IN ('vector','ltree','citext','pgcrypto','btree_gin','pg_trgm');"
# vector must show >= 0.8 available, or pgvector serving cannot ship
```

**Done when** — `docs/production-facts.md` is committed with eleven measured values, and either the connecting account is provably non-privileged or a signed remediation plan with a date exists.

---

### FND-05 · The `/platform/v1` contract, frozen, and its mock server

| | |
|---|---|
| **Owner** | Aditya |
| **Sprint** | 0 · Mon 3 Aug – Wed 5 Aug 2026 |
| **Effort** | 3.0 engineer-days |
| **Depends on** | FND-01 |
| **Blocks** | X6 — every Sprint 1 start on ATLAS, GRAPH, DECO, FE and AUTO |
| **Screens** | backend only *(it is what makes every screen buildable)* |
| **Tables** | none |

This is the contract-first unlock of §3.4 and it is the single most schedule-sensitive task in Sprint 0. Without it three of five developers idle for the first week of Sprint 1 and the programme loses fifteen engineer-days it does not have. The contract is frozen — additive-only within a major version — committed to all three repositories as `contract.lock.json`, and diffed in CI so a breaking change cannot merge silently.

**Subtasks**

- **FND-05.1** — Author the OpenAPI 3.1 document
  - FND-05.1.a — Discovery and identity: `GET /.well-known/jwks.json`, `POST /platform/v1/introspect`, `GET /platform/v1/healthz|/readyz|/health/degraded`, `GET /platform/v1/me`, `GET /platform/v1/me/capabilities?product=&scope_path=`, `GET /platform/v1/me/entitlements`, `POST /platform/v1/access:check`.
  - FND-05.1.b — Authentication: `POST /platform/v1/oauth/token` with both `client_credentials` (JWT client assertion, EC P-256, `aud=platform`, `jti`, `exp<=60s`) and the RFC 8693 `token-exchange` grant carrying `act={sub:"svc:agentcore@uat"}`.
  - FND-05.1.c — Tenancy and identity administration: the full `/orgs`, `/domains`, `/workspaces`, `/identities`, `/invitations`, `/bindings`, `/binding-templates`, `/roles`, `/action-catalogue` set of `07 §4.3`. Flag `POST /orgs/{id}/workspaces` in its description as **net-new capability** — AgentCore has never had a create-department API.
  - FND-05.1.d — Catalogue: provider catalogue, model groups, model endpoints with `:resolve`, `:test-connection`, `:decommission`, `/limits`, `POST /model-invocations:batch`; MCP servers with `:resolve`, `:probe`, `:reapprove`, `/manifest-events`; connector definitions, connector installs, connections with `:test` and **`:broker`**; guardrail definitions; resource grants with `:check` **carrying `subject_id`**.
  - FND-05.1.e — Approvals, secrets, ledger and events: approval requests and decisions and `:withdraw`, approval policies, secrets with `:use`, external secret backends, ledger entries, `GET /platform/v1/events?after_seq=&types=`, `GET /platform/v1/orgs/{org}/catalogue-epoch`. **There is deliberately no withdraw-equivalent for a resolved decision.**
  - FND-05.1.f — Cross-cutting: `X-Platform-Contract: 1` on every response; the error envelope `{"error":{"code","reason_code","message","retry_after_s","correlation_id"}}` — never a bare 500, never a silent empty list; `?limit=&cursor=&updated_since=` plus `ETag` and `If-None-Match` on every collection GET; `Idempotency-Key` required on every mutation.
- **FND-05.2** — Freeze it
  - FND-05.2.a — Emit `contract.lock.json` and commit it byte-identical to `platform/`, `agentcore/` and `helix/`.
  - FND-05.2.b — Write `.github/workflows/contract-gate.yml` diffing the three copies against each other and against the source document, failing on any difference.
  - FND-05.2.c — Add an additive-only check: a removed path, a removed field, a narrowed type or a newly-required request field fails the build.
- **FND-05.3** — The mock server on `:8107`
  - FND-05.3.a — Run Prism against `contract.lock.json` in `deploy/compose/`.
  - FND-05.3.b — Author the fixture set: two organisations, one domain, three workspaces, and one subject per persona — Super Admin, Domain Admin, Workspace Admin, Creator, Reviewer, Consumer — plus a Service Account, a Root/platform operator and an Autopilot identity. **Nine subjects, because the six personas plus three non-persona identities are the closed vocabulary and a screen whose audience cannot be written as a permission check cannot be built correctly.**
  - FND-05.3.c — Author the six edge-case fixtures the migration must survive: a user whose scalar `role` disagrees with their membership `role_id`; a user with **zero** active org memberships (any Entra principal who has hit `POST /api/azure/sso`); a `model_registry` row with `org_id IS NULL`; a suspended-then-reactivated org with its owner reassigned; a department with no admin; and an org membership in `pending` state. Every one of these exists in production data and every one breaks a naïve implementation.
  - FND-05.3.d — Author the deny fixtures: a capability check that returns `false`, an entitlement that is absent, a scope the subject holds no binding at, and a 503 with `reason_code: control_plane_unavailable`. **Screens must be built against denial from the first day, not retrofitted with it.**
- **FND-05.4** — `pcp-client` and `pcp-client-ts` stubs
  - FND-05.4.a — `shared/pcp-client/` (Python) and `shared/pcp-client-ts/` (TypeScript), one API, HTTP transport only. **No in-process transport, ever** — an in-process control plane runs as the host product's database role and voids the `NOBYPASSRLS` separation that is the entire tenancy argument.
  - FND-05.4.b — Implement the four-level cache shape now, even against the mock: L0 in-process LRU (60s, keyed on `cap_epoch` and `catalogue_epoch`) → L1 product-namespaced Redis (15 min) → L2 direct SQL read of `platform_` tables → L3 HTTP. `cap_epoch` travels as a token claim so the authorisation hot path performs **zero network I/O**.
  - FND-05.4.c — Pin both as versioned packages. Switching from mock to real must be a base-URL change, not a refactor.
  - FND-05.4.d — Add a CI grep asserting no frontend component calls `/platform/v1` directly; everything goes through `pcp-client-ts`.
- **FND-05.5** — The conformance job
  - FND-05.5.a — `.github/workflows/contract-conformance.yml`, running daily and on every push, replaying the fixture set against the **real** control plane from the day it first answers and diffing every response against the schema.

**Acceptance criteria**
- `contract.lock.json` exists in all three repositories and is byte-identical; the gate fails when one is edited.
- The mock answers every path in `07 §4` with a schema-valid response.
- All nine persona fixtures and all six edge-case fixtures resolve.
- `pcp-client` and `pcp-client-ts` both resolve `me/capabilities` through L0 → L1 → L3 against the mock, with a test proving a cache hit performs no HTTP call.
- The additive-only check fails a deliberately-removed field.

**Smoke tests**
```bash
docker compose -f deploy/compose/docker-compose.yml up -d platform-mock

for p in /platform/v1/me /platform/v1/me/entitlements \
         '/platform/v1/me/capabilities?product=helix&scope_path=org.pwc.hc1_ext' \
         /platform/v1/orgs/ORG1/workspaces /platform/v1/orgs/ORG1/model-groups \
         /platform/v1/orgs/ORG1/connections /platform/v1/orgs/ORG1/approval-requests \
         /.well-known/jwks.json ; do
  code=$(curl -s -o /tmp/r.json -w '%{http_code}' "http://localhost:8107$p")
  hdr=$(curl -sI "http://localhost:8107$p" | grep -ci '^X-Platform-Contract: 1')
  [ "$code" = "200" ] && [ "$hdr" = "1" ] && echo "PASS $p" || echo "FAIL $p ($code)"
done

# the error envelope is enforced, not optional
curl -s http://localhost:8107/platform/v1/orgs/NOPE/workspaces \
  | jq -e '.error.code and .error.reason_code and .error.correlation_id' \
  && echo "PASS: typed error envelope"

# the three lock files agree
md5sum platform/contract.lock.json agentcore/contract.lock.json helix/contract.lock.json \
  | awk '{print $1}' | sort -u | wc -l   # must be 1
```

**Done when** — a Helix developer with no access to the control-plane source can build a screen against `http://localhost:8107` on 10 August and switch it to the real service by changing one environment variable.

---

### FND-06 · The `platform_` namespace — tables, roles, RLS, lineage, and the nine CI tests

| | |
|---|---|
| **Owner** | Aditya |
| **Sprint** | 0 · Wed 5 Aug – Fri 7 Aug 2026, completing in Sprint 1 |
| **Effort** | 3.0 engineer-days *(of which ~1.5 spills into Sprint 1 as PLAT)* |
| **Depends on** | FND-02 (X2, must have soaked), FND-04 (X3, X4, X5) |
| **Blocks** | X7 — all of PLAT; X17 — CONN's ten Pulse foreign keys |
| **Screens** | backend only |
| **Tables** | ~54 `platform_*` tables created; four catalogue shells created empty |

The control plane's ~54 tables land inside the existing `agentcore` database under the `platform_` prefix, with four roles, `FORCE ROW LEVEL SECURITY` from day one, its own `MetaData()`, its own lineage, and advisory lock `770311`. **Nothing in AgentCore changes — and the proof that nothing changed is that AgentCore restarts and boots.** That restart is a mandatory step of this task, not an afterthought: it is the first live evidence that condition 2 holds. Revert is `DROP TABLE platform_*`.

**Subtasks**

- **FND-06.1** — Extensions and roles
  - FND-06.1.a — `CREATE EXTENSION IF NOT EXISTS` for `pgcrypto`, `citext`, `ltree`, `vector`, `btree_gin`, `pg_trgm`. Six extensions, one pass, now inside AgentCore's blast radius — accepted cost, recorded in `07 §9.4`. If DBA policy refuses `ltree`, `scope_path` degrades to `text` with `text_pattern_ops` and prefix `LIKE`; the client API is identical and only index characteristics differ.
  - FND-06.1.b — Create `platform_owner` (`NOLOGIN NOBYPASSRLS`, owns everything, migrations only), `platform_app_rw` (non-owning, `NOBYPASSRLS`, serves the application), `platform_secrets` (the only column privileges on secret material) and `platform_app_ro`.
  - FND-06.1.c — `REVOKE CREATE ON SCHEMA public FROM PUBLIC` — mandatory, and easily forgotten on clusters upgraded in place from pre-15 — then `REVOKE ALL ON ALL TABLES IN SCHEMA public` from all nine product roles.
- **FND-06.2** — The tables
  - FND-06.2.a — Create the ~54 `platform_` tables of `07 §2.2`: persons and org identities; orgs, domains, workspaces and the `ltree` scope tree; roles keyed `UNIQUE (product, key)` — **not** globally unique, because an AgentCore `super_admin` must not silently acquire Helix governance authority; the namespaced action catalogue and action aliases; `platform_role_bindings`; sessions and tokens; approval policies, requests and decisions; secrets and secret versions and external secret backends; entitlements, feature flags and quotas; `platform_catalogue_entries`; the ledger spine; the outbox; `platform_operators`; `platform_org_policy`; `platform_org_session_policy`; `platform_service_clients`; `platform_dedupe_keys`.
  - FND-06.2.b — Create the **four catalogue shells empty**, each carrying **both** `id uuid PRIMARY KEY` **and** `UNIQUE (org_id, id)`: `platform_model_groups`, `platform_model_endpoints`, `platform_mcp_servers`, `platform_connections`. This is the §6.2 compression — the shells land now so CONN's ten Pulse foreign keys have a parent from D9; only the backfill and the writer flip wait for Sprint 2. Add a CI assertion that these four are intentionally empty at this stage, so an empty catalogue reads as designed rather than as a bug.
  - FND-06.2.c — `platform_role_bindings` ships **all four structural triggers, not merely its columns**: no-self-elevation (`granted_by` must hold the grant capability at a strict ancestor scope), last-admin protection, the append-only history trigger, and revocation-enqueues-session-invalidation — plus the partial unique index enforcing one live binding per `(org, subject, role, scope)`. A table with the same columns and none of the enforcement is not the product.
  - FND-06.2.d — `platform_persons` is **not** RLS-exempt. `primary_idp_subject` is an Entra object id — a directly identifying corporate identifier — and an unrestricted read enumerates every human across every tenant of both products. Its policy is membership-derived.
- **FND-06.3** — Tenancy
  - FND-06.3.a — Implement `platform_current_org()` **failing closed with SQLSTATE `28000`** rather than returning empty. A custom GUC that has ever been set retains an empty-string reset value on a pooled backend, which is the steady state and not the edge case.
  - FND-06.3.b — `ALTER TABLE … ENABLE ROW LEVEL SECURITY` **and** `FORCE ROW LEVEL SECURITY` on every tenant-scoped table, each with a `tenant_isolation` policy. `FORCE` is what stops the owner being exempt from its own policies.
  - FND-06.3.c — Write `platform_reconcile_grants()` iterating `pg_tables WHERE tablename LIKE 'platform\_%'`, granting DML to `platform_app_rw` and `SELECT` to `platform_app_ro`, and call it as the **final step of every platform migration**. Add `ALTER DEFAULT PRIVILEGES FOR ROLE platform_owner IN SCHEMA public …`. Write `agentcore_reconcile_grants()` iterating the **checked-in AgentCore table list** from FND-03.3, explicitly **not** `pg_tables`.
- **FND-06.4** — The lineage
  - FND-06.4.a — `platform/backend/app/db/base.py` declaring `platform_metadata = MetaData(naming_convention=…)` on a SQLAlchemy 2.0 `DeclarativeBase`. **Never `sqlmodel.SQLModel.metadata`.**
  - FND-06.4.b — `platform/alembic/env.py` with `version_table="alembic_version_platform"`, `version_table_schema="public"` set explicitly, `include_object=platform_include_object` as an **allow**-list on `platform_` only, `include_schemas=False`, `compare_type=True`.
  - FND-06.4.c — `pg_advisory_xact_lock(770311)` with `SET LOCAL lock_timeout = '60s'`. Explicitly **not** AgentCore's `112233`, verified at `alembic/env.py:95`, and now genuinely sharing one keyspace.
  - FND-06.4.d — Migrations run from a Job, never from a request-serving process.
- **FND-06.5** — The nine CI tests, **landed before the things they guard**
  - FND-06.5.a — `test_version_tables_are_distinct`, `test_agentcore_boots_with_foreign_tables`, `test_autogenerate_emits_no_foreign_drop`, `test_metadata_registries_are_disjoint`.
  - FND-06.5.b — `test_no_sqlmodel_in_helix_or_platform` (absent from both dependency trees; zero `from sqlmodel` or `SQLModel.metadata` matches), `test_grants_are_namespace_exclusive`, `test_no_role_is_privileged`.
  - FND-06.5.c — `test_force_rls_on_every_tenant_table`, `test_no_foreign_data_wrapper` (zero rows in `pg_foreign_server` and `pg_foreign_table` — the `postgres_fdw` prohibition survives the single-database ruling unchanged).
  - FND-06.5.d — A two-org fixture in one connection pool leaking zero rows across every tenant table.
- **FND-06.6** — Bootstrap as a first-class ceremony
  - FND-06.6.a — `platformctl bootstrap --org-name --home-region --residency-family --operator-email`, run once as a Job against an empty database, creating the org, one `break_glass` operator row with **mandatory expiry** and a one-time credential, and one binding with `source='bootstrap'` explicitly exempted from the parent-scope trigger and ledgered. **It refuses to run if any org exists.**
- **FND-06.7** — Restart AgentCore
  - FND-06.7.a — With all ~54 tables present, restart AgentCore and confirm it boots. Record the log line. **This is the acceptance criterion the whole single-database design rests on.**

**Acceptance criteria**
- `SELECT count(*) FROM pg_tables WHERE tablename LIKE 'platform\_%'` returns ~54, and the count is recorded so the ~182 total can be recounted at this gate rather than restated from memory.
- Every `platform_` table carrying `org_id` shows `relrowsecurity AND relforcerowsecurity` and has a `tenant_isolation` policy.
- `SELECT rolname FROM pg_roles WHERE (rolsuper OR rolbypassrls OR rolcreaterole) AND rolname LIKE 'platform%' OR rolname LIKE 'helix%'` returns zero rows.
- `platform_current_org()` with no context set raises SQLSTATE `28000`.
- All four `platform_role_bindings` triggers refuse their violation, demonstrated one by one.
- **AgentCore restarts and boots**, and the boot log is checked in.
- All nine CI tests are green.
- `platformctl bootstrap` refuses to run a second time.

**Smoke tests**
```bash
# fail-closed tenancy accessor
psql "$PLATFORM_DSN" -c "SELECT platform_current_org();" 2>&1 | grep -q "28000" \
  && echo "PASS: fails closed with 28000"

# FORCE RLS on every tenant table, no exceptions
psql -tA "$PLATFORM_DSN" -c "
  SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
  WHERE n.nspname='public' AND c.relname LIKE 'platform\_%' AND c.relkind='r'
    AND EXISTS (SELECT 1 FROM pg_attribute a
                WHERE a.attrelid=c.oid AND a.attname='org_id' AND a.attnum>0)
    AND NOT (c.relrowsecurity AND c.relforcerowsecurity);"
# must return NOTHING

# no product role is privileged
psql -tA "$PLATFORM_DSN" -c "
  SELECT rolname FROM pg_roles
  WHERE (rolsuper OR rolbypassrls OR rolcreaterole)
    AND rolname IN ('platform_app_rw','platform_app_ro','platform_secrets',
                    'helix_app_rw','helix_app_ro','helix_app_secrets','agentcore_app');"
# must return NOTHING

# THE criterion: AgentCore boots with ~54 foreign tables present
docker restart agentcore-backend && sleep 45
curl -sf http://localhost:7860/health && echo "PASS: AgentCore boots beside platform_"
docker logs agentcore-backend 2>&1 | grep -qi "mismatch between the models" \
  && echo "FAIL: include_object filter is not working" || echo "PASS: no schema mismatch"

# no foreign data wrappers, ever
psql -tA "$PLATFORM_DSN" -c "SELECT count(*) FROM pg_foreign_server;"   # 0
psql -tA "$PLATFORM_DSN" -c "SELECT count(*) FROM pg_foreign_table;"    # 0
```

**Done when** — the control plane's tables exist in production's database, every one of them has `FORCE RLS` and a policy, all nine CI tests are green, and AgentCore has restarted and served a request afterwards.

---

### FND-07 · The Helix schema pack made executable, and prefix-rewritten

| | |
|---|---|
| **Owner** | Aman |
| **Sprint** | 0 · Thu 30 Jul – Tue 4 Aug 2026 |
| **Effort** | 3.0 engineer-days |
| **Depends on** | FND-01; the 189/191/48 data-model ruling (see Open questions) |
| **Blocks** | X8 — FND-08 and every Helix table in ATLAS, CONN, GRAPH, LIFE, AUTO, GATE |
| **Screens** | backend only |
| **Tables** | 189 `helix_*` tables defined |

The eight-file pack at `helixdocx/helixdocx/schema/` is 5,383 lines and 189 `CREATE TABLE` statements, and **it does not execute top to bottom**. Five defects block it, two required identifiers are entirely absent, and the whole pack needs the mechanical `helix_` prefix rewrite because `public` is one namespace for tables, functions, domains and enums alike. Nothing in any Helix track can persist a row until this lands.

**Subtasks**

- **FND-07.1** — Fix the five defects
  - FND-07.1.a — `04_lifecycle_and_promotion.sql`: move `ALTER TABLE context_products ADD CONSTRAINT context_products_current_prod_version_fk` from line 98 to after the `CREATE TABLE context_products` at line 514.
  - FND-07.1.b — `05_graph_and_atlas.sql:157`: `CREATE UNIQUE INDEX concepts_current_uk ON concepts (org_id, lake_id, stage, namespace, path)` references a `stage` column `concepts` does not have. Apply the Doc 06 ruling. **Recommendation: drop it**, making the index `(org_id, lake_id, namespace, path) WHERE recorded_to IS NULL` — and rule separately on why `concept_embeddings.stage` survives while its parent's does not.
  - FND-07.1.c — `03_connect_and_pulse.sql`: the same leftover on `derivation_jobs`, indexed `(org_id, lake_id, stage, state)`.
  - FND-07.1.d — `02_identity_approvals_secrets.sql:386`: escape the apostrophe in `'administration <> visibility'` inside the single-quoted `COMMENT ON TABLE` body — a parse error.
  - FND-07.1.e — `00_conventions.sql`: add `WITH (security_invoker = true)` to all five `ci_*` assertion views. Without it `ci_views_without_security_invoker` returns itself and its four siblings and fails CI on a clean install.
- **FND-07.2** — Add the three un-retrofittable columns
  - FND-07.2.a — `span_id` on `helix_ledger_entries`, `helix_decision_ledger_answers` and `helix_gateway_requests`. It appears **zero times** in all 5,383 lines, and Doc 17's ledger-to-trace join needs it. `ledger → trace` may dangle after TTL; `trace → ledger` must always resolve.
  - FND-07.2.b — `workload_class` wherever Doc 02's quota rule is keyed on it. Also zero occurrences today.
  - FND-07.2.c — `produced_under_platform_version` on every signed artefact table. **Rows written before the column exists are permanently unattributable**, which is why all three go into the baseline migration and not a later one.
- **FND-07.3** — The prefix rewrite
  - FND-07.3.a — Script the rewrite of all 189 `CREATE TABLE` names to `helix_*`, all thirteen composite foreign keys, and every index, constraint, trigger and comment referencing them. Script it; do not hand-edit 5,383 lines.
  - FND-07.3.b — Rename the five helper functions and nine domains: `app_current_org()` → `helix_current_org()`, `app_apply_tenancy()` → `helix_apply_tenancy()`, `app_make_immutable()` → `helix_make_immutable()`, `data_class_t` → `helix_data_class_t`, and so on.
  - FND-07.3.c — **Delete `CREATE SCHEMA helix` and `SET search_path = helix, public` at `00_conventions.sql:46-48`.** There is no `helix` schema. Helix has no production data, so this is a pre-production DDL rewrite, not a migration.
  - FND-07.3.d — Rename the three generic roles to `helix_app_rw`, `helix_app_secrets`, `helix_app_ro`, and change the role guard to **fail rather than adopt** an existing role of that name.
  - FND-07.3.e — Re-scope the five `ci_*` assertion views from `nspname = 'helix'` to a `tablename LIKE 'helix\_%'` predicate. **Without this all five return zero rows on every input and pass while asserting nothing** — the cheapest item in the programme and the one whose absence is hardest to notice.
- **FND-07.4** — Re-point the thirteen catalogue foreign keys
  - FND-07.4.a — The ten Pulse tables' `FOREIGN KEY (org_id, connection_id) REFERENCES connections (org_id, id) ON DELETE CASCADE` (lines 108, 159, 183, 207, 236, 273, 349, 373, 396, 414 of `03_connect_and_pulse.sql`) re-point at `platform_connections (org_id, id)` — same columns, same cascade semantics.
  - FND-07.4.b — `04_lifecycle_and_promotion.sql:126`'s eleventh, plain FK with default `NO ACTION`, likewise.
  - FND-07.4.c — `06_consumption_hub_marketplace_autopilot.sql:393` re-points at `platform_model_endpoints (org_id, id)`; `:592` at `platform_mcp_servers (org_id, id)` with its `ON DELETE CASCADE`.
  - FND-07.4.d — Delete `connections`, `model_registry_entries` and `mcp_servers` as `helix_`-namespaced tables. They never exist. Under unification there is one physical table per catalogue object.
- **FND-07.5** — Prove it executes
  - FND-07.5.a — Load the whole pack, in `00`→`07` order, against a clean Docker PostgreSQL 16 with pgvector ≥ 0.8, `ltree`, `pgcrypto`, `citext`, `btree_gin` and `pg_trgm`.
  - FND-07.5.b — Assert all five `ci_*` views return zero rows.
  - FND-07.5.c — Count `CREATE TABLE` statements and record the number. **Recount rather than restate the 189 figure.**

**Acceptance criteria**
- `psql -v ON_ERROR_STOP=1 -f` over all eight files, in order, exits 0 against a clean database.
- `SELECT count(*) FROM pg_tables WHERE schemaname='public' AND tablename NOT LIKE 'helix\_%'` returns 0 on that clean database.
- All five `ci_*` views return zero rows.
- `grep -c "CREATE SCHEMA helix\|search_path" schema/*.sql` returns 0.
- `grep -c "span_id\|workload_class\|produced_under_platform_version" schema/*.sql` returns > 0 for each of the three.
- No `helix_` table has a foreign key onto a `helix_connections`, `helix_model_registry_entries` or `helix_mcp_servers` — all thirteen point at `platform_*`.

**Smoke tests**
```bash
docker run -d --name pg16 -e POSTGRES_PASSWORD=x -p 5433:5432 pgvector/pgvector:pg16
export DSN="postgresql://postgres:x@localhost:5433/postgres"
psql "$DSN" -c "CREATE EXTENSION vector; CREATE EXTENSION ltree; CREATE EXTENSION pgcrypto;
                CREATE EXTENSION citext; CREATE EXTENSION btree_gin; CREATE EXTENSION pg_trgm;"
psql -tA "$DSN" -c "SELECT extversion FROM pg_extension WHERE extname='vector';"  # >= 0.8

for f in helix/schema/0*.sql; do
  psql -v ON_ERROR_STOP=1 "$DSN" -f "$f" || { echo "FAIL at $f"; exit 1; }
done
echo "PASS: pack executes top to bottom"

for v in ci_views_without_security_invoker ci_tables_without_rls \
         ci_tenant_tables_without_policy ci_single_column_tenant_fks ci_mutable_ledger_tables; do
  n=$(psql -tA "$DSN" -c "SELECT count(*) FROM $v;")
  [ "$n" = "0" ] && echo "PASS $v" || echo "FAIL $v ($n rows)"
done

psql -tA "$DSN" -c "SELECT count(*) FROM pg_tables
                    WHERE schemaname='public' AND tablename NOT LIKE 'helix\_%';"   # 0
psql -tA "$DSN" -c "SELECT count(*) FROM pg_tables WHERE tablename LIKE 'helix\_%';" # record it
```

**Done when** — the pack loads clean into an empty PostgreSQL 16 in one command, every table carries the `helix_` prefix, and all five CI assertion views return zero rows.

---

### FND-08 · The Helix Alembic lineage and the tenancy conformance suite

| | |
|---|---|
| **Owner** | Aman |
| **Sprint** | 0 · Tue 4 Aug – Fri 7 Aug 2026 |
| **Effort** | 3.5 engineer-days |
| **Depends on** | FND-07, FND-04 (X4 — the pooler answer), FND-06 (for the cross-namespace run) |
| **Blocks** | X9 — every Helix migration in every track |
| **Screens** | backend only |
| **Tables** | `alembic_version_helix` |

The pack is DDL; the product needs a migration lineage. This task ports it to Alembic with its own version table, its own `MetaData()`, its own allow-list filter and its own advisory lock, then writes the tenancy conformance suite as production code and runs it against **both** RLS-bearing namespaces.

**Subtasks**

- **FND-08.1** — The lineage
  - FND-08.1.a — `helix/core/app/db/base.py`: `helix_metadata = MetaData(naming_convention={"ix":"ix_%(column_0_label)s","uq":"uq_%(table_name)s_%(column_0_name)s","ck":"ck_%(table_name)s_%(constraint_name)s","fk":"fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s","pk":"pk_%(table_name)s"})` on a SQLAlchemy 2.0 `DeclarativeBase`.
  - FND-08.1.b — The baseline revision via `op.execute` over the FND-07 pack, so revision 1 *is* the pack.
  - FND-08.1.c — `helix/alembic/env.py` with `version_table="alembic_version_helix"`, `version_table_schema="public"`, and `helix_include_object` as an **allow**-list returning `target.startswith("helix_")`.
  - FND-08.1.d — `pg_advisory_xact_lock(880412)` with `SET LOCAL lock_timeout = '60s'`. **`880412` is proposed and verified against nothing** — confirm no other tenant of this server uses it before checking it in, because under one database the three ids genuinely share one keyspace and a collision serialises a Helix migration against AgentCore's *boot*.
  - FND-08.1.e — A single-head CI policy, and `helix_reconcile_grants()` as the final step of every revision.
  - FND-08.1.f — Assert `sqlmodel` is absent from `helix/core/pyproject.toml`, not merely unimported.
- **FND-08.2** — Pooling
  - FND-08.2.a — Helix and platform connect through PgBouncer in **transaction mode** on 6432. AgentCore stays direct on 5432 until it sets `prepare_threshold=None` in its runtime engine — today it sets it only in `alembic/env.py:68,89`, so psycopg3 defaults to server-side prepared statements at runtime and breaks under transaction pooling. **One database does not mean one pooler.**
  - FND-08.2.b — Session mode is prohibited and the prohibition is asserted at startup, because a custom GUC leaks across recycled backends.
- **FND-08.3** — The tenancy conformance suite, as production code
  - FND-08.3.a — The nine surfaces of Doc 02: database rows, object-storage prefixes, search/vector namespaces, cache keys, queue envelopes, export bundles, ledger reads, error text and IDs, and cross-org grants.
  - FND-08.3.b — Two fixtures, not one: two organisations **and** two workspaces within one organisation. *"The intra-org boundary is the one the launch customer exercises every day."*
  - FND-08.3.c — Assert a valid-but-foreign ID returns the same 404 shape **and within a bounded time delta** as a nonexistent one. A timing difference is an enumeration oracle.
  - FND-08.3.d — Assert `app.org_id` does not survive a pooled connection: set the context, return the connection to the pool, query on a recycled backend, and require SQLSTATE `28000`.
  - FND-08.3.e — Run the whole suite against the `platform_` namespace too — it adopts the same contract — and against Azure as well as local, because the two differ in pooling and in extension availability.
- **FND-08.4** — Migration-state enforcement
  - FND-08.4.a — `helix_schema_migrations` with checksum enforcement as a **hard startup failure**, demonstrated by corrupting one checksum and observing the process refuse to start.

**Acceptance criteria**
- `alembic -c helix/alembic.ini upgrade head` on an empty database produces the full `helix_` table set; `alembic downgrade base` removes it; `alembic upgrade head` again succeeds.
- `alembic check` is clean; `alembic heads` returns exactly one revision.
- `SELECT count(*) FROM pg_tables WHERE tablename LIKE 'alembic\_version%'` returns exactly 3 after all three lineages run to head.
- `alembic revision --autogenerate` in the Helix lineage emits no `drop_table` naming a `platform_` or unprefixed table.
- The nine-surface suite passes against both fixtures, both namespaces and both environments.
- A corrupted checksum prevents startup.

**Smoke tests**
```bash
alembic -c helix/alembic.ini upgrade head
alembic -c helix/alembic.ini downgrade base
alembic -c helix/alembic.ini upgrade head
alembic -c helix/alembic.ini check && echo "PASS: reversible and clean"
[ "$(alembic -c helix/alembic.ini heads | wc -l)" = "1" ] && echo "PASS: single head"

# three lineages, three version tables, one database
psql -tA "$DSN" -c "SELECT tablename FROM pg_tables
                    WHERE tablename LIKE 'alembic\_version%' ORDER BY 1;"
# expect exactly: alembic_version, alembic_version_helix, alembic_version_platform

# autogenerate must not touch foreign namespaces
alembic -c helix/alembic.ini revision --autogenerate -m probe >/dev/null
! grep -E "drop_table\('(platform_|[a-z_]+')" helix/alembic/versions/*probe*.py \
  | grep -v "helix_" && echo "PASS: no foreign drop_table"
git checkout -- helix/alembic/versions/

# the GUC must not survive the pool
python -m pytest helix/tests/tenancy/test_pooled_context_does_not_leak.py -q
# asserts SQLSTATE 28000 on a recycled backend

pytest helix/tests/tenancy/ -q -k "nine_surfaces"     # both fixtures, both namespaces
```

**Done when** — a Helix migration can be authored, applied, reverted and re-applied; the three lineages coexist in one database with three version tables; and the nine-surface isolation suite passes on both the two-org and the two-workspaces-in-one-org fixtures.

---

### FND-09 · Design tokens, the three frontends, and the single dev origin

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 0 · Thu 30 Jul – Tue 4 Aug 2026 |
| **Effort** | 3.0 engineer-days |
| **Depends on** | FND-01 |
| **Blocks** | X10, X11 — every screen in every track, and the demo's Act 0 |
| **Screens** | the substrate for all 223 |
| **Tables** | none |

Three frontends, not one — `agentcore/frontend` on 3000, `helix/frontend` on 3200, `platform/shell` on 3100 — sharing design tokens, which are mandatory, and optionally an extracted `@pwc/ui`. And one origin, because same-origin is the entire mechanism by which one login serves two products. Every frontend hour spent before nginx is in place is an hour spent on the wrong origin.

**Subtasks**

- **FND-09.1** — `@pwc/design-tokens`
  - FND-09.1.a — Express the whole scale in **px, never rem.** AgentCore's `html` sets `font-size: 14.5px`, so a rem-based scale silently rescales the entire product.
  - FND-09.1.b — Derive the shared token set from what AgentCore can actually adopt, then build Helix natively on it. The reverse order is more expensive.
  - FND-09.1.c — Introduce `--brand-*` and flip **only** `--button-primary` and `--login-sso-button-bg`. **Never move brand colour onto `--primary`** — it is black in light and white in dark, 326 files consume `bg-primary`/`text-primary` as a neutral, and `src/style/ag-theme-shadcn.css` contains `--ag-checkbox-checked-color: hsl(var(--primary)) !important;`, so brand-on-primary turns every AG Grid checkbox in the product orange in one commit, unoverridably.
  - FND-09.1.d — Ship `#D04A02` as the working primary with the decision flagged as **external and unresolved**. It is the theme accent in `CH_Architecture (1).pptx > ppt/theme/theme2.xml` and the only one of the three PwC oranges passing WCAG AA on white for normal text; `#FD5108` is locked to the logo and `#F05422` reserved as data-visualisation series 1.
  - FND-09.1.e — Two-tier type stack with **Arial as the fallback** — it is both the major and minor font in the PwC Office theme, so it is a defensible default rather than a compromise while the Monotype/Linotype webfont licence is procured.
- **FND-09.2** — The exclusion gate
  - FND-09.2.a — Write a CI job asserting these token values are byte-unchanged from baseline **in both themes**: the `--datatype-*` set (**14 hue pairs / 28 variable names** encoding canvas **port type** — collapsing them makes incompatible connections indistinguishable and breaks the primary affordance of a node editor); `--status-*` (red means failed); `--node-selected` and the canvas selection tokens; the **80** distinct `--jse-*` variables across 99 declarations (a third-party JSON editor's internal contract); and `ag-theme-shadcn.css` in its entirety — 17 `--ag-*` variables, zero hex literals, a pure alias layer that inherits the restyle automatically and correctly and must never be hand-edited.
  - FND-09.2.b — Inventory the **48 hard-coded brand-red literals across 11 AgentCore code files** (39 of them the exact string `#da2128`, across 13 files including two SVG assets) and write the codemod. **`src/assets/` stays blocked** until the MiCore / Motherson mark question is ruled — that is commercial, not engineering.
- **FND-09.3** — The purge trap
  - FND-09.3.a — `tailwind.config.mjs` globs `./src/**` only, so a package outside `./src/` has its classes purged and renders **unstyled in production builds only**. Add every package path to `content`, carry the existing `safelist`, and add a CI job that greps the emitted **production** CSS for a known package-only class.
- **FND-09.4** — The three frontends and the origin
  - FND-09.4.a — Scaffold `helix/frontend` (Vite 6 + React 18 + shadcn/Radix + Tailwind, matching AgentCore's stack) on 3200 and `platform/shell` on 3100.
  - FND-09.4.b — Write `deploy/compose/nginx.dev.conf` exactly as `clarifications2.0.md` Part 6 specifies: `/` → 3100, `/app/` → 3000, `/helix/` → 3200, `/platform/v1/` → 8007, `/api/` → 7860, `/helix/api/` → 8100, with `proxy_http_version 1.1` and the `Upgrade`/`Connection` headers for Vite hot reload.
  - FND-09.4.c — Relocate the AgentCore SPA with the single `BASENAME` constant in `config-constants.ts`. No router rewrite.
  - FND-09.4.d — Confirm `src/frontend/nginx.conf` already ends with `include /etc/nginx/extra-conf.d/*.conf;` inside the `server` block — verified — so `/helix`, `/platform` and `/ops` are dropped-in files rather than an edit to a shipped config.
- **FND-09.5** — Visual regression, before anything visual ships
  - FND-09.5.a — Storybook for all **39** extracted `components/ui/*`.
  - FND-09.5.b — Playwright baselines for those 39 and the top ~25 screens, **in both themes** — `index.html` ships `class="dark"` by default and there are **zero `*.stories.*` files in the repository today**, so nothing currently catches a silent visual break.
- **FND-09.6** — The three prerequisite refactors, each a standalone no-behaviour-change pull request
  - FND-09.6.a — Fix the `LoginPage` `ReferenceError`: its `onSuccess` calls `setAuthContext` and `setIsAuthenticated`, neither imported — a live defect on the password path.
  - FND-09.6.b — Guard `/cost-limits`, which has **no guard element at all** while its menu link is role-gated.
  - FND-09.6.c — Begin the `sideBarFolderButtons` conversion (completed in FND-10).

**Acceptance criteria**
- `@pwc/design-tokens` is published and consumed by all three frontends; no `rem` unit appears in the token package.
- The exclusion gate fails when any `--datatype-*`, `--jse-*`, `--status-*`, `--node-selected` or `--ag-*` value is altered, in either theme.
- The production CSS grep finds the package-only sentinel class.
- `http://localhost` serves the shell; `/app` AgentCore; `/helix` Helix. One login carries across all three.
- Storybook renders all 39 components; Playwright baselines exist for 39 components and 25 screens in two themes and are green.
- `grep -rn "#da2128" agentcore/src/frontend/src/` returns zero lines outside `src/assets/`.

**Smoke tests**
```bash
docker compose -f deploy/compose/docker-compose.yml up -d nginx shell agentcore-frontend helix-frontend
for p in / /app /helix; do
  code=$(curl -s -o /dev/null -w '%{http_code}' "http://localhost$p")
  [ "$code" = "200" ] && echo "PASS $p" || echo "FAIL $p ($code)"
done

# one origin, one session: the cookie must carry across products
curl -s -c /tmp/j -X POST http://localhost/api/v1/login \
  -d 'username=demo&password=demo' >/dev/null
curl -s -b /tmp/j -o /dev/null -w 'agentcore:%{http_code}\n' http://localhost/api/v1/whoami
curl -s -b /tmp/j -o /dev/null -w 'helix:%{http_code}\n'     http://localhost/helix/api/v1/me
# both 200 with no second login

# the functional tokens are untouched
npm --prefix agentcore/src/frontend run test:tokens-baseline
# FAIL on any --datatype-*, --jse-*, --status-*, --node-*, --ag-* drift, both themes

# the purge trap
npm --prefix helix/frontend run build
grep -q "pwc-ui-sentinel" helix/frontend/dist/assets/*.css \
  && echo "PASS: package classes survived purge" || echo "FAIL: purged"
```

**Done when** — a developer browses `http://localhost`, logs in once, and reaches both products without signing in again, with every screen rendering from one token package and the functional colour tokens provably untouched.

---

### FND-10 · The shell — login, product picker, nav registry, route contract

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 0 · Tue 4 Aug – Fri 7 Aug 2026 |
| **Effort** | 3.5 engineer-days |
| **Depends on** | FND-09, FND-05 (the mock) |
| **Blocks** | X12 — FE, PLAT's admin screens, AUTO's catalogue screens; the demo's Act 0 |
| **Screens** | Sign-in / SSO & Step-up MFA *(B)* · Product Picker *(shell)* · Access Denied / Insufficient Scope *(B)* |
| **Tables** | none |

The shell is the one genuinely shared application: login, product picker, and every administration screen. It is also where the two divergent authorisation models in AgentCore's frontend get collapsed into one, which must happen before any screen is built on top of either.

**Subtasks**

- **FND-10.1** — Login and picker
  - FND-10.1.a — **Sign-in / SSO & Step-up MFA** on `platform/shell`, Entra OIDC through the existing MSAL `idToken` verification against the `login.microsoftonline.com` JWKS. AgentCore is materially closer to Entra-native than assumed; the gap is bindings and scopes, not authentication.
  - FND-10.1.b — Set `access_token_ag` with `path: "/"`, `sameSite: "lax"` and **no `domain` attribute** — a host-only, JS-readable cookie. Two hostnames cannot share a session; one origin makes cross-product continuity free.
  - FND-10.1.c — **Product Picker** driven by `GET /platform/v1/me/entitlements`. A product the org is not entitled to is **omitted, not greyed** — existence never leaks. `custom-product-selector.tsx` is literally `export function CustomProductSelector() { return <></>; }` today, is already rendered by `appHeaderComponent/index.tsx:127`, and is gated behind `ENABLE_AGENTCORE` which `feature-flags.ts:10` sets to `false` — verified. **The cheapest possible respect for the requirement: a two-file change with no router or sidebar edits.**
  - FND-10.1.d — **The hard rule, and a picker screen actively invites the wrong implementation:** `org_id` resolves from the **verified token** and never from a header, a path parameter or a scope the user selected.
  - FND-10.1.e — Test **both** single-product configurations in CI, not only the both-enabled case. Every shared surface must function with either product's rows absent.
- **FND-10.2** — The route contract and the nav registry
  - FND-10.2.a — Convert the 791-line `sideBarFolderButtons` to a declarative `NavItem[]` registry: `{ key, label, route, requiredActions[], product, section }`.
  - FND-10.2.b — **Retire `rootVisiblePermissions`**, a hardcoded six-key allowlist that is a *second, divergent* authorisation model — under it root sees six sidebar items while `ProtectedPermissionRoute` grants it every route.
  - FND-10.2.c — Publish the route tree so two products cannot invent divergent ones, and enforce Doc 16's name-parity rule in CI: **nav label = route = directory = permission key.**
  - FND-10.2.d — Add the CI grep asserting zero `role ===`, `role ==` or `user.role` comparisons in any routing or rendering decision across all three frontends. *A page renders iff the subject is allowed one of its required actions.*
- **FND-10.3** — `@pwc/platform-screens` as a route subtree
  - FND-10.3.a — `/platform` is **not a separate SPA.** It is a route subtree exported by `@pwc/platform-screens` and spliced into whichever product router is mounted, which is what preserves the persistent chrome and the global ⌘K.
  - FND-10.3.b — Only `/ops` — the Root-only Platform Operations console, 8 screens including Schema Migration State — is a genuinely separate app, because it must remain usable when the tenant apps are down or mid-migration.
  - FND-10.3.c — **Module federation is rejected**, on a demonstrable failure mode: on Vite 6 it requires singleton negotiation across React, TanStack Query, Zustand and **17 `@radix-ui/react-*` packages** whose composition is context-based, so a `Trigger` from one instance inside a `Root` from another **silently does nothing** — and there are zero stories in the repository to catch it. Iframes are rejected: they kill the mandated global ⌘K, clip Radix portals at the frame boundary, and make every deep link a two-level URL problem.
- **FND-10.4** — Denial as a first-class screen
  - FND-10.4.a — **Access Denied / Insufficient Scope** returns the machine-readable `reason_code` and the correct remediation path, never a dead end and never a toast.
  - FND-10.4.b — Wire the four S-group empty states — no workspace, no connection, no lake, no concept — as real components from day one.
- **FND-10.5** — Terminology, in JSON values only
  - FND-10.5.a — Department → **Workspace**, Department Admin → **Workspace Admin**, Connectors → **Connections**, Agent Control Panel → **Agent Runtime**, root → **Platform Operator** (UI only). This is cheap: `react-i18next` with natural-language keys, `en-US/translation.json` already contains `"Department": "Department"`, and every nav and menu label routes through `t()` across 1,769 call sites. It is an edit to JSON **values**, reversible by reverting one line.
  - FND-10.5.b — **Do not rename the schema.** `department_id`, `dept_id`, `parent_dept_id` and every `view_*` permission key stay. API responses keep `department_id`/`department_name` for one release with `workspace_id`/`workspace_name` added as aliases.
  - FND-10.5.c — **Developer → Creator and Business User → Consumer are BLOCKED and stay blocked.** The two roles hold byte-identical 29-key permission lists, so renaming them to two Helix roles with materially different authority ships a distinction the backend does not enforce. Record it; do not do it.

**Acceptance criteria**
- One login at `http://localhost` reaches both products with no second sign-in.
- The picker omits an unentitled product entirely — it is absent from the DOM, not hidden by CSS.
- `grep -rn "role ===\|role ==\|user\.role" */frontend/src /platform/shell/src` returns zero routing or rendering decisions.
- `rootVisiblePermissions` does not exist.
- The name-parity CI rule fails a deliberately mismatched nav label.
- Both single-product CI configurations pass, and the Helix bundle contains neither "AgentCore" nor "MiCore".
- An unauthorised route renders the Access Denied screen with a `reason_code`, not a blank page.

**Smoke tests**
```bash
# the picker must OMIT, not grey
curl -s -b /tmp/j http://localhost/ | grep -ci "agentcore"
# with entitlements = [helix] only, expect 0

# no role-string authorisation anywhere
grep -rnE "role\s*===|role\s*==|user\.role" \
  agentcore/src/frontend/src helix/frontend/src platform/shell/src \
  --include=*.tsx --include=*.ts | grep -v "\.test\." | wc -l    # 0

# the second authorisation model is gone
grep -rn "rootVisiblePermissions" . | wc -l                       # 0

# both single-product builds
ENABLE_AGENTCORE=false npm --prefix platform/shell run build && echo "PASS helix-only"
ENABLE_HELIX=false     npm --prefix platform/shell run build && echo "PASS agentcore-only"
grep -ric "agentcore\|micore" helix/frontend/dist/ | awk -F: '{s+=$2} END{print s}'   # 0
```

**Done when** — one sign-in reaches both products, the picker is driven by verified entitlement claims, and no screen anywhere decides what to render from a role string.

---

### FND-11 · The local development environment — ten processes, cold start, smoke script

| | |
|---|---|
| **Owner** | Ather |
| **Sprint** | 0 · Wed 5 Aug – Fri 7 Aug 2026 |
| **Effort** | 2.0 engineer-days |
| **Depends on** | FND-01, FND-09, FND-12 (ramp complete) |
| **Blocks** | the weekly integration checkpoint; FND-15 |
| **Screens** | backend only |
| **Tables** | none |

The first task of a new joiner: hard-edged, obviously testable, and genuinely needed by everyone. Nineteen processes exist in the full topology; **ten are the minimum to see something working**, and the startup order is load-bearing because the control plane must be up before either product or a fresh login fails until 8007 answers.

**Subtasks**

- **FND-11.1** — `deploy/compose/docker-compose.yml`
  - FND-11.1.a — The ten-process minimum: `postgres` 5432 (one database, `agentcore`, three namespaces), `redis` 6379, `platform-api` 8007, `shell` 3100, `model-service` 8001, `agentcore-backend` 7860, `agentcore-frontend` 3000, `helix-core` 8100, `helix-frontend` 3200, `nginx` 80.
  - FND-11.1.b — A `full` profile adding the other nine: `mcp-service` 8002, `pinecone-service` 8003, `graph-rag-service` 8004, `guardrails-service` 8005, `region-gateway` 8006, `helix-gateway` 8101, `helix-workers` 8102, `helix-sandbox` 8103, `helix-copilot` 8104. Workers and sandbox bind **health and metrics ports** — "no endpoint" means no business endpoint, not no socket, and a portless worker cannot be distinguished from one wedged on a poisoned message.
  - FND-11.1.c — `depends_on` with real healthchecks encoding the startup order: postgres and redis → platform-api → model-service → products → nginx.
  - FND-11.1.d — One `CREATE EXTENSION` pass for all six extensions in the init script.
- **FND-11.2** — Migrations, in the right order
  - FND-11.2.a — An init container running the three lineages in order: AgentCore, then platform, then Helix. **The one genuine cross-lineage ordering constraint is that `platform_` catalogue parents exist before Helix's foreign keys**, enforced by gate ordering rather than by locks.
  - FND-11.2.b — Seed script creating one org, one domain, two workspaces, and the nine subjects of FND-05.3.b.
- **FND-11.3** — The cold-start smoke script
  - FND-11.3.a — `deploy/compose/smoke.sh`: `docker compose down -v && docker compose up -d`, wait for every healthcheck, then assert each of the ten processes answers, one login succeeds, the picker shows two products, and one AgentCore agent runs end to end.
  - FND-11.3.b — Print a single `PASS`/`FAIL` line per process and exit non-zero on any failure, so it can be a CI job as well as a developer command.
  - FND-11.3.c — Time it. Record the cold-start duration in the README; a checkpoint that takes forty minutes to start does not get run.
- **FND-11.4** — Developer documentation
  - FND-11.4.a — `deploy/compose/README.md`: prerequisites, the one command, the ten-process table with ports, the startup order and why it matters, and the "if you would rather not run nginx" fallback of pointing the shell's Vite proxy at the other two and browsing `http://localhost:3100`.
  - FND-11.4.b — State plainly what must **not** be done: opening the three Vite servers on their own ports and expecting login to carry across. It will not, and the resulting bug is the system working as designed.
  - FND-11.4.c — Record the one genuine gap: **there is no Dockerfile for the AgentCore monolith**, and the only `uvicorn.run` in the code binds `127.0.0.1` with `reload=True`. How 7860 is served in production must come from the deployment pipeline, not the repository. Write the local Dockerfile; flag the production question as open.

**Acceptance criteria**
- `docker compose up -d` from a cold, volume-less start brings all ten processes to healthy.
- `smoke.sh` exits 0 and prints ten `PASS` lines.
- The `full` profile brings all nineteen to healthy.
- Starting AgentCore before the control plane produces a **clear, typed** failure rather than a stack trace.
- The README's cold-start time matches the measured time within 20%.

**Smoke tests**
```bash
cd deploy/compose && docker compose down -v && docker compose up -d
./smoke.sh
# expected, in order:
#   PASS postgres 5432        PASS redis 6379
#   PASS platform-api 8007    PASS model-service 8001
#   PASS agentcore 7860       PASS agentcore-frontend 3000
#   PASS helix-core 8100      PASS helix-frontend 3200
#   PASS shell 3100           PASS nginx 80
#   PASS login -> picker shows 2 products
#   PASS agent run end to end
#   COLD START: NNNs

docker compose --profile full up -d && ./smoke.sh --full   # 19 PASS lines

# the startup-order failure must be legible
docker compose stop platform-api && docker compose restart agentcore-backend
curl -s http://localhost/api/v1/whoami | jq -e '.error.reason_code' \
  && echo "PASS: typed error, not a stack trace"
```

**Done when** — any developer clones the repository and reaches a working login-to-agent-run in one command, and the checkpoint room can do the same on a shared machine.

---

### FND-12 · Ather ramp-up

| | |
|---|---|
| **Owner** | Ather |
| **Sprint** | 0 · Thu 30 Jul – Mon 3 Aug 2026 |
| **Effort** | 3.0 engineer-days · **produces no code, and is budgeted as a cost** |
| **Depends on** | none |
| **Blocks** | FND-11 |
| **Screens** | none |
| **Tables** | none |

A new joiner on a 34-day programme with two unfamiliar products. Three days of ramp is the honest number and it is stated rather than hidden inside a task. The deliverable is not knowledge; it is a written list of what the documents do not answer, which is the most useful thing a fresh reader produces and the thing nobody else on the team can produce any more.

**Subtasks**

- **FND-12.1** — Read, in this order
  - FND-12.1.a — `07_Platform_Control_Plane.md` in full. It governs.
  - FND-12.1.b — `01_As_Is_Baseline.md` — what actually exists in AgentCore today, including the boot hazards.
  - FND-12.1.c — `clarifications2.0.md` Parts 3, 5 and 6 — folder structure, ports, and the dev URL.
  - FND-12.1.d — `01_RBAC_and_Approval_Workflows.md` — the six personas and the three non-persona identities. **Note the three corrections before starting PLAT work: there is no "Org Admin"; "Domain Admin" is a UI label for Workspace Admin bound at domain scope; and there is no Auditor role — Doc 01 deletes it explicitly three times, replacing it with `ledger.read` as a free-standing time-boxed capability.**
- **FND-12.2** — Run it
  - FND-12.2.a — Bring up all nineteen processes at least once, by hand, in the right order, and record what broke.
  - FND-12.2.b — Build and run one AgentCore agent end to end on the canvas, including a Registry Model node and a Human Approval node.
  - FND-12.2.c — Read the Helix schema pack file by file and draw the scope tree — org → domain → workspace → lake → product — by hand.
- **FND-12.3** — Produce the artefact
  - FND-12.3.a — `docs/onboarding-questions.md`: every question the documents did not answer, every contradiction found between two of them, and every place a claim could not be traced to a file. **Cross-check against §12 of this document — a question already listed there is a confirmation; a question not listed there is a finding.**
  - FND-12.3.b — Present it at the Wednesday 5 August stand-up, in ten minutes.

**Acceptance criteria**
- `docs/onboarding-questions.md` exists with at least fifteen entries, each naming the document and the passage.
- Ather has independently run one AgentCore agent end to end.
- The persona correction is acknowledged in writing before any PLAT work begins.

**Smoke tests**
```bash
# the only mechanical check that matters here
test -s docs/onboarding-questions.md && \
  [ "$(grep -c '^- ' docs/onboarding-questions.md)" -ge 15 ] && \
  echo "PASS: ramp artefact produced"
```

**Done when** — Ather has run both products end to end unaided and has presented a written list of at least fifteen unanswered questions to the team.

---

### FND-13 · The non-regression baseline — G1, G2, G3

| | |
|---|---|
| **Owner** | Basu *(G2, G3)* and Aditya *(G1)* |
| **Sprint** | 0 · Wed 5 Aug – Fri 7 Aug 2026 |
| **Effort** | 2.0 engineer-days |
| **Depends on** | FND-03; **a production database restore, which nobody currently owns providing** |
| **Blocks** | X13, X14 — all of DECO, and the `POST /api/v1/users/` facade in PLAT |
| **Screens** | backend only |
| **Tables** | none |

"No regressions" becomes evidence rather than an assertion at exactly this task and nowhere else. Three harnesses, all captured against a production restore, all re-run at every flag position for the rest of the programme.

**Subtasks**

- **FND-13.1** — G1 · the per-subject authorisation matrix
  - FND-13.1.a — For **every row in `public."user"`** on a production restore, resolve the full permission set under the legacy path and record it. **Not seven roles — N users.** A role×permission matrix cannot detect a subject whose bindings differ from their scalar role, a subject holding different roles at different scopes, or scope flattening; it would read zero mismatches while every one of those shipped.
  - FND-13.1.b — Resolve through `_get_permissions_for_role_db`, the **database** path, not the `ROLE_PERMISSIONS` constant. Non-root resolution reads the database, so a snapshot taken from the constant proves nothing.
  - FND-13.1.c — Store as a content-addressed artefact and write the comparator that diffs a later run against it exactly.
  - FND-13.1.d — Take the three gating measurements now, because each decides whether a later step is a footnote or a project: users with more than one active org membership; users whose scalar `role` disagrees with their membership `role_id`; and **users with zero active org memberships** — `POST /api/azure/sso` self-provisions a bare `User` with no memberships at all and `NEW_USER_IS_ACTIVE` defaulting `True`, so any Entra principal who has ever hit that endpoint has such a row, and they are structurally unrepresentable in a tenant-scoped `org_identities`.
- **FND-13.2** — G2 · endpoint reachability and body diff
  - FND-13.2.a — For sampled real subjects — **weighted to include every subject whose scalar role disagrees with their membership `role_id`** — call every route in `api/router.py` and record the status-code class.
  - FND-13.2.b — **And record the returned id set for every collection endpoint.** Status-code parity alone is not acceptable: a handler returning `200 []` because its permission list collapsed passes a status assertion perfectly.
  - FND-13.2.c — Assert coverage: every route in `api/router.py` is exercised by at least one subject, and every one of the seven roles appears at least once. A shadow window that has not exercised a route proves nothing about it.
- **FND-13.3** — G3 · response-shape snapshots
  - FND-13.3.a — Record request/response pairs for **all** branches of `POST /api/v1/users/`, including the create-or-**reactivate** org branch with its owner reassignment and the three reuse branches. Three properties the later facade must reproduce and earlier designs missed: lookup is by **normalised name** against a **globally unique** `organization.name`; a suspended org is silently **reactivated** rather than rejected; and `owner_user_id` is **reassigned to the newly created user**. Departments additionally carry `uq_department_org_name`.
  - FND-13.3.b — Record `GET /api/v1/users/`, `/whoami`, `/export-csv`, `/departments`, `/organizations` and `GET /api/registry`.
  - FND-13.3.c — Note in the artefact that `RegistryRead.organization_name` is populated by `getattr(user, "organization_name", None)` against the `User` **table** class, which has no such column, so the field is **always `null` in production today**. The moment a projection makes it resolvable it starts returning a value — probably a desirable fix, but a behaviour change on a published API that must ship announced and on its own.
- **FND-13.4** — Wire them into CI
  - FND-13.4.a — One workflow running all three and failing on any non-zero divergence, invoked at every flag position for the rest of the programme.
  - FND-13.4.b — Publish the three divergence counts to a dashboard read aloud every Monday stand-up.

**Acceptance criteria**
- G1 covers 100% of rows in `public."user"` on the restore, with the count recorded.
- The three gating measurements are recorded as numbers in `docs/production-facts.md`.
- G2 covers 100% of routes in `api/router.py` and all seven roles, and records id sets for every collection endpoint.
- G3 covers all branches of `POST /api/v1/users/` including reactivation.
- The CI workflow fails on a deliberately-introduced permission change and passes when it is reverted.

**Smoke tests**
```bash
python -m regression.g1 --dsn "$RESTORE_DSN" --out baselines/g1.json
jq -e '.subjects | length' baselines/g1.json
psql -tA "$RESTORE_DSN" -c 'SELECT count(*) FROM "user";'
# the two numbers must be equal — G1 is per-subject, not per-role

python -m regression.g1 --dsn "$RESTORE_DSN" --compare baselines/g1.json
# expect: DIVERGENCE 0

# the three gating measurements
psql -tA "$RESTORE_DSN" -c "
 SELECT 'multi_org',  count(*) FROM (SELECT user_id FROM user_organization_membership
        WHERE status IN ('accepted','active') GROUP BY 1 HAVING count(*)>1) x
 UNION ALL SELECT 'role_divergent', count(*) FROM \"user\" u
        JOIN user_department_membership m ON m.user_id=u.id
        WHERE u.role IS DISTINCT FROM m.role_id::text
 UNION ALL SELECT 'zero_membership', count(*) FROM \"user\" u
        WHERE NOT EXISTS (SELECT 1 FROM user_organization_membership o
                          WHERE o.user_id=u.id AND o.status IN ('accepted','active'));"

python -m regression.g2 --base-url http://localhost:7860 --out baselines/g2.json
jq -e '.route_coverage == 1.0 and .role_coverage == 1.0' baselines/g2.json \
  && echo "PASS: full route and role coverage"
python -m regression.g3 --base-url http://localhost:7860 --out baselines/g3.json
jq -e '.branches | index("org_reactivate_with_owner_reassignment")' baselines/g3.json
```

**Done when** — three baseline artefacts are committed, all three read zero divergence against the unchanged product, and a CI job re-runs them on every pull request touching `agentcore/`.

---

### FND-14 · `keyvault_master.env` rotation — **owned by the AgentCore team, tracked here**

| | |
|---|---|
| **Owner** | **AgentCore platform team** — *not the Helix programme* |
| **Sprint** | 0 · Thu 30 Jul – Fri 7 Aug 2026 |
| **Effort** | **0.0 engineer-days from this programme's budget** · tracking only |
| **Depends on** | none |
| **Blocks** | X35 — any Helix or platform work touching Azure Key Vault |
| **Screens** | none |
| **Tables** | none |

Urgent, real, and **separate from this plan**. `agentcore/scripts/keyvault_master.env` is git-tracked and not gitignored — verified, `git ls-files` returns it — carrying **27 real secret values across 18 commits since 14 March 2026**, including the HS256 signing key that also seeds the Fernet credential-encryption derivation. A compromise that could read it would both mint AgentCore root tokens and decrypt AgentCore's credential store. This programme does not own the remediation and must not absorb it; it tracks it, because Helix must never adopt that seeding pattern and no Helix work may touch the vault until rotation has happened.

**Subtasks**

- **FND-14.1** — Escalate and track
  - FND-14.1.a — Raise it with the AgentCore platform team on **day 1**, in writing, with the commit count and the date range.
  - FND-14.1.b — Obtain a named owner and a target date. Record both in `docs/production-facts.md`.
  - FND-14.1.c — Report status at Gate A whether or not it has moved.
- **FND-14.2** — State the order, because it is counter-intuitive and gets reversed
  - FND-14.2.a — **Rotation must precede deletion.** Deleting the file first leaves live credentials in history with no rotation done and removes the inventory of what needs rotating.
  - FND-14.2.b — Rotate all 27 values, then gitignore, then purge history, then verify the running estate against the new values.
- **FND-14.3** — The secondary item, at lower severity
  - FND-14.3.a — `agentcore/src/services/region-gateway/regions.json` is git-tracked and carries a literal `api_key` value for all three regions. Add it to the same rotation list at lower severity, and **do not let it dilute the primary item.**
- **FND-14.4** — The programme's own rule
  - FND-14.4.a — Add a CI secret-scanning gate over the whole monorepo, failing the build on a committed credential pattern, so this class of defect cannot recur in `platform/` or `helix/`.

**Acceptance criteria**
- A named owner and a target date exist in `docs/production-facts.md`.
- The secret-scanning CI gate is live over the whole monorepo and fails on a planted test credential.
- Gate A reports the rotation status as a fact, whatever that fact is.

**Smoke tests**
```bash
git ls-files agentcore/scripts/keyvault_master.env      # currently returns the path
git log --oneline -- agentcore/scripts/keyvault_master.env | wc -l   # currently 18

# the programme's own guard, which must be live regardless
echo 'AWS_SECRET_ACCESS_KEY=AKIAIOSFODNN7EXAMPLEKEY' > /tmp/planted.env
cp /tmp/planted.env platform/backend/.env.test && git add -f platform/backend/.env.test
git commit -m "test" 2>&1 | grep -qi "secret" && echo "PASS: scanner blocks"
git reset --hard HEAD~0 && rm -f platform/backend/.env.test
```

**Done when** — a named owner and a date are recorded, the monorepo secret scanner is live and blocking, and the status is reported at Gate A.

---

### FND-15 · Freeze the demo script, and rehearse the cold start

| | |
|---|---|
| **Owner** | all five, chaired by Pranjal |
| **Sprint** | 0 · Fri 7 Aug 2026 *(0.5 d)* — rehearsed again Thu 3 Sep *(inside Gate C)* |
| **Effort** | 0.5 engineer-days in Sprint 0 |
| **Depends on** | FND-11 |
| **Blocks** | X32 — the demo itself |
| **Screens** | the ~35 of §2.1 |
| **Tables** | none |

A demo script frozen on 7 August is a scope contract every track can build against. A demo script written on 2 September is a discovery exercise. This task turns §2.1 into a signed artefact and proves the cold-start path once, five weeks early, when there is still time to change something.

**Subtasks**

- **FND-15.1** — Freeze the script
  - FND-15.1.a — Copy §2.1 into `docs/demo-script.md`, one numbered step per click, each naming its screen from the 223-inventory, its owning prefix and its owner.
  - FND-15.1.b — Copy the eighteen rows of §2.2 into the same file as a checklist, with the gate at which each is proved.
  - FND-15.1.c — Have each of the five developers sign the rows they own. **A row nobody signs is cut on 7 August, not discovered as unowned on 3 September.**
- **FND-15.2** — Freeze the screen list
  - FND-15.2.a — Enumerate the ~35 screens the thread touches and mark every other screen in the 223 as out of scope for the demo. Any addition after 7 August comes out of the §7.5 cut list, not out of slack — there is one day of it.
- **FND-15.3** — Rehearse the cold start
  - FND-15.3.a — Run `smoke.sh` from cold on the shared machine and time it.
  - FND-15.3.b — Walk the script as far as it currently goes — on 7 August that is Act 0 and part of Act 1 — and record where it stops.
  - FND-15.3.c — Re-run at each weekly checkpoint. **The recorded stopping point moving right every week is the single best progress signal the programme has**, and it is worth more than any burn-down chart because it is a demonstration rather than a claim.
- **FND-15.4** — The fallback
  - FND-15.4.a — Agree now that a recording is made on 3 September and that the presenter watches it. Agreeing this in August costs nothing; agreeing it in September is an admission.

**Acceptance criteria**
- `docs/demo-script.md` exists, is signed by all five developers against the rows they own, and names a screen from the inventory for every step.
- The ~35-screen demo list is frozen and the remaining screens are explicitly marked out of scope.
- The cold-start rehearsal has run, is timed, and its stopping point is recorded.
- The weekly re-run is on the checkpoint agenda.

**Smoke tests**
```bash
test -s docs/demo-script.md
grep -c '^| [0-9]' docs/demo-script.md            # 18 checklist rows
grep -c '^### Step' docs/demo-script.md           # 21 script steps
# every step names an owner
! grep -E '^### Step' -A2 docs/demo-script.md | grep -q 'Owner: *$' \
  && echo "PASS: every step owned"

cd deploy/compose && time ./smoke.sh | tee ../../docs/rehearsal-$(date +%F).log
grep -c '^PASS' docs/rehearsal-$(date +%F).log     # rising each week
```

**Done when** — a signed, frozen demo script exists on 7 August, and the cold-start path has been walked once on the shared machine with its stopping point recorded.

---

### 11.16 · The Sprint 0 budget, reconciled

| Task | Owner | Days | Days 1–2<br>30–31 Jul | Days 3–5<br>3–5 Aug | Days 6–7<br>6–7 Aug |
|---|---|---:|---|---|---|
| FND-01 monorepo, ports, CI, two `git mv` | Basu | 2.0 | ●● | | |
| FND-02 `include_object` alone + soak | Basu | 1.0 | ● | *soaking* | *soaking* |
| FND-03 Gate 0 boot repairs | Basu | 2.5 | | ●●● | |
| FND-04 production facts | Aditya | 1.0 | ● | *(+1–3 contingency)* | |
| FND-05 contract + mock + `pcp-client` | Aditya | 3.0 | | ●●● | |
| FND-06 `platform_` namespace + 9 CI tests | Aditya | 3.0 | | ● | ●● *(1.5 spills to S1)* |
| FND-07 pack executable + prefix rewrite | Aman | 3.0 | ●● | ● | |
| FND-08 Helix lineage + conformance suite | Aman | 3.5 | | ●● | ●● |
| FND-09 tokens, three frontends, nginx | Pranjal | 3.0 | ●● | ● | |
| FND-10 shell, picker, nav registry | Pranjal | 3.5 | | ●● | ●● |
| FND-11 dev compose + smoke script | Ather | 2.0 | | ● | ● |
| FND-12 Ather ramp | Ather | 3.0 | ●● | ● | |
| FND-13 G1 / G2 / G3 baseline | Basu, Aditya | 2.0 | | | ●● |
| FND-14 keyvault rotation *(tracked)* | AgentCore team | 0.0 | *escalate* | | *report* |
| FND-15 demo script frozen + rehearsal | all | 0.5 | | | ● |
| **Total** | | **33.0** | | | |
| Ather pairing and shadowing, unallocated | Ather | 2.0 | | | |
| **Sprint 0 capacity** | | **35.0** | | | |

Per developer: Basu 7.0 · Aditya 7.0 · Aman 6.5 + 0.5 (FND-15) · Pranjal 6.5 + 0.5 (FND-15) · Ather 7.0. **The budget balances exactly, and FND-04's 1.0–3.0 remediation contingency has nowhere to come from except FND-06's Sprint 1 spill.** That is the first place Sprint 0 will hurt, and it is named here rather than discovered on 4 August.

---

## Risks specific to this workstream

**R1 · The critical path has one day of slack and three chains within two days of it.** §6.1 gives 29.0 chained engineer-days against 27 working days before the demo, closed only by three deliberate interventions — contract-first parallelisation, landing the catalogue shells in Sprint 0, and cutting the demo from four canvas nodes to two. *Impact:* the demo does not happen on 4 September. *Mitigation:* Gate C sits on Thursday 3 September specifically so a red gate has a working day of runway; the weekly checkpoint's recorded stopping point is the early-warning signal; and the fallback recording is agreed in August rather than negotiated in September. *Residual:* high. A single two-day slip anywhere on the orange path consumes all the slack and more.

**R2 · The burn-down does not close and the cut list only closes the optimistic half of it.** §7.3 gives a deficit of 24 to 97 engineer-days against a compressed P0 of 172–245. The §7.5 cut list recovers 53.5. *Impact:* the programme ships the golden thread plus 60–75% of P0, and P1 at zero, against a plan that many readers believe delivers P0+P1. *Mitigation:* say so now, in writing, with the arithmetic — which is what §7 is. Choose option A, B or C explicitly at the 13 August checkpoint, not at the 15 September close. *Residual:* high, and it is a funding risk rather than an engineering one.

**R3 · The single database makes blast radius and point-in-time recovery all-or-nothing across three products.** **You cannot restore Helix to Tuesday without restoring AgentCore to Tuesday.** One bad migration, one `DROP SCHEMA public CASCADE`, one disk-full, one exhausted connection limit takes down all three. *Impact:* an incident in any product is an incident in all three, and the restore rehearsal is a **three-product exercise with the AgentCore team in the room**, not a Helix drill. *Mitigation:* three separate Alembic lineages with three version tables and three advisory locks; migrations from Jobs, never from request-serving processes; every revision reversible and its `downgrade()` executed in CI. *Residual:* accepted by client ruling, recorded in `07 §9.4`, **not mitigated away and not presentable as mitigated.**

**R4 · The product boundary is a privilege table and three Python functions, not a property of the server.** Under three databases a connection to `agentcore` could not name a `helix_` table. It is now maintained by `GRANT` discipline plus three `include_object` filters, all editable by anyone with commit access or a `psql` prompt. AgentCore's filter failing is **loud** — `RuntimeError` at boot, unmissable. Helix's or platform's failing is **quiet** — a generated script containing `drop_table` for foreign tables, reaching production only if a human does not read it. *Mitigation:* `test_autogenerate_emits_no_foreign_drop` exists specifically for the quiet failure; `test_grants_are_namespace_exclusive` asserts the granted set equals the checked-in list exactly; every migration calls its own reconciler as its final step. *Residual:* medium and permanent. A table created outside a migration — by a hotfix, by an operator, by `create_all` — is granted by default privileges or by nothing, and in neither case by review.

**R5 · If AgentCore connects as the Flexible Server administrator, every isolation test in this programme passes while proving nothing.** The only checked-in evidence, `scripts/keyvault_master.env:6`, names username `postgres`. *Impact:* remediation costs 1–3 engineer-days inside a Sprint 0 that balances exactly, and every tenancy claim in every document is void until it closes. *Mitigation:* FND-04 runs on **day 1**, not day 5; the remediation is understood and contained; the `ddl_command_end` event trigger closes the residual namespace-squatting hole. *Residual:* medium, but it is a *known* unknown with a one-query answer and a costed fix, which is the best state an unresolved blocker can be in.

**R6 · Five backend engineers own 183 net-new screens with no frontend or design-system lead.** The assumption carrying the entire UI build currently lives in a spreadsheet cell comment. §8.1 ratifies it explicitly with one condition — that FE front-loads the shared substrate under one owner — but ratifying an assumption does not make it true. *Impact:* if UI does not compress 3–5×, §7.3's optimistic end moves by the whole UI figure, roughly 40 engineer-days, and option B stops being achievable. *Mitigation:* the visual-regression suite lands before anything visual ships; the `NavItem[]` route contract and the token package are one owner's work and land in Sprint 0; the weekly checkpoint measures screens actually merged against screens planned, from week one. *Residual:* high, and it is the risk most likely to be invisible until week four.

**R7 · The mock proves less than it appears to.** Four workstreams build against Prism from 10 August. A mock has no RLS, no triggers, no SQLSTATE `28000`, no token lifetime and no revocation latency. *Impact:* a screen that works perfectly against the mock and returns zero rows against the real namespace — the hardest failure mode in this design to diagnose, because a `GRANT` without a matching RLS policy returns zero rows and presents as missing data. *Mitigation:* the daily contract-conformance job runs from the day the real service first answers; Gate B's B1 requires `/me/capabilities` to answer from the **real** namespace; X33 makes the `SELECT` allow-list *and* the matching policies one deliverable, never two. *Residual:* medium.

**R8 · Three external decisions have no engineering lever and all three gate work in Sprint 0 or Sprint 1.** The PwC Brand orange ruling gates the token set, therefore the shell, therefore every screen; the Monotype/Linotype webfont licence gates the type scale; and the Azure OpenAI Modified Abuse Monitoring application gates whether any model may serve content-classed prompts at all — without it the shipped schema's own CHECK constraint forbids activating one. *Mitigation:* ship `#D04A02` and Arial as defensible working defaults with the decisions flagged; file the Azure application in week one, because it is paperwork with weeks of lead time and it sits on the critical path whether or not anyone puts it there. *Residual:* medium for brand, **high for the Azure application**, which nobody on this team can accelerate.

**R9 · In-flight approvals have no clean migration.** The writer flip and the token cutover both cross a boundary that live approval requests sit on top of. *Impact:* a freeze-and-drain with an unbounded tail, or resolved approvals that lose their policy snapshot. *Mitigation:* schedule both cutovers immediately after a checkpoint, drain first, and treat a non-empty queue as a blocker rather than a delay. *Residual:* medium, and it is the risk most likely to be discovered during the cutover rather than before it.

**R10 · The plan balances to the last engineer-day.** §8's register totals exactly 170.0 against a budget of exactly 170.0, and §11.16's Sprint 0 totals exactly 35.0 against exactly 35.0. *Impact:* there is no capacity for anything unforeseen, including a single public holiday, a single sick day, or FND-04's own remediation contingency. *Mitigation:* none available inside the budget. **This is a warning, not a mitigation, and it is the honest reason §7.6 recommends option A.** *Residual:* high.

---

## Open questions

Each is stated as a question, with what is known, why it matters, and who must answer. **Nothing below has been guessed at, and where a document in this set states a value that could not be verified against a file, it is listed here rather than repeated.**

1. **🔴 BLOCKING · What database account does AgentCore connect as in production, and does it own the 69 existing tables?** The only checked-in evidence is `scripts/keyvault_master.env:6`, which names username `postgres` in a `localhost` string — a development value that may not be production, but the only artefact in the repository and it points the wrong way. If the answer is the Flexible Server administrator, condition 4 of `07 §6.2a` does not hold and no document in this set may claim the boundary between products is enforced. Ownership determines the size of the remediation. *Owner: AgentCore platform team. Answer required by D2 (Fri 31 Jul) — it is FND-04.1.a.*

2. **🔴 BLOCKING · Which data model is the build target — 189 tables, 191, or 48?** The executable SQL is 189 by direct count; Doc 16, the SDD and the architecture deck say 191; `Context_Helix_Data_Architecture` consolidates ~140 entities into ~48 tables with JSONB columns and `kind` discriminators — and it is **v2.0 while the others are v1.0 and same-dated**, so the newest artefact specifies the smallest model, inverting the SDD's own precedence rule. **No track can safely persist anything until this is ruled**, and the rework cost grows with row volume rather than with elapsed days. Recommendation: adopt 189 as the physical target and re-position the v2.0 paper as the logical model. *Owner: architect. Required before FND-07 completes, D4.*

3. **Is `stage` dropped from `concepts` and `derivation_jobs`, or restored?** It is a design decision with product-visible uniqueness semantics, not a build-break for the first engineer who hits it. And rule separately on why `concept_embeddings.stage` survives while its parent's does not. *Owner: the Doc 06 owner. Required by D3.*

4. **What is the PwC India public-holiday calendar between 30 July and 15 September 2026?** The 34-working-day count in §1 has not been checked against it. 15 August 2026 falls on a Saturday and costs nothing. **One public holiday landing on a working day removes five engineer-days from a budget with six.** *Owner: delivery lead. This week.*

5. **Who provides the production database restore, and by when?** G1, G2, G3, every dry run and every backfill's `--dry-run` depend on it. It is a prerequisite, not a test artefact, and **nobody currently owns providing it.** Without it, FND-13 cannot complete and DECO cannot start. *Owner: AgentCore platform team. Required by D5 (Wed 5 Aug).*

6. **Is the Flexible Server tier General Purpose or Burstable, and what is its configured `max_connections`?** Burstable disables the built-in PgBouncer, and the session-mode workaround leaks `app.org_id` across recycled backends — **Helix cannot share such a server at all.** The connection budget must be sized against the real tier: AgentCore's pool (20 + 30 overflow per worker × `(cpu_count()*2)+1` workers) plus the control plane plus five Helix services plus two moved microservices, against one ceiling. **No number is invented here.** *Owner: infrastructure lead. FND-04.2.*

7. **Where does the AgentCore backend actually run — Azure App Service or AKS?** Both signals are present: `agentcore-sa.azurewebsites.net` and `agentcore-eg.azurewebsites.net` against `AGENTCORE_IS_POD` and AKS managed-identity comments. And **there is no Dockerfile for the monolith** — the only `uvicorn.run` binds `127.0.0.1` with `reload=True`. How 7860 is served in production must come from the deployment pipeline, not the repository. *Owner: AgentCore platform team.*

8. **What is the CD mechanism, and is the substrate Kubernetes or Azure Container Apps?** Doc 10 specifies Kubernetes, Helm and GitOps; `TECH_STACK.md` says "You do not need AKS", selects Azure Container Apps, and then also selects Argo CD — a Kubernetes-native controller with nothing to reconcile on ACA. **This blocks the first infrastructure step.** *Owner: infrastructure lead.*

9. **Is 15 September a go-live or an internal pilot?** Security review, penetration-test procurement, DR rehearsal, hypercare and brand sign-off all turn on the label, and downstream activities key off it. Against 4–6% of the specified product, "Deployment to production" is a naming problem more than a scheduling one. *Owner: partner and delivery lead. Required before Gate B.*

10. **Which PwC orange is `--color-primary`, and where is the brand manual?** Three are in live official use: `#D04A02` (the theme accent in `CH_Architecture (1).pptx > ppt/theme/theme2.xml`), `#FD5108` (logo swoosh and PwC India publications) and `#F05422` (Global publications). **Neither supplied PDF is a brand manual** — one is a 20-page thought-leadership report, the other the 29th Global CEO Survey — so clear-space rules, minimum sizes, forbidden usages, the dark-mode palette and an SVG wordmark with a knockout variant are all unknown; only a raster asset exists on disk. *Owner: PwC Brand, via the delivery lead. Working default `#D04A02` ships in FND-09.*

11. **Who owns the MiCore name and the Motherson marks in the AgentCore UI, and may PwC re-theming remove them?** AgentCore is branded MiCore, ships `mothersonLogo.svg`, links to `motherson.com` from two files and carries `MiCore.support@motherson.com` on its support page. `src/assets/` stays blocked until this is answered. It also gates whether Helix may be sold into Motherson while Motherson runs AgentCore. **Commercial, not engineering.** *Owner: the client's commercial owner.*

12. **Has the Azure OpenAI Modified Abuse Monitoring application been filed, and what is its expected date?** Without it, Azure OpenAI retains prompts for 30 days, and the shipped schema's CHECK forbids `status = 'active'` with `data_retention_class = 'standard'` unless content is prohibited — so **the product is architecturally incapable of answering a governed question about anything sensitive** until it lands. Nobody on this team can accelerate it. *Owner: delivery lead. File it in week one.*

13. **Are the five missing Gateway scopes named?** `07` names four — `answer:read`, `search:read`, `concept:read`, `data:query` — while the six AgentCore invocation points need roughly nine. **No contract test can be written until the missing five are named**, and FND-05 must freeze the contract on 5 August. Recommended: `rule:evaluate`, `decision:evaluate`, `request:write`, `metrics:read`, `ledger:read`, `feedback:write`, with ROUTE folded into `decision:evaluate`. *Owner: architect. Required by D5.*

14. **Where is the `role_actions` seed matrix?** It does not exist on disk. Until it is published, **every capability claim in every design in this set is unfalsifiable**, including the client's own scenario — `developer → creator` does not confer lake or product creation, and Helix separately names `context_engineer`, `product_owner` and `data_steward`. The mitigation is `platform_binding_templates`, which makes the claim true at the *workspace* level with one act rather than false at the *person* level. Say it that way. *Owner: architect. Required before PLAT's Sprint 1 identity work.*

15. **Is advisory lock `880412` genuinely free on this server?** `112233` is verified at `alembic/env.py:95` and `770311` is ruled for the platform. **`880412` is proposed and verified against nothing.** Under one database the three genuinely share one keyspace, and a collision serialises a Helix migration against AgentCore's *boot* — so the symptom is a failed pod start, not a failed deploy. *Owner: architect + AgentCore platform team. FND-08.1.d.*

16. **Is the `platform_` `SELECT` allow-list one shared list or one per product?** One list is simpler; per-product is tighter and is the recommendation. Either way CI must assert the granted set equals the checked-in list **exactly**, and the RLS policies on those tables must admit the product roles under the same `org_id = platform_current_org()` predicate — a grant without a matching policy returns zero rows and presents as missing data. *Owner: architect. Required by D20 (Wed 26 Aug), X33.*

17. **How is the model registry's environment represented — the scalar `environment` column, the `environments` array added by revision `e0f1a2b3c4d6`, or both?** It must be ruled **before** the catalogue backfill, not during it. The vocabulary already disagrees in production: the backend is `{uat, prod}` defaulting `uat`; model-service is `{test, uat, prod}` defaulting `test`. The unified column takes the superset. *Owner: architect. Required before X18 (D19).*

18. **How many `model_registry` rows have `org_id IS NULL` today?** This decides whether the `NOT NULL` precondition of the catalogue phase is a formality or a data-cleanup exercise with a business question attached about which organisation orphaned rows belong to. Note that the root short-circuit in `_can_access_model` sits **above** the `org_id` check, so NULL-org rows *are* fully visible to root today. *Owner: Basu, measurable against the restore. Required before X18.*

19. **Does any AgentCore code path depend on the *thin* `connector_catalogue` shape rather than the richer unified one?** The reverse-direction shadow trigger at the catalogue flip must project every column AgentCore actually reads. **Unknown — must be verified before the flip, not during it.** *Owner: Basu.*

20. **Who owns and operates the self-hosted Langfuse, at what version and what capacity?** It is not a fourth namespace in the shared database and is not an exception to the prefix rule — it is a third-party product with its own schema and its own migration lineage on its own infrastructure. The two trace stores stay separate for **data-classification** reasons, not topological ones. *Owner: AgentCore platform team.*

21. **What are the production values of `OBS_PROVISIONING_ENABLED`, `PLATFORM_ROOT_EMAIL` and `REDIS_CLUSTER_POLICY`?** All three change the shape of a task rather than merely its configuration: the Langfuse decoupling is a no-op at one value and a live behaviour change at the other; `PLATFORM_ROOT_EMAIL` is a bootstrap backdoor with no expiry and no ledger; and if Redis Cluster is on — it defaults to true in code — the byte-identical rate-limit key trick is foreclosed and a hash tag must be adopted from the start, with `fail_mode` defaulting to `"open"` meaning unlimited spend across both products on a `CROSSSLOT`. **Read from the deployment; do not guess.** *Owner: AgentCore platform team. FND-04.2.e and FND-04.3.*

22. **Does `region-gateway`'s `backend_service_api_key` blast radius now extend past AgentCore?** `auth/utils.py:76-100` `_validate_service_api_key` returns a non-persisted `User(id=all-zeros, username='__region_gateway_service__', is_superuser=True, role='root')` with no `org_id`, on the **generic** `get_current_user` path — so it is root on every authenticated endpoint, not merely the dashboard subset its docstring implies. Under one database this needs tracing before the microservice boundary is closed. *Owner: Basu, during DECO.*

23. **Do the BRD, the ADD, the Product Vision Document, the Security Architecture and Access Control Matrix, and the CI/CD Design exist?** None is present at `helixdocx/helixdocx/` or `SemanticPlatform/`. They may exist in SharePoint. *Owner: delivery lead.*

24. **Is a security reviewer external to the build team procured, and what is the remediation window?** SAST, DAST and penetration testing currently appear as a final-week activity with no vendor, no lead time and no remediation window before a go-live in the same week. **Procurement has weeks of lead time; remediation needs weeks more.** *Owner: delivery lead. This week.*

25. **Is named SME capacity booked for the golden evaluation suite?** Doc 17 names 150–250 SME-hours per lake for a 300-case suite plus 40–60 hours for a ≥150-case judge-calibration set, redone on every judge-snapshot change, and the compound Prod floor requires n≥300. **If the suite stalls at ~80 cases — which is what happens when SME time is assumed rather than booked — every statistical ruling becomes unenforceable and the programme will have built gating it can never satisfy.** This is the binding constraint on the entire evaluation gate and it consumes people who are not engineers. *Owner: delivery lead. Book it as a named resource line, this week.*
