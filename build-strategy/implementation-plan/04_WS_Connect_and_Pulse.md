# 04 · Workstream CONN — Context Connect and Context Pulse

**Owners:** BASU (lead) · ATHER · **Sprints:** 2 and 3 only · **Budget:** 31.0 engineer-days · **Prefix:** `CONN`

Context Connect is the integration fabric — the pluggable framework through which every enterprise source is reached — and Context Pulse is the change-capture spine that keeps a Context Lake faithful to those sources after the day it was built. Together they are the product's moat, because most AI knowledge bases rot the moment they are built, and they are also the workstream with the widest gap between what the design documents specify and what 31 engineer-days can construct. This document does three things. It specifies the eighteen tasks that fit the budget, three levels deep, with real file paths, real table names, runnable smoke tests and binary acceptance criteria. It specifies the fifteen further tasks that the design documents require and the budget does not fund, in the same format, so that the deferral is a scheduling decision taken in the open rather than a discovery made in September. And it states the arithmetic of the gap — **81.5 engineer-days of specified scope against 31.0 funded, a deficit of 50.5 engineer-days, 163 per cent over budget** — because an honest overflow is useful and a fake fit is not.

Both owners are on other work until Monday 24 August. Basu is on `DECO` — the AgentCore decoupling surgery — for the whole of Sprint 1, and returns to `DECO` for the last three days of Sprint 3. Ather is paired with Aditya on `PLAT` for the whole of Sprint 1. **Not one line of Connect or Pulse code is written before working day D18.** That is the single most important fact about this workstream's sequencing, and everything below is arranged around it.

---

## 0 · What this workstream owns, and what it does not

`CONN` owns the Helix-side integration fabric and the whole of Context Pulse. It does **not** own the connection row itself. That distinction is the workstream's defining constraint and it is worth stating before anything else.

### 0.1 The CONN ↔ PLAT seam

Under the single-database ruling of `07_Platform_Control_Plane.md` §3.3.2 the catalogues are **physically unified**. `public.connector_catalogue` (AgentCore) and Helix's `connections` are the same object — a data-source connection registry, not an agent-tool list — and they become one table, `platform_connections`, taking the richer Helix shape. That table is **owned by Aditya on the `PLAT` track and written only by the control plane.** `CONN` reads it, and calls the control plane to mutate it.

| Object | Physical name | Owner | How `CONN` uses it |
|---|---|---|---|
| The connection row | `platform_connections` | **PLAT · Aditya** | Direct `SELECT` as L2; every mutation over `POST /platform/v1/orgs/{org}/connections` |
| The driver shelf | `platform_connector_definitions` | **PLAT · Aditya** *(assumed — Q1)* | `GET /platform/v1/connector-definitions`; `CONN` supplies the manifest rows |
| Per-org adoption of a driver | `platform_connector_installs` | **PLAT · Aditya** *(assumed — Q1)* | `GET/POST /platform/v1/orgs/{org}/connector-installs` |
| Credential material | `platform_secrets`, `platform_secret_versions` | **PLAT · Aditya** | Never read. Only `POST …/connections/{id}:broker` |
| Usage scoping | `platform_resource_grants` *(assumed — Q2)* | **PLAT · Aditya** | `GET …/resource-grants:check?resource_type=connection&resource_id=&subject_id=&scope_path=` |
| Approval routing | `platform_approval_requests` | **PLAT · Aditya** | `POST …/approval-requests` for the connection gate |

Everything below is `helix_`-prefixed, created by the Helix Alembic lineage (`helix/db/alembic`, `alembic_version_helix`, advisory lock `880412`, `include_object` allowing `helix_` only), and **owned and written by `CONN`**:

```
helix_gateway_agents            helix_connection_scopes         helix_discovered_schemas
helix_discovered_objects        helix_schema_drift_events       helix_connection_health_current
helix_connection_health_history helix_sync_schedules            helix_change_events
helix_capture_watermarks        helix_cdc_slots                 helix_trigger_installations
helix_webhook_subscriptions     helix_sync_runs                 helix_derivation_jobs
helix_derivation_job_events     helix_freshness_slos            helix_reconciliation_sweeps
helix_drift_dq_items            helix_document_ingestions       helix_document_merge_proposals
```

Twenty-one tables. **Ten of them carry `FOREIGN KEY (org_id, connection_id) REFERENCES platform_connections (org_id, id) ON DELETE CASCADE`** — `helix_connection_scopes`, `helix_discovered_schemas`, `helix_discovered_objects`, `helix_schema_drift_events`, `helix_connection_health_current`, `helix_sync_schedules`, `helix_capture_watermarks`, `helix_cdc_slots`, `helix_trigger_installations`, `helix_webhook_subscriptions` (source lines 108, 159, 183, 207, 236, 273, 349, 373, 396 and 414 of `helixdocx/helixdocx/schema/03_connect_and_pulse.sql`, re-pointed by `FND-07.4.a`). **The parent must exist before the children.** This is register row **X17**, and it is the one genuine cross-lineage ordering constraint in the programme. It is already discharged: `FND-06.2.b` creates the four catalogue shells empty in Sprint 0 on D9, each carrying both `id uuid PRIMARY KEY` and `UNIQUE (org_id, id)`, precisely so that Basu has a foreign-key parent on D18 without waiting for the Sprint 2 backfill.

### 0.2 Three things `CONN` must never do

1. **Never write a `platform_` table.** Not `platform_connections`, not `platform_secrets`, not `platform_connector_installs`. The single database removes the technical obstacle; the ruling is unchanged and is now enforced by `GRANT` rather than by a server boundary. `helix_app_rw` holds `SELECT` on the catalogue tables and **no privilege whatsoever** on `platform_secrets`.
2. **Never resolve a secret to plaintext inside a product process.** `DatabaseConnectorComponent.provide_connection()` in AgentCore returns the plaintext password in its `Data` payload today, which flows to downstream canvas nodes and — because Langfuse serialises node inputs and outputs — into the content-classed trace store. That is the failure mode `:broker` exists to prevent. Every credential use in this workstream goes through `POST …/connections/{id}:broker`, which returns `{handle_id, expires_at (≤300s), dsn_template, permitted_operations, politeness}` and never a secret.
3. **Never write.** Context Connect is read-only by design; write-back and reverse-ETL are explicit non-goals. `platform_connections.permitted_operations text[] NOT NULL DEFAULT '{select}'` is the structural expression of that, and `CONN` refuses to bind any connection whose permitted operations exceed `{select}`. The guarantee holds by construction, not by promise.

---

## 1 · The three lanes — the heart of Pulse

Everything else in Pulse is plumbing. **This is the product.** It must be unmistakable in the plan, so it is stated here before any task, and `CONN-11` exists to build exactly this and nothing else.

> **Live data never versions. Derived metadata applies automatically. Anything that changes MEANING is held as a stewardship proposal for a human.**

| Lane | What changed | Where it lands | Pipeline | Version impact |
|---|---|---|---|---|
| **1 · Live data** | Row values, volumes, a salary updated at 09:14 | **Nowhere.** Data stays in the source and is read live at answer time | No derivation job persists meaning. Only the watermark, the run counters and the freshness measurement move | **None, ever** |
| **2 · Derived metadata** | Refreshed statistics, column value hints, distinct-value profiles, watermarks | `helix_metadata_sidecars` — and **only** its four payload columns | Auto-applied on every sync to the Lake **and to live Prod versions**; ledgered; **no approval** | **None** — unchanged through hundreds of syncs |
| **3 · Meaning** | A new column, a renamed column, an altered definition, a document policy diff | `helix_proposals (kind='pulse_merge')` + `helix_proposal_items` + `helix_review_queue_items (queue='pulse_merge')` | Always a proposal. A human decides. Reaches consumers only inside a promoted product version | **A new version, via `Promote()`** |

**Classification is conservative by rule.** Anything ambiguous — a distribution shift that *suggests* semantic change, a type widening that *might* be a semantic change — drops to Lane 3. `CONN-11.2` implements the classifier as an ordered rule list with an explicit `default → lane 3` terminal clause, and the unit test asserts that an unclassifiable event lands in lane 3 rather than lane 2.

### 1.1 The field restriction that makes Lane 2 incapable of touching a definition

A rule that says "lane 2 must not write definitions" is a comment. The design requires a mechanism. The mechanism is **column-level `GRANT`, and it is the reason this is buildable at all**: `helix_metadata_sidecars` (source `04_lifecycle_and_promotion.sql:170`) has exactly four payload columns and they are all derived metadata by construction.

```sql
stats               jsonb
column_value_hints  jsonb
distinct_profiles   jsonb
watermarks          jsonb
```

`CONN-11.3` creates a dedicated database role and grants it those four columns on that one table, and nothing else, anywhere:

```sql
CREATE ROLE helix_lane2_writer NOLOGIN NOBYPASSRLS;
GRANT USAGE ON SCHEMA public TO helix_lane2_writer;
GRANT SELECT ON helix_metadata_sidecars TO helix_lane2_writer;
GRANT UPDATE (stats, column_value_hints, distinct_profiles, watermarks)
  ON helix_metadata_sidecars TO helix_lane2_writer;
GRANT INSERT (org_id, instance_version_id, snapshot_id,
              stats, column_value_hints, distinct_profiles, watermarks)
  ON helix_metadata_sidecars TO helix_lane2_writer;
-- and nothing else. No grant on helix_concepts, helix_edges, helix_business_rules,
-- helix_proposals, helix_node_types, helix_edge_types, helix_lakes.
```

The lane-2 worker in `helix/workers/app/pulse/lane2.py` opens its connection with `SET ROLE helix_lane2_writer` as the first statement of the transaction and `RESET ROLE` is impossible inside it because the role is `NOLOGIN` and the session role is set, not assumed by login.

**The test that proves it** is `helix/core/tests/pulse/test_lane2_cannot_touch_meaning.py`, and it is not a mock test. It runs against a real PostgreSQL, enumerates **every column of `helix_concepts`, `helix_edges` and `helix_business_rules` from `information_schema.columns` at runtime** — so a column added next year is covered without anyone remembering to update the test — and asserts that an `UPDATE` of each one under `SET ROLE helix_lane2_writer` raises **SQLSTATE `42501` (`insufficient_privilege`)**. It asserts the SQLSTATE, never an application error message, because an application error message can be produced by a bug and a SQLSTATE cannot. A second case asserts that `UPDATE helix_metadata_sidecars SET snapshot_id = …` — a column outside the four — also raises `42501`, which is what stops lane 2 forging a sidecar identity.

### 1.2 The worked morning, which is the demo script for this concept

Payroll updates a salary row at 09:14. The change feed emits it; the connector wraps it in a `ChangeEvent`; the planner notices 4,000 more row-changes from the same table inside the minute and collapses them into one debounced job. By 09:16 the watermark, the counts and the freshness badge are current. **Nobody was asked anything, because nothing meant anything new.** At 11:02 IT adds a column `retention_bonus_pct` to the compensation table. Pulse detects the schema diff, drafts the new concept, and opens a review task. Priya inspects the proposal, fixes one link, approves. The Lake commits `source-change: hr_compensation +1 col @cursor 8412`, and the change reaches consumers only when it is included in a product version promoted Dev → Test → Prod.

---

## 2 · The screen ledger — all 22 screens, each against a task

Eleven Connect screens (group **D**) and eleven Pulse screens (group **H**), from the 223-screen inventory in `16_Product_UIUX_Strategy_and_Platform_Design.md` §D and §H. Every one is named against the task that builds it. Nine are funded; thirteen are not.

| # | Screen | Group · Phase | Task | Funded? |
|---:|---|---|---|---|
| 1 | **Connections Health Board** | D · P1 | `CONN-07` | ✅ |
| 2 | **Guided Connection Creation Wizard** | D · P1 | `CONN-04` | ✅ |
| 3 | **Connection Detail & Operations** | D · P1 | `CONN-04` + `CONN-07` | ✅ |
| 4 | **Connector Catalogue** | D · P1 | `CONN-32` | ❌ deferred |
| 5 | **Document Source Configuration** | D · P1 | `CONN-32` | ❌ deferred |
| 6 | **On-Prem Connector Runtime Fleet** | D · P1 | `CONN-24` | ❌ deferred |
| 7 | **Schema Drift Review** | D · P1 | `CONN-09` | ✅ |
| 8 | **Credentials & Secrets Panel** | D · **P0** | `CONN-04` | ✅ |
| 9 | **Credential Rotation & Panic-Rotate Console** | D · P1 | `CONN-31` | ❌ deferred |
| 10 | **Cross-Workspace Usage Grant Editor** | D · P1 | **PLAT** *(Q2)* | — |
| 11 | **Connection Test Failure / Diagnostic state** | D · P1 | `CONN-07` | ✅ |
| 12 | **Pulse Freshness Board** | H · P1 | `CONN-12` | ✅ |
| 13 | **Capture Tier Configuration** | H · P1 | `CONN-12` + `CONN-33` | ⚠️ partial |
| 14 | **Change Event Stream** | H · P1 | `CONN-17` | ✅ |
| 15 | **Derivation Jobs Console** | H · P1 | `CONN-17` | ✅ |
| 16 | **Meaning-Change Review Queue** | H · P1 | `CONN-11` (items) + **ATLAS** (surface) | ⚠️ shared |
| 17 | **Document Merge Review** | H · P1 | `CONN-23` | ❌ deferred |
| 18 | **Bulk Document Batch Review** | H · P2 | `CONN-23` | ❌ deferred |
| 19 | **Sync Policy & Schedule Editor** | H · P1 | `CONN-14` | ✅ |
| 20 | **Pause / Resume & Incident Brake** | H · P1 | `CONN-14` | ✅ |
| 21 | **Dead-Letter Queue & Replay Console** | H · P1 | `CONN-13` | ✅ |
| 22 | **Reconciliation Sweep Report** | H · P2 | `CONN-33` | ❌ deferred |

**Nine and a half of twenty-two screens are funded.** Eight are P1 and one is P0 (the Credentials & Secrets Panel, which is P0 precisely because a plaintext credential column is the platform's weakest point today and the write-only panel is what closes it).

---

## 3 · The budget, and why it does not fit

### 3.1 What is funded

| | Sprint 2 · D18–D27 · 24 Aug – 4 Sep | Sprint 3 · D28–D34 · 7–15 Sep | Total |
|---|---:|---:|---:|
| **Basu** | 10.0 | 4.0 *(+3.0 on `DECO`)* | **14.0** |
| **Ather** | 10.0 | 7.0 | **17.0** |
| **CONN total** | **20.0** | **11.0** | **31.0** |

### 3.2 What the 31.0 actually buys, after ceremony

The programme overview deducts, from the 135 engineer-days of Sprints 1–3, a total of 18.75 days of unavoidable ceremony — 6.25 for weekly checkpoints, 7.5 for gate reviews, 5.0 for demo rehearsal. That is **13.9 per cent**. Applied honestly to this workstream:

```
CONN nominal budget                              31.0 e-d
less ceremony at 13.9%                          − 4.3 e-d
= net construction available                     26.7 e-d
```

The eighteen funded tasks below sum to exactly 31.0 nominal. **They therefore consume the ceremony allowance as well as the construction allowance**, which means the workstream has *negative* slack of 4.3 days before a single thing goes wrong. That is stated here rather than discovered on 8 September.

### 3.3 What is specified and not funded

| Block | Tasks | Days |
|---|---|---:|
| Generic REST connector (OpenAPI-driven) | `CONN-19` | 3.0 |
| Object storage — S3 / Azure Blob / GCS | `CONN-20` | 2.0 |
| SFTP / file-drop | `CONN-21` | 2.0 |
| Microsoft 365 / SharePoint with `Sites.Selected` | `CONN-22` | 3.5 |
| The convergent document ingestion pipeline + 2 review screens | `CONN-23` | 6.0 |
| On-Prem Connector Runtime + Fleet screen | `CONN-24` | 7.0 |
| Pulse T3 — webhook tier and inbound receiver | `CONN-25` | 2.5 |
| Pulse T1 — PostgreSQL logical-replication CDC | `CONN-26` | 3.5 |
| Pulse T1 — MySQL binlog and SQL Server CT/CDC | `CONN-27` | 3.0 |
| Relational family — MySQL, SQL Server, Oracle | `CONN-28` | 4.0 |
| ERP family — SAP S/4HANA OData V4 (+ ECC reference) | `CONN-29` | 4.0 |
| CRM family — Salesforce, Workday, Zendesk | `CONN-30` | 5.0 |
| Credential rotation, dual-credential rollover, panic-rotate | `CONN-31` | 2.5 |
| Connector Catalogue + Document Source Configuration screens | `CONN-32` | 1.5 |
| Reconciliation Sweep Report + Capture Tier hardening | `CONN-33` | 1.0 |
| | **15 tasks** | **50.5** |

### 3.4 The arithmetic, stated plainly

```
Specified scope, CONN-01 .. CONN-33                    81.5 e-d
Funded budget                                          31.0 e-d
─────────────────────────────────────────────────────────────
DEFICIT against nominal budget                        −50.5 e-d   (163% over)
DEFICIT against net construction time (26.7)          −54.8 e-d   (205% over)
```

**This workstream does not fit its budget and cannot be made to fit by compression.** UI scaffolding compresses three-to-five-fold with a coding agent and that compression is already applied — the Health Board at 3.0 days for a live operations surface with six status dimensions assumes it. Connector work does *not* compress at that rate, because the cost of a connector is not the code, it is the vendor-specific trap list in Appendix A of `04_Context_Connect_Integration_Fabric.md`: Snowflake's account-identifier forms, SQL Server's `VIEW DEFINITION` requirement, BigQuery's location mismatch, Salesforce's `replicateable` flag, Jira's `fields`-defaults-to-`id` silent-nothing bug, Azure DevOps's throttle-delayed HTTP 200. Every one of those is a day of somebody's life, discovered against a real tenant, and no agent shortens it.

### 3.5 The deliberate cut, and what survives it

What the funded 31.0 delivers is **one complete vertical slice of the fabric, end to end, with one source family and two capture tiers**, plus the operational spine that makes adding the rest a matter of writing source logic only:

- the connector SPI as a formal, versioned, certified interface;
- the sandboxed worker runtime and the credential-brokering path;
- **one** connector — PostgreSQL — built to Appendix A §A.1 standard, including the generated grant script with its `ALTER DEFAULT PRIVILEGES` clause;
- the full connection lifecycle including the approval gate, read-only verification and usage scoping;
- discovery, snapshot digests, drift detection and the drift review queue;
- the health board and the diagnostic failure state;
- the change-event envelope, the queue, dedupe, ordering and the dead-letter path;
- **two** capture tiers — T4 incremental polling and T2 trigger-based;
- **the three lanes, complete, with the field restriction enforced by column-level `GRANT` and proved by a SQLSTATE test**;
- freshness SLOs, the reconciliation sweep, replay, backfill and the incident brake;
- the certification suite that makes connector nineteen cheap.

What it does not deliver is **breadth**: five of six source families, the on-prem runtime, the document pipeline, and two of four capture tiers. The demo needs one PostgreSQL connection (checklist row 7) and nothing else from this workstream, so the cut is survivable for the demo and is *not* survivable for a customer. That distinction belongs to the programme's Option A/B/C decision, not to this document.

---

## 4 · Task summary

### 4.1 Funded — CONN-01 to CONN-18

| ID | Title | Owner | Sprint · days | Effort | Depends on |
|---|---|---|---|---:|---|
| `CONN-01` | The connector SPI — eight methods, frozen | Basu | 2 · D18–D19 | 1.5 | `FND-05`, `FND-06`, `FND-07` |
| `CONN-02` | Sandboxed connector runtime and `:broker` credential injection | Basu | 2 · D19–D20 | 1.5 | `CONN-01`, `X21` |
| `CONN-03` | PostgreSQL connector and the grant-script generator | Basu | 2 · D21–D22 | 1.5 | `CONN-01`, `CONN-02` |
| `CONN-04` | Connection lifecycle, usage scoping, wizard, credentials panel | Basu | 2 · D22–D23 | 2.0 | `CONN-03`, `X16`, `X17` |
| `CONN-05` | The operational spine — scheduling, retries, checkpoints, politeness | Basu | 2 · D24–D25 | 2.0 | `CONN-02`, `CONN-04` |
| `CONN-06` | Change-event envelope, queue, T4 polling, partition manager | Basu | 2 · D26–D27 | 1.5 | `CONN-05` |
| `CONN-07` | Connections Health Board, prober, diagnostic failure state | Ather | 2 · D18–D20 | 3.0 | `FND-06`, `CONN-01` |
| `CONN-08` | Discovery, snapshot digests, column metadata, `pii_hint` | Ather | 2 · D21–D22 | 2.0 | `CONN-03` |
| `CONN-09` | Schema-drift detection and Schema Drift Review | Ather | 2 · D23–D25 | 2.5 | `CONN-08`, `X16` |
| `CONN-10` | The connector certification suite | Ather | 2 · D25–D27 | 2.5 | `CONN-01`, `CONN-03` |
| `CONN-11` | **The three lanes** — planner, classifier, field restriction | Basu | 3 · D28–D29 | 2.0 | `CONN-06`, `X24` |
| `CONN-12` | Freshness SLOs, reconciliation sweep, Pulse Freshness Board | Basu | 3 · D30 | 1.0 | `CONN-06`, `CONN-11` |
| `CONN-13` | Dead-letter queue and Replay Console | Basu | 3 · D31 | 1.0 | `CONN-06` |
| `CONN-14` | Sync Policy & Schedule Editor, Pause/Resume & Incident Brake | Ather | 3 · D28–D29 | 1.5 | `CONN-05` |
| `CONN-15` | Pulse T2 — trigger-based capture tier | Ather | 3 · D29–D30 | 1.0 | `CONN-06` |
| `CONN-16` | Backfill, replay windows, error-queue tuning | Ather | 3 · D30–D31 | 1.5 | `CONN-13` |
| `CONN-17` | Change Event Stream and Derivation Jobs Console | Ather | 3 · D32–D33 | 1.5 | `CONN-11`, `CONN-13` |
| `CONN-18` | Connector author's guide, generated docs, CONN smoke suite | Ather | 3 · D33–D34 | 1.5 | all of the above |
| | | | | **31.0** | |

### 4.2 Specified, not funded — CONN-19 to CONN-33

| ID | Title | Suggested owner | Effort | Depends on |
|---|---|---|---:|---|
| `CONN-19` | Generic REST connector, OpenAPI-driven | Basu | 3.0 | `CONN-10` |
| `CONN-20` | Object storage — S3 / Azure Blob / GCS | Ather | 2.0 | `CONN-10` |
| `CONN-21` | SFTP / file-drop | Ather | 2.0 | `CONN-10` |
| `CONN-22` | Microsoft 365 / SharePoint with `Sites.Selected` | Basu | 3.5 | `CONN-10` |
| `CONN-23` | The convergent document ingestion pipeline | Basu | 6.0 | `CONN-20`, `CONN-21`, `CONN-22` |
| `CONN-24` | The On-Prem Connector Runtime | Basu | 7.0 | `CONN-02`, `CONN-05` |
| `CONN-25` | Pulse T3 — webhooks and the inbound receiver | Ather | 2.5 | `CONN-06` |
| `CONN-26` | Pulse T1 — PostgreSQL logical replication | Basu | 3.5 | `CONN-06`, `CONN-15` |
| `CONN-27` | Pulse T1 — MySQL binlog, SQL Server CT/CDC | Basu | 3.0 | `CONN-26`, `CONN-28` |
| `CONN-28` | Relational family — MySQL, SQL Server, Oracle | Ather | 4.0 | `CONN-10` |
| `CONN-29` | ERP family — SAP S/4HANA OData V4 | Basu | 4.0 | `CONN-19` |
| `CONN-30` | CRM family — Salesforce, Workday, Zendesk | Ather | 5.0 | `CONN-19`, `CONN-25` |
| `CONN-31` | Credential rotation and panic-rotate | Ather | 2.5 | `CONN-04` |
| `CONN-32` | Connector Catalogue and Document Source Configuration screens | Ather | 1.5 | `CONN-23` |
| `CONN-33` | Reconciliation Sweep Report; Capture Tier Configuration hardening | Ather | 1.0 | `CONN-12` |
| | | | **50.5** | |

### 4.3 The internal critical path

```
CONN-01 (1.5) → CONN-02 (1.5) → CONN-03 (1.5) → CONN-04 (2.0) → CONN-05 (2.0)
              → CONN-06 (1.5) → CONN-11 (2.0) → CONN-12 (1.0)
= 13.0 chained engineer-days on one person (Basu) into 14.0 available.  SLACK = 1.0 DAY.
```

Ather's chain — `CONN-07 → CONN-08 → CONN-09 → CONN-10` at 10.0 into 10.0 — has **zero slack** and is gated at two points on Basu's output: `CONN-08` cannot start before `CONN-03` lands on D22, and `CONN-10` cannot start before both `CONN-01` and `CONN-03` are frozen. If `CONN-03` slips one day, Ather idles for one day and the certification suite loses half its budget. **`CONN-03` is therefore the single most schedule-critical task in the workstream**, which is why it is deliberately the smallest connector in Appendix A and why its 1.5 days assume the SPI and the runtime are already carrying the generic machinery.

**Demo obligation.** Checklist row 7 — *"A PostgreSQL connection is created, tested and shows `permitted_operations = {select}`"* — is `CONN` · Basu, proving gate **Gate C, Thursday 3 September (D26)**. The chain `CONN-01 → CONN-02 → CONN-03 → CONN-04` completes on **D23, Monday 31 August**, three working days before the gate. That buffer is deliberate and must not be spent.

### 4.4 Cross-track dependencies this workstream carries

| # | What `CONN` needs | From | Land-by | Consequence if late |
|---|---|---|---|---|
| **X17** | `platform_connections` with both `id uuid PRIMARY KEY` and `UNIQUE (org_id, id)` | PLAT · Aditya | **discharged D9** by `FND-06.2.b` | Basu cannot create a single Pulse table |
| **X16** | The approval engine — role-queue routing, `bound_to` digest binding, staleness invalidation, `CHECK (approver_user_id <> actor_user_id)` | PLAT · Aditya | **D17 · Fri 21 Aug** | `CONN-04`'s connection gate and `CONN-09`'s drift-resume gate stub their own approval, and the programme ships a fifth approval model |
| **X21** *(new)* | `POST /platform/v1/orgs/{org}/connections/{id}:broker` answering with a real handle, not the Prism mock | PLAT · Aditya | **D20 · Wed 26 Aug** | `CONN-02` cannot inject a credential; `CONN-03` cannot connect to anything; the demo row-7 chain stops |
| **X22** *(new)* | `GET /platform/v1/orgs/{org}/resource-grants:check` carrying `subject_id` | PLAT · Aditya | **D22 · Fri 28 Aug** | `CONN-04.4` usage scoping is unenforced and a connection is usable by every lake in the org |
| **X23** *(new)* | `helix_metadata_sidecars` created, and the `helix_lane2_writer` role grantable against it | LIFE · Aman | **D27 · Fri 4 Sep** | `CONN-11.3` has nothing to restrict lane 2 *to*; the field restriction cannot be built, only promised |
| **X24** *(new)* | `helix_proposals`, `helix_proposal_items`, `helix_review_queue_items` with `queue='pulse_merge'` accepted | ATLAS · Aman | **D27 · Fri 4 Sep** | Lane 3 has nowhere to put a proposal; meaning changes are silently dropped, which is the exact failure the product exists to prevent |
| **X25** *(new)* | `helix_lakes` and `helix_instance_versions` exist and are writable | LIFE · Aman | **D24 · Tue 1 Sep** | `helix_sync_schedules.lake_id`, `helix_derivation_jobs.lake_id` and `helix_freshness_slos.lake_id` have no referent |

**X23 and X24 are the ones to watch.** Both land on the last day of Sprint 2 and both are consumed by `CONN-11` on the first day of Sprint 3. There is no buffer. If either slips, `CONN-11` builds against a table that does not exist and the three lanes — the heart of Pulse — do not ship.

### 4.5 Six things authors keep asserting about this workstream that are not true

1. **"Pulse needs Kafka before it can start."** It does not. `helix_change_events` is the durable dedupe index and DLQ; the transport for the first two tiers is `helix_jobs` with `FOR UPDATE SKIP LOCKED`. The Kafka-class transport is required at the 50M-events/day design target and is explicitly out of scope here.
2. **"The connector SDK must be published to PyPI."** No. Connectors are in-tree under `helix/connectors/` for the whole of this programme. The registration mechanism is an entry-point scan of an in-tree package directory, not a package index.
3. **"`discover()` needs row counts to be useful."** It must not have them. `discover()` is control-plane and returns structure only; `profile()` is data-plane and requires the same elevation as reading a concept. A discovery call that returns row counts and sample values leaks business content to admins explicitly blocked from reading concepts. A table named `layoff_candidates_2026` is a disclosure with zero rows attached.
4. **"Connect can reuse AgentCore's connector page."** Only at one level of three. AgentCore has connection *instances*; Helix has definitions → installs → instances. The page is renamed **Connections**; the Catalogue tab called Connectors is the driver shelf, and it is net-new.
5. **"The on-prem runtime is a firewall change."** It is outbound-only mTLS, the pattern enterprises already accept from Power BI gateway and Fivetran HVR-class tools. No inbound hole. It is deferred here for effort, not for network policy.
6. **"Pausing a sync needs an approval."** Never. Disabling is ungated while enabling is heavily gated — never put an approval queue between an operator and a kill switch. Pausing is loudly ledgered with an automatic post-hoc review, and that is the whole control.

---

## 5 · The funded tasks

### CONN-01 · The connector SPI — eight methods, frozen

| | |
|---|---|
| **Owner** | Basu |
| **Sprint** | 2 · D18–D19 · Mon 24 – Tue 25 Aug 2026 |
| **Effort** | 1.5 engineer-days |
| **Depends on** | `FND-05` (frozen `/platform/v1` contract), `FND-06` (`platform_connections` shell), `FND-07` (executable `helix_` schema pack) |
| **Blocks** | `CONN-02`, `CONN-03`, `CONN-07`, `CONN-10`, and every deferred connector task |
| **Screens** | backend only |
| **Tables** | none created; reads `platform_connector_definitions` |

Every source, present and future, implements one contract. This task freezes that contract as an abstract base class plus a JSON-Schema-validated manifest, so that writing connector number nineteen means writing source logic only — the framework, not the connector, owns scheduling, retries, rate-limit budgets, checkpointing, structured logging and metrics. It is first because everything else in the workstream is either an implementation of it or a consumer of it, and because a contract that changes after three connectors exist is three rewrites.

**Subtasks**

- **CONN-01.1** — The abstract interface
  - CONN-01.1.a — Create `helix/connectors/spi/__init__.py` and `helix/connectors/spi/base.py` declaring `class Connector(abc.ABC)` with exactly eight members: `manifest` (a class property returning a validated `ConnectorManifest`), `auth`, `test()`, `discover()`, `profile()`, `read(spec)`, `capture()`, `health()`. No ninth member; a connector needing one is a signal the framework is missing something.
  - CONN-01.1.b — Type every signature with Pydantic v2 models in `helix/connectors/spi/models.py`: `TestResult`, `DiscoveryResult`, `ProfileResult`, `ReadSpec`, `ReadBatch`, `CaptureBatch`, `HealthReport`. `ReadSpec` carries `cursor: str | None`, `entities: list[str]`, `max_rows: int`, `max_bytes_scanned: int | None`, `politeness: PolitenessWindow`.
  - CONN-01.1.c — Enforce the `discover()` / `profile()` security boundary in the type system, not in a comment: `DiscoveryResult` has **no** field capable of carrying a row count or a sample value, and `ProfileResult` is the only model that does. A `model_config = ConfigDict(extra='forbid')` on `DiscoveryResult` makes a connector that tries to smuggle one fail at validation.
  - CONN-01.1.d — Declare `class ConnectorError(Exception)` with the typed subclasses `Unreachable`, `AuthFailed`, `PermissionDenied`, `RateLimited(retry_after: float)`, `QuotaExceeded`, `SchemaUnavailable`, `NotSupported(capability: str)`. The spine branches on these; a connector raising a bare `Exception` fails certification.
- **CONN-01.2** — The manifest and its capability flags
  - CONN-01.2.a — Write `helix/connectors/spi/manifest.schema.json` — a JSON Schema (draft 2020-12) for `platform_connector_definitions.manifest`. Required: `key`, `version` (semver), `name`, `category`, `integration_patterns[]` matching the `platform_connections.integration_method` CHECK vocabulary, `auth_methods[]`, `capabilities{}`, `sandbox_profile{}`.
  - CONN-01.2.b — Define `capabilities` as exactly seven booleans plus one enum, each declared rather than promised: `incremental`, `change_feed`, `pushdown`, `schema_evolution`, **`deletes_detectable`**, `profile_supported`, `pii_classification_supported`, and `max_capture_tier: 1|2|3|4|5|6`. `deletes_detectable` is the flag teams forget and the one that silently corrupts a lake, so a manifest omitting it fails schema validation rather than defaulting to `true`.
  - CONN-01.2.c — Define `auth_methods[]` **method-first, not field-first**: each entry is `{method_key, display_name, status: recommended|supported|deprecated|rejected, fields[]}`, where `fields[]` is the credential field set for *that method only*. A flat `host/username/password/port` form does not survive contact with Snowflake workload identity federation or Microsoft `Sites.Selected`, and the schema makes the flat form unexpressible.
  - CONN-01.2.d — Add `grant_script_template: string | null` — a Jinja2 template path. Every connector that reaches a source by a technical user ships one, and §A of Doc 04 requires it to include the FUTURE / `ALTER DEFAULT PRIVILEGES` clause. `null` is permitted only when `auth_methods[].status == 'recommended'` is a workload-identity method.
- **CONN-01.3** — Registration and versioning
  - CONN-01.3.a — Implement `helix/connectors/registry.py::discover_connectors()` scanning `helix/connectors/impl/*/manifest.json`, validating each against the schema, and returning a `dict[(key, version), ConnectorClass]`. In-tree entry-point scan only; no package index, no dynamic download.
  - CONN-01.3.b — Implement `helix/connectors/registry.py::sync_definitions()` which `POST`s each validated manifest to `POST /platform/v1/connector-definitions` — **the only write path**, because `platform_connector_definitions` is PLAT-owned. Idempotent on `UNIQUE (key, version)`.
  - CONN-01.3.c — Version policy, written into `helix/connectors/spi/VERSIONING.md` and enforced by `CONN-10`: a connector version is semver; a **major** bump is permitted only when `discover()` output shape changes; a major bump raises a Context Ops review listing affected concepts rather than producing hundreds of spurious diffs. Every concept records `connector_version` in frontmatter (§3.7.3 of Doc 04).
  - CONN-01.3.d — Write `helix/connectors/spi/CHANGELOG.md` with an entry for `1.0.0` and the sentence *"this interface is frozen for the duration of the programme; a change requires a written decision recorded here."*

**Acceptance criteria**
- `helix/connectors/spi/base.py` declares exactly eight abstract members and CI asserts the count.
- A manifest omitting `capabilities.deletes_detectable` fails `jsonschema` validation with a `required` error.
- A `DiscoveryResult` constructed with any extra field raises `pydantic.ValidationError`; a row count cannot be expressed on it.
- `discover_connectors()` returns an empty dict on a tree with no implementations and does not raise.
- `sync_definitions()` run twice against the same manifests produces zero duplicate rows in `platform_connector_definitions`.
- No module under `helix/connectors/` imports from `agentcore.*` — CI-enforced by grep.

**Smoke tests**
```bash
cd helix && uv run pytest connectors/tests/spi -q
# PASS: 24 passed  — expect explicit cases for the eight-member count,
#       the DiscoveryResult extra-field refusal, and the deletes_detectable requirement

uv run python -c "
from helix.connectors.spi.base import Connector
import inspect
m = [n for n,_ in inspect.getmembers(Connector) if not n.startswith('_')]
assert sorted(m) == ['auth','capture','discover','health','manifest','profile','read','test'], m
print('PASS: SPI surface is exactly eight members')"

uv run python -m helix.connectors.registry --validate-all
# PASS: 0 manifests, 0 errors   (empty tree is a pass on D19)

grep -rn "from agentcore\|import agentcore" helix/connectors/ && echo "FAIL" || echo "PASS: no AgentCore import"
```

**Done when** — a developer can open `helix/connectors/spi/base.py`, read eight method signatures and a frozen changelog entry, and knows exactly what writing a connector requires without asking anyone.

---

### CONN-02 · Sandboxed connector runtime and `:broker` credential injection

| | |
|---|---|
| **Owner** | Basu |
| **Sprint** | 2 · D19–D20 · Tue 25 – Wed 26 Aug 2026 |
| **Effort** | 1.5 engineer-days |
| **Depends on** | `CONN-01`; **X21** — `:broker` answering for real by D20 |
| **Blocks** | `CONN-03`, `CONN-05`, `CONN-10`, `CONN-24` |
| **Screens** | backend only |
| **Tables** | none |

Connectors run in a sandboxed worker runtime — a separate process with no ambient credentials and controlled egress — so that a faulty or malicious connector cannot touch the platform plane, and so that partner and community connectors become possible later without widening trust. This task builds that runtime as `helix/sandbox` (port **8103**, health only, no ingress, egress restricted to 443 outbound under an FQDN allowlist) and the credential path that feeds it: `:broker` returns a short-lived handle, decryption happens just-in-time in memory, and the secret never appears in a job payload, a queue message, a log line or an error trace.

**Subtasks**

- **CONN-02.1** — The runner
  - CONN-02.1.a — Create `helix/sandbox/app/runner.py` exposing `run(job: ConnectorJob) -> ConnectorResult`. A `ConnectorJob` carries `{connector_key, connector_version, method, spec, handle_id, org_id, connection_id, correlation_id, trace_id, span_id}` — **and no credential field, which is enforced by the Pydantic model having no such field.**
  - CONN-02.1.b — Create `helix/sandbox/app/policy.py` implementing the egress allowlist: the runner resolves the target host from `dsn_template` and refuses any host not present in the connection's `config.allowed_hosts[]`, raising `PermissionDenied` before a socket is opened.
  - CONN-02.1.c — Bind `/healthz`, `/readyz` and `/metrics` on **8103**, pod-IP only, no ingress object and no Front Door origin. "No endpoint" means no *business* endpoint, not no socket — a portless worker cannot be distinguished from one wedged on a poisoned message.
  - CONN-02.1.d — Write `helix/sandbox/Dockerfile` with `EXPOSE 8103`, a non-root user, a read-only root filesystem, and no shell in the final layer. Register it in `deploy/ports.yaml` as `{name: helix-sandbox, port: 8103, health_only: true, scale_to_zero: true, egress_only: true}` so `deploy/check_ports.py` passes.
- **CONN-02.2** — The credential path
  - CONN-02.2.a — Implement `helix/connectors/spi/broker.py::acquire(org_id, connection_id) -> BrokeredHandle` calling `POST /platform/v1/orgs/{org}/connections/{id}:broker`. The response is `{handle_id, expires_at, dsn_template, permitted_operations, politeness}` — **never a secret**. Assert `expires_at - now() <= 300s` and raise if the control plane returns anything longer.
  - CONN-02.2.b — Implement the sidecar injection: the handle is exchanged for the live credential by a sidecar process reachable only over a unix domain socket at `/run/helix/broker.sock`, and the credential lives in a `bytearray` that is zeroed in a `finally` block. The connector receives a connected driver object, never a string.
  - CONN-02.2.c — Refuse to proceed when `permitted_operations` is anything other than exactly `{select}`. Raise `PermissionDenied("connection permits operations beyond select: …")`. **This is where the read-only guarantee becomes structural**: Helix binds nothing whose permitted operations exceed `{select}`.
  - CONN-02.2.d — Install the structured-logging redaction filter `helix/core/app/logging/redaction.py` matching credential patterns (`password=`, `pwd=`, `secret`, `token`, `private_key`, `-----BEGIN`, base64 runs over 40 chars adjacent to those keys) on every handler in the sandbox and the workers, and add a CI test that logs a fabricated DSN and asserts the emitted line contains `***`.
- **CONN-02.3** — Isolation proof
  - CONN-02.3.a — Assert by test that the sandbox process holds **no** environment variable matching `.*(SECRET|KEY|PASSWORD|TOKEN|DSN).*` at start-up, by reading `os.environ` in the runner's first line and failing hard if any match.
  - CONN-02.3.b — Assert the sandbox cannot reach `:8007`, `:8100`, `:8101` or `:5432` by attempting a connect in a test marked `@pytest.mark.network_policy` and asserting `ConnectionRefusedError` or timeout. Skip with a recorded reason when run outside the compose network.
  - CONN-02.3.c — Add `helix/sandbox/tests/test_no_credential_in_payload.py`: construct a `ConnectorJob`, dump it to JSON, and assert the serialised form contains none of a set of canary strings planted in a fake secret.

**Acceptance criteria**
- `ConnectorJob` has no field capable of holding a credential, proved by `set(ConnectorJob.model_fields) & {"password","secret","token","credential","dsn"} == set()`.
- A brokered handle with `expires_at` more than 300 seconds ahead is rejected by the client with a typed error.
- A connection whose `permitted_operations` is `{select,insert}` causes every connector method to raise `PermissionDenied` before any network call.
- `deploy/check_ports.py` exits 0 with `helix-sandbox` bound to 8103 and marked health-only.
- A log line containing a fabricated password is emitted redacted.

**Smoke tests**
```bash
cd helix && uv run pytest sandbox/tests connectors/tests/test_broker.py -q
# PASS: expect explicit cases for the 300s ceiling, the {select} refusal,
#       the environment-variable sweep and the redaction filter

docker compose -f deploy/compose/docker-compose.yml up -d helix-sandbox
curl -sf http://localhost:8103/healthz && echo " PASS: sandbox healthz"
docker compose exec helix-sandbox sh -c 'env | grep -Ei "secret|key|password|token|dsn"' \
  && echo "FAIL: credential-shaped env var present" || echo "PASS: no credential-shaped env"

python deploy/check_ports.py && echo "PASS: ports.yaml consistent"
```

**Done when** — a connector job can be dispatched to the sandbox, connect to a source using a brokered handle, and a `grep` of every log file and every queue payload produced by that run finds no fragment of the credential.

---

### CONN-03 · PostgreSQL connector and the grant-script generator

| | |
|---|---|
| **Owner** | Basu |
| **Sprint** | 2 · D21–D22 · Thu 27 – Fri 28 Aug 2026 |
| **Effort** | 1.5 engineer-days |
| **Depends on** | `CONN-01`, `CONN-02` |
| **Blocks** | `CONN-04`, `CONN-08`, `CONN-10`, `CONN-15`, `CONN-26`; **demo checklist row 7** |
| **Screens** | backend only |
| **Tables** | none |

The first and, in this programme, the only connector. PostgreSQL is chosen because it is the demo source, because it is the source Helix itself runs on so a test fixture is free, and because §A.1 of Doc 04's appendix is fully verified. It is built to full Appendix A standard rather than as a stub, because it is the reference every later connector is written against and because `CONN-10` certifies against it. **This is the single most schedule-critical task in the workstream**: Ather's entire Sprint 2 chain waits on it.

**Subtasks**

- **CONN-03.1** — Auth methods, method-first
  - CONN-03.1.a — Declare in `helix/connectors/impl/postgresql/manifest.json` the auth methods with their true 2026 status: `scram-sha-256` (recommended; fields `host, port(5432), database, user, password, sslmode, sslrootcert`), `cert` mTLS (recommended; `host, port, database, user, sslcert, sslkey, sslrootcert` — **no password field at all**), `gss` Kerberos, `oauth` SASL OAUTHBEARER (new in PG 18; `oauth_issuer, oauth_client_id, oauth_scope`), cloud IAM (RDS / Azure Entra / Cloud SQL — cloud-issued token **passed in the `password` field**, which is a documented quirk and belongs in the field help text), `md5` marked `deprecated`, and `trust` marked `rejected`.
  - CONN-03.1.b — Reject `sslmode=require` in config validation with the message *"`require` does not verify the certificate; use `verify-full`"*. Only `verify-full` verifies. This is a one-line check that prevents a whole class of silent downgrade.
  - CONN-03.1.c — Add a config validator refusing a PgBouncer transaction-pooling endpoint when `capture()` is requested, because transaction pooling breaks replication connections, prepared statements and `SET search_path`. Detect by probing `SHOW pool_mode` and treating a successful response as the signal.
- **CONN-03.2** — `test()` and read-only verification
  - CONN-03.2.a — `test()` performs, in order: TCP reachability with a 5-second timeout; authentication; `SELECT current_user, version()`; and then the read-only verification.
  - CONN-03.2.b — Read-only verification queries `pg_roles` for `rolsuper`, `rolcreatedb`, `rolcreaterole`, `rolbypassrls` and `has_database_privilege(current_user, current_database(), 'CREATE')`, and additionally attempts `CREATE TEMP TABLE _helix_probe(x int)` inside a transaction that is unconditionally rolled back. If any write capability is present, `test()` returns `TestResult(read_only=False, warnings=[…])` **and the connection cannot be saved as `read_only_verified = true`** — read-only comes from the GRANT on the technical user, never from an OAuth scope, and the connector's job is to verify that grant rather than assume the token constrains it.
  - CONN-03.2.c — Emit `permitted_operations` computed from the probe, so `platform_connections.permitted_operations` is populated from evidence rather than from a form field. Demo checklist row 7 displays exactly this.
  - CONN-03.2.d — Handle the empty-catalogue silent failure: after `discover()`, if `object_count == 0`, return the warning *"0 objects discovered — verify metadata grants"*, **never "connected successfully"**. `information_schema` is privilege-filtered and returns zero rows when the grant is missing, which is indistinguishable from an empty database.
- **CONN-03.3** — `discover()` and `profile()`
  - CONN-03.3.a — Discover from `pg_catalog`, **not `information_schema`** — the latter is privilege-filtered, the former is not. Read `pg_class`, `pg_attribute`, `pg_namespace`, `pg_index`, `pg_constraint`, `pg_description` (comments), `pg_get_viewdef()`, `pg_inherits`.
  - CONN-03.3.b — Return a `DiscoveryResult` carrying qualified names, types, nullability, primary keys, foreign keys, view definitions and column comments. **No row counts, no distinct values, no samples** — the model cannot express them.
  - CONN-03.3.c — Implement `profile()` separately, returning row-count estimates from `pg_class.reltuples` first and exact counts only when `ReadSpec.exact_counts` is set, plus per-column null rate and distinct cardinality on a `TABLESAMPLE SYSTEM` sample. Guard every profile query with `SET LOCAL statement_timeout` from `politeness`.
- **CONN-03.4** — The grant script
  - CONN-03.4.a — Write `helix/connectors/impl/postgresql/grant_script.sql.j2` generating, from the connection's scope selection, the exact DDL a DBA runs — and **always including the FUTURE clause**, because `GRANT SELECT ON ALL TABLES` is point-in-time and without `ALTER DEFAULT PRIVILEGES` the connector works on day 1 and silently misses every table created afterwards:
    ```sql
    CREATE ROLE helix_reader LOGIN PASSWORD '<set-by-dba>';
    GRANT CONNECT ON DATABASE {{ database }} TO helix_reader;
    {% for s in schemas %}
    GRANT USAGE ON SCHEMA {{ s }} TO helix_reader;
    GRANT SELECT ON ALL TABLES IN SCHEMA {{ s }} TO helix_reader;
    ALTER DEFAULT PRIVILEGES IN SCHEMA {{ s }} GRANT SELECT ON TABLES TO helix_reader;
    {% endfor %}
    -- PG14+ shortcut covering every schema including future ones:
    -- GRANT pg_read_all_data TO helix_reader;
    ```
  - CONN-03.4.b — Expose the rendered script on the wizard's scope step as copy-to-clipboard text with a one-line explanation. We do not ask a customer to "create a read-only user"; we hand them the exact DDL.
  - CONN-03.4.c — Add a `verify_grant()` helper the wizard calls after the DBA reports having run it, re-running `test()` and diffing `object_count` against the pre-grant probe, so the customer sees *"12 → 340 objects visible"* rather than a bare green tick.
- **CONN-03.5** — `read()`, `capture()` and `health()`
  - CONN-03.5.a — `read(spec)` streams by server-side cursor with `itersize` from politeness, honours `max_rows`, and yields `ReadBatch` objects carrying `cursor` set to the watermark column value of the last row.
  - CONN-03.5.b — `capture()` declares `NotSupported('change_feed')` in this task and returns the watermark strategy — `xmin` or a configured `updated_at` column. T1 logical replication is `CONN-26`, deferred; T2 triggers are `CONN-15`. Declaring rather than faking is the point: a source without a change feed shows *"freshness: daily poll"*, never a fake live badge.
  - CONN-03.5.c — `health()` returns reachability, round-trip latency in milliseconds, `pg_postmaster_start_time()`, and — when the role has it — `pg_replication_slots.wal_status`, because **an unconsumed replication slot pins WAL forever, the disk fills and the server dies**, which is the number-one outage caused by naive CDC. Build the lag alarm before the reader.

**Acceptance criteria**
- Against a fixture PostgreSQL where `helix_reader` holds only `SELECT`, `test()` returns `read_only=True` and `permitted_operations == ['select']`.
- Against the same fixture where `helix_reader` also holds `INSERT`, `test()` returns `read_only=False` and the connection cannot reach `active`.
- Against a fixture with no `USAGE` on any schema, `discover()` returns `object_count == 0` **and** the warning string `0 objects discovered — verify metadata grants`.
- `DiscoveryResult` from a 40-table fixture contains 40 qualified names, every foreign key, and **zero row counts**.
- The rendered grant script contains the literal string `ALTER DEFAULT PRIVILEGES` once per selected schema.
- A connection string with `sslmode=require` is rejected at validation with the `verify-full` message.

**Smoke tests**
```bash
docker run -d --name pgsrc -e POSTGRES_PASSWORD=x -p 5434:5432 postgres:16
export SRC="postgresql://postgres:x@localhost:5434/postgres"
psql "$SRC" -c "CREATE SCHEMA hr; CREATE TABLE hr.employees(id int primary key, email text);
                CREATE ROLE helix_reader LOGIN PASSWORD 'r';
                GRANT CONNECT ON DATABASE postgres TO helix_reader;"
# deliberately WITHOUT usage on hr — the silent-failure case
cd helix && uv run python -m helix.connectors.impl.postgresql.cli test \
  --dsn "postgresql://helix_reader:r@localhost:5434/postgres"
# PASS: expect  read_only=True  object_count=0
#       warning "0 objects discovered — verify metadata grants"

psql "$SRC" -c "GRANT USAGE ON SCHEMA hr TO helix_reader;
                GRANT SELECT ON ALL TABLES IN SCHEMA hr TO helix_reader;"
uv run python -m helix.connectors.impl.postgresql.cli discover \
  --dsn "postgresql://helix_reader:r@localhost:5434/postgres" | jq '.objects | length'
# PASS: 1

uv run python -m helix.connectors.impl.postgresql.cli grant-script --schemas hr | grep -c "ALTER DEFAULT PRIVILEGES"
# PASS: 1
```

**Done when** — a developer with a PostgreSQL host, a database name and a password can produce, in one command, a working connection, a rendered grant script for their DBA, and a discovery listing that is honest about how much of the database they can actually see.

---

### CONN-04 · Connection lifecycle, usage scoping, wizard and credentials panel

| | |
|---|---|
| **Owner** | Basu |
| **Sprint** | 2 · D22–D23 · Fri 28 – Mon 31 Aug 2026 |
| **Effort** | 2.0 engineer-days |
| **Depends on** | `CONN-03`; **X16** approval engine (D17); **X17** `platform_connections` (D9); **X22** `resource-grants:check` (D22) |
| **Blocks** | `CONN-05`, `CONN-07`, `CONN-08`, `CONN-31`; **demo checklist row 7 · Gate C** |
| **Screens** | **Guided Connection Creation Wizard** (D, P1) · **Connection Detail & Operations** (D, P1) · **Credentials & Secrets Panel** (D, **P0**) |
| **Tables** | `helix_connection_scopes` (created); reads/mutates `platform_connections` via HTTP |

The path from picking a source type to an approved, active connection, and the write-only credential surface that makes it safe. Six steps: pick source type → pick **auth method** → render that method's credential fields → data-scope selection → **usage scoping** (which lakes may bind to this connection) → test → approval gate → active. Every new connection is gated, **with no "production source" qualifier**, because a gate whose applicability is self-classified by the person being gated is not a gate. This task carries the workstream's only demo obligation and its only P0 screen.

**Subtasks**

- **CONN-04.1** — The wizard, step by step
  - CONN-04.1.a — Build `helix/frontend/src/routes/connect/new/` as a six-step wizard with a persisted draft in `platform_connections` at `status='draft'`. Steps: `source`, `auth`, `credentials`, `scope`, `usage`, `review`.
  - CONN-04.1.b — Step `auth` renders **the method list from the manifest**, not a fixed form, and step `credentials` renders **only the fields declared for the chosen method**. A method marked `deprecated` renders with a warning; a method marked `rejected` is not offered at all.
  - CONN-04.1.c — Step `credentials` presents the acquisition ladder in the order the product steers toward, with the higher rungs visually primary: **(1)** no stored secret at all — workload identity; **(2)** OAuth 2.0 authorisation-code with rotating tokens; **(3)** scoped read-only technical user, with the generated grant script from `CONN-03.4` shown inline; **(4)** mTLS / key-pair; **(5)** static password, accepted but flagged and forced to carry a rotation policy before the step can be completed. The ladder is not advice in a tooltip; rung 5 is the only rung with a mandatory extra field.
  - CONN-04.1.d — Step `scope` writes `helix_connection_scopes` rows with `scope_kind` from the CHECK vocabulary (`schema`, `table`, `site`, `library`, `folder`, `bucket_prefix`, `topic`, `endpoint`, `repo_path`), `pattern`, and `include` boolean, so an exclusion is expressible and not merely an absence.
  - CONN-04.1.e — Step `review` renders the connection **config hash** and states in one sentence that approval binds to it: widening a read window or adding a schema later invalidates the approval and re-gates the connection.
- **CONN-04.2** — The Credentials & Secrets Panel (P0)
  - CONN-04.2.a — Build `helix/frontend/src/components/connect/CredentialsPanel.tsx`. On submit it `POST`s to the control plane's secrets endpoint and **never holds the value in component state after the request resolves** — the field is cleared in the same tick.
  - CONN-04.2.b — After save, the panel displays only `name`, `secret_type`, `fingerprint`, `acquisition_pattern`, `created_by`, `last_used_at`, `expires_at` and `health`. **There is deliberately no reveal control and no reveal endpoint**; emergencies use break-glass with dual control and a loud ledger entry, which is a `PLAT` surface and is linked, not embedded.
  - CONN-04.2.c — Render the four health states as distinct, non-colour-only affordances: `healthy`, `expiring` (with days remaining), `expired`, `quarantined`. Credential expiry is a health state, not an incident.
  - CONN-04.2.d — Implement the empty state (*"no credential saved — this connection uses workload identity"*), the loading state, and the failure state (*"the secrets service did not respond; the credential was not saved and must be re-entered"* — never a partial save).
- **CONN-04.3** — The approval gate
  - CONN-04.3.a — On wizard completion, `POST /platform/v1/orgs/{org}/approval-requests` with `gate='connection.create'`, `maker=<current subject>`, `checker_role='workspace_admin'`, `approvals_required=1`, `bound_to=<config hash>`. Transition `platform_connections.status` `draft → pending_approval`.
  - CONN-04.3.b — Compute the config hash over the canonical JSON of `{integration_method, config, politeness, connection_scopes[], environment_class, permitted_operations}` — **politeness is inside the hash**, so widening a read window re-gates.
  - CONN-04.3.c — Implement the four terminal paths: approved → `active`; rejected → `draft` with the reason surfaced; expired → `draft` with *"the approval request expired; the configuration may have changed"*; **self-approval attempted → the database refuses it** and the UI renders the typed error envelope, never a generic toast. Maker ≠ checker is a floor, not a preference.
  - CONN-04.3.d — Implement `delete` as a **blast-radius check**, not an approval: enumerate dependent lakes, sync schedules, watermarks and derivation jobs, display the counts, and require the connection name to be typed. Ten Pulse tables cascade on delete and the user must see what disappears.
- **CONN-04.4** — Usage scoping
  - CONN-04.4.a — Default a new connection to `mode='all_lakes_in_owner'` — every lake in the owning workspace. This is the normal enterprise case and must not require a decision.
  - CONN-04.4.b — Offer `mode='allowlist'` restricting to named lakes, and `mode='cross_workspace_grant'` which requires **two** approvals (the resource admin at the owning scope, and the consuming workspace admin) bound to the grant parameter hash.
  - CONN-04.4.c — Enforce at every touchpoint by calling `GET /platform/v1/orgs/{org}/resource-grants:check?resource_type=connection&resource_id={id}&subject_id={subject}&scope_path={path}` — on Composer source-pick, on Pulse feed bind, and on every connector job dispatch. Cache behind the org prefix with the `catalogue_epoch` claim as the invalidation signal; this is a hot path.
  - CONN-04.4.d — Implement the denial path: a lake outside the allowlist does not see the connection in the source picker **at all** (filtered, not disabled), and a direct API call returns the typed error envelope with reason code `resource_not_granted`.
- **CONN-04.5** — Connection Detail & Operations
  - CONN-04.5.a — Build the detail route with tabs `Overview`, `Objects`, `Health`, `Politeness`, `Credential`, `Bound lakes`. `Objects` and `Health` are populated by `CONN-08` and `CONN-07` respectively and render an explicit "not yet discovered" empty state until then.
  - CONN-04.5.b — Render on `Overview`, prominently, `read_only_verified` and `permitted_operations` — **this is what demo checklist row 7 shows**, and the caption states that read-only is a constraint the database enforces, not a promise the documentation makes.
  - CONN-04.5.c — Implement one-click **revoke & quarantine**: pauses every schedule bound to the connection, invalidates outstanding broker handles, sets `status='quarantined'`, and writes a ledger entry. Ungated, because it is a stop button.

**Acceptance criteria**
- A connection created by user A cannot be approved by user A; the attempt is refused **by the database** and the UI renders the typed envelope with the maker-≠-checker reason code.
- Editing `politeness.window_start` on an approved connection returns it to `pending_approval` because the config hash changed.
- A lake not on a connection's allowlist does not appear to have the connection in its source picker, and `resource-grants:check` returns `granted=false` for it.
- After saving a credential, no API response anywhere in the product contains its value; `GET` on the connection returns only `fingerprint`.
- Selecting the static-password rung without setting a rotation policy blocks the `credentials` step.
- Deleting a connection with three dependent sync schedules shows the number three before the confirmation is accepted.

**Smoke tests**
```bash
# maker ≠ checker, proved at the database, not the API
psql "$DSN" -c "SELECT platform_approval_decide('<req>', '<same-user>', 'approve');"
# PASS: ERROR ... check constraint "approval_maker_ne_checker"

# the config hash re-gates
curl -sX PATCH localhost/platform/v1/orgs/ORG1/connections/$C \
  -d '{"politeness":{"window_start":"00:00"}}' -H "$AUTH" | jq -r .status
# PASS: pending_approval

# usage scoping denies
curl -s "localhost/platform/v1/orgs/ORG1/resource-grants:check?resource_type=connection&resource_id=$C&subject_id=$LAKE_B&scope_path=org.pwc.hc1" \
  -H "$AUTH" | jq -r .granted
# PASS: false

# no credential ever echoes
curl -s localhost/platform/v1/orgs/ORG1/connections/$C -H "$AUTH" | grep -i "password\|secret_value" \
  && echo "FAIL" || echo "PASS: no credential in the response"
```

**Done when** — a project manager can watch someone create a PostgreSQL connection in the wizard, watch a second person approve it, and see the connection detail page display `read_only_verified: true` and `permitted_operations: {select}` without either person having seen the password after it was typed.

---

### CONN-05 · The operational spine — scheduling, retries, checkpointing, politeness

| | |
|---|---|
| **Owner** | Basu |
| **Sprint** | 2 · D24–D25 · Tue 1 – Wed 2 Sep 2026 |
| **Effort** | 2.0 engineer-days |
| **Depends on** | `CONN-02`, `CONN-04`; **X25** `helix_lakes` (D24) |
| **Blocks** | `CONN-06`, `CONN-14`, `CONN-24` |
| **Screens** | backend only |
| **Tables** | `helix_sync_schedules`, `helix_sync_runs`, `helix_capture_watermarks` |

The framework — not each connector — owns scheduling, retries with exponential backoff, rate-limit budgets per source, checkpointing, structured logs and metrics. This task builds that spine on `helix_jobs`, so that writing a connector means writing source logic only. It also builds the politeness controls that make the platform a good citizen on a customer's production system, which is a sales asset as well as an engineering one.

**Subtasks**

- **CONN-05.1** — Scheduling
  - CONN-05.1.a — Implement `helix/workers/app/pulse/scheduler.py` reading `helix_sync_schedules` where `NOT paused AND next_run_at <= now()` — the partial index `sync_schedules (org_id, next_run_at) WHERE NOT paused` already exists in the pack and is the intended access path.
  - CONN-05.1.b — Support the three modes from the CHECK vocabulary: `continuous` (a long-lived lease, re-armed on completion), `cron` (croniter over `cron_expr` in `timezone`), and `manual` (never auto-scheduled; `next_run_at` stays NULL).
  - CONN-05.1.c — Enforce the read window: when `window_start` and `window_end` are set, a job that becomes due outside the window is deferred to the next window opening rather than dropped, and `helix_sync_runs.trigger` records `schedule` with a `deferred_from` field in `error` — visible, not silent.
  - CONN-05.1.d — Enforce `concurrency_cap` per connection with a `pg_advisory_xact_lock` keyed on `hashtext(connection_id::text)` and a counting semaphore in Redis, so a cap of 2 means at most two concurrent reads against one customer host across every worker replica.
- **CONN-05.2** — Retries and backoff
  - CONN-05.2.a — Branch on the typed errors from `CONN-01.1.d`: `RateLimited` waits exactly `retry_after` and does not count against attempts; `Unreachable` and `QuotaExceeded` back off exponentially with full jitter, base 2 seconds, cap 900 seconds; `AuthFailed` and `PermissionDenied` **do not retry at all** and mark the connection unhealthy immediately, because retrying a bad credential is how accounts get locked out.
  - CONN-05.2.b — Cap attempts at `helix_jobs.max_attempts` (default 5) and transition to `state='dead'` on exhaustion, with the last error preserved in `helix_sync_runs.error` as structured JSON, never as a formatted string.
  - CONN-05.2.c — Increment `helix_capture_watermarks.consecutive_failures` on each failure and reset it to zero on success; a connection crossing a configurable threshold raises a health event consumed by `CONN-07`.
  - CONN-05.2.d — Honour `Retry-After` **on success responses too**. Azure DevOps returns HTTP 200 with `Retry-After` set on a throttle-delayed request, and retry-on-error logic alone never sees it. The spine checks the header regardless of status.
- **CONN-05.3** — Checkpointing and watermarks
  - CONN-05.3.a — Implement `helix/workers/app/pulse/watermark.py` owning every read and write of `helix_capture_watermarks`. **The framework owns cursors; the connector never does.** A connector returns a cursor value in its `ReadBatch`; only the spine persists it.
  - CONN-05.3.b — Persist the cursor **only after the batch's change events are durably written**, in the same transaction, so a crash between read and write re-reads rather than skips. At-least-once with idempotent downstream is the contract; at-most-once is never acceptable for a change feed.
  - CONN-05.3.c — Support the eight cursor types in the CHECK vocabulary — `timestamp`, `id`, `lsn`, `scn`, `binlog`, `delta_token`, `etag`, `hash` — with a per-type comparison function, because a `timestamp` cursor and an `lsn` cursor do not order the same way and a generic string compare corrupts both.
  - CONN-05.3.d — Implement **watermark overlap** as a per-connection setting defaulting to 300 seconds, because timestamp watermarks stack minute granularity, timezone ambiguity and eventually-consistent indexes. Overlap by hours where the source demands it, and de-duplicate on the idempotency key rather than trusting the boundary.
- **CONN-05.4** — Politeness and cost
  - CONN-05.4.a — Implement the per-connection query budget: `politeness.max_queries_per_run`, `politeness.statement_timeout_ms`, `politeness.max_rows_per_batch`, applied by the spine before the connector sees the spec.
  - CONN-05.4.b — Implement `politeness.max_bytes_scanned_per_run` and `politeness.dry_run_before_profile`. Snowflake and BigQuery charge per byte scanned; a profiling job on a 40TB table is a bill, not a load problem, and a surprise four-figure BigQuery bill from a discovery run is a churn event. Where the source supports a dry run natively, run it and refuse the real query if the estimate exceeds the budget.
  - CONN-05.4.c — Surface the estimate before the first compile as a structured field on `helix_sync_runs`, so the cost is displayed rather than discovered.
  - CONN-05.4.d — Emit OTel spans for every run with `span_id` propagated into `helix_sync_runs`, content-free by mandate — the span carries entity names and counts, never values.

**Acceptance criteria**
- A schedule with `window_start='01:00'`, `window_end='05:00'` that becomes due at 09:00 runs at 01:00 the following day, and `helix_sync_runs` records the deferral.
- A connector raising `AuthFailed` produces exactly one attempt, not five.
- A connector raising `RateLimited(retry_after=30)` waits 30 seconds and `helix_jobs.attempts` is unchanged.
- Killing the worker between `read()` and the watermark write leaves the cursor at its previous value, and the next run re-reads the same batch.
- Two concurrent runs against one connection with `concurrency_cap=1` serialise; the second waits rather than failing.
- A run whose dry-run estimate exceeds `max_bytes_scanned_per_run` fails with `QuotaExceeded` and never issues the real query.

**Smoke tests**
```bash
cd helix && uv run pytest workers/tests/pulse/test_scheduler.py workers/tests/pulse/test_backoff.py \
                          workers/tests/pulse/test_watermark_crash.py -q
# PASS: expect the crash-consistency case to be explicit and to use a real
#       transaction abort, not a mocked exception

uv run python -m helix.workers.cli schedule-preview --connection $C
# PASS: prints next 5 run times honouring the window and the timezone

# concurrency cap
uv run python -m helix.workers.cli run --connection $C & uv run python -m helix.workers.cli run --connection $C
wait
psql "$DSN" -tA -c "SELECT count(*) FROM helix_sync_runs WHERE connection_id='$C'
                    AND started_at > now() - interval '2 min';"
# PASS: 2 runs, non-overlapping started_at/finished_at intervals
```

**Done when** — a connection can be put on a nightly 01:00–05:00 window with a concurrency cap of one, and a week later `helix_sync_runs` shows seven runs, all inside the window, none overlapping, with a monotonic cursor and no gaps.

---

### CONN-06 · Change-event envelope, queue, T4 polling tier, partition manager

| | |
|---|---|
| **Owner** | Basu |
| **Sprint** | 2 · D26–D27 · Thu 3 – Fri 4 Sep 2026 |
| **Effort** | 1.5 engineer-days |
| **Depends on** | `CONN-05` |
| **Blocks** | `CONN-11`, `CONN-12`, `CONN-13`, `CONN-15`, `CONN-17`, `CONN-25`, `CONN-26` |
| **Screens** | backend only |
| **Tables** | `helix_change_events` (partitioned), `helix_derivation_job_events` |

All capture tiers emit **one** normalised envelope onto a durable queue. From there Pulse neither knows nor cares where a change came from — the connector's only job is translating the source's dialect into that envelope. This task builds the envelope, the queue semantics that make it trustworthy (per-source ordering, idempotency, backpressure, org-tagged fair scheduling), the daily partition manager the table requires, and the first capture tier: T4 incremental polling, which is the tier the demo runs on and the tier that works against any source with a change marker.

**Subtasks**

- **CONN-06.1** — The envelope
  - CONN-06.1.a — Define `helix/connectors/spi/events.py::ChangeEvent` mirroring `helix_change_events` exactly: `org_id, workspace_id, connection_id, lake_ids uuid[], tier smallint 1..6, kind ∈ {row_change, schema_change, doc_added, doc_modified, doc_removed}, entity, op ∈ {insert,update,delete,create,alter,drop}, cursor, version, observed_at, captured_at, payload_ref, idempotency_key, partition_key`.
  - CONN-06.1.b — Enforce that `payload_ref` is **a pointer to staged detail and never inline bulk data**, by validating that the field is a URI and by adding a size assertion on the serialised event capped at 8 KB.
  - CONN-06.1.c — Derive `idempotency_key` deterministically as `sha256(connection_id || entity || op || cursor || source_row_key)` so redelivery collapses on the existing `UNIQUE (org_id, connection_id, idempotency_key, captured_at)`, and derive `partition_key` as the source's natural ordering unit (schema-qualified table name for relational, drive item id for documents) so per-source ordering is expressible.
  - CONN-06.1.d — Distinguish `observed_at` (when the source says it happened) from `captured_at` (when we saw it) from `ingested_at` (when we processed it). Freshness is measured on the first-to-third gap and lying about it is the failure mode this whole subsystem exists to avoid.
- **CONN-06.2** — Queue semantics
  - CONN-06.2.a — Implement the writer in `helix/workers/app/pulse/ingest.py` using `INSERT … ON CONFLICT (org_id, connection_id, idempotency_key, captured_at) DO NOTHING` and returning the dedupe count, so redelivery is visible as a metric rather than invisible as correct behaviour.
  - CONN-06.2.b — Implement per-source ordering: consumers claim work grouped by `partition_key` with `FOR UPDATE SKIP LOCKED` on a per-key lease, so two workers never process the same source's events out of order.
  - CONN-06.2.c — Implement org-tagged fair scheduling: the claim query round-robins across distinct `org_id` values before depth-first within one, so **one tenant's flood cannot starve another**.
  - CONN-06.2.d — Implement backpressure at the documented 5,000 events/minute per-org quota: on breach, the producer receives a typed `QuotaExceeded`, the events already accepted are processed, and further events for that org **dead-letter rather than block the queue**. Backpressure then dead-letter is the defined breach behaviour and must be implemented as such, not as an unbounded buffer.
- **CONN-06.3** — Partitions and retention
  - CONN-06.3.a — Implement `helix/workers/app/pulse/partitions.py::ensure_partitions(days_ahead=14)` creating **daily** `RANGE (captured_at)` partitions on `helix_change_events`. Monthly partitions would hold 1.5 billion rows at the design target — unusable for vacuum, index build or detach.
  - CONN-06.3.b — Schedule it as an idempotent `helix_jobs` entry running hourly, and alarm if the furthest-future partition is less than 3 days ahead. **A missing partition is an insert failure on every capture tier at once**, so the alarm must fire days before the cliff.
  - CONN-06.3.c — Implement retention: 30 days hot, then `DETACH PARTITION` and archive to object storage as Parquet. The detach is a metadata operation and must never be a `DELETE`.
  - CONN-06.3.d — Do the same, monthly, for `helix_connection_health_history` on `observed_at`, default retention 90 days per `helix_retention_policies`.
- **CONN-06.4** — Tier 4 · incremental polling
  - CONN-06.4.a — Implement `helix/workers/app/pulse/tier4.py`: read the watermark, call `connector.read(ReadSpec(cursor=…))`, translate each row into a `ChangeEvent(tier=4, kind='row_change')`, write the batch, then advance the watermark in the same transaction.
  - CONN-06.4.b — Handle the three shapes of "ask-since" the industry actually offers: a timestamp predicate (`updated_at > cursor`), an OData delta token, and an opaque API cursor. All three converge on the same envelope; the connector translates, the spine does not care.
  - CONN-06.4.c — Handle `deletes_detectable == false` honestly: when the manifest says deletes cannot be seen, the tier records that fact on the run and the freshness badge reads *"polled · deletes not detected"*. This is the flag teams forget and the one that silently corrupts a lake, so it is surfaced rather than assumed.
  - CONN-06.4.d — Implement the debounce hand-off: events are written individually but the planner (`CONN-11`) is notified once per `(lake_id, entity)` per debounce window, so 4,000 row-changes in one table in one minute become one notification.

**Acceptance criteria**
- The same event delivered twice produces one row and a dedupe counter of one.
- Events for one `partition_key` are processed in `captured_at` order under two concurrent workers.
- With two orgs each producing 10,000 events, neither org waits more than one claim cycle behind the other.
- Exceeding 5,000 events/minute for one org dead-letters the excess and leaves the other org's throughput unchanged.
- `ensure_partitions()` run twice creates no duplicate partitions and raises no error.
- Fourteen daily partitions exist ahead of today after the job runs once.
- A serialised `ChangeEvent` never exceeds 8 KB and never contains a row value.

**Smoke tests**
```bash
cd helix && uv run pytest workers/tests/pulse/test_envelope.py workers/tests/pulse/test_fairness.py \
                          workers/tests/pulse/test_partitions.py -q

uv run python -m helix.workers.cli partitions --ensure --days-ahead 14
psql "$DSN" -tA -c "SELECT count(*) FROM pg_inherits i
                    JOIN pg_class p ON p.oid=i.inhparent
                    WHERE p.relname='helix_change_events';"
# PASS: >= 14

# dedupe
uv run python -m helix.workers.cli emit-test-event --connection $C --idempotency-key K1
uv run python -m helix.workers.cli emit-test-event --connection $C --idempotency-key K1
psql "$DSN" -tA -c "SELECT count(*) FROM helix_change_events WHERE idempotency_key='K1';"
# PASS: 1
```

**Done when** — a T4 polling connection can run for an hour against a changing source, and `helix_change_events` contains one row per real change, in order, with no duplicates, spread across the correct daily partitions.

---

### CONN-07 · Connections Health Board, prober, diagnostic failure state

| | |
|---|---|
| **Owner** | Ather |
| **Sprint** | 2 · D18–D20 · Mon 24 – Wed 26 Aug 2026 |
| **Effort** | 3.0 engineer-days |
| **Depends on** | `FND-06` (`platform_connections` shell); `CONN-01` for the `health()` signature |
| **Blocks** | `CONN-09`, `CONN-12`, `CONN-14` |
| **Screens** | **Connections Health Board** (D, P1) · **Connection Test Failure / Diagnostic state** (D, P1) · the `Health` tab of **Connection Detail & Operations** |
| **Tables** | `helix_connection_health_current`, `helix_connection_health_history` (partitioned) |

Connect becomes an operations surface, not a setup wizard. Every connection continuously shows reachability, latency, last successful read, credential expiry, schema-drift status and rate-limit headroom. This is Ather's first task on the track and it is chosen deliberately: it is well-specified, it consumes the platform contract he learned in Sprint 1, and its only hard dependency — `platform_connections` — has existed since D9.

**Subtasks**

- **CONN-07.1** — The prober
  - CONN-07.1.a — Implement `helix/workers/app/connect/prober.py` iterating active connections on a cadence derived from `environment_class` — production every 60 seconds, non-prod every 300, sandbox every 900 — and calling `connector.health()` through the sandbox.
  - CONN-07.1.b — **Upsert** into `helix_connection_health_current` on `UNIQUE (org_id, connection_id)`, and append to `helix_connection_health_history`. The current table is deliberately a regular table, not a view or a matview: matviews over tenant data are prohibited because RLS is never applied on matview reads, and a `DISTINCT ON` over the history table is too slow for a board that refreshes per page load.
  - CONN-07.1.c — Populate `credential_expires_at` from the control plane's secret metadata, never from the secret itself, and classify `expiring` at 14 days. Certificates and tokens carry expiry metadata; surfacing it as a health state is the difference between a planned rotation and a 3 a.m. incident.
  - CONN-07.1.d — Populate `rate_limit_headroom_pct` from the connector's `HealthReport`, and `quota_state` from the spine's budget counters. Where a source publishes limits at runtime — Salesforce's `GET /limits` and `Sforce-Limit-Info`, Jira's `X-RateLimit-*` — read them and never hardcode.
  - CONN-07.1.e — Write a failure as a health row, not as an exception: an unreachable connection produces `reachable=false` with an `error_class`, and the prober continues to the next connection. One dead source must not stop the board.
- **CONN-07.2** — The board
  - CONN-07.2.a — Build `helix/frontend/src/routes/connect/health/` as a dense table with one row per connection and six status columns: reachability, latency, last successful read, credential expiry, drift status, rate-limit headroom.
  - CONN-07.2.b — Filter by workspace, by `environment_class`, by status and by health; sort by worst-first as the default, because an operations surface opens on the problem.
  - CONN-07.2.c — Implement all five states properly: **loading** (skeleton rows, not a spinner over an empty page), **empty** (*"no connections yet"* with a link to the wizard), **empty-after-filter** (*"no connections match"* with a clear-filters control — a different state and a different message), **partial** (the board renders with a banner when the prober's last sweep is stale), and **error** (the board renders the last known values with an explicit *"last updated N minutes ago"* rather than showing nothing).
  - CONN-07.2.d — Use design tokens only, in px never rem, with no hex literals, and do not touch `--datatype-*`, `--jse-*`, `--node-*`, `--status-*` or the AG Grid theme. Verify the board in both light and dark themes; the functional-token CI gate must stay green.
  - CONN-07.2.e — Render every status with a shape or a label as well as a colour. `--status-*` tokens encode meaning and colour-only encoding fails accessibility and fails a colour-blind operator at 3 a.m.
- **CONN-07.3** — The diagnostic failure state
  - CONN-07.3.a — Build `helix/frontend/src/components/connect/TestFailureDiagnostic.tsx` turning a failed reachability or permission test into an actionable diagnosis rather than a red toast.
  - CONN-07.3.b — Map each typed error from `CONN-01.1.d` to a diagnosis, a likely cause and a next action. Seed the map with the traps that actually happen: `Unreachable` on a Snowflake-shaped account identifier → *"account identifier format — `orgname-account_name` vs `xy12345.us-east-1`; a wrong form gives DNS timeouts that look like network problems"*; `PermissionDenied` with `object_count == 0` → *"metadata visibility is permission-filtered; without `VIEW DEFINITION` `sys.tables` silently returns zero rows"*; `AuthFailed` on Teradata → *"wrong `logmech` reports `8017: UserId, Password or Account is invalid` — this is a mechanism mismatch, not a credential problem"*; a certificate chain error on SQL Server → *"ODBC 18 flipped `Encrypt` to `yes` by default; install the CA rather than setting `TrustServerCertificate=yes`"*.
  - CONN-07.3.c — Display the exact request that failed with **every credential-shaped substring redacted by the same filter as the logs**, so a support engineer sees the shape without seeing the secret.
  - CONN-07.3.d — Offer three next actions where applicable: re-run the test, open the generated grant script, and copy a diagnostic bundle (connection id, error class, timestamp, correlation id — never a credential).

**Acceptance criteria**
- The prober completes a sweep of 200 connections where 50 are unreachable, and produces 200 health rows.
- `helix_connection_health_current` holds exactly one row per connection after ten consecutive sweeps.
- A credential expiring in 10 days renders as `expiring · 10 days`, not as `healthy`.
- The board's empty state and its empty-after-filter state show different messages.
- Every status indicator carries a text label; a screenshot converted to greyscale remains readable.
- The functional-token CI gate is green in both themes and no hex literal appears in the new components.
- A failed test on a source with zero discovered objects shows the metadata-grant diagnosis, not a generic failure.

**Smoke tests**
```bash
cd helix && uv run pytest workers/tests/connect/test_prober.py -q
uv run python -m helix.workers.cli probe --once --org ORG1
psql "$DSN" -tA -c "SELECT count(*), count(*) FILTER (WHERE reachable IS FALSE)
                    FROM helix_connection_health_current WHERE org_id='ORG1';"
# PASS: one row per active connection; unreachable counted, not missing

cd helix/frontend && npm run test -- connect/health
npm run lint:tokens        # PASS: 0 hex literals, 0 rem units in new files
npm run test:a11y -- --route /connect/health
# PASS: 0 colour-only status encodings
```

**Done when** — an operator can open one page, see every connection in the organisation ranked worst-first, and for any red row read a sentence that tells them what to do next.

---

### CONN-08 · Discovery, snapshot digests, column metadata, `pii_hint`

| | |
|---|---|
| **Owner** | Ather |
| **Sprint** | 2 · D21–D22 · Thu 27 – Fri 28 Aug 2026 |
| **Effort** | 2.0 engineer-days |
| **Depends on** | `CONN-03` (a connector whose `discover()` returns something), `CONN-04` (scope selection) |
| **Blocks** | `CONN-09`, `CONN-10`; consumed by `AUTO` (source picker) and `GRAPH` |
| **Screens** | the `Objects` tab of **Connection Detail & Operations** |
| **Tables** | `helix_discovered_schemas`, `helix_discovered_objects` |

Discovery is what turns a connection into a thing a Composer, an Autopilot brief and a pack slot binding can reason about. It is also a security boundary: `discover()` returns structure only, and the storage layer must not be capable of holding anything else. This task persists the snapshot, digests it so drift is a cheap comparison, and classifies columns for sensitivity so a steward confirms rather than discovers.

**Subtasks**

- **CONN-08.1** — Snapshot persistence
  - CONN-08.1.a — Implement `helix/core/app/modules/connect/discovery.py::run_discovery(connection_id)` calling `connector.discover()` through the sandbox, filtered by the connection's `helix_connection_scopes` include/exclude patterns **before** anything is persisted.
  - CONN-08.1.b — Compute `snapshot_digest` as a stable hash over the sorted canonical form of every object and column, so two runs over an unchanged source produce the identical digest and the existing `UNIQUE (org_id, connection_id, snapshot_digest)` collapses them to one row.
  - CONN-08.1.c — Write the full payload to object storage and store only `payload_ref`; never inline it. Set `object_count` and flip `is_current`, maintaining the partial unique index `discovered_schemas_current (org_id, connection_id) WHERE is_current` in one transaction.
  - CONN-08.1.d — Handle the zero-object case explicitly: persist the snapshot with `object_count = 0` and raise the permission warning, because a permission-filtered catalogue returning zero rows is indistinguishable from an empty database and must never render as *"connected successfully"*.
- **CONN-08.2** — Object rows
  - CONN-08.2.a — Write `helix_discovered_objects` with `object_type` from the CHECK vocabulary, `qualified_name`, and `columns jsonb` carrying name, type, nullability, position, primary-key membership, foreign-key target and comment.
  - CONN-08.2.b — Maintain `first_seen_at`, `last_seen_at` and `removed_at` across snapshots, so an object that disappears is marked rather than deleted — the drift detector in `CONN-09` reads exactly these three columns.
  - CONN-08.2.c — Populate `row_count_estimate` **only** when `profile()` has been run under the elevated path, and leave it NULL after a plain `discover()`. A discovery that fills in row counts has bypassed the security boundary.
  - CONN-08.2.d — Record `inferred_from_sample: {n, as_of}` in the object's metadata for any source whose schema is sampled rather than declared. A schema derived from 1,000 of 40 million documents must never render as authoritative.
- **CONN-08.3** — PII classification
  - CONN-08.3.a — Implement `helix/core/app/modules/connect/pii.py` classifying every column at discovery time by name pattern and type: national identifiers (`aadhaar`, `pan`, `ssn`, `nino`, `nric`), `email`, `phone`, `mobile`, `dob`, `birth`, `salary`, `compensation`, `ctc`, `bank`, `account_no`, `iban`, `ifsc`, `card`, `passport`.
  - CONN-08.3.b — Set `helix_discovered_objects.pii_hint = true` on any object with a matching column, and record the matching column names in the object's metadata so the steward sees *why*.
  - CONN-08.3.c — **Surface the classification for steward confirmation rather than applying it silently.** The hint proposes `sensitivity: pii | confidential` on the derived concept; a human confirms. Silent application is how a wrong classification becomes permanent.
  - CONN-08.3.d — Make the pattern list configuration, not code — `helix/core/app/modules/connect/pii_patterns.yaml` — so a customer in a different jurisdiction can extend it without a release, and add a test asserting the file parses and every pattern compiles.
- **CONN-08.4** — The Objects tab
  - CONN-08.4.a — Render the discovered object tree with search over `qualified_name`, using the existing `gin (qualified_name gin_trgm_ops)` index for substring search on large estates.
  - CONN-08.4.b — Show the `pii_hint` badge, the column list, the snapshot timestamp and the digest's first eight characters, so a user can say *"this is the same snapshot I looked at yesterday"* without reading a UUID.
  - CONN-08.4.c — Implement the empty state distinctly from the zero-objects state: *"discovery has not run yet"* and *"discovery ran and found 0 objects — verify metadata grants"* are different facts and must read differently.
  - CONN-08.4.d — Paginate server-side. `helix_discovered_objects` is high-cardinality by design and the table comment already flags hash-partitioning at 10⁶ objects; a client-side render of 200,000 rows is a browser crash.

**Acceptance criteria**
- Running discovery twice against an unchanged source produces one `helix_discovered_schemas` row, not two.
- Exactly one row per connection has `is_current = true` at all times.
- A discovery over a source with zero visible objects persists a snapshot and emits the metadata-grant warning.
- A column named `employee_aadhaar` sets `pii_hint = true` and the reason is visible in the UI.
- `row_count_estimate` is NULL on every row produced by a plain `discover()`.
- A search for a substring of a qualified name over 100,000 objects returns in under 500 ms.

**Smoke tests**
```bash
cd helix && uv run pytest core/tests/connect/test_discovery.py core/tests/connect/test_pii.py -q

uv run python -m helix.core.cli discover --connection $C
uv run python -m helix.core.cli discover --connection $C
psql "$DSN" -tA -c "SELECT count(*) FROM helix_discovered_schemas WHERE connection_id='$C';"
# PASS: 1

psql "$DSN" -tA -c "SELECT count(*) FROM helix_discovered_schemas
                    WHERE connection_id='$C' AND is_current;"
# PASS: 1

psql "$DSN" -tA -c "SELECT count(*) FROM helix_discovered_objects
                    WHERE connection_id='$C' AND row_count_estimate IS NOT NULL;"
# PASS: 0   (discover() must never populate it)
```

**Done when** — a Creator can open a connection, see every table and column it can reach, search them by name, and see which ones the platform thinks contain personal data — with no row counts and no sample values anywhere on the page.

---

### CONN-09 · Schema-drift detection and Schema Drift Review

| | |
|---|---|
| **Owner** | Ather |
| **Sprint** | 2 · D23–D25 · Mon 31 Aug – Wed 2 Sep 2026 |
| **Effort** | 2.5 engineer-days |
| **Depends on** | `CONN-08`; **X16** approval engine |
| **Blocks** | `CONN-11` (drift events are lane-3 inputs) |
| **Screens** | **Schema Drift Review** (D, P1) |
| **Tables** | `helix_schema_drift_events` |

`discover()` diffs against the last snapshot. **Additive changes flow to Pulse as capture events; breaking changes pause dependent syncs and open a Reviewer task instead of silently corrupting the Lake.** Resuming a paused sync is a gated action bound to the schema snapshot digest — so the person resuming is resuming *the thing they looked at*, not whatever the source has become since. This task also moves Reviewer from `○` to `◐` on Connect: they need the drift queue and nothing else.

**Subtasks**

- **CONN-09.1** — The differ
  - CONN-09.1.a — Implement `helix/core/app/modules/connect/drift.py::diff_snapshots(previous_id, current_id)` producing one `helix_schema_drift_events` row per change, with `change_kind` from the CHECK vocabulary — `added`, `removed`, `renamed`, `type_changed`, `constraint_changed` — plus `object_name`, `column_name`, `before jsonb`, `after jsonb`.
  - CONN-09.1.b — Classify `severity` as `additive` or `breaking` by an explicit rule table, not by intuition. **Additive:** a new table, a new nullable column, a widened type (`int → bigint`, `varchar(50) → varchar(200)`), a new index. **Breaking:** a dropped table, a dropped column, a narrowed type, a nullable column becoming `NOT NULL`, a changed primary key, a changed foreign key target. **Everything else is breaking**, because the conservative default is the safe one.
  - CONN-09.1.c — Detect renames rather than reporting a drop plus an add, by matching on position, type and — where the source exposes it — column identity. Report a genuine ambiguity as `removed` + `added` and say so in the payload; a wrong rename inference is worse than an honest pair.
  - CONN-09.1.d — Handle **schema shrinkage** as a first-class alarm: a source that returns fewer columns than last time may have had field-level security applied rather than a real drop. Salesforce's field-level security silently drops columns from `describe` and from query results with no error. Snapshot the shape every sync and alert on shrinkage explicitly.
- **CONN-09.2** — Disposition
  - CONN-09.2.a — Set `disposition = 'flowed_to_pulse'` for `additive` and emit a `ChangeEvent(kind='schema_change', op='alter'|'create')` onto the queue. Additive changes do not stop anything.
  - CONN-09.2.b — Set `disposition = 'paused_syncs'` for `breaking`: set `helix_sync_schedules.paused = true` with `paused_reason = 'schema_drift:<event_id>'` for every schedule bound to the connection, and record `paused_by = NULL` to distinguish a system pause from a human one.
  - CONN-09.2.c — Set `disposition = 'review_task'` and create a `helix_review_queue_items` row with `queue = 'schema_drift'`, `subject_type='schema_drift_event'`, `subject_id=<event id>`, routed by `helix_queue_assignment_rules` to a Reviewer with an SLA.
  - CONN-09.2.d — Emit a ledger entry for every breaking drift, because a paused pipeline that nobody was told about is an outage with a delayed fuse.
- **CONN-09.3** — The gated resume
  - CONN-09.3.a — Implement resume as a gated action: maker = Creator, checker = **Reviewer**, one approval, `bound_to` = the **schema snapshot digest**. Resuming a drift-paused sync must be bound to the snapshot the reviewer inspected.
  - CONN-09.3.b — Invalidate the approval if a newer snapshot lands before the decision, with the message *"the source changed again since this was raised; re-review against snapshot `<digest>`"*. Staleness invalidation is the approval engine's job (`X16`) and this task consumes it rather than reimplementing it.
  - CONN-09.3.c — On approval, clear `paused` and `paused_reason` on every schedule paused by that event id — and only those, so a human pause that happened meanwhile survives.
  - CONN-09.3.d — On rejection, leave the syncs paused and require an explicit disposition: park the drift, or open a Lane-3 proposal to change the model to match the source.
- **CONN-09.4** — The screen
  - CONN-09.4.a — Build `helix/frontend/src/routes/connect/drift/` listing open drift events grouped by connection, severity-first, with the count of paused schedules per event stated as a number.
  - CONN-09.4.b — Build the detail view as a side-by-side `before`/`after` of the affected object, with the changed columns highlighted and the unchanged ones collapsed by default.
  - CONN-09.4.c — Implement the four decision paths as controls: **approve resume**, **reject**, **park** (with a reason, and a re-raise date), and **open a change proposal** (which hands off to Lane 3 and to `ATLAS`).
  - CONN-09.4.d — Implement the empty state (*"no schema drift detected"*, with the timestamp of the last discovery so the emptiness is evidence and not silence), and the access-denied state for a persona without `connection.drift.review`, rendered from `/me/capabilities` and never from a role string.

**Acceptance criteria**
- Adding a nullable column to a fixture source produces one `additive` event, disposition `flowed_to_pulse`, and **no** schedule is paused.
- Dropping a column produces one `breaking` event, every dependent schedule has `paused = true`, and a `schema_drift` review item exists.
- A Creator cannot approve their own resume request; the database refuses it.
- Running discovery again before the resume decision invalidates the pending approval with the staleness message.
- Approving the resume clears exactly the schedules that event paused, and no others.
- A persona without `connection.drift.review` sees the access-denied state, not an empty list.

**Smoke tests**
```bash
psql "$SRC" -c "ALTER TABLE hr.employees ADD COLUMN nickname text;"
cd helix && uv run python -m helix.core.cli discover --connection $C
psql "$DSN" -tA -c "SELECT change_kind, severity, disposition FROM helix_schema_drift_events
                    WHERE connection_id='$C' ORDER BY detected_at DESC LIMIT 1;"
# PASS: added|additive|flowed_to_pulse

psql "$SRC" -c "ALTER TABLE hr.employees DROP COLUMN nickname;"
uv run python -m helix.core.cli discover --connection $C
psql "$DSN" -tA -c "SELECT severity, disposition FROM helix_schema_drift_events
                    WHERE connection_id='$C' ORDER BY detected_at DESC LIMIT 1;
                    SELECT count(*) FROM helix_sync_schedules
                    WHERE connection_id='$C' AND paused;"
# PASS: breaking|paused_syncs   and a non-zero paused count
```

**Done when** — a project manager can drop a column on a test source and watch the affected sync stop by itself, a review task appear in a Reviewer's queue, and the sync refuse to restart until a second person approves it.

---

### CONN-10 · The connector certification suite

| | |
|---|---|
| **Owner** | Ather |
| **Sprint** | 2 · D25–D27 · Wed 2 – Fri 4 Sep 2026 |
| **Effort** | 2.5 engineer-days |
| **Depends on** | `CONN-01` (the frozen SPI), `CONN-03` (a connector to certify against) |
| **Blocks** | every deferred connector task — `CONN-19` … `CONN-30` |
| **Screens** | backend only |
| **Tables** | none |

A connector marketplace, a partner connector or simply connector number nineteen all require one thing first: a suite that says yes or no without a human reading the code. This task builds the conformance harness — the executable definition of what it means to be a Helix connector — and runs it as a required CI check. It is the highest-leverage task in the workstream, because it is what makes the fifty deferred days cheaper when they are eventually funded.

**Subtasks**

- **CONN-10.1** — The harness
  - CONN-10.1.a — Build `helix/connectors/certification/harness.py` exposing `certify(connector_class, fixture) -> CertificationReport`, parameterised over any connector and any fixture source, and runnable as `uv run python -m helix.connectors.certification <key>`.
  - CONN-10.1.b — Define three certification tiers matching `platform_connector_definitions.certification_tier`: `core` (built and maintained by us), `certified` (third-party, passes the full suite), `community` (passes the structural suite only, runs sandboxed with no on-prem privilege). The tier a connector claims is asserted, and the suite it must pass follows from it.
  - CONN-10.1.c — Emit the report as JSON and as a Markdown summary, and attach it to the manifest sync so `platform_connector_definitions` records the tier from evidence.
- **CONN-10.2** — The structural suite — every connector, every tier
  - CONN-10.2.a — Manifest validates against `manifest.schema.json`; `capabilities` declares all seven booleans and `max_capture_tier`; semver parses; `key` is unique.
  - CONN-10.2.b — All eight SPI members are implemented; none returns `NotImplementedError`; a capability declared `false` raises `NotSupported` rather than returning empty (silently returning empty is how a missing change feed becomes a fake live badge).
  - CONN-10.2.c — `DiscoveryResult` from the fixture contains no row count and no sample value — asserted structurally, by walking the returned model, not by grepping.
  - CONN-10.2.d — Every error raised is a subclass of `ConnectorError`; a bare `Exception` fails certification.
  - CONN-10.2.e — No credential-shaped string appears in any log record, any exception message, or any serialised job payload produced during the run — asserted by planting a canary secret in the fixture and grepping the captured output.
- **CONN-10.3** — The behavioural suite — `core` and `certified`
  - CONN-10.3.a — **Idempotent discovery:** two consecutive `discover()` calls over an unchanged fixture produce the identical `snapshot_digest`.
  - CONN-10.3.b — **Honest empty:** against a fixture with permissions removed, `discover()` returns `object_count == 0` **with the metadata-grant warning**, and does not raise.
  - CONN-10.3.c — **Cursor monotonicity:** three `read()` calls over an appending fixture return strictly advancing cursors and no overlapping rows beyond the declared overlap window.
  - CONN-10.3.d — **Crash consistency:** the harness aborts the transaction between `read()` and the watermark write, and asserts the next read returns the same batch — at-least-once, never at-most-once.
  - CONN-10.3.e — **Deletes honesty:** if `deletes_detectable == true`, deleting a fixture row must produce a `ChangeEvent(op='delete')`; if `false`, the connector must not emit one and the freshness badge must say so.
  - CONN-10.3.f — **Politeness respected:** a `ReadSpec` with `max_rows=10` returns at most 10; a `statement_timeout_ms` of 1 causes `Unreachable` or a timeout error, not an unbounded hang.
  - CONN-10.3.g — **Rate-limit behaviour:** a fixture returning HTTP 429 with `Retry-After: 2` causes exactly one wait of ≥2 seconds and no attempt increment; a fixture returning HTTP 200 **with** `Retry-After` also causes the wait.
  - CONN-10.3.h — **Read-only enforcement:** the harness supplies a connection whose `permitted_operations` is `{select,insert}` and asserts every method raises `PermissionDenied` before a socket opens.
- **CONN-10.4** — Fixtures and CI
  - CONN-10.4.a — Build `helix/connectors/certification/fixtures/postgres.py` bringing up a disposable PostgreSQL with a 12-table schema, a restricted role, and helpers to add a column, drop a column, delete a row and revoke a grant — so every behavioural assertion has a real source behind it.
  - CONN-10.4.b — Provide a `FakeSource` contract for connectors with no local fixture (SaaS), specifying the recorded-cassette format so a deferred connector can be certified without a live tenant.
  - CONN-10.4.c — Add `.github/workflows/connector-certification.yml`, path-filtered to `helix/connectors/**`, running the full suite for every connector in the tree and failing the build on any regression. Make it a **required** check.
  - CONN-10.4.d — Write `helix/connectors/certification/README.md` stating in one page what a connector must do to pass, so an author reads a page rather than a test file.

**Acceptance criteria**
- `certify()` run against the PostgreSQL connector returns tier `core` with zero failures.
- A deliberately broken connector — one that returns empty from `capture()` instead of raising `NotSupported` — fails with a named assertion.
- A connector that logs its DSN fails the canary-secret assertion.
- The crash-consistency case genuinely aborts a transaction; a mocked exception does not satisfy it.
- The workflow is a required check and blocks a merge on failure.
- `README.md` lists every assertion by name.

**Smoke tests**
```bash
cd helix && uv run python -m helix.connectors.certification postgresql --tier core
# PASS: 31 assertions, 0 failures, tier=core

uv run python -m helix.connectors.certification --all --format json | jq '.[] | {key, tier, failures}'
# PASS: [] failures for every connector in the tree

# prove the suite has teeth
git stash && sed -i 's/raise NotSupported/return CaptureBatch(events=[])/' \
  connectors/impl/postgresql/connector.py
uv run python -m helix.connectors.certification postgresql; echo "exit=$?"
# PASS: exit=1 with assertion "capability declared false must raise NotSupported"
git checkout connectors/impl/postgresql/connector.py && git stash pop
```

**Done when** — an engineer can add a new connector directory, run one command, and be told in under two minutes whether it is shippable and exactly which assertion it fails.

---

### CONN-11 · The three lanes — planner, classifier, field restriction

| | |
|---|---|
| **Owner** | Basu |
| **Sprint** | 3 · D28–D29 · Mon 7 – Tue 8 Sep 2026 |
| **Effort** | 2.0 engineer-days |
| **Depends on** | `CONN-06`, `CONN-09`; **X23** `helix_metadata_sidecars` (D27); **X24** `helix_proposals` / `helix_review_queue_items` (D27) |
| **Blocks** | `CONN-12`, `CONN-17` |
| **Screens** | contributes items to **Meaning-Change Review Queue** (H, P1); the surface itself is `ATLAS` |
| **Tables** | `helix_derivation_jobs`, `helix_derivation_job_events`; writes `helix_metadata_sidecars` (lane 2), `helix_proposals` + `helix_proposal_items` + `helix_review_queue_items` (lane 3) |

**This is the task the workstream exists for.** Data flows; meaning waits for a human — the whole philosophy in one morning, and in one module. The three lanes are specified in §1 above; this task builds them, and builds the mechanism that makes lane 2 *incapable* of touching a definition rather than merely forbidden from it.

**Subtasks**

- **CONN-11.1** — The derivation planner
  - CONN-11.1.a — Implement `helix/workers/app/pulse/planner.py::plan(lake_id, window)` reading unprocessed `helix_change_events` for a lake, mapping each to affected concepts via the lake's dependency graph — the table concept, its join concepts, metrics referencing it, documents linked to it — and emitting one `helix_derivation_jobs` row per `(lake_id, lane)` per debounce window.
  - CONN-11.1.b — Debounce by collapsing events on `(entity, op)` within `debounce_until`, so 10,000 row-changes in one table become one refresh. Record the collapse ratio on the job so the console can show *"4,132 events → 1 job"*.
  - CONN-11.1.c — Write `helix_derivation_job_events` linking the job to every change event it collapsed, so a lake commit message can cite its cursor — `source-change: hr_bonus +2 cols @cursor 8412` — and so a reviewer can walk from a proposal back to the raw event.
  - CONN-11.1.d — **Fix the pack defect before writing any of this:** `03_connect_and_pulse.sql:462` declares `CREATE INDEX ON derivation_jobs (org_id, lake_id, stage, state)` and `derivation_jobs` has no `stage` column. `FND-07.1.c` applies the Doc 06 ruling; this task asserts the index exists in its corrected form and fails if it does not, because a silently-absent index on the planner's hot path is a slow discovery in production.
- **CONN-11.2** — The classifier
  - CONN-11.2.a — Implement `helix/workers/app/pulse/lanes.py::classify(event) -> Lane` as an **ordered rule list with a terminal default**, in `helix/workers/app/pulse/lane_rules.yaml`, so the classification is readable by a non-engineer and reviewable in a pull request.
  - CONN-11.2.b — Lane 1 rules: `kind='row_change'` with `op ∈ {insert,update,delete}` on an entity with no schema change → **lane 1**. Nothing is persisted as meaning. The watermark, the run counters and the freshness measurement move, and nothing else.
  - CONN-11.2.c — Lane 2 rules: refreshed statistics, column value hints, distinct-value profiles and watermarks derived from a lane-1 batch → **lane 2**. These write the sidecar and nothing else.
  - CONN-11.2.d — Lane 3 rules: `kind='schema_change'`; any `helix_schema_drift_events` row of severity `breaking`; a document semantic diff; a distribution shift beyond threshold; a type change; a new entity → **lane 3**.
  - CONN-11.2.e — The terminal clause is `default → lane 3`, and `test_classifier_defaults_to_lane_3` constructs an event matching no rule and asserts lane 3. **Classification is conservative: anything ambiguous drops to the review lane**, and the test is what makes that sentence true rather than aspirational.
- **CONN-11.3** — The field restriction
  - CONN-11.3.a — Create the role and the grants exactly as in §1.1: `helix_lane2_writer`, `NOLOGIN NOBYPASSRLS`, holding `SELECT` on `helix_metadata_sidecars` plus `UPDATE`/`INSERT` on **only** `stats`, `column_value_hints`, `distinct_profiles` and `watermarks`, and holding no privilege on any other table. Ship it in a Helix migration with a working `downgrade()`.
  - CONN-11.3.b — Implement `helix/workers/app/pulse/lane2.py` opening its unit of work with `SET ROLE helix_lane2_writer` as the first statement and asserting `current_user` afterwards, so a misconfigured pool cannot silently run lane 2 as `helix_app_rw`.
  - CONN-11.3.c — Write `helix/core/tests/pulse/test_lane2_cannot_touch_meaning.py` enumerating every column of `helix_concepts`, `helix_edges` and `helix_business_rules` from `information_schema.columns` **at runtime**, attempting an `UPDATE` of each under `SET ROLE helix_lane2_writer`, and asserting SQLSTATE `42501` every time. Assert the SQLSTATE, never a message.
  - CONN-11.3.d — Add the negative-negative case: `UPDATE helix_metadata_sidecars SET snapshot_id = 'x'` — a column outside the permitted four — must also raise `42501`, which is what stops lane 2 forging a sidecar identity.
  - CONN-11.3.e — Add the positive case: an `UPDATE` of all four permitted columns succeeds, so the test proves a restriction rather than a broken role.
  - CONN-11.3.f — Ledger every lane-2 application. Lane 2 needs no approval and therefore needs a louder record; the ledger entry carries the sidecar `snapshot_id`, because a Prod answer is a function of the pinned version **plus** the current sidecar and dossier reproduction is version-plus-sidecar-snapshot.
- **CONN-11.4** — Lane 3 hand-off
  - CONN-11.4.a — For each lane-3 job, create one `helix_proposals` row with `kind='pulse_merge'`, `stage_target='lake'`, `via_autopilot=false`, and a `semantic_diff` describing what changed in the source.
  - CONN-11.4.b — Create `helix_proposal_items` per affected concept with `op` from the CHECK vocabulary and `before`/`after` payloads, so a reviewer accepts or rejects per item rather than per batch.
  - CONN-11.4.c — Create one `helix_review_queue_items` row with `queue='pulse_merge'`, routed and SLA'd by `helix_queue_assignment_rules`, so the item lands in a named steward's Meaning-Change Review Queue rather than in a general inbox.
  - CONN-11.4.d — Assert by test that **no lane-3 event ever reaches a live Prod version directly**. The path from a lane-3 change to a consumer runs only through `Promote()`, and the test constructs a lane-3 job and asserts that `helix_instance_versions` is unchanged.
  - CONN-11.4.e — Implement bulk safety: a schema change touching 40 concepts becomes **one** proposal with 40 items, not 40 proposals. Mass drops become one review batch with per-item accept/reject.

**Acceptance criteria**
- 4,000 row-changes to one table inside one debounce window produce exactly one `helix_derivation_jobs` row with `lane = 1`, and **zero** writes to `helix_concepts`.
- A lane-2 job updates the sidecar's four payload columns and no other row in the database changes.
- Every column of `helix_concepts`, `helix_edges` and `helix_business_rules` raises SQLSTATE `42501` under `helix_lane2_writer` — enumerated at runtime, so a column added later is covered.
- An event matching no classification rule is classified lane 3.
- A schema change produces one proposal, one review queue item and zero changes to any `helix_instance_versions` row.
- The corrected `derivation_jobs` index exists; the migration's `downgrade()` runs clean in CI.

**Smoke tests**
```bash
cd helix && uv run pytest core/tests/pulse/test_lane2_cannot_touch_meaning.py -q -v
# PASS: expect one parameterised case per column of the three meaning tables,
#       every one asserting SQLSTATE 42501, plus the positive sidecar case

psql "$DSN" -c "SET ROLE helix_lane2_writer;
                UPDATE helix_concepts SET title='hijacked' WHERE true;"
# PASS: ERROR: permission denied for table helix_concepts   (SQLSTATE 42501)

psql "$DSN" -c "SET ROLE helix_lane2_writer;
                UPDATE helix_metadata_sidecars SET snapshot_id='forged' WHERE true;"
# PASS: ERROR: permission denied for column snapshot_id     (SQLSTATE 42501)

psql "$DSN" -c "SET ROLE helix_lane2_writer;
                UPDATE helix_metadata_sidecars SET stats='{}'::jsonb WHERE true;"
# PASS: UPDATE n

uv run pytest core/tests/pulse/test_classifier.py::test_classifier_defaults_to_lane_3 -q
# PASS
```

**Done when** — a reviewer can be shown, in the database and not in a slide, that the automatic lane physically cannot change what a word means.

---

### CONN-12 · Freshness SLOs, reconciliation sweep, Pulse Freshness Board

| | |
|---|---|
| **Owner** | Basu |
| **Sprint** | 3 · D30 · Wed 9 Sep 2026 |
| **Effort** | 1.0 engineer-day |
| **Depends on** | `CONN-06`, `CONN-07`, `CONN-11` |
| **Blocks** | `CONN-33` |
| **Screens** | **Pulse Freshness Board** (H, P1) · **Capture Tier Configuration** (H, P1, partial) |
| **Tables** | `helix_freshness_slos`, `helix_reconciliation_sweeps` |

Freshness honesty is a feature. Each connection displays its tier and a freshness SLO — *"live · <1 min"*, *"polled · 15 min"*, *"daily snapshot"* — and Analytics reports the **actually achieved** freshness per lake, not the declared one. No fake live badges: auditors and buyers reward this, and a customer who catches one fake badge stops believing every other number on the page. The reconciliation sweep is what makes the SLO honest, because CDC pipelines drift and a freshness claim with no verification behind it is marketing.

**Subtasks**

- **CONN-12.1** — Declared versus measured
  - CONN-12.1.a — Populate `helix_freshness_slos` per `(connection_id, lake_id)` with `tier` (1–6), `declared_slo interval`, and `commercial_tier ∈ {live, near_real_time, batch}`.
  - CONN-12.1.b — Derive `tier` from the connector manifest's `capabilities.max_capture_tier` intersected with what the connection's owner actually permitted, and **refuse to let a UI set a tier the manifest does not support**. Every connection sits, visibly, on the highest rung its source and its owner allow — and no higher.
  - CONN-12.1.c — Measure continuously: `measured_p50` and `measured_p95` computed over `ingested_at - observed_at` across the trailing 24 hours of `helix_change_events`, written by an hourly job with `last_measured_at`.
  - CONN-12.1.d — Count breaches into `breach_count_24h` and expose a breach as a health event consumed by `CONN-07`'s board, so a missed SLO appears on the operations surface and not only on a report.
- **CONN-12.2** — The reconciliation sweep
  - CONN-12.2.a — Implement `helix/workers/app/pulse/reconcile.py` running a T5-style comparison — schema hash plus per-entity content hash — against the source and recording `objects_compared`, `mismatches` and `repaired` in `helix_reconciliation_sweeps`.
  - CONN-12.2.b — Cadence by tier per the design decision: **daily for T1–T3, weekly for T4–T5.** Store the cadence on the row so a changed policy is legible in history.
  - CONN-12.2.c — Route a mismatch that is a data difference to repair (re-read the entity); route a mismatch that implies disagreement between two authoritative systems to `helix_drift_dq_items` with `kind='authoritative_disagreement'`, `system_a`/`value_a`/`system_b`/`value_b` populated. **When Pulse catches two `authoritative_for` systems disagreeing it becomes a queue item, never a silent coin flip.**
  - CONN-12.2.d — Write `report_ref` to object storage rather than inlining the comparison, and surface the mismatch count with a link.
- **CONN-12.3** — The board
  - CONN-12.3.a — Build `helix/frontend/src/routes/pulse/freshness/` with one row per `(connection, lake)` showing tier, declared SLO, measured p50, measured p95, 24-hour breach count and the last sweep result.
  - CONN-12.3.b — Render the badge from the **measured** value with the declared value beside it, so a connection declaring *live* and achieving 40 minutes reads *"declared live · measured 40 min · 12 breaches"* and cannot be mistaken for healthy.
  - CONN-12.3.c — Render `deletes_detectable == false` explicitly on the badge as *"deletes not detected"*, because a lake that silently keeps deleted rows is the failure this flag exists to prevent.
  - CONN-12.3.d — Implement the not-yet-measured state (*"no measurement window yet — first measurement at HH:MM"*) distinctly from the zero-breach state; an unmeasured SLO and a met SLO must never look alike.

**Acceptance criteria**
- A connection whose manifest declares `max_capture_tier: 4` cannot be assigned tier 1 through any path, API or UI.
- A connection declaring `live` and measuring p95 of 40 minutes displays both numbers and a non-zero breach count.
- The sweep runs daily for a T2 connection and weekly for a T4 connection, evidenced by `helix_reconciliation_sweeps.cadence` and `ran_at`.
- A deliberate divergence introduced into a fixture produces a `helix_drift_dq_items` row with both systems and both values populated.
- A connection with `deletes_detectable = false` shows the deletes caveat on the board.

**Smoke tests**
```bash
cd helix && uv run pytest workers/tests/pulse/test_freshness.py workers/tests/pulse/test_reconcile.py -q

uv run python -m helix.workers.cli reconcile --connection $C --once
psql "$DSN" -tA -c "SELECT cadence, objects_compared, mismatches FROM helix_reconciliation_sweeps
                    WHERE connection_id='$C' ORDER BY ran_at DESC LIMIT 1;"

curl -sX PATCH localhost/api/helix/v1/freshness-slos/$F -d '{"tier":1}' -H "$AUTH" | jq -r .error.code
# PASS: tier_exceeds_connector_capability
```

**Done when** — a customer can look at one board and see, for every source, what freshness we promised and what we actually delivered, with the two numbers side by side.

---

### CONN-13 · Dead-letter queue and Replay Console

| | |
|---|---|
| **Owner** | Basu |
| **Sprint** | 3 · D31 · Thu 10 Sep 2026 |
| **Effort** | 1.0 engineer-day |
| **Depends on** | `CONN-06` |
| **Blocks** | `CONN-16`, `CONN-17` |
| **Screens** | **Dead-Letter Queue & Replay Console** (H, P1) |
| **Tables** | `helix_change_events` (states `dead_lettered`, `replayed`, `discarded`) |

Nothing is silently lost. The design deliberately folds the dead-letter queue into `helix_change_events` rather than creating a third queue table — `dead_lettered` was already a state there and `helix_jobs` carries its own `dead` state, so a separate table would have been pure duplication. This task makes failed events inspectable and replayable, which is the difference between a pipeline you can operate and one you can only restart.

**Subtasks**

- **CONN-13.1** — Dead-lettering
  - CONN-13.1.a — On terminal failure, set `state='dead_lettered'`, increment `attempts`, and populate `error jsonb` with `{class, message, retryable, source_status, correlation_id, span_id}` — structured, never a formatted string, because a console filters on fields and not on prose.
  - CONN-13.1.b — Set `first_failed_at` on the first failure and `last_failed_at` on every one, so the age of a stuck event is a subtraction rather than a guess.
  - CONN-13.1.c — Use the existing partial index `change_events (org_id, state, last_failed_at) WHERE state = 'dead_lettered'` as the console's only access path, and assert by `EXPLAIN` in a test that the console query uses it — a sequential scan over a partitioned 30-day table is a page that never loads.
  - CONN-13.1.d — Dead-letter on quota breach as well as on error, per the defined backpressure-then-dead-letter behaviour, and distinguish the two with `error.class`.
- **CONN-13.2** — Replay
  - CONN-13.2.a — Implement `replay(event_ids[])` re-enqueueing the events **in `captured_at` order within each `partition_key`**, setting `state='replayed'`, `replayed_at` and `replayed_by`. Out-of-order replay corrupts a change feed more thoroughly than dropping it.
  - CONN-13.2.b — Implement `discard(event_ids[], reason)` setting `state='discarded'` with the reason in `error`, ledgered. Discarding is a decision and must leave a record with a name on it.
  - CONN-13.2.c — Implement replay-by-filter — by connection, by entity, by error class, by time range — with a mandatory count preview before execution, because replaying 400,000 events by accident is an outage.
  - CONN-13.2.d — Make replay idempotent: a replayed event retains its `idempotency_key`, so a duplicate collapses on the existing unique constraint rather than double-applying.
- **CONN-13.3** — The console
  - CONN-13.3.a — Build `helix/frontend/src/routes/pulse/dlq/` grouped by `error.class` with counts, oldest-first, and a per-group replay control.
  - CONN-13.3.b — Show the full event envelope for a selected event with `payload_ref` as a link, never as inlined content, and with the redaction filter applied to the error message.
  - CONN-13.3.c — Require typed confirmation for any replay or discard over 1,000 events, and show the affected connection and lake names, not their ids.
  - CONN-13.3.d — Implement the empty state as evidence: *"no dead-lettered events in the last 30 days"* with the retention window stated, so an empty queue does not read as a broken page.

**Acceptance criteria**
- A poisoned event reaches `dead_lettered` after exactly `max_attempts` and no more.
- The console's list query uses the partial index, proved by `EXPLAIN` in a test.
- Replaying three events of one `partition_key` re-enqueues them in `captured_at` order.
- Replaying an event twice produces one processed outcome, not two.
- A discard writes a ledger entry naming the actor and the reason.
- A replay-by-filter shows the count before it runs.

**Smoke tests**
```bash
cd helix && uv run pytest workers/tests/pulse/test_dlq.py -q

uv run python -m helix.workers.cli dlq list --org ORG1 --format json | jq '.[0].error.class'
uv run python -m helix.workers.cli dlq replay --org ORG1 --error-class TransientSourceError --dry-run
# PASS: prints "would replay N events across M partition keys" and changes nothing

psql "$DSN" -tA -c "EXPLAIN (FORMAT JSON) SELECT * FROM helix_change_events
                    WHERE org_id='ORG1' AND state='dead_lettered' ORDER BY last_failed_at;" \
  | grep -q "Index Scan" && echo "PASS: index used" || echo "FAIL: sequential scan"
```

**Done when** — an operator can open one page, see every event the platform failed to process grouped by cause, and put a chosen group back through the pipeline in the right order with one confirmed action.

---

### CONN-14 · Sync Policy & Schedule Editor, Pause/Resume & Incident Brake

| | |
|---|---|
| **Owner** | Ather |
| **Sprint** | 3 · D28–D29 · Mon 7 – Tue 8 Sep 2026 |
| **Effort** | 1.5 engineer-days |
| **Depends on** | `CONN-05`, `CONN-07` |
| **Blocks** | nothing |
| **Screens** | **Sync Policy & Schedule Editor** (H, P1) · **Pause / Resume & Incident Brake** (H, P1) |
| **Tables** | `helix_sync_schedules` |

Per-connection sync policies — continuous, cron-windowed, or manual-only for fragile sources — and the stop button. **Pausing is a safety action: never put an approval queue between an operator and a stop button, but never let it happen quietly either.** The asymmetry is deliberate and this task is where it becomes visible in the product: enabling is heavily gated, disabling is ungated and loudly ledgered with an automatic post-hoc review.

**Subtasks**

- **CONN-14.1** — The schedule editor
  - CONN-14.1.a — Build `helix/frontend/src/routes/pulse/schedules/` editing `mode`, `cron_expr`, `window_start`, `window_end`, `timezone` and `concurrency_cap` per `(connection, lake)`.
  - CONN-14.1.b — Preview the next five run times from the current settings, rendered in both the connection's timezone and the viewer's, because a window expressed in the wrong timezone is the commonest scheduling bug and it is invisible until 3 a.m.
  - CONN-14.1.c — Offer `manual` explicitly as *"manual only — for fragile sources"*, and require a reason recorded on the row when it is chosen, so a source that is never synced is never a mystery.
  - CONN-14.1.d — Restate on save that politeness settings are inside the connection's config hash: widening a read window invalidates the connection's approval and re-gates it. Show the consequence before the save, not after.
  - CONN-14.1.e — Implement the auto-sync versus reviewed-sync choice per lake, and state the invariant in the UI copy: **capture is always on — it is cheap and non-invasive — and only *application* is automatic or gated.** Users routinely believe pausing review pauses capture; the copy must prevent that.
- **CONN-14.2** — Pause and resume
  - CONN-14.2.a — Implement pause/resume at three scopes: per connection, per lake, and org-wide. Per-connection and per-lake are Creator or Workspace Admin and **ungated**.
  - CONN-14.2.b — Implement the org-wide **incident brake**, restricted to Super Admin — or Domain Admin within their domain — still ungated, but loudly ledgered with an automatic post-hoc review opened within 48 hours. It follows the same posture as the connector-runtime kill switch.
  - CONN-14.2.c — Guarantee that the queue absorbs the backlog and replays in order on resume. Pausing sets `helix_sync_schedules.paused` and stops *scheduling*; it does not discard queued events, and a test asserts the event count is unchanged across a pause/resume cycle.
  - CONN-14.2.d — Distinguish a system pause (`paused_by IS NULL`, `paused_reason LIKE 'schema_drift:%'`) from a human pause in both the data and the UI, and never let a human resume clear a drift pause — that path is `CONN-09.3` and it is gated.
- **CONN-14.3** — The brake screen
  - CONN-14.3.a — Build the brake as its own route with a deliberate confirmation: the number of connections, lakes and in-flight runs affected, and the organisation name typed to confirm.
  - CONN-14.3.b — Show the ledger entry that will be written, before it is written, so the operator knows the action is recorded and by whom.
  - CONN-14.3.c — Render the currently-braked state persistently across the product — a banner on the Pulse tab and the Health Board — because the worst outcome of a brake is forgetting it is on.
  - CONN-14.3.d — Implement the access-denied state from `/me/capabilities`, never from a role string, and show *which* scope the subject would need rather than a bare refusal.

**Acceptance criteria**
- Pausing and resuming a connection leaves `helix_change_events` row count unchanged and processing resumes in `captured_at` order.
- A Workspace Admin can pause their own connection with no approval step anywhere in the flow.
- A Creator cannot trigger the org-wide brake; the access-denied state names the required scope.
- A human resume cannot clear a `schema_drift:` pause.
- Triggering the brake writes one ledger entry and opens one post-hoc review item.
- The braked state is visible on at least two other screens while it is active.

**Smoke tests**
```bash
cd helix && uv run pytest core/tests/pulse/test_pause_resume.py -q

BEFORE=$(psql -tA "$DSN" -c "SELECT count(*) FROM helix_change_events WHERE org_id='ORG1';")
uv run python -m helix.core.cli pulse pause --connection $C
uv run python -m helix.core.cli pulse resume --connection $C
AFTER=$(psql -tA "$DSN" -c "SELECT count(*) FROM helix_change_events WHERE org_id='ORG1';")
[ "$BEFORE" = "$AFTER" ] && echo "PASS: no events lost across pause/resume"

psql "$DSN" -tA -c "SELECT count(*) FROM helix_ledger_entries
                    WHERE action='pulse.incident_brake' AND org_id='ORG1';"
```

**Done when** — an operator can stop every source in the organisation with two clicks and a typed confirmation, and a Risk Officer can find that act in the ledger without being told where to look.

---

### CONN-15 · Pulse T2 — trigger-based capture tier

| | |
|---|---|
| **Owner** | Ather |
| **Sprint** | 3 · D29–D30 · Tue 8 – Wed 9 Sep 2026 |
| **Effort** | 1.0 engineer-day |
| **Depends on** | `CONN-06`, `CONN-03` |
| **Blocks** | nothing |
| **Screens** | contributes to **Capture Tier Configuration** (H, P1) |
| **Tables** | `helix_trigger_installations` |

Today's demo mechanism, hardened. Trigger-based capture requires DDL rights on the customer's database, which makes it invasive — so the install and uninstall scripts are DBA-reviewable artefacts, the log table is batched and TTL-cleaned, and the whole tier is honestly labelled as the rung below log-based CDC. It exists because logs are inaccessible at many customers and triggers are acceptable at some of them, and it is the tier the existing MVP already proves works.

**Subtasks**

- **CONN-15.1** — Scripts as artefacts
  - CONN-15.1.a — Write `helix/connectors/impl/postgresql/triggers/install.sql.j2` creating a `_helix_cdc_log` table and one `AFTER INSERT OR UPDATE OR DELETE` row trigger per selected object, writing `(op, entity, pk, changed_at, txid)` — **never the row values**, because a log table full of salaries is a second copy of the data with none of the controls.
  - CONN-15.1.b — Write the matching `uninstall.sql.j2` that removes every trigger and drops the log table, and store both at `helix_trigger_installations.install_script_ref` / `uninstall_script_ref` in object storage. A DBA must be able to read exactly what will run and exactly how to undo it, before either happens.
  - CONN-15.1.c — Set `ttl_days` and implement the cleanup: a scheduled `DELETE FROM _helix_cdc_log WHERE changed_at < now() - interval` in bounded batches with a statement timeout, so the log never becomes the customer's largest table.
  - CONN-15.1.d — Record `installed_by` and `installed_at`, and require the connection's approval to be current before any DDL is issued. Installing a trigger on a customer's production database is the most invasive thing this platform does.
- **CONN-15.2** — The reader
  - CONN-15.2.a — Implement `helix/workers/app/pulse/tier2.py` polling `_helix_cdc_log` above the watermark, batching, translating to `ChangeEvent(tier=2)`, and advancing the watermark in the same transaction as the event write.
  - CONN-15.2.b — Order strictly by `(changed_at, txid, id)` so concurrent transactions committing out of clock order do not reorder the feed.
  - CONN-15.2.c — Set `deletes_detectable = true` for this tier, because a trigger sees a delete — this is T2's principal advantage over T4 and the freshness badge must say so.
  - CONN-15.2.d — Detect the log table having been dropped or truncated underneath us and raise a `SchemaUnavailable` that dead-letters rather than silently resuming from a reset watermark, which would skip every change in between.
- **CONN-15.3** — Safety
  - CONN-15.3.a — Refuse to install triggers when `platform_connections.permitted_operations` is `{select}` — which it always is — unless a separate, explicitly approved DDL credential is bound. **The read-only guarantee is not waived by the capture tier**, and this refusal is the mechanism.
  - CONN-15.3.b — Measure and record the write-overhead the triggers add, from a before-and-after timing of a representative write on the fixture, and display it on the Capture Tier Configuration screen. The customer is entitled to the number before they consent.
  - CONN-15.3.c — Implement uninstall as a first-class action reachable from the connection detail page, and assert by test that after uninstall no `_helix_*` object remains in the source.

**Acceptance criteria**
- The generated install script contains no column other than op, entity, primary key, timestamp and transaction id.
- Installing on a fixture creates one trigger per selected table and one log table; uninstalling removes all of them.
- A delete on the fixture produces a `ChangeEvent(op='delete', tier=2)`.
- The TTL cleanup removes rows older than `ttl_days` and leaves newer ones.
- Attempting installation on a `{select}`-only connection is refused with a named error.
- Truncating the log table under a running reader dead-letters rather than silently advancing.

**Smoke tests**
```bash
cd helix && uv run python -m helix.connectors.impl.postgresql.cli triggers-script --tables hr.employees
# PASS: prints CREATE TABLE _helix_cdc_log ... and one CREATE TRIGGER; no row values

uv run pytest workers/tests/pulse/test_tier2.py -q
psql "$SRC" -c "DELETE FROM hr.employees WHERE id=1;"
uv run python -m helix.workers.cli capture --connection $C --tier 2 --once
psql "$DSN" -tA -c "SELECT op, tier FROM helix_change_events
                    WHERE connection_id='$C' ORDER BY captured_at DESC LIMIT 1;"
# PASS: delete|2
```

**Done when** — a DBA can read two SQL files, agree to them, and see deletes appear in the change stream that polling could never have found.

---

### CONN-16 · Backfill, replay windows, error-queue tuning

| | |
|---|---|
| **Owner** | Ather |
| **Sprint** | 3 · D30–D31 · Wed 9 – Thu 10 Sep 2026 |
| **Effort** | 1.5 engineer-days |
| **Depends on** | `CONN-13`, `CONN-06` |
| **Blocks** | nothing |
| **Screens** | contributes to **Dead-Letter Queue & Replay Console** (H, P1) |
| **Tables** | `helix_sync_runs`, `helix_capture_watermarks`, `helix_change_events` |

A change feed that cannot be rewound is a change feed you cannot trust. This task builds the backfill — a bounded, resumable, politeness-respecting initial load — and tunes the error queue so that transient failures self-heal and permanent ones surface fast. It is hardening, and it is the difference between a pipeline that survives its first customer incident and one that does not.

**Subtasks**

- **CONN-16.1** — Backfill
  - CONN-16.1.a — Implement `helix/workers/app/pulse/backfill.py::backfill(connection_id, entities, from_cursor=None)` running as its own `helix_sync_runs` row with `kind='capture'`, `trigger='manual'`, so a backfill is distinguishable from a scheduled sync in every report.
  - CONN-16.1.b — Chunk by the connector's declared page size and checkpoint after every chunk, so a backfill interrupted at 80 per cent resumes at 80 per cent. A backfill that must restart from zero will never complete on a large estate.
  - CONN-16.1.c — Respect politeness throughout: read windows, concurrency caps, byte budgets. A backfill is precisely when a platform is most likely to hurt a customer's production system, and it is precisely when the controls must not be bypassed "just this once".
  - CONN-16.1.d — Emit backfill events with `tier` set to the connection's tier and a `backfill: true` marker in the envelope's `version` field, so the planner can debounce them into one derivation job rather than 200,000.
  - CONN-16.1.e — Handle the cursor hand-off: on completion, set the watermark to the maximum cursor observed, and **overlap** the first incremental run by the connection's overlap window so nothing falls between the backfill's end and the increment's start.
- **CONN-16.2** — Replay windows
  - CONN-16.2.a — Record and enforce each source's real replay ceiling on the connection, because they are all different and all finite: Salesforce `getUpdated` 30 days and `getDeleted` **15 days, not 30**, with delete-log entries purging after 2 hours under high volume; Salesforce CDC replay retention 72 hours; Dataverse delta tokens 7 days; BigQuery `CHANGES()` 7 days; Databricks CDF bounded by `delta.logRetentionDuration` 30 days and destroyed by `VACUUM`; Zendesk soft-delete stubs 90 days.
  - CONN-16.2.b — Alarm when a connection has been offline for longer than its replay ceiling, with the message *"this connection has been paused longer than the source retains changes; a full reconciliation is required before resuming"* — because resuming normally at that point silently misses every change in the gap.
  - CONN-16.2.c — Implement `reconcile_full(connection_id)` as the documented remedy: a full identifier reconciliation that finds what the feed missed. For objects that are neither replayable nor CDC-enabled, periodic full-ID reconciliation is the only correct answer and it must exist as a command, not as advice.
  - CONN-16.2.d — Surface the replay ceiling on the connection detail page as a plain sentence, so an operator planning a maintenance window knows how long they may safely stop.
- **CONN-16.3** — Error-queue tuning
  - CONN-16.3.a — Reclassify errors observed in practice into retryable and terminal, and move the classification into `helix/workers/app/pulse/error_policy.yaml` so tuning is a configuration change rather than a release.
  - CONN-16.3.b — Add a circuit breaker per connection: after N consecutive terminal failures the connection stops being scheduled and raises a health event, rather than burning the retry budget of every other connection on the same worker pool.
  - CONN-16.3.c — Add dead-letter age alarms at 1 hour, 6 hours and 24 hours, so a queue nobody is watching announces itself.
  - CONN-16.3.d — Add a metrics surface — events captured, events dead-lettered, dedupe rate, p50/p95 end-to-end latency, per org and per connection — as OTel counters, content-free, so operations has numbers before it has complaints.

**Acceptance criteria**
- A backfill interrupted at 50 per cent and restarted resumes from the checkpoint and produces no duplicate events.
- A backfill respects a read window; no read is issued outside it.
- A connection paused beyond its replay ceiling raises the reconciliation alarm on resume and refuses a plain incremental start.
- After N consecutive terminal failures the connection is no longer scheduled and a health event exists.
- Changing an error's classification in `error_policy.yaml` takes effect without a code change.
- Dead-letter age alarms fire at all three thresholds in a fixture test.

**Smoke tests**
```bash
cd helix && uv run pytest workers/tests/pulse/test_backfill.py workers/tests/pulse/test_error_policy.py -q

uv run python -m helix.workers.cli backfill --connection $C --entities hr.employees &
sleep 5 && kill %1
uv run python -m helix.workers.cli backfill --connection $C --entities hr.employees
psql "$DSN" -tA -c "SELECT count(*) - count(DISTINCT idempotency_key) FROM helix_change_events
                    WHERE connection_id='$C';"
# PASS: 0   (no duplicates across the interrupted and resumed runs)

uv run python -m helix.workers.cli replay-ceiling --connection $C
# PASS: prints the source's ceiling and the current offline duration
```

**Done when** — a connection can be stopped for a day, restarted, and either catch up correctly or refuse to start and say exactly why.

---

### CONN-17 · Change Event Stream and Derivation Jobs Console

| | |
|---|---|
| **Owner** | Ather |
| **Sprint** | 3 · D32–D33 · Fri 11 – Mon 14 Sep 2026 |
| **Effort** | 1.5 engineer-days |
| **Depends on** | `CONN-11`, `CONN-13` |
| **Blocks** | nothing |
| **Screens** | **Change Event Stream** (H, P1) · **Derivation Jobs Console** (H, P1) |
| **Tables** | reads `helix_change_events`, `helix_derivation_jobs`, `helix_derivation_job_events`, `helix_sync_runs` |

What the platform saw, when, and from where — and what it did about it. These two screens are the observability of Pulse, and they are what turn a support conversation from *"it isn't updating"* into *"the event arrived at 09:14, the job debounced it at 09:15, and lane 2 applied it at 09:16"*. They are read-only, which is why they are late in the sequence and why they are cheap.

**Subtasks**

- **CONN-17.1** — Change Event Stream
  - CONN-17.1.a — Build `helix/frontend/src/routes/pulse/events/` as a reverse-chronological, server-paginated feed keyed on the existing `change_events (org_id, connection_id, captured_at DESC)` index. **Never offer an unfiltered org-wide sort** — the table is partitioned daily at a 50-million-events-per-day design target and an unbounded query is an outage.
  - CONN-17.1.b — Require a connection or a lake filter before the first query runs, with the empty prompt stating why. Constraints that exist for performance must be explained, or a user will experience them as a bug.
  - CONN-17.1.c — Filter by `tier`, `kind`, `op`, `state` and time range; show `observed_at`, `captured_at` and `ingested_at` as three distinct columns, because the gaps between them are the whole freshness story.
  - CONN-17.1.d — Render `payload_ref` as a link, never as content, and apply the redaction filter to anything shown from `error`.
  - CONN-17.1.e — Implement the live-tail mode as polling on a fixed interval with an explicit on/off control, not as an always-on socket; an always-tailing console on a 50M/day table is a self-inflicted load test.
- **CONN-17.2** — Derivation Jobs Console
  - CONN-17.2.a — Build `helix/frontend/src/routes/pulse/derivations/` listing `helix_derivation_jobs` by lake, showing `lane`, `state`, `debounce_until`, `commit_sha`, and the collapse ratio from `helix_derivation_job_events`.
  - CONN-17.2.b — Render the lane as the product's philosophy, in words: lane 1 *"live data — nothing versioned"*, lane 2 *"derived metadata — applied automatically"*, lane 3 *"meaning — waiting for a human"*, with a link from a lane-3 job straight to its proposal and its review queue item.
  - CONN-17.2.c — Show the collapse explicitly — *"4,132 events → 1 job"* — because it is the number that explains why the system is not doing 4,132 things.
  - CONN-17.2.d — Drill from a job to the exact change events it collapsed, via `helix_derivation_job_events`, so provenance is navigable and a lake commit message citing `@cursor 8412` can be traced to the rows behind it.
  - CONN-17.2.e — Implement the three empty states separately: no jobs yet, no jobs matching the filter, and *"this lake has no Pulse-connected sources"* — the third being a configuration answer rather than an absence.

**Acceptance criteria**
- The event stream refuses to run without a connection or lake filter and explains why.
- Every listed query uses an index, proved by `EXPLAIN` in a test over a seeded partitioned table.
- The three timestamps appear as three columns and a synthetic 40-minute ingest delay is visible on the page.
- A lane-3 job links to a proposal and a review queue item in one click each.
- A job that collapsed 4,132 events displays that number and drills to them.
- No page renders raw event payload content.

**Smoke tests**
```bash
cd helix/frontend && npm run test -- pulse/events pulse/derivations
npm run lint:tokens && echo "PASS: tokens clean"

cd ../.. && psql "$DSN" -tA -c "EXPLAIN (FORMAT JSON) SELECT * FROM helix_change_events
   WHERE org_id='ORG1' AND connection_id='$C' ORDER BY captured_at DESC LIMIT 50;" \
  | grep -q "Index" && echo "PASS: indexed" || echo "FAIL: seq scan"
```

**Done when** — a support engineer, given a complaint that a lake is stale, can answer it from two screens in under a minute without opening a database client.

---

### CONN-18 · Connector author's guide, generated docs, CONN smoke suite

| | |
|---|---|
| **Owner** | Ather |
| **Sprint** | 3 · D33–D34 · Mon 14 – Tue 15 Sep 2026 |
| **Effort** | 1.5 engineer-days |
| **Depends on** | every task above |
| **Blocks** | nothing; **enables** `CONN-19` … `CONN-30` |
| **Screens** | backend only |
| **Tables** | none |

The last task in the workstream and the one that makes the deferred fifty days cheaper. Fifteen connector tasks are specified and unfunded; when they are eventually funded, the difference between three days each and six days each is whether the author has a guide, a generator and a green suite, or a codebase and a Slack channel.

**Subtasks**

- **CONN-18.1** — The author's guide
  - CONN-18.1.a — Write `helix/connectors/AUTHORING.md`: the eight methods, what each must and must not return, the capability flags and how to choose them honestly, the manifest schema, the grant-script requirement, and the certification assertions by name.
  - CONN-18.1.b — Include the four traps that catch every author, with the fix beside each: permission-filtered catalogues return empty rather than erroring; grant snapshots miss future objects without the FUTURE clause; read-only is enforced by the source and not by an OAuth scope; and sampled schemas are inferences and must carry `inferred_from_sample: {n, as_of}`.
  - CONN-18.1.c — Include a worked walkthrough that builds a trivial connector end to end and passes certification, so an author's first hour produces a green run rather than a question.
  - CONN-18.1.d — State the versioning policy and the connector-drift consequence: a major bump changing `discover()` output shape raises a Context Ops review listing affected concepts, rather than producing hundreds of spurious diffs.
- **CONN-18.2** — The generator
  - CONN-18.2.a — Implement `uv run python -m helix.connectors.new <key>` scaffolding a connector directory with a manifest stub, an implementation stub raising `NotSupported` from every optional method, a fixture stub and a certification entry.
  - CONN-18.2.b — Generate the human-readable connector catalogue page from the manifests — categories, auth methods, capability flags, freshness tier — so the Connector Catalogue screen (`CONN-32`) and the documentation cannot disagree.
- **CONN-18.3** — The CONN smoke suite
  - CONN-18.3.a — Write `scripts/smoke_conn.sh` running the whole workstream from a cold `docker compose up`: bring up the sandbox and workers, create a PostgreSQL connection, approve it as a second user, discover, add a column, observe an additive drift event, drop a column, observe the pause and the review item, run a T4 capture, observe events and a lane-1 job, run a lane-2 application, and assert the SQLSTATE `42501` restriction — one script, one exit code.
  - CONN-18.3.b — Make it idempotent and self-cleaning so it can run twice in a row unattended, which is the standard row 18 of the demo checklist sets for the whole programme.
  - CONN-18.3.c — Add it to CI as a nightly job with the runtime printed, so a regression in duration is visible before a regression in behaviour.
  - CONN-18.3.d — Write `helix/connectors/RUNBOOK.md` for operations: what to do when a connection is unhealthy, when the dead-letter queue grows, when a partition is missing, when a replication slot lags, and when the incident brake is on and nobody remembers why.

**Acceptance criteria**
- `python -m helix.connectors.new demo` produces a directory that passes the structural certification suite unmodified.
- `scripts/smoke_conn.sh` exits 0 from a cold compose, twice in a row.
- The generated catalogue page lists every connector in the tree with its capability flags.
- `AUTHORING.md` names every certification assertion.
- `RUNBOOK.md` covers all five named failure modes with a command for each.

**Smoke tests**
```bash
cd helix && uv run python -m helix.connectors.new demo
uv run python -m helix.connectors.certification demo --tier community
# PASS: structural suite green on a freshly scaffolded connector

cd .. && docker compose -f deploy/compose/docker-compose.yml down -v
bash scripts/smoke_conn.sh; echo "exit=$?"   # PASS: exit=0
bash scripts/smoke_conn.sh; echo "exit=$?"   # PASS: exit=0 again, unattended
```

**Done when** — a developer who has never seen this codebase can scaffold a connector, read one page, and get a green certification run before lunch.

---
