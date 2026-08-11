# 03 · Workstream DECO — AgentCore Decoupling and Non-Regression

**Owner: Basu. Sprints 1–3, with one dated Sprint 2 carve-out. Prefix `DECO`. Funded budget 13.0 engineer-days; specified work 27.5 engineer-days; overflow −14.5 days, stated with its arithmetic in §1.3 and not compressed away.**

This is surgery on a live production system. AgentCore is serving Motherson today, it has **no test suite of any kind** — `find agentcore/src -type d -name tests` returns nothing, there is no `playwright.config.*`, and the 31 dormant workflows target `src/frontend/tests/**`, a path that does not exist — and its boot sequence contains five verified behaviours that will silently destroy migration state or halt production startup the moment a second product's table appears in the same database. Every task in this document is therefore expressed as expand → dual-write → backfill → dual-read → prove → cut over → contract, with a named flag, a named rollback, and a named non-regression test that must stay green from the first commit to the last. Nothing here is a big-bang rename. Nothing here is reverted by a `git revert` alone; every reversal is a flag flip that is exercised in CI before the forward path merges. Three findings that changed the shape of this document rather than merely decorating it: the eight identity tables leaving AgentCore include **five** whose physical name is a SQLModel default rather than an explicit `__tablename__` — and one of those five is the PostgreSQL reserved word `user`; the `backend_service_api_key` synthetic root superuser sits on the **generic** `get_current_user` dependency, not on the five region-gateway routes it was written for, so its blast radius is **44 of 63 API modules**, not five; and the repository contains **no `LICENSE`, `NOTICE` or `COPYING` file anywhere, neither manifest declares a licence, and the git history begins on 2026-01-02 with a commit titled "Create index.html"** — so the Langflow fork point is not recoverable from this repository at all, while six of six structural fingerprints are present in the tree.

> **Governing documents.** [07 · The Target Architecture](../07_Platform_Control_Plane.md) governs, §6 in particular. [01 · The As-Is Baseline](../01_As_Is_Baseline.md) is the inventory this workstream operates on. [00 · Plan Overview and Sequencing](00_Plan_Overview_and_Sequencing.md) fixes the calendar, the prefixes, the cross-track register and the definition of done. [01 · Sprint 0 · Foundation](01_Sprint0_Foundation.md) fixes what has already landed before day one of this workstream. Where this document and 07 disagree, 07 governs. Where this document and 00 disagree on a date or a budget, 00 governs and this document says so out loud rather than quietly re-planning.

---

## 1 · The budget, stated before the work

### 1.1 What is funded

| | |
|---|---|
| Owner | Basu |
| Register allocation (00 §4.1, binding) | Sprint 1 **10.0** · Sprint 3 **3.0** = **13.0 engineer-days** |
| Sprint 2 allocation | **0.0** — Basu is on `CONN` for all ten Sprint 2 days |
| Specified in this document | **27.5 engineer-days** |
| **Overflow** | **−14.5 engineer-days (−112%)** |

### 1.2 Two contradictions in the plan of record, surfaced rather than absorbed

**Contradiction 1 — the brief says "Sprints 1–2"; the binding register says "S1 and S3".** 00 §4.1's grid gives Basu `DECO` 10.0 in Sprint 1 and `DECO` 3.0 in Sprint 3, with Sprint 2 wholly `CONN`. This document follows the register. It also honours the one dated Sprint 2 commitment that already exists in writing: `FND-01.4.a` fixes the `mcp-service` folder move at **Mon 24 Aug 2026, Sprint 2 day 1, owner Basu**. That is 0.5 days that must come out of `CONN`'s Sprint 2 budget, and it is shown as such (`DECO-07`).

**Contradiction 2 — demo checklist row 4 is assigned to a workstream with no Sprint 2 budget.** 00 §2.2 row 4 reads *"The Registry Model dropdown is served from `platform_model_groups` — DECO · Basu — proved at Gate C"*. Gate C is Thu 3 Sep, in Sprint 2. `DECO` has zero Sprint 2 engineer-days. The catalogue expand and the dropdown repoint (`DECO-08`, `DECO-09`, 4.5 days combined) are therefore **specified in full below and funded by nobody**. This is the single most consequential line in this document and it must be resolved by a named person before Mon 24 Aug, not discovered at Gate C. See Open question OQ-1.

**A third, smaller one, recorded for completeness.** 00 §5.2 row X23 states that `hard_delete.py`'s three runtime `SQLModel.metadata` scans are *"shipped in `FND-03`"* with a land-by of **D7 · Fri 7 Aug**. They are not in `FND-03`. Reading 01 §2 in full, `FND-03` generates `shared/db-conventions/agentcore_tables.txt` (69 rows) and says that list *"later replaces `hard_delete.py`'s runtime metadata scan"* — the list, not the replacement. The replacement is `DECO-01.4` and the earliest it can land is **D9 · Tue 11 Aug**, because Basu's Sprint 0 is fully allocated at 7.0 days across `FND-01`, `FND-02` and `FND-06`. The dependency it guards — `PLAT` adding `user.org_id` — is not scheduled before D13, so the real constraint holds; the published date does not. **X23's land-by must be re-dated D7 → D9.**

### 1.3 The overflow arithmetic, done in the open

```
  SPECIFIED IN THIS DOCUMENT
    Sprint 1                                            10.0
    Sprint 2                                             7.0
    Sprint 3                                            10.5
                                                       ─────
    Total specified                                     27.5 engineer-days

  FUNDED BY THE REGISTER
    Sprint 1  DECO                                      10.0
    Sprint 2  DECO                                       0.0
    Sprint 3  DECO                                       3.0
                                                       ─────
    Total funded                                        13.0 engineer-days

  OVERFLOW                                             −14.5 engineer-days  (−112%)
```

Broken out so the cut conversation can be held against line items rather than against a total:

| Sprint | Task | Days | Funded? | If unfunded, what happens |
|---|---|---:|---|---|
| 1 | DECO-01 Phase 0 boot repair | 2.0 | ✅ | — |
| 1 | DECO-02 G1 per-subject matrix | 1.0 | ✅ | — |
| 1 | DECO-03 Shadow authorisation | 2.0 | ✅ | — |
| 1 | DECO-04 `users` facade + projections | 2.5 | ✅ | — |
| 1 | DECO-05 Langfuse decoupling | 1.0 | ✅ | — |
| 1 | DECO-06 Derived `role` / `is_superuser` / six columns | 1.5 | ✅ | — |
| 2 | DECO-07 `mcp-service` move | 0.5 | ⚠ borrowed from CONN | The 24 Aug date in `FND-01.4.a` is missed |
| 2 | DECO-08 SQLModel reconciliation + catalogue expand | 2.0 | ❌ | Three classes for one table stay divergent; no expand step |
| 2 | DECO-09 Catalogue writer flip + dropdown repoint | 2.5 | ❌ | **Demo checklist row 4 fails at Gate C** |
| 2 | DECO-10 `backend_service_api_key` containment | 1.5 | ❌ | A synthetic root superuser survives into a shared database |
| 2 | DECO-11 `package` / `product_release` sync | 0.5 | ❌ | A moved service silently stops reporting its inventory |
| 3 | DECO-12 `set_config('app.org_id')` + L2 read | 1.5 | ✅ | — |
| 3 | DECO-13 Phase 6 contract, tranche 1 | 1.5 | ✅ | — |
| 3 | DECO-14 AgentCore UI restyle to PwC tokens | 4.5 | ❌ | AgentCore stays MiCore red beside a PwC-orange Helix |
| 3 | DECO-15 Product picker entry point | 1.0 | ❌ | Demo Act 1 step 4 has no way back to the shell |
| 3 | DECO-16 Langflow provenance and licence audit | 1.0 | ❌ | The programme ships with an undeclared third-party licence position |
| 3 | DECO-17 Whole-workstream rollback rehearsal | 1.0 | ❌ | The rollback plan in §6 is a document, not a measurement |
| | **Total** | **27.5** | **13.0 funded** | |

### 1.4 The recommended disposition, priced

Three options, in the order this document recommends them.

| Option | Mechanism | Net cost | Consequence |
|---|---|---:|---|
| **A — preferred** | Move `DECO-08` + `DECO-09` (4.5 d) into Sprint 2 by trading four `CONN` days and one `PLAT` day; fund `DECO-10`, `DECO-11` (2.0 d) from Sprint 3 `CONN` | +6.5 d reallocated, 0 d added | `CONN` loses the Pulse webhook tier and the freshness-SLO hardening. Demo checklist row 7 survives; rows 4 and 3 survive |
| **B — the default if nobody decides** | Everything marked ❌ slips past 15 Sep | 0 d | Demo checklist row 4 fails. AgentCore is unrestyled at the partner demo. The synthetic root superuser is live in a shared database on 15 Sep |
| **C** | Give `DECO-14` (UI restyle, 4.5 d) to the `FE` track and hire the difference | +14.5 d | Only viable alongside option A of 00 §7's programme-level extend |

**`DECO-14` is the one item this document argues should move owner rather than be cut.** It is 4.5 days of front-end work with no database component, no expand-contract mechanics and no production-boot risk. It belongs beside `FND-05`'s `@pwc/design-tokens` package, in the hands of whoever authored the token exclusions, not beside a migration that touches `alembic_version`.

---

## 2 · Every task in this workstream

| id | Title | Owner | Sprint | Days | Depends on |
|---|---|---|---|---:|---|
| DECO-01 | Phase 0 boot-path repair — the five hazards | Basu | 1 | 2.0 | FND-03, FND-07 |
| DECO-02 | G1 — the per-subject authorisation matrix | Basu | 1 | 1.0 | FND-07, production restore |
| DECO-03 | Shadow authorisation at `get_permissions_for_role` | Basu | 1 | 2.0 | DECO-02, PLAT bindings |
| DECO-04 | The `POST /api/v1/users/` facade, projection columns and `DEPT_ADMIN_FROM_BINDINGS` | Basu | 1 | 2.5 | DECO-01, PLAT identity |
| DECO-05 | Langfuse decoupling at every call site | Basu | 1 | 1.0 | DECO-04 |
| DECO-06 | `user.role`, `is_superuser` and the six denormalised columns become derived | Basu | 1 | 1.5 | DECO-03, DECO-04 |
| DECO-07 | `mcp-service` folder move to `platform/services/` | Basu | 2 | 0.5 | FND-01 |
| DECO-08 | Duplicate SQLModel reconciliation and the catalogue expand step | Basu | 2 | 2.0 | DECO-07, PLAT `platform_model_groups` |
| DECO-09 | Catalogue writer flip and the Registry Model dropdown repoint | Basu | 2 | 2.5 | DECO-08 |
| DECO-10 | `backend_service_api_key` — trace, scope, contain | Basu | 2 | 1.5 | PLAT service accounts |
| DECO-11 | `package` / `product_release` inventory sync after a folder move | Basu | 2 | 0.5 | DECO-07 |
| DECO-12 | Per-request org context — `set_config('app.org_id')` and the L2 direct read | Basu | 3 | 1.5 | DECO-09, PLAT read allow-list |
| DECO-13 | Phase 6 contract — tranche 1 | Basu | 3 | 1.5 | DECO-06, DECO-12 |
| DECO-14 | AgentCore UI restyle to PwC tokens | Basu *(recommend: FE)* | 3 | 4.5 | FND-05, FND-07 |
| DECO-15 | Product picker entry point and shell hand-off | Basu | 3 | 1.0 | DECO-14, FND-06 |
| DECO-16 | Langflow provenance and licence audit | Basu | 3 | 1.0 | none |
| DECO-17 | Whole-workstream rollback rehearsal | Basu | 3 | 1.0 | DECO-13 |
| | | | | **27.5** | |

---

## 3 · The gate model — gate by gate, in the order they ship

Seven gates, mapping one-to-one onto 07 §6.1–§6.7. Every row of the table below is answered for every gate in §3.2. **A gate does not open until the previous gate's dual-read counter has read zero across a full production release, and no gate may be opened on a date; every one is opened on a number.**

### 3.1 The eleven questions every gate must answer

| # | Question | Why it is asked |
|---:|---|---|
| 1 | What is **added** | Additive DDL only — nullable, server-defaulted |
| 2 | What **dual-writes** | Old path stays authoritative |
| 3 | What is **backfilled** | Never inside a migration; always a one-shot Job on a watermark |
| 4 | What **dual-reads** | Resolve both, serve the old answer, count disagreements |
| 5 | The **proof step** | The counter reads zero for a sustained window against production traffic |
| 6 | The **cutover** | One flag flip, nothing else in the release |
| 7 | The **contract** | The only step with an unclean reverse; always last, always gated on a number |
| 8 | The **flag** | Named, defaulted to today's behaviour |
| 9 | The **rollback** | What is executed, by whom, and in how long |
| 10 | The **non-regression test** | Which check must stay green from first commit to last |
| 11 | The **blast radius** | What is broken if the rollback is executed at the worst moment |

### 3.2 The seven gates

#### Gate DECO-G0 · Repair the ground *(DECO-01)*

| | |
|---|---|
| **Added** | `AGENTCORE_MANAGE_SCHEMA_ON_BOOT` (default `true` = today); `shared/db-conventions/agentcore_hard_delete_org.txt`, `…_dept.txt`, `…_user_fk.txt`; `EXCLUDED` sets for each |
| **Dual-writes** | none — this gate writes no data |
| **Backfills** | none |
| **Dual-reads** | `_check_schema_health` iterates `SQLModel.metadata.sorted_tables` and asserts the old three-entry `model_mapping` is a subset of the result for one release |
| **Proof** | AgentCore boots with `AGENTCORE_MANAGE_SCHEMA_ON_BOOT=false` and migrations run from an init container; `alembic_version` advances and a sentinel row written by the migration's data step exists |
| **Cutover** | Set `AGENTCORE_MANAGE_SCHEMA_ON_BOOT=false` in the deployment |
| **Contract** | Delete both `command.stamp(alembic_cfg, "heads")` fallbacks — `service.py:252` and `service.py:296` |
| **Flag** | `AGENTCORE_MANAGE_SCHEMA_ON_BOOT` |
| **Rollback** | Unset the flag. Both `stamp` deletions are reverted by `git revert` of one commit; no data has moved |
| **Non-regression** | `agentcore-golden` G-DB: 69 tables, `{"revisions":188,"heads":1,"bases":4,"merges":39,"dangling":0}` |
| **Blast radius at worst moment** | Rolling back after the `stamp` deletion restores a path that can mark 188 revisions applied without executing them. Roll back the flag, not the deletion |

#### Gate DECO-G1 · Shadow authorisation *(DECO-02, DECO-03)*

| | |
|---|---|
| **Added** | `AUTHZ_SOURCE ∈ {legacy, shadow, control_plane}` default `legacy`; `agentcore_authz_shadow_mismatch` Prometheus counter labelled `(subject_id, action, scope, source)`; the G1 matrix artefact `deploy/golden/authz-matrix.json` |
| **Dual-writes** | none |
| **Backfills** | none — `PLAT` owns the binding backfill; this gate consumes it |
| **Dual-reads** | Inside `get_permissions_for_role` — **not** inside `PermissionChecker`. 51 occurrences across 19 files, of which sixteen are API handlers doing body-level filtering, so a switch at the guard layer leaves sixteen handlers reading dropped tables |
| **Proof** | `agentcore_authz_shadow_mismatch` reads **0** for seven consecutive days of production traffic, **and** G2's endpoint-reachability run proves every role and every route in `api/router.py` was exercised in that window. A zero counter on an unexercised route is not evidence |
| **Cutover** | `AUTHZ_SOURCE=control_plane` |
| **Contract** | Deferred to Gate DECO-G6 |
| **Flag** | `AUTHZ_SOURCE` |
| **Rollback** | `AUTHZ_SOURCE=legacy`. Instantaneous, no data movement, no cache invalidation needed beyond a `PERMISSION_VERSION` bump |
| **Non-regression** | G1 (`DECO-02`) at zero divergence for every row of `public."user"`; `agentcore-golden` G-API with `Depends` chains unchanged |
| **Blast radius at worst moment** | Rolling back mid-request produces a mixed permission set for one request. Bump `PERMISSION_VERSION` in the same change; the Redis key is `role:{PERMISSION_VERSION}:{role}`, currently `v22` |

#### Gate DECO-G2 · Flip the writer *(DECO-04, DECO-05, DECO-06)*

| | |
|---|---|
| **Added** | `organization.platform_org_id`, `organization.source`; `department.platform_scope_id`, `.scope_type`, `.scope_path`; `user.org_id`, `user.platform_person_id` — all nullable, all server-defaulted, model change and migration in **one commit**. `public.v_user_directory`. `department.admin_user_id` becomes NULLABLE |
| **Dual-writes** | `POST /api/v1/users/` writes AgentCore's rows **and** calls the control plane synchronously inside AgentCore's existing transaction, stamped with an `outbox_seq` watermark |
| **Backfills** | `user.org_id`, `user.platform_person_id`, `organization.platform_org_id`, `department.platform_scope_id` — four one-shot idempotent Jobs on `agentcore_backfill_watermark`, each with an explicit `statement_timeout`, each `--dry-run` first against a production restore |
| **Dual-reads** | `_resolve_department_admin_user_id` resolves from live bindings under `DEPT_ADMIN_FROM_BINDINGS`, falling back to `department.admin_user_id`, counting disagreements |
| **Proof** | Nightly full-table checksum over the six denormalised user columns reads zero drift for one full release. **Not an `updated_at` window** — a repository-wide grep for `onupdate` across `services/database/models/` returns **0**, so no column self-maintains its own `updated_at` |
| **Cutover** | `DEPT_ADMIN_FROM_BINDINGS=true`, then `USERS_CREATE_VIA_CONTROL_PLANE=true`, in two separate releases |
| **Contract** | Deferred to Gate DECO-G6 |
| **Flag** | `DEPT_ADMIN_FROM_BINDINGS`, `USERS_CREATE_VIA_CONTROL_PLANE`, `LANGFUSE_PROVISIONING_ASYNC` |
| **Rollback** | Flip both flags false. The projection columns stay populated and unread; nothing is dropped at this gate |
| **Non-regression** | `agentcore-golden` G-API snapshot of **all** branches of `POST /api/v1/users/`, including create-or-reactivate with owner reassignment and the three reuse branches; plus `/whoami`, `/export-csv`, `/departments`, `/organizations` |
| **Blast radius at worst moment** | `user.org_id` existing while `hard_delete.py` still scans metadata issues `DELETE FROM "user" WHERE org_id = :org` unconditionally. **`DECO-01.4` is a hard prerequisite of this gate. No flag, no exception.** |

#### Gate DECO-G3 · The microservice relocations *(DECO-07, DECO-11)*

| | |
|---|---|
| **Added** | `platform/services/mcp-service/` (from `agentcore/src/services/mcp-service/`); a `package`-inventory assertion in each moved service's readiness probe |
| **Dual-writes** | none |
| **Backfills** | none |
| **Dual-reads** | none |
| **Proof** | `SELECT count(*) FROM package WHERE service_name='mcp-service'` is non-zero and its `commit_sha` matches the deployed image, sampled 15 minutes after the deployment |
| **Cutover** | Deployment config points at the new build context. **Ports, image names, URLs and `x-api-key` all unchanged** — verified three ways for `mcp-service`: `EXPOSE 8002`, `CMD [… "--port","8002"]`, `port: int = 8002` |
| **Contract** | Delete the placeholder `platform/services/mcp-service/README.md` written by `FND-01.4.a` |
| **Flag** | none — this is a deployment change, reverted by redeploying the previous image |
| **Rollback** | `git revert` the `git mv`; redeploy. ~15 minutes. The service is stateless with respect to its folder |
| **Non-regression** | `agentcore-golden` G-API unchanged (mcp-service is reached over HTTP by `mcp_service_client.py`, not imported); the ports check of `FND-06.3` |
| **Blast radius at worst moment** | The move is trivially reversible and the table unification is not. **They must never share a release.** 07 §6.6 rules this explicitly |

#### Gate DECO-G4 · Tokens and the service key *(DECO-10)*

| | |
|---|---|
| **Added** | `SERVICE_KEY_SCOPED` (default `false`); an `agentcore_service_key_action` counter labelled `(method, path_template)` |
| **Dual-writes** | none |
| **Backfills** | none |
| **Dual-reads** | `_validate_service_api_key` runs in shadow: it still returns the synthetic root user, and additionally logs the resolved route and required action to the counter |
| **Proof** | One full traffic cycle (defined as seven days, because `region-gateway`'s release and package proxies are used at release cadence, not continuously) with a stable, closed set of observed `(method, path_template)` pairs |
| **Cutover** | `SERVICE_KEY_SCOPED=true` — the key resolves to a scoped `platform_service_clients` row instead of `User(id=00000000-…, role="root", is_superuser=True)` |
| **Contract** | Delete `_validate_service_api_key` and its branch in `get_current_user` (`services/auth/utils.py:76-100`, branch at `:143-147`) |
| **Flag** | `SERVICE_KEY_SCOPED` |
| **Rollback** | `SERVICE_KEY_SCOPED=false`. Instantaneous |
| **Non-regression** | `agentcore-golden` G-API: the `Depends` chain of all 44 modules that use `get_current_user` / `CurrentActiveUser` must not change. A changed `Depends` chain **fails and requires the named security reviewer to re-baseline** |
| **Blast radius at worst moment** | The dual verifier of `X19` must ship as a **pure no-op release before minting moves**. `jwt.decode` at `services/auth/utils.py:177` passes no `audience=` and no `verify_aud: False`; reversing the order 401s every request in the product. That ordering is `PLAT`'s to own; this gate must not be scheduled before it |

#### Gate DECO-G5 · The catalogues *(DECO-08, DECO-09)*

| | |
|---|---|
| **Added** | `model_registry.org_id` made `NOT NULL` (verified nullable today at `model_registry/model.py:63`); `model_registry.lifecycle_state` — a **new** column, because `model_registry` has no `status` column at all; a one-directional trigger `model_registry → platform_model_groups` |
| **Dual-writes** | The trigger. AgentCore remains the sole writer and reads its own table |
| **Backfills** | `org_id` for NULL-org rows into a reserved `__unassigned__` scope with `lifecycle_state='deprecated'` and `is_platform_global=false`. Classification uses `COALESCE(created_by_id::text, created_by)` resolved against a user snapshot taken **before** any deletion |
| **Dual-reads** | `CATALOGUE_SOURCE ∈ {legacy, dual, cp}` with a divergence checker on every read of the Registry Model dropdown |
| **Proof** | Zero divergence for one release **and** the differential visibility test — a two-department, three-role, four-visibility fixture — green on a production restore |
| **Cutover** | `CATALOGUE_SOURCE=cp`; the trigger direction reverses so AgentCore's tables become trigger-fed shadows |
| **Contract** | Re-point `guardrail_catalogue.model_registry_id` at `platform_model_groups.id`, **then** drop `model_registry`, `mcp_registry`, `connector_catalogue` — **on evidence, never on a schedule**: baseline `pg_stat_user_tables.seq_scan` and `idx_scan` for each and drop only after a full retention window with a flat counter |
| **Flag** | `CATALOGUE_SOURCE` |
| **Rollback** | Flip the trigger direction back. **Both copies stay populated throughout, which is exactly what makes this revertible** |
| **Non-regression** | `agentcore-golden` G-API on `GET /api/registry`; the SQLModel contract test of `DECO-08.2`, which instantiates all three `ModelRegistry` classes and both `McpRegistry` classes and diffs them against `information_schema.columns` |
| **Blast radius at worst moment** | Contract is the one irreversible step in the whole programme. It is scheduled last and it is gated on a measurement |

#### Gate DECO-G6 · Contract *(DECO-13)*

| | |
|---|---|
| **Added** | nothing |
| **Dual-writes** | ceases |
| **Backfills** | none |
| **Dual-reads** | ceases |
| **Proof** | Each drop lands only after its dual-read metric has read zero for a full release, as a model change plus a migration in one commit with `alembic check` green |
| **Cutover** | n/a |
| **Contract order, fixed** | `role_permission` → `permission` → `role` → `user_organization_membership` → `user_department_membership` → `user.role` → `user.is_superuser` → the five denormalised columns → `department.admin_user_id`. **`user.created_by` is kept permanently** — it is a real FK used by delete-safety logic |
| **Flag** | `ALLOW_MULTI_WORKSPACE_ADMIN` (default `false`, so behaviour is bit-identical at cutover) |
| **Rollback** | **Rename-before-drop, and it only works because `FND-03.1` shipped `include_object`.** Retaining a `_legacy` table without the filter halts startup. The safer variant, available regardless: create the backup in a **separate schema**, which `env.py` cannot see because `include_schemas` is unset |
| **Non-regression** | `agentcore-golden` G-DB: dropped table or column **fails** and requires an explicitly reviewed baseline update; row-count decrease **fails**; digest change without a row-count change **fails** |
| **Blast radius at worst moment** | Unclean reverse by definition. Within this plan only **tranche 1** of the contract order is attempted (see `DECO-13`); everything from `user.role` rightwards is explicitly deferred past 15 Sep |

---

## 4 · Standing rules for this workstream

These are not restated inside every task. They apply to every commit under this prefix, and a pull request that breaks one is rejected on sight.

1. **Every AgentCore schema change ships the SQLModel change and the Alembic migration in the same commit.** `command.check()` is called at `services/database/service.py:284`, `:301` and `:360`, and `_run_migrations` converts a diff into `RuntimeError("There's a mismatch between the models and the database.")` at `:305`, **halting production startup**. It bites in both directions: a migration without a model change halts startup exactly as hard as a model change without a migration.
2. **No migration in this programme carries a data backfill.** Backfills are separate idempotent one-shot Jobs keyed on a watermark table. `_create_db_and_tables` fires on the first boot of every release that adds a table; the migration then hits `DuplicateTable`; both `init_alembic` and `_run_migrations` respond with `command.stamp(alembic_cfg, "heads")`, marking every intervening revision applied without executing it.
3. **Every migration calls `agentcore_reconcile_grants()` as its final step.** Grants are part of the migration, never a runbook step. `agentcore_reconcile_grants()` iterates the checked-in list at `shared/db-conventions/agentcore_tables.txt` (69 rows), **not** `pg_tables`.
4. **Every migration touching `role`, `permission` or `role_permission` bumps `PERMISSION_VERSION` in the same commit.** It is `"v22"` today at `services/auth/permissions.py:369`; the Redis key is `role:{PERMISSION_VERSION}:{role}`. Note that `clear_permission_cache` deletes `f"role:{role.lower()}"` — the wrong key — and iterates a hardcoded `["admin","manager","developer","viewer"]`, three of which are not roles in this product. **It clears nothing today.** Fixing it is `DECO-01.5`.
5. **`alembic heads` returns exactly one revision for AgentCore's lineage. Always.** Verified today: 188 revisions, 1 head, 4 bases, 39 merge revisions, 0 dangling parents.
6. **Branch from `main-new`, never `main`. Three-day maximum branch life.**
7. **The four physical-name hazards.** Eight of AgentCore's 69 `table=True` classes carry no explicit `__tablename__` and take SQLModel's lowercased-class-name default: `Agent`→`agent`, `Department`→`department`, `Evaluator`→`evaluator`, `File`→`file`, `Organization`→`organization`, `Permission`→`permission`, `Role`→`role`, `User`→`user`. **Five of those eight are identity tables this workstream moves**, and `user` is a PostgreSQL reserved word that must be written `public."user"` in every hand-written SQL statement, every checked-in table list and every `format('%I')` call. (The brief's figure of seven is wrong; the count is eight, verified by iterating every file under `services/database/models/` containing `table=True` and checking for `__tablename__`.)
8. **Do not rebrand `--datatype-*` (28 distinct), `--jse-*` (80 distinct), `--node-*` (2 distinct), `--status-*` (5 distinct) or the 17 `--ag-*` variables in `style/ag-theme-shadcn.css`.** Those are functional colour. Overriding them breaks how a user reads a flow graph.
9. **Shared design tokens are expressed in `px`, never `rem`.** `agentcore/src/frontend/src/style/index.css:8-10` sets `html { font-size: 14.5px }`; a `rem` scale renders 9.4% smaller in AgentCore than in Helix.
10. **Every flag in this workstream defaults to today's behaviour and is proven revertible in CI before the forward path merges.** A rollback that has never been executed is not a rollback.

### 4.1 The complete flag register for this workstream

| Flag | Default | Owner task | Cutover gate | Reverse |
|---|---|---|---|---|
| `AGENTCORE_MANAGE_SCHEMA_ON_BOOT` | `true` | DECO-01 | G0 | Unset |
| `AUTHZ_SOURCE` | `legacy` | DECO-03 | G1 | `legacy` |
| `DEPT_ADMIN_FROM_BINDINGS` | `false` | DECO-04 | G2 | `false` |
| `USERS_CREATE_VIA_CONTROL_PLANE` | `false` | DECO-04 | G2 | `false` |
| `LANGFUSE_PROVISIONING_ASYNC` | `false` | DECO-05 | G2 | `false` |
| `SERVICE_KEY_SCOPED` | `false` | DECO-10 | G4 | `false` |
| `CATALOGUE_SOURCE` | `legacy` | DECO-09 | G5 | `legacy` |
| `AGENTCORE_ORG_CONTEXT_SET_CONFIG` | `false` | DECO-12 | G5+ | `false` |
| `ALLOW_MULTI_WORKSPACE_ADMIN` | `false` | DECO-13 | G6 | `false` |
| `PWC_THEME` | `false` | DECO-14 | n/a | `false` |
| `AGENTCORE_BASENAME` | `""` | DECO-15 | n/a | `""` |
| `LEGACY_HS256_ACCEPT` *(PLAT owns; listed because DECO-10 depends on it)* | `true` | PLAT | G4 | `true` |

---

## 5 · The tasks

### DECO-01 · Phase 0 boot-path repair — the five hazards

| | |
|---|---|
| **Owner** | Basu |
| **Sprint** | 1 · Mon 10 Aug – Fri 21 Aug 2026 (lands D9 · Tue 11 Aug) |
| **Effort** | 2.0 engineer-days |
| **Depends on** | FND-03 (`include_object` shipped and soaked; `agentcore_tables.txt` generated), FND-07 (`agentcore-golden` required) |
| **Blocks** | DECO-04, and `PLAT`'s `user.org_id` (register row X23) |
| **Screens** | backend only |
| **Tables** | none altered; creates `agentcore_backfill_watermark` |

AgentCore's boot sequence contains five verified behaviours that were harmless while one product owned one database and are hostile the moment a second product's tables exist beside them. Four of the five destroy or skip migration state; the fifth silently widens a delete's blast radius whenever a column is added. This task ships all five repairs **before any other DECO task touches the schema**, because every later gate in this workstream ships a migration onto that boot sequence, and a migration that can be marked applied without executing is a data-loss event discovered months later. `FND-03.1` has already shipped `include_object` and soaked it, which closed a sixth hazard. This task closes the other five. It is deliberately the first task in the workstream and it produces no feature output whatsoever.

**Subtasks**

- **DECO-01.1** — Hazard 1 · `create_db_and_tables` runs *before* migrations
  - DECO-01.1.a — Read `services/database/utils.py:16-56` and confirm the order in the PR body: `create_db_and_tables_with_retry()` at `:23` → `check_schema_health()` at `:33` → `run_migrations(fix=…)` at `:40`. `_create_db_and_tables` at `service.py:418` iterates `SQLModel.metadata.sorted_tables` and calls `table.create(connection, checkfirst=True)` for every one, returning early only when nothing is missing — so it fires on the first boot of every release that adds a table.
  - DECO-01.1.b — Add `AGENTCORE_MANAGE_SCHEMA_ON_BOOT: bool = True` to `services/settings/base.py`, gating **both** `create_db_and_tables_with_retry()` and `run_migrations()` in `initialize_database`. Default `true` is today's behaviour exactly, so the release is a no-op.
  - DECO-01.1.c — Add `deploy/jobs/agentcore-migrate.yaml`: an init container running `alembic upgrade heads`, with `AGENTCORE_MANAGE_SCHEMA_ON_BOOT=false` on the serving pods. Record in the PR body that AgentCore has **no backend Dockerfile** today — six Dockerfiles exist, one per microservice, and `docker-build.yml:158-179` references a `./docker/` directory that does not exist — so this job is authored against the image the AgentCore platform team actually builds. **Which image that is, is Open question OQ-4.**
  - DECO-01.1.d — Add `test_boot_one_revision_behind`: boot against a database one revision behind, with a new table present in metadata, and assert `alembic_version` advanced **and** a sentinel row written by the migration's data step exists. A test that asserts only the version number passes on a `stamp`.

- **DECO-01.2** — Hazard 2 · the two `stamp("heads")` fallbacks
  - DECO-01.2.a — `service.py:252` — inside `init_alembic`, the `DuplicateTable` branch calls `command.stamp(alembic_cfg, "heads")`. Replace with `raise`, carrying the original exception and a message naming the duplicated table.
  - DECO-01.2.b — `service.py:296` — inside `_run_migrations`, the bare `except Exception` branch calls `command.stamp(alembic_cfg, "heads")`. Replace with `raise`.
  - DECO-01.2.c — Both replacements ship in the **same commit** as DECO-01.1.b, so the flag that avoids the trigger condition and the removal of the silent recovery land together. Shipping the removal alone converts a silent skip into a production outage.
  - DECO-01.2.d — Add `test_duplicate_table_does_not_stamp`: pre-create one table that revision *N* creates, run the upgrade, assert it raises and that `alembic_version` did **not** advance to head.

- **DECO-01.3** — Hazard 3 · `_check_schema_health` hardcodes three models
  - DECO-01.3.a — `service.py:201-229` contains a three-entry `model_mapping` naming `models.Agent`, `models.User` and `models.ModelRegistry`, invoked at `utils.py:33-38` where any exception becomes `RuntimeError` **before** migrations run. Deleting the `ModelRegistry` SQLModel class in `DECO-13` would stop production booting.
  - DECO-01.3.b — Replace the hardcoded map with an iteration over `SQLModel.metadata.sorted_tables`, skipping tables in `LEGACY_RETAINED_OBJECTS`.
  - DECO-01.3.c — Fix the second defect in the same function: its return value is discarded by `check_schema_health`, so it can only ever fail by raising. Return a structured report and log it at info level.
  - DECO-01.3.d — For one release, run both and assert the old three-entry map is a subset of the new result — the dual-read of Gate DECO-G0.

- **DECO-01.4** — Hazard 4 · `hard_delete.py`'s **three** runtime metadata scans *(the item X23 mis-dates)*
  - DECO-01.4.a — Enumerate the three, with line numbers, in the PR body. `_delete_org_scoped_rows` at `services/auth/hard_delete.py:18-23` builds `[table for table in SQLModel.metadata.sorted_tables if "org_id" in table.c]` then issues `delete(table).where(table.c.org_id == org_id)`. `_delete_department_scoped_rows` at `:26-31` does the same for `department_id`. `hard_delete_user` at `:73-86` iterates `reversed(SQLModel.metadata.sorted_tables)` and inspects every column's `foreign_keys` for one pointing at `user.id` — nullable FK → `UPDATE … SET col = NULL`; **non-nullable FK → `DELETE` the whole row**.
  - DECO-01.4.b — Replace each with a checked-in explicit list plus an explicit `EXCLUDED` set: `shared/db-conventions/agentcore_hard_delete_org.txt`, `agentcore_hard_delete_dept.txt`, `agentcore_hard_delete_user_fk.txt`. Generate each **once** from a production restore by running the existing scan, and commit the output with the generating query as a header comment.
  - DECO-01.4.c — Add `test_hard_delete_lists_are_complete`: recompute each of the three scans against live metadata and **fail** when a table appears that is in neither the list nor the `EXCLUDED` set. This is the whole point — the hazard is not that the scans delete too much, it is that **the set of tables they delete from is decided at runtime rather than checked in**, so a schema change silently changes the blast radius with no code review and no test.
  - DECO-01.4.d — State the specific trigger in the PR body: `public."user"` has **no `org_id` today**, so it is not in scan 1's list. `DECO-04.2` adds `user.org_id`. The instant that column exists, `hard_delete_organization` begins issuing `DELETE FROM "user" WHERE org_id = :org` — unconditionally, bypassing the `delete_member_users` flag and the `skip_user_ids` set, and deleting the acting operator's own row. **`public."user"` goes into `EXCLUDED` for scan 1, explicitly, with a comment naming `DECO-04.2`.**
  - DECO-01.4.e — Record the second-order hazard so triage is unambiguous later: `hard_delete_user` first walks `Organization.owner_user_id` (`:51-57`) and `Department.admin_user_id` (`:62-68`), cascading into `hard_delete_organization` / `hard_delete_department` for anything the user owns or administers — **so deleting one person can destroy a tenant.** Both `organization.owner_user_id` and `organization.created_by` are NOT NULL FKs to `user.id`. The only protection any of this has is that org deletion skips `root`, and department deletion additionally skips `super_admin`, when cascading into member users.
  - DECO-01.4.f — Record, and do not fix here, that `services/auth/soft_delete.py` defines `soft_delete_user_hierarchy()` at line 89 with **zero importers**. It is dead code. The identifiers `soft_deleted` / `is_reusing_soft_deleted` in `api/users.py` (`:317`, `:1219`) refer to a *reuse* branch keyed on inactive rows, not to that module. Users are hard-deleted at `api/users.py:1021` — `await session.delete(target_user)`, a physical row deletion with no tombstone and no `deleted_at`. **Anything assuming a deleted AgentCore user leaves a resolvable identity behind is wrong today.**

- **DECO-01.5** — Hazard 5 · the permission cache that clears nothing, and the PATCH that escalates
  - DECO-01.5.a — `clear_permission_cache` deletes `f"role:{role.lower()}"` while the real key is `f"role:{PERMISSION_VERSION}:{role}"` (`permissions.py:369`, `PERMISSION_VERSION = "v22"`), and it iterates a hardcoded `["admin","manager","developer","viewer"]` — three of which are not roles in this product. **It clears nothing today.** Fix both halves.
  - DECO-01.5.b — Add the CI rule `test_permission_version_bumped_with_rbac_migration`: every migration touching `role`, `permission` or `role_permission` bumps `PERMISSION_VERSION` in the same commit.
  - DECO-01.5.c — `PATCH /api/users/{id}`: the assignable-role gate and the `is_superuser` recompute both sit inside `if update_password:`. A PATCH that changes `role` without sending a password skips both. **This is a privilege-escalation path and the mechanical source of the `role`↔`is_superuser` divergence.** Lift both out of the conditional. Until this is fixed, `PLAT`'s binding backfill will faithfully replicate escalated roles.
  - DECO-01.5.d — Replace the five `print()` statements in `services/auth/decorators.py` — which leak usernames, roles and full permission lists to stdout — with structured logging at debug level.
  - DECO-01.5.e — Delete the duplicate `department_name` declaration on `User` (declared twice: line 38 and the indexed line 44), the dead `require_permission` helper at `services/auth/utils.py:65-74`, and `verify_permissions()` at `decorators.py:58-71`. All three have zero call sites, verified.

- **DECO-01.6** — The watermark table every later backfill uses
  - DECO-01.6.a — Create `agentcore_backfill_watermark(job_name text PRIMARY KEY, last_id uuid, last_run_at timestamptz NOT NULL DEFAULT now(), rows_done bigint NOT NULL DEFAULT 0, completed boolean NOT NULL DEFAULT false)`. SQLModel change and Alembic migration in one commit, per standing rule 1.
  - DECO-01.6.b — Add it to `shared/db-conventions/agentcore_tables.txt` and to all three `hard_delete` `EXCLUDED` sets, and call `agentcore_reconcile_grants()` as the migration's final step. The expected row count of `agentcore_tables.txt` moves 69 → 70; assert the new number inside the migration so a future edit fails loudly.

**Acceptance criteria**
- `AGENTCORE_MANAGE_SCHEMA_ON_BOOT` exists, defaults `true`, and gates both `create_db_and_tables_with_retry()` and `run_migrations()`.
- `grep -n "command.stamp" services/database/service.py` returns zero matches.
- `grep -n "model_mapping" services/database/service.py` returns zero matches.
- Three checked-in list files exist under `shared/db-conventions/`, each carrying its generating SQL as a header comment.
- `test_hard_delete_lists_are_complete` fails when a table carrying an `org_id` column is added and not listed — demonstrated on a scratch branch, with the failure recorded in the PR body.
- `public."user"` appears in `EXCLUDED` for the org-scoped scan, with a comment naming `DECO-04.2`.
- `clear_permission_cache` deletes `role:{PERMISSION_VERSION}:{role}` for all seven roles in `ROLE_PERMISSIONS`.
- `PATCH /api/users/{id}` applies the assignable-role gate and the `is_superuser` recompute on a body that changes `role` and omits `password`, proved by a test.
- `grep -rn "print(" services/auth/decorators.py` returns zero matches.
- `agentcore-golden` G-DB reports 70 tables and `{"revisions":189,"heads":1,"bases":4,"merges":39,"dangling":0}`.

**Smoke tests**

```bash
# 1 · The two silent-recovery paths are gone
grep -n "command.stamp" agentcore/src/backend/base/agentcore/services/database/service.py; echo "exit=$?"
# PASS: no output, exit=1

# 2 · The hardcoded schema-health map is gone
grep -n "model_mapping" agentcore/src/backend/base/agentcore/services/database/service.py; echo "exit=$?"
# PASS: no output, exit=1

# 3 · The three hard-delete scans are checked in, not computed at runtime
grep -n "SQLModel.metadata.sorted_tables" \
  agentcore/src/backend/base/agentcore/services/auth/hard_delete.py; echo "exit=$?"
# PASS: no output, exit=1
wc -l shared/db-conventions/agentcore_hard_delete_org.txt \
      shared/db-conventions/agentcore_hard_delete_dept.txt \
      shared/db-conventions/agentcore_hard_delete_user_fk.txt
# PASS: three non-zero counts

# 4 · "user" is excluded from the org scan, and the exclusion is deliberate
grep -n 'public."user"' shared/db-conventions/agentcore_hard_delete_org.txt
# PASS: one line, inside the EXCLUDED block, carrying a comment naming DECO-04.2

# 5 · A newly added org_id table is caught
pytest agentcore/tests/test_hard_delete_lists.py -k complete
# PASS: green on the current tree; red when a scratch table carrying org_id is added

# 6 · The flag is a no-op at its default
AGENTCORE_MANAGE_SCHEMA_ON_BOOT=true pytest agentcore/tests/test_boot_sequence.py
# PASS: behaviour identical to the pre-change baseline recorded in the PR body

# 7 · A stamp cannot hide a skipped revision
pytest agentcore/tests/test_boot_sequence.py -k one_revision_behind
# PASS: alembic_version advanced AND the sentinel row exists

# 8 · The permission cache clears the key that actually exists
python -c "from agentcore.services.auth.permissions import PERMISSION_VERSION; print(PERMISSION_VERSION)"
# PASS: prints v23 — bumped from v22 in this commit, per standing rule 4

# 9 · Nothing regressed
pytest deploy/golden/ && npx playwright test agentcore/src/frontend/tests/golden/
# PASS: all green; G-DB reports 70 tables and 189 revisions
```

**Done when** — AgentCore boots with schema management disabled and migrations running from an init container; no code path in the repository can mark a revision applied without executing it; and the three delete blast radii are files in git rather than the result of a runtime scan.

---

### DECO-02 · G1 — the per-subject authorisation matrix

| | |
|---|---|
| **Owner** | Basu |
| **Sprint** | 1 · Mon 10 Aug – Fri 21 Aug 2026 (lands D10 · Wed 12 Aug) |
| **Effort** | 1.0 engineer-day |
| **Depends on** | FND-07 (the `agentcore-golden` infrastructure), a production database restore |
| **Blocks** | DECO-03, DECO-06 — and therefore demo checklist row 3 |
| **Screens** | backend only |
| **Tables** | none; reads `public."user"`, `role`, `permission`, `role_permission`, `user_organization_membership`, `user_department_membership` |

`FND-07` built three artefacts: G-ROUTE (57 frontend routes × 3 personas), G-API (51 routers with their `Depends` chains) and G-DB (69 tables, 188 revisions). **It did not build G1.** 07 §6.1 item 0.6 defines G1 as the full resolved permission set, for **every row of `public."user"` on a production restore**, under legacy and under the control plane, compared exactly — and it says why in a sentence this task exists to honour: *"Not seven roles — N users. A role×permission matrix cannot detect a subject whose bindings differ from their scalar role, a subject holding different roles at different scopes, or scope flattening; it would read zero mismatches while every one of those shipped."* `FND-07.2.c` samples **three** real subjects. Three is not N. This task closes the gap, and it must close it before `DECO-03` flips a single read.

**Subtasks**

- **DECO-02.1** — Establish the substrate
  - DECO-02.1.a — Obtain a production database restore. **This is a prerequisite, not a test artefact, and 00 §7 records that nobody currently owns providing it.** Escalate on day one of Sprint 1 if it is not in hand; this workstream cannot proceed past `DECO-02` without it. Open question OQ-2.
  - DECO-02.1.b — Restore into an isolated instance. Record in `deploy/golden/PROVENANCE.md`: the restore point-in-time, the row count of `public."user"`, and the row counts of `role`, `permission`, `role_permission` and both membership tables, together with who provided the restore and when.
  - DECO-02.1.c — **Resolve permissions from the database, not from the constant.** `get_permissions_for_role` reads the `role`/`permission`/`role_permission` join through `_get_permissions_for_role_db` for every non-`root` role; only `root` merges the in-code `ROLE_PERMISSIONS` dict. A snapshot taken from `ROLE_PERMISSIONS` proves nothing about production.

- **DECO-02.2** — Take the legacy snapshot
  - DECO-02.2.a — For every row of `public."user"`, resolve `normalize_role(user.role)` and then the full effective action set after `PERMISSION_ALIASES` expansion. `PERMISSION_ALIASES` has 48 entries; `ROLE_ALIASES` is an **empty dict**, so role identity is the exact literal string after `normalize_role()` lowercases, strips and converts spaces and hyphens to underscores. Assert the alias count inside the exporter so a future edit fails loudly.
  - DECO-02.2.b — Handle `root` explicitly and separately. `get_permissions_for_role('root')` reads `select(Permission.key)` — **every row of the `permission` table**, with no `product`, `org` or any other filter — and merges it with `ROLE_PERMISSIONS["root"]` before expanding aliases (`permissions.py:453-462`). Record the resolved key count per root subject, because that number changes the instant Helix inserts a permission row, which is precisely what 07 §6.3 step 6 namespaces `agentcore.<key>` to prevent.
  - DECO-02.2.c — Emit `deploy/golden/authz-matrix.json` as `{subject_id: {scalar_role, resolved_actions[], membership_role_ids[], org_ids[], dept_ids[]}}`, sorted deterministically, UUIDs preserved, email addresses **hashed**. The artefact goes into git and must not carry a directory of corporate identities.

- **DECO-02.3** — Take the three gating measurements 07 §6.3 requires
  - DECO-02.3.a — Count users with **more than one active org membership**. `whoami` collapses to `.first()`, so multi-org is structurally unrepresentable in the current API — but rows may exist.
  - DECO-02.3.b — Count users whose **scalar `user.role` disagrees with their membership `role_id`**. This is the population the divergence rule exists for: the live binding is created from the **scalar**, because the scalar is what `PermissionChecker` actually enforced; taking the membership would silently change effective access, which is a regression.
  - DECO-02.3.c — Count users with **zero active org memberships**. `POST /api/azure/sso` self-provisions a bare `User` with no memberships at all and `NEW_USER_IS_ACTIVE` defaulting to `True`, so any Entra principal who has ever hit that endpoint has such a row. They are unrepresentable in a tenant-scoped `platform_org_identities` and would lose their live token at the Phase 4 cutover.
  - DECO-02.3.d — Record the live vocabulary defect in the same report: org memberships filter `{accepted, active}`; department memberships filter `{active}` only. A `pending` org membership is a real state the fixture set must carry.
  - DECO-02.3.e — Publish all three counts at the Sprint 1 checkpoint. **Each of them decides whether a later step is a footnote or a project**, and none of them can be guessed.

- **DECO-02.4** — Wire G1 into CI and prove it catches things
  - DECO-02.4.a — Add `agentcore-golden-authz` as a required check on the `agentcore-backend` path filter, comparing the resolved matrix against the committed baseline. Judging rule: **any difference in any subject's action set fails.** Re-baselining requires the `golden-baseline-update` label plus an approver who is not the author.
  - DECO-02.4.b — Deliberate-break drill, run once and kept as documented evidence: change one row of `role_permission` on the restore and assert the check fails naming the affected subjects. **A safety net that has never caught anything is not known to work.**
  - DECO-02.4.c — Record the known blind spot in the baseline, with numbers. `super_admin` and `department_admin` are **set-identical** at 47 permission keys each; `developer` and `business_user` are set-identical at 29 each. AgentCore cannot tell either pair apart by permission at all — whatever scoping separates them lives entirely in Python (`_require_single_department_for_admin()`, `_get_scope_memberships()`). **G1 will therefore not detect a `super_admin`→`department_admin` mis-mapping. Say so in the baseline comment rather than letting a green check imply otherwise.**

**Acceptance criteria**
- `deploy/golden/authz-matrix.json` contains exactly one entry per row of `public."user"` on the restore.
- Resolution reads `_get_permissions_for_role_db` for non-root subjects; a test asserts the code path taken.
- Root subjects carry a recorded permission-key count derived from `select(Permission.key)`.
- The three gating counts are published as absolute numbers, never percentages.
- No email address appears in plaintext anywhere in the artefact.
- `agentcore-golden-authz` is a required check and cannot be re-baselined by its own author.
- The deliberate break failed the check, and the evidence is in the PR body.
- The two indistinguishable role pairs are recorded as a known blind spot, with the numbers 47/47 and 29/29.

**Smoke tests**

```bash
# 1 · One entry per user, no sampling
psql "$RESTORE_URL" -tAc 'SELECT count(*) FROM public."user"'
jq 'length' deploy/golden/authz-matrix.json
# PASS: the two numbers are equal

# 2 · No plaintext identities in a git-tracked artefact
grep -cE '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+' deploy/golden/authz-matrix.json
# PASS: 0

# 3 · The three gating counts exist and are absolute
jq '.gating' deploy/golden/authz-matrix-report.json
# PASS: {"multi_org_users":N,"scalar_vs_membership_divergent":N,"zero_membership_users":N}

# 4 · The two identical role pairs are exactly as recorded
python - <<'PY'
import ast, pathlib
src = pathlib.Path("agentcore/src/backend/base/agentcore/services/auth/permissions.py").read_text()
for n in ast.walk(ast.parse(src)):
    if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "ROLE_PERMISSIONS":
        rp = ast.literal_eval(n.value)
        print({k: len(v) for k, v in rp.items()})
        print("super_admin == department_admin:", set(rp["super_admin"]) == set(rp["department_admin"]))
        print("developer   == business_user   :", set(rp["developer"]) == set(rp["business_user"]))
PY
# PASS: super_admin 47, department_admin 47, True; developer 29, business_user 29, True

# 5 · The net catches a real change
psql "$RESTORE_URL" -c "DELETE FROM role_permission WHERE ctid = (SELECT ctid FROM role_permission LIMIT 1)"
pytest deploy/golden/test_authz_matrix.py; echo "exit=$?"
# PASS: exit != 0, and the failure names the affected subject ids
```

**Done when** — a reviewer can open one file in git that states, for every named human in the production database, exactly which actions they can perform today, and CI fails the moment any one of them changes.

---

### DECO-03 · Shadow authorisation at `get_permissions_for_role`

| | |
|---|---|
| **Owner** | Basu |
| **Sprint** | 1 · Mon 10 Aug – Fri 21 Aug 2026 (lands D13 · Mon 17 Aug) |
| **Effort** | 2.0 engineer-days |
| **Depends on** | DECO-02, `PLAT` identity + `platform_role_bindings` with all four triggers (register row X15, land-by D13) |
| **Blocks** | DECO-06, DECO-13; demo checklist row 3 |
| **Screens** | backend only |
| **Tables** | none |

The switch from AgentCore's `varchar(50)` role to the control plane's scoped bindings happens at exactly one place, and choosing that place correctly is the largest scope decision in the migration. It is **`get_permissions_for_role`, not `PermissionChecker`.** Verified today: `get_permissions_for_role` appears **51 times across 19 files**, and sixteen of those files are API handlers doing body-level filtering — `control_panel.py`, `connector_catalogue.py`, `guardrails_catalogue.py`, `files_user.py`, `help_support.py`, `login.py`, `human_in_loop.py`, `mcp_registry.py`, `model_registry.py`, `projects.py`, `packages.py`, `releases.py`, `vector_db_catalogue.py`, `timeout_settings.py`, `users.py`, `roles.py` — not route guards. Putting the flag inside `PermissionChecker` would migrate the guard layer, which is used in only **6 of 50 routers**, and leave sixteen handlers reading dropped tables at contract. The flag lives inside the resolver, so there is exactly one switch point in the product.

**Subtasks**

- **DECO-03.1** — The three-state flag and the mismatch counter
  - DECO-03.1.a — Add `AUTHZ_SOURCE: Literal["legacy","shadow","control_plane"] = "legacy"` to `services/settings/base.py`. Default is today's behaviour exactly.
  - DECO-03.1.b — In `shadow`, `get_permissions_for_role` computes both the legacy set and the control-plane set via `pcp-client`'s `/me/capabilities`, **serves the legacy set**, and records every disagreement to `agentcore_authz_shadow_mismatch` labelled `(subject_id, action, direction)` where `direction ∈ {only_legacy, only_control_plane}`.
  - DECO-03.1.c — The control-plane resolution must be **non-blocking on the hot path**: `pcp-client` resolves from a process-local LRU keyed `(sub, cap_epoch)`, backed by a product-namespaced Redis layer, backed by HTTP. `cap_epoch` is a token claim, so a capability change invalidates by construction. A shadow comparison that adds a network round trip to every authorisation check will be turned off by whoever is on call, and then the evidence stops.
  - DECO-03.1.d — If the control-plane resolution fails or times out (200 ms budget), record `agentcore_authz_shadow_unavailable` and **serve legacy silently**. Shadow mode must never be able to take the product down. A test asserts a control-plane outage produces zero user-visible change in `shadow`.

- **DECO-03.2** — `PermissionChecker`'s signature, and the privilege widening it would otherwise introduce
  - DECO-03.2.a — `PermissionChecker` takes no scope; the control plane's bindings are scoped. Preserving the signature exactly forces a union across all of a subject's bindings — so a person who is `workspace_admin` on workspace A and `creator` on workspace B would hold `view_admin_page` globally. **That is a straightforward privilege widening introduced by the migration and it must not ship.**
  - DECO-03.2.b — Change the signature to `PermissionChecker(perms, all_required=True, scope: ScopeResolver | None = None)`, where `scope=None` resolves at **org scope only** — provably a subset of today's flat behaviour for single-workspace users, and the safe default.
  - DECO-03.2.c — Migrate routes to explicit scopes in tranches. Tranche 1 is the six routers that already use `PermissionChecker`: `orchestrator.py` (11 uses), `users.py` (10), `roles.py` (9), `organizations.py` (2), `observability_provisioning.py` (2), `departments.py` (2). Each tranche is gated by a G2 run showing an unchanged returned id set on every collection endpoint.
  - DECO-03.2.d — Do **not** port `api/roles.py`'s Access Control routes. `_ensure_access_control_actor:502` hard-restricts every one of its eight routes to `role == 'root'`, so the elaborate `super_admin` scoping beneath it is unreachable dead code. 07 §3.1 rules: delete rather than port. Record the deletion as a `agentcore-golden` G-API removed-route finding requiring the security reviewer's re-baseline.

- **DECO-03.3** — The `root` short-circuit, preserved exactly
  - DECO-03.3.a — `root` never reaches `_get_permissions_for_role_db`; authority flows from a literal string comparison. The literal `"root"` appears **231 times across 58 Python files**, of which 11 are direct `normalize_role(...) == "root"` short-circuits, and `normalize_role(` itself has 143 call sites. **Do not attempt to remove the short-circuit in this workstream.** It is out of scope and its removal is not funded.
  - DECO-03.3.b — Constrain the root union to `WHERE product = 'agentcore'` in the control-plane branch, so an AgentCore root does not silently acquire `lake.compile` the moment Helix inserts an action row. Assert in a test that a Helix-namespaced action never appears in an AgentCore root's resolved set.
  - DECO-03.3.c — Preserve the `view_assets_files_tab → view_files_tab` shim as an explicit alias row in `platform_action_aliases`, with a test asserting both keys resolve.

- **DECO-03.4** — The proof, and the rule for reading it
  - DECO-03.4.a — Advance from `shadow` to `control_plane` only when `agentcore_authz_shadow_mismatch` reads **zero for seven consecutive days of production traffic**, **and** a G2 run in the same window proves every role and every route in `api/router.py` was exercised. A zero counter on an unexercised route is not evidence; it is silence.
  - DECO-03.4.b — Publish the coverage number alongside the mismatch number at every stand-up during the soak: *"routes exercised 41 of 51 routers; mismatches 0"* is a legible sentence, and *"mismatches 0"* alone is not.
  - DECO-03.4.c — Bump `PERMISSION_VERSION` in the cutover commit so no cached legacy set survives the flip.
  - DECO-03.4.d — The rollback is `AUTHZ_SOURCE=legacy` plus a `PERMISSION_VERSION` bump. Exercise it in CI — flip forward, flip back, assert G1 is at zero divergence in both positions — **before** the forward path merges.

**Acceptance criteria**
- `AUTHZ_SOURCE` exists with three states, defaults `legacy`, and is read in exactly one place: inside `get_permissions_for_role`.
- `grep -rn "AUTHZ_SOURCE" agentcore/src/backend --include=*.py` returns matches in `settings/base.py` and `services/auth/permissions.py` only.
- A control-plane outage in `shadow` produces zero user-visible change, proved by a test that stubs a 503.
- `PermissionChecker`'s new signature defaults `scope=None` and resolves at org scope; a test proves the resolved set for a two-workspace subject is a subset of today's flat set.
- An AgentCore root's resolved action set contains zero actions whose key does not begin `agentcore.`, proved with a Helix action row present in `platform_action_catalogue`.
- `view_assets_files_tab` and `view_files_tab` both resolve.
- `agentcore-golden-authz` (G1) reads zero divergence at `legacy`, at `shadow` and at `control_plane`.
- The forward and reverse flag flips are both exercised in CI in the same job.
- The eight Access Control routes are deleted with a security-reviewer-approved G-API re-baseline.

**Smoke tests**

```bash
# 1 · One switch point, and it is the resolver
grep -rn "AUTHZ_SOURCE" agentcore/src/backend --include=*.py
# PASS: exactly two files — services/settings/base.py and services/auth/permissions.py

# 2 · The resolver's call-site count is what this task assumed
grep -rn "get_permissions_for_role" agentcore/src/backend --include=*.py | wc -l   # PASS: 51
grep -rln "get_permissions_for_role" agentcore/src/backend --include=*.py | wc -l  # PASS: 19

# 3 · Shadow mode survives a control-plane outage
pytest agentcore/tests/test_authz_shadow.py -k control_plane_503
# PASS: legacy answer served, agentcore_authz_shadow_unavailable incremented, no 5xx

# 4 · No privilege widening from the union
pytest agentcore/tests/test_permission_checker_scope.py -k two_workspace_subject
# PASS: resolved set at scope=None is a strict subset of the flat legacy set

# 5 · Helix actions never leak to an AgentCore root
pytest agentcore/tests/test_root_union.py -k product_filter
# PASS: zero actions not prefixed "agentcore." with a helix_ action row present

# 6 · The rollback is exercised, not asserted
pytest agentcore/tests/test_authz_flag_roundtrip.py
# PASS: legacy → control_plane → legacy, G1 divergence zero at all three positions

# 7 · Coverage is reported beside the mismatch count
curl -s localhost:7860/metrics | grep -E "agentcore_authz_shadow_(mismatch|unavailable)"
# PASS: both counters present; mismatch total 0 during the soak
```

**Done when** — `AUTHZ_SOURCE=control_plane` is live in production, the mismatch counter has read zero for seven days with G2 proving every route was exercised, and flipping the flag back is a thirty-second operation that has already been performed once in CI.

---

### DECO-04 · The `POST /api/v1/users/` facade, projection columns and `DEPT_ADMIN_FROM_BINDINGS`

| | |
|---|---|
| **Owner** | Basu |
| **Sprint** | 1 · Mon 10 Aug – Fri 21 Aug 2026 (`DEPT_ADMIN_FROM_BINDINGS` lands D14 · Tue 18 Aug per X22) |
| **Effort** | 2.5 engineer-days |
| **Depends on** | DECO-01 (hard prerequisite — no flag, no exception), `PLAT` identity and `POST /platform/v1/orgs/{org}/workspaces` |
| **Blocks** | DECO-05, DECO-06, DECO-13; `PLAT`'s workspace creation (register row X22) |
| **Screens** | backend only — but it is what makes **Domain & Workspace Management** *(group C, P0)* work in both products |
| **Tables** | alters `organization`, `department`, `public."user"`; creates view `public.v_user_directory` |

Organisations and departments come into existence **only** as side effects of `POST /api/v1/users/`. `api/organizations.py` and `api/departments.py` declare exactly one route each and both are `@router.delete` — verified at `organizations.py:19` and `departments.py:21`. There is no create, no update and no list-and-manage API for either object, and there is no `DepartmentsPage` and no `OrganizationsPage` among the 40 page directories in the frontend. This task turns that one handler into a facade over the control plane without changing a single byte of its response, adds the projection columns that let 61 AgentCore tables carrying `org_id` and ~66 FK columns pointing at `user.id` stay exactly where they are, and repoints department-admin resolution at live bindings so that `PLAT` can enable workspace creation. Four properties of the existing handler are easy to miss and each one is a production behaviour that must survive verbatim.

**Subtasks**

- **DECO-04.1** — Record the four behaviours the facade must reproduce, before writing any code
  - DECO-04.1.a — Organisation lookup is by **normalised name** against a **globally unique** `organization.name`. A facade that looks up by id creates a duplicate org on the second call.
  - DECO-04.1.b — A **suspended org is silently reactivated** rather than rejected. This is the create-or-reactivate branch, and it is one of the branches `FND-07.2.d` snapshots.
  - DECO-04.1.c — `owner_user_id` is **reassigned to the newly created user** on that branch. A facade that preserves the previous owner changes who can delete the tenant.
  - DECO-04.1.d — Departments carry `uq_department_org_name`, so the same normalisation applies one level down.
  - DECO-04.1.e — `_resolve_user_organization_name` runs at the **end** of the handler and feeds the notification email, inside the same transaction that created the org. **Under a purely asynchronous projection that read returns NULL — a silent behaviour change with no error anywhere.** This is why the control-plane call returns its full payload synchronously.
  - DECO-04.1.f — Also record the `root` side effect: when a `root` user creates an organisation, the handler writes an org membership row **for root itself** into `user_organization_membership` with the `root` role entity. AgentCore's root accumulates a membership in every tenant it ever provisions. The control plane's Root sits **outside** the org model entirely. **Do not migrate one into the other**; the facade preserves today's behaviour and the divergence is recorded for `PLAT`'s `break_glass` design.

- **DECO-04.2** — The projection columns, additive and nullable
  - DECO-04.2.a — `organization.platform_org_id uuid NULL`, `organization.source text NOT NULL DEFAULT 'agentcore'`. SQLModel change and migration in one commit; `agentcore_reconcile_grants()` as the final step.
  - DECO-04.2.b — `department.platform_scope_id uuid NULL`, `department.scope_type text NULL CHECK (scope_type IN ('domain','workspace'))`, `department.scope_path text NULL`. **`scope_path` is `text`, not `ltree`, on the AgentCore side** — AgentCore has no `ltree` in its metadata and adding a non-standard type to `SQLModel.metadata` risks an autogenerate diff. The `ltree` column lives on `platform_workspaces`; this is a projection.
  - DECO-04.2.c — `user.org_id uuid NULL`, `user.platform_person_id uuid NULL`. **Ships only after `DECO-01.4` has merged and deployed.** Add a CI guard, `test_user_org_id_requires_hard_delete_lists`, that fails if the migration adding `user.org_id` is present while `hard_delete.py` still contains a metadata scan.
  - DECO-04.2.d — `department.admin_user_id` becomes NULLABLE. Today it is `NOT NULL`, and `_resolve_department_admin_user_id` (`api/approvals.py:1164`) raises `400 "No department admin configured for requester department"` when it is absent — the same message appears independently at `api/mcp_registry.py:473` and `api/model_registry.py:274`, so **three call paths** must be repointed, not one.
  - DECO-04.2.e — Every backfill for these six columns is a **separate one-shot idempotent Job** keyed on `agentcore_backfill_watermark`, with an explicit `statement_timeout`, run `--dry-run` first against a production restore, emitting a diff report and an exception count. **No migration in this programme carries a data backfill.**

- **DECO-04.3** — `DEPT_ADMIN_FROM_BINDINGS`, the flag `PLAT` is waiting on
  - DECO-04.3.a — Add `DEPT_ADMIN_FROM_BINDINGS: bool = False`. When true, all three call paths resolve the approver from live `platform_role_bindings`: `workspace_admin` at that scope, falling back to the nearest ancestor scope, then to org `super_admin`.
  - DECO-04.3.b — Dual-read for one release: resolve from bindings **and** from `department.admin_user_id`, serve the column, count disagreements to `agentcore_dept_admin_divergence`.
  - DECO-04.3.c — **The ordering constraint is absolute.** `DEPT_ADMIN_FROM_BINDINGS` and the NULLABLE migration must ship **before** `POST /platform/v1/orgs/{org}/workspaces` is enabled. Otherwise the first workspace created without an admin wedges the outbox consumer on a poison message and has no approval path at all. Land-by **D14 · Tue 18 Aug** (register row X22).
  - DECO-04.3.d — Preserve today's self-approval behaviour exactly at this gate and record it as a known defect rather than fixing it here: a `department_admin` who requests a department-scoped model approval today gets `request_to = themselves`. **Maker ≠ checker is `PLAT`'s to enforce, in the database, at the approval engine.** Fixing it inside AgentCore would be a second approval model, which is what this programme exists to remove.

- **DECO-04.4** — The facade itself
  - DECO-04.4.a — Add `USERS_CREATE_VIA_CONTROL_PLANE: bool = False`. When true, `POST /api/v1/users/` calls the control plane **synchronously**, receives the full payload, and writes the projection rows itself **inside AgentCore's existing transaction**, stamped with an `outbox_seq` watermark.
  - DECO-04.4.b — The async outbox consumer becomes an **idempotent repair keyed on `(entity, seq)`**, not the primary path. This is the correction 07 §6.4 forces: an asynchronous-only projection breaks `_resolve_user_organization_name`.
  - DECO-04.4.c — On a control-plane failure, the facade **rolls back its own transaction and returns the existing error shape**. It does not fall back to local creation — a split-brain org is worse than a failed request. A test asserts the error body is byte-identical to today's for a 503 from `:8007`.
  - DECO-04.4.d — Add `Idempotency-Key` on the control-plane call, derived from the normalised org name plus the requester's user id, so a retry after a network timeout does not create a second org.
  - DECO-04.4.e — Snapshot every branch into `agentcore-golden` G-API before the flag exists and after each flip: the create branch, the create-or-reactivate branch with owner reassignment, and the three reuse branches (`is_reusing_consumer`, `is_reusing_same_role`, `is_reusing_soft_deleted` — `api/users.py:1219-1243`).

- **DECO-04.5** — The nightly checksum, because `updated_at` cannot be trusted
  - DECO-04.5.a — A repository-wide grep for `onupdate` across `services/database/models/` returns **zero matches**. Every `updated_at` in AgentCore is set imperatively by whichever handler remembers, and `datetime.now(timezone.utc)` is a `default_factory` at insert, not a SQLAlchemy `onupdate` hook.
  - DECO-04.5.b — **Therefore no incremental, `updated_at`-windowed reconciliation over AgentCore tables can be trusted.** The projection is proved by a nightly **full-table checksum** — ordered `md5` over the row set with volatile columns excluded — for `organization`, `department` and `public."user"`.
  - DECO-04.5.c — Emit `agentcore_projection_checksum_divergent{table}` and alert on any non-zero value. This is the same mechanism `FND-07.3.d` uses for the golden fixture, reused rather than reinvented.

**Acceptance criteria**
- All six projection columns exist, are nullable or server-defaulted, and each shipped with its SQLModel change in the same commit.
- `test_user_org_id_requires_hard_delete_lists` fails if `user.org_id` is present while `hard_delete.py` still scans metadata.
- `department.admin_user_id` is nullable and all three `"No department admin configured"` call sites resolve from bindings under the flag.
- `DEPT_ADMIN_FROM_BINDINGS` is merged and deployed on or before D14 · Tue 18 Aug.
- `agentcore_dept_admin_divergence` reads zero for one full release before the column is stopped being read.
- With `USERS_CREATE_VIA_CONTROL_PLANE=true`, all five recorded branches of `POST /api/v1/users/` produce byte-identical response bodies to the G-API baseline.
- The notification email still carries a resolved organisation name — a test asserts it is non-null on the create branch.
- A 503 from `:8007` produces the existing error shape and creates **no** local org row.
- The nightly checksum job runs and reports zero divergence for three consecutive nights before the flag flips.
- No migration in this task contains a `DML` statement; a CI grep over the new revisions for `op.execute` carrying `UPDATE`/`INSERT` returns zero.

**Smoke tests**

```bash
# 1 · The projection columns exist and are nullable
psql "$DB" -c "\d+ public.\"user\"" | grep -E "org_id|platform_person_id"
# PASS: both present, both nullable

# 2 · The guard that couples user.org_id to the hard-delete lists
pytest agentcore/tests/test_migration_guards.py -k user_org_id_requires_hard_delete_lists
# PASS: green; red if hard_delete.py still contains sorted_tables

# 3 · All three department-admin call sites were repointed
grep -rn "No department admin configured" agentcore/src/backend --include=*.py
# PASS: three lines — approvals.py:1175, mcp_registry.py:473, model_registry.py:274 —
#       each now inside a DEPT_ADMIN_FROM_BINDINGS fallback branch

# 4 · The five response branches are unchanged
pytest deploy/golden/test_api_surface.py -k users_create_branches
# PASS: five recorded pairs, byte-identical bodies

# 5 · The organisation name still resolves for the notification email
pytest agentcore/tests/test_users_facade.py -k organization_name_not_null
# PASS: non-null on the create branch with USERS_CREATE_VIA_CONTROL_PLANE=true

# 6 · A control-plane outage does not create a split-brain org
pytest agentcore/tests/test_users_facade.py -k control_plane_503_no_local_org
# PASS: existing error shape returned; SELECT count(*) FROM organization unchanged

# 7 · Idempotency
for i in 1 2; do curl -s -XPOST localhost:7860/api/v1/users/ \
  -H "Idempotency-Key: $KEY" -d @deploy/golden/fixtures/user-create.json; done
psql "$DB" -tAc "SELECT count(*) FROM organization WHERE name='PwC-HC1-Ext'"
# PASS: 1

# 8 · No backfill hides inside a migration
grep -rniE "op\.execute\(.*(UPDATE|INSERT)" \
  agentcore/src/backend/base/agentcore/alembic/versions/*deco*.py; echo "exit=$?"
# PASS: no output, exit=1

# 9 · The checksum job, which is what proves the projection
python deploy/jobs/projection_checksum.py --tables organization,department,user
# PASS: divergence 0 for all three
```

**Done when** — a Super Admin creates a workspace through `POST /platform/v1/orgs/{org_id}/workspaces` and it appears in AgentCore's own `department` table with a resolvable admin, while `POST /api/v1/users/` returns exactly the bytes it returned in July.

---

### DECO-05 · Langfuse decoupling at every call site

| | |
|---|---|
| **Owner** | Basu |
| **Sprint** | 1 · Mon 10 Aug – Fri 21 Aug 2026 (lands D15 · Wed 19 Aug per X21) |
| **Effort** | 1.0 engineer-day |
| **Depends on** | DECO-04 |
| **Blocks** | `PLAT`'s `POST /api/v1/users/` facade completion (register row X21) |
| **Screens** | backend only |
| **Tables** | none; reads `langfuse_binding`, writes to the existing `observability_provision_job` queue |

Tenant onboarding currently blocks on a third-party outage. `_ensure_langfuse_org_admin_binding` is defined at `api/users.py:1137` and called from **three** sites — `:1324` inside `add_user`, and `:2353` and `:2407` inside `update_user` — and `LangfuseProvisioningError` handlers raise 500 and roll back on both paths. Register row X21 says "all four call sites"; the verified count is three calls plus the definition, and the distinction matters only because a reviewer counting `grep` hits will find four lines and must not conclude one was missed. **Decoupling only the create path leaves two consistency models for one side effect, which is worse than either alone**, so all three move together or none does.

**Subtasks**

- **DECO-05.1** — Read the production configuration before writing anything
  - DECO-05.1.a — `OBS_PROVISIONING_ENABLED` defaults to `"false"`. **Read the actual production value from the deployment, do not guess it.** If it is false, this whole change is a no-op in production and ships with zero risk; if it is true, it is a live availability fix. The two conversations with the client are different sentences. Open question OQ-5.
  - DECO-05.1.b — Record how provisioning works today so the decoupling does not lose a guarantee: it writes **raw SQL directly into Langfuse's own PostgreSQL**, allowlisted to `organizations`, `organization_memberships`, `projects`, `project_memberships`, `api_keys`, guarded by a `LANGFUSE_SCHEMA_LOCK` fingerprint. Per-tenant credentials live Fernet-encrypted in `langfuse_binding`. **Exactly one component may ever provision Langfuse**, and after this change that component is the job consumer, not the request handler.

- **DECO-05.2** — Move all three call sites onto the existing queue
  - DECO-05.2.a — Add `LANGFUSE_PROVISIONING_ASYNC: bool = False`. When true, each of the three call sites enqueues onto the already-existing `observability_provision_job` queue, driven by `org.created` / `workspace.created` events, and returns immediately.
  - DECO-05.2.b — The job is idempotent on `(org_id, kind)` and carries a bounded retry with exponential backoff and a dead-letter after five attempts. A failed provision must be visible — emit `agentcore_langfuse_provision_failed{org_id}` — not silent.
  - DECO-05.2.c — Preserve the rollback semantics that exist today for the **synchronous** path while the flag is false, so a revert is a flag flip and not a code change.
  - DECO-05.2.d — Add `test_langfuse_outage_does_not_block_onboarding`: with `LANGFUSE_PROVISIONING_ASYNC=true` and a Langfuse endpoint returning 503, `POST /api/v1/users/` returns 2xx and one job row is enqueued.

- **DECO-05.3** — Do not merge the two trace stores, and say why in the PR
  - DECO-05.3.a — Record in the PR body that AgentCore's Langfuse traces carry **prompt and completion content by design** (`api/observability/models.py:40-41`, populated at `services/tracing/langfuse.py:381,421`), while Helix's trace store is **content-free by mandate**. There is no one-pane-of-glass that satisfies both; unification is possible at most at the Grafana dashboard layer.
  - DECO-05.3.b — Record that the `agentcore/langfuse/` directory contains **zero files** — Langfuse is an external self-hosted deployment reached by environment variable. Who owns and operates it, at what version and what capacity, is **unknown and must be obtained**. Open question OQ-6.
  - DECO-05.3.c — Add a `product=` label selector to AgentCore's six shipped Grafana dashboards (`agentcore/dashboards/grafana/`, uids `agentcore-executive-summary`, `-infrastructure-health`, `-llm-cost-efficiency`, `-performance`, `-reliability`, `-usage-analytics`). Their panel PromQL is currently **unlabelled** — `sum(rate(http_server_requests_total[5m]))` — so Helix traffic would silently distort AgentCore's SLO panels. All 44 datasource references are Prometheus, so this is a JSON edit, not an architecture change.

**Acceptance criteria**
- All three call sites are behind `LANGFUSE_PROVISIONING_ASYNC` and none of them can raise on the request path when it is true.
- The production value of `OBS_PROVISIONING_ENABLED` is recorded in the PR body, read from the deployment, with the person who read it named.
- A Langfuse 503 with the flag true returns 2xx from `POST /api/v1/users/` and enqueues exactly one job.
- A Langfuse 503 with the flag false reproduces today's 500 and rollback exactly — the revert path is proved, not assumed.
- The job is idempotent on `(org_id, kind)`: running it twice produces one Langfuse organisation.
- `agentcore_langfuse_provision_failed` is emitted and alerted on.
- All six Grafana dashboards carry a `product="agentcore"` selector on every panel; a script asserts zero unlabelled PromQL expressions remain.

**Smoke tests**

```bash
# 1 · Three call sites, all behind the flag
grep -n "_ensure_langfuse_org_admin_binding" agentcore/src/backend/base/agentcore/api/users.py
# PASS: four lines — the definition at 1137 and three calls at 1324, 2353, 2407

# 2 · Onboarding survives a Langfuse outage
pytest agentcore/tests/test_langfuse_decouple.py -k outage_does_not_block_onboarding
# PASS: 2xx, one job row

# 3 · The revert path still behaves as it did in July
LANGFUSE_PROVISIONING_ASYNC=false pytest agentcore/tests/test_langfuse_decouple.py -k legacy_500
# PASS: 500 and rollback, matching the G-API baseline

# 4 · Idempotency
python -m agentcore.jobs.observability_provision --org "$ORG" && \
python -m agentcore.jobs.observability_provision --org "$ORG"
# PASS: one Langfuse organisation, second run logs "already provisioned"

# 5 · No unlabelled PromQL survives
python deploy/scripts/check_grafana_labels.py agentcore/dashboards/grafana/
# PASS: 0 unlabelled expressions across 6 dashboards
```

**Done when** — a Langfuse outage no longer prevents a tenant being created, and AgentCore's SLO dashboards cannot be distorted by Helix traffic.

---

### DECO-06 · `user.role`, `is_superuser` and the six denormalised columns become derived

| | |
|---|---|
| **Owner** | Basu |
| **Sprint** | 1 · Mon 10 Aug – Fri 21 Aug 2026 (lands D17 · Fri 21 Aug, Gate B) |
| **Effort** | 1.5 engineer-days |
| **Depends on** | DECO-03 (`AUTHZ_SOURCE=control_plane`), DECO-04 (projection columns) |
| **Blocks** | DECO-13 |
| **Screens** | backend only; the values feed **Users & Identity Directory** *(group B, P0)* |
| **Tables** | alters `public."user"`; creates `public.v_user_directory` |

`user.role` is a `varchar(50)` and it is the authorisation source today — `decorators.py` and `utils.py:67` both read the scalar, never the membership `role_id`. `user.is_superuser` is a three-role bitmask (root, super_admin, department_admin) masquerading as a boolean, and it is stale on any password-less role change, which is exactly the defect `DECO-01.5.c` fixes. And six columns on `User` are denormalised copies of facts that live elsewhere — `creator_email`, `creator_role`, `department_admin_email`, `department_admin`, and `department_name` **declared twice**, at line 38 and again at the indexed line 44. This task makes all three groups derived, with the physical columns retained and projection-maintained so that ~10 read sites and the entire frontend are unchanged. Nothing is dropped here; dropping is `DECO-13`.

**Subtasks**

- **DECO-06.1** — `user.role` becomes a read-only derived mirror
  - DECO-06.1.a — Identify and remove all four write sites of `user.role`. The projection sets it from the highest-priority live binding using the **existing `_role_priority` ordering**, so the read sites and the frontend see the same values they see today.
  - DECO-06.1.b — Add a database-level guard rather than trusting the code: a `BEFORE UPDATE` trigger on `public."user"` that raises when `role` changes and the session is not the projection writer. This is cheap and it is the only thing that catches a fifth write site nobody found.
  - DECO-06.1.c — Dual-read for one release: compute the derived value, compare with the stored value, count to `agentcore_role_projection_divergent{subject_id}`. Advance only at zero.

- **DECO-06.2** — `is_superuser` becomes projection-maintained and its readers become explicit actions
  - DECO-06.2.a — Identify its two read sites and replace each with an explicit action key: `agentcore.platform_admin` and `agentcore.reset_other_user_password`, granted to `super_admin` and `workspace_admin`. This matches today's effective behaviour exactly and is provable against G1.
  - DECO-06.2.b — Keep the physical column, projection-maintained from the same binding set, because `_validate_service_api_key` and several serialisers read it.
  - DECO-06.2.c — Add `test_is_superuser_matches_actions`: for every subject in G1, `is_superuser` is true if and only if the subject holds `agentcore.platform_admin`.

- **DECO-06.3** — The six denormalised columns
  - DECO-06.3.a — Create `public.v_user_directory` resolving all six from the projection tables. **Never replace an AgentCore table with a view** — Alembic's reflection excludes views, so `command.check()` would see the metadata table as missing, emit a `create_table` diff, raise, and halt startup. The view is *additional*.
  - DECO-06.3.b — Repoint the behavioural read sites: `registry.py`, `projects.py`, `knowledge_bases.py`, `control_panel.py`, `user_email.py`. The first two already derive from a `dept_id → name` map and are the cheapest two to move first.
  - DECO-06.3.c — Delete the duplicate `department_name` declaration — this also lands in `DECO-01.5.e`; whichever merges first carries it, and the other's PR notes it as already done.
  - DECO-06.3.d — **`created_by` is kept permanently.** It is a real foreign key used by delete-safety logic and it is not one of the six.
  - DECO-06.3.e — Record the honest side effect and ship it announced, on its own: `RegistryRead.organization_name` is populated by `getattr(user, "organization_name", None)` against the `User` **table** class, which has no such column, so **the field is always `null` in production today**. The moment a projection makes it resolvable it starts returning a value. That is probably a desirable fix, but it is a behaviour change on a published API and it must not be smuggled in beside a refactor.

- **DECO-06.4** — Proof
  - DECO-06.4.a — The nightly full-table checksum of `DECO-04.5` extends to cover all six columns plus `role` and `is_superuser`.
  - DECO-06.4.b — G1 must read zero divergence with `AUTHZ_SOURCE=control_plane` **and** the derived projection live. This is the Gate B criterion for demo checklist row 3.
  - DECO-06.4.c — Add the `agentcore-golden` G-API assertion that `/whoami`, `GET /api/v1/users/` and `/export-csv` return byte-identical bodies before and after.

**Acceptance criteria**
- `user.role` has zero write sites outside the projection writer, enforced by a database trigger, proved by a test that attempts a direct `UPDATE` and expects a raise.
- `agentcore_role_projection_divergent` reads zero for one full release.
- `is_superuser` is true if and only if the subject holds `agentcore.platform_admin`, for every subject in G1.
- `public.v_user_directory` exists; no AgentCore table was replaced by a view.
- The five behavioural read sites resolve from the view or the projection tables.
- `user.created_by` is untouched.
- The `RegistryRead.organization_name` behaviour change shipped in its own release with a changelog entry.
- `/whoami`, `GET /api/v1/users/` and `/export-csv` are byte-identical to their G-API baselines.
- `command.check()` does not raise on a database carrying `v_user_directory`.

**Smoke tests**

```bash
# 1 · The scalar cannot be written directly
psql "$DB" -c "UPDATE public.\"user\" SET role='root' WHERE id='$SOME_ID'"; echo "exit=$?"
# PASS: exit != 0 — the trigger raised

# 2 · is_superuser and the action agree for every subject
pytest agentcore/tests/test_is_superuser_actions.py
# PASS: zero mismatches across the full G1 subject set

# 3 · The view exists and Alembic is not upset by it
psql "$DB" -c "\dv public.v_user_directory"
python -c "from alembic import command; ..."   # or: alembic check
# PASS: view listed; alembic check clean

# 4 · No table was turned into a view
psql "$DB" -tAc "SELECT count(*) FROM information_schema.views
                 WHERE table_schema='public'
                   AND table_name IN (SELECT tablename FROM pg_tables WHERE schemaname='public')"
# PASS: 0

# 5 · The three published endpoints are unchanged
pytest deploy/golden/test_api_surface.py -k "whoami or users_list or export_csv"
# PASS: byte-identical

# 6 · G1 is at zero with the projection live
AUTHZ_SOURCE=control_plane pytest deploy/golden/test_authz_matrix.py
# PASS: zero divergence — this is Gate B, demo checklist row 3
```

**Done when** — nobody can change a person's authority by writing to a `varchar(50)`, and every screen that used to read one still reads one.

---
