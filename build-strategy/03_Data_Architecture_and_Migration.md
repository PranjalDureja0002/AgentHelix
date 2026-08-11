# Data Architecture, Schema Strategy and Migration

**One decision blocks everything else in this document, and it can be taken this week. Three data models are in circulation — a 189-table executable DDL pack, a 191-table figure quoted by the SDD, the PPTX and Doc 16, and a 48-table consolidated model in `Context_Helix_Data_Architecture` v2.0 — and nobody has ruled. I can now close two thirds of that question with evidence rather than opinion: there are three physical copies of the schema pack on this machine, and the 191 figure is not a miscount but an *older generation of the same pack*. `SemanticPlatform\Architectural_Improvements\schema\` contains exactly 191 `CREATE TABLE` statements in 5,272 lines; `SemanticPlatform\New_Architectural_Improvements\schema\` contains 189 in 5,374 lines; `helixdocx\helixdocx\schema\` contains 189 in 5,383 lines and is the newest of the three. The delta between 191 and 189 is precise and explicable: seven tables were deleted (`concepts_dev`, `concepts_test`, `concepts_prod`, `edges_dev`, `edges_test`, `edges_prod`, `lake_instances`) when stage moved from the Lake to the product version, and five were added (`platform_operators`, `platform_operator_actions`, `platform_versions`, `platform_upgrades`, `schema_migrations`) when platform versioning was designed. 189 and 191 are therefore the same model at two points in time, and the recommendation is to build the 189-table pack in `helixdocx\helixdocx\schema\` and formally retire the 191 figure as a stale citation. The 48-table model is a genuinely different design and is the one live question. That pack does not currently execute: five defects stop it, one of which — whether the `stage` column is dropped or restored on `concepts` and `derivation_jobs` — is a design decision for the owner of Doc 06, not a typo fix. Two identifiers the rest of the pack depends on, `workload_class` and `span_id`, appear zero times in 5,383 lines and cannot be retrofitted retroactively, because every row written before the column exists is permanently unattributable. Against all of this, the plan of record allocates two engineer-days to "Tenancy & credentials", after three tracks that persist tenant-scoped data have already started. Two further rulings now sit alongside the schema-size one, and both have been **re-decided by the client since the earlier edition**: the physical layout is **one PostgreSQL database — `agentcore`, the existing production database on the existing General Purpose Azure Flexible Server — carrying all three products under three table-name prefixes**, AgentCore unprefixed, `platform_`, `helix_`; and because a name prefix severs no foreign key, the shared catalogues **are** now physically unified into `platform_model_registry`, `platform_mcp_servers` and `platform_connections`. The earlier three-database ruling, and the catalogue split it forced, are superseded. Sections 7.4 to 7.8 carry both, and §7.4's cost ledger states honestly what one database costs: the product boundary is now a privilege table plus three Alembic filters rather than a property of the server, and point-in-time recovery is all-or-nothing across all three products.**

---

> ### ⚠ SUPERSEDED IN PART — the single-database ruling governs
>
> **The client has ruled: *"Ok. Then I will proceed with 1 DB only. Please update all docs accordingly with this approach now."* There is ONE PostgreSQL database, named `agentcore`, holding all three products under three table-name prefixes. Every passage in this document that describes three databases — the opening paragraph, §7.4, §7.5, §7.6, §7.7, §7.8, §8's closing paragraph, and Decisions 5, 13, 14, 15 and 16 — is superseded and has been rewritten in place to the single-database design. The reasoning that produced the three-database ruling was sound when it was made and is not disowned; it is now *paid for differently*, and §7.4's cost ledger is that bill. Do not argue the decision. Record its costs.**
>
> ### ⚠ Reconciled to 07 — read that document first
>
> **This document was written under the constraint that AgentCore's schema could not be modified, and under delivery-window pressure. Both premises have gone.** The client has confirmed that AgentCore's schema, tables, UI and code may all be changed — *"if needed we will change its schema, add / delete / modify tables"* — and that the timeline is set aside: *"I need the perfect Product. Please make the plan best, not timeline sensitive."* **[07 · The Target Architecture](07_Platform_Control_Plane.md) governs wherever this document and 07 disagree on a shared concern.**
>
> **What is superseded here, and where the replacement lives.**
>
> - The **two-database** picture (one `agentcore`, one `helix`) became **three** and is now **one**: a single database named `agentcore`, three table-name prefixes. §7.4 is rewritten to that shape. The separate-database reasoning is not disowned — it is superseded by a client decision, and its costs are recorded in §7.4's ledger rather than argued away.
> - The **two Alembic lineages** become **three**, and they now share one database. §7.7 gives the configuration for each in one table. Helix's advisory-lock id is aligned to **`880412`** per 07 §2.1; the `884411` that appeared in the earlier draft of §7.2 is withdrawn. The rule it expressed — never `112233` — has changed from prudence to necessity, because advisory-lock keys are scoped per *database* and all three lineages now share one keyspace.
> - **§10.4's core instruction is withdrawn.** It read *"Put any Helix→AgentCore link column on the **Helix** side only, so AgentCore's schema never changes."* AgentCore's schema does now change, by design, through expand-contract. §10.4 is rewritten.
> - The **catalogue read-integration** posture — read AgentCore's identity and catalogue tables over a `SELECT`-only login — is superseded in full by 07 §3. And the *catalogue split* that replaced it is itself now superseded: in one database the fourteen foreign keys are severed by nothing, so the catalogues are physically unified (§7.5).
>
> **What still stands, entirely, and is the reason to keep reading.** The 189 / 191 / 48 ruling (§1) and the file-by-file inventory (§2). The five SQL defects and the two missing columns (§3). **The tenancy contract at SQL-statement level (§4) — it is now the contract for two RLS-bearing *namespaces*, `helix_` and `platform_`, inside one database**, because the control plane adopts the same `FORCE RLS` + non-owning-role + fail-closed-accessor pattern. (AgentCore's unprefixed tables carry no RLS at all and are not in scope for §4.) **And §4 now carries a caveat it did not need under three databases: the boundary between the three namespaces is maintained by `GRANT`/`REVOKE` discipline plus three Alembic filters, not enforced structurally by the server — and whether even that holds depends on an unanswered question about what account AgentCore connects as (§7.4.1).** The role-name collision and the fail-do-not-adopt guard (§5). The extension allowlist and the pgvector 0.8 floor (§6). The conformance suite (§8). The POC measurement (§10.1–§10.3).
>
> **On dates.** Calendar references survive below — *"before W3 (3 August)"*, *"20–21 August"*, *"W2, not W5"*. Read them now as **evidence that the plan of record under-funds this layer by an order of magnitude**, not as a race. What binds is the dependency order in §11: the ruling before the port, the port before the tracks, the conformance suite before the second tenant.

---

## 1 · The ruling needed first: 189 vs 191 vs 48

### 1.1 The three artefacts

| Artefact | Version | Date | Model | Form |
|---|---|---|---|---|
| `helixdocx\helixdocx\schema\00_conventions.sql` … `07_ledger_and_infrastructure.sql` | unversioned | files dated 28 Jul 2026 on disk (copied), authored in the 22–24 Jul window | **189 tables**, 8 files, 5,383 lines | Executable PostgreSQL DDL |
| `Context_Helix_SDD` §23 · `CH_Architecture (1).pptx` slide 8 · `16_Product_UIUX_Strategy_and_Platform_Design.md:659` | SDD v1.0 | 23 Jul 2026 | **"roughly one hundred and ninety" / "a 191-table PostgreSQL schema" / "7 files, ~5,270 lines, 191 tables"** | Prose citation only |
| `Context_Helix_Data_Architecture.docx` / `.pdf` | **v2.0** | 23 Jul 2026 | **48 tables · 7 domains** | Prose and appendix tables, no DDL |

Two of these three are now reconciled by direct measurement rather than by argument.

### 1.2 The 191 figure is a stale citation, not a rival model

There are three copies of the schema pack on this machine. I counted `^CREATE TABLE ` per file in each:

| Copy | Lines | 00 | 01 | 02 | 03 | 04 | 05 | 06 | 07 | Total |
|---|---|---|---|---|---|---|---|---|---|---|
| `SemanticPlatform\Architectural_Improvements\schema\` | 5,272 | 1 | 19 | 25 | 24 | 25 | 37 | 41 | 19 | **191** |
| `SemanticPlatform\New_Architectural_Improvements\schema\` | 5,374 | 1 | 24 | 25 | 24 | 24 | 31 | 41 | 19 | **189** |
| `helixdocx\helixdocx\schema\` | 5,383 | 1 | 24 | 25 | 24 | 24 | 31 | 41 | 19 | **189** |

A set-difference over the extracted table names between the oldest and newest copies gives the whole story in one line:

```
REMOVED: concepts_dev, concepts_prod, concepts_test,
         edges_dev,    edges_prod,    edges_test,     lake_instances
ADDED:   platform_operators, platform_operator_actions,
         platform_versions,  platform_upgrades,  schema_migrations
```

That is the stage-removal refactor (Doc 06 §3.1: a Context Lake has no environments; `stage` belongs to the compiled product version) plus the platform-versioning design of Doc 10 §3.7. The two are the same model at two moments. `16_Product_UIUX_Strategy_and_Platform_Design.md:659` quotes "7 files, ~5,270 lines, 191 tables", which matches the oldest copy to within two lines — and its own per-file table (`01` = 19, `04` = 25) matches that copy too, not the shipped one. Doc 16 is describing a pack that has since been superseded, and its per-file numbers do not even sum to 191 (they sum to 184). The SDD's "roughly one hundred and ninety" is a rounded restatement of the same figure.

A `diff` between the two 189-table copies confirms which is newer: `helixdocx` renames the `stage_t` domain member from `'draft'` to `'dev'` (`00_conventions.sql:158`) and adds `CHECK ((stage = 'dev') = (version IS NULL))` to `instance_versions` (`04_lifecycle_and_promotion.sql:80–83`), a constraint that encodes the "Dev is the Lake, a frozen version is test or prod" rule in data. The other six files are byte-identical. **`helixdocx\helixdocx\schema\` is the build candidate.**

Two corrections while we are here. The figure "5,596 lines" appears in the discovery dossier; I cannot reproduce it — the eight files total 5,383 lines by both `wc -l` and an exact newline count. And the pack is **eight** files, not seven; Doc 16's table omits `00_conventions.sql` from its count while listing it in the rows.

### 1.3 The 48-table model is the real question

`Context_Helix_Data_Architecture` v2.0 is not a summary of the 189-table pack. It is a different physical design that reaches the same functional surface by three deliberate compressions, stated on its own p.10: bounded child collections live on the parent row as JSONB rather than as their own tables; related variants share one table behind a `kind` discriminator (the four capture tiers collapse into one `capture_state`; the entire Autopilot surface collapses into one `autopilot`; every catalogue asset type collapses into one `catalogue`); and history travels with the row, bitemporally or as JSONB, instead of in an audit twin. Its seven domains are sized 6 / 8 / 6 / 7 / 8 / 8 / 5.

That is a coherent engineering position, and against the 106 engineer-days in `Overall_Project_Dev_Plan.xlsx` it is the more buildable one. It is also the *newest* artefact — v2.0, where the SDD, the Governance paper and the User Journey are all v1.0 of the same date — which inverts the normal reading of a version number.

### 1.4 The precedence rule cuts the other way

`Context_Helix_SDD` Appendix B (p.34) states a formal precedence rule:

> "This Solution Design Document consolidates eighteen detailed design notes. They remain the authoritative engineering reference; where this document and a note differ, the note governs until this document is re-issued."

The design notes — Docs 01 through 18 — describe the large model throughout. Doc 02 §3.3, Doc 06 §3.1, Doc 11 §3.4 and Doc 16 §9 all describe tables that exist only in the 189-table pack. Under the SDD's own rule, the notes govern, and the notes select the large model. The Data Architecture paper is not one of the eighteen notes, so the rule does not obviously reach it — but the rule's *intent* is that the engineering-level artefact wins over the consolidated one, and the 189-table DDL is the only engineering-level artefact of the three that a database can actually be pointed at.

Note also that the Data Architecture paper was produced by this very plan: `Overall_Project_Dev_Plan.xlsx` sheet 2 item 6 assigns "Data architecture, model & lifecycle" to Aman in W1 with the deliverable "Data Architecture + Data Model". A W1 deliverable of the plan now contradicts the schema pack the same plan's tracks are being built against.

### 1.5 Recommendation

**Build the 189-table pack at `helixdocx\helixdocx\schema\`. Retire "191" as a stale citation with a one-line editorial note in Doc 16, the SDD and the PPTX. Re-position `Context_Helix_Data_Architecture` v2.0 as the *logical* model — the seven-domain narrative a partner and an auditor read — and make it explicit in that document that the physical model is 189 tables.**

The reasoning is not that the large model is better. It is that:

1. It is the only one that exists as executable DDL. The 48-table model would have to be authored from scratch, and nothing on this machine specifies its column-level detail.
2. Its compressions are not free. Collapsing four capture tiers into one `capture_state` with a `kind` discriminator means the CHECK constraints that currently distinguish `cdc_slots.engine IN ('debezium','pg_logical','mysql_binlog','mssql_ct','oracle_redo','hana')` from a webhook subscription become application logic. Collapsing the catalogue means `mcp_servers.manifest_hash` — the supply-chain drift control Doc 08 §3.2 relies on — becomes a JSONB path, and a JSONB path cannot carry a `NOT NULL`.
3. Several controls the governance narrative sells are *column-level facts* in the large model and would become code in the small one. The clearest is `secret_versions`, where `REVOKE ALL … FROM app_rw` followed by a column-list `GRANT SELECT` (`02_identity_approvals_secrets.sql:652–657`) makes "the application cannot read secret material" a database fact. Fold `secret_versions` into a JSONB column on `secrets` and that control evaporates.
4. The 189-table pack already carries the deduplications that a consolidation pass would find. Twelve merges are documented inline — `self_grant_records` + `break_glass_records` → `elevation_grants`; `approval_claims` + `approval_batches` folded into `approval_requests`; `dead_letter_queue` → `change_events.state = 'dead_lettered'`; `ontology_imports` + `ontology_exports` + `csv_roundtrips` + `audit_exports` + `org_exports` → `data_transfers`, and so on. The easy compression has been done.

### 1.6 What changes under each choice

| | Build 189 (recommended) | Build 48 | Build both / defer |
|---|---|---|---|
| Schema authoring effort | Port an existing pack: fix 5 defects, add 2 columns, re-derive as Alembic baseline. Days, not weeks. | Author ~48 tables from a prose specification with no column detail. Weeks. | Nothing starts. |
| Governance controls | Column-privilege split, composite FKs, CHECK constraints, immutability triggers all survive as written. | Roughly a third become application-layer code and must be tested rather than asserted. | — |
| CI assertions | The five `ci_*` views work against it unchanged. | `ci_non_composite_tenant_fks` is largely moot; `ci_content_in_control_plane` needs a JSONB-aware rewrite. | — |
| Doc 16's 223-screen inventory | Maps to the pack; groups A–S already reference these tables. | Needs re-mapping. | — |
| Query complexity | Wide joins across many narrow tables. | JSONB path expressions in hot paths, including `resource_usage_grants`, flagged HOT PATH at `03_connect_and_pulse.sql:116–141`. | — |
| Risk | Large surface, more indexes to tune, more migrations over time. | Smaller surface, but every discriminator is a future partitioning and constraint problem. | Highest — four tracks persist data against no ruling. |

**This ruling gates work that has already started, which is what makes it urgent — not the calendar.** Track B (`Context Graph — semantic core`) and Track D (`Context format enhancements`) both persist concept and edge rows, and both are writing against an unruled model right now. Every row either of them writes before the ruling lands is a row that may have to be rewritten after it. That cost grows with volume, not with elapsed days, which is why setting the timeline aside does not make this less pressing.

---

## 2 · The 189-table pack, file by file

### 2.1 Load order is load-bearing

`00_conventions.sql` must run first: it creates the extensions, the four cluster roles, the `helix` schema, the tenancy accessor, the tenancy helper, the immutability helper, the nine domains and the five CI assertion views. Files 01–07 each begin with `SET search_path = helix, public` and every subsequent `CREATE TABLE` is unqualified. That is convenient and it is also a hazard — see §7.3.

> **Superseded by the single-database ruling (§7.4).** `CREATE SCHEMA IF NOT EXISTS helix AUTHORIZATION helix_owner` and `SET search_path = helix, public` — verified at `00_conventions.sql:46` and `:48` — **do not survive**. Under one database everything lives in `public` and is namespaced by prefix, so the schema is not created, the `search_path` is not set, and every unqualified `CREATE TABLE concepts (…)` becomes `CREATE TABLE helix_concepts (…)`. Helix has no production data, so this is a pre-production rewrite of DDL, not a migration. The load *order* described in this section is unaffected: 00 still runs first, 01 second, and the `app_apply_tenancy()` block still closes files 02–07 — with the function itself renamed `helix_apply_tenancy()` and each table name prefixed. §7.3 carries the full naming standard.

`01_global_control_plane.sql` runs second because it holds the tables that exist *before* a tenant session can exist. Files 02–07 are tenant-owned and each ends with a block of the form:

```sql
SELECT app_apply_tenancy(t) FROM unnest(ARRAY[
  'ledger_entries','decision_ledger_answers','ledger_anchors','siem_export_sinks',
  'classification_results','retention_policies','legal_holds','security_incidents',
  'anomaly_detections','analytics_rollups','cost_attribution','notifications',
  'jobs','outbox','dedupe_keys','schedules','object_store_refs','git_repositories',
  'serving_indexes'
]::regclass[]) AS t;
```

That call *is* what makes a table tenant-owned. A table that omits it is caught by `ci_tenant_tables_without_policy`.

### 2.2 Inventory by file

| File | Domain (design notes) | Tables | Tenancy |
|---|---|---|---|
| `00_conventions.sql` | Extensions, roles, domains, helpers, CI views | 1 (`global_control_plane_allowlist`) | Global |
| `01_global_control_plane.sql` | Platform plane: orgs, Root operators, platform versions, placement, action catalogue, roles, quotas, dispatch, KMS, deletion certificates, connector catalogue, marketplace | 24 | **Global — no RLS** |
| `02_identity_approvals_secrets.sql` | Docs 01 / 02 / 03 — domains, workspaces, IdPs, users, service accounts, role bindings and history, delegations, sessions, access reviews, elevation, approvals engine, secrets | 25 | Org-scoped |
| `03_connect_and_pulse.sql` | Docs 04 / 05 — connector installs, gateway agents, connections and scopes, discovery, drift, health, schedules, change events, capture watermarks, CDC slots, triggers, webhooks, sync and derivation jobs, freshness SLOs, document ingestion | 24 | Org-scoped |
| `04_lifecycle_and_promotion.sql` | Doc 06 — lakes, instance versions, source bindings, manifests, promotions and transitions, gate policies and runs, release dossiers, changelogs, eval suites/questions/runs/results/certificates, UAT sign-offs, products, product versions, rollbacks, emergency patches, deprecations, simulations | 24 | Org-scoped |
| `05_graph_and_atlas.sql` | Docs 11 / 12 — type registry, concepts, concept revisions, edges, embeddings, governed SQL templates, executable metrics, decision rules and evaluations, sub-ontologies, reconciliation, proposals, review queues, certifications, ownership, bulk ops, scorecards, change requests, data transfers | 31 (+32 hash partitions of `concept_embeddings`) | Org-scoped |
| `06_consumption_hub_marketplace_autopilot.sql` | Docs 07 / 08 / 13 / 15 — consumers, masking and row-filter and quota policies, grants, cross-org grants, access tokens, shield rulesets, gateway requests, webhooks, model registry, task slots, budgets, invocations, health probes, rollouts, MCP servers/tools/grants, reference tools, skills, install policies, listings, access requests, the whole Autopilot surface | **41 (largest file)** | Org-scoped |
| `07_ledger_and_infrastructure.sql` | Docs 09 / 10 — ledger entries, decision-ledger answers, anchors, SIEM sinks, classification, retention, legal holds, incidents, anomalies, analytics rollups, cost attribution, notifications, jobs, outbox, dedupe keys, schedules, object-store refs, git repositories, serving indexes | 19 | Org-scoped |
| | | **189** | **164 org-scoped · 25 global** |

### 2.3 The org-scoped / global split

25 tables are global: the 24 in `01_global_control_plane.sql` plus `global_control_plane_allowlist` in file 00. The other 164 are tenant-owned.

The boundary is not a convention; it is enforced. `global_control_plane_allowlist` (`00_conventions.sql:209–223`) is a data table seeded with exactly ten rows — the only relations permitted to carry `org_id` *without* being tenant-owned, each with a written rationale:

```sql
INSERT INTO global_control_plane_allowlist VALUES
  ('tenant_placement',      'resolved BEFORE a tenant session can exist'),
  ('placement_migrations',  'migration fan-out runner spans placements'),
  ('publishers',            'marketplace identity is cross-org by nature'),
  ('marketplace_listings',  'the shop is cross-org by nature'),
  ('org_quotas',            'the weighted fair scheduler must compare orgs'),
  ('job_dispatch',          'cross-org fair scheduling without a tenant session'),
  ('workers',               'pool inventory spans tenants'),
  ('isolation_metrics',     'org_id is nullable: an unset-context event has no session to write into'),
  ('org_kms_keys',          'the destruction record must survive the tenant data'),
  ('deletion_certificates', 'proof of erasure must outlive what it erased');
```

Adding a row is a deliberate, reviewable act, and no allowlisted relation may carry a content-classed column — `ci_content_in_control_plane` checks for `question`, `answer`, `body_md`, `content_md`, `embedding`, `ciphertext`, `payload_ref` and `extraction_ref` (`00_conventions.sql:246–247`). That check is what makes the residency claim in Doc 02 §3.7 structural rather than procedural.

### 2.4 Conventions worth knowing before anyone writes a migration

- **IDs are UUID v4** — `uuid PRIMARY KEY DEFAULT gen_random_uuid()` from pgcrypto. `bigserial` appears only on `platform_operator_actions`, `platform_upgrades`, `isolation_metrics`, `placement_migrations` and `outbox.seq`.
- **No native PostgreSQL enums anywhere.** Nine `CREATE DOMAIN … AS text CHECK (VALUE IN (…))` declarations replace them (`00_conventions.sql:158–184`), with the rationale stated inline: adding a value to a PG enum is cheap, but removing or reordering one is a table rewrite. This is a direct point of difference with AgentCore, which uses 22 native enum types in `public`.
- **Immutability is two independent mechanisms**, applied by `app_make_immutable()` (`00_conventions.sql:116–136`): `REVOKE UPDATE, DELETE, TRUNCATE … FROM app_rw` *plus* a statement-level `BEFORE UPDATE OR DELETE` trigger raising `42501`. Sixteen tables are made immutable. On the ledger there is a third layer: the standard `tenant_isolation` policy is dropped and replaced with SELECT-only and INSERT-only policy pairs, so no UPDATE or DELETE policy exists at all and RLS denies by default (`07_ledger_and_infrastructure.sql:640–652`).
- **Only six explicit triggers exist** in the whole pack: the role-binding bitemporal shadow, three policy-floor guards, the judge-independence guard on `task_slot_mappings`, and the SHA-256 ledger chain.
- **`app_touch_updated_at()` is defined at `00_conventions.sql:139–141` and never attached to a single table.** `updated_at` maintenance is entirely the application's job as shipped. Decide deliberately whether to attach it in the baseline migration or to keep it in the ORM; do not discover this in production.
- **Eleven tables are RANGE-partitioned by time** (monthly, except `change_events` which is daily against a 50M-events/day design target), plus `concept_embeddings` by `HASH (lake_id)` × 32. Partitions are provisioned ahead of time by `app_ensure_partitions()`, never lazily on insert — which means a scheduled job is a *correctness* dependency, not an optimisation.
- **The job queue is Postgres-native.** `helix.jobs` implements lease-based claiming with `FOR UPDATE SKIP LOCKED`, `lease_expires_at`, `attempts`/`max_attempts` and an idempotency key; `helix.outbox` and `helix.dedupe_keys` complete the pattern. `LISTEN/NOTIFY` is deliberately absent because it does not survive a transaction-pooling pooler. **No message broker is required at P0.**

---

## 3 · The five defects, and the two things that are missing

### 3.1 The pack does not execute as shipped

I ran the counts and read every cited line. All five defects are real, and the first three are hard failures that stop the load in its tracks.

| # | File · line | Defect | Fix |
|---|---|---|---|
| 1 | `04_lifecycle_and_promotion.sql:98` | `ALTER TABLE context_products ADD CONSTRAINT context_products_current_prod_version_fk …` executes 416 lines before `CREATE TABLE context_products` at `:514`. Forward reference. | Move the `ALTER` block (lines 96–101) to the end of file 04, after `CREATE TABLE context_products`. It is already `DEFERRABLE INITIALLY DEFERRED`, so nothing else changes. |
| 2 | `05_graph_and_atlas.sql:156–157` | `CREATE UNIQUE INDEX concepts_current_uk ON concepts (org_id, lake_id, stage, namespace, path) WHERE recorded_to IS NULL` — `concepts` has no `stage` column. The file's own comment at `:104` says so: *"Concepts belong to the LAKE and carry NO stage (Doc 06 §3.1)."* | **Design decision — see §3.2.** |
| 3 | `03_connect_and_pulse.sql:462` | `CREATE INDEX ON derivation_jobs (org_id, lake_id, stage, state)` — `derivation_jobs` has no `stage` column. | **Design decision — see §3.2.** |
| 4 | `02_identity_approvals_secrets.sql:386` | `COMMENT ON TABLE elevation_grants IS '… the 'administration <> visibility' floor was REMOVED …'` — unescaped single quotes inside a single-quoted string literal. Parse error. | Dollar-quote the comment body: `COMMENT ON TABLE elevation_grants IS $c$…$c$;`. Do not double the quotes — the same file already uses `''` elsewhere and mixing styles invites the same bug again. |
| 5 | `00_conventions.sql:226, 237, 254, 264, 272` | The five `ci_*` views are created without `WITH (security_invoker = true)`, so `ci_views_without_security_invoker` returns itself and its four siblings on a clean install and fails CI immediately. | Add `WITH (security_invoker = true)` to all five. Note the assertion is *correct* — the views are genuinely non-conforming; the fix is to conform, not to exempt. |

Two days of engineering brings the pack to green against a local Docker PostgreSQL 16 with pgvector. Budget it as the first task of the platform-foundation track, before any product work, and make "all eight files load clean, all five `ci_*` views return zero rows" the exit criterion.

### 3.2 The `stage` question is a design decision, not a typo

Defects 2 and 3 look like typos. They are not, and treating them as typos would be a mistake that ships.

The evidence: comparing the oldest and newest schema copies shows that the stage-removal refactor deleted `concepts_dev`, `concepts_test`, `concepts_prod`, `edges_dev`, `edges_test`, `edges_prod` and `lake_instances` — the LIST-by-stage partition tables. The two broken indexes are exactly the residue of that refactor. But the refactor was **partial**. Twelve tables in the shipped pack still carry a `stage stage_t` column:

```
04_lifecycle_and_promotion.sql:55   instance_versions.stage        NOT NULL
04_lifecycle_and_promotion.sql:420  (eval/gate surface)
04_lifecycle_and_promotion.sql:639  (simulations)
05_graph_and_atlas.sql:257          concept_embeddings.stage       NOT NULL
05_graph_and_atlas.sql:346          (governed SQL / metrics surface)
05_graph_and_atlas.sql:442          (decision-rule surface)
05_graph_and_atlas.sql:828          (data transfers)
06_consumption_hub_marketplace_autopilot.sql:380  NOT NULL
06_consumption_hub_marketplace_autopilot.sql:458
07_ledger_and_infrastructure.sql:30   ledger_entries.stage
07_ledger_and_infrastructure.sql:393  jobs.stage
07_ledger_and_infrastructure.sql:606  serving_indexes.stage        NOT NULL
```

So `concept_embeddings` — a child of `concepts` — carries `stage NOT NULL`, while its parent does not. That is not obviously wrong (an embedding belongs to a serving index, which belongs to a version, which has a stage; a concept belongs to the Lake, which does not). But it is not obviously right either, and the person who owns Doc 06 must say which.

The two candidate resolutions differ materially:

- **Drop `stage` from the two indexes.** `concepts_current_uk` becomes `(org_id, lake_id, namespace, path) WHERE recorded_to IS NULL`. This asserts that a concept path is unique *within a Lake*, full stop. It is consistent with Doc 06 §3.1 and with the `concepts` table comment. It is what I recommend.
- **Restore `stage` on `concepts`.** This would re-admit stage-scoped concept rows and reopen the partitioning question the comment at `05_graph_and_atlas.sql:110` flags as OPEN. It would also contradict `02_Tenancy_Isolation_and_Visibility.md` §3.1, which still shows "Context Lake (Dev/Test/Prod instances)" — an editorial leftover that should be corrected either way.

The uniqueness semantics of `concepts_current_uk` are a product rule, and getting them wrong is silent: with `stage` present the index simply fails to build; with `stage` removed it builds and enforces a rule nobody ratified. **Route this to the Doc 06 owner with a written answer, not to the engineer clearing the build.**

### 3.3 `workload_class` and `span_id` do not exist, and cannot be added retroactively

Two identifiers that the rest of the pack depends on appear **zero times** across all eight files. I grepped every file individually to be sure.

**`workload_class`** is the enforcement key for Doc 02 §3.8's headline quota rule — that LLM token budgets degrade in the order authoring → evaluation → maintenance → consumption, so that "consumption is throttled last". Without the column there is nothing to degrade *on*. The rule is currently prose. Fix: add a domain and a column on the invocation tables.

```sql
CREATE DOMAIN workload_class_t AS text
  CHECK (VALUE IN ('authoring','evaluation','maintenance','consumption'));

ALTER TABLE model_invocations ADD COLUMN workload_class workload_class_t NOT NULL
  DEFAULT 'consumption';
ALTER TABLE tool_invocations  ADD COLUMN workload_class workload_class_t NOT NULL
  DEFAULT 'consumption';
ALTER TABLE jobs              ADD COLUMN workload_class workload_class_t;
```

**`span_id`** is the join key Doc 17's ledger-to-trace correlation requires. `trace_id` exists in five places (`06:268`, `06:469`, `07:41`, `07:144`, `07:407`) and `correlation_id` in two (`07:40`, `07:406`, with `CREATE INDEX ON ledger_entries (org_id, correlation_id)` at `07:57`) — so correlation works at *trace* granularity today. Span granularity does not exist. Doc 10 §3.5's claim that "a Gateway answer traces through PEP → retrieval → SQL → LLM with per-hop latency" and Doc 17's ledger-to-span join both need it.

```sql
ALTER TABLE ledger_entries    ADD COLUMN span_id text;
ALTER TABLE gateway_requests  ADD COLUMN span_id text;
ALTER TABLE model_invocations ADD COLUMN span_id text;
ALTER TABLE jobs              ADD COLUMN span_id text;
```

**Both are un-retrofittable in the sense that matters.** Adding the column later is trivial DDL; recovering the values is impossible. Every ledger entry written before `span_id` exists is permanently unjoinable to its trace, and every model invocation written before `workload_class` exists is permanently unattributable to a workload — which means the FinOps rollups in `cost_attribution` and the quota-degradation evidence both start from the day the column lands, not from the day the product went live. The same argument, made independently in the Doc 10 briefing, applies to `produced_under_platform_version` on signed artefacts (`release_dossiers`, eval certificates, exported OKF bundle manifests): an artefact signed before the column exists can never be attributed to the platform version that produced it.

**Put all three in the baseline migration.** Hours now; unrecoverable later.

---

## 4 · The tenancy contract, at SQL-statement level

This is the part of the design that must be copied exactly or rejected explicitly. There is no partial adoption that preserves the guarantee.

**It is now the contract for two RLS-bearing *namespaces* — `helix_` and `platform_` — inside one database.** Everything below is written from the Helix pack, because that is where it is expressed as executable DDL — but the Platform Control Plane adopts it wholesale over the `platform_` prefix, with `platform_owner` / `platform_app_rw` / `platform_secrets` / `platform_app_ro` in place of the four Helix roles and `platform_current_org()` in place of `app_current_org()`. §7.6 maps the two side by side. Read §4 once and it applies twice; the conformance suite of §8 must be pointed at both namespaces.

**And it now carries a caveat it did not need under three databases, which must travel with every restatement of the tenancy contract in this document set.** Under three databases, a connection to `agentcore` simply could not name a `helix` table: the boundary between products was a property of the server. It is now a property of a privilege table (§7.4's Condition 4) plus three Alembic `include_object` filters (Condition 2), both of which are editable by anyone with commit access or a `psql` prompt. **Worse, the whole of Condition 4 rests on an unanswered question: if AgentCore connects in production as the Azure Flexible Server administrator, it is a member of `azure_pg_admin`, it reads every table in its database regardless of grants, and a `BYPASSRLS` or superuser account voids `FORCE ROW LEVEL SECURITY` on every `helix_` and `platform_` table while every policy still appears to exist.** The only checked-in evidence points the wrong way — `scripts/keyvault_master.env:6` names username `postgres`. **Until §7.4.1's one query is run against production, the tenancy guarantee below is a statement of intent for the boundary *between products*, not a proof of isolation. It remains fully valid for the boundary *between orgs* within a namespace, which is what §4 was written to guarantee and what the conformance suite of §8 actually tests.** State it that way wherever it is cited. **Unknown — must be verified.**

### 4.1 The four statements that constitute tenancy

`app_apply_tenancy(regclass)` (`00_conventions.sql:89–104`) is the contract as a function:

```sql
CREATE OR REPLACE FUNCTION app_apply_tenancy(p_table regclass) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
  EXECUTE format('ALTER TABLE %s ENABLE ROW LEVEL SECURITY', p_table);
  -- FORCE is mandatory: without it Postgres exempts the table OWNER from
  -- its own policies, so an application connecting as owner has no
  -- isolation at all while appearing fully configured.
  EXECUTE format('ALTER TABLE %s FORCE  ROW LEVEL SECURITY', p_table);
  EXECUTE format($f$
    CREATE POLICY tenant_isolation ON %s TO app_rw, app_secrets, app_ro
      USING      (org_id = app_current_org())
      WITH CHECK (org_id = app_current_org())
  $f$, p_table);
  EXECUTE format('GRANT SELECT, INSERT, UPDATE, DELETE ON %s TO app_rw', p_table);
  EXECUTE format('GRANT SELECT ON %s TO app_ro', p_table);
END $$;
```

**The function is quoted verbatim from the pack as shipped. Under §7.4 it is renamed and its role names change, and nothing else about it does:** `app_apply_tenancy` → `helix_apply_tenancy`, `app_current_org()` → `helix_current_org()`, `app_rw`/`app_secrets`/`app_ro` → `helix_app_rw`/`helix_app_secrets`/`helix_app_ro`. The prefix rule reaches functions, domains and enums as well as tables, because `public` is one namespace for all of them (§7.3). The control plane declares the same function as `platform_apply_tenancy` over `platform_current_org()`. **`FORCE`, `WITH CHECK`, the non-owning role and the fail-closed accessor are unchanged, and they are the four things that carry the guarantee.**

Four things carry the guarantee, and each is a way the design is commonly broken.

**`FORCE ROW LEVEL SECURITY`, not merely `ENABLE`.** PostgreSQL exempts a table's owner from its own policies unless `FORCE` is set. An application connecting as the owner therefore has *no isolation at all* while every policy is present and every `\d+` looks correct. This is why the conformance suite asserts `relforcerowsecurity`, not `relrowsecurity`.

**`WITH CHECK` as well as `USING`.** `USING` filters reads. `WITH CHECK` blocks a write from inserting a row into another tenant, or re-tagging an existing row out of this one. Omitting it gives a read-only guarantee and a write-side hole.

**A non-owning application role with `NOBYPASSRLS`.** `app_rw` owns nothing; `helix_owner` owns everything and runs migrations only. `02_Tenancy_Isolation_and_Visibility.md:93` is blunt: *"A `BYPASSRLS` or superuser application role silently voids every policy here."*

**A fail-closed accessor.** `app_current_org()` (`00_conventions.sql:65–73`) raises rather than returning NULL:

```sql
CREATE OR REPLACE FUNCTION app_current_org() RETURNS uuid
LANGUAGE plpgsql STABLE PARALLEL SAFE AS $$
DECLARE v text := current_setting('app.org_id', true);
BEGIN
  IF v IS NULL OR v = '' THEN
    RAISE EXCEPTION 'tenant context not set' USING ERRCODE = '28000';
  END IF;
  RETURN v::uuid;
END $$;
```

The reason is precise and worth repeating to anyone tempted to "simplify" it: a custom GUC that has ever been set in a backend retains an **empty-string** reset value, so after the transaction ends `current_setting('app.org_id')` returns `''` rather than raising. On a pooled backend that is the steady state, not the edge case. Returning NULL would make an unset tenant context look like "no data". Raising makes it page someone.

### 4.2 Setting the context — the one statement that defines the boundary

```sql
SELECT set_config('app.org_id', $1, true);   -- transaction-local, parameterised
```

The `true` third argument makes it transaction-local. `00_conventions.sql:59–63` prohibits two alternatives explicitly:

- **Session-level `SET` is prohibited** because transaction pooling is the reference deployment and a session-level setting outlives the request.
- **Literal `SET LOCAL` is prohibited** because `SET LOCAL app.org_id = '…'` cannot take a bind parameter, which forces string interpolation on the single statement that defines the tenancy boundary. That is a SQL-injection surface on the isolation control itself.

### 4.3 Why single-column foreign keys leak

Every foreign key between two tenant-owned tables is composite:

```sql
FOREIGN KEY (org_id, actor_user_id)    REFERENCES users (org_id, id),
FOREIGN KEY (org_id, approver_user_id) REFERENCES users (org_id, id)
```

— from `02_identity_approvals_secrets.sql:382–383`. Every tenant table therefore carries both `PRIMARY KEY (id)` and `UNIQUE (org_id, id)`, the latter existing solely to be the target of composite FKs.

The reason is subtle and is the single most commonly missed point in RLS designs: **foreign-key checks execute in a context that bypasses row-level security.** If `approval_requests.actor_user_id` were a single-column FK to `users.id`, then inserting a row referencing another tenant's user id would *succeed* if that user exists and *fail with a referential-integrity error* if it does not. The error message is an oracle. An attacker with insert rights on any child table can enumerate the existence of rows in another tenant without ever reading one. The same argument applies to unique constraints, which are enforced across all rows regardless of policy — hence every tenant-scoped unique key is composite on `(org_id, …)` too.

`ci_non_composite_tenant_fks` (`00_conventions.sql:272–281`) fails the build on any FK with `array_length(con.conkey, 1) < 2` whose parent carries an `org_id` column.

### 4.4 Views, and the most likely way this design breaks

`00_conventions.sql:249–253` names it directly: *"RLS on a base table is evaluated against the VIEW OWNER, so a view created by the migration role returns every org's rows to `app_rw` with every other control satisfied. This is the most likely way this design breaks in practice."*

Every view over tenant data must therefore be created `WITH (security_invoker = true)`, and **materialized views over tenant data are prohibited outright** — RLS is never applied on matview reads, so there is no invoker to check. `ci_views_without_security_invoker` and `ci_matviews_present` enforce both.

### 4.5 The five CI assertion views

| View | Fails the build when | Line |
|---|---|---|
| `ci_tenant_tables_without_policy` | A relation in schema `helix` carries `org_id`, is not on the allowlist, and lacks `relrowsecurity` **or** `relforcerowsecurity` **or** any policy | `00:226–234` |
| `ci_content_in_control_plane` | An allowlisted global relation carries a content-classed column (`question`, `answer`, `body_md`, `content_md`, `embedding`, `ciphertext`, `payload_ref`, `extraction_ref`) | `00:237–247` |
| `ci_views_without_security_invoker` | Any view in `helix` lacks `security_invoker = true` | `00:254–260` |
| `ci_matviews_present` | Any materialized view exists in `helix` | `00:264–266` |
| `ci_non_composite_tenant_fks` | Any single-column FK points at an `org_id`-bearing parent | `00:272–281` |

All five are already scoped `WHERE n.nspname = 'helix'`. Under the earlier three-database design that scoping was exactly right, and it was the reason co-tenancy in one database would not have broken the Helix build.

> **Superseded by §7.4, and this is the one place in §4 where the single-database ruling forces a code change rather than a rename.** With everything in `public`, `WHERE n.nspname = 'helix'` matches nothing and all five views return zero rows on every input — they would pass while asserting nothing, which is the worst failure mode a CI assertion has. **Every one of the five must be re-scoped from the schema to the prefix**, and the polarity differs by view in the same way the Alembic filters do (§7.7): the four Helix-namespace views become `WHERE n.nspname = 'public' AND c.relname LIKE 'helix\_%'`, an allow-list on Helix's own closed, prefixed table set, and the platform copies use `'platform\_%'`. `ci_non_composite_tenant_fks` needs the same predicate applied to *both* sides of the constraint, because it joins a child to its `org_id`-bearing parent and an un-prefixed AgentCore parent must not be swept in. Escape the underscore — `LIKE 'helix_%'` unescaped matches `helixNfoo` for any single character, which is harmless today and a latent false negative forever. **CI test: seed a scratch database with one deliberately non-conforming `helix_` table and assert each of the five views returns exactly one row. A CI view that cannot be made to fail is not a CI view.**

### 4.6 PgBouncer: transaction mode, and why session mode is prohibited

`TECH_STACK.md:21` mandates: *"Built-in PgBouncer, transaction mode, port 6432 | Session mode is prohibited — it leaks `app.org_id` across recycled backends."*

The mechanism: in **session mode** a client holds a server backend for the life of its connection. `set_config('app.org_id', …, true)` is transaction-local, so it is discarded at commit — but any *non*-local setting, and any code path that reaches for a session-level `SET` because "the transaction-local one keeps getting lost", persists on that backend and is inherited by whichever tenant's request lands on it next. In **transaction mode** the backend is returned to the pool at each commit and the transaction-local GUC goes with it. The fail-closed accessor then does the rest: a request that forgets to set context gets `28000`, not another tenant's rows.

Two consequences follow that must be settled before any shared-infrastructure decision:

1. **The Flexible Server tier must be General Purpose, never Burstable.** `TECH_STACK.md:20` and §4.2: Burstable disables the built-in PgBouncer entirely, and the natural workaround — an external session-mode pooler — is precisely the failure above.
2. **Helix and AgentCore must not share a pooling mode, and under one database this needs restating precisely.** AgentCore sets `prepare_threshold=None` only in `alembic/env.py:68,89`; I grepped `services/` and it is absent from the runtime engine's `_get_connect_args()` (`services/database/service.py:138–156`, which sets only `-c timezone=UTC`). psycopg3 therefore defaults to server-side prepared statements at runtime, and those do not survive transaction pooling. The earlier edition resolved this with "three pooler endpoints, one per database". **That resolution is superseded, because there is now one database.** What survives is the underlying mechanism and it is enough: PgBouncer pools are keyed on the `(user, database)` pair, and the three products connect as three different roles (§7.4 Condition 4), so `helix_app_rw`, `platform_app_rw` and `agentcore_app` get separate server-side pools against the same database without any additional infrastructure. **The routing ruling is therefore: Helix and platform connect through the built-in pooler on 6432 in transaction mode; AgentCore connects direct on 5432 until it sets `prepare_threshold=None` in `_get_connect_args()`, at which point it may join.** That one-line change to AgentCore is the cheapest item in this document and it should be filed with the Gate 0 work in §7.2.1. **What is genuinely lost is the connection *budget* separation a separate database never gave us either — see §7.4's ledger, where the shared `max_connections` arithmetic is an open item, not a number.**

---

## 5 · The role-name collision, and the guard that adopts instead of failing

`00_conventions.sql:30–44` creates four roles idempotently:

```sql
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'helix_owner') THEN
    CREATE ROLE helix_owner NOLOGIN NOBYPASSRLS;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_rw') THEN
    CREATE ROLE app_rw LOGIN NOBYPASSRLS;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_secrets') THEN
    CREATE ROLE app_secrets LOGIN NOBYPASSRLS;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'app_ro') THEN
    CREATE ROLE app_ro LOGIN NOBYPASSRLS;
  END IF;
END $$;
```

Two problems, both cheap to fix now and expensive to fix later.

**PostgreSQL roles are cluster-level, not database- or schema-scoped.** `app_rw`, `app_ro` and `app_secrets` are exactly the names a second application, an analytics tool or a previous project is likely to have used on the same server. `helix_owner` is namespaced; the other three are not.

**The `IF NOT EXISTS` guard adopts rather than fails.** If a role called `app_rw` already exists on the server — say, one created through a console or an ARM template, or one that a DBA granted `BYPASSRLS` to years ago for a bulk-load job — Helix will silently use it. The result is the exact silent-void failure the whole design is built to prevent: 164 tables with `FORCE ROW LEVEL SECURITY`, 164 `tenant_isolation` policies, a fail-closed accessor, composite keys throughout, and no isolation whatsoever, because the connected role bypasses RLS. Nothing in the pack detects this at DDL time. `ci_tenant_tables_without_policy` inspects `pg_class`, not `pg_roles`.

The same class of trap exists on two managed platforms named in `TECH_STACK.md`: on Azure Flexible Server the admin login is a member of `azure_pg_admin` and is typically the table owner (§4.1); on Neon, roles created through the Console, API or CLI are granted `neon_superuser`, which carries `BYPASSRLS` (§6.2) — *"It is §4.1 wearing a different hat."*

**Recommendation, and it is a five-minute change:**

1. **Rename to `helix_owner`, `helix_app_rw`, `helix_app_secrets`, `helix_app_ro`.** Do it in the baseline migration, before the first deploy. Renaming later means re-granting across 189 tables and one column-privilege split.

   > **Promoted from recommendation to requirement by the single-database ruling (§7.4).** Under three databases the bare names `app_rw` / `app_secrets` / `app_ro` were merely *unwise* — a cluster-level collision waiting for a neighbour. Under one database shared with two other products they are **ambiguous by construction**, because Condition 4 of §7.4 grants and revokes per product and a role called `app_rw` cannot be reasoned about in a `GRANT` statement that also names platform and AgentCore roles. The full role set is now nine: `helix_owner`, `helix_app_rw`, `helix_app_secrets`, `helix_app_ro`; `platform_owner`, `platform_app_rw`, `platform_secrets`, `platform_app_ro`; and `agentcore_app` (§7.4.1). All nine are created once, at Gate 2, from `psql`, before any table exists for them to hold rights over.
2. **Fail, do not adopt.** Replace the guard so that an existing role of that name is only accepted if it is safe, and otherwise aborts the migration:

```sql
DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT unnest(ARRAY['helix_app_rw','helix_app_secrets','helix_app_ro']) AS n LOOP
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r.n) THEN
      IF EXISTS (SELECT 1 FROM pg_roles
                 WHERE rolname = r.n AND (rolbypassrls OR rolsuper)) THEN
        RAISE EXCEPTION
          'role % already exists with BYPASSRLS or SUPERUSER; refusing to adopt it', r.n
          USING ERRCODE = '42501';
      END IF;
    ELSE
      EXECUTE format('CREATE ROLE %I LOGIN NOBYPASSRLS', r.n);
    END IF;
  END LOOP;
END $$;
```

3. **Create the roles with plain SQL from `psql`**, never through a cloud console, API or CLI, and never as a member of `azure_pg_admin` or `neon_superuser`.
4. **Assert at application startup**, not only in CI, that the connected role has `rolbypassrls = false`, `rolsuper = false`, and owns no relation in schema `helix`. Refuse to serve if it does not.

---

## 6 · Extensions, pgvector 0.8, and the Azure allowlist as a dated prerequisite

`00_conventions.sql:11–16` creates six extensions unconditionally:

```sql
CREATE EXTENSION IF NOT EXISTS pgcrypto;      -- gen_random_uuid(), digest()
CREATE EXTENSION IF NOT EXISTS citext;        -- case-insensitive natural keys
CREATE EXTENSION IF NOT EXISTS ltree;         -- scope_path (Doc 01 §3.4)
CREATE EXTENSION IF NOT EXISTS vector;        -- pgvector (Doc 11 §3.4)
CREATE EXTENSION IF NOT EXISTS btree_gin;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
```

Each is load-bearing, not decorative:

- **pgcrypto** — every primary key default (`gen_random_uuid()`) and the ledger hash chain (`digest(…, 'sha256')` via `app_digest_json`).
- **citext** — `organizations.slug`, `context_products.key` and every other case-insensitive natural key.
- **ltree** — `scope_path` on eight-plus tables. A role binding applies when its `scope_path` is a *prefix* of the resource's path; `02_identity_approvals_secrets.sql` calls that single column "the whole inheritance model". Without ltree, RBAC does not work.
- **vector (pgvector)** — `concept_embeddings.embedding vector(1536)`.
- **btree_gin, pg_trgm** — composite and fuzzy indexes across the graph and Atlas surfaces.

**Extensions are database-wide objects.** They are not schema-scoped, so installing them touches the whole database, not just `helix`.

> **What the single-database ruling changes here, and it cuts both ways.** Under three databases this sentence was a warning that `CREATE EXTENSION` had to be issued separately in `helix` and in `platform`. **Under one database it becomes a simplification: all six extensions are installed exactly once, in `agentcore`, and both new products inherit them.** INFRA-P0-02 below shrinks from two `CREATE EXTENSION` passes to one. **And it becomes a cost, which §7.4's ledger carries: those six extensions are now inside AgentCore's blast radius.** AgentCore installs zero extensions today — a grep for `CREATE EXTENSION` across its 188 Alembic revisions returns nothing — so this is a change to a production database that AgentCore neither needs nor benefits from. `01_As_Is_Baseline.md` §729 cited exactly this as an argument for a separate server. That argument was not refuted; it was overruled. Record it as accepted.

### 6.1 pgvector 0.8 is a hard floor

`concept_embeddings` is `PARTITION BY HASH (lake_id)` with `MODULUS 32`, each partition getting its own HNSW index (`vector_cosine_ops`, `m = 16`, `ef_construction = 64`) generated in a `DO` loop at `05_graph_and_atlas.sql:274–290`. The table comment states the constraint:

> "NOTE on RLS + ANN: the tenant predicate is applied AFTER the index scan, so a low `ef_search` can return a page of rows that all filter away. Set `hnsw.iterative_scan = relaxed_order` (pgvector 0.8+) on the retrieval path, and rely on hash-partition pruning by `lake_id` to keep the candidate set honest."

This is not a tuning note. Without `hnsw.iterative_scan`, an ANN query in a tenant with a small share of a partition can return **zero rows while relevant rows exist**, because the index scan returns k candidates and RLS filters all of them away. The failure is silent and looks like "the search found nothing". `hnsw.iterative_scan` was introduced in pgvector 0.8.0. **Verify the deployed minor version before committing to the retrieval design** — it is not enough that `vector` is available.

### 6.2 The Azure change window

On Azure Database for PostgreSQL Flexible Server, extensions must be allowlisted in the `azure.extensions` server parameter before `CREATE EXTENSION` will succeed. `vector` and `ltree` in particular require this. That is a **server-parameter change on the server AgentCore runs on**, potentially requiring a restart, and AgentCore installs zero extensions today (a grep for `CREATE EXTENSION` across its 188 Alembic revisions returns nothing — its vectors live in Pinecone via a separate service).

Treat this as a named infrastructure prerequisite with an owner and a date:

> **INFRA-P0-02 · `azure.extensions` allowlist change.** Add `vector, ltree, citext, pgcrypto, btree_gin, pg_trgm` to `azure.extensions` on the Flexible Server AgentCore runs on. Confirm the deployed pgvector version is ≥ 0.8. **Under the single-database ruling this is one *server*-parameter change and one `CREATE EXTENSION` pass, issued in the `agentcore` database, covering all three products** — the earlier requirement to issue it separately in `helix` and `platform` is withdrawn with those databases. `postgres_fdw` is deliberately **not** on this list and must not be added — see §7.4. Requires a change window agreed with the AgentCore platform team; assume a restart. Blocks every Helix and every control-plane migration. Owner: infrastructure lead. **Raise first; it is the item with external lead time.** This is **Gate 1** in §7.4's migration path, filed at the same time Gate 0 starts.

The escape hatch that used to sit here — *"if the change cannot be made on AgentCore's server, Helix needs its own server"* — **is closed by the single-database ruling.** There is no longer a separate server to fall back to and no separate database to install into: Helix runs in `agentcore` or it does not run. That makes the change-advisory conversation materially different from the one already filed, and materially harder to abandon. **If `ltree` is refused, the fallback is not a second server, it is the degradation named in §7.6: `scope_path` becomes `text` with `text_pattern_ops` and prefix `LIKE`, identical client API, different index characteristics.** If `vector` is refused, there is no fallback at all — `helix_concept_embeddings` is `vector(1536)` by design ruling and there is no second store. **Probe the server before Gate 1, not during it.**

---

## 7 · One database, three namespaces, three lineages, and an Alembic port

The client requirement reads "reuse shared infrastructure (PostgreSQL + Alembic)". For the schema this is a category error, and the plan should say so plainly. **The client has now ruled that the infrastructure is reused all the way down: one database, not three.** That ruling does not make the category error go away — three lineages, three metadata registries and three ownership models still exist — but it changes where the boundary between them is drawn and what holds it in place.

*This section has been rewritten twice. It was two topics — the Alembic port and a two-database topology. Under [07](07_Platform_Control_Plane.md) it became a three-database topology. It is now: the port (§7.1–§7.2), the naming standard that replaces schema qualification (§7.3), the single-database topology and its four mandatory conditions (§7.4), the unresolved account-privilege blocker (§7.4.1), the catalogue unification that the single database unlocked (§7.5), the control-plane namespace (§7.6), three Alembic lineages in one database (§7.7), and what became of the L2 projection tables (§7.8).*

### 7.1 What is actually being asked

The Helix pack is **5,383 lines of hand-written DDL across eight files, with no ORM, no SQLAlchemy models, no revision graph and no downgrade path**. Its migration-state mechanism is its own table, `helix.schema_migrations` (`01_global_control_plane.sql:114–121`), carrying `id`, `checksum`, `applied_at`, `applied_by`, `duration_ms` and `platform_version`, with the rule that a checksum mismatch against the shipped migration set is a **hard startup failure**, not a warning.

AgentCore's migration stack is 188 Alembic revision files over SQLModel 0.0.22 with one current head, four bases, 39 merge revisions and three branch labels.

These are not two configurations of one thing. Converting the DDL pack into an Alembic baseline revision means:

- Deciding whether Helix keeps raw SQL inside `op.execute()` (fastest, preserves every comment and CHECK verbatim, gives up autogenerate) or authors SQLAlchemy `Table`/model definitions for all 189 tables (slowest, gives autogenerate and typed models, risks silently dropping constraints the ORM cannot express — the column-privilege split on `secret_versions`, the six triggers, the partition DDL and the `DO` loops all fall in that category).
- Reconciling two migration-state mechanisms. `helix.schema_migrations` with checksum enforcement and `alembic_version_helix` are both migration ledgers. Running both is defensible — Alembic drives the DDL, `schema_migrations` records what a *release* applied and enforces the checksum — but the relationship must be designed, not stumbled into.
- Writing the partition-provisioning path. `app_ensure_partitions()` and the 32-way `DO` loop for `concept_embeddings` are not Alembic-shaped. They need a home.

**Recommendation: raw SQL inside `op.execute()` for the baseline revision, ORM models authored separately for the application layer, and no reliance on autogenerate for Helix at any point.** Autogenerate over a schema this constraint-heavy produces revisions that quietly drop what it cannot see.

**Budget: 8–12 engineer-days** for the baseline revision including the five defect fixes, the three missing columns, the role rename, the partition-provisioning path and a clean load-and-verify cycle. That is a first-class line item and it does not exist in `Overall_Project_Dev_Plan.xlsx`.

### 7.2 The seven configuration facts that keep AgentCore safe

AgentCore's migration runner is actively hostile to a co-tenant. This is not a criticism of it — it is a single-application design doing sensible things — but it is verified behaviour and it dictates the configuration. *A sixth row was added when the constraint on AgentCore's schema lifted, turning its boot sequence from somebody else's problem into this programme's most dangerous mechanism. **A seventh is added now by the single-database ruling, and it is the one that halts production: AgentCore sets no `include_object` at all while calling `command.check()` at boot.** Under three databases that absence was survivable, because AgentCore's reflection could not reach another database. Under one database it is the difference between a running estate and a `RuntimeError` on the next pod restart.*

| AgentCore behaviour | Evidence | Consequence |
|---|---|---|
| On **every** boot, opens a raw sync engine, reads all of `alembic_version`, and `DELETE`s any `version_num` not in its own `ScriptDirectory.walk_revisions()` | `services/database/service.py:326–350` | A Helix revision row in a table named `alembic_version` reachable on AgentCore's `search_path` is deleted silently, with only a `logger.warning`. |
| On a `CommandError` containing `"overlaps with other requested revisions"` or `"Can't locate revision identified by"`, executes `DROP TABLE alembic_version` and re-runs | `services/database/utils.py:41–54` | Total loss of migration state for both products. Also: adding, renaming or deleting a file under `agentcore/alembic/versions/` is what produces the second string. **Treat that directory as immutable.** |
| Targets the **plural** `heads` in both upgrade and stamp | `service.py:240, 252, 289, 296, 369, 375` | Branch labels alone are not protection — any foreign head visible in the same version table gets executed or stamped by AgentCore's boot. |
| Wraps every migration in `SET LOCAL lock_timeout = '60s'` then `pg_advisory_xact_lock(112233)` | `alembic/env.py:93–95`, verified | Reusing lock id 112233 means a slow Helix migration can time out an AgentCore deployment. **Under one database this is no longer hypothetical: advisory-lock keys carry the database OID, so all three lineages now share one keyspace and a collision is live rather than latent (§7.7).** |
| **Sets no `include_object` at all** — verified: neither the offline `context.configure` nor `_do_run_migrations` passes one — while calling `command.check(alembic_cfg)` at boot and raising `RuntimeError("There's a mismatch between the models and the database.")` on `AutogenerateDiffsDetected` | `alembic/env.py` (absence); `services/database/service.py:284, 301, 360` | **The single most dangerous consequence of the single-database ruling.** On the first boot after any `helix_` or `platform_` table exists, `command.check` sees 115 tables that are not in `SQLModel.metadata`, reports them as diffs, and **halts AgentCore's startup**. The same absence makes `alembic revision --autogenerate` write `op.drop_table(...)` for every foreign table. This is Condition 2 of §7.4 and it is why the filter ships **alone, first, and soaks in production** before anything else in this programme starts. |
| `_delete_org_scoped_rows` builds `[table for table in SQLModel.metadata.sorted_tables if "org_id" in table.c]` and issues `delete(table).where(table.c.org_id == org_id)` per table | `services/auth/hard_delete.py:18–23` | If Helix models ever land in the same process and therefore the same global `SQLModel.metadata`, an AgentCore organisation deletion destroys the matching Helix rows. |
| **Runs `create_all` BEFORE Alembic, and converts the resulting `DuplicateTable` into `command.stamp("heads")`** | `services/database/utils.py:16–58` calls `create_db_and_tables()` → `check_schema_health()` → `run_migrations()` in that order; `service.py:247–252` catches `DuplicateTable` and stamps; `service.py:285–296` has a bare `except` that stamps too | **A migration is marked applied without executing.** See §7.2.1. |

**Two corrections to earlier text in this set, both verified in source.** `hard_delete_organization` is **filtered** — it issues `delete(table).where(table.c.org_id == org_id)`, not a bare `DELETE`; any passage in this document set calling it "unfiltered" is wrong and this row replaces it. And `hard_delete.py` performs **three** runtime `SQLModel.metadata` scans, not one: `:19` on `org_id`, `:27` on `department_id`, and `:73` walking every table for foreign-key columns onto `user.id`. The blast-radius argument survives both corrections intact — a filtered delete against a *Helix* table still deletes Helix rows, and three scans are three chances to catch a table nobody intended.

### 7.2.1 The boot hazard, now that AgentCore's schema is changing

Under the old constraint this was somebody else's defect. It is now **this programme's single most dangerous mechanism**, because the target architecture adds AgentCore-side tables and adding a table is precisely the trigger condition. *07 §6.1 previously counted at least six such tables — a shadow-mismatch counter plus five `cp_*` projection caches. **§7.8 deletes the five projection caches, so the count falls and the hazard shrinks with it.** It does not disappear: the shadow-mismatch counter remains, expand-contract adds and drops AgentCore tables at the catalogue gates, and `create_all` fires on the first boot of any release that adds any table at all.*

The chain, in the order it fires:

1. `initialize_database` (`services/database/utils.py:16–58`) calls `create_db_and_tables()` **first**, then `check_schema_health()`, then `run_migrations()`.
2. `create_db_and_tables` issues `table.create(connection, checkfirst=True)` for every table in `SQLModel.metadata`. On the first boot of any release that adds a table, it creates that table — outside Alembic.
3. The revision that was supposed to create it then raises `DuplicateTable`.
4. `service.py:247–252` catches exactly that (`isinstance(exc.__cause__, DuplicateTable)`) and calls `command.stamp(alembic_cfg, "heads")`. `service.py:285–296`'s bare `except` does the same. **Every intervening revision is marked applied without running.**
5. `alembic check` is subsequently clean, because the *schema* is right. Only the *data step* is missing.

The consequence for a data-architecture reader is specific: **a migration in this programme may never carry a backfill**, because a backfill is exactly the part that silently does not run. Backfills are separate idempotent one-shot Jobs keyed on a watermark table, and the acceptance test is not "did `alembic_version` advance" but "did `alembic_version` advance **and** does the sentinel row the migration's data step writes exist".

The remedies belong to AgentCore and are specified in 07 §6.1 as Gate 0 items 0.1–0.3: one flag, `AGENTCORE_MANAGE_SCHEMA_ON_BOOT`, gating **both** `create_db_and_tables()` and `run_migrations()`; deletion of **both** `stamp("heads")` fallbacks in favour of a hard failure; migrations run from an init container, never from a request-serving process; and the `include_object` filter without which Phase 6's rename-before-drop rollback takes production down on the next pod restart. **Registered in the risk register at [06](06_Decisions_Risks_and_Open_Questions.md) as R31 and R32, both rated Critical.** Nothing in §11 below may start before they ship and soak in production. **One change of sequencing from the single-database ruling: the `include_object` filter is pulled *out* of this bundle and shipped first and alone, as §11 item −2.** It is a pure no-op while no `helix_` or `platform_` table exists, it is the lowest-risk change in the programme, and bundling it with the flag and the stamp-deletion — both of which change AgentCore's boot behaviour in observable ways — would make an incident ambiguous. **Ship the no-op alone, soak it, then ship the rest.**

The Helix Alembic configuration that follows is precise:

```ini
# helix/alembic.ini  — its own tree, never under agentcore/alembic/versions
script_location = helix/alembic
```

```python
# helix/alembic/env.py — the single-database form. Supersedes the
# schema-qualified block that stood here in the earlier edition.
def helix_include_object(obj, name, type_, reflected, compare_to):
    # Allow-list: Helix's table set is closed and prefixed by construction.
    target = name if type_ == "table" else getattr(getattr(obj, "table", None), "name", "")
    return target.startswith("helix_")

context.configure(
    connection=connection,
    target_metadata=helix_metadata,          # a private MetaData() on a SQLAlchemy 2.0
                                             # DeclarativeBase — NEVER sqlmodel.SQLModel.metadata
    version_table="alembic_version_helix",   # never "alembic_version"
    version_table_schema="public",           # explicit, so a future search_path change
                                             # cannot silently relocate the version table
    include_schemas=False,
    include_object=helix_include_object,
    compare_type=True,
)
connection.execute(text("SET LOCAL lock_timeout = '60s'"))
connection.execute(text("SELECT pg_advisory_xact_lock(880412)"))   # NOT 112233, NOT 770311
```

*Two changes from the earlier edition of this block, and one that stayed.* **Changed:** `version_table_schema` moves from `"helix"` to `"public"` and `include_schemas` from `True` to `False`, because there is no `helix` schema any more; and `include_object` changes from a schema test to a **prefix allow-list**, which is the polarity that is correct for a closed, prefixed table set. `lock_timeout` is aligned to the `60s` AgentCore already uses at `env.py:94` rather than the `120s` proposed earlier — one number across three lineages is easier to reason about at two in the morning than three. **Unchanged:** the lock id. It was `884411` in the first draft, was aligned to **`880412`** to match [07 §2.1](07_Platform_Control_Plane.md), and stays there; the control plane holds `770311`, AgentCore `112233`. **What did change is the force of the rule: three distinct ids were defence in depth under three databases and are a hard requirement under one (§7.7).**

Enforce a single-head policy in Helix CI (`alembic heads` must print exactly one line) and never implement a stamp-on-failure fallback — fail the deploy loudly instead. **That last clause is no longer merely prudent advice: it is the exact defect §7.2.1 describes in AgentCore, and copying it would reproduce silent data loss in Helix.**

### 7.3 The naming standard — prefix everything

*This section was called "Schema-qualify everything" and instructed the reader to write `helix.concepts` everywhere. **That instruction is superseded by the single-database ruling of §7.4.** The hazard it described was real and is unchanged; only the mechanism that defends against it has changed, from a schema qualifier to a name prefix. The second of its two guards — the `include_object` callback in AgentCore's `env.py` — survives, is promoted from "defensive" to load-bearing-forever, and changes shape from a schema test to a prefix deny-list.*

**Why prefixes rather than PostgreSQL schemas, since schemas are the more natural mechanism.** They would have been chosen on a green field. They are not available here, and the reason is the same reason AgentCore's 69 tables are not renamed: AgentCore's tables are in `public`, all 188 of its revisions call `op.batch_alter_table(..., schema=None)`, and `01_As_Is_Baseline.md:173` records that no non-`public` schema is used anywhere in its codebase and that `search_path` is never manipulated. Moving AgentCore into a schema is the 69-table migration by another route. And mixing the two — one product in a schema, two in `public` — produces a filter that has to reason about schema *and* name, which is a filter nobody will get right twice. **One mechanism, used consistently.**

**The standard, and it reaches further than tables.** `public` is a single namespace for functions, composite types, domains, enums and sequences as well as relations, and all of them collide.

| Object kind | AgentCore | Platform | Helix |
|---|---|---|---|
| Tables | *no prefix* — existing 69 and all future | `platform_<name>` | `helix_<name>` |
| Functions | *no prefix* | `platform_current_org()`, `platform_apply_tenancy()` | `helix_current_org()`, `helix_apply_tenancy()`, `helix_make_immutable()`, `helix_touch_updated_at()`, `helix_refuse_mutation()` |
| Domains / enums | 22 native enum types, unprefixed (existing) | `platform_<name>_t` | `helix_data_class_t`, `helix_stage_t`, and the other seven |
| Indexes / sequences | derived | derived | derived — PostgreSQL names them from the table, so they inherit the prefix automatically and the pack's `CREATE INDEX ON tbl (…)` form is safe unchanged |
| Extensions | **shared** — installed once in `agentcore`, all six (§6) | | |

All five Helix helper functions are defined unqualified at `00_conventions.sql:65–141` and every one of them is renamed. **This is a mechanical, scripted rewrite of `helixdocx\helixdocx\schema\*.sql`, and it costs almost nothing precisely because Helix has no production data — it is a pre-production DDL rewrite, not a migration.** Verify it with a CI check that no `CREATE TABLE`, `CREATE FUNCTION` or `CREATE DOMAIN` in the pack lacks its prefix, and that all thirteen composite foreign keys re-target the prefixed parent.

**Why AgentCore's 69 tables keep their unprefixed names.** Renaming them is a 69-`ALTER TABLE RENAME` migration against a live production database, and the rename is the smallest part of it: 188 existing revisions reference the old names, roughly 66 foreign-key columns point at `user.id` alone, `services/auth/hard_delete.py` builds its delete list from a runtime `SQLModel.metadata` scan, and every `__tablename__` and every raw-SQL string in the backend and in six microservices would have to move in the same deploy. The benefit is cosmetic symmetry; the cost is a high-risk migration on a live system. **We do not do it.** The resulting asymmetry — one namespace expressed as "everything that is not prefixed" — is deliberate and load-bearing: it is what makes AgentCore's filter a **deny-list** rather than an allow-list, and therefore what means every future AgentCore table is included automatically with no filter edit. **New AgentCore tables also take no prefix**, and must instead be appended to the checked-in table list that replaces `hard_delete.py`'s runtime metadata scan (§7.2.1, item −1) — that list becomes the only human-maintained enumeration of AgentCore's tables.

**The guard that survives, and is now permanent.** The `include_object` callback in `agentcore/alembic/env.py` was proposed here as a five-line defensive PR. It is now **Condition 2 of §7.4**, it is a deny-list on `("helix_", "platform_")` plus the two foreign version tables, it must be passed in **both** `run_migrations_offline()` and `_do_run_migrations()` because the file configures each separately, and **it is load-bearing forever**: delete it and AgentCore refuses to boot on the next restart. It still protects AgentCore rather than Helix, which remains the right way to ask for it. **Get it merged, and soaked in production, before the first `helix_` or `platform_` table exists.** The belt that used to accompany it — *"schema `cp` lives in a different database, so AgentCore's reflection cannot reach it at all"* — **is gone. There is no belt now. `include_object` is the whole trousers.**

### 7.4 Database topology — ONE database, three table namespaces

> **This section replaces, in full, the three-database topology that stood here.** The earlier text ruled on `platform`, `agentcore` and `helix` as three databases on one General Purpose Azure Flexible Server, and derived from that ruling the catalogue split (§7.5) and the L2 projection tables (§7.8). **The client has decided otherwise:** *"Ok. Then I will proceed with 1 DB only. Please update all docs accordingly with this approach now."* The three-database reasoning is not deleted from the record — it appears throughout 00, 01, 02 and 07 and each occurrence is marked superseded with a pointer to the governing design — and it is not disowned. It was sound. It is now paid for differently, and §7.4.2 is that bill.

**There is one PostgreSQL database and its name is `agentcore`.** It already exists, it is General Purpose Azure Database for PostgreSQL Flexible Server, and it is the database AgentCore runs against in production today — `scripts/keyvault_master.env:6` sets `agentcore-shared-postgres-url` to `postgresql+psycopg://postgres:***@localhost:5432/agentcore`. **We do not create a new database and we do not rename this one.** Renaming would require every connection string, every Key Vault secret, every pipeline variable and a restart across the estate, in exchange for a nicer noun. The database keeps the name of the product that got there first. Prose may call it *the shared database*; where a literal name is needed, write `agentcore`.

Namespacing is **by table-name prefix inside `public`**, never by PostgreSQL schema (§7.3 gives the reasoning and the full standard).

| Product | Namespace | Tables | RLS | Owner role | Lineage |
|---|---|---:|---|---|---|
| AgentCore | *no prefix* — existing names | 69 physical (61 with an explicit `__tablename__`) | none anywhere | `agentcore_app` (§7.4.1) | `alembic_version`, lock `112233` |
| Platform control plane | `platform_` | 51 → **54** after §7.5 | `FORCE` from day one on every tenant table | `platform_owner` | `alembic_version_platform`, lock `770311` |
| Helix | `helix_` | 64 → **61** after §7.5 | `FORCE` on every tenant table | `helix_owner` | `alembic_version_helix`, lock `880412` |

**The table counts are unchanged by this decision and must not be quoted from a stale figure.** 51 platform + 64 helix + ~70 agentcore ≈ 185 was, and remains, the count of *tables* — the same tables now live in one database under three prefixes rather than in three databases. What *does* change the count is §7.5's catalogue unification, which removes the second physical copy of each catalogue: platform 51 → 54, Helix 64 → 61, AgentCore ~70 → ~67, total ≈ **182**. **Recount at the gate where the platform lineage first runs, rather than restating either figure from memory.**

```
  ONE Azure Database for PostgreSQL Flexible Server
  General Purpose tier · built-in PgBouncer · transaction mode · 6432
  ═════════════════════════════════════════════════════════════════════════════
  ┌───────────────────────────────────────────────────────────────────────────┐
  │ DATABASE  agentcore        SCHEMA  public                                  │
  │                                                                            │
  │ ┌─── no prefix ─────────┐ ┌─── platform_ ────────┐ ┌─── helix_ ──────────┐ │
  │ │ user · organization   │ │ platform_orgs        │ │ helix_lakes         │ │
  │ │ department · agent    │ │ platform_persons     │ │ helix_concepts      │ │
  │ │ flow · folder · file  │ │ platform_workspaces  │ │ helix_concept_edges │ │
  │ │ knowledge_base        │ │ platform_role_       │ │ helix_concept_      │ │
  │ │ guardrail_catalogue   │ │   bindings           │ │   embeddings (×32)  │ │
  │ │ 22 native enum types  │ │ platform_sessions    │ │ helix_ledger_entries│ │
  │ │                       │ │ platform_secrets     │ │ helix_gateway_reqs  │ │
  │ │ 69 tables, no RLS     │ │ platform_catalogue_  │ │ 9 text domains      │ │
  │ │                       │ │   entries            │ │ FORCE RLS, tenant   │ │
  │ │ owner agentcore_app   │ │ platform_model_      │ │   tables            │ │
  │ │ alembic_version       │ │   registry      ◄────┼─┼── 13 composite FKs  │ │
  │ │ adv. lock 112233      │ │ platform_mcp_servers │ │    resolve NATIVELY │ │
  │ │        │              │ │ platform_connections │ │                     │ │
  │ │        └── 14th FK ───┼─┼──►                   │ │ owner helix_owner   │ │
  │ │  guardrail_catalogue  │ │ FORCE RLS from day 1 │ │ alembic_version_    │ │
  │ │   .model_registry_id  │ │ owner platform_owner │ │   helix             │ │
  │ │                       │ │ alembic_version_     │ │ adv. lock 880412    │ │
  │ │                       │ │   platform           │ │                     │ │
  │ │                       │ │ adv. lock 770311     │ │                     │ │
  │ └───────────────────────┘ └──────────────────────┘ └─────────────────────┘ │
  │                                                                            │
  │  SHARED, once, by all three: pgcrypto · citext · ltree · vector ·           │
  │  btree_gin · pg_trgm   ·   one max_connections   ·   one WAL   ·            │
  │  one buffer pool   ·   ONE point-in-time-recovery timeline                  │
  └───────────────────────────────────────────────────────────────────────────┘

  Cross-namespace JOINs and FOREIGN KEYs are now NATIVE and enforced.
  postgres_fdw remains PROHIBITED — the single database removes the reason
  anyone would want it and does not soften the ban.
```

#### 7.4.1 The four conditions

**All four are mandatory. All four are CI-tested. Any one of them missing is a production incident, not a code-review comment.** They exist because AgentCore's migration runner is actively hostile to a co-tenant (§7.2), and under one database it now has a co-tenant.

**Condition 1 · Separate version tables.** AgentCore keeps `alembic_version` — the Alembic default, **no code change**, which is the whole point of leaving it alone. Platform uses `alembic_version_platform` and Helix `alembic_version_helix`, set via `context.configure(version_table=…)` with `version_table_schema="public"` explicit in all three. Two verified AgentCore behaviours make this non-negotiable, both already tabulated in §7.2: `services/database/service.py:340–345` opens a raw synchronous connection, reads every row of `alembic_version`, and `DELETE`s any `version_num` not present in AgentCore's own `ScriptDirectory` — committed immediately, on every boot; and `services/database/utils.py:53` executes `DROP TABLE alembic_version` outright as an error-recovery path. Both statements name `alembic_version` as a **literal**, so both remain correct and harmless once the other two lineages are elsewhere.

**Condition 2 · `include_object` filters in all three `env.py` files. This is the critical one.** AgentCore sets none today — verified, the file has none — and calls `command.check(alembic_cfg)` at boot, raising `RuntimeError` on `AutogenerateDiffsDetected`. Without a filter, the first boot after any foreign table exists **halts AgentCore's startup**, and `--autogenerate` writes `op.drop_table(...)` for every foreign table.

```python
# agentcore/alembic/env.py — a DENY-list, because AgentCore's table set is
# open and unprefixed. Future AgentCore tables need no filter edit.
_FOREIGN_PREFIXES = ("helix_", "platform_")
_FOREIGN_VERSION_TABLES = {"alembic_version_platform", "alembic_version_helix"}

def agentcore_include_object(obj, name, type_, reflected, compare_to):
    target = name if type_ == "table" else getattr(getattr(obj, "table", None), "name", "")
    if target in _FOREIGN_VERSION_TABLES:
        return False
    return not target.startswith(_FOREIGN_PREFIXES)
```

It must be passed in **both** `run_migrations_offline()` and `_do_run_migrations()`, which the file configures separately. Helix and platform use **allow-lists** on their own prefix (§7.2's code block) — the correct polarity for a closed, prefixed table set.

**Condition 2 does not cover `create_all`, and this pairing must be stated wherever either condition is described.** `services/database/utils.py:23–25` calls `create_db_and_tables_with_retry()` **before** migrations run, and `service.py:418`'s `_create_db_and_tables` issues `SQLModel.metadata.create_all`. `include_object` is an Alembic hook; it has no effect on `create_all` whatsoever. **The only defence there is Condition 3.** A reader who implements Condition 2 and believes they are covered is wrong.

**Condition 3 · Separate processes with separate `MetaData()`.** Helix and platform must never touch `sqlmodel.SQLModel.metadata` — it is a process-global registry and `_create_db_and_tables` iterates all of it. Each declares its own `MetaData(naming_convention=…)` on a SQLAlchemy 2.0 `DeclarativeBase`. **`sqlmodel` is forbidden as a dependency of the `helix` and `platform` packages — absent from their `pyproject.toml`, not merely unused.** Separate processes are already the shape of the plan: AgentCore on 7860, platform on 8007, Helix on 8100–8104, distinct containers, distinct database logins. This condition is also what finally closes the `hard_delete.py` blast-radius hazard tabulated in §7.2: three runtime `SQLModel.metadata` scans cannot reach a table that was never registered in that metadata.

**Condition 4 · Per-product `GRANT`/`REVOKE`.** The Helix pack already has the right shape at `00_conventions.sql:29–104` — four roles, non-owning and `NOBYPASSRLS`, and `app_apply_tenancy()` applying `ENABLE` + `FORCE` and a `tenant_isolation` policy before granting. All of that survives; the role names are namespaced per §5 and the revoke is new:

```sql
REVOKE CREATE ON SCHEMA public FROM PUBLIC;   -- easily forgotten on clusters
                                              -- upgraded in place from pre-15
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

`helix_reconcile_grants()` is the same over `helix\_%`. `agentcore_reconcile_grants()` iterates **the checked-in AgentCore table list, not `pg_tables`**, because "everything unprefixed" would sweep in anything an operator left behind. **Each lineage's final migration step calls its own reconciler — grants are part of the migration, not a runbook step.** Add `ALTER DEFAULT PRIVILEGES FOR ROLE helix_owner IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO helix_app_rw` as well: default privileges are per-grantor and `helix_owner` only ever creates `helix_` tables, so it is exact. It does not revoke retroactively, which is why the reconciler exists too.

**The reconciler is an honest improvement on "discipline", not a replacement for structural enforcement.** It converts *"somebody must remember to write the GRANT"* into *"the migration writes it, and CI fails if it did not"*. **It does not stop a privileged account reading across the boundary.** Say it that way, every time.

#### 7.4.2 The honest cost ledger

These are decisions taken with eyes open. They are not risks that were argued away, and no passage in this document set may present them as mitigated.

**The tenancy boundary between products is now maintained by GRANT discipline plus three migration filters, not enforced structurally by PostgreSQL.** Under three databases, a connection to `agentcore` simply could not name a `helix` table; the boundary was a property of the server. It is now a property of a privilege table and three Python functions, both editable by anyone with commit access or a `psql` prompt.

**Every new table needs its revoke.** The reconciler makes this automatic *within a migration* and CI makes its absence loud. A table created outside a migration — by a hotfix, by an operator, by `create_all` — is granted by default privileges or by nothing, and in neither case by review.

**The three filters are load-bearing forever, and they fail differently.** Delete AgentCore's and production refuses to boot on the next restart: `command.check` → `RuntimeError`, **loud**. Delete Helix's or platform's and the next `--autogenerate` writes `drop_table` for every foreign table; whether that reaches production depends on whether a human reads the generated script. **Quiet, and catastrophic.** §8's `test_autogenerate_emits_no_foreign_drop` exists specifically for the quiet one.

**Blast radius now spans all three products.** One bad migration, one `DROP SCHEMA public CASCADE`, one disk-full, one connection-limit exhaustion takes down all three.

**Point-in-time recovery is now all-or-nothing, and this is the single most severe operational consequence of the decision.** You cannot restore Helix to Tuesday without restoring AgentCore to Tuesday. A Helix data-corruption incident that would previously have been recovered by a PITR on one database now requires either a full-estate rollback, taking AgentCore's production transactions with it, or a filtered logical restore into a scratch database followed by a hand-written merge. **Neither is a runbook anybody has written.** This line belongs in every passage of this document set that discusses backups, and it belongs in the Helix Ledger's retention argument at §9, where a WORM tier on Helix-only blob storage remains the only recovery mechanism that is genuinely Helix-scoped.

**Connection budget is now shared against one `max_connections`.** AgentCore's pool (`pool_size=20 + max_overflow=30` per worker at `(cpu_count()*2)+1` workers) plus the control plane plus five Helix services. **The arithmetic must be done against the actual tier before the platform lineage runs. It is not done here, because the tier and the configured `max_connections` are unverified — and inventing a number would be worse than admitting the gap.** See Open questions.

**Six PostgreSQL extensions now live in AgentCore's database** (§6). `vector` and `ltree` need an `azure.extensions` allowlist change *and* a `CREATE EXTENSION` inside the database AgentCore runs in. AgentCore installs zero extensions today. `01_As_Is_Baseline.md` §729 cited exactly this as an argument for a separate server. **Accepted.**

**A future move of Helix to its own server is now a filtered export, not a `pg_dump`.** `pg_dump -t 'helix_*'`, plus a prefix-strip rename, plus a re-creation of the roles — **and, because of §7.5, plus the severing and reimplementation of the three catalogue foreign keys that unification made native.** Unifying the catalogues buys simplicity now and costs separability later. **Both halves of that sentence must appear together wherever §7.5 is cited.**

**`postgres_fdw` remains prohibited, and the single database does not soften the ban.** It removes the reason anyone would want it — cross-namespace joins are now native — but the objection is unchanged: a foreign server needs a mapped login, that login is a real role on the target, and every RLS policy on the far side is evaluated against *it* rather than the calling session's `app.org_id`. A foreign-data wrapper turns the tenancy boundary into a credential somebody configured once. **Keep it in §5's startup assertions and in §8's suite: zero rows in `pg_foreign_server` and `pg_foreign_table`.**

#### 7.4.3 STILL BLOCKING · what account AgentCore connects as

**Unanswered, and the single-database decision has converted it from a latent concern into a live gate.** If AgentCore connects as the Azure Flexible Server admin, it is a member of `azure_pg_admin`, and **Condition 4 does not hold**: an administrative account with `CREATEROLE` can grant itself membership of `helix_owner` and read everything in the database, and a `BYPASSRLS` or superuser account voids `FORCE ROW LEVEL SECURITY` on every `helix_` and `platform_` table while every policy still appears to exist and every `\d+` still looks correct. **Under three databases this was survivable — an admin on `agentcore` was still outside `helix`. Under one database it is not.**

The only checked-in evidence points the wrong way: `scripts/keyvault_master.env:6` gives `postgresql+psycopg://postgres:***@localhost:5432/agentcore` — username `postgres`. That is a localhost value and may not be the production string, but it is the only artefact in the repository and it names the superuser.

**Every passage in this document set that asserts the tenancy contract carries this caveat until the answer is obtained.** It is answered by one query against the production server, not by inference:

```sql
SELECT r.rolname, r.rolsuper, r.rolbypassrls, r.rolcreaterole, r.rolcreatedb,
       pg_has_role(r.rolname, 'azure_pg_admin', 'member') AS is_azure_pg_admin
FROM pg_roles r WHERE r.rolname = current_user;
```

**Remediation, if the answer is what the evidence suggests.** Create `agentcore_app` as `LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEROLE NOCREATEDB`, transfer ownership of the 69 existing tables to it, and repoint the connection string. AgentCore runs `create_all` and `alembic upgrade heads` from inside the request-serving process, so `agentcore_app` necessarily holds `CREATE ON SCHEMA public` — it can create tables and it owns what it creates. **That is contained:** an owner is exempt only from policies on tables *it* owns, and every `helix_`/`platform_` table is owned by the other products' owners and carries `FORCE`. The residual hole is that `agentcore_app` could create a table *named* `helix_something` and confuse the filters. Close it with an event trigger:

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

**This is the one place where the boundary regains a structural enforcement mechanism, and it is worth being precise about what it guards: namespace *ownership*, not *reads*.** Nothing that asserts tenancy may ship before this question is answered.

### 7.5 The catalogue ruling — RE-EXAMINED AND REVERSED. The catalogues are physically unified.

> **Ruling: the catalogues ARE now physically unified, into `platform_model_registry`, `platform_mcp_servers` and `platform_connections`. The "each product keeps its own physical serving row" ruling that stood in this section, and in 07 §3.3, is superseded. The single-database decision of §7.4 is what unlocked it — say so explicitly wherever this is cited, because a reader who remembers the old text needs to know the evidence did not change, the topology did.**

**The evidence that produced the old ruling was correct, and all fourteen constraints were re-verified by opening the files. The count and the polarity below are accurate and are not edited.** What changed is a single fact about the world: **every one of those fourteen constraints was severed by a *database* boundary, and not one of them is severed by a *name prefix*.** PostgreSQL enforces foreign keys freely within a database; the parent's name is irrelevant to the enforcement. The entire load-bearing argument of this section was cross-database reach, and cross-database reach is no longer the situation.

**The measurement, re-verified.** I grepped the shipped schema pack for foreign keys onto the three Helix catalogue tables and read every hit:

```
$ grep -n "REFERENCES connections\|REFERENCES model_registry_entries\|REFERENCES mcp_servers" \
        03_connect_and_pulse.sql 04_lifecycle_and_promotion.sql \
        06_consumption_hub_marketplace_autopilot.sql

03_connect_and_pulse.sql:108   FK (org_id, connection_id) → connections (org_id, id) ON DELETE CASCADE
03_connect_and_pulse.sql:159   …                                                    ON DELETE CASCADE
03_connect_and_pulse.sql:183   …                                                    ON DELETE CASCADE
03_connect_and_pulse.sql:207   …                                                    ON DELETE CASCADE
03_connect_and_pulse.sql:236   …                                                    ON DELETE CASCADE
03_connect_and_pulse.sql:273   …                                                    ON DELETE CASCADE
03_connect_and_pulse.sql:349   …                                                    ON DELETE CASCADE
03_connect_and_pulse.sql:373   …                                                    ON DELETE CASCADE
03_connect_and_pulse.sql:396   …                                                    ON DELETE CASCADE
03_connect_and_pulse.sql:414   …                                                    ON DELETE CASCADE
04_lifecycle_and_promotion.sql:126  instance_source_bindings → connections (org_id, id)
06_…autopilot.sql:393               task_slot_mappings → model_registry_entries (org_id, id)
06_…autopilot.sql:592               … → mcp_servers (org_id, id) ON DELETE CASCADE
```

Thirteen in Helix. AgentCore supplies a fourteenth: `guardrail_catalogue.model_registry_id` is declared `foreign_key="model_registry.id"` at `services/database/models/guardrail_catalogue/model.py:34`, and a dedicated revision exists to restore it (`alembic/versions/g9h0i1j2k3l4_restore_guardrail_model_registry_id.py`), so it is a deliberate, defended relationship rather than an accident.

**One precision worth carrying, and it is why the old ruling was right at the time.** Eleven of the fourteen are `ON DELETE CASCADE` — the ten Context Pulse tables and the MCP grant. The other three (`instance_source_bindings`, `task_slot_mappings`, and AgentCore's nullable `guardrail_catalogue.model_registry_id`) are plain foreign keys with default `NO ACTION`. Under three databases the cascading eleven would have been **orphaned** by a physical move — CDC slots, capture watermarks, change events and sync runs left behind with nothing to delete them — while the restricting three would have lost the guarantee that *stops* you deleting a model still bound to a live task slot. A move lost garbage collection in one direction and a safety interlock in the other, and a trigger-plus-application-check reimplementation of fourteen constraints is not referential integrity, it is fourteen new bugs. **All of that reasoning stands as written. It simply no longer applies, because there is no longer a boundary for the constraints to cross.**

**The unified design.** One physical table per catalogue object, in the platform namespace, carrying *both* uniqueness shapes so that both products' existing foreign-key styles resolve natively without either product changing its FK style:

```sql
CREATE TABLE platform_model_registry (
  id       uuid PRIMARY KEY DEFAULT gen_random_uuid(),   -- AgentCore's plain FK target
  org_id   uuid NOT NULL,
  ...                                                     -- governed columns, Helix shape
  UNIQUE (org_id, id)                                     -- Helix's composite FK target
);
```

`platform_mcp_servers` and `platform_connections` follow the same pattern. Helix's thirteen constraints re-point at `platform_connections (org_id, id)`, `platform_model_registry (org_id, id)` and `platform_mcp_servers (org_id, id)` — same columns, same cascade semantics, same enforcement, enforced by PostgreSQL and not by us. AgentCore's `guardrail_catalogue.model_registry_id` re-points at `platform_model_registry.id`. **All fourteen survive as real, database-enforced constraints. No trigger reimplementation, no application-level check, no materialised-foreign-key pattern, no epoch, no outbox, no reconciliation.**

`platform_catalogue_entries` survives as the polymorphic governance spine and keeps its columns exactly as designed — lifecycle, visibility, approval, `is_platform_global` — with `platform_model_registry.id` = `platform_catalogue_entries.id`, a shared primary key. **What disappears is the *second* copy.** Previously: spine plus one row per product. Now: spine plus one row, full stop.

**The reconciliation work that is left, and it is real.** Unification is a schema merge, and three concrete mismatches must be resolved rather than waved at:

1. **`model_registry.org_id` is nullable and must become `NOT NULL`.** Verified at `services/database/models/model_registry/model.py:63`: `org_id: UUID | None = Field(default=None, foreign_key="organization.id", nullable=True, index=True)`. Helix's composite FK requires a non-null `org_id`, so a NULL-org row cannot satisfy it. The backfill is already a programme item and already has a revision in the tree — `d0e1f2a3b4c5_add_model_registry_action_permissions_and_backfill_org_id.py`. **Make `org_id NOT NULL` a hard precondition of the catalogue phase**, and read §10.4's NULL-org audit before designing it, because the audit establishes that the backfill is a *visible* change for root users rather than a no-op.
2. **The environment vocabulary already disagrees, in production, today.** AgentCore's backend `ModelEnvironment` is `{uat, prod}` with `environment` defaulting to `uat` (verified at `model_registry/model.py:~59`: `environment: str = Field(default=ModelEnvironment.UAT.value, index=True)`); the model-service's duplicate SQLModel is `{test, uat, prod}` defaulting to **`test`** (`src/services/model-service/app/models/registry.py:22–24, :48`). Two definitions of one table, disagreeing on a default, both writing. **The unified column takes the superset `{test, uat, prod}`.** There is a second axis too: AgentCore added an `environments` **array** column (`e0f1a2b3c4d6_add_model_registry_environments_array.py`, and the column is visible at `model.py:60`) alongside the scalar. The unified table carries one representation; **ruling on which belongs to the catalogue workstream, not to this document — but it must be ruled before the backfill, not during it.**
3. **`connector_catalogue` versus Helix's `connections`.** 07 §3.2 established these are the same object — a data-source connection registry, not an agent-tool list. **The unified `platform_connections` takes the Helix shape**, which is strictly richer: `scope_path ltree`, `integration_method`, `politeness`, `environment_class`, `read_only_verified`. AgentCore's rows import into it.

**What each product keeps: nothing physical.** After contract, `model_registry`, `mcp_registry` and `connector_catalogue` are dropped from AgentCore, and `connections`, `model_registry_entries` and `mcp_servers` never exist as Helix-namespaced tables at all. **Both products keep their *joins* — natively, in SQL, which is the thing three databases made impossible.**

**Two consequences from the old ruling that survive the reversal, because they were never about topology.**

1. **Backfill preserves ids.** `platform_model_registry.id` is seeded from the *existing* `public.model_registry.id`, because `components/models/registry_model.py` serialises the model choice into saved agent JSON as `"{display_name} | {model_name} | {uuid}"` and parses `parts[2]` back out as the id. **A new id orphans every saved flow.** Unification makes this *more* important, not less: there is now exactly one row to get right and no second copy to fall back on.
2. **The health/lifecycle collision is a column-naming decision, not a merge.** `mcp_registry.status` already means connection health and literally defaults to `'disconnected'`; `model_registry` has **no `status` column at all**. The governed lifecycle column is therefore named `lifecycle_state`, health stays a separate column, and no existing column is overloaded. Registered as R39 in [06](06_Decisions_Risks_and_Open_Questions.md).

**What is withdrawn.** The requirement that *"`id` must be assignable, not generated, on every product-side catalogue row"* — there are no product-side catalogue rows any more, so the hazard it defended against cannot occur. And the CI test asserting *"every catalogue row's id exists in `platform_catalogue_entries` for that org"* is replaced by something strictly stronger and free: a real foreign key.

**Table-count consequence, stated so nobody quotes the old figure.** ≈185 counted each product's serving row separately. Unification counts each catalogue once: platform 51 → **54**, Helix 64 → **61**, AgentCore ~70 → **~67**, total **≈182**.

**And name the price, because it is real and it belongs beside the benefit every time this is cited: unifying the catalogues makes a future move of Helix to its own server *harder*, not easier.** Three foreign keys that today cross nothing would then cross a server boundary, and would have to be severed and reimplemented as exactly the trigger-and-application-check design this section spent a page rejecting. §7.4.2 carries this in the ledger. **Simplicity now, separability later — both halves, together, always.**

### 7.6 The control-plane namespace `platform_`

*This section was titled "the control-plane schema `cp`". **The `cp.` schema qualifier is superseded throughout the document set by the `platform_` prefix** — `cp.catalogue_entries` → `platform_catalogue_entries`, `cp.secrets` → `platform_secrets`, `cp.role_bindings` → `platform_role_bindings`, `cp.persons` → `platform_persons`, `cp.workspaces` → `platform_workspaces`, `cp_current_org()` → `platform_current_org()`. **The *design* of every table is unchanged.** This is a documentation-wide find-and-replace, not a redesign, and it is worth saying plainly so that nobody re-litigates a table because its name moved.*

The control plane adopts this document's tenancy contract wholesale. That is the point: §4 is not a Helix-specific pattern, it is the pattern, and the control plane is its second implementation.

| Property | Value | Same as Helix? |
|---|---|---|
| Database | `agentcore` — the one shared database (§7.4) | identical; Helix is in the same one |
| Namespace | `platform_` prefix inside `public` | Helix uses `helix_` |
| Owner role | `platform_owner` — `NOLOGIN NOBYPASSRLS` | identical shape to `helix_owner` |
| Application role | `platform_app_rw` — non-owning, `NOBYPASSRLS` | identical shape to `helix_app_rw` |
| Secret-material role | `platform_secrets` — the only column privileges on secret columns | identical shape to `helix_app_secrets` |
| Analytics role | `platform_app_ro` | identical shape to `helix_app_ro` |
| Row-level security | `FORCE ROW LEVEL SECURITY` on every tenant-scoped table, **from day one** | identical; Helix applies it through `helix_apply_tenancy()` |
| Tenant accessor | `platform_current_org()`, fail-closed | identical in behaviour to `helix_current_org()` (§4.1) |
| SQLAlchemy metadata | its own `MetaData()` on a 2.0 `DeclarativeBase` — **never** `sqlmodel.SQLModel.metadata`; `sqlmodel` absent from its `pyproject.toml` | identical rule (§7.4 Condition 3) |
| Alembic version table | `alembic_version_platform`, `version_table_schema="public"` | Helix: `alembic_version_helix` |
| `include_object` | allow-list on `platform_` only | Helix: allow-list on `helix_` only |
| Advisory lock | `pg_advisory_xact_lock(770311)` | Helix: `880412`; AgentCore: `112233` — **and under one database these now share a keyspace and MUST differ** |
| Migration execution | from a Job, never from a request-serving process; final step calls `platform_reconcile_grants()` | identical rule |

Four notes a data architect needs and the API contract does not carry.

**`platform_persons` is not exempt from RLS.** An earlier draft exempted it on the grounds that a person is a cross-tenant object. That is wrong: `primary_idp_subject` is an Entra object id, a directly identifying corporate identifier, and an unrestricted read enumerates every human across every tenant of both products. Its policy is membership-derived — a tenant sees only humans holding an identity in that tenant — and cross-org resolution goes through the platform-operator path, which iterates orgs explicitly and ledgers each read. **Under one database this matters more, not less: an unfiltered `platform_persons` is now reachable from any session in the database that holds a `SELECT` grant, where previously it was reachable only from a connection to another database.**

**`platform_role_bindings` ships with its four structural triggers, not merely its columns.** No-self-elevation (`granted_by` must hold the grant capability at a strict *ancestor* scope), last-admin protection, the append-only history trigger, and revocation-enqueues-session-invalidation — plus the partial unique index enforcing one live binding per `(org, subject, role, scope)`. This document's §2.4 notes that the whole Helix pack contains only six explicit triggers; four of them exist here, in a table being reimplemented, and **a table with the same columns and none of the enforcement is not the same table**. A backfill will violate the no-self-elevation trigger on the bootstrap row, which is why `source='bootstrap'` is an explicit, ledgered exemption rather than a disabled trigger.

**`ltree` is now installed once, not twice — a genuine simplification from the single-database ruling.** `platform_workspaces.scope_path` is `ltree`, and extensions are database-wide objects. Under three databases this meant one server-parameter change and two separate `CREATE EXTENSION` statements. **Under one database it is one server-parameter change and one `CREATE EXTENSION`, covering all three products.** INFRA-P0-02 in §6.2 has been shortened accordingly. The fallback if PwC's DBA policy refuses `ltree` is unchanged — `scope_path` degrades to `text` with `text_pattern_ops` and prefix `LIKE`, identical client API, different index characteristics — but the escape hatch behind it is gone: **there is no separate database or server to install into instead.** Probe the server before the platform lineage runs, not after.

**One new note the three-database design did not need.** Because `platform_` tables now sit in the same database as the products that read them, §7.8's L2 layer becomes a direct SQL read — which means the platform RLS policies must **admit the product application roles** under the same `org_id = platform_current_org()` predicate, or a direct read returns zero rows and looks exactly like missing data. That is a policy change on the platform side, not a grant change, and it is easy to implement the grant and forget the policy. §7.8 carries it.

**The wire contract is not repeated here.** Base path `/platform/v1`, the `contract.lock.json` CI diff, the error envelope, cursor pagination with `ETag`/`If-None-Match`, `Idempotency-Key` on mutations, and every endpoint are specified in **[07 §4](07_Platform_Control_Plane.md)**. Duplicating them here would guarantee they drift.

### 7.7 Three Alembic lineages — now in ONE database

*This table is superseded in five rows by the single-database ruling: `Database`, `Schema`, `version_table_schema`, `include_schemas` and `include_object`. **The count of lineages is unchanged at three, and so is every version-table name and every advisory-lock id.** What changes is that the three lineages now share a database, which turns two properties from conveniences into requirements.*

| | AgentCore | Platform control plane | Helix |
|---|---|---|---|
| Database | `agentcore` | `agentcore` — the same one | `agentcore` — the same one |
| Namespace | *no prefix*, in `public` | `platform_`, in `public` | `helix_`, in `public` |
| `script_location` | `src/backend/base/agentcore/alembic` (**existing — treat `versions/` as immutable**) | `platform/alembic` | `helix/alembic` |
| `version_table` | `alembic_version` — **the default; no code change** | `alembic_version_platform` | `alembic_version_helix` |
| `version_table_schema` | `"public"`, set explicitly | `"public"`, set explicitly | `"public"`, set explicitly |
| `target_metadata` | `sqlmodel.SQLModel.metadata` (unchanged) | its own `MetaData()` on a 2.0 `DeclarativeBase` | its own `MetaData()` on a 2.0 `DeclarativeBase` |
| `include_schemas` | `False` | `False` | `False` |
| `include_object` | **NEW and load-bearing forever** — a **deny-list** on `("helix_","platform_")` plus the two foreign version tables. Passed in **both** `run_migrations_offline()` and `_do_run_migrations()` | **allow-list** on `platform_` only | **allow-list** on `helix_` only |
| Filter polarity, and why | deny-list, because AgentCore's table set is **open and unprefixed** — future tables are included automatically, no filter edit | allow-list, because the set is **closed and prefixed by construction** | allow-list, same reason |
| Advisory lock id | `112233` (verified, `alembic/env.py:95`; `lock_timeout = '60s'` at `:94`) — **do not change** | **`770311`** | **`880412`** |
| Upgrade target | `"heads"` — plural, and unchangeable without touching AgentCore | `"head"` — singular, CI-enforced single head | `"head"` — singular, CI-enforced single head |
| Failure policy | **stamp-on-failure deleted at Gate 0** (§7.2.1) | fail the deploy loudly | fail the deploy loudly |
| Runs from | request-serving process today; **init container after Gate 0** | a Job, never a request-serving process | a Job, never a request-serving process |
| Final migration step | `agentcore_reconcile_grants()` over the **checked-in table list** | `platform_reconcile_grants()` over `platform\_%` | `helix_reconcile_grants()` over `helix\_%` |
| Baseline | 188 existing revisions, 1 head, 4 bases, 39 merges | greenfield | one `op.execute` baseline from the 189-table pack (§7.1) |

Four rules that only make sense once all three lineages exist in one database:

- **Three distinct advisory-lock ids — and this has been promoted from defence in depth to a hard requirement.** PostgreSQL advisory locks carry the database OID in the lock tag, so under the three-database topology `pg_advisory_xact_lock(112233)` in `platform` and the same call in `agentcore` could not contend, and the distinct ids were free insurance against a future topology collapse. **That collapse has happened. The three lineages now share one keyspace and the collision is live.** Reusing `112233` would serialise a Helix or platform migration against AgentCore's boot migration under its 60-second `lock_timeout` — and because AgentCore takes the lock during boot rather than during a deploy step, the visible symptom is not a failed migration but **a failed pod start**, which is much harder to attribute. `112233` is verified at `env.py:95`; `770311` is already ruled for platform; `880412` is proposed for Helix and remains free to change so long as it is distinct and checked in. **Nobody has verified that 880412 is unused by another tenant of this server. Do that before checking it in.**
- **Concurrent migrations across the three lineages are otherwise safe, and it is worth saying so rather than leaving a reader to fear the worst.** They touch disjoint table sets, so no `ACCESS EXCLUSIVE` lock collides. They do share `pg_class`, but `CREATE TABLE` takes only a `RowExclusiveLock` on the catalogue, which does not serialise. **The one genuine ordering constraint is the catalogue phase (§7.5), where Helix's foreign keys require the `platform_` parents to exist — and that is enforced by gate ordering, not by locks.**
- **No cross-lineage ordering exists, and none may be invented.** There is no Alembic mechanism that makes a `helix` revision depend on a `platform` revision, and sharing a database does not create one. Where an ordering is genuinely required — 07 §5.3's MCP sequence, or the catalogue phase above — it is enforced by **release gating**, in the deployment runbook, with a named flag and a measured metric. Writing `depends_on` across trees does not work and produces a lineage that cannot be replayed onto an empty database.
- **Every lineage's CI runs the same two gates**: empty database → `upgrade head` → `alembic check` clean; production restore → `upgrade head` → `alembic check` clean. **Each now runs with the other two lineages' probe tables present**, because that is the condition the filters exist to survive and a gate that runs against a single-lineage database tests nothing about Condition 2. AgentCore's baseline is verified today at 188 revisions, one head, four bases, 39 merge revisions, zero dangling parents, by AST parse.

### 7.8 The L2 projection tables — RE-EXAMINED AND DELETED

> **Ruling: L2 as a set of physically duplicated projection tables is deleted. The four-level cache keeps four levels, but level 2 becomes a direct SQL read of `platform_` tables in the same database, and it moves *above* HTTP rather than below it.** The table of five `cp_*` projection caches that stood in this section is superseded. §7.4 is what unlocked this.

The old L2 existed because `SELECT` across a database boundary is impossible in PostgreSQL and `postgres_fdw` is prohibited (§7.4). **Neither premise holds any more.** A product can now read — and join, and hold a foreign key into — `platform_` tables directly, in the same transaction, with the same connection.

**The revised stack.** **L0** in-process LRU (60s, keyed on `cap_epoch` / `catalogue_epoch`) → **L1** product-namespaced Redis (15 min) → **L2 direct SQL read of `platform_` tables** → **L3** HTTP to the control-plane service, used only for **writes** and for anything requiring control-plane business logic. `cap_epoch` still travels as a token claim, so the authorisation hot path still performs **zero network I/O**; that argument is unchanged and is still the property that matters most.

**Availability improves, and the degraded-mode story must be rewritten to say so honestly rather than merely deleting the old text.** Previously: control plane down meant reads served from an outbox-fed projection with unbounded staleness, an `X-Platform-Staleness` header and a `platform.degraded` log. **Now: control-plane *service* down means reads are served from the authoritative rows themselves — exact, not stale. There is no projection lag because there is no projection.** No `X-Platform-Staleness` header for catalogue reads, because there is no staleness to declare.

What genuinely fails when the service is down is **narrower**, and should be enumerated as such rather than left as a gap:

- **Control-plane writes.** Unchanged: `503` with `reason_code: control_plane_unavailable`. A product still never writes a `platform_` table on its own initiative — that is now enforced by a grant, not by discipline (see below).
- **RS256 token issuance and refresh.** Mitigated by refresh-ahead and by the permanent break-glass local authentication path that `00_Executive_Brief.md` §217 already requires.
- **Approval transitions.** They are business logic, not rows.
- **Secret decryption.** The per-org KEK is held by the service, not the database, so a `platform_secrets` row read directly is **ciphertext and useless**. **That is correct and it should be stated as a feature, not apologised for** — it is the same column-privilege reasoning that §1.5 item 3 uses to justify `secret_versions` existing as its own table.

**Three consequences that must be carried, not glossed.**

1. **Condition 4 needs a third grant category the brief did not cover.** "Each role gets rights only on its own tables" is no longer sufficient: direct reads require a narrow, **explicit, checked-in allow-list** of platform tables readable by product roles.

   ```sql
   GRANT SELECT ON platform_model_registry, platform_mcp_servers,
                   platform_connections,   platform_catalogue_entries,
                   platform_workspaces,    platform_role_bindings
     TO helix_app_rw, agentcore_app;
   ```

   **`SELECT` only, never `INSERT`/`UPDATE`/`DELETE`, and CI asserts the granted set equals the checked-in list exactly** — not "is a subset of", because a missing grant is a visible bug and an extra grant is an invisible one. **Whether this is one shared list or a per-product list is a real, open choice**: one list is simpler, per-product lists are tighter. Per-product is the recommendation, and CI must assert whichever is chosen.
2. **The RLS policies on those tables must admit the product roles** under the same `org_id = platform_current_org()` predicate. Grant without policy returns **zero rows**, which presents to a developer as missing data rather than as a permission error, and is therefore the most expensive way to get this wrong.
3. **AgentCore cannot use L2 on day one.** A repo-wide grep for `set_config`, `current_setting`, `ROW LEVEL SECURITY` and `CREATE POLICY` across the AgentCore backend returns **nothing**. AgentCore never sets a transaction-local tenant context, so a read of an RLS-protected `platform_` table raises `tenant context not set`, `ERRCODE 28000`, from the fail-closed accessor of §4.1 — **working exactly as designed, and looking exactly like an outage**. **Ruling: Helix and platform use L2 direct reads from the outset; AgentCore reads the catalogue over L3 HTTP until it adopts `SELECT set_config('app.org_id', $1, true)` per request transaction.** That is a phased ruling with an explicit unblocking condition, not a hedge, and it is the last gate before contract in §11.

**What does NOT go away, and must never be conflated with L2.** AgentCore's own projections of `organization`, `department` and `"user"` (07 §3.1) survive untouched. **They are not caches.** They are AgentCore's own tables carrying control-plane ids, kept because 61 AgentCore tables carry `org_id` and roughly 66 foreign-key columns point at `user.id` — they exist for **referential integrity**, and the load-bearing invariant `platform_org_identities.id == public."user".id` is what makes those ~66 columns and every existing JWT `sub` survive the cutover (§10.4). Deleting them would be a 66-column migration for no benefit. **An updater who reads "L2 is deleted" and removes these has broken the programme.** They are separate things that happened to be described in adjacent sections.

**What becomes of the outbox.** The transactional outbox is **not** deleted, because it was never only a projection feed: it is also the event stream a product subscribes to in order to *invalidate* L0 and L1, and it carries the `(entity, seq)` idempotency that makes replay safe. What changes is that it no longer has a projection table to write into. **`platform_outbox` survives; the per-product consumer's upsert target does not.** The synchronous read-back case is likewise simplified rather than removed: `POST /api/v1/users/` creates the organisation and department and **reads them back inside the same transaction** — `_resolve_user_organization_name` runs at the end and feeds the notification email — and under one database that read-back is now a plain SQL read of the row the control plane just committed, rather than a race against an asynchronous consumer. **One of the more delicate pieces of the old design has simply evaporated. Say so; it is a genuine win.**

**Two things from the old degraded-mode contract that survive verbatim, because they were never about topology.** Entitlement checks still **fail open for 24 hours** against last-known state and then closed — a control-plane outage must not read as a licence revocation. And the chaos test still severs the control plane for **90 minutes**, deliberately longer than the 3,600-second `ACCESS_TOKEN_EXPIRE_SECONDS`, so that it tests the hour that does not work rather than stopping at the last hour that does. **The expected result changes, and the test is stronger for it: catalogue reads must now be not merely *served* but *correct*, and a returned `X-Platform-Staleness` header is now itself a test failure.**

**One column-level discipline that survives the deletion.** A repository-wide grep for `onupdate` across `services/database/models/` returns **zero matches**: no AgentCore column self-maintains a modification timestamp. Where a periodic consistency check is required — 07 §6.4 mandates one on the six denormalised user columns — it must be a **nightly full-table checksum**, not an `updated_at`-windowed diff, which would silently miss rows. This is the same finding as §2.4's note that `app_touch_updated_at()` is defined and never attached: **neither product maintains these timestamps by default, so neither may be used as a synchronisation watermark.** Fewer things need synchronising now. The ones that remain still need this.

**One column-level discipline these tables need and would otherwise not get.** A repository-wide grep for `onupdate` across `services/database/models/` returns **zero matches**: no AgentCore column self-maintains a modification timestamp. An `updated_at`-window reconciliation would therefore silently miss rows. Where a periodic consistency check is required — 07 §6.4 mandates one on the six denormalised user columns — it must be a **nightly full-table checksum**, not a windowed diff. The same finding is why §2.4's note about `app_touch_updated_at()` being defined and never attached matters more than it looks: neither product maintains these timestamps by default, so neither may be used as a synchronisation watermark.

---

## 8 · The tenancy conformance suite, specified as production code

`TECH_STACK.md:167–177` says to write this **before choosing any host**, and calls it "production code regardless". It is item 2 of its own "do this first" list. It is not in the plan of record.

The suite asserts five things against whatever PostgreSQL it is pointed at. **Every assertion below has been re-scoped from `nspname = 'helix'` to `nspname = 'public' AND relname LIKE 'helix\_%'`, per §4.5 — the escaped underscore matters — and the role names are the namespaced ones of §5.** Written out as executable assertions:

```sql
-- 1 · Every tenant-owned table has FORCE RLS, not merely ENABLE.
SELECT c.relname
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
JOIN pg_attribute a ON a.attrelid = c.oid AND a.attname = 'org_id'
                   AND NOT a.attisdropped
WHERE n.nspname = 'public' AND c.relname LIKE 'helix\_%'
  AND c.relkind IN ('r','p')
  AND c.relname NOT IN (SELECT relname FROM helix_global_control_plane_allowlist)
  AND NOT c.relforcerowsecurity;
-- expected: 0 rows

-- 2 · The connected role cannot bypass RLS, is not a superuser,
--     and owns nothing in the helix_ namespace.
SELECT rolname, rolbypassrls, rolsuper
FROM pg_roles WHERE rolname = current_user
  AND (rolbypassrls OR rolsuper);
-- expected: 0 rows

SELECT c.relname
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'public' AND c.relname LIKE 'helix\_%'
  AND c.relowner = (SELECT oid FROM pg_roles WHERE rolname = current_user);
-- expected: 0 rows

-- 3 · Every helix_ view is security_invoker; no helix_ matview exists.
SELECT * FROM helix_ci_views_without_security_invoker;   -- expected: 0 rows
SELECT * FROM helix_ci_matviews_present;                 -- expected: 0 rows

-- 4 · A cross-org read returns zero rows, on a two-org fixture.
SELECT set_config('app.org_id', :org_a, true);
INSERT INTO helix_lakes (id, workspace_id, key, name) VALUES (:lake_a, …);
SELECT set_config('app.org_id', :org_b, true);
SELECT count(*) FROM helix_lakes WHERE id = :lake_a;     -- expected: 0

-- 4b · And a cross-org WRITE is refused, not silently mis-tagged.
SELECT set_config('app.org_id', :org_b, true);
INSERT INTO helix_lakes (id, org_id, …) VALUES (gen_random_uuid(), :org_a, …);
-- expected: SQLSTATE 42501, new row violates row-level security policy
```

The fifth assertion is the one that cannot be tested against a direct connection and is therefore the one most often skipped:

```
-- 5 · app.org_id does NOT survive a connection returning to the pool.
--     MUST be run against the POOLED endpoint (port 6432), not 5432.
--     Sequence:
--       a) open connection, BEGIN, set_config('app.org_id', :org_a, true), COMMIT
--       b) release the connection to the pool
--       c) acquire a connection (churn the pool first so reuse is likely)
--       d) SELECT current_setting('app.org_id', true)
--     expected: NULL or '' — and any subsequent tenant query must raise 28000,
--     never return rows.
```

Two further assertions belong in the same suite and are Helix-specific:

```sql
-- 6 · No single-column FK into a tenant-owned table.
SELECT * FROM helix_ci_non_composite_tenant_fks;         -- expected: 0 rows

-- 7 · No content-classed column on a global control-plane relation.
SELECT * FROM helix_ci_content_in_control_plane;         -- expected: 0 rows

-- 8 · helix_app_secrets holds the sole column privileges on secret material.
SELECT grantee, privilege_type, column_name
FROM information_schema.column_privileges
WHERE table_schema = 'public' AND table_name = 'helix_secret_versions'
  AND column_name IN ('ciphertext','wrapped_dek','nonce')
  AND grantee <> 'helix_app_secrets';
-- expected: 0 rows
```

**Point it at both tenant-bearing namespaces.** The assertions above are written against `helix_`; the same set, with the prefix replaced by `platform_` and the four Helix role names replaced by `platform_owner` / `platform_app_rw` / `platform_secrets` / `platform_app_ro`, is the acceptance test for the control plane (§7.6). **Parameterise the prefix and the role set rather than forking the suite** — two copies of an isolation test drift, and the copy that drifts is the one nobody is watching.

### 8.1 The nine tests that prove the single-database conditions hold

**These are new, and the timing rule matters as much as their content: all nine land *before* the things they guard exist.** A test written after the thing it guards is a test written to pass. They belong with the roles and revokes, at the gate before the platform lineage first runs.

| # | Test | Proves | Fails when |
|---:|---|---|---|
| 1 | `test_version_tables_are_distinct` | Condition 1 | Parse the three `env.py` files for the `version_table` argument; assert three distinct values and that AgentCore's is the Alembic default. Then, against a live test database, run all three lineages to head and assert `SELECT tablename FROM pg_tables WHERE tablename LIKE 'alembic\_version%'` returns exactly those three names |
| 2 | `test_agentcore_boots_with_foreign_tables` | **Condition 2 — the loud failure** | Provision a scratch database, run AgentCore's lineage to head, then `CREATE TABLE helix_probe(...)`, `CREATE TABLE platform_probe(...)`, `CREATE TABLE alembic_version_helix(version_num varchar(32))`, and assert `command.check(cfg)` does **not** raise |
| 3 | `test_autogenerate_emits_no_foreign_drop` | **Condition 2 — the quiet failure, and the most valuable test in this list** | With the probes present, run `alembic revision --autogenerate` for each of the three lineages into a temp directory and assert no generated script contains `drop_table` naming a table outside that lineage's namespace |
| 4 | `test_metadata_registries_are_disjoint` | Condition 3 | Import all three model packages in one interpreter; assert the three `set(metadata.tables)` are pairwise disjoint and each is entirely within its own namespace |
| 5 | `test_no_sqlmodel_in_helix_or_platform` | Condition 3 | Assert `sqlmodel` is absent from both packages' resolved dependency trees, and grep both trees for `from sqlmodel` / `import sqlmodel` / `SQLModel.metadata` with zero tolerance |
| 6 | `test_grants_are_namespace_exclusive` | Condition 4 | For each application role, query `information_schema.role_table_grants` and assert every granted table is inside that role's namespace **or on the checked-in §7.8 SELECT allow-list**; zero rows outside |
| 7 | `test_no_role_is_privileged` | Condition 4 | `SELECT rolname FROM pg_roles WHERE (rolsuper OR rolbypassrls OR rolcreaterole) AND rolname IN (…)` must return zero rows |
| 8 | `test_force_rls_on_every_tenant_table` | Condition 4 | Every `helix_`/`platform_` table carrying `org_id` shows `relrowsecurity AND relforcerowsecurity` in `pg_class` and has a `tenant_isolation` policy |
| 9 | `test_no_foreign_data_wrapper` | §7.4's `postgres_fdw` prohibition | Zero rows in `pg_foreign_server` and `pg_foreign_table`. The prohibition survives the single-database decision unchanged — the decision removes the *reason* anyone would want it and does not soften the *ban* |

Two more that belong in the same run and are not about the four conditions: the **prefix-conformance check** of §7.3 (no `CREATE TABLE`, `CREATE FUNCTION` or `CREATE DOMAIN` in the Helix pack lacks its prefix, and all thirteen composite FKs re-target the prefixed parent), and the **CI-view liveness check** of §4.5 (seed one deliberately non-conforming `helix_` table and assert each of the five `ci_*` views returns exactly one row — a CI view that cannot be made to fail is not a CI view).

**And the caveat that rides on tests 6, 7 and 8 until §7.4.3 is answered.** If AgentCore connects in production as the Flexible Server administrator, Condition 4 does not hold: an admin reads every table in the database regardless of grants, and a `BYPASSRLS` account voids `FORCE RLS` on every policy-bearing table. **Tests 6, 7 and 8 will all pass while proving nothing about the boundary between products.** They remain fully valid proof of the boundary between *orgs within a namespace*, which is what the rest of §8 tests and what the product actually sells. **Say it that way; do not let a green suite be quoted as evidence of something it does not test. Unknown — must be verified.**

**Treat this as a deliverable, not a test.** It is the acceptance test for the host (local Docker, Neon, Azure), it is the regression gate on every migration, and it is the evidence a CISO will ask for. `02_Tenancy_Isolation_and_Visibility.md:249` adds the timing constraint: the isolation CI suite — including the two-workspaces-within-one-org fixture — must exist **"before any second real tenant exists"**. Budget **4–6 engineer-days** and place it in W2, not W5.

That last point deserves stating flatly. `Overall_Project_Dev_Plan.xlsx` sheet 4 row 20 allocates **two days** to "Tenancy & credentials — Org scoping + row-level isolation pattern; secrets vaulting" on **20–21 August**. `02_Tenancy_Isolation_and_Visibility.md:247` says of the same work: *"these land together or not at all."* Doc 02 §5 lists nine P0 items for tenancy alone, and §3.9 specifies a thirteen-row threat model with seven distinct CI assertions plus a pooler-configuration deploy check. Two days is a placeholder. Retrofitting `org_id`, composite keys and RLS policies across 189 tables and four tracks' worth of code written in weeks 2–5 is not a two-day task in week 5; it is a rewrite.

---

## 9 · The MVP-to-production migration map, annotated

Doc 10 §3.2 (`10_Platform_Infra_Scale_and_Reliability.md:47–56`) sets out eight rows. Reproduced, with what each means given what we now know.

> **A reading note that applies to this section and to §10.** Table references written `helix.X` — `helix.jobs`, `helix.ledger_entries`, `helix.object_store_refs` — are schema-qualified in the old style. **Under §7.3 they read `helix_X`**: `helix_jobs`, `helix_ledger_entries`, `helix_object_store_refs`. The names have not been re-typed throughout these two sections because nothing about the *analysis* changes with the name, and a mechanical rename that touches a hundred inline references is a change with more opportunity to introduce an error than to remove one. **The rename is real and it is scripted (§7.3); read the dot as an underscore.**

| Today | Becomes | Doc 10's note | Annotation |
|---|---|---|---|
| SQLite `platform.db` | PostgreSQL (managed, HA) with RLS | "The single highest-leverage change; unblocks Docs 01/02" | Correct, and larger than it reads. The POC's `platform.db` has 17 tables; the target has 189 with a tenancy contract the POC has no analogue for. This is not a data migration (see §10) — it is a replacement. |
| Bundles on local disk | Object storage + managed per-org git repos | "Signed tags = promotion/audit spine (Doc 06)" | `helix.object_store_refs` is ready, with `CHECK (key LIKE 'org/' \|\| org_id::text \|\| '/%')` making prefix traversal structurally impossible (`07:575`). `helix.git_repositories` is ready — `UNIQUE (org_id, lake_id)`, `signing_key_ref text NOT NULL`. But **"managed git" does not exist as a managed product**: `TECH_STACK.md:39` selects self-hosted Gitea/Forgejo, "a build, not a buy", and `:213` says budget it as a component. AgentCore's `git_manifest.py` pushes one `agents.yaml` to GitHub/ADO via a PAT; it is not a git server. |
| In-process compile/sync | Queue + worker pools with job records & SSE progress | "Preserves the live-stream UX" | Ready in DDL. `helix.jobs` implements lease-based claiming with `SKIP LOCKED`, `helix.outbox` has `outbox_pending ON outbox (org_id, seq) WHERE state = 'pending'`, `helix.dedupe_keys` handles inbox dedupe. `TECH_STACK.md:24` confirms P0 needs no broker. **Do not adopt AgentCore's RabbitMQ** — it is disabled by default and Helix's own tech stack prefers Service Bus + Event Hubs later. |
| In-process retrieval | Dedicated search+vector service, per-org namespaces, per-version indexes | "Warm last-N versions → instant rollback" | **Contradicted.** `TECH_STACK.md:22` selects pgvector on the same server with HNSW, "No second store (Doc 11 §3.6)", and `:107` explicitly declines Azure AI Search as a vector store. Doc 10's "dedicated search+vector service" is a different topology with a different deployable-unit count and different Postgres sizing. **This is an open architectural conflict, not a wording difference** — see Decisions. The "warm last-N" half is implemented: `helix.serving_indexes` with `state IN ('building','warm','cold','failed','evicted')`. |
| `.env` secrets | KMS-backed Secrets Service (Doc 03) | — | `helix.secrets` / `secret_versions` / `rotation_policies` / `external_secret_backends` are ready, including the column-privilege split. Note the split-vault requirement (`TECH_STACK.md` §4.5): purge protection ON for platform CMKs, OFF for per-org KEK vaults, or cryptographic erasure is impossible for 7–90 days while looking correct. |
| Hand-started uvicorn | Containers, Helm charts, GitOps CD, blue-green | — | Net-new. AgentCore has six Dockerfiles for its microservices, no backend or frontend Dockerfile, no compose, no Terraform, no Bicep, no Helm chart, no k8s manifest, and zero Azure deploy steps across **31 dormant CI workflow YAML files (33 directory entries)** — an earlier "35" is a miscount and is corrected here. Helix CI/CD is 100% new build, and the control plane adds a **third** deployable with its own migration Job. Also unresolved: Kubernetes (Doc 10) vs Azure Container Apps (`TECH_STACK.md` §1–§3). |
| No telemetry | OpenTelemetry everywhere; RED+USE dashboards; per-org usage metering | "Feeds Analytics *and* billing" | `helix.cost_attribution` (`07:334–352`) carries exactly `compute_seconds`, `storage_gb`, `llm_tokens`, `llm_cost_usd`, `egress_gb`, `gateway_requests`, keyed `UNIQUE (org_id, workspace_id, lake_id, day)`. The fit is exact. **But the trace join is half-built** — `span_id` is missing (§3.3). |
| Ledger rows in SQLite | Postgres (hot, 13 mo) **+ a WORM object tier, 7-year immutability** | "The only dataset carrying a *regulatory* retention obligation" | `helix.ledger_entries` is hash-chained, immutable in three layers, monthly-partitioned. The WORM tier is an Azure Blob immutability policy on a **Helix-only** container — never one AgentCore writes to. The RPO-0 commitment (synchronous commit to replica before the originating action is acknowledged) has no named target replica in any document; whether Flexible Server can synchronously commit cross-region is **unknown and must be verified with Microsoft**. **And the single-database ruling makes this row more important, not less: point-in-time recovery on the database is now all-or-nothing across all three products (§7.4.2), so the WORM tier is the only recovery mechanism in the design that is genuinely Helix-scoped.** You cannot restore Helix to Tuesday without restoring AgentCore to Tuesday; you *can* still read the ledger's own immutable copy. |

Doc 10 §4's six-step sequence adds one correction worth carrying: step 2 is described as *"mechanical: SQLAlchemy already in place"*. That is true of the POC and false of the shared-infrastructure requirement, for every reason in §5, §6 and §7 above.

---

## 10 · Data migration from the POC: what carries, and what does not

### 10.1 The measurement

I opened the POC databases read-only. `C:\Users\durej\Downloads\SemanticPlatform\data\platform.db` is 176,128 bytes and contains 17 tables:

```
anti_patterns 0      approvals 0        audit_log 0        bundles 0
cdc_state 0          change_requests 0  concept_links 0    concepts 0
connectors 0         context_products 0 data_sources 0     decision_ledger 0
document_watches 0   golden_tests 0     product_versions 0
users 6              workspaces 1
```

**Fifteen of the seventeen tables are empty.** The two that are not contain six seeded demo accounts (`admin@cortex.local`, `maya.creator@cortex.local`, `rahul.owner@cortex.local`, `steward@cortex.local`, `consumer@cortex.local`, `auditor@cortex.local`, all created 2026-07-12) and a single workspace. `data\source_hr_finance.db` is zero bytes.

The three source databases under `backend\data\` (`hr_prod.db`, `onto_src.db`, `ctxops_src.db`, ~390–420 KB each) hold synthetic HR demo data — 250 employees, 2,000 attendance rows, 13 departments — and are demonstration fixtures, not customer data.

**Conclusion: as of today there is no data to migrate.** That is good news and it should be stated in the plan, because "data migration" currently appears nowhere in `Overall_Project_Dev_Plan.xlsx` and the honest reason is that there is nothing to move — not that it was forgotten. It is also a snapshot: if the POC is demonstrated to clients between now and cutover and accumulates real lake content, this answer changes. **Re-measure at cutover, and put a dated checkpoint in the plan.**

### 10.2 One thing the POC proves about the target design

`platform.db`'s `data_sources` table is declared as:

```sql
CREATE TABLE data_sources (
        id INTEGER NOT NULL,
        workspace_id INTEGER NOT NULL,
        kind VARCHAR(40) NOT NULL,
        name VARCHAR(160) NOT NULL,
        host VARCHAR(200),
        port INTEGER,
        "database" VARCHAR(200),
        username VARCHAR(200),
        password VARCHAR(500),        -- plaintext
        …
)
```

This corroborates `Context_Helix_Data_Architecture` §19 exactly: *"Today the application persists source credentials in plaintext in a column of a single-file database — correct for a demonstration, disqualifying for production."* It is also the clearest one-slide justification for the `secrets` / `secret_versions` design, the per-org KEK and the column-privilege split. Use it.

Note too that the POC seeds an `auditor` role. `01_RBAC_and_Approval_Workflows.md:208` deletes that persona outright — *"There is no 'Auditor' role in the product"* — replacing it with a time-boxed `ledger.read` capability. Any migration of POC users must drop it, not map it.

### 10.3 What carries across

Per the settled hybrid decision, the POC's value is code and concepts, not rows. Measured:

| POC asset | Path | Size | Verdict |
|---|---|---|---|
| OKF engine | `backend\app\okf\` (10 modules: `build`, `bundle`, `frontmatter`, `graph`, `links`, `models`, `parser`, `serializer`, `validator`) + `okf_io.py` | ~544 lines | **Port.** This is the genuinely valuable IP: frontmatter parsing, link integrity, bundle serialisation. Its output shape maps onto `helix.concepts` (`frontmatter jsonb`, `body_md`, `path`, `namespace`) and `helix.edges`. |
| Connector introspection | `backend\app\connectors\sql.py` (470 lines), `documents.py` (220), `enrich.py` (109) | ~800 lines | **Port the introspection logic.** It maps onto `helix.discovered_schemas` / `discovered_objects`. It does not map onto `helix.connections` — the target adds `scope_path`, environment class, politeness windows, approval-gate binding and capability flags that the POC has no concept of. |
| Anti-Pattern Shield | `backend\app\shield.py` | 49 lines | **Concept only.** Forty-nine lines is a stub. Doc 16's plan of record item "anti-pattern shield tuning" implies an artefact that does not exist; this is a greenfield build across eight rule classes. |
| Compiler / authoring / contextops | `compiler.py` (121), `authoring.py` (610), `contextops.py` (319), `services.py` (543) | ~1,600 lines | **Read for behaviour, rebuild against the target schema.** These are written against a 17-table SQLite model with integer PKs, no `org_id`, no bitemporality and no RLS. |
| Persistence layer | `backend\app\models\__init__.py` (404 lines), `db.py` (86) | ~490 lines | **Do not port.** Integer surrogate keys, no tenancy, plaintext credentials. Fully replaced by the 189-table pack. |
| Demo data | `backend\data\*.db`, `sample_data\`, `sample_docs\` | ~1.2 MB | **Keep as demo fixtures.** Useful for the golden-suite seed and for load-test data generation, which `TECH_STACK.md` and Doc 10 §5 both require and neither specifies. |

### 10.4 The migration that does exist

*This subsection is rewritten. Its earlier text described a one-directional **read integration** — read AgentCore's `organization`, `department` and the two membership tables over a `SELECT`-only login, and "put any Helix→AgentCore link column on the **Helix** side only, so AgentCore's schema never changes". **That instruction is withdrawn.** It was correct under the lifted constraint and is wrong under [07](07_Platform_Control_Plane.md), which moves identity out of AgentCore into the control plane. AgentCore's schema does change, by design.*

There is one real migration hiding in this section, and it is not from the POC. It is the **one-way import of AgentCore's identity into the control plane** — a backfill that runs to completion, not a steady state, and not a synchronisation. 07 §6.3 specifies it step by step; what belongs here is the data-architecture shape of it and the four measurements that decide whether a step is a footnote or a project.

**The shape: import, preserving ids.** `platform_orgs` ← `public.organization`, id preserved. `platform_domains` / `platform_workspaces` ← `public.department`, id preserved, with zero children → workspace and children → domain, and `scope_path` chained through `parent_dept_id`. `platform_persons` ← one per distinct `entra_object_id`, falling back to distinct `lower(email)`, falling back to one per user row. `platform_org_identities` ← `public."user"`, **id preserved**, and this is the load-bearing invariant of the entire programme: `platform_org_identities.id == public."user".id` means roughly 66 foreign-key columns are untouched and every existing JWT `sub` still resolves. Then roles, the namespaced action catalogue, the `role_permission` join, and finally `platform_role_bindings` from **both** membership tables **and** the scalar `user.role`.

**One thing the single-database ruling changes about this import, and it is a simplification worth stating.** Under three databases every step above was a cross-database copy: read from `agentcore`, write to `platform`, with no transaction spanning the two and therefore no way to make the import atomic or to verify it with a `JOIN`. **It is now an ordinary same-database `INSERT … SELECT`.** The id-preserving invariant can be asserted directly — `SELECT count(*) FROM "user" u LEFT JOIN platform_org_identities p ON p.id = u.id WHERE p.id IS NULL` must return zero — where previously it needed an application-side reconciliation script that nobody had written. **The import gets meaningfully cheaper and meaningfully more verifiable. Record that as a win of the decision, alongside its costs.**

**The divergence rule, because it is a data decision and not an engineering preference.** Where the scalar `user.role` disagrees with the membership `role_id`, the live binding is created **from the scalar** — because the scalar is what `PermissionChecker` actually enforced, and taking the membership would silently change effective access, which is a regression. Both values are written to a `platform_identity_reconciliation_exception` row so the disagreement is recorded rather than resolved away. Non-`{accepted, active}` membership rows migrate as **revoked** bindings, so history survives rather than being dropped.

**Four measurements, none of which anyone has taken.** Users with more than one active org membership (`whoami` collapses to `.first()`, so multi-org is structurally unrepresentable in today's API, but rows may exist). Users whose scalar role disagrees with their membership `role_id`. **Users with zero active org memberships** — `POST /api/azure/sso` self-provisions a bare `User` with no memberships at all and `NEW_USER_IS_ACTIVE` defaulting to `True`, so any Entra principal who has ever hit that endpoint has such a row; they are unrepresentable in a tenant-scoped `org_identities` and would lose their live token at cutover. And departments with `parent_dept_id IS NOT NULL` — if that count is zero, the domain tier can be omitted at first cut and an entire derivation rule disappears.

**The `NULL org_id` audit still stands and is now more urgent, not less.** `model_registry`, `mcp_registry`, `connector_catalogue`, `vector_db_catalogue`, `knowledge_base` and both audit logs all permit `org_id IS NULL`. Two verified facts govern what happens to those rows. First, `_can_access_model`'s **root short-circuit sits above the `org_id` gate**, so NULL-org rows *are* fully visible to root today — the earlier claim that "`NOT NULL` removes nothing anyone can see" is false, and the backfill is a visible change for root users. Second, the backfill target is `lifecycle_state`, a **new** column, because `model_registry` has **no `status` column at all**; setting `is_active=False` would hide the row from everyone including root, and setting `approval_status='pending'` would push it into the approval queue and change who can see it. Both are production behaviour changes wearing the costume of a data fix. NULL-org rows land in a reserved `__unassigned__` org with `lifecycle_state='deprecated'` and `is_platform_global=false`, and a test asserts the count of `is_platform_global=true` rows is **zero** immediately after the backfill — making a row platform-global is an affirmative, approval-gated act, never a backfill default.

**One classification hazard specific to this data.** Assigning a NULL-org row to an org means asking who created it, and `COALESCE(created_by_id::text, created_by)` must be resolved against a user snapshot taken **before** any deletion, because users are **hard** deleted — `api/users.py:1021` calls `await session.delete(target_user)`, and `services/auth/soft_delete.py` exists but is imported by nothing (a repo-wide grep for the module import returns zero hits) — and `hard_delete_user` NULLs nullable user foreign keys. An unknown fraction of catalogue rows therefore have a since-deleted creator. Those rows go to a manual exception queue, not to an automatic deactivation.

---

## 11 · Sequenced work plan for the data layer

**Dependency order, with effort bands. Not a schedule.** The client has set the timeline aside — *"Leave the timeline aside. I need the perfect Product"* — so what follows is read as *what must precede what*, and the day counts are sizing evidence rather than dates on a wall chart. None of this exists in `Overall_Project_Dev_Plan.xlsx`.

Item −1 is new and it sits before everything, including the ruling, because it is the only item on this list that can cause a later item to *appear* to have succeeded when it did not.

| # | Task | Days | Blocks |
|---|---|---|---|
| −2 | **NEW · Land AgentCore's `include_object` filter ALONE, as an isolated change, and soak it in production** (§7.3, §7.4 Condition 2). It is a pure no-op while no `helix_` or `platform_` table exists, it is the single lowest-risk highest-value change in the programme, and **nothing else can start until it has soaked.** *Revert: revert the commit.* | ~0.5 | **Everything.** Without it, the first foreign table halts AgentCore's boot |
| −1.5 | **NEW · Answer the account-privilege question** (§7.4.3). Run the `pg_roles` query against production. If remediation is needed: create `agentcore_app` as `LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEROLE NOCREATEDB`, transfer ownership of the 69 tables, repoint the connection string, install the `ddl_command_end` event trigger. **Nothing that asserts tenancy may ship before this closes.** *Revert: repoint the connection string back.* | 0 to answer; 1–3 to remediate | Every tenancy claim in this document set |
| −1 | **AgentCore Gate 0, schema-side** (§7.2.1): the `AGENTCORE_MANAGE_SCHEMA_ON_BOOT` flag gating **both** `create_db_and_tables()` and `run_migrations()`; **both** `stamp("heads")` fallbacks deleted; `_check_schema_health` de-hardcoded; the three `hard_delete` metadata scans replaced with checked-in explicit lists — that list is now also the input to `agentcore_reconcile_grants()`. Ship in production and let it soak. | AgentCore-owned; see [07](07_Platform_Control_Plane.md) §6.1 | **Everything.** Without it, a migration can be stamped without running |
| 0 | **Ruling: 189 / 191 / 48.** Written, dated, signed by the architect. | 0 (a decision) | Everything below |
| 1 | ⚠ Raise the `azure.extensions` allowlist change; confirm pgvector ≥ 0.8. **Now ONE server-parameter change and ONE `CREATE EXTENSION` pass in `agentcore`, covering all three products** — the requirement to issue it separately per database is withdrawn with those databases. Long external lead time: file it at the same time as item −2 starts | 0.5 + lead time | Every migration |
| 2 | Make the pack executable: five defect fixes; load clean against Docker PG 16 + pgvector; all five `ci_*` views return zero rows | 2–3 | 3, 4 |
| 3 | Route the `stage` question to the Doc 06 owner; apply the ruling to `concepts_current_uk` and the `derivation_jobs` index | 0.5 + a decision | 2 |
| 4 | Add `workload_class`, `span_id`, `produced_under_platform_version`; **apply the §7.3 prefix rewrite to the whole pack — tables, the five helper functions, the nine domains, all thirteen composite FKs — and delete `CREATE SCHEMA helix` and `SET search_path`**; rename the three generic roles; change the role guard to fail-not-adopt | 1–2, plus 1–2 for the scripted prefix rewrite | 5 |
| 5 | **Helix Alembic port**: baseline revision via `op.execute`, own `script_location`, `version_table='alembic_version_helix'`, `version_table_schema='public'`, private `MetaData()` on a 2.0 `DeclarativeBase` with **`sqlmodel` absent from `pyproject.toml`**, `helix_include_object` allow-list, advisory lock `880412`, single-head CI policy, partition-provisioning path, and `helix_reconcile_grants()` as the final step of every revision | 8–12 | 7 |
| 6 | **Tenancy conformance suite** as production code (§8), re-scoped from schema to prefix, run against local and Azure — and **run against the `platform_` namespace too**, since it adopts the same contract (§7.6). **Plus the nine single-database CI tests of §8.1, which land here and not later** | 4–6 | 7, 6a |
| 6a | **The `platform_` namespace**: nine roles created from `psql`, the `REVOKE ALL` pass, the three `*_reconcile_grants()` functions, `FORCE RLS` on every tenant table, fail-closed `platform_current_org()`, the four `role_bindings` structural triggers, `alembic_version_platform`, lock `770311`, `platform_include_object`, migrations from a Job. **Create the tables empty, then restart AgentCore and confirm it boots — that is the first live proof Condition 2 holds. Recount the table totals here** (§7.4) | 5–8 | 6b, 6c |
| 6b | **REPLACED · Direct `platform_` reads, not projection tables** (§7.8). The five `cp_*` tables are **deleted from the plan**. What remains: the checked-in `SELECT`-only allow-list of `platform_` tables granted to product roles, the RLS policies admitting those roles under `org_id = platform_current_org()`, the L0/L1 epoch-keyed invalidation, and the rewritten degraded-mode contract. **Smaller than the item it replaces.** AgentCore is excluded until item 7a | 2–3 (was 4–6) | Any degraded-mode claim |
| 6c | **REVISED · Catalogue unification** (§7.5): `platform_catalogue_entries` + `platform_model_registry` + `platform_mcp_servers` + `platform_connections`, each carrying **both** `id uuid PRIMARY KEY` and `UNIQUE (org_id, id)`. `model_registry.org_id NOT NULL` as a hard precondition. The id-preserving backfill. The environment-vocabulary merge to `{test, uat, prod}` and the scalar-versus-array ruling. Helix's thirteen FKs and AgentCore's fourteenth created against the unified parents — **real, enforced, cascading**. *The "assignable, never generated" rule and the id-existence CI test are withdrawn: a foreign key does both, for free* | 5–8 | Any catalogue cutover |
| 7 | Land the topology: **ONE database, `agentcore`, three prefixes**; the four conditions of §7.4 all in place and all CI-tested; Helix and platform on the 6432 pooler in transaction mode, AgentCore direct on 5432 until it sets `prepare_threshold=None` (§4.6); startup assertions including "no `FOREIGN TABLE`, no foreign `SERVER`" | 3–5 | All product tracks |
| 7a | **NEW · AgentCore adopts transaction-local org context**: `SELECT set_config('app.org_id', $1, true)` on every request transaction. This unblocks AgentCore's L2 direct reads (§7.8) and is the precondition for RLS meaning anything on AgentCore's side. Until it lands, AgentCore reads the catalogue over HTTP. *Revert: the HTTP path stays available* | 3–5 | AgentCore catalogue reads; any RLS claim about AgentCore |
| 7b | **NEW · Contract.** Re-point `guardrail_catalogue.model_registry_id` to `platform_model_registry.id`. Then, and only then, drop `model_registry`, `mcp_registry` and `connector_catalogue`. **Do not drop on a schedule; drop on evidence** — baseline `pg_stat_user_tables.seq_scan` and `idx_scan` for each of the three and drop only after a full retention window with a flat counter. **This is the only irreversible step in the programme, which is why it is last** | 1–2 | — |
| 8 | ~~Defensive~~ ~~mandatory `include_object` in `agentcore/alembic/env.py` — folded into item −1~~ · **PROMOTED to item −2 and un-folded.** It is now a standalone ask again, deliberately: shipped alone, ahead of everything, and soaked. See −2 | — | see −2 |
| 9 | Implement `helix.schema_migrations` checksum enforcement with hard startup failure, and the dual-control publish path on `platform_versions` (the DDL already enforces `CHECK (published_by <> approved_by)`) | 3–5 | First Prod promotion |
| | **Total, Helix + control plane, excluding AgentCore's Gate 0** | **39–61** | |

Thirty-nine to sixty-one engineer-days of data-layer foundation, against a plan of record that funds two. **The single-database ruling did not increase this materially and it did not reduce it either, which is worth saying plainly because both claims have been made in the room.** It removed work — item 6b halves, the projection consumer disappears, INFRA-P0-02 shrinks to one `CREATE EXTENSION` pass, the identity import becomes an ordinary `INSERT … SELECT`, and the catalogue's fourteen constraints stop needing a trigger reimplementation that was never costed honestly in the first place. It added work — items −2 and −1.5 are new and both are on the critical path, the prefix rewrite of the whole pack is new, the nine CI tests of §8.1 are new, and item 7a exists only because AgentCore has no transaction-local tenant context. **Net, it is roughly a wash on effort and a clear reduction in *design* complexity, bought with a permanent increase in *operational* coupling. That is the trade, stated in one sentence.**

**The ordering constraints that are not negotiable**, stated separately because a Gantt chart will lose them:

1. **−2 before everything, alone, and soaked.** AgentCore's `include_object` filter is a no-op until a foreign table exists and is a boot failure the moment one does. It ships as its own commit, with nothing else in it, so that a problem can only have one cause.
2. **−1.5 before anything that asserts tenancy.** If AgentCore connects as the server admin, every grant test in §8.1 passes while proving nothing (§7.4.3). Do not build on an unverified premise and then discover it.
3. **−1 before the first backfill.** A programme that ships roughly twenty revisions carrying backfills onto a boot sequence that stamps rather than runs is a programme that will discover its data is missing months later.
4. **6 and §8.1's nine tests before 6a.** A test written after the thing it guards is a test written to pass. `02_Tenancy_Isolation_and_Visibility.md:249` requires the isolation CI suite to exist *"before any second real tenant exists"*, and that sentence now governs both RLS-bearing namespaces.
5. **6a before 6c, and 6c's `platform_` parents before Helix's foreign keys.** This is the one genuine cross-lineage ordering constraint in the programme (§7.7), and it is enforced by gate ordering, not by Alembic and not by locks.
6. **The id-preserving backfill before any catalogue write.** `components/models/registry_model.py` parses the model uuid back out of saved agent JSON. A new id orphans every saved flow, and unification means there is now exactly one row to get right with no second copy to fall back on.
7. **7b last, and on evidence rather than on a date.** It is the only irreversible step. Everything before it reverts by dropping a table, flipping a trigger direction or restoring a connection string.

---

## Decisions required

1. **Which data model is the build target — 189, 191 or 48 tables?** Recommendation: **189**, at `helixdocx\helixdocx\schema\`; retire "191" as a stale citation with an editorial note in Doc 16, the SDD and the PPTX; re-position `Context_Helix_Data_Architecture` v2.0 as the logical model. *Owner: architect. First in dependency order — Tracks B and D are persisting concept and edge rows against an unruled model right now, and the rework cost grows with row volume.*
2. **Is `stage` dropped from `concepts` and `derivation_jobs`, or restored?** This is a Doc 06 design decision with product-visible uniqueness semantics, not a build-break to be cleared by the first engineer who hits it. Recommendation: drop it, making `concepts_current_uk` = `(org_id, lake_id, namespace, path) WHERE recorded_to IS NULL`; and separately rule on why `concept_embeddings.stage` survives while its parent's does not. *Owner: Doc 06 owner.*
3. **Approve `workload_class`, `span_id` and `produced_under_platform_version` into the baseline migration.** All three are un-retrofittable for attribution: rows written before the column exists are permanently unattributable. *Owner: architect. Needed before the first Prod write.*
4. **Approve the role rename** (`helix_app_rw` / `helix_app_secrets` / `helix_app_ro`) **and the fail-do-not-adopt guard.** Five minutes now; a re-grant across 189 tables and one column-privilege split later. *Owner: architect.*
5. **~~Database topology: three databases~~ · SUPERSEDED — the client has ruled ONE database.** One PostgreSQL database, named `agentcore`, the existing production database on the existing General Purpose Flexible Server; three table-name prefixes inside `public`, with AgentCore's 69 existing tables unprefixed and not renamed. **This is no longer a decision to be taken; it is a decision to be implemented, and what requires ratification is the four conditions that make it safe** (§7.4): separate version tables, `include_object` filters in all three `env.py` files, separate processes with separate `MetaData()`, and per-product `GRANT`/`REVOKE` through an idempotent reconciler. **Ratify the cost ledger with it, in the same signature**: the product boundary is now a privilege table plus three Python functions rather than a property of the server; every new table needs its revoke; the three filters are load-bearing forever, AgentCore's failing loudly and the other two quietly; blast radius spans all three products; **and point-in-time recovery is all-or-nothing — you cannot restore Helix to Tuesday without restoring AgentCore to Tuesday.** `postgres_fdw` remains prohibited; the decision removes the reason anyone would want it and does not soften the ban. *Owner: infrastructure lead + AgentCore platform team. Implementation, not deliberation.*
6. **Confirm the Flexible Server tier is General Purpose, not Burstable.** Burstable disables the built-in PgBouncer; the session-mode workaround leaks `app.org_id` across recycled backends. If it is Burstable, Helix cannot share it at all. *Owner: infrastructure lead. This week.*
7. **Approve the `azure.extensions` change window** for `vector, ltree, citext, pgcrypto, btree_gin, pg_trgm`, with a verified pgvector version ≥ 0.8. *Owner: infrastructure lead + AgentCore platform team. Gating with lead time.*
8. **Fund the Alembic port as a distinct 8–12-day line item**, and accept that "reuse PostgreSQL + Alembic" means reusing the *tooling and CI patterns*, not the migration chain or the database. *Owner: delivery lead.*
9. **Fund the tenancy conformance suite as production code (4–6 days) and move tenancy to W2 as a hard gate**, replacing the two days currently allocated on 20–21 August. Doc 02's own words: "these land together or not at all", and the isolation CI suite must exist before any second real tenant. *Owner: delivery lead.*
10. **Rule on search and vector topology.** Doc 10 §3.1/§3.2 describe a "dedicated search+vector service" as a separate box; `TECH_STACK.md:22` and `:107` select pgvector on the same server and decline Azure AI Search. Doc 10 §6 Decision 3's option set does not contain the chosen answer. This changes the deployable-unit count, the Postgres sizing and the load-test plan. *Owner: architect.*
11. **Approve the `include_object` change to `agentcore/alembic/env.py` — now Condition 2 of §7.4, shipped FIRST and ALONE as §11 item −2.** It is ~10 lines, additive, and it protects AgentCore rather than Helix, which remains the right way to ask for it. **Under one database it changes character entirely: it is no longer a defensive courtesy but the thing standing between AgentCore and a `RuntimeError` at boot the moment the first `helix_` or `platform_` table exists.** It is a **deny-list** on `("helix_", "platform_")` plus the two foreign version tables — not an allow-list, so future AgentCore tables need no filter edit — and it must be passed in **both** `run_migrations_offline()` and `_do_run_migrations()`. It remains a hard prerequisite for expand-contract: without it, retaining a renamed `_legacy` table halts startup on the next pod restart. **Approve it as a no-op change to be soaked in production before anything else in the programme begins.** *Owner: AgentCore platform team.*
12. **Confirm that POC data migration is a null task, with a dated re-measurement at cutover.** Fifteen of seventeen tables are empty today; six demo users and one workspace are not worth migrating. *Owner: delivery lead.*
13. **REVERSED · Ratify the catalogue UNIFICATION (§7.5).** The earlier ruling — control plane owns identity and governance, each product keeps its own physical serving row — is superseded. **The catalogues are physically unified into `platform_model_registry`, `platform_mcp_servers` and `platform_connections`, each carrying both `id uuid PRIMARY KEY` and `UNIQUE (org_id, id)` so that both products' existing foreign-key styles resolve natively.** All fourteen constraints survive as real, database-enforced foreign keys with their cascade semantics intact. **The single-database decision is what unlocked this: the fourteen were severed by a database boundary and are severed by nothing at all by a name prefix.** Ratify the price in the same breath: **unifying the catalogues makes a future move of Helix to its own server harder, not easier.** D22 in [06](06_Decisions_Risks_and_Open_Questions.md) must be re-opened and re-ruled. *Owner: architect. Before any catalogue work.*
14. **Ratify the `platform_` namespace contract (§7.6): the `platform_` prefix inside `public` in the shared `agentcore` database, four namespaced roles, `FORCE ROW LEVEL SECURITY` from day one, fail-closed `platform_current_org()`, its own `MetaData()` on a 2.0 `DeclarativeBase` with `sqlmodel` absent from its `pyproject.toml`, `alembic_version_platform`, `platform_include_object` allow-list, advisory lock `770311`, migrations from a Job with `platform_reconcile_grants()` as their final step.** Confirm specifically that `platform_persons` is **not** RLS-exempt, that `platform_role_bindings` ships all four structural triggers rather than merely its columns, and that the platform RLS policies **admit the product application roles** under the same `org_id` predicate — a grant without a matching policy returns zero rows and presents as missing data. *Owner: architect.*
15. **Approve the three-lineage Alembic configuration of §7.7 as a single table with one owner**, including Helix's advisory lock at `880412`. **This has been promoted from defence in depth to a hard requirement:** advisory-lock keys carry the database OID, so under three databases a collision was impossible and under one database it is live. A collision serialises a Helix or platform migration against AgentCore's *boot*, so the symptom is a failed pod start rather than a failed deploy. **And `880412` has been verified against nothing — confirm no other tenant of this server uses it before checking it in.** *Owner: architect + AgentCore platform team.*
16. **REPLACED · Approve the deletion of the five `cp_*` L2 projection tables and the rewritten degraded-mode contract (§7.8).** L2 becomes a **direct SQL read of `platform_` tables in the same database**, moving above HTTP rather than below it; the four-level stack keeps four levels. **Availability improves and the document must say so: with the control-plane service down, catalogue reads are exact rather than stale, because there is no projection to lag.** What fails is narrower and enumerated: writes, RS256 token issuance and refresh, approval transitions, and secret decryption — the last because the per-org KEK is held by the service, so a `platform_secrets` row read directly is ciphertext, which is correct and is a feature. Approve with it the **third grant category** the design needs: an explicit, checked-in `SELECT`-only allow-list of `platform_` tables readable by product roles, asserted by CI to equal the list exactly. **Rule explicitly whether that allow-list is one shared list or per-product — recommend per-product, but it is a real choice.** And approve the phased ruling that **AgentCore reads the catalogue over HTTP until it adopts `set_config('app.org_id', …)`**, because a repo-wide grep confirms it sets no transaction-local tenant context today. *Owner: architect.*
17. **NEW · Approve the nine single-database CI tests of §8.1, landed before the things they guard exist**, and the re-scoping of the five `ci_*` assertion views from `nspname = 'helix'` to a prefix predicate (§4.5) — **without which all five return zero rows on every input and pass while asserting nothing.** *Owner: architect. This is the cheapest item on the list and the one whose absence is hardest to notice.*

---

## Open questions

- **Which artefact governs when the SDD, `Context_Helix_Data_Architecture` v2.0 and the design notes disagree?** The SDD's Appendix B says the notes govern "until this document is re-issued", but the Data Architecture paper is not one of the eighteen notes and is v2.0 to everything else's v1.0. The precedence rule has a gap exactly where the disagreement is.
- **BLOCKING · Does AgentCore connect to PostgreSQL as the Flexible Server admin login?** If yes — and every signal suggests it does, since it runs `create_all` and `alembic upgrade heads` from inside the request-serving process, and `scripts/keyvault_master.env:6` names username `postgres` — it is a member of `azure_pg_admin` and typically the table owner, which voids `FORCE ROW LEVEL SECURITY` for anything in that database and defeats Condition 4 outright. **Under three databases this was survivable: an admin on `agentcore` was still outside `helix`. Under one database it is not, and the single-database decision has converted a latent concern into a live gate.** Run `SELECT rolname, rolsuper, rolbypassrls, rolcreaterole, rolcreatedb, pg_has_role(rolname,'azure_pg_admin','member') FROM pg_roles WHERE rolname = current_user;` against production. Until it is answered, §8.1's grant tests pass while proving nothing and no document may claim the boundary between products is enforced. **Unknown — must be obtained from the AgentCore platform team. See §7.4.3 for the remediation.**
- **NEW · Does AgentCore's runtime role own the 69 existing tables, or is ownership held by a separate account?** This determines whether the Gate −1.5 ownership transfer is needed and how large it is. **Unknown — must be measured, not assumed.**
- **What is the deployed pgvector minor version on the target server?** `hnsw.iterative_scan = relaxed_order` requires ≥ 0.8, and without it an ANN query under RLS can return zero rows while relevant rows exist. **Unknown — must be verified before the retrieval design is frozen.**
- **Was the `stage` removal intended to be complete?** Twelve tables still carry `stage stage_t`, including `concept_embeddings` whose parent `concepts` does not, and `07_ledger_and_infrastructure.sql`'s partition notes reportedly still reference stage-based partitioning. Someone must say whether the residue is deliberate.
- **Where should `helix.schema_migrations` sit relative to `alembic_version_helix`?** Both are migration ledgers. The checksum-mismatch-is-a-hard-startup-failure rule is a genuine control and should survive the port, but the relationship between the two tables is undesigned. **Unknown — must be decided by whoever owns the Alembic port.**
- **Can Azure Database for PostgreSQL Flexible Server synchronously commit to a cross-region replica?** Load-bearing for the Ledger RPO-0 guarantee (Doc 10 §3.4: "the action and its audit record share a fate"). If the synchronous target is the in-region HA standby, RPO 0 holds against zonal failure only and a regional loss can still drop ledger appends. **Unknown — must be verified with Microsoft.**
- **What is the capacity model at the design targets?** 50M change events/day (daily partitions), ~10⁹ gateway requests/day at 10k aggregate QPS — the schema itself flags `gateway_requests` as "the ONE table in this schema that Postgres is the wrong home for at scale" — 50k concepts × 5k lakes, and 32 HNSW indexes per embedding table. Only a 3–5 org pilot is costed, at ~$2.5–5k/month. **Unknown — must be built.**
- **Who owns `app_touch_updated_at()`?** It is defined and never attached. `updated_at` is currently the application's job on 164 tables, by accident rather than by decision.
- **How many AgentCore catalogue rows have `NULL org_id` today, and how many were created by a root user?** `model_registry`, `mcp_registry`, `connector_catalogue`, `vector_db_catalogue`, `knowledge_base` and both audit logs all permit it. Those rows are untenanted, and because `_can_access_model`'s root short-circuit sits **above** the `org_id` gate they are fully root-visible today — so the `NOT NULL` backfill is a visible change for root, not a no-op. **Unknown — must be measured before the backfill is designed.**
- **What is the Flexible Server tier, and what is the configured `max_connections`?** All three products now share one connection ceiling, one buffer pool, one WAL and one autovacuum worker budget. AgentCore requests `pool_size=20 + max_overflow=30` per worker at `(cpu_count()*2)+1` workers; Helix adds five services and 32 HNSW indexes and 50M change events/day at the design ceiling; the control plane adds a low-volume but latency-sensitive authorisation workload on the critical path of **both** products. **The arithmetic must be done against the actual tier before the platform lineage runs, and it is deliberately not done here because inventing a number would be worse than admitting the gap.** Burstable would additionally disable the built-in PgBouncer. Only a 3–5 org pilot is costed anywhere, at ~$2.5–5k/month. **Unknown — no document in this set has sized it, and the single-database ruling removed the "give it its own server" answer that used to sit behind the question.**
- **Is `ltree` permitted on this Flexible Server via the `azure.extensions` allowlist, and is the deployed pgvector ≥ 0.8?** Both now land in AgentCore's own database rather than a separate one, **so the change-advisory conversation is materially different from the one already filed — and there is no longer a separate database or server to fall back to.** The `ltree` fallback is `text` with `text_pattern_ops` and prefix `LIKE`, identical client API, different index characteristics. There is **no** fallback for `vector`. **Unknown — probe before Gate 1, not during it.**
- **NEW · Does the unified `platform_model_registry` carry the scalar `environment` column, the `environments` array (revision `e0f1a2b3c4d6`), or both?** The scalar's vocabulary already disagrees in production between the backend (`{uat, prod}`, defaulting `uat`) and model-service (`{test, uat, prod}`, defaulting `test`), and the unified column takes the superset. The scalar-versus-array question is separate and is unruled. **This must be ruled before the catalogue backfill, not during it.**
- **NEW · How many `model_registry` rows currently have `org_id IS NULL`?** `NOT NULL` is a hard precondition of catalogue unification (§7.5), and this count decides whether it is a formality or a data-cleanup exercise with a business decision attached — which org do orphaned rows belong to? It compounds with the `COALESCE(created_by_id::text, created_by)` hazard of §10.4, because users are hard-deleted and an unknown fraction of those rows have a since-deleted creator. **Unknown — must be measured before the backfill is designed.**
- **NEW · Does AgentCore read `connector_catalogue` anywhere that assumes the AgentCore column shape rather than the richer Helix shape?** The unified `platform_connections` takes the Helix shape. Any AgentCore read path that assumes otherwise must be found before the flip, not after. **Unknown — must be traced.**
- **NEW · Is advisory lock id `880412` free on this server?** It is proposed, not verified against anything. Under one database the three lineages genuinely share a keyspace, and a collision presents as a failed AgentCore pod start rather than a failed migration. **Unknown — confirm no other tenant of this database uses it, then check it in.**
- **NEW · Is the `platform_` SELECT allow-list granted to product roles one shared list, or per-product lists?** One list is simpler; per-product lists are tighter. **Recommend per-product**, but it is a real choice and CI must assert whichever is chosen (§7.8). **Undecided — rule it with the baseline migration.**
- **Which of the three schema copies is the team actually editing?** Three divergent copies exist on one machine (`Architectural_Improvements`, `New_Architectural_Improvements`, `helixdocx`). Only one can be the source of truth, and the other two should be deleted or clearly marked superseded before someone fixes a defect in the wrong file. **Unknown — must be confirmed with the schema author.**
- **Is there a fourth, newer copy in SharePoint or Teams?** The plan of record was last modified on 17 July and the schema files were copied to this machine on 28 July. Neither is proof of currency.
