# PLAT · The Platform Control Plane — workstream implementation plan

**Owners: ADITYA (lead, 27.0 engineer-days, Sprints 1–3) + ATHER (10.0 engineer-days, Sprint 1).**
**Governing document: [`07_Platform_Control_Plane.md`](../07_Platform_Control_Plane.md). Where this plan and any other document disagree, 07 wins and the disagreement is recorded in "Open questions" rather than resolved silently.**

This is the shared spine. Both products consume it and neither owns it. It is the one writer of every `platform_` table; it is the sole issuer of every token; it holds the only copy of every organisation, every workspace, every human identity, every role binding, every approval decision, every secret, every entitlement and every catalogue row that both products need to agree about. When it is right, the client's sentence — *"a department created once, people added once, a model onboarded once, usable in both products"* — becomes a fact rather than a slogan. When it is wrong, both products are wrong in the same way at the same time, which is the price of a spine and is stated here rather than discovered in an incident. This document specifies twenty-three tasks across three sprints, decomposed to three levels, each with real file paths, real table and column names, real endpoints, real role names, testable acceptance criteria and a runnable smoke test. It also states, with arithmetic and without softening, that the workstream as scoped does not fit its 37.0-engineer-day allocation: it is over by roughly **8.6 days of specified work** and by a further **~9.8 days of administration screens that are named in the register but are not funded anywhere**. Section 2 does that arithmetic in the open and prices three options.

---

## 0 · What this document decides before any task starts

Four things have to be settled in writing, because four different authors would otherwise settle them four different ways.

### 0.1 The shell and the administration screens — the boundary, stated once

The brief permits either specifying the shell here or handing it explicitly to `FE`. **It is split, and the split is on the line between the frame and the contents.**

| Thing | Owner | Why |
|---|---|---|
| `platform/shell` application scaffold, its Vite config, its `BASENAME`, its route table | **FE** (Pranjal, FND-06 + FE) | It is one of three frontends and is built with the other two, on one nginx origin, on one token package |
| **Sign-in / SSO & Step-up MFA** screen *(group B, P0)* | **FE** builds the screen; **PLAT** owns the endpoint behind it | The login form is chrome. The OIDC exchange, the session row and the token are `PLAT-03` and `PLAT-13` |
| **Product Picker** *(shell)* | **FE** builds it; **PLAT** owns `GET /platform/v1/me/entitlements` and the omit-never-grey rule | `PLAT-15` |
| `@pwc/design-tokens`, `@pwc/ui`, the 48px chrome, scope switcher, stage selector, acting-binding chip, ⌘K, the `NavItem[]` registry, the Playwright/Storybook baselines | **FE** | Shared substrate, front-loaded into Sprint 0 and Sprint 1 under one owner |
| **Every administration screen in groups B (20), C (9) and O (8)** — shipped as the package `@pwc/platform-screens`, a **route subtree spliced into whichever product router is mounted**, not a fourth SPA | **PLAT** | They are the user interface of the tables and endpoints PLAT builds. A screen owned by someone who does not own its endpoint ships against a role string |
| Group L (Decision Ledger, Audit & Compliance, 13 screens) | **LIFE** (Aman) | The ledger *spine* is PLAT (`PLAT-16`); the ledger *surfaces* are Aman's, beside the release dossier and the eval certificate |
| Group M (Catalogue Hub, 15 screens) | **AUTO** (Pranjal) | PLAT owns `platform_model_groups`; the Hub that renders it is Pranjal's, per the register |

**The consequence, stated now so it is not a surprise at Gate C: PLAT is nominally responsible for 36 administration screens and this plan funds 8 of them.** Section 2.4 does that arithmetic.

### 0.2 Naming — the two collisions and their rulings

- **`cp.<name>` does not exist.** Every `cp.` qualifier anywhere in `07_Platform_Control_Plane.md` reads as the `platform_` prefix inside `public`. There is no `cp` schema and no `CREATE SCHEMA` in this workstream. `cp_current_org()` is `platform_current_org()`. A developer who writes `CREATE SCHEMA cp` from doc 07 has misread it (07 §3, boxed note).
- **The model catalogue is two tables, not one.** `03_Data_Architecture_and_Migration.md` §7.5 names one `platform_model_registry`; `07 §5.1` splits it into `platform_model_groups` + `platform_model_endpoints`. **07 governs, per D19d**: the split stands, and `platform_model_registry` reads as the collective noun. AgentCore binds to the *group* id because `components/models/registry_model.py:56-59` serialises `"{display_name} | {model_name} | {uuid}"` into saved flow JSON and `build_model` parses `parts[2]`; Helix's `UNIQUE (org_id, provider, model_id, provider_snapshot_id, region)` needs one row per region and per pinned snapshot. One onboarding act, two shapes.

### 0.3 Two conflicts with documents already written — flagged, not papered over

**Conflict 1 · Who creates the ~54 `platform_` tables.** `00_Plan_Overview_and_Sequencing.md` Gate A criterion **A11** requires *"the `platform_` namespace exists: ~54 tables … and the four catalogue shells"* by **D7 · Fri 7 Aug**, and its critical-path intervention credits **−3.0 days** to "catalogue shells landing in Sprint 0". `01_Sprint0_Foundation.md` **FND-03** states in its own header: *"**Creates no business table.**"* Both cannot be true.

> **Ruling adopted by this plan: `01_Sprint0_Foundation.md` governs Sprint 0.** FND-03 delivers the roles, the three lineages, the three `include_object` filters, the reconcilers, the namespace event trigger and the nine CI tests, and creates only `platform_probe` / `helix_probe`. **The ~62 `platform_` tables are therefore PLAT work, and they land in `PLAT-01` and `PLAT-02` by D9 · Tue 11 Aug**, which is exactly the land-by date cross-track dependency **X7** already states. A11 is restated as "the namespace *machinery* exists" for Gate A, and the table count is checked at Gate B. **This moves roughly 3.0 engineer-days from FND into PLAT and it is counted in §2's overflow.**

**Conflict 2 · Two FND numbering schemes.** `00_Plan_Overview` §10 numbers Sprint 0 `FND-01…FND-15`; `01_Sprint0_Foundation.md` numbers it `FND-01…FND-10` plus `FND-03A`. **This document cites the `01_Sprint0_Foundation.md` numbering**, because that is the document a developer will open on 30 July. Where a cross-track dependency `X<n>` from `00` names a different FND id, both are given: e.g. *"FND-03 (= `00`'s FND-06), X7"*.

### 0.4 The table set this workstream creates

Sixty-two tables, listed here so that `PLAT-01` and `PLAT-02` are transcription rather than design, and so the count is a fact rather than a memory. **07 §11 Gate 3 instructs: "Recount the table totals here rather than quoting ≈182 from memory." The count below is 62, not the ≈54 estimated in 07 §2.2; the delta is recorded at `PLAT-02`'s acceptance and the ≈182 programme total is recomputed there.**

```
tenancy & placement (7)
  platform_orgs                       platform_org_units
  platform_tenant_placement           platform_org_kms_keys
  platform_deletion_certificates      platform_org_quotas
  platform_isolation_metrics

identity (10)
  platform_identity_providers         platform_persons
  platform_org_identities             platform_idp_groups
  platform_idp_group_role_maps        platform_service_accounts
  platform_service_clients            platform_sessions
  platform_operators                  platform_operator_actions

authorisation (10)
  platform_roles                      platform_action_catalogue
  platform_action_aliases             platform_role_actions
  platform_policy_floors              platform_role_bindings
  platform_role_binding_history       platform_binding_templates
  platform_capability_grants          platform_delegations

lifecycle of access (5)
  platform_access_review_campaigns    platform_access_review_items
  platform_elevation_grants           platform_post_hoc_reviews
  platform_identity_reconciliation_exceptions

approvals (4)
  platform_approval_policies          platform_approval_requests
  platform_approval_decisions         platform_approval_escalations

secrets (5)
  platform_secrets                    platform_secret_versions
  platform_rotation_policies          platform_secret_usage_events
  platform_external_secret_backends

entitlement, flags, policy (5)
  platform_entitlements               platform_feature_flags
  platform_org_feature_overrides      platform_org_policy
  platform_org_session_policy

catalogues (12)
  platform_catalogue_entries          platform_provider_catalogue
  platform_model_groups               platform_model_endpoints
  platform_model_invocations          platform_mcp_servers
  platform_mcp_manifest_events        platform_connector_definitions
  platform_connector_installs         platform_connections
  platform_guardrail_definitions      platform_resource_grants

ledger & plumbing (4)
  platform_ledger_entries             platform_outbox
  platform_dedupe_keys                platform_versions
```

**Not tenant-owned, and therefore deliberately carrying no `tenant_isolation` policy** (the platform equivalent of `schema/00_conventions.sql`'s `global_control_plane_allowlist`): `platform_orgs`, `platform_tenant_placement`, `platform_org_quotas`, `platform_isolation_metrics`, `platform_org_kms_keys`, `platform_deletion_certificates`, `platform_operators`, `platform_operator_actions`, `platform_versions`, `platform_roles`, `platform_action_catalogue`, `platform_action_aliases`, `platform_role_actions`, `platform_policy_floors`, `platform_feature_flags`, `platform_provider_catalogue`, `platform_connector_definitions`. **Seventeen rows, each with a written rationale, checked in as `platform_global_allowlist`.** Everything else is tenant-owned and every tenant-owned table gets `org_id uuid NOT NULL DEFAULT platform_current_org()`, `UNIQUE (org_id, id)`, composite `(org_id, …)` foreign keys, `ENABLE` + `FORCE ROW LEVEL SECURITY` and a `tenant_isolation` policy.

**`platform_persons` is tenant-owned and is not exempt.** `primary_idp_subject` is an Entra object id — a directly identifying corporate identifier — and an unrestricted read enumerates every human across every tenant of both products. Its policy is membership-derived: a tenant sees only humans holding an identity in that tenant (07 §6.2).

---

## 1 · Task summary

| Id | Title | Owner | Sprint | Days | Depends on |
|---|---|---|---|---:|---|
| **PLAT-01** | Platform service skeleton — FastAPI on :8007, lineage, health, Dockerfile | Ather | 1 | 1.5 | FND-01, FND-03 |
| **PLAT-02** | Tenancy — `platform_orgs`, `platform_org_units`, the `ltree` scope tree, the RLS contract | Ather | 1 | 2.0 | PLAT-01, FND-03A |
| **PLAT-03** | Identity — persons, org identities, Entra OIDC sign-in, sessions | Aditya | 1 | 2.5 | PLAT-02 |
| **PLAT-04** | `platform_role_bindings` and its four structural triggers | Aditya | 1 | 1.5 | PLAT-03 |
| **PLAT-05** | The action catalogue, the roles, and the published `role_actions` seed matrix | Ather | 1 | 2.5 | PLAT-02, FND-04 |
| **PLAT-06** | `/me/capabilities`, `decide()`, `access:check`, `cap_epoch`, `pcp-client` | Aditya | 1 | 1.0 | PLAT-04, PLAT-05 |
| **PLAT-07** | The approval engine | Aditya | 1 | 4.0 | PLAT-06 |
| **PLAT-08** | Administration screens, first tranche — B and C, five screens | Ather | 1 | 2.5 | PLAT-06, FND-05, FND-06 |
| **PLAT-09** | Denials, empty states, My Access, the typed error envelope | Ather | 1 | 1.5 | PLAT-06, PLAT-08 |
| **PLAT-10** | `platform_connections` — the unified connection registry | Aditya | 2 | 1.5 | PLAT-02, PLAT-07 |
| **PLAT-11** | `platform_model_groups`, `platform_model_endpoints`, `platform_provider_catalogue` | Aditya | 2 | 2.0 | PLAT-10 |
| **PLAT-12** | `platform_mcp_servers`, manifest hashing, org-scoped resolution | Aditya | 2 | 1.0 | PLAT-11 |
| **PLAT-13** | Tokens and sessions — dual verifier, then minting, then service accounts | Aditya | 2 | 2.0 | PLAT-03, DECO dual-verifier release |
| **PLAT-14** | Secrets — envelope encryption, per-org KEK, `:use` and `:broker` | Aditya | 2 | 2.0 | PLAT-02, PLAT-07 |
| **PLAT-15** | Entitlements and the product picker | Aditya | 2 | 1.0 | PLAT-06 |
| **PLAT-16** | The ledger spine, the outbox, and the `platform_` read allow-list | Aditya | 2 | 1.5 | PLAT-02 |
| **PLAT-17** | My Work — one inbox spanning both products | Aditya | 2 | 1.0 | PLAT-07, PLAT-08 |
| **PLAT-18** | Access recertification campaigns | Aditya | 3 | 1.0 | PLAT-04, PLAT-07 |
| **PLAT-19** | Delegation, temporary bindings and cover | Aditya | 3 | 1.0 | PLAT-07 |
| **PLAT-20** | Break-glass, post-hoc review and the admin self-grant | Aditya | 3 | 1.0 | PLAT-07, PLAT-14 |
| **PLAT-21** | The persona conformance matrix — six personas, three non-persona identities, eight areas | Aditya | 3 | 2.0 | PLAT-06 … PLAT-17 |
| **PLAT-22** | Tenancy hardening — the nine-surface isolation suite and the degraded-mode chaos test | Aditya | 3 | 2.0 | PLAT-21 |
| **PLAT-23** | SCIM provisioning and IdP configuration | Aditya | 3 | 1.0 | PLAT-03, PLAT-05 |
| — | *Pairing and review overhead, Aditya ↔ Ather, Sprint 1* | Aditya | 1 | 1.5 | — |
| | **Total sized** | | | **40.5** | |

---

## 2 · Budget — and the overflow, done in the open

### 2.1 What the register allocates

| | Sprint 1 | Sprint 2 | Sprint 3 | Total |
|---|---:|---:|---:|---:|
| Aditya | 10.0 | 10.0 | 7.0 | **27.0** |
| Ather | 10.0 | — *(moves to CONN)* | — | **10.0** |
| **Allocation** | **20.0** | **10.0** | **7.0** | **37.0** |

### 2.2 What the allocation is actually worth

`00_Plan_Overview` §7 deducts programme ceremony from the 135 post-Sprint-0 days: 6.25 weekly checkpoints + 7.5 gate reviews + 5.0 demo rehearsal = **18.75 engineer-days**. PLAT carries its share pro rata:

```
  37.0 / 135.0            = 27.4% of the post-Sprint-0 programme
  27.4% x 18.75           =  5.1 engineer-days of ceremony inside PLAT's 37.0
  37.0 - 5.1              = 31.9 engineer-days of actual construction available
```

### 2.3 What this document sizes

```
  Sprint 1   Aditya  9.0 construction + 1.5 pairing   = 10.5   against 10.0   ->  -0.5
  Sprint 1   Ather                                     = 10.0   against 10.0   ->   0.0
  Sprint 2   Aditya                                    = 12.0   against 10.0   ->  -2.0
  Sprint 3   Aditya                                    =  8.0   against  7.0   ->  -1.0
  ------------------------------------------------------------------------------------
  Sized total                                            40.5   against 37.0   ->  -3.5
  Against construction available (31.9)                  40.5   against 31.9   ->  -8.6
```

**PLAT is over its usable budget by 8.6 engineer-days — 27%.** Three of those days are the FND-03 / A11 conflict of §0.3 landing on this track; the other 5.6 are the ceremony deduction plus honest sizing of the approval engine, the token cutover and the catalogue unification, none of which compress at UI rates.

### 2.4 And the part that is not sized at all

The register names *"the ~36-screen shared administration surface"* as PLAT scope. This document funds **eight screens** (`PLAT-08`: Admin Console Home, Scope & Hierarchy Explorer, Users & Identity Directory, Role Binding Editor, Domain & Workspace Management; `PLAT-09`: My Access / Capabilities, Access Denied / Insufficient Scope, the group-S empty states; plus Approvals Inbox and Approval Request Detail inside `PLAT-07`) — ten, counting the two inside the approval engine.

```
  Group B                                              20 screens
  Group C                                               9 screens
  Group O (Root console, separate app)                  8 screens
  less "Platform Operations Console", superseded by O  -1 screen
  ------------------------------------------------------------
  Nominal PLAT screen surface                          36 screens
  Funded in this document                             -10 screens
  ------------------------------------------------------------
  UNFUNDED                                             26 screens
  at the compressed UI rate used across this plan
  (1.4 uncompressed / 4 = 0.35 d per screen)         ~ 9.1 engineer-days
```

**Total honest gap: 8.6 + 9.1 = ~17.7 engineer-days against a 37.0-day allocation. PLAT as scoped is a 55-day workstream.** This is stated as the arithmetic, not as a warning to be argued past.

### 2.5 Three options, priced

| Option | What it is | Cost | Consequence |
|---|---|---:|---|
| **A · Cut to the golden thread** *(recommended, and what this document assumes)* | Build the ten screens named above and nothing else in groups B, C or O. Group O ships **zero** screens; org provisioning is `platformctl bootstrap` on a command line. | 0 d | No Org Onboarding screen, no Platform Version screen, no Action Catalogue Editor, no Approval Policy Editor, no Service Account Registry UI, no Recertification UI (the engine ships; the campaign is opened by API). **Say this to the client before 30 July, not at Gate C.** |
| **B · Extend PLAT by two weeks** | Aditya + one more engineer for Sprints 2–3 | +20 d | Closes the 8.6-day specified overflow and about half the screen gap. Does not exist in the 170-day budget |
| **C · Move groups B-tail and C-tail to FE** | The 26 unfunded screens become FE scope | +9.1 d on FE | FE has 4.0 days and is already distributed in-track. This moves the deficit rather than closing it, and it breaks §0.1's rule that a screen's owner owns its endpoint |

**Option A is assumed throughout the task detail below. Every screen not named in a task's `Screens` field is not being built in this programme.**

---
