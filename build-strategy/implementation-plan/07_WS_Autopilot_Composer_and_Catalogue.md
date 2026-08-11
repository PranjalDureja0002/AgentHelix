# 07 · Workstream AUTO — Helix Autopilot, Composer and Catalogue Hub

**Prefix `AUTO` · Owner Pranjal · Sprint 2 (Mon 24 Aug – Fri 4 Sep 2026) · 6.0 funded engineer-days · 27.0 specified engineer-days**

This workstream builds the thing the client will point at when they say *"this is not another ETL tool."* It is the conversational front door to context engineering — **Brief → Plan → Approve → Execute → Resident** — where the reviewable **Composition Plan** replaces the chat transcript as the artefact of record, where multi-source compilation pauses at a **mediation checkpoint** so nothing unresolved is ever guessed, and where the Autopilot holds the acting person's permissions *exactly* and no more: it prepares, it never approves. It also builds the **Catalogue Hub** — the shelf of models, MCP servers, governed reference tools and platform Skills — which under the single-database ruling is no longer a Helix-local registry at all but a *view over the unified `platform_` catalogues*, a change from the original Doc 08 design that this document calls out in full because it moves ownership of three tables out of Helix and into the control plane. The workstream is specified in full here, at 27.0 engineer-days. It is funded at 6.0. §3 does that arithmetic in the open rather than pretending otherwise.

---

## 1 · What AUTO owns, and the four seams it does not

AUTO sits in the middle of five other workstreams and consumes all of them. Getting the seams wrong is the most likely way this workstream fails, so they are stated first.

| Concern | Owner | AUTO's relationship |
|---|---|---|
| Node/edge **type registry**, `helix_type_constraints`, typed edge vocabulary, source-wise sub-ontologies, **the Reconciliation Agent's matchers and `helix_graph_proposals` rows** | **GRAPH** · Pranjal · Sprint 1 | AUTO **calls** the reconciler and **consumes** its proposals. AUTO does not write a matcher. AUTO owns the *checkpoint* the proposals pause at and the *decisions* taken on them |
| Concept and edge **writes**, bitemporality, the Atlas Workbench, the Steward Review Queue, semantic diff rendering | **ATLAS** · Aman · Sprints 1–2 | AUTO's UNIFY phase writes concepts **through ATLAS's concept-write service**, never with its own INSERT. The same proposal renders as an Atlas conflict card and as an Autopilot decision — *same decision, two doors* |
| **Connections**, `discover()`, `read(spec)`, the connector SPI, credential brokering | **CONN** · Basu + Ather · Sprint 2 | AUTO's EXTRACT phase is a consumer of `discover()` and `read(spec)`. AUTO never talks to a customer database |
| **Approval engine**, role bindings, `/me/capabilities`, RS256 tokens, the ledger spine, **and the unified catalogue tables themselves** (`platform_model_groups`, `platform_model_endpoints`, `platform_mcp_servers`) | **PLAT** · Aditya (+ Ather) · Sprints 1–3 | AUTO **reads** the catalogue tables and **writes** only Helix-side mapping, budget, telemetry and grant rows. AUTO raises approval requests; it never adjudicates one |
| **Promotion**, gates, eval certificates, the judge harness, `Promote()` | **LIFE** · Aman · Sprints 2–3 | AUTO *requests* promotions on the operator's behalf and can never approve one. AUTO owns the `eval.judge` **slot carve-out**; LIFE owns what the judge then does |
| **Grants, the PEP, the Consumer Registry, the AgentCore canvas nodes, the marketplace** | **GATE** · Pranjal · Sprints 2–3 | `helix_mcp_tool_grants` hangs off GATE's `helix_consumption_grants`. AUTO defines the tool-grant shape; GATE owns the door it is issued through |

**One boundary worth stating in a sentence because it will otherwise be argued about in September.** The **Composer** is not a separate product surface from the Autopilot; it is the same compile pipeline with the plan made optional. `Composer / Lake Portfolio` is the entry screen for both, and the "Transform button" path of Doc 15 §3.4 is the identical `helix_jobs` row with `payload.plan_id = NULL`.

### 1.1 A verified correction to the screen inventory

`16_Product_UIUX_Strategy_and_Platform_Design.md` marks **Composer / Lake Portfolio** as 🟢 *exists* and **Autopilot Brief** / **Staged Compile Execution Stream** as 🟡 *partial*. Those markers describe a Helix prototype that is not in this repository. A recursive grep of `C:\Users\durej\Downloads\Helix\agentcore` for `autopilot` across `*.py` and `*.tsx` returns **zero files**; a grep for `composer` returns two unrelated files (`custom-mcp-url.ts` and `chat-view.tsx`). **Every screen in group E is net-new here, including the three the inventory says already exist.** Estimates in this document are built on that fact, not on the inventory's status column.

---

## 2 · Task register

| Id | Title | Owner | Sprint | Days | Depends on |
|---|---|---|---|---:|---|
| **AUTO-01** | Autopilot thread, brief intake, structured memory, and the minimal Lake Portfolio | Pranjal | 2 · D18–D19 | **1.0** | FND-07, FND-08, FND-05, PLAT `/me/capabilities` |
| **AUTO-02** | The Composition Plan as a reviewable artefact — schema, versioning, diff, approval | Pranjal | 2 · D19–D20 | **1.0** | AUTO-01, GRAPH cheap reconcile pass |
| **AUTO-03** | Staged compile — EXTRACT → RECONCILE → MEDIATE → UNIFY, the live stream, the mediation checkpoint | Pranjal | 2 · D20–D22 | **3.0** | AUTO-02, GRAPH-\* proposals, CONN connection lifecycle (X27), ATLAS concept-write |
| **AUTO-04** | The governance ceiling — delegated authorisation, dual attribution on four surfaces, request-only promotion | Pranjal | 2 · D23 | **0.5** | AUTO-03, PLAT approval engine (X16), LIFE promotion request |
| **AUTO-05** | Task-slot routing against the unified catalogue, and the `eval.judge` carve-out | Pranjal | 2 · D23–D26 | **0.5** | PLAT `platform_model_groups` / `platform_model_endpoints` (X18) |
| | **FUNDED SUB-TOTAL** | | | **6.0** | |
| **AUTO-06** | The Autopilot tool belt — twelve governed tools, allow/deny, `helix_tool_invocations` | Pranjal | — · **unfunded** | 1.5 | AUTO-04 |
| **AUTO-07** | Resident mode — the thread that never closes, diff-preview writes, file uploads in chat | Pranjal | — · **unfunded** | 2.0 | AUTO-06 |
| **AUTO-08** | The remaining Composer surfaces — full Lake Portfolio, Decision Log & Plan History, Proactive Notices | Pranjal | — · **unfunded** | 1.5 | AUTO-07 |
| **AUTO-09** | Catalogue Hub Home, Model Registry and the Model Registration Wizard | Pranjal | — · **unfunded** | 2.0 | AUTO-05 |
| **AUTO-10** | Task-Slot Mapping Editor and Candidate Mapping Eval Comparison | Pranjal | — · **unfunded** | 1.5 | AUTO-09, LIFE eval harness |
| **AUTO-11** | Rate limits and budgets — the token bucket, three levels, breach policy, the Cost & Budget Console | Pranjal | — · **unfunded** | 2.5 | AUTO-05 |
| **AUTO-12** | Governed reference tools — six kinds, effective-dated data, the admin surface | Pranjal | — · **unfunded** | 2.5 | AUTO-06, ATLAS concept model |
| **AUTO-13** | The MCP server catalogue, manifest pinning, re-approval, and per-consumer tool grants | Pranjal | — · **unfunded** | 2.5 | DECO `mcp_registry` name-uniqueness change, GATE grants |
| **AUTO-14** | The platform Skills shelf | Pranjal | — · **unfunded** | 1.0 | AUTO-06 |
| **AUTO-15** | Model rollouts — shadow and canary — and Model Scorecards | Pranjal | — · **unfunded** | 1.5 | AUTO-10, LIFE feedback signal |
| **AUTO-16** | Sensitivity-aware routing, AI Plane Status & Failover, FinOps Advisor, Per-Model Governance Dossier | Pranjal | — · **unfunded** | 2.5 | AUTO-11, AUTO-15 |
| | **UNFUNDED SUB-TOTAL** | | | **21.0** | |
| | **WORKSTREAM TOTAL** | | | **27.0** | |

Working-day index: **D18 = Mon 24 Aug**, D19 = Tue 25, D20 = Wed 26, D21 = Thu 27, D22 = Fri 28 Aug, D23 = Mon 31 Aug, D24 = Tue 1 Sep, D25 = Wed 2, D26 = Thu 3, **D27 = Fri 4 Sep (demo)**.

---

## 3 · The budget, done in the open

### 3.1 The register says 6.0 and the calendar says 5.0

`00_Plan_Overview_and_Sequencing.md` §8 allocates **AUTO 6.0** and **GATE 4.0** to Pranjal in Sprint 2, which is ten working days, D18–D27. But §6.1 pins two hard dates on the same person:

```
  X28   AUTO staged compile must PRODUCE REAL CONCEPTS by   D22 · Fri 28 Aug
  CP-8  GATE grant + one PEP + Consumer Registry starts at  D23 · Mon 31 Aug
  CP-9  GATE two canvas nodes                               D25 → D26
  D27   demo — not a construction day
```

So the days actually available are:

```
  AUTO window  D18 → D22   =  5 working days
  GATE window  D23 → D26   =  4 working days
  demo         D27         =  0 working days
                             ───
  Pranjal, Sprint 2, construction  9 working days
  Register allocation              10.0 engineer-days (AUTO 6.0 + GATE 4.0)
  Critical-path GATE segments      4.5 engineer-days (3.0 + 1.5)
                                   ─────
  OVERBOOKING                      −1.0 to −1.5 days, before any AUTO estimate is written
```

**This is not caused by my sizing. It is in the register as published.** The mitigation adopted here: **AUTO-01 + AUTO-02 + AUTO-03 = 5.0 days land inside the D18–D22 window and satisfy X28 and demo checklist row 8 on their own.** AUTO-04 (0.5) and AUTO-05 (0.5) are then interleaved into D23–D26 alongside GATE, which is where the overbooking bites. AUTO-04 is **not cuttable** — the governance ceiling is one of the four floors — so if a day must be found, it comes from AUTO-05, whose loss is described in §3.3.

### 3.2 The workstream as specified does not fit, by a factor of four and a half

```
  Specified                                27.0 engineer-days
  Funded                                    6.0 engineer-days
                                          ──────
  DEFICIT                                 −21.0 engineer-days   (−78%)
```

Pranjal's own capacity over the whole programme is 34.0 days and is already allocated to the last half-day: FND 7.0 + (GRAPH 6.0 + FE 4.0) + (AUTO 6.0 + GATE 4.0) + GATE 7.0 = 34.0. **There is no reserve inside this workstream, this person, or this sprint.** The 21.0 unfunded days can only land through option A of the overview §7 (extend the programme) or by moving Catalogue Hub to a different owner, which no other developer has room for either.

### 3.3 What 6.0 days actually buys, screen by screen

Twenty-three screens are in scope across groups **E** (8) and **M** (15). The funded set delivers **five**, one of them minimally.

| Screen | Group · Phase | Funded? | Task |
|---|---|:--:|---|
| Composer / Lake Portfolio | E · P0 | **partial** — create + list + open only | AUTO-01 |
| Autopilot Brief *(conversational intake)* | E · P1 | **yes** | AUTO-01 |
| Composition Plan Review & Approval | E · P1 | **yes** | AUTO-02 |
| Staged Compile Execution Stream | E · P1 | **yes** | AUTO-03 |
| Reconciliation Mediation Checkpoint | E · P1 | **yes** | AUTO-03 |
| Autopilot Resident Thread | E · P2 | no | AUTO-07 |
| Autopilot Decision Log & Plan History | E · P2 | no | AUTO-08 |
| Autopilot Proactive Notices | E · P3 | no | AUTO-08 |
| Catalogue Hub Home | M · P2 | no | AUTO-09 |
| Model Registry | M · P2 | no | AUTO-09 |
| Model Registration Wizard | M · P2 | no | AUTO-09 |
| Task-Slot Mapping Editor | M · P2 | no — **backend enforcement only** | AUTO-05 / AUTO-10 |
| Candidate Mapping Eval Comparison | M · P2 | no | AUTO-10 |
| Model Cost & Budget Console | M · P2 | no | AUTO-11 |
| Model Scorecards & Provenance | M · P3 | no | AUTO-15 |
| Sensitivity-Aware Routing Policy | M · P3 | no | AUTO-16 |
| AI Plane Status & Failover | M · P3 | no | AUTO-16 |
| FinOps Advisor | M · P3 | no | AUTO-16 |
| MCP Server Catalogue *(inbound)* | M · P3 | no | AUTO-13 |
| MCP Manifest Re-Approval | M · P3 | no | AUTO-13 |
| Governed Reference Tools Admin | M · P2 | no | AUTO-12 |
| Skills Shelf | M · P3 | no | AUTO-14 |
| Per-Model Governance Dossier | M · P3 | no | AUTO-16 |

**Zero of the fifteen Catalogue Hub screens are funded.** AUTO-05 delivers the *enforcement* — task-slot resolution, judge independence, region and retention refusals — as backend behaviour with no UI, configured by SQL seed. Say that to the client in August, not in September. The demo does not need a Catalogue Hub screen: demo step 5 reads the model dropdown from `platform_model_groups` and that is **DECO's** row 4, owned by Basu.

### 3.4 If a further day must be found

Cut in this order, and stop when the day is found:

1. **AUTO-05 entirely (−0.5).** Cost: no task-slot indirection at all in the demo build; the Autopilot's three slots (`autopilot.plan`, `autopilot.chat`, `autopilot.author`) resolve from a hard-coded environment variable exactly as AgentCore does today, and the `eval.judge` carve-out — a named floor in Doc 17 §H.6 — is **not enforced**. This must be recorded as a knowingly-deferred control, not as "not started".
2. **The Autopilot Brief's file-upload leg (−0.25).** Cost: the demo brief is typed prose only. Doc 15's worked examples all hinge on *"here's our KPI sheet (xlsx)"*, so this is the single most narrative-damaging quarter-day in the workstream.
3. **The plan semantic diff (−0.25).** Cost: plan v2 renders as a fresh document rather than as a change-set against v1, so "the plan revises" reads as "the plan was replaced".

Do **not** cut the `will_not_do` list, the `deterministic` flag, the mediation checkpoint, or dual attribution. Each is a differentiator the client has already been sold, and the first three are one line of code each.

---

## 4 · The invariants every AUTO task implements

These are stated once here and referenced by id from the tasks. They are not restated in each acceptance criteria block; they are additive to it.

### 4.1 INV-1 · The governance ceiling is absolute

**The Autopilot holds the acting person's permissions exactly, and never more.** Three implementation rules follow, and the third is the one that gets missed:

1. Every Autopilot-initiated call carries the **caller's** capability set, resolved through `pcp-client`'s `/platform/v1/me/capabilities` for the **principal of the current request**, on every request. There is no Autopilot service account, no Autopilot role, and no Autopilot row in `platform_role_bindings`.
2. `helix_autopilot_threads.owner_user_id` **is not an authorisation input.** It records who opened the thread. A resident thread is re-entered months later, possibly by a different person; if capability were derived from `owner_user_id`, the second person would silently act with the first person's authority. This is a privilege-escalation defect waiting in the shipped schema and AUTO-04.2 closes it with a test.
3. **It prepares; it never approves.** `POST` of an approval *decision* is unreachable from any Autopilot code path. Promotion is **request-only, permanently** (Doc 15 decision 2). The one apparent exception is not one: **plan approval is the operator's own approval against an ungated Dev lake** (Doc 01 posture *b*), so `helix_composition_plans.approved_by = the requesting user` is **legitimate and must not be routed through the approval engine** — wiring it there would make the engine's `CHECK (approver_user_id <> actor_user_id)` refuse every plan approval in the product.

### 4.2 INV-2 · Dual attribution on four surfaces

Every act the Autopilot performs is signed **`Maya (via Autopilot)`** — one human, one delegate, never anonymous — on all four of:

| Surface | Mechanism | Column / field |
|---|---|---|
| **The Ledger** | `helix_ledger_entries` | `actor_type = 'autopilot'`, `actor_id = <thread id>`, **`on_behalf_of_user_id = <the human>`**, `binding_id = <the binding that authorised it>` |
| **Git history** | signed commit into `helix_git_repositories.repo_ref` | author `"Maya <maya@…>"`, committer `"Helix Autopilot <autopilot@helix.local>"`, trailer `On-Behalf-Of: <user uuid>` |
| **The Atlas record** | concept frontmatter written by ATLAS's write service | `authored_by: "<user> (via Autopilot)"`, `assisted_by_model: "<group>@<snapshot>"` |
| **Approval requests** | `platform_approval_requests` | `actor_user_id = <the human>`, `payload.prepared_by = 'autopilot'`, `payload.thread_id` |

The rendering is FE's `DualAttributionStamp` component in the 48px chrome; AUTO's job is to populate the four data paths and to prove each one with its own test.

### 4.3 INV-3 · Persona matrix — Autopilot surfaces

The six personas, the three non-persona identities, and what each may do. Every row is a test in AUTO-04.3.

| Identity | Open a thread | Post a brief | Approve a plan | Decide a mediation item | Trigger execute | Request a promotion | Approve a promotion |
|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|
| **Super Admin** | ✅ ledgered glass-box read | ✅ | ✅ *(own lake only)* | ✅ | ✅ | ✅ | ✅ *(if not requester)* |
| **Domain Admin** | ✅ in domain | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ *(if not requester)* |
| **Workspace Admin** | ✅ in workspace | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ *(if not requester)* |
| **Creator** | ✅ own lakes | ✅ | ✅ **own plan** | ✅ | ✅ | ✅ | ❌ `403 approval.not_permitted` |
| **Reviewer** | ✅ read | ❌ `403` | ❌ | ✅ *(reviewer-assigned items)* | ❌ | ❌ | ✅ *(if not requester)* |
| **Consumer** | ❌ `404` — the lake does not exist for them | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Service Account** | ❌ `403 identity.not_interactive` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Root** *(AgentCore synthetic superuser, `auth/utils.py:76-100`)* | ❌ **hard refuse** `403 identity.synthetic_principal` | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Autopilot** *(the delegate itself)* | n/a | n/a | ❌ **never** | ❌ **never** | ✅ *(after a human approval, under §4.1)* | ✅ | ❌ **never** |

Two rows deserve their own sentence. **Consumer gets `404`, not `403`** — existence does not leak, the same rule the product picker follows. **Root is refused outright**: `auth/utils.py:76-100` returns a non-persisted `User(id=all-zeros, is_superuser=True, role=root)` on the generic `get_current_user` path, and an identity with no row in `platform_persons` cannot be dual-attributed, so it cannot be allowed to act through a delegate. That refusal is a one-line guard and a test, and it is in AUTO-04.

### 4.4 INV-4 · Persona matrix — Catalogue Hub actions

| Action | Super Admin | Domain Admin | Ws Admin | Creator | Reviewer | Consumer | Approval required |
|---|:--:|:--:|:--:|:--:|:--:|:--:|---|
| Register a **new provider** into `platform_provider_catalogue` | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | Self-provisioned + ledgered; Risk second signature for regulated tenants |
| Add a **model group under a cleared provider** | ✅ | ✅ | ✅ *(per org policy)* | ❌ | ❌ | ❌ | Lightweight — the vendor decision was made at provider level |
| Add an **endpoint** (region / snapshot) to a group | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | One request covering group + N endpoints |
| Attest **zero-retention / no-training** on an endpoint | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | Distinct `approval_decisions` row, own reason code |
| Map a slot **other than `eval.judge`** against a Dev lake | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | **None** — governance by cap, not ceremony |
| Map or remap **`eval.judge`**, or accept a judge calibration baseline | ✅ *(≠ requester)* | ✅ *(≠ requester)* | ✅ *(≠ requester)* | ❌ **carved out** | ✅ *(≠ requester)* | ❌ | **Reviewer or Ws Admin who is not the requester** |
| Set an org / workspace / slot **budget** | ✅ | ✅ *(domain)* | ✅ *(workspace)* | ❌ | ❌ | ❌ | None; ledgered |
| Register an **inbound MCP server** | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | Capability review + manifest pin |
| Grant a **tool to a consumer** | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | Rides the consumption grant's approval |
| Edit **reference-tool data** (FX rate, holiday, tax slab) | ✅ | ❌ | ✅ | ✅ *(steward action)* | ✅ | ❌ | Ordinary concept promotion |
| Register / version a **platform Skill** | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | propose → approve → version → audit |

### 4.5 INV-5 · Every denial is typed, and every empty state is designed

No `500`, no bare `403`, no spinner that never resolves. Every AUTO endpoint returns the platform's typed error envelope, and every AUTO screen implements its empty and error states.

```json
{ "error": { "code": "autopilot.plan.stale",
             "message": "The plan was revised after you opened it.",
             "reason_code": "PLAN_SUPERSEDED",
             "remediation": "Reload the plan to see version 3.",
             "correlation_id": "…", "ledger_id": null } }
```

| Code | HTTP | Raised when |
|---|:--:|---|
| `autopilot.thread.exists` | 409 | A non-archived thread already exists for the lake |
| `autopilot.brief.no_sources` | 422 | Brief posted against a lake with zero bound connections |
| `autopilot.plan.stale` | 409 | Approving a superseded plan version |
| `autopilot.plan.not_approved` | 409 | Execute called on a `draft` / `revised` plan |
| `autopilot.plan.empty` | 422 | Zero `helix_plan_items` — refuse rather than compile nothing |
| `autopilot.checkpoint.unresolved` | 409 | UNIFY attempted with `unresolved_count > 0` |
| `autopilot.capability.denied` | 403 | The **acting human** lacks the capability the tool needs |
| `identity.synthetic_principal` | 403 | Root / all-zeros principal reached an Autopilot route |
| `identity.not_interactive` | 403 | A service account reached an Autopilot route |
| `catalogue.slot.judge_carveout` | 403 | A Creator attempted to map `eval.judge` |
| `catalogue.slot.judge_family_collision` | 409 | Judge and answer slots resolve to the same `model_family` |
| `catalogue.endpoint.region_unverified` | 422 | Binding an endpoint whose `region = 'unverified'` |
| `catalogue.endpoint.retention_insufficient` | 422 | Routing content-classed input to a `standard`-retention endpoint |
| `catalogue.budget.exhausted` | 429 | Hard-capped budget breached; carries honest `retry_after` |

Empty states, each with a named affordance rather than a blank panel: **no lakes** → *"Create your first lake"*; **thread with no brief** → the intake prompt with three worked example briefs; **plan with zero `will_not_do`** → *"The Autopilot did not exclude anything — check that your brief stated boundaries"*; **checkpoint with zero proposals** → *"Nothing to mediate; the plan settled every cross-source question"* and an automatic advance to UNIFY; **model registry with zero groups** → the registration wizard entry point with the provider catalogue pre-listed.

---

## 5 · Nine defects in the shipped Helix schema that AUTO must fix

Each was found by reading `helixdocx/helixdocx/schema/06_consumption_hub_marketplace_autopilot.sql` and `01_global_control_plane.sql` against the unification ruling in `07_Platform_Control_Plane.md` §5. These are **in addition to** the five defects FND-07 already fixes. They are distributed into the tasks below; they are listed together here so nobody has to rediscover them.

| # | Where | Defect | Fixed in |
|---:|---|---|---|
| **S1** | `task_slot_mappings` trigger `trg_judge_independence`, lines 399–426 | Selects `model_family` from `model_registry_entries`. FND-07.4.d **deletes that table**; the FK re-points at `platform_model_endpoints`, where `model_family` **does not exist** — it lives on `platform_model_groups`. The trigger will not compile after the rewrite | AUTO-05.1 |
| **S2** | same trigger | Only checks `fallback_order = 0`. A **fallback** judge of the same family as `answer.synthesis` passes unchallenged, which defeats the rule on exactly the path that runs when the primary is down | AUTO-05.1 |
| **S3** | `task_slot_mappings` line 392 | `UNIQUE (org_id, workspace_id, lake_id, stage, slot_key, fallback_order)` with `lake_id uuid NULL`. PostgreSQL 16 treats NULLs as **distinct** by default, so unlimited duplicate *workspace-level* mappings are insertable. Needs `UNIQUE NULLS NOT DISTINCT` | AUTO-05.1 |
| **S4** | `autopilot_threads` line 811 | `UNIQUE (org_id, lake_id)` is total, but `state` includes `'archived'`. An archived thread permanently occupies the lake's only slot and a second thread can never be opened | AUTO-01.1 |
| **S5** | `autopilot_threads.owner_user_id` | Nothing prevents it being used as an authorisation input; see INV-1 rule 2 | AUTO-04.2 |
| **S6** | `tool_invocations` lines 986–1004 | `acting_as_user_id` is nullable with no CHECK. An Autopilot-sourced row with a NULL principal is an unattributable act, which is precisely what dual attribution exists to prevent | AUTO-04.1 |
| **S7** | `model_invocations` line 458 area | No `workload_class` column, so Doc 02 §3.8's degradation order — authoring → evaluation → maintenance → consumption — has nothing to degrade on. FND-07.2.b adds the domain; AUTO must add it **here** and populate it | AUTO-05.2 |
| **S8** | `model_invocations` line 474 | `PARTITION BY RANGE (at)` with no partitions created for Sprint 2's date range. The first insert fails with `no partition of relation … found for row` | AUTO-05.2 |
| **S9** | `task_slot_definitions` (`01_global_control_plane.sql:244`) | Under FND-07.3.a's blanket rewrite this becomes `helix_task_slot_definitions`, a Helix-owned table — but task slots are how **both** products will route models. Ownership is unruled. See Open questions Q3 | AUTO-05.1 |

---

## 6 · The funded tasks

### AUTO-01 · Autopilot thread, brief intake, structured memory, and the minimal Lake Portfolio

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 2 · Mon 24 Aug – Tue 25 Aug 2026 (D18–D19) |
| **Effort** | 1.0 engineer-days |
| **Depends on** | FND-07 (Helix pack executes), FND-08 (Helix Alembic lineage), FND-05 (`/platform/v1` contract + Prism mock on `:8107`), FND-09/FND-10 (tokens, shell, `NavItem[]` registry) |
| **Blocks** | AUTO-02, AUTO-03, AUTO-07; demo Act 2 step 11 |
| **Screens** | **Autopilot Brief (conversational intake)** *(E, P1)* · **Composer / Lake Portfolio** *(E, P0 — minimal: create, list, open)* |
| **Tables** | `helix_autopilot_threads` (altered), `helix_autopilot_messages`, `helix_autopilot_briefs`, `helix_autopilot_memory`, `helix_lakes` (read) |

The thread is the spine of the whole product surface: the brief, the plan, the execution narration, the mediation decisions and the resident conversation are all rows hanging off one `helix_autopilot_threads` id. This task creates that spine, the intake screen that fills it, and the structured-memory table that makes *"the rule we discussed yesterday"* resolvable against **decision objects** rather than by scraping a transcript. It also delivers the minimum Lake Portfolio the demo click-path needs to reach the brief at all. It is first because everything else in the workstream is a child row of what it creates.

**Subtasks**

- **AUTO-01.1** — Schema, migration and the S4 fix
  - AUTO-01.1.a — New Alembic revision in `helix/core/alembic/versions/`, on the `alembic_version_helix` lineage, advisory lock `880412`, `include_object` allowing `helix_` only. The revision **must** carry a working `downgrade()`; CI executes it.
  - AUTO-01.1.b — Replace the total `UNIQUE (org_id, lake_id)` on `helix_autopilot_threads` with a partial unique index so an archived thread frees the lake (defect **S4**):
    ```sql
    ALTER TABLE helix_autopilot_threads
      DROP CONSTRAINT helix_autopilot_threads_org_id_lake_id_key;
    CREATE UNIQUE INDEX helix_autopilot_threads_live_uk
      ON helix_autopilot_threads (org_id, lake_id) WHERE state <> 'archived';
    ```
  - AUTO-01.1.c — Add `CHECK (state <> 'archived' OR last_active_at IS NOT NULL)` so an archived thread always carries the timestamp the retention job filters on.
  - AUTO-01.1.d — Confirm `helix_apply_tenancy()` has been applied to all four tables (the pack's `SELECT app_apply_tenancy(t) FROM unnest(ARRAY[…])` at `06_consumption_hub_marketplace_autopilot.sql:1011` lists them; after FND-07.3.b the function is `helix_apply_tenancy`). Assert `FORCE ROW LEVEL SECURITY` on each through the `ci_tables_without_rls` view.
  - AUTO-01.1.e — Call `reconcile_grants()` as the migration's final statement, per the Sprint 0 standing rule.
- **AUTO-01.2** — The thread service, `helix/core/app/autopilot/`
  - AUTO-01.2.a — `helix/core/app/autopilot/router.py` mounted at `/helix/api/v1` (nginx `location /helix/api/` proxies to `:8100` without rewriting the URI, so FastAPI must serve the full prefix). Endpoints: `POST /lakes/{lake_id}/autopilot/thread`, `GET …/thread`, `POST …/thread/messages`, `GET …/thread/messages?after_seq=`, `POST …/thread/archive`.
  - AUTO-01.2.b — `helix/core/app/autopilot/service.py` — `open_thread()` is **idempotent**: a second call for a live thread returns `200` with the existing thread, not `409`. `409 autopilot.thread.exists` is reserved for an explicit create with `if_absent=false`.
  - AUTO-01.2.c — Allocate `helix_autopilot_messages.seq` under `SELECT … FOR UPDATE` on the thread row, so two concurrent posts cannot collide on `UNIQUE (org_id, thread_id, seq)`. A retry loop on SQLSTATE `23505` is not the design and must not be shipped as one.
  - AUTO-01.2.d — Every route resolves capability through `pcp-client` against `/platform/v1/me/capabilities` for the **request principal** (INV-1). Against the Prism mock on `:8107` until PLAT lands; the switch is configuration, not code.
  - AUTO-01.2.e — Redis hot state at key `helix:autopilot:{thread_id}:hot` — last N messages, the working brief draft, the resolved model slots — TTL 24 h, **write-through to PostgreSQL first**. Redis is a cache; a flush must cost latency and nothing else. Local dev Redis is the `:6379` process already in the compose file.
- **AUTO-01.3** — The Brief
  - AUTO-01.3.a — `POST …/thread/brief` writes `helix_autopilot_briefs` at `version = max+1`. A brief is never updated in place; revising writes v2 and the thread renders the latest.
  - AUTO-01.3.b — Structured extraction from the prose into the four typed columns the schema already provides: `synonyms` (*"'associate' and 'colleague' mean employee"*), `exclusions` (*"attrition excludes interns"*), `sensitivity_directives` (*"anything about compensation is confidential"*), `uploaded_file_refs`. Extraction runs on the `autopilot.chat` slot. **The raw prose is retained verbatim in `intent_summary`**, so a mis-extraction is always recoverable by a human reading what was actually said.
  - AUTO-01.3.c — File uploads: `POST …/thread/files` → object storage recorded in `helix_object_store_refs` → the **same** document ingest pipeline Atlas's add-files uses (one pipeline, another door). Accept `.xlsx`, `.docx`, `.pdf`, `.csv`, `.txt`; anything else is `422 autopilot.brief.unsupported_media`. Cap 25 MB per file, 10 files per brief, and state both caps on the screen *before* the user hits them.
  - AUTO-01.3.d — Refuse a brief against a lake with no bound connection: `422 autopilot.brief.no_sources`, with remediation text linking to the **Guided Connection Creation Wizard**. Informed clarifying questions are impossible without a discovered schema, and pretending otherwise is exactly what makes an Autopilot feel like a chatbot.
- **AUTO-01.4** — Structured memory
  - AUTO-01.4.a — `helix_autopilot_memory` writer using the five `kind` values the CHECK fixes: `decision`, `preference`, `definition`, `constraint`, `open_question`. Supersession is **a write plus a pointer** — set `valid_to = now()` and `superseded_by_id` on the old row; never `UPDATE … SET value`.
  - AUTO-01.4.b — `resolve_memory(thread_id, kind=None, as_of=None)` reading through the `WHERE valid_to IS NULL` partial index. `as_of` is one extra predicate and makes *"what did we decide in August?"* answerable, so it goes in now rather than as a retrofit.
  - AUTO-01.4.c — Seed memory from the brief on write: each synonym → a `definition`, each exclusion → a `constraint`, each sensitivity directive → a `constraint`. The brief is not a second store; it is the first writer into memory.
- **AUTO-01.5** — The two screens
  - AUTO-01.5.a — `helix/frontend/src/pages/lakes/LakePortfolio.tsx` — a grid of lakes in the acting scope, a `New Lake` dialog (`POST /helix/api/v1/lakes`), and an `Open` action. Registered in the `NavItem[]` route registry FND-10 created, under nav area **Lakes**, gated on the `lake.read` and `lake.compile` action keys — **never on a role string** (Doc 16's rule).
  - AUTO-01.5.b — `helix/frontend/src/pages/lakes/AutopilotBrief.tsx` — prose textarea, drag-and-drop upload strip with per-file progress and per-file removal, the Autopilot's clarifying-question thread, and a persistent right rail rendering the four extracted structures so the user can see what the machine heard.
  - AUTO-01.5.c — Streaming over **SSE** at `GET …/thread/stream` — not WebSocket; the nginx config in `clarifications2.0.md` Part 6 is a plain reverse proxy and SSE needs only `proxy_buffering off`. Reconnect with `Last-Event-ID` mapped to `seq`.
  - AUTO-01.5.d — Design tokens only: no hex literal in either file, functional-token CI gate green in **both** themes, sizes in **px** never `rem` — AgentCore's `html { font-size: 14.5px }` at `src/frontend/src/style/index.css:9` makes `rem` mean two different things across the two frontends.
  - AUTO-01.5.e — All six empty and error states per INV-5: no lakes; thread with no brief; upload rejected by type; upload over size; no connections bound; capability denied.

**Acceptance criteria**
- `POST …/autopilot/thread` twice returns the **same** thread id, HTTP 200 both times.
- Archiving a thread and opening a new one on the same lake **succeeds**; `pg_constraint` no longer contains the total unique constraint and `pg_indexes` contains `helix_autopilot_threads_live_uk`.
- A brief containing *"'associate' and 'colleague' mean employee; attrition excludes interns; compensation is confidential"* produces ≥ 2 `definition` and ≥ 2 `constraint` rows in `helix_autopilot_memory`, and `intent_summary` still contains the sentence verbatim.
- Twenty concurrent message posts produce twenty distinct `seq` values with no `23505` in the logs.
- A **Consumer** token receives `404`; a **service account** receives `403 identity.not_interactive`; the **Root** all-zeros principal receives `403 identity.synthetic_principal`.
- A brief against a lake with zero connections returns `422 autopilot.brief.no_sources` with a populated `remediation`.
- `downgrade()` executes in CI and removes the partial index.
- `grep -rn '#[0-9a-fA-F]\{3,6\}' helix/frontend/src/pages/lakes/` returns zero matches.

**Smoke tests**
```bash
export H=http://localhost/helix/api/v1
export TOK_CREATOR=$(scripts/mint_token.sh creator@pwc.test)
export TOK_CONSUMER=$(scripts/mint_token.sh consumer@pwc.test)
export TOK_SVC=$(scripts/mint_token.sh --service-account invoice-agent)
LAKE=$(curl -s -H "Authorization: Bearer $TOK_CREATOR" -X POST $H/lakes \
        -d '{"name":"p2p-demo","workspace_id":"'"$WS"'"}' | jq -r .id)

# 1 · idempotent open
T1=$(curl -s -H "Authorization: Bearer $TOK_CREATOR" -X POST $H/lakes/$LAKE/autopilot/thread | jq -r .id)
T2=$(curl -s -H "Authorization: Bearer $TOK_CREATOR" -X POST $H/lakes/$LAKE/autopilot/thread | jq -r .id)
[ "$T1" = "$T2" ] && echo "PASS idempotent open" || echo "FAIL idempotent open"

# 2 · archive then reopen -- proves defect S4 is fixed
curl -s -H "Authorization: Bearer $TOK_CREATOR" -X POST $H/lakes/$LAKE/autopilot/thread/archive >/dev/null
T3=$(curl -s -H "Authorization: Bearer $TOK_CREATOR" -X POST $H/lakes/$LAKE/autopilot/thread | jq -r .id)
[ "$T3" != "$T1" ] && echo "PASS reopen after archive" || echo "FAIL S4 still present"

# 3 · persona refusals -- exact codes, not merely non-200
for pair in "$TOK_CONSUMER:404" "$TOK_SVC:403"; do
  tok=${pair%%:*}; want=${pair##*:}
  got=$(curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $tok" $H/lakes/$LAKE/autopilot/thread)
  [ "$got" = "$want" ] && echo "PASS persona $want" || echo "FAIL expected $want got $got"
done

# 4 · memory seeded from the brief
curl -s -H "Authorization: Bearer $TOK_CREATOR" -X POST $H/lakes/$LAKE/autopilot/thread/brief \
  -d '{"prose":"This lake is HR operations for India. \"Associate\" and \"colleague\" mean employee. Attrition excludes interns. Anything about compensation is confidential."}' >/dev/null
psql "$DSN" -tA -c "SELECT kind, count(*) FROM helix_autopilot_memory
                    WHERE thread_id='$T3' AND valid_to IS NULL GROUP BY kind ORDER BY kind;"
# expect at least   constraint|2   and   definition|2

# 5 · concurrent seq allocation
seq 1 20 | xargs -P 20 -I{} curl -s -H "Authorization: Bearer $TOK_CREATOR" \
  -X POST $H/lakes/$LAKE/autopilot/thread/messages -d '{"content_md":"m{}"}' >/dev/null
psql "$DSN" -tA -c "SELECT count(*)=count(DISTINCT seq) FROM helix_autopilot_messages WHERE thread_id='$T3';"  # t

# 6 · reversibility
alembic -c helix/core/alembic.ini downgrade -1 && alembic -c helix/core/alembic.ini upgrade head
```

**Done when** — a Creator can open a lake, type a paragraph of intent with two files attached, and see the Autopilot's clarifying questions in a thread that survives both a page reload and a Redis flush.

---

### AUTO-02 · The Composition Plan as a reviewable artefact — schema, versioning, diff, approval

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 2 · Tue 25 Aug – Wed 26 Aug 2026 (D19–D20) |
| **Effort** | 1.0 engineer-days |
| **Depends on** | AUTO-01; GRAPH's **cheap** reconciliation pass (`helix_reconciliation_runs.pass='cheap'`, `triggered_by='plan'`); CONN `discover()` output |
| **Blocks** | AUTO-03; demo Act 2 step 11 |
| **Screens** | **Composition Plan Review & Approval** *(E, P1)* |
| **Tables** | `helix_composition_plans`, `helix_plan_items`, `helix_reconciliation_runs` (read), `helix_graph_proposals` (read), `helix_ledger_entries` (write) |

This is the product differentiator, and it costs one day because the shipped schema already models it correctly. **The plan is an artefact, not a chat scroll.** It has versions, a state machine, an explicit `will_not_do text[]` as a first-class column, and a per-item `deterministic` boolean that decides whether an item is applied mechanically or woven into an authoring prompt — which is precisely what stops the model re-litigating a decision the human already settled. A reviewer reads it, comments, the plan revises, and only then does anything execute.

**Subtasks**

- **AUTO-02.1** — The plan artefact
  - AUTO-02.1.a — `POST …/thread/plan:draft` → one `helix_composition_plans` row at `version = max+1`, `state='draft'`, plus N `helix_plan_items`. Drafting runs on the `autopilot.plan` slot (strongest reasoning model) resolved through AUTO-05; until AUTO-05 lands, from `HELIX_AUTOPILOT_PLAN_MODEL_GROUP_ID` with a startup assertion that the id exists in `platform_model_groups` and is `lifecycle_state='active'`.
  - AUTO-02.1.b — Populate all eleven `helix_plan_items.kind` values the CHECK permits — `entity`, `table_mapping`, `join_rule`, `glossary_term`, `business_rule`, `metric`, `document_taxonomy`, `sensitivity_tag`, `dq_queue`, `exclusion`, `pending_source`. **Do not add a twelfth without a migration**: that CHECK is the contract with the execution engine.
  - AUTO-02.1.c — Set `deterministic` by kind, from data and not from an `if` chain — `helix/core/app/autopilot/plan_kinds.py`. Deterministic **true**: `table_mapping`, `join_rule`, `exclusion`, `sensitivity_tag`, `dq_queue`, `pending_source`. Deterministic **false**: `entity`, `glossary_term`, `business_rule`, `metric`, `document_taxonomy`.
  - AUTO-02.1.d — Populate `will_not_do` from three sources: explicit user exclusions; out-of-scope systems the Autopilot detected (Doc 15 §4.1's *"will not model Workday Recruiting"*); and objects it declined to touch (*"the three tables prefixed `TMP_`"*). An empty `will_not_do` renders a warning, never a blank panel.
  - AUTO-02.1.e — Populate `open_questions` and `reconciliation_findings` — the latter copied from the cheap pass's `helix_graph_proposals` with `evidence` and `confidence` intact, so the plan shows *"these two objects share 94% of email values"* with the number and not a hedge.
- **AUTO-02.2** — Versioning, iteration and diff
  - AUTO-02.2.a — `POST …/plan/{id}/comment`, optionally scoped to a `plan_item_id`. Comments never mutate the plan.
  - AUTO-02.2.b — `POST …/plan/{id}:revise` → a new version, the previous row moved to `state='superseded'` **in the same transaction**. Enforce at most one live plan per thread:
    ```sql
    CREATE UNIQUE INDEX helix_composition_plans_live_uk
      ON helix_composition_plans (org_id, thread_id)
      WHERE state IN ('draft','revised','approved');
    ```
  - AUTO-02.2.c — `GET …/plan/{id}/diff?against={version}` returning an item-level change-set — added, removed, changed, reordered — keyed on `(kind, spec->>'name')` rather than on `ordinal`, so a re-order does not read as a rewrite. Render with ATLAS's semantic-diff component if it has landed, otherwise a local three-column view. **Do not block on ATLAS.**
  - AUTO-02.2.d — Optimistic concurrency: the approve call carries the version it read; a mismatch is `409 autopilot.plan.stale`, never a silent overwrite.
- **AUTO-02.3** — Approval, and the thing that is deliberately *not* an approval
  - AUTO-02.3.a — `POST …/plan/{id}:approve` sets `state='approved'`, `approved_by`, `approved_at`, and writes `helix_ledger_entries` with `event_type='lake.plan.approved'`. `lake` is in the governance-class prefix list at `07_ledger_and_infrastructure.sql:97-98`, so the entry chains **synchronously** under the advisory lock and an auditor can verify it row by row.
  - AUTO-02.3.b — **Plan approval does not enter the approval engine.** Per INV-1 and Doc 01 posture *(b)*, work inside the Dev lake is ungated and the operator approves their own plan. Put an explicit comment at the call site and a test asserting that `approved_by = the requesting user` **succeeds** — because the next engineer to read `CHECK (approver_user_id <> actor_user_id)` will otherwise "fix" this into a product that cannot approve a plan at all.
  - AUTO-02.3.c — Refuse approval of a plan with zero items: `422 autopilot.plan.empty`. Compiling nothing successfully is the worst available outcome, because it looks like a pass.
  - AUTO-02.3.d — Write `ledger_entry_id` back onto the plan row so the plan and the Decision Ledger cross-link in both directions.
- **AUTO-02.4** — The screen
  - AUTO-02.4.a — `helix/frontend/src/pages/lakes/CompositionPlanReview.tsx` — sectioned by `kind` in the CHECK's own order, each item expandable to its `spec`, each with a comment affordance and a `deterministic` chip so a reader can see which items the machine will not reinterpret.
  - AUTO-02.4.b — A **`Will not do`** panel at equal visual weight to the plan body. This is the trust affordance; it does not go inside an accordion.
  - AUTO-02.4.c — An `Open questions` panel where each question is answerable inline, and answering one triggers `:revise`.
  - AUTO-02.4.d — A `Reconciliation findings` panel rendering evidence and confidence per proposal, with `Settle now` — which writes the decision into the plan so it **skips** the later mediation checkpoint — and `Decide later`.
  - AUTO-02.4.e — Version selector, diff view, and a `Superseded` banner linking to the live version when an old plan is opened from a bookmark.
  - AUTO-02.4.f — The Approve button is disabled with a reason tooltip when capability is missing, when the plan is stale, or when items = 0. Never enabled-then-error.

**Acceptance criteria**
- A drafted plan contains at least one item of each of `entity`, `table_mapping`, `glossary_term`, `business_rule`, `metric`, and a non-empty `will_not_do`.
- The `deterministic` split matches AUTO-02.1.c exactly, asserted by a single SQL statement returning 0.
- Revising v1 leaves exactly one row in `('draft','revised','approved')` for the thread; the partial unique index refuses a second.
- Approving with a stale version returns `409 autopilot.plan.stale` and leaves the row unchanged.
- Approving a plan with zero items returns `422 autopilot.plan.empty`.
- A Creator approving **their own** plan succeeds; a Reviewer with no binding on the lake receives `403`.
- The approval writes exactly one `helix_ledger_entries` row with `event_type='lake.plan.approved'`, a non-null `prev_hash`, and `on_behalf_of_user_id` set when the draft was Autopilot-prepared.
- The Playwright baseline shows `Will not do` above the fold at 1280 px.

**Smoke tests**
```bash
PLAN=$(curl -s -H "Authorization: Bearer $TOK_CREATOR" -X POST $H/lakes/$LAKE/autopilot/plan:draft | jq -r .id)

# 1 · every mandatory kind present and will_not_do non-empty
psql "$DSN" -tA -c "SELECT kind, count(*) FROM helix_plan_items WHERE plan_id='$PLAN' GROUP BY kind ORDER BY kind;"
psql "$DSN" -tA -c "SELECT cardinality(will_not_do) > 0 FROM helix_composition_plans WHERE id='$PLAN';"   # t

# 2 · the deterministic split is data, not judgement
psql "$DSN" -tA -c "
  SELECT count(*) FROM helix_plan_items WHERE plan_id='$PLAN'
   AND ((kind IN ('table_mapping','join_rule','exclusion','sensitivity_tag','dq_queue','pending_source')
          AND deterministic IS NOT TRUE)
     OR (kind IN ('entity','glossary_term','business_rule','metric','document_taxonomy')
          AND deterministic IS NOT FALSE));"                                   # must be 0

# 3 · exactly one live plan per thread
curl -s -H "Authorization: Bearer $TOK_CREATOR" -X POST $H/lakes/$LAKE/autopilot/plan/$PLAN:revise >/dev/null
psql "$DSN" -tA -c "SELECT count(*) FROM helix_composition_plans
                    WHERE thread_id='$T3' AND state IN ('draft','revised','approved');"   # 1

# 4 · stale approval refused with the typed code
curl -s -o /tmp/o -w '%{http_code}\n' -H "Authorization: Bearer $TOK_CREATOR" \
  -X POST $H/lakes/$LAKE/autopilot/plan/$PLAN:approve -d '{"version":1}'        # 409
jq -r .error.code /tmp/o                                                        # autopilot.plan.stale

# 5 · self-approval of one's OWN plan is legitimate here and must pass
LIVE=$(psql -tA "$DSN" -c "SELECT id FROM helix_composition_plans WHERE thread_id='$T3' AND state='revised';")
curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $TOK_CREATOR" \
  -X POST $H/lakes/$LAKE/autopilot/plan/$LIVE:approve -d '{"version":2}'        # 200

# 6 · one governance-class, hash-chained ledger entry
psql "$DSN" -tA -c "SELECT event_type, actor_type, prev_hash IS NOT NULL
                    FROM helix_ledger_entries WHERE payload->>'plan_id'='$LIVE';"
```

**Done when** — a partner can read one screen, see what the machine intends to do *and* what it has explicitly refused to do, comment, watch it revise, and approve it — with the approval visible in the Decision Ledger.

---

### AUTO-03 · Staged compile — EXTRACT → RECONCILE → MEDIATE → UNIFY, the live stream, the mediation checkpoint

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 2 · Wed 26 Aug – Fri 28 Aug 2026 (D20–D22) |
| **Effort** | 3.0 engineer-days · **on the programme critical path** |
| **Depends on** | AUTO-02; GRAPH sub-ontologies and the Reconciliation Agent's proposals; **CONN connection lifecycle (X27, lands D21 · Thu 27 Aug)**; ATLAS concept-write service |
| **Blocks** | **X28** — ATLAS has content to curate, LIFE has a version to promote; demo checklist row 8; demo Acts 2 and 3 |
| **Screens** | **Staged Compile Execution Stream** *(E, P1)* · **Reconciliation Mediation Checkpoint** *(E, P1)* |
| **Tables** | `helix_jobs`, `helix_sub_ontologies`, `helix_reconciliation_runs`, `helix_graph_proposals` (read/decide), `helix_mediation_checkpoints`, `helix_mediation_decisions`, `helix_authoritative_assignments`, `helix_mapping_rules`, `helix_plan_items` (state), `helix_concepts`/`helix_edges` (via ATLAS), `helix_ledger_entries` |

The demo lives or dies here, and the programme's critical path runs through it. A lake built from N sources is **never merged in one blind pass**: each source extracts into its own namespaced sub-ontology; the Reconciliation Agent's deep pass proposes matches with evidence; execution **pauses** at a mediation checkpoint where a human maps, defines, rejects, parks or designates a system of record; and only then does the unified lake commit. Anything the plan already settled skips the checkpoint. Nothing unresolved is ever guessed.

**One scheduling fact to plan around rather than discover.** CONN's connection lifecycle lands **D21 · Thu 27 Aug**, and AUTO-03 must be complete **D22 · Fri 28 Aug**. AUTO-03 is therefore built on D20–D21 against a **fixture source** — two schemas in the local dev PostgreSQL, seeded by `helix/core/tests/fixtures/seed_compile_fixture.sql` — and switched to a real CONN connection on D22. The fixture is not throwaway: it becomes the integration-test source and it is what makes the compile runnable in CI without a customer database.

**Subtasks**

- **AUTO-03.1** — The compile job
  - AUTO-03.1.a — `POST …/plan/{id}:execute` enqueues one `helix_jobs` row: `kind='lake.compile.staged'`, `payload={plan_id, lake_id, source_bindings[]}`, `envelope_org_id`, `placement_snapshot`, `idempotency_key=plan_id` (a double-click cannot start two compiles), `dedupe_key=lake_id` (two people cannot compile one lake concurrently — the pack's `jobs_dedupe` partial unique index enforces it).
  - AUTO-03.1.b — Refuse execute on a plan not in `state='approved'`: `409 autopilot.plan.not_approved`.
  - AUTO-03.1.c — Claim through `app_claim_jobs()` — `FOR UPDATE SKIP LOCKED`, a **lease** and not a lock, `lease_expires_at` renewed every 60 s by the phase loop. A worker that dies mid-compile must leave a reclaimable job, never an open transaction.
  - AUTO-03.1.d — One child job per source, `kind='lake.extract.source'`, `parent_job_id` set, so per-source progress is a row rather than a log line.
  - AUTO-03.1.e — `progress jsonb` updated at every phase boundary: `{phase, sources_done, sources_total, proposals_open, plan_items_done, plan_items_total}`. The stream reads this; it does not tail stdout.
- **AUTO-03.2** — Phase 1 · EXTRACT
  - AUTO-03.2.a — One `helix_sub_ontologies` row per bound connection; `namespace` from the connection slug (`workday`, `azure_sql`, `sharepoint`); `state` `extracting` → `extracted`.
  - AUTO-03.2.b — Call CONN's `discover()` then `read(spec)` for exactly the objects named in the plan's `table_mapping` items. **Never a full-schema sweep** — the plan is the scope, and that is the whole point of plan-first authoring.
  - AUTO-03.2.c — Apply the plan's **deterministic** items mechanically inside this phase — mappings, exclusions, sensitivity pre-tags, DQ-queue registrations. Applying them here rather than in a prompt is what makes them non-negotiable.
  - AUTO-03.2.d — Weave the **non-deterministic** items' intent into the authoring prompts on the `autopilot.author` slot, and carry the brief's synonyms and constraints from `helix_autopilot_memory` into the same prompt. Memory is the prompt's context, not a separate feature.
  - AUTO-03.2.e — Write concepts **through ATLAS's concept-write service**, never with a direct `INSERT INTO helix_concepts`. Bitemporality, revision rows, frontmatter and model provenance are ATLAS's invariants, and a second writer breaks all four silently.
  - AUTO-03.2.f — Per-source failure is **isolated**: a failing source marks its own sub-ontology `failed` and the compile continues, with the failure surfaced in the stream. A four-source lake must not lose three sources to one bad credential.
- **AUTO-03.3** — Phase 2 · RECONCILE
  - AUTO-03.3.a — Create `helix_reconciliation_runs` with `pass='deep'`, `triggered_by='post_extraction'`, `autopilot_thread_id` set, then invoke GRAPH's reconciler.
  - AUTO-03.3.b — Filter against what the plan already settled: for each open `helix_graph_proposals` row, if `helix_autopilot_memory` holds a live `decision` keyed on the same subject/object pair, close it as decided and **do not** raise it to the checkpoint. This is *"anything already settled in the Plan skips the checkpoint"*, implemented.
  - AUTO-03.3.c — Assert propose-only: a post-phase check that no reconciler-provenance `same_as` edge exists without a corresponding accepted proposal. Propose-only is permanent (Doc 11 decision 4) and an auto-merge that slips through is invisible until a customer notices two entities became one.
- **AUTO-03.4** — Phase 3 · MEDIATE
  - AUTO-03.4.a — Open one `helix_mediation_checkpoints` row with `unresolved_count` = the open proposal count, and **park the job**: state stays `running`, the lease keeps renewing, no further phase runs. A checkpoint is a pause, not a failure, and must never be reported as one.
  - AUTO-03.4.b — `POST …/checkpoints/{id}/decisions` writes `helix_mediation_decisions` with one of the five decisions the CHECK permits — `map`, `define`, `reject`, `park`, `set_system_of_record` — and updates `helix_graph_proposals.state` to the matching value (`mapped`, `accepted`, `rejected`, `parked`, `system_of_record_set`). **The deciding user's action is the approval**; Dev is ungated. Each decision writes its own ledger entry.
  - AUTO-03.4.c — `set_system_of_record` additionally writes a `helix_authoritative_assignments` row and an `authoritative_for` edge, because that decision later **steers retrieval** — payroll authoritative for amounts actually paid — and a decision that changes serving behaviour must be a row, not a note in a transcript.
  - AUTO-03.4.d — Decrement `unresolved_count` transactionally per decision; resolve the checkpoint and resume the job at zero. **`park` counts as resolved** for the checkpoint and leaves the proposal open in the Atlas drift queue — parked, never guessed, never blocking.
  - AUTO-03.4.e — `POST …/checkpoints/{id}:cancel` → checkpoint `cancelled`, job `cancelled`, sub-ontologies retained so a cancelled compile is re-runnable without re-extraction.
  - AUTO-03.4.f — Refuse UNIFY while `unresolved_count > 0`: `409 autopilot.checkpoint.unresolved`, asserted in the service call path and not only in the UI. This is the guard the entire four-phase design exists to provide.
- **AUTO-03.5** — Phase 4 · UNIFY
  - AUTO-03.5.a — Materialise accepted decisions: canonical entities, bridge concepts, `same_as` / `synonym_of` / `maps_via` edges, and `helix_mapping_rules` rows for format and code conflicts.
  - AUTO-03.5.b — **Retain the namespaces underneath.** `billing.Account` survives as grounding beneath canonical `Customer`; *"which system said this?"* must stay answerable per source and per fact. Assert with a post-phase count that no sub-ontology concept was deleted.
  - AUTO-03.5.c — Set every `helix_plan_items.state` to `done`, `skipped` or `failed` with `executed_at`, and `resulting_concept_id` for every concept-producing item. An item that executed and cannot name what it produced is not done.
  - AUTO-03.5.d — Mark sub-ontologies `unified`, close the job `succeeded`, and write `event_type='lake.compile.completed'` with the plan id, checkpoint id and decision count in `payload`.
- **AUTO-03.6** — The Staged Compile Execution Stream screen
  - AUTO-03.6.a — `helix/frontend/src/pages/lakes/StagedCompileStream.tsx` — four phase cards (EXTRACT · RECONCILE · MEDIATE · UNIFY), per-source rows inside EXTRACT, driven by SSE from `GET …/jobs/{id}/stream`.
  - AUTO-03.6.b — **Narrate against the plan, not against the code.** Every line reads *"Plan item 4: authoring attrition metric (excluding interns) ✓"* — ordinal, `spec.name`, outcome. A log line that cannot name a plan item does not appear on this screen.
  - AUTO-03.6.c — Reconnect and back-fill: on reconnect, replay from the job's `progress` and from `helix_plan_items` states, so a refreshed browser shows true current state and never an empty stream.
  - AUTO-03.6.d — Terminal states rendered distinctly: `succeeded`, `failed` (naming the failing item and its error), `cancelled`, and **`paused at checkpoint`** — which is not a failure and must not be coloured as one.
- **AUTO-03.7** — The Reconciliation Mediation Checkpoint screen
  - AUTO-03.7.a — `helix/frontend/src/pages/lakes/MediationCheckpoint.tsx` — one card per proposal, grouped by the six `conflict_type` values: `overlap`, `identity`, `semantic_collision`, `synonymy`, `format_code`, `drift`.
  - AUTO-03.7.b — Every card shows the **evidence string and the confidence number** verbatim from `helix_graph_proposals.evidence` — *"94% email intersection"* — with the two concepts side by side under their source namespaces. Never a bare "possible match".
  - AUTO-03.7.c — Five decision buttons matching the CHECK exactly, with a mandatory `rationale` on `reject` and `park` — the two decisions someone will later ask about.
  - AUTO-03.7.d — For `semantic_collision` the **default and pre-selected** action is `reject` — keep distinct and qualified. Here the reconciler's job is to *block* a collapse, and the UI must not make collapsing the path of least resistance.
  - AUTO-03.7.e — Bulk decide within one conflict type, behind an explicit confirmation naming the count. A steward facing 236 duplicate-vendor candidates will not click 236 times, and if the product makes them, they will approve in bulk somewhere the product cannot see.
  - AUTO-03.7.f — A live `N remaining` counter and a `Resume compile` button disabled until zero, with the count in its tooltip.
  - AUTO-03.7.g — Empty state: zero proposals → *"Nothing to mediate; the plan settled every cross-source question"*, automatic advance to UNIFY, and the advance still ledgered.

**Acceptance criteria**
- A two-source lake compiles through **all four** phases from an approved plan and produces ≥ 1 concept per source namespace plus ≥ 1 canonical entity. *(Demo checklist row 8.)*
- `helix_sub_ontologies` ends with one row per source at `state='unified'`, and the per-namespace concept count is unchanged by UNIFY.
- With one open proposal, `:unify` returns `409 autopilot.checkpoint.unresolved`; after the decision it succeeds.
- A proposal settled in the plan does **not** appear at the checkpoint — proved by a fixture that settles one of two identity candidates and asserts `unresolved_count = 1`.
- `park` resolves the checkpoint and leaves the proposal at `state='parked'`.
- `set_system_of_record` writes one `helix_authoritative_assignments` row and one `authoritative_for` edge.
- Every `helix_plan_items` row ends terminal with a non-null `executed_at`; every `done` concept-producing item has a non-null `resulting_concept_id`.
- Killing the worker mid-EXTRACT and restarting resumes the same job after lease expiry, with no duplicate concepts.
- One source with a bad credential fails alone; the other completes and the stream names the failure.
- Every stream line names a plan-item ordinal; a grep of the captured SSE for lines lacking `Plan item` returns only the four phase-boundary lines.

**Smoke tests**
```bash
# fixture source: two schemas in the local dev postgres
psql "$DSN" -f helix/core/tests/fixtures/seed_compile_fixture.sql

JOB=$(curl -s -H "Authorization: Bearer $TOK_CREATOR" \
      -X POST $H/lakes/$LAKE/autopilot/plan/$LIVE:execute | jq -r .job_id)

# 1 · phases advance to the pause
until [ "$(psql -tA "$DSN" -c "SELECT progress->>'phase' FROM helix_jobs WHERE id='$JOB';")" = "MEDIATE" ]; do sleep 2; done
CP=$(psql -tA "$DSN" -c "SELECT id FROM helix_mediation_checkpoints WHERE state='open' ORDER BY opened_at DESC LIMIT 1;")
psql -tA "$DSN" -c "SELECT unresolved_count > 0 FROM helix_mediation_checkpoints WHERE id='$CP';"   # t

# 2 · the guard -- unify refused while proposals are open
curl -s -o /tmp/o -w '%{http_code}\n' -H "Authorization: Bearer $TOK_CREATOR" -X POST $H/checkpoints/$CP:unify   # 409
jq -r .error.code /tmp/o                                                                                         # autopilot.checkpoint.unresolved

# 3 · decide everything, then resume
for P in $(psql -tA "$DSN" -c "SELECT id FROM helix_graph_proposals WHERE state='open' AND lake_id='$LAKE';"); do
  curl -s -H "Authorization: Bearer $TOK_CREATOR" -X POST $H/checkpoints/$CP/decisions \
    -d "{\"graph_proposal_id\":\"$P\",\"decision\":\"map\",\"rationale\":\"smoke\"}" >/dev/null
done
until [ "$(psql -tA "$DSN" -c "SELECT state FROM helix_jobs WHERE id='$JOB';")" = "succeeded" ]; do sleep 2; done
echo "PASS compile reached UNIFY and succeeded"

# 4 · namespaces survived unification
psql -tA "$DSN" -c "SELECT namespace, state, concept_count FROM helix_sub_ontologies WHERE lake_id='$LAKE';"
psql -tA "$DSN" -c "SELECT count(*) > 0 FROM helix_concepts WHERE lake_id='$LAKE' AND namespace <> 'canonical';"  # t

# 5 · every plan item terminal
psql -tA "$DSN" -c "SELECT count(*) FROM helix_plan_items
                    WHERE plan_id='$LIVE' AND state NOT IN ('done','skipped','failed');"    # 0

# 6 · crash recovery -- the lease, not a lock
docker compose kill helix-workers && docker compose up -d helix-workers
sleep 70
psql -tA "$DSN" -c "SELECT state, attempts FROM helix_jobs WHERE id='$JOB';"

# 7 · propose-only invariant
psql -tA "$DSN" -c "
  SELECT count(*) FROM helix_edges e
   WHERE e.edge_type_key='same_as' AND e.provenance ILIKE '%reconcil%'
     AND NOT EXISTS (SELECT 1 FROM helix_graph_proposals p
                      WHERE p.state IN ('accepted','mapped') AND p.id = e.provenance_ref);"  # 0
```

**Done when** — a project manager can watch a lake build itself from two sources on one screen, see it stop and ask a human three questions, answer them, watch it finish — and find real concepts in the Atlas Workbench afterwards.

---

### AUTO-04 · The governance ceiling — delegated authorisation, dual attribution, request-only promotion

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 2 · Mon 31 Aug 2026 (D23) |
| **Effort** | 0.5 engineer-days · **not cuttable** |
| **Depends on** | AUTO-03; PLAT approval engine (X16); PLAT `/me/capabilities`; LIFE promotion request endpoint |
| **Blocks** | AUTO-06, AUTO-07; the credibility of every claim this workstream makes to a risk officer |
| **Screens** | backend only, plus the `DualAttributionStamp` binding in the 48px chrome (FE owns the component) |
| **Tables** | `helix_tool_invocations` (altered), `helix_ledger_entries` (write), `helix_git_repositories` (write), `platform_approval_requests` (write) |

The Autopilot is a **delegate, never an exception**. It holds the acting person's permissions exactly; it prepares and never approves; and every act it performs is dual-signed — *"Maya (via Autopilot)"* — in the ledger, in git history, in the Atlas record and on approval requests. This task exists as its own line item because the ceiling is the difference between "we let an agent write to your governed knowledge base" and "we let an agent write to your governed knowledge base **and here are the four places you can see exactly who authorised it**". A half day is honest only because the schema already carries `on_behalf_of_user_id`, `acting_as_user_id` and `actor_type='autopilot'`; what is missing is the enforcement and the tests, and the tests are most of the work.

**Subtasks**

- **AUTO-04.1** — Close the attribution holes in the schema
  - AUTO-04.1.a — Add the missing CHECK on `helix_tool_invocations` (defect **S6**), so an Autopilot-sourced row can never be unattributable:
    ```sql
    ALTER TABLE helix_tool_invocations
      ADD CONSTRAINT helix_tool_invocations_autopilot_principal
      CHECK ((source = 'autopilot') = (acting_as_user_id IS NOT NULL)) NOT VALID;
    ALTER TABLE helix_tool_invocations VALIDATE CONSTRAINT helix_tool_invocations_autopilot_principal;
    ```
    `NOT VALID` then `VALIDATE` is used because the table is `PARTITION BY RANGE (at)` and a validating add takes a stronger lock than the two-step form.
  - AUTO-04.1.b — Ensure the current partition of `helix_tool_invocations` exists for the Sprint 2 date range before the first insert, using the pack's partition helper. A missing partition fails with `no partition of relation … found for row`, at runtime, on the demo.
  - AUTO-04.1.c — A ledger write helper `write_autopilot_entry(...)` that refuses at the call site when `on_behalf_of_user_id` or `binding_id` is `None`. Refuse in Python **and** in the database; the Python refusal gives a usable error, the database refusal is the one that is true.
- **AUTO-04.2** — Delegated authorisation, and the `owner_user_id` trap
  - AUTO-04.2.a — `helix/core/app/autopilot/authz.py` exposing exactly one function: `acting_capabilities(request) -> set[str]`, resolved from the **request principal's** `/platform/v1/me/capabilities`. There is no second path and no cache keyed on the thread.
  - AUTO-04.2.b — Add a lint rule (and a unit test that greps the module tree) asserting `owner_user_id` appears **nowhere** in an authorisation expression — defect **S5**, INV-1 rule 2. The test is `test_owner_user_id_is_not_an_authz_input` and it fails on the string, not on behaviour, because the behaviour it guards against is invisible until a second person enters a resident thread.
  - AUTO-04.2.c — Refuse the two non-interactive identities explicitly: the AgentCore synthetic root (`User(id=all-zeros, is_superuser=True, role=root)` from `auth/utils.py:76-100`) with `403 identity.synthetic_principal`, and any service account with `403 identity.not_interactive`. Both are single guards at the router dependency and both get a test.
  - AUTO-04.2.d — Every tool call the Autopilot makes writes one `helix_tool_invocations` row with `decision_result` ∈ `{allow, deny}` and, on deny, a `deny_reason`. A denied call is as much a record as an allowed one — *the platform's own agent lives under the platform's own observability*.
- **AUTO-04.3** — Dual attribution on all four surfaces, with a test each
  - AUTO-04.3.a — **Ledger.** `actor_type='autopilot'`, `actor_id=<thread id>`, `on_behalf_of_user_id=<human>`, `binding_id=<the binding that authorised it>`. Test: `test_dual_attribution_ledger`.
  - AUTO-04.3.b — **Git.** Signed commit into the lake's `helix_git_repositories.repo_ref` with author `"Maya <maya@…>"`, committer `"Helix Autopilot <autopilot@helix.local>"`, and a trailer `On-Behalf-Of: <user uuid>`. Author-and-committer, not a rewritten author, is what makes `git log --format='%an %cn'` legible to an auditor. Test: `test_dual_attribution_git`.
  - AUTO-04.3.c — **Atlas record.** Concept frontmatter carries `authored_by: "<user> (via Autopilot)"` and `assisted_by_model: "<group>@<snapshot>"`. Written by ATLAS's service from a field AUTO passes; AUTO owns passing it and asserting it. Test: `test_dual_attribution_atlas`.
  - AUTO-04.3.d — **Approval request.** `platform_approval_requests.actor_user_id = <the human>`, `payload.prepared_by='autopilot'`, `payload.thread_id`. The **human** is the requester of record; the Autopilot is not a party. Test: `test_dual_attribution_approval`.
  - AUTO-04.3.e — Bind FE's `DualAttributionStamp` to those fields on the plan, checkpoint and stream screens. If the stamp renders a bare user name where an Autopilot act occurred, the visual-regression baseline fails.
- **AUTO-04.4** — Request-only promotion
  - AUTO-04.4.a — The Autopilot may call LIFE's `POST /promotions` and may **not** call its decision endpoint. Enforced by a capability check *and* by the absence of any client method — the second is what survives a refactor.
  - AUTO-04.4.b — `test_autopilot_cannot_approve_anything` — a parameterised test over every decision endpoint in the contract (`promotions:decide`, `approvals:decide`, `grants:decide`, `type-registry:decide`), each asserting `403` for an Autopilot-sourced call. Parameterised over the contract, so a new decision endpoint added in Sprint 3 fails this test until someone thinks about it.
  - AUTO-04.4.c — The one legitimate self-approval is **plan approval** in the Dev lake (AUTO-02.3.b). Assert it still passes here, in the same test module, so the two rules are read together.
  - AUTO-04.4.d — Doc 17 §H.6 interlock: an Autopilot-prepared promotion request whose operator last changed the judge mapping, the calibration baseline, or a covering suppression must **refuse and escalate**, exactly as a human's would. AUTO raises the request carrying the operator identity; LIFE owns the refusal. Record the seam here so neither side assumes the other did it.
- **AUTO-04.5** — The persona suite
  - AUTO-04.5.a — `helix/core/tests/test_auto_personas.py` — the full INV-3 matrix as a parameterised test: nine identities × seven operations = 63 assertions, each asserting the exact status **and** the exact `error.code`, never merely "not 200".
  - AUTO-04.5.b — Cross-tenancy: the same nine identities from a **second** organisation receive `404` on every route. This is the nine-surface tenancy suite's Autopilot surface and it is not optional.
  - AUTO-04.5.c — Scope: a Creator bound at `org.pwc.hc1_ext` receives `404` on a lake in another workspace, not `403`. Existence does not leak between workspaces any more than between orgs.

**Acceptance criteria**
- `helix_tool_invocations` refuses an `INSERT` with `source='autopilot'` and `acting_as_user_id IS NULL`, at the database.
- `test_owner_user_id_is_not_an_authz_input` passes, and fails when `owner_user_id` is deliberately introduced into `authz.py`.
- The synthetic root principal receives `403 identity.synthetic_principal` on every Autopilot route.
- All four dual-attribution tests pass; `git log --format='%an|%cn'` on a lake repository shows `Maya|Helix Autopilot` for an Autopilot-authored commit.
- `test_autopilot_cannot_approve_anything` passes across every decision endpoint in `contract.lock.json`, and adding a new decision endpoint without updating the guard fails it.
- Plan self-approval in Dev still returns 200 in the same test module.
- The 63-assertion persona matrix passes with exact codes; the cross-org variant returns `404` for all nine identities.

**Smoke tests**
```bash
# 1 · database refuses an unattributable autopilot act
psql "$DSN" -c "INSERT INTO helix_tool_invocations (org_id, source, thread_id, tool, at)
                VALUES ('$ORG','autopilot','$T3','search_graph', now());" 2>&1 | grep -q "helix_tool_invocations_autopilot_principal" \
  && echo "PASS S6 closed" || echo "FAIL S6 -- unattributable autopilot row accepted"

# 2 · synthetic root refused
TOK_ROOT=$(scripts/mint_token.sh --synthetic-root)
curl -s -o /tmp/o -w '%{http_code}\n' -H "Authorization: Bearer $TOK_ROOT" $H/lakes/$LAKE/autopilot/thread  # 403
jq -r .error.code /tmp/o                                                                                    # identity.synthetic_principal

# 3 · dual attribution, all four surfaces
psql -tA "$DSN" -c "SELECT actor_type, on_behalf_of_user_id IS NOT NULL, binding_id IS NOT NULL
                    FROM helix_ledger_entries WHERE actor_type='autopilot' ORDER BY occurred_at DESC LIMIT 1;"
git -C "$(psql -tA "$DSN" -c "SELECT repo_ref FROM helix_git_repositories WHERE lake_id='$LAKE';")" \
    log -1 --format='%an|%cn|%(trailers:key=On-Behalf-Of)'
psql -tA "$DSN" -c "SELECT frontmatter->>'authored_by' FROM helix_concepts
                    WHERE lake_id='$LAKE' ORDER BY created_at DESC LIMIT 1;"   # '... (via Autopilot)'
psql -tA "$DSN" -c "SELECT actor_user_id IS NOT NULL, payload->>'prepared_by'
                    FROM platform_approval_requests ORDER BY created_at DESC LIMIT 1;"

# 4 · the autopilot approves nothing
pytest helix/core/tests/test_auto_governance.py::test_autopilot_cannot_approve_anything -q
pytest helix/core/tests/test_auto_governance.py::test_plan_self_approval_in_dev_is_allowed -q

# 5 · the persona matrix
pytest helix/core/tests/test_auto_personas.py -q          # 63 assertions
pytest helix/core/tests/test_auto_personas.py -q -k cross_org
```

**Done when** — a risk officer can be shown, in four places, the human behind every act the Autopilot performed, and a test suite that fails the build if any one of those four ever goes anonymous.

---

### AUTO-05 · Task-slot routing against the unified catalogue, and the `eval.judge` carve-out

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 2 · Mon 31 Aug – Thu 3 Sep 2026 (D23–D26, interleaved with GATE) |
| **Effort** | 0.5 engineer-days · **first candidate if a day must be found (§3.4)** |
| **Depends on** | **X18** — PLAT's `platform_model_groups` + `platform_model_endpoints`, with `model_registry.org_id` made `NOT NULL` first; FND-07.4.c/d (the FK re-point and the deletion of the Helix-local catalogue tables) |
| **Blocks** | AUTO-09, AUTO-10, AUTO-11, AUTO-15, AUTO-16; LIFE's manifest model pinning |
| **Screens** | **backend only** — the Task-Slot Mapping Editor *(M, P2)* is **not funded**; mappings are seeded by SQL |
| **Tables** | `helix_task_slot_mappings` (altered — S1, S2, S3), `helix_model_invocations` (altered — S7, S8), `platform_model_groups` (read), `platform_model_endpoints` (read), `helix_task_slot_definitions` **or** `platform_task_slot_definitions` (see Q3) |

**This is where the original Doc 08 design changes and the change must be said out loud.** Doc 08 §3.1 describes a *"per-organization catalogue of model endpoints"* as a Helix table. Under the single-database ruling of `07_Platform_Control_Plane.md` §5.1 there is no Helix model registry: `helix_model_registry_entries` and `helix_mcp_servers` **are deleted** by FND-07.4.d, and the authoritative rows are `platform_model_groups` + `platform_model_endpoints` and `platform_mcp_servers`, each carrying both `id uuid PRIMARY KEY` and `UNIQUE (org_id, id)` so AgentCore's plain foreign keys and Helix's composite ones resolve against the same physical table. What Helix retains is the **usage scope**: which slot maps to which endpoint, in which workspace, at which stage, under whose budget. One onboarding act, two products. This task builds that usage layer and the one governance rule inside it that cannot be configured away.

**Subtasks**

- **AUTO-05.1** — Re-point the mapping table and repair the judge trigger
  - AUTO-05.1.a — Confirm FND-07.4.c landed: `helix_task_slot_mappings`'s composite FK targets `platform_model_endpoints (org_id, id)`. If it targets `platform_model_groups` instead, stop and resolve — the two are not interchangeable and Q2 records why.
  - AUTO-05.1.b — **Rewrite `trg_judge_independence` (defect S1).** The shipped function reads `model_family` from `model_registry_entries`, a table that no longer exists; after unification `model_family` lives on `platform_model_groups`, one join away from the endpoint the mapping points at. The rewritten predicate resolves `endpoint → group → model_family` on both sides of the comparison.
  - AUTO-05.1.c — **Extend the check past `fallback_order = 0` (defect S2).** The rule must hold for *every* fallback in the chain, because the fallback is exactly what runs when the primary is unavailable — the moment nobody is watching. Compare the judge chain's family set against the answer chain's family set and refuse on any intersection, with `ERRCODE '23514'` preserved so the API layer keeps mapping it to `409 catalogue.slot.judge_family_collision`.
  - AUTO-05.1.d — **Fix the nullable-`lake_id` uniqueness hole (defect S3).** PostgreSQL 16 treats NULLs as distinct by default, so workspace-level mappings are duplicable without limit:
    ```sql
    ALTER TABLE helix_task_slot_mappings
      DROP CONSTRAINT helix_task_slot_mappings_org_id_workspace_id_lake_id_stage_key;
    ALTER TABLE helix_task_slot_mappings
      ADD CONSTRAINT helix_task_slot_mappings_uk
      UNIQUE NULLS NOT DISTINCT (org_id, workspace_id, lake_id, stage, slot_key, fallback_order);
    ```
  - AUTO-05.1.e — Resolve Q3 before writing the FK: `task_slot_definitions` becomes `helix_task_slot_definitions` under FND-07.3.a's blanket rewrite, but task slots are how **both** products will route models. **Recommendation: `platform_task_slot_definitions`,** owned by PLAT, seeded with the nine keys the CHECK already fixes — `ontology.authoring`, `doc.extraction`, `answer.synthesis`, `eval.judge`, `embedding`, `voice.interpretation`, `autopilot.plan`, `autopilot.chat`, `autopilot.author`. Whichever way it is ruled, the FK must point at one table and only one.
- **AUTO-05.2** — The router, and the two telemetry defects
  - AUTO-05.2.a — `helix/core/app/catalogue/router_resolve.py` — `resolve_slot(org_id, workspace_id, lake_id, stage, slot_key) -> endpoint` walking `fallback_order` ascending, skipping endpoints whose latest `helix_model_health_probes.circuit_state='open'`.
  - AUTO-05.2.b — **Refuse `region='unverified'`.** Per `07_Platform_Control_Plane.md` §5.1, Helix refuses to bind an unverified endpoint to a task slot from day one, so the sentinel constrains Helix immediately and AgentCore never. `422 catalogue.endpoint.region_unverified`.
  - AUTO-05.2.c — **Refuse insufficient retention for content-classed input.** An input classed `content` may only route to an endpoint whose `data_retention_class <> 'standard'` or whose `content_prohibited` is satisfied. `422 catalogue.endpoint.retention_insufficient`. This is the *"your data never reaches a model that keeps it"* guarantee, and it is one predicate.
  - AUTO-05.2.d — **Add `workload_class` to `helix_model_invocations` (defect S7)** using the domain FND-07.2.b creates, and populate it at every call site: `authoring` for `ontology.authoring` / `autopilot.author`, `evaluation` for `eval.judge`, `maintenance` for `doc.extraction` and `embedding`, `consumption` for `answer.synthesis`. Without the column, Doc 02 §3.8's degradation order — authoring throttled first, consumption throttled last — has nothing to degrade on.
  - AUTO-05.2.e — **Create the `helix_model_invocations` partitions (defect S8)** for August through October 2026 in the migration, and schedule the pack's partition-creation helper. The first invocation otherwise fails with `no partition of relation "helix_model_invocations" found for row` at runtime.
  - AUTO-05.2.f — Write one `helix_model_invocations` row per call with `model_registry_id`, `slot_key`, `workload_class`, `tokens_in`, `tokens_out`, `cost_usd`, `latency_ms`, `region_served`, `input_sensitivity_class`, `outcome` and `trace_id`. This is the provenance, FinOps and showback base and every later Hub feature reads it; a call that does not write it is a call nobody can attribute.
- **AUTO-05.3** — The judge carve-out as an authorisation rule, not only a trigger
  - AUTO-05.3.a — A Creator attempting to map or remap `eval.judge` receives `403 catalogue.slot.judge_carveout`. **Enforced on the slot key**, per Doc 17 §H.6, so it cannot be configured away by an org policy.
  - AUTO-05.3.b — The remap raises an approval request routed to a **Reviewer or Workspace Admin who is not the requester**, bound to the digest of `(slot_key, endpoint_id, model_family)` so approving one mapping does not silently approve a different one.
  - AUTO-05.3.c — Two tests: `test_creator_cannot_remap_judge` and `test_reviewer_who_is_requester_cannot_approve_judge_remap`. The second is the one that matters; the first is the one people remember to write.
  - AUTO-05.3.d — Seed the demo mappings by SQL, in `helix/core/seeds/task_slots_demo.sql`: `autopilot.plan` and `autopilot.author` → the Anthropic-class group; `answer.synthesis` → the same; `eval.judge` → a **different** `model_family`, so the trigger is exercised by the seed itself. A seed that would fail the trigger is the cheapest possible proof the trigger works.

**Acceptance criteria**
- `trg_judge_independence` compiles and fires after the catalogue re-point; a seed mapping `eval.judge` to the same `model_family` as `answer.synthesis` is refused with SQLSTATE `23514`.
- The same collision at `fallback_order = 1` is **also** refused (defect S2 closed).
- Two workspace-level mappings (`lake_id IS NULL`) for the same slot and `fallback_order` are refused by the unique constraint (defect S3 closed).
- Binding an endpoint with `region='unverified'` returns `422 catalogue.endpoint.region_unverified`.
- Routing a `content`-classed prompt to a `standard`-retention endpoint returns `422 catalogue.endpoint.retention_insufficient`.
- Every `helix_model_invocations` row written during an AUTO-03 compile carries a non-null `workload_class`, and the four slot→class mappings are asserted by SQL.
- A Creator remapping `eval.judge` receives `403 catalogue.slot.judge_carveout`; a Reviewer who is the requester cannot approve the resulting request.
- `helix_model_invocations` accepts an insert for today's date without a partition error.

**Smoke tests**
```bash
# 1 · judge independence survives the catalogue re-point, at every fallback position
psql "$DSN" -c "INSERT INTO helix_task_slot_mappings
   (org_id, workspace_id, stage, slot_key, model_registry_id, fallback_order)
   VALUES ('$ORG','$WS','dev','eval.judge','$SAME_FAMILY_ENDPOINT',0);" 2>&1 | grep -q "judge independence" \
  && echo "PASS S1 fixed at order 0" || echo "FAIL S1"
psql "$DSN" -c "INSERT INTO helix_task_slot_mappings
   (org_id, workspace_id, stage, slot_key, model_registry_id, fallback_order)
   VALUES ('$ORG','$WS','dev','eval.judge','$SAME_FAMILY_ENDPOINT',1);" 2>&1 | grep -q "judge independence" \
  && echo "PASS S2 fixed at order 1" || echo "FAIL S2 -- fallback judge unchecked"

# 2 · nullable lake_id no longer defeats uniqueness
psql "$DSN" -c "INSERT INTO helix_task_slot_mappings
   (org_id, workspace_id, lake_id, stage, slot_key, model_registry_id, fallback_order)
   VALUES ('$ORG','$WS',NULL,'dev','answer.synthesis','$EP',0),
          ('$ORG','$WS',NULL,'dev','answer.synthesis','$EP2',0);" 2>&1 | grep -q "duplicate key" \
  && echo "PASS S3 fixed" || echo "FAIL S3 -- duplicate workspace-level mappings accepted"

# 3 · unverified region and insufficient retention both refused
for case in region_unverified retention_insufficient; do
  curl -s -o /tmp/o -w '%{http_code} ' -H "Authorization: Bearer $TOK_WSADMIN" \
    -X POST $H/workspaces/$WS/task-slots -d @helix/core/tests/fixtures/slot_$case.json
  jq -r .error.code /tmp/o
done   # 422 catalogue.endpoint.region_unverified ; 422 catalogue.endpoint.retention_insufficient

# 4 · the judge carve-out
curl -s -o /tmp/o -w '%{http_code}\n' -H "Authorization: Bearer $TOK_CREATOR" \
  -X POST $H/workspaces/$WS/task-slots -d '{"slot_key":"eval.judge","endpoint_id":"'"$EP"'"}'   # 403
jq -r .error.code /tmp/o                                                                        # catalogue.slot.judge_carveout

# 5 · workload_class populated, partitions present
psql -tA "$DSN" -c "SELECT slot_key, workload_class, count(*) FROM helix_model_invocations
                    GROUP BY 1,2 ORDER BY 1;"
psql -tA "$DSN" -c "SELECT count(*) FROM helix_model_invocations WHERE workload_class IS NULL;"  # 0
psql -tA "$DSN" -c "SELECT count(*) FROM pg_inherits
                    WHERE inhparent = 'helix_model_invocations'::regclass;"                      # >= 3
```

**Done when** — the Autopilot's three slots resolve through the unified `platform_` catalogue with a fallback chain, a Creator cannot touch the judge, and every model call the compile made is a metered row naming its workload class.

---
