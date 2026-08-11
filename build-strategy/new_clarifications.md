# New Clarifications — Six Client Questions Answered

**Six questions, six answers. (1) A department can be Helix-only, but nothing in either product expresses "which product" today — `Organization.tier` is declared, migrated and never read — so per-product entitlement is net-new: four levels, three of them stored, all validated by database triggers rather than by application code. (2) Models, MCP servers, connections and guardrails are scoped the same way, and "Helix only" means the governance row exists centrally while no AgentCore serving row is ever created — widening materialises a row, narrowing disables one, neither ever deletes. (3) Selling separately hands the customer no source code at all in almost every case: they get sealed container images and an install package, seven images for Helix-only against fifteen for both, and source moves only under escrow as a filtered export. (4) The architecture deck's "443" and "8080" are two different kinds of port — 443 is the one public door, 8080-style numbers are container sockets — and the verified map is AgentCore 7860 plus 8001–8006, the control plane 8007, and Helix 8100–8104, written down once in `ports.yaml` and enforced by a CI gate. (5) Aman's AgentCore project and his three agents do not appear in Helix, in any list, behind any permission, ever — not because a filter hides them but because nothing writes them to the `helix` database; the single seam is a consumer record naming the agent by an opaque string. (6) The 189-table pack, the stale 191 citation and the new 48-table v2.0 are three views of one product; the correct target is 51 control-plane tables and 64 Helix tables — about 114 distinct designs against 189 — reached by re-running v2.0's own consolidation tests against its own adopted merges.**

**Revised for the one-database ruling: those tables now live in one database under three name prefixes, and unifying the catalogues takes the physical total to ≈182 — platform 54, Helix 61, AgentCore ~67. The old headline "no database above 64" is false and must not be repeated.**

---

> ## UPDATED — one database, not three
>
> **The client has ruled: *"Ok. Then I will proceed with 1 DB only. Please update all docs accordingly with this approach now."*** Everywhere below that this document spoke of a `platform` database, an `agentcore` database and a `helix` database, it is superseded by **The Single-Database Design**, which governs. In summary:
>
> - **One PostgreSQL database**, on the existing General Purpose Azure Flexible Server, named **`agentcore`** because that is the database AgentCore already runs against in production (`scripts/keyvault_master.env:6` — verified). Not created new; not renamed.
> - **Namespacing is by table-name prefix inside `public`, never by PostgreSQL schema.** AgentCore keeps its 69 existing **unprefixed** names and is not renamed; the control plane takes **`platform_`**; Helix takes **`helix_`**. The `cp.` schema qualifier used throughout this document has been mechanically rewritten to the `platform_` prefix. **The table *designs* are unchanged by that rewrite** — only the physical names are.
> - The prefix rule extends to functions, types, domains and enums, because `public` is one namespace for all of them: `app_current_org()` → `helix_current_org()`, `app_apply_tenancy()` → `helix_apply_tenancy()`, `data_class_t` → `helix_data_class_t`, `cp_current_org()` → `platform_current_org()`. The Helix pack's `CREATE SCHEMA helix` and `SET search_path = helix, public` at `00_conventions.sql:46-48` **do not survive** — a pre-production DDL rewrite, not a migration, because Helix has no production data.
> - **Six control-plane tables already begin with the word "platform"** — `platform_operators`, `platform_operator_actions`, `platform_versions`, `platform_upgrades`, `platform_settings`, `platform_policy_floors`. They already satisfy the prefix and are **not** doubled into `platform_platform_operators`. Noted here because a mechanical rewrite will produce the doubled form if nobody says otherwise.
> - **Four conditions, all mandatory, all CI-tested:** separate Alembic version tables; `include_object` filters in all three `env.py` files; separate processes with separate `MetaData()`; per-product `GRANT`/`REVOKE`. Conditions 2 and 3 are complementary and must always be stated together — `include_object` is an Alembic hook and has no effect on `create_all`, which AgentCore calls *before* migrations run.
> - **Two things the one-database ruling simplifies, and both are recorded below rather than ignored:** the catalogue split is **reversed** (§2, §6.5, §6.6), and the L2 projection tables are **deleted** (§6.6.2 H8).
> - **The cost is real and is not argued away.** The product boundary is now a privilege table plus three Python functions rather than a property of the server. Blast radius spans all three products, and **point-in-time recovery is all-or-nothing** — you cannot restore Helix to Tuesday without restoring AgentCore to Tuesday.
> - **STILL BLOCKING.** What database account AgentCore connects as in production is unknown. If it is the Flexible Server administrator, condition 4 does not hold and the RLS tenancy guarantee cannot honestly be claimed. **Every assertion of the tenancy contract in this document carries that caveat until the answer is obtained.**
>
> **Separately, two microservices move folder.** `model-service` → `platform/services/model-service` and `mcp-service` → `platform/services/mcp-service`. The other four stay in `agentcore/`. **Every one of the six keeps its port.** §4 is updated accordingly.

## How to read this

Each section opens with a **DIRECT ANSWER** in plain words. A business stakeholder can read only those six paragraphs and be correctly informed. Everything after each direct answer is the specification an engineer builds from.

Two adversarial review passes were run over the underlying work. Where they found something that could not be fully resolved, this document says so in the body rather than burying it in a footnote. Four such places exist and they are flagged **UNRESOLVED** inline.

Every file path, line number, port, column and count below was opened and verified on this machine. Where a value could not be established it is written "unknown — must be verified" rather than guessed.

---

# 1 · Per-product entitlement — can a department be Helix-only?

> **DIRECT ANSWER. Yes, and it should be one checkbox on one form — but it is not possible today and nothing in either product comes close. I checked every candidate. `Organization.tier` exists, is migrated, and is read by exactly nothing. AgentCore's `FeatureFlags` is a single unrelated boolean. Helix's `feature_flags` and `org_feature_overrides` are on/off switches with no product dimension. And the newest artefact — the 48-table Data Architecture v2.0 of 23 July — has no product column on organisations, org units, principals, role bindings or any catalogue table either. So per-product entitlement must be built. The good news is that AgentCore already ships the exact control the question describes, one level down: the Model Catalogue form has a "show in" multi-select (Orchestrator / Agent Canvas) that decides where a model appears. We extend that proven, familiar pattern from surfaces to products. Entitlement is stored at three levels — the organisation buys it, the workspace uses it, a person may be narrowed but never widened — and it rides in the login token so the check costs nothing on the request path. Creating "PwC-Helix-Finance" as a Helix-only workspace is one form, one checkbox unticked, and every person in it sees Helix and never AgentCore.**

## 1.1 The evidence that nothing exists today

| Candidate | Where | What it actually is | Verdict |
|---|---|---|---|
| `Organization.tier` | `services/database/models/organization/model.py:25`; enum `org_tier_enum`, values `free\|standard\|enterprise`, `server_default 'standard'`, created by `alembic/versions/0009_add_deployment_architecture_tables.py:129` | A **commercial price band**. A repo-wide search for `\btier\b` across `src/backend` returns ten hits: the declaration, three migration lines, three unrelated cache-tier hits in `api/observability/parsing.py`, one MiBuddy prompt string, one comment in `settings/base.py`. **Zero read sites.** | Declared, migrated, dead |
| `FeatureFlags` | `services/settings/feature_flags.py` — the entire file is twelve lines | `mvp_components: bool = False`, env prefix `AGENTCORE_FEATURE_`. One boolean, process-global | Unrelated |
| Helix `feature_flags` | `schema/01_global_control_plane.sql:263` | `(key, description, default_on, rollout_pct)`. No org, no product | A flag shelf |
| Helix `org_feature_overrides` | `schema/02_identity_approvals_secrets.sql:389` | `(org_id, flag_key, enabled, set_by)`, `UNIQUE (org_id, flag_key)` | Could carry a boolean called `helix_enabled`. A boolean is not a licence: no validity window, no approval, no workspace or person level, no catalogue dimension |
| Doc 07 `product_entitlement` | `07_Platform_Control_Plane.md` §2.2, §4.2, §4.5, §9 | An endpoint shape (`GET /platform/v1/me/entitlements`), an event name, and a failure mode. **No table, no column, no validation rule** | The model is missing — this section supplies it |

**The one thing that does exist is the most useful discovery in the whole analysis.** AgentCore's model catalogue already ships per-surface scoping:

- `services/database/models/model_registry/model.py:94` — `show_in: list[str] | None`, JSON, nullable
- `frontend/src/pages/ModelCatalogue/components/edit-model-modal.tsx:336-341` — `buildShowIn()`, two checkboxes
- `api/orchestrator.py:3849` — `show_in = row.get("show_in") or ["orchestrator","agent"]; if "orchestrator" not in show_in: skip`
- `components/models/registry_model.py:51-54` — the canvas dropdown filters on `"agent" in (r.get("show_in") or [...])`

The Super Admin has already used a multi-select on a catalogue form that decides where something appears. **The interaction is proven and familiar; only the vocabulary is new.** That is the honest sentence for the client.

It also carries a defect to fix rather than copy. `buildShowIn()` returns `null` when both boxes are unchecked, and all four read sites coalesce `null` to `["orchestrator","agent"]`. **Unchecking everything currently means "show everywhere."** Every new column in this design therefore carries `CHECK (cardinality(...) >= 1)` so an empty selection is rejected at write time and can never be reinterpreted as "everywhere".

## 1.2 Ruling 0 — the word "product" is already taken

Data Architecture v2.0 Appendix B fixes `scope type` as `org · domain · workspace · lake · product`, where **`product` means a Context Product** — a published semantic artefact. The client uses "product" to mean AgentCore or Helix. One word, two meanings, in the same schema, is a defect waiting for a `WHERE` clause.

**Ruling: the schema identifier is `app`, values `agentcore` and `helix`. The UI label stays "Product".** `scope_type = 'product'` keeps its existing meaning untouched.

```sql
CREATE TYPE platform_app_t AS ENUM ('agentcore','helix');
```

An enum rather than a `text` CHECK because the value set is a deployment fact that changes once per decade, and an enum gives the type system the invariant for free.

## 1.3 The four levels — three stored, one ruled against

| Level | Necessary? | Where | Semantics |
|---|---|---|---|
| **Organisation** | Yes | `platform_org_app_entitlements`, one row per (org, app) | The licence fact — what the tenant bought. Written only by a platform operator, never by a tenant admin |
| **Scope (domain / workspace)** | Yes | `platform_scope_app_entitlements`, one row per (scope, app) | Which products this workspace uses. Set by Super Admin at domain, Workspace Admin at workspace. **Must be a subset of the parent** |
| **Principal (person / service account)** | Yes, but optional per person | `platform_principal_app_restrictions` — rows exist only to **narrow** | Absent = inherit. Present = restrict. **Can never widen** |
| **Binding (role assignment)** | **No. Ruled against** | — | The **role** carries the app. A binding is product-neutral in its columns and product-determined by its role |

**Why bindings carry no `app` column.** Doc 07 §6.3 already rules that `platform_roles` is keyed `UNIQUE (product, key)` rather than globally unique, because Helix's `roles.key` at `01_global_control_plane.sql:203` is globally `UNIQUE` under a closed eleven-value `CHECK` at lines 210–213, and five of AgentCore's seven roles are absent from it. Given that ruling, `role_id` already resolves to exactly one app. Adding `app` to `role_bindings` produces a column that is either redundant (it equals `roles.app`) or contradictory (it does not). A column that can only be redundant or wrong is a column you must not add.

There is a genuine third case and it needs a rule, not a column: what is `super_admin` bound at org scope — AgentCore's (47 UI permission keys) or Helix's? **Ruling: `platform_roles.app` is NULLABLE and NULL means platform-neutral.** A platform-neutral role may grant **only** actions in the `platform.*` namespace and is valid wherever the subject holds any entitlement. `agentcore.super_admin` and `helix.super_admin` are two rows; `platform.break_glass_operator` is one row with `app IS NULL`.

## 1.4 The schema

```sql
-- LEVEL 1 · ORG. The licence. Platform operator only.
CREATE TABLE platform_org_app_entitlements (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id       uuid NOT NULL REFERENCES platform_orgs(id) ON DELETE RESTRICT,
  app          platform_app_t NOT NULL,
  state        text NOT NULL DEFAULT 'active'
                 CHECK (state IN ('trial','active','suspended','expired')),
  valid_from   timestamptz NOT NULL DEFAULT now(),
  valid_to     timestamptz,                        -- NULL = perpetual
  seat_ceiling int,                                -- NULL = uncapped
  contract_ref text,
  granted_by   uuid NOT NULL,                      -- platform_operators.id
  ledger_seq   bigint NOT NULL,
  created_at   timestamptz NOT NULL DEFAULT now(),
  UNIQUE (org_id, app),
  CHECK (valid_to IS NULL OR valid_to > valid_from)
);

-- LEVEL 2 · SCOPE. Subset of parent. Set at workspace creation.
CREATE TABLE platform_scope_app_entitlements (
  id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id     uuid NOT NULL DEFAULT platform_current_org(),
  scope_id   uuid NOT NULL,
  scope_path ltree NOT NULL,
  app        platform_app_t NOT NULL,
  state      text NOT NULL DEFAULT 'active' CHECK (state IN ('active','suspended')),
  enabled_by uuid NOT NULL,
  enabled_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (org_id, scope_id, app),
  FOREIGN KEY (org_id, scope_id) REFERENCES platform_scope_nodes (org_id, id) ON DELETE CASCADE
);

-- Trigger-maintained hot-read denormalisation. Never hand-written.
ALTER TABLE platform_scope_nodes
  ADD COLUMN effective_apps platform_app_t[] NOT NULL DEFAULT '{}';
CREATE INDEX ix_scope_nodes_apps ON platform_scope_nodes USING gin (effective_apps);

-- LEVEL 3 · PRINCIPAL. NARROWING ONLY. Absence = inherit.
CREATE TABLE platform_principal_app_restrictions (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  org_id       uuid NOT NULL DEFAULT platform_current_org(),
  principal_id uuid NOT NULL,
  scope_id     uuid,                          -- NULL = org-wide; see §1.8
  apps         platform_app_t[] NOT NULL,
  reason       text NOT NULL,                 -- mandatory: a deliberate act
  set_by       uuid NOT NULL,
  set_at       timestamptz NOT NULL DEFAULT now(),
  UNIQUE (org_id, principal_id, scope_id),
  CHECK (cardinality(apps) >= 1),             -- never zero: use identity.suspend
  FOREIGN KEY (org_id, principal_id) REFERENCES platform_org_identities (org_id, id) ON DELETE CASCADE
);
```

> **What the one-database ruling changes here: the physical names, and one thing that gets stronger.** The three tables are now `platform_org_app_entitlements`, `platform_scope_app_entitlements` and `platform_principal_app_restrictions`, the enum is `platform_app_t`, and `cp_current_org()` is `platform_current_org()`. **No column, constraint, index or trigger in the design above changes.** What does change is reach: under three databases these tables sat in `platform` while each product's serving rows sat elsewhere, so a database-level constraint could only ever guard the control-plane half of the invariant. In one database the resolver, the entitlement tables and both products' tables are all reachable from one transaction, so the five triggers of §1.6 — and the `apps ⊆ effective_apps(owning_scope)` rule of §2.2 — are enforceable end to end by PostgreSQL rather than half in the database and half in an outbox consumer. That is a genuine strengthening and it should be claimed as one.
>
> **The caveat that rides on it.** Every claim in this section that an invariant is *enforced* rather than *observed* assumes the connecting role is not privileged. If AgentCore connects as the Flexible Server administrator, `FORCE ROW LEVEL SECURITY` is void on every `platform_` table while every policy still appears to exist. **Unknown — must be verified.**

**Why narrowing-only, and why a table rather than a column.** A widening principal grant would let a Workspace Admin hand someone a product the workspace does not have — a leak no amount of UI validation survives once an API exists. Narrowing-only makes it *structurally impossible*, because the resolver intersects and intersection cannot grow a set. It is a separate table because the common case is **no row**: a nullable array on `org_identities` would put a NULL on hundreds of thousands of rows and blur "nobody has decided" into "everyone is allowed". A missing row says "inherit" unambiguously.

`scope_id` is present from day one on the review's advice. It defaults to NULL, meaning org-wide, and the resolver applies the most specific matching row. Adding it later would be a migration against a live unique constraint and a live resolver; adding it now is free. See §1.8 for why it is not optional.

## 1.5 The resolver

```sql
CREATE FUNCTION platform_effective_apps(p_principal uuid, p_scope_path ltree)
RETURNS platform_app_t[] LANGUAGE sql STABLE AS $$
  SELECT COALESCE(ARRAY(
    SELECT unnest(sn.effective_apps)     -- already org ∩ ancestors ∩ self
    INTERSECT
    SELECT unnest(COALESCE(r.apps, enum_range(NULL::platform_app_t)))
    ORDER BY 1), '{}')
  FROM platform_scope_nodes sn
  LEFT JOIN LATERAL (
    SELECT apps FROM platform_principal_app_restrictions x
     WHERE x.principal_id = p_principal AND x.org_id = sn.org_id
       AND (x.scope_id IS NULL OR x.scope_id = sn.id)
     ORDER BY x.scope_id NULLS LAST LIMIT 1) r ON true
  WHERE sn.scope_path = p_scope_path;
$$;
```

One indexed lookup, one lateral join. `effective_apps` on the node is maintained by a trigger that recomputes the subtree, so the org and ancestor intersections are already folded in.

## 1.6 Validation — five triggers, not application code

Doc 07 §6.2 establishes that `platform_role_bindings` ships with four structural triggers and that "a table with the same columns and none of the enforcement is not the product". These are the next five.

| # | Invariant | Trigger | Failure it prevents |
|---|---|---|---|
| I1 | A scope may not be entitled to an app its **parent** lacks | `BEFORE INSERT/UPDATE ON platform_scope_app_entitlements` — assert the app is `active` on the nearest ancestor, or on `platform_org_app_entitlements` at the root | A Workspace Admin grants themselves Helix on an AgentCore-only tenant |
| I2 | Removing an app from a scope **cascades down** | `AFTER DELETE/UPDATE` — delete matching rows `WHERE scope_path <@ OLD.scope_path` in one statement, then enqueue outbox | A child workspace silently retains a product the parent lost |
| I3 | A restriction must intersect non-empty at **every** scope where the subject holds a live binding | `BEFORE INSERT/UPDATE ON platform_principal_app_restrictions` | An invisible lockout, filed as a support ticket rather than a validation error |
| I4 | A binding may not be created for a role whose app the subject lacks at that scope | `BEFORE INSERT ON platform_role_bindings` — `roles.app IS NULL OR roles.app = ANY(platform_effective_apps(subject_id, scope_path))` | A Helix-only workspace acquiring an AgentCore developer |
| **I5** | **Narrowing may not strand the last administrator of a scope** | `BEFORE DELETE/UPDATE ON platform_scope_app_entitlements` — assert at least one live binding remains, at or above the affected scope, whose role is administrative and whose app is still entitled (or is `NULL`) | **Self-lockout — see below** |

**I5 exists because the review found a reachable lockout and the original four invariants did not close it.** A Super Admin holding `helix.super_admin` at domain `org.pwc.fs` unticks Helix on that domain. I1 passes — you are narrowing. I2 cascades and revokes their own binding. I4 is `BEFORE INSERT` and never sees a revocation. I3 is a different table. The domain now has no administrator holding an entitled administrative role, and because org-level entitlement is platform-operator-only by design, the tenant cannot repair it. On a governance product, caused by a checkbox.

I5 refuses that transaction with a message naming the bindings that would be stranded. Alongside it, narrowing becomes a two-phase act: a pre-flight impact query enumerating every binding the cascade would revoke, rendered in the confirm dialog in the same shape as the catalogue impact check in §2.6, with a **hard refusal** — not a warning — if any is a last admin. And `platformctl bootstrap` must create at least one `app IS NULL` platform-neutral administrative binding at org root, with a CI assertion that every org has one.

**UNRESOLVED (1 of 4).** I2's bulk subtree cascade and Doc 07 §6.2's last-admin protection trigger on `platform_role_bindings` interact and the design does not settle it. Either the protection trigger is not on the cascade path — which is the lockout — or it raises mid-batch, leaving the entitlement change committed and the bindings half-revoked across two transactions. **The correct answer is almost certainly to make the entitlement change and the binding revocations one atomic transaction and let the protection trigger abort the whole thing, with I5 as the pre-check that makes the abort rare.** But that requires measuring the size of a realistic subtree cascade before committing to a single transaction, and that measurement can only be taken against real tenancy data. Do not build the cascade until it is taken.

## 1.7 Administration UX — the actual controls

### Creating an organisation (net-new screen)

`api/organizations.py` exposes exactly one route: `@router.delete("/{org_id}")` at line 19. There is no create endpoint and no Organizations screen in `routes.tsx`. Organisations come into existence as a side effect of `POST /api/v1/users/` (`api/users.py:1191`, `Organization(` constructed at 1299 and again at 2364). **There is nothing to modify and no regression surface.**

```
┌─ New Organisation ────────────────────────────────────────┐
│ Name          [ PwC India                             ]   │
│ Home region   [ India Central              ▾ ]            │
│ Residency     [ in                         ▾ ]            │
│                                                            │
│ ── Licensed products ────────────────────────────────────  │
│  ☑ Context Helix     valid to [ 2028-03-31 ]  seats [ 500 ]│
│  ☐ AgentCore         valid to [          ]  seats [     ]  │
│                                                            │
│  ⓘ This is the licence. Workspaces below can only use      │
│    products ticked here. Only a platform operator may      │
│    change it.                                              │
└────────────────────────────────────────────────────────────┘
```

**Control:** multi-select checkbox group over the deployed app set, **defaulting to nothing ticked**. **Validation:** at least one required; `valid_to` must be future; the whole form is one `POST /platform/v1/orgs` writing org, entitlement rows, outbox rows and one ledger entry in a single transaction. **Only a platform operator sees this screen** — a tenant Super Admin cannot change their own licence, which is the entire reason the level exists.

### Creating a workspace — the client's literal question

Also net-new. `api/departments.py` exposes exactly one route: `@router.delete("/{department_id}")` at line 21.

```
┌─ New Workspace ───────────────────────────────────────────┐
│ Name          [ PwC-Helix-Finance                     ]   │
│ Parent scope  [ PwC India ▸ Financial Services     ▾ ]    │
│                                                            │
│ ── Products this workspace uses ─────────────────────────  │
│  ☑ Context Helix                                           │
│  ☐ AgentCore                                               │
│                                                            │
│  ⓘ Inherited from PwC India ▸ Financial Services, which    │
│    has Helix and AgentCore. Untick to narrow. You cannot   │
│    add a product the parent does not have.                 │
│                                                            │
│  ⚠ AgentCore unticked. People here will not see the Agent  │
│    Builder, the canvas, or agent projects.                 │
└────────────────────────────────────────────────────────────┘
```

**Control:** multi-select **pre-ticked to the parent's entitlement**, with apps the parent lacks rendered disabled and captioned *"not licensed to PwC India"* — visible but unselectable, so the admin learns the constraint instead of wondering where the option went. **Validation:** subset of parent (I1, enforced in the database — the UI merely explains it); at least one app; a live warning naming what disappears.

**So: yes, "PwC-Helix-Finance" gets Helix only.** One form, one checkbox unticked, and every person in that workspace sees Helix and never AgentCore. No separate provisioning, no second directory, no per-person work.

### Adding a person

```
┌─ Add Person to PwC-Helix-Finance ─────────────────────────┐
│ Email     [ aditya.k@pwc.com                          ]   │
│ Role      [ Creator                          ▾ ]           │
│                                                            │
│ ── Product access ───────────────────────────────────────  │
│  ● Workspace default  — Context Helix                      │
│  ○ Restrict this person…                                   │
│                                                            │
│  ⓘ This workspace uses Context Helix. Nothing to choose.   │
└────────────────────────────────────────────────────────────┘
```

**Ruling: a radio, not a multi-select, collapsing to a single read-only line when the workspace has one app.** The overwhelmingly common case must require **zero decisions** — that is what makes the client's "added once" sentence true at the person level and not merely at the workspace level. In a both-entitled workspace the second radio expands to a multi-select plus a **mandatory free-text reason**, because `principal_app_restrictions.reason` is `NOT NULL`. Restricting a colleague is a deliberate governance act and should feel like one.

**The Role list is filtered by the effective apps.** In a Helix-only workspace the dropdown offers Helix roles and platform-neutral roles only, so `agentcore.developer` is not in the list and I4 can never fire from the UI. The trigger exists for the API path.

## 1.8 Enforcement, revocation and the two defects underneath them

### The token carries the answer

AgentCore mints tokens through `create_token(data, expires_delta)` at `services/auth/utils.py:289`. Under Doc 07 §6.5 the control plane becomes sole issuer, RS256, `aud='agentcore'`. Two claims are added:

```json
{ "sub":"…", "org":"…", "apps":["helix"], "cap_epoch":4412,
  "scope_path":"org.pwc_india.fs.helix_finance", "aud":"agentcore" }
```

`apps` is the union of `platform_effective_apps(sub, s)` over every scope the subject is bound at. It is a **coarse gate** — may this person open this product at all — not an authorisation decision. Fine-grained authority remains the action catalogue.

### Where the check happens

**Exactly two places.** At token issue, where the control plane computes `apps` once. And at the product's front door: a single `app.middleware("http")` registered in `create_app()` (`main.py:255`), before routing, testing `THIS_APP in token.apps`.

There is deliberately **no per-endpoint, per-row or per-record app check anywhere**. If you cannot open the product you never reach a handler; if you can, every row you can see is already yours by the existing visibility rules.

### The revocation defect the review found — and it is fatal as originally specified

The design claimed both "zero network I/O" and "narrowing takes effect immediately because `cap_epoch` is bumped". **These are mutually exclusive.** `cap_epoch` keys the L0 LRU and the L1 Redis namespace, but the middleware reads neither — it reads the `apps` array already inside the presented token. Bumping the epoch has literally zero effect on whether the next request is admitted.

Two verified facts make it worse:

- `services/settings/auth.py:24` — `ACCESS_TOKEN_EXPIRE_SECONDS: int = 60 * 60`. **One hour.**
- `services/auth/token_revocation.py:15` — both the writer and the reader early-return on `os.getenv("AUTH_REDIS_SECURITY_KEYS_ENABLED", "false")`. With the default in place, `revoke_user_tokens` is a **silent no-op** and `is_user_token_revoked` is a **silent allow**. The same pattern appears at `identity_blocklist.py:17`.

So the honest answer to "a workspace is downgraded to Helix only while a user holds a live AgentCore session — what happens, and how fast?" is: *nothing happens, for up to 3600 seconds, and with the flag at its default, nothing happens at all.*

**Three corrections, all small, all mandatory:**

1. **The middleware compares `token.cap_epoch` against the current epoch in a local table read**, denying with `403 reason_code=entitlement_stale_token` when the token is behind. That is a local database read, not network I/O — which is the constraint the design actually has, rather than the stricter one it accidentally wrote. Cache it in L0 keyed on `(sub, cap_epoch)` so steady state is an in-process dict hit.

   *Which table, and it is phased.* The one-database ruling deletes L2 as a set of physically duplicated projection tables (§6.6.2 H8), because a product can now read `platform_` rows directly. **AgentCore cannot take that path on day one.** A repository-wide search across the AgentCore backend for `set_config`, `current_setting`, `ROW LEVEL SECURITY` and `CREATE POLICY` returns nothing — it never establishes a transaction-local tenant context, so a direct read of an RLS-protected `platform_` table fails closed with `tenant context not set` (ERRCODE 28000). **So `public.cp_principal_apps` survives as an AgentCore-local table until AgentCore adopts `SELECT set_config('app.org_id', $1, true)` per request transaction, and becomes a direct read of `platform_principal_app_restrictions` and its epoch afterwards.** Helix and the control plane read directly from the outset. Note that `cp_principal_apps` was never a *cache* in the L2 sense — it is the entitlement gate, and it is retained here for an authorisation reason, not a latency one.
2. **`AUTH_REDIS_SECURITY_KEYS_ENABLED=true` moves from an open question into Gate 0**, with a production soak, exactly as Doc 07 §6.1 treats the boot-sequence flags. The entitlement design is unshippable without it.
3. **The revocation key gains an app segment.** Today `_revocation_key(user_id)` returns `auth:revoked_after:user:{user_id}` — a per-user kill switch with no app dimension. Narrowing a workspace from both products to Helix-only would therefore log every affected user out of **Helix**, the product they kept, as a side effect of losing AgentCore. The key becomes `auth:revoked_after:user:{uid}:app:{app}`, each product checks its own key plus the unnamespaced global one, and the acceptance test is: *narrowing app A leaves a live app-B session untouched.*

### The asymmetry, restated honestly

**Widening is lazy. Narrowing is prompt but not instantaneous.** Widening bumps the epoch and emits `entitlement.changed`; the user gains the product at next refresh, at most an hour later, and nobody is hurt by a product appearing late. Narrowing bumps the epoch, emits `session.revoked` on the app-namespaced key, and takes effect within the epoch-check interval — seconds, not "immediately". Say seconds to the client, not immediately.

**Degradation** follows Doc 07 §9 verbatim: entitlement checks **fail open for 24 hours** against the durable local projection, then closed with `503 reason_code=entitlement_stale`. A control-plane outage must never read as a licence revocation, and equally must not become an indefinite bypass.

*And under one database it gets better, so say so rather than quietly dropping the old text.* With the control-plane **service** down, the entitlement rows are still in the same database and still readable, so a direct read is **exact rather than stale** — there is no projection lag because there is no projection. The 24-hour fail-open window therefore applies only to a reader that is on the HTTP path: AgentCore, until it adopts transaction-local org context. For Helix and the control plane's own surfaces there is nothing to fail open *about*, because the authoritative row is right there. What genuinely fails when the service is down is narrower and should be enumerated as such: control-plane **writes**, RS256 token **issuance and refresh** (mitigated by refresh-ahead and by the permanent break-glass local authentication path), **approval** transitions, and **secret decryption** — the last because the per-org key-encryption key is held by the service and not by the database, so a `platform_secrets` row read directly is ciphertext and useless. That is correct behaviour and should be described as a feature.

### The scope-grain defect

`platform_principal_app_restrictions` as originally specified was `UNIQUE (org_id, principal_id)` — one row per person per organisation, org-wide. But entitlement resolves *per scope*. Aman bound `helix.creator` in workspace A (Helix only) and `agentcore.developer` in workspace B (AgentCore only), restricted to `{helix}`: I3 as originally written tests any-scope intersection, finds Helix at A, and passes — leaving a live, valid, ledgered `agentcore.developer` binding at B that can never authorise anything. Silent over-grant on paper, under-grant in practice, invisible to access review. Hence `scope_id` in §1.4 and the "every scope" wording of I3, plus a standing report — *bindings whose role app is not in `effective_apps` at their own scope* — asserted empty in CI.

## 1.9 Every AgentCore change this requires

| # | Change | Mechanism | Flag | Rollback |
|---|---|---|---|---|
| 1 | New table `public.cp_principal_apps(principal_id uuid PK, apps text[] NOT NULL, cap_epoch bigint, updated_at)` — **unprefixed, because new AgentCore tables take no prefix**, and appended to the checked-in AgentCore table list that replaces `hard_delete.py`'s runtime `SQLModel.metadata` scan | SQLModel class **and** Alembic migration in one commit — `command.check()` raises on any diff and `service.py:305` turns that into `RuntimeError`. **Hard-gated on Doc 07 §6.1 item 0.1**, because `_create_db_and_tables` fires `checkfirst=True` on the first boot of any release adding a table and both `stamp("heads")` fallbacks must already be deleted. **And now additionally gated on AgentCore's `include_object` filter having landed and soaked** — without it, `command.check()` sees every `helix_` and `platform_` table as an unexplained diff and halts startup, which would be misdiagnosed as this change | `PCP_ENTITLEMENT_PROJECTION` | Drop table; middleware allows all |
| 2 | Entitlement middleware in `create_app()` (`main.py:255`), before routing | Ships **allow-all**, logging the decision it *would* have made; advances only when the shadow log shows zero would-be denials for a sustained window | `APP_ENTITLEMENT_MODE ∈ {off, shadow, enforce}` | Set `off` |
| 3 | `GET /api/v1/users/whoami` (`api/users.py:1578`) returns `apps: string[]` | Purely additive field on `UserReadWithPermissions` | none | Ignored by old clients |
| 4 | `CustomProductSelector` becomes real | Today `customization/components/custom-product-selector.tsx` is literally `return <></>`, already rendered at `appHeaderComponent/index.tsx:124-127` behind `ENABLE_AGENTCORE` (`customization/feature-flags.ts:10`, currently `false`). **The mount point already exists in production.** Self-suppresses to `<></>` on a single-app list — omitted, never greyed, so an unlicensed product never leaks | `ENABLE_AGENTCORE` | Revert body |
| 5 | `POST /api/v1/users/` forwards `apps` | Part of the Doc 07 §6.4 step-3c facade rewrite. Must preserve four verified behaviours: lookup by normalised name against globally-unique `organization.name`; silent reactivation of a suspended org; `owner_user_id` reassignment; `uq_department_org_name` | `USERS_FACADE` | Flag flip |
| 6 | Token revocation key gains an app segment; `AUTH_REDIS_SECURITY_KEYS_ENABLED` enabled | §1.8 | Gate 0 | — |
| 7 | **No change to `_can_access_model`** | Row presence is the entitlement signal (§2.1). Stated explicitly because a reviewer will expect a filter here | — | — |
| 8 | **No change to `show_in`** | Orthogonal axis (§2.3) | — | — |
| 9 | **No change to `Organization.tier`** | It is a price band. Overloading a dead column with live meaning produces a column trusted for neither purpose. **Drop it** and `OrgTierEnum` at contract | — | — |

---

# 2 · Catalogue scoping — models, MCP, connections, guardrails

> **DIRECT ANSWER — REVISED, AND THE REVISION IS AN IMPROVEMENT. Yes, and the mechanism is now enforced by the database rather than by row absence. The original answer rested on a premise the one-database ruling has removed: that each product must keep its own physical serving row, because Helix has fourteen enforced foreign keys onto `connections`, `model_registry_entries` and `mcp_servers` — eleven of them `ON DELETE CASCADE` — that a physical move across a database boundary would sever. Every one of those fourteen was severed by a *database boundary*. None of them is severed by a *name prefix*. So the catalogues are now physically unified: one `platform_model_registry`, one `platform_mcp_servers`, one `platform_connections`, each carrying both `id uuid PRIMARY KEY` for AgentCore's plain foreign keys and `UNIQUE (org_id, id)` for Helix's composite ones, so all fourteen constraints survive as real, database-enforced, correctly-cascading constraints against one row. There is no second copy to materialise, so "row presence is the entitlement signal" no longer describes anything. What replaces it is stronger, not weaker: with one shared table in one database, the `apps` predicate can be enforced *below* the application, as a row-level security policy keyed on the connecting product role, so a product physically cannot see a catalogue row scoped away from it. The property the original design wanted — a filter that cannot be forgotten, because AgentCore has six drifted copies of the access-check logic to forget it in — is preserved and made structural. One column, `apps` on `platform_catalogue_entries`, still covers all four catalogues. Widening still requires an approval and narrowing still requires an impact check, and neither ever deletes anything. Two honest caveats ride on this: the enforcement is phased, because AgentCore cannot use the RLS path until it sets a transaction-local org context; and it is worth nothing at all if AgentCore connects to production as the database administrator, which is unknown and must be verified.**

## 2.0 The premise that changed, and what replaced it

**This section's original mechanism was row presence.** Two physical rows existed per catalogue object — one per product — keyed on the control-plane id, and "Helix only" simply meant the AgentCore row was never created. Row presence was the permission, so no handler needed a filter and no filter could be forgotten. That was a good mechanism and it was *available* only because a database boundary forced two copies to exist in the first place.

**The catalogues are now physically unified. 07 §3.3's "each product keeps its own physical serving row" is superseded, and the single-database decision is what unlocked it.** The fourteen constraints are unchanged in count and polarity and remain correctly cited in §2.6 below; what changed is that a name prefix does not sever a foreign key while a database boundary does. `platform_catalogue_entries` survives as the polymorphic governance spine with `platform_model_registry.id = platform_catalogue_entries.id` — a shared primary key. What disappears is the *second* copy: previously spine plus one row per product, now spine plus one row, full stop.

**So the entitlement signal must move from row presence to a predicate — and the predicate must land somewhere that cannot be forgotten.** §2.1's argument against a predicate was never that predicates are bad; it was that AgentCore has too many places to put one. That argument is unchanged and is why the predicate goes into the database, not into a handler:

| Phase | Reader | Where the `apps` filter is applied | Why |
|---|---|---|---|
| From day one | Helix, control-plane surfaces | **RLS policy on the unified catalogue tables**, `apps @> ARRAY['helix']` for `helix_app_rw`, under the same `org_id = platform_current_org()` predicate as every other tenancy rule | Helix sets a transaction-local org context by design; a direct read is exact |
| Until AgentCore adopts org context | AgentCore | **Applied server-side by the control plane on the HTTP read path** | A repository-wide grep across the AgentCore backend for `set_config`, `current_setting`, `ROW LEVEL SECURITY` and `CREATE POLICY` returns **nothing**. AgentCore never sets a transaction-local tenant context, so a direct read of an RLS-protected `platform_` table raises `tenant context not set` (ERRCODE 28000) from the fail-closed accessor |
| After AgentCore adopts `SELECT set_config('app.org_id', $1, true)` | AgentCore | The same RLS policy, `apps @> ARRAY['agentcore']` for `agentcore_app` | The predicate becomes structural for both products, at one choke point each |

**Both phases are single choke points, and neither is a per-handler predicate.** That is the property §2.1 defends, and it survives.

**Two things that must be said and not glossed.** First, an RLS policy admitting a product role must exist *at all* — a direct read against a table whose policies do not name your role returns zero rows and looks exactly like missing data, which is the most expensive failure mode available here. Second, and decisively: **an RLS-based boundary is worth nothing if the reading role is privileged.** A `BYPASSRLS` or superuser account voids `FORCE ROW LEVEL SECURITY` on every table while every policy still appears in `pg_policies`. Under three databases an administrator on `agentcore` was still outside `helix`; under one database it is not. **What account AgentCore connects as in production is unknown and must be verified before any of this is claimed as enforcement.**

## 2.1 Why not a predicate in the application — the argument that survives intact

`_can_access_model` exists in **two** async copies that have already drifted — `api/model_registry.py:343` calls `_is_root_user(current_user)` while `api/semantic_search.py:289` tests `role == "root"`, and `model_registry.py:371` carries an extra `created_by`-versus-username check the other lacks. Alongside them sits a **parallel synchronous dict-shaped family** in `components/models/_rbac_helpers.py`: `can_access_model_dict:200`, `can_access_server_dict:259`, `can_access_guardrail_dict:322`, `filter_models_by_rbac:380`, `check_model_access_sync:431`, with its own engine at `_get_sync_engine:25`.

(The earlier characterisation of "three copies of `_can_access_model`" was wrong and the review caught it. The underlying duplication is *worse* than that, not better: two async row-shaped copies, one synchronous dict-shaped family, three asset-type variants of the same logic, and a component-layer database engine of its own. The argument for row-presence strengthens under the corrected facts, and `can_access_server_dict` / `can_access_guardrail_dict` mean the same drift risk applies to MCP and guardrails, not only models.)

Any design requiring a new per-row predicate **in application code** would have to land it in all of those, and keep it correct in all of those forever. That is the argument, and it is unaffected by the unification — if anything the drift evidence strengthens it. **An RLS policy on the unified table requires the predicate in none of them**, which is the same property row presence gave us, obtained a different way. The only thing that changes is *where* the unforgettable thing lives: it was the absence of a row, it is now a policy on a table.

*One sentence to keep the record straight:* the original text here concluded **"Row presence requires it in none."** That conclusion was correct on its premise and the premise has been withdrawn. The replacement conclusion is: **a database-enforced predicate requires it in none either, and unlike row presence it also covers the reads that go through the control plane's own API.**

## 2.2 The governance column

```sql
ALTER TABLE platform_catalogue_entries
  ADD COLUMN apps platform_app_t[] NOT NULL DEFAULT '{}',
  ADD CONSTRAINT ck_catalogue_apps_nonempty CHECK (cardinality(apps) >= 1);
CREATE INDEX ix_catalogue_entries_apps ON platform_catalogue_entries USING gin (apps);
```

A trigger enforces the substantive rule: **`apps ⊆ platform_effective_apps(owning_scope)`.** You cannot onboard a model "for AgentCore" into a workspace that does not have AgentCore. The same column and trigger cover all four asset classes because Doc 07 §3.3 already unifies them under `platform_catalogue_entries.resource_type`. **One column, one trigger, four catalogues.**

## 2.3 `apps` does not replace `show_in`, and must never be merged into it

`show_in` is a **surface** list *within AgentCore* (`orchestrator`, `agent`). `apps` is a **product** list *across products*. Orthogonal, both survive: a model may be `apps = {agentcore, helix}` and `show_in = {agent}` — usable in Helix Lakes and on the AgentCore canvas but hidden from the Orchestrator.

**Do not add `'helix'` to `show_in`.** All four read sites coalesce `NULL` to `["orchestrator","agent"]`. If `show_in` became the product axis, every existing row with `show_in IS NULL` — the default — would need a new meaning, and the safest reading would silently widen every model in production into Helix. Doc 07 §5.1 makes exactly this argument about `is_platform_global`: it is never a backfill default.

## 2.4 The onboarding form

One group directly above the existing checkboxes in `edit-model-modal.tsx`:

```
── Available in ──────────────────────────────────
 ☑ Context Helix        ☑ AgentCore
   └─ ☑ Orchestrator  ☑ Agent Canvas        ← existing show_in, nested
```

The `show_in` checkboxes **nest under and disable with** the AgentCore checkbox, which makes the two axes visually distinct and teaches the relationship without documentation. Default: pre-ticked to the effective apps of the creating user's owning scope, so the common case is again zero decisions.

## 2.5 Widening — Helix only → both

**The target state, after the catalogues are unified.** There is one row, so there is nothing to materialise:

1. Workspace Admin ticks AgentCore, saves.
2. The trigger validates `agentcore ∈ effective_apps(owning_scope)`; hard reject naming the workspace if not.
3. **An approval is required**, routed through the same engine and the same Workspace Admin inbox as every other catalogue decision, as a `catalogue.app_scope_widen` action.
4. On approval, **one statement is the whole act**: `UPDATE platform_catalogue_entries SET apps = apps || 'agentcore', epoch = epoch + 1`, plus a ledger row, in one transaction.
5. The row becomes visible to `agentcore_app` because the RLS policy's `apps @> ARRAY['agentcore']` predicate now matches. **There is no consumer, no outbox hop, no second row and no divergence window.**
6. The model appears in the canvas dropdown at the next `catalogue_epoch` refresh. **No AgentCore-side onboarding, no re-approval, no re-entry of the API key.**

**The whole class of defect the original step 5 carried is deleted by unification, and that is worth stating precisely because it was the hardest-won paragraph in this section.** The original read *"materialise or reactivate"* because the review had found a clean logic error: narrowing deliberately left the AgentCore row in place and disabled, widening was specified as an `INSERT`, and therefore Helix-only → both → Helix-only → both — an entirely ordinary sequence for a model an admin is trialling — collided on the primary key the disabled row still occupied. `platform_dedupe_keys` did not save it, because dedupe is per-event and the second widen is a legitimately new event. The consumer then either dead-lettered, with the control plane confidently reporting `apps={agentcore,helix}` while AgentCore served nothing, or swallowed the error and left `is_active=false` — the same divergence without even a dead-letter to find it by. **With one physical row there is no `INSERT`, no `ON CONFLICT`, no consumer and no cycle to get wrong.** The `ON CONFLICT (id) DO UPDATE … WHERE app_scoped_out_at IS NOT NULL` statement the original specified is no longer needed in the target state.

**But it is needed during the expand phase, and dropping it early would reintroduce the bug.** The migration is expand-contract: `platform_model_registry` is created alongside AgentCore's existing `model_registry`, AgentCore remains the sole writer and reads its own table, then the writer flips and the AgentCore tables become trigger-fed shadows, and only then — gated on measurement, not on a date — are they dropped. **Until that final contract step, AgentCore still has a physical serving row and every word of the original step 5 still applies to it.** Keep the `ON CONFLICT` statement, keep the deliberate `WHERE` on the `DO UPDATE` (it reactivates only rows that were scoped out and leaves a row inactive for an unrelated reason alone, so widening cannot become a back door that re-enables something someone deliberately disabled), keep the identical pattern for `mcp_registry` and `connector_catalogue`, and **keep the widen → narrow → widen cycle test** — it is the shortest path to the defect and it must not be retired before the table it guards is.

`guardrail_catalogue` is the exception and it is permanent: it **stays AgentCore-owned and unprefixed**, so its serving row and this whole mechanism survive contract unchanged for that one catalogue.

## 2.6 Narrowing — both → Helix only. Narrowing never deletes.

This is the most important ruling in the section and it rests on two verified facts.

**Fact one — the foreign keys, and unification makes this argument *stronger*, not weaker.** Eleven `ON DELETE CASCADE` foreign keys land on `connections` from Context Pulse tables, plus `guardrail_catalogue.model_registry_id → model_registry.id` on the AgentCore side. A `DELETE` would either be blocked by a restricting foreign key or cascade through change events, watermarks and CDC slots. Under three databases those constraints could not be created at all across the boundary and the argument rested on what *would* happen if they could. **In one database they are real, created, enforced constraints against `platform_connections (org_id, id)` and `platform_model_registry (id)`, so the cascade is not a thought experiment — it is what PostgreSQL will actually do.** Verified in the Helix pack at `03_connect_and_pulse.sql:108, 159, 183, 207, 236, 273, 349, 373, 396, 414` (ten), `04_lifecycle_and_promotion.sql:126` (an eleventh, `NO ACTION`), `06_consumption_hub_marketplace_autopilot.sql:393` onto the model registry and `:592` onto the MCP servers, and AgentCore's fourteenth at `services/database/models/guardrail_catalogue/model.py:34`.

**Fact two, and it is worse — saved AgentCore flows have no foreign key at all.** `components/models/registry_model.py:55-57` serialises the model choice as the literal string `f"{r['display_name']} | {r['model_name']} | {r['id']}"` into the saved agent JSON, and `build_model` parses `parts[2]` back out as the id. **There is no referential integrity between a saved flow and `model_registry`.** Deleting the row raises no database error, breaks no constraint, and silently breaks every agent that references it — discovered at run time, in production, by a user.

**Therefore narrowing performs three acts and none is a `DELETE`:**

```sql
-- 1 · Control plane: record the decision, bump the epoch.
--     In the target state this is the WHOLE act. The RLS predicate on
--     platform_model_registry stops matching for agentcore_app the moment
--     it commits; no second write, no outbox hop, no divergence window.
UPDATE platform_catalogue_entries
   SET apps = array_remove(apps, 'agentcore'::platform_app_t), epoch = epoch + 1
 WHERE id = :entry_id;

-- 2 · DURING THE EXPAND PHASE ONLY, while AgentCore still has a serving row:
--     disable, never remove. Retire this statement at the same moment the
--     shadow table is dropped — not before.
UPDATE public.model_registry
   SET is_active = false, lifecycle_state = 'app_scoped_out', app_scoped_out_at = now()
 WHERE id = :entry_id;
```

3 · **A physical delete is a separate, later, explicitly-gated act** requiring a reference count of zero, executed by a platform operator, ledgered on its own. It is not a consequence of a checkbox. **Unification does not soften this by one word.** With one shared row, a delete now destroys the object for *both* products at once rather than for one, and the eleven cascades that fire are real rather than hypothetical.

**A mandatory impact check runs before the confirm dialog**, and it must scan the flow JSON rather than the foreign keys, because the foreign keys do not exist:

```sql
SELECT a.id, a.name, u.username FROM public.agent a
  JOIN public."user" u ON u.id = a.user_id
 WHERE a.data::text LIKE '%' || :entry_id::text || '%';
```

```
⚠ 7 agents in 3 projects reference "Claude Opus 4.7".
  Removing AgentCore will stop them at their next run.
  · invoice-triage       (Finance Ops · Aman Verma)
  · contract-summariser  (Legal · Priya N)
  … 5 more
  [ Cancel ]  [ Remove anyway — I have told the owners ]
```

`LIKE` over `data::text` is a deliberate, honest compromise: a substring scan on a JSON blob, it may over-report, and it is the only mechanism available given the serialisation format. Over-reporting on a destructive-action warning is the correct direction to be wrong.

## 2.7 The disabled state must be structurally unwritable

The review found that `is_active = false` is a *suggestion*, not enforcement. `api/model_registry.py` sets `row.is_active = True` at lines 901, 1036 and 1245, plus `@router.put("/{model_id}")` at 1321 and `@router.post("/{model_id}/promote")` at 982 — and line 1036 sits inside the **auto-approval branch**, where a model is promoted and reactivated when the requester is an admin approver, a path that never consults the control plane.

So the platform narrows a credential-bearing model out of AgentCore; an AgentCore `super_admin` promotes it an hour later; `is_active` returns to true; the model reappears on the canvas; the control plane still reports `apps={helix}`. Nothing raises. This matters disproportionately because §2.1's whole argument is that row presence cannot be forgotten — true for **absence**, false for the **disabled state** §2.6 introduces.

**Fix, one DDL line per table:**

```sql
ALTER TABLE public.model_registry
  ADD CONSTRAINT ck_scoped_out_is_inactive
  CHECK (app_scoped_out_at IS NULL OR is_active = false);
```

That covers every current and future write path including the three not enumerated. Then, so the failure is legible rather than a 500, add an explicit guard at the top of `PUT /{model_id}` and `POST /{model_id}/promote` returning `409 reason_code=app_scoped_out` naming the owning workspace, render the row read-only with a "scoped out by platform" badge, and assert nightly that zero rows have `app_scoped_out_at IS NOT NULL AND is_active = true`.

**This section is an expand-phase requirement with an expiry date, and it must not be retired early.** The whole defect here is that the disabled state is a *suggestion* enforceable only by a CHECK constraint, whereas absence was enforceable by nothing being there. Unification removes the disabled state entirely in the target design — there is no AgentCore serving row to set `is_active = false` on, and visibility is decided by an RLS predicate that no AgentCore endpoint can write to. **But the shadow table exists from the catalogue-expand gate until the contract gate, and for that entire window every word above applies.** Ship the CHECK constraint, ship the 409 guards, ship the nightly assertion, and drop them in the same change that drops the table. `guardrail_catalogue` keeps all of it permanently, because it stays AgentCore-owned.

## 2.8 The asymmetry in one line

**Widening flips one array element on one row and requires approval. Narrowing flips it back and requires an impact check. Neither ever drops a row.** Both are single control-plane writes, both are ledgered, both are reversible without data loss.

*What changed, in one line:* the original read *"widening materialises or reactivates a row … both propagate through the outbox."* With one physical catalogue row there is nothing to materialise and no outbox hop between the decision and its effect — the predicate changes and the visibility changes with it, in the same transaction. **The outbox does not disappear from the design; it disappears from this path.** During the expand phase both halves still run, so quote the old sentence for the interim and this one for the target.

---

# 3 · What ships when you sell Helix or AgentCore separately

> **DIRECT ANSWER. Neither the whole codebase nor "individual parts" — in almost every enterprise sale the customer receives no source code at all. They receive either a running service we operate, or a set of sealed container images plus an install package they run themselves. Think of buying a car: you get the car, not the factory or the blueprints; escrow is an insurance policy, not the product. A Helix-only customer receives seven images, **one database carrying two table-name namespaces (`platform_` and `helix_`)** and three DNS names — *this read “two databases” before the client's one-database ruling; the destination changed, the export did not* — the AgentCore images are never pulled, its unprefixed tables and its `alembic_version` lineage are never created, and the words "AgentCore" and "MiCore" are compiled out of the front-end bundle entirely — which is verified feasible, because AgentCore's feature flags are build-time TypeScript constants that Vite tree-shakes. One repository can ship many products because the repository layout and the shipping manifest are different things: per-unit Docker build contexts, already the pattern for AgentCore's six microservices, are the whole mechanism. Two blockers must clear first — the AgentCore repository contains no LICENSE, NOTICE or COPYING file anywhere, and there is no container build for its monolith or front-end at all.**

## 3.1 The three things that could change hands

| What | Plain words | Who has it |
|---|---|---|
| **Source code** | The human-readable text engineers edit | PwC only, in the monorepo |
| **Container images** | Sealed, runnable boxes built from that source | PwC's registry; customers pull the ones they bought |
| **Install package** | The instructions that place the boxes and create the databases | Terraform module, Helm chart, migration Jobs |

The real question is therefore: which sealed boxes, which databases, which migrations, which seeds and which DNS names change hands, in which selling scenario, under which delivery model. That is a nine-cell table and §3.4 is it.

## 3.2 The unit inventory — verified

**AgentCore.** All six microservice ports confirmed twice each (`EXPOSE` and `CMD --port` agree in every file):

| Unit | Port | Evidence | Image today |
|---|---|---|---|
| `agentcore-backend` | 7860 | `main.py:519` | **DOES NOT EXIST** |
| `agentcore-frontend` | 80 | `nginx.conf:14` `listen 80;` | **DOES NOT EXIST** |
| `model-service` | 8001 | `src/services/model-service/Dockerfile:16,18` | buildable |
| `mcp-service` | 8002 | same shape | buildable |
| `pinecone-service` | 8003 | same shape | buildable |
| `graph-rag-service` | 8004 | same shape | buildable |
| `guardrails-service` | 8005 | same shape | buildable |
| `region-gateway` | 8006 | same shape | buildable, **unpinned** |

**Four blocking findings, all verified:**

1. **There is no `docker/` directory.** `find . -iname "Dockerfile*"` returns exactly six files, all under `src/services/`. Yet `.github/workflows/docker-build.yml` references six Dockerfiles under `./docker/` — `build_and_push.Dockerfile`, `build_and_push_base.Dockerfile`, `build_and_push_ep.Dockerfile`, `build_and_push_with_extras.Dockerfile`, `build_and_push_backend.Dockerfile`, `frontend/build_and_push_frontend.Dockerfile` — **none of which exist**. Its path filter references a root `pyproject.toml` and `uv.lock`; neither exists either (the only backend one is at `src/backend/pyproject.toml`). **AgentCore has no reproducible container build for its monolith or SPA.** Whatever runs in production was built some other way and is **unknown — must be verified against the Azure Container Apps configuration.**
2. **The image tags are `cloudgeometry/agentcore*` and `ghcr.io/CloudGeometry/agentcore-*`** — a third-party vendor namespace. No PwC-sold artefact may carry it.
3. **`region-gateway` has no `uv.lock`.** Five of six services have one; its Dockerfile line 11 copies `pyproject.toml` alone. Its build is unpinned and not reproducible.
4. **`agentcore/scripts/keyvault_master.env` is git-tracked and not ignored** — verified by `git ls-files`. It contains `KEY_VAULT_URL`, `agentcore-backend-secret-key`, `agentcore-azure-client-secret` and a Postgres URL with credentials. Given `ALGORITHM: str = "HS256"` at `services/settings/auth.py:23` and `create_token` signing with `SECRET_KEY`, **that key mints a valid token for any user.** If the value matches any deployed environment this is a live authentication bypass, not a hygiene issue. See §3.7.

**Platform Control Plane.** `pcp` on **8007** — chosen in Doc 07 §2.2 precisely because 7860 and 8001–8006 are taken. **It ships in all three selling scenarios without exception.** Selling AgentCore alone still ships the control plane, and Doc 07 §8 argues that is what makes AgentCore-alone sellable at a higher price than it commands today.

**Helix**, from the architecture deck's LLD slide:

| Unit | Endpoint | Deck | Container port |
|---|---|---|---|
| `helix-core` | internal, `api.helix.internal/v1` | 8080 HTTP | **8100** (§4.3) |
| `helix-gateway` | public, `gw.helix.io/v2` and `/mcp` | 443 HTTPS | **8101** |
| `helix-workers` | none, queue consumer | — AMQP | **8102** health only |
| `helix-sandbox` | none, egress-only | →443 out | **8103** health only |
| `helix-copilot` | public, `copilot.helix.io` | 443 HTTPS | **8104** |
| `helix-frontend` | served with the shell | — | 80 |

**Shared data plane** — PostgreSQL + pgvector (5432, PgBouncer 6432, **General Purpose never Burstable**), Azure Managed Redis (6380 TLS), Service Bus / Event Hubs (5671 / 9093), Blob with WORM, Key Vault, ClickHouse, Gitea. **These are prerequisites the customer provides or we provision — they are never artefacts on our shipping manifest.** Confusing the two is the most common cause of a failed enterprise install.

## 3.3 The three delivery models

**M1 · Managed SaaS — PwC operates it.** Nothing physically changes hands but access: three URLs, a signed DPA, and one bootstrap admin account delivered out-of-band with a one-time credential and a mandatory expiry. Entitlement is a row in our database. **This is the default and should be sold as the default** — every enforcement problem in §3.7 disappears here.

**M2 · Customer-cloud (BYO-cloud).** OCI images pulled by immutable digest from `pwcreg.azurecr.io` (never `:latest`), an OpenTofu/Terraform module `pwc-helix-aca` targeting Azure Container Apps (per `TECH_STACK.md` §3, which rules AKS a documented escape hatch rather than a plan), a Helm chart for the AKS path only, one `tfvars`/`values.yaml` with secrets placed directly into the customer's Key Vault, a migration Job manifest per database, a **seed bundle** (§3.4), a signed Ed25519 licence file, a CycloneDX SBOM and cosign signature per image, and a runbook. **No source code.**

**M3 · True on-premises / air-gapped.** Deck slide 1 commits to *"Azure, AWS, GCP or on-prem"*, so it is in scope and it is the most expensive model to support. A single offline bundle: `images/*.tar` as oci-layout, `charts/`, `terraform/`, `migrations/`, `seed/`, `sbom/`, `signatures/`, `licence/`, `MANIFEST.yaml`, `RUNBOOK.md`. **Three things break in M3 and must be designed for, not discovered:** Azure OpenAI is unreachable (a self-hosted endpoint must be registered in the catalogue instead), Entra ID may be unreachable (register the on-prem IdP via `identity_providers`), and licence renewal cannot phone home — which is exactly why §3.7 rules out any phone-home kill switch.

## 3.4 The nine-cell shipping manifest

`platform` = the control-plane database; `agentcore` and `helix` are the product databases. All three live on **one** PostgreSQL Flexible Server (Doc 07 §2.1 — no extra Azure line item).

### S1 · Both products

| | M1 Managed SaaS | M2 BYO-cloud | M3 On-prem |
|---|---|---|---|
| Images | none handed over | `pcp`, `agentcore-backend`, `model-service`, `mcp-service`, `pinecone-service`, `graph-rag-service`, `guardrails-service`, `region-gateway`, `helix-core`, `helix-gateway`, `helix-workers`, `helix-sandbox`, `helix-copilot`, `shell-frontend` — **14** | same 14, as tarballs |
| Databases | `platform`, `agentcore`, `helix` | same | same |
| Migrations | `alembic upgrade head` × 3, from Jobs | same | same, offline |
| Lineages | `alembic_version_platform` (lock 770311) · `alembic_version` (lock 112233, 188 revisions) · `alembic_version_helix` (lock 880412) | same | same |
| **Seed** | `action_catalogue`, `roles`, `role_actions`, `provider_catalogue`, `binding_templates`, `platform_policy_floors` | same | same |
| Bootstrap | `platformctl bootstrap` | same | same |
| Front-end build | `PRODUCT_SCENARIO=both` | same | same |
| DNS | shell path-mounted `/agentcore` `/helix` `/platform` `/ops`, plus `gw.` and `copilot.` | customer-chosen, 3 names minimum | internal only |
| Public ports | 443 only | 443 only | 443 only |

The image count is **14, not 15**. `PRODUCT_SCENARIO=both` *is* the shell, so shipping both `agentcore-frontend` and `shell-frontend` was double-counting the same artefact — the review caught it and R3 below is what makes them mutually exclusive.

### S2 · Helix alone

| | M1 | M2 | M3 |
|---|---|---|---|
| Images | none | `pcp`, `helix-core`, `helix-gateway`, `helix-workers`, `helix-sandbox`, `helix-copilot`, `helix-frontend` — **7** | same 7 |
| Databases | `platform`, `helix` — **`agentcore` is never created** | same | same |
| Migrations | platform + helix lineages | same | same |
| **Seed** | as S1 | same | same |
| Bootstrap | `platformctl bootstrap --org-name --home-region --residency-family --operator-email`; refuses if any org exists | same | same |
| Front-end build | `PRODUCT_SCENARIO=helix_only` — AgentCore code is **absent from the bundle** | same | same |
| DNS | `acme.helix.pwc.cloud`, `gw.…`, `copilot.…` | customer-chosen | internal |
| Absent by construction | canvas, Agent Runtime, agent catalogue, Playground, all six AgentCore microservices | same | same |

### S3 · AgentCore alone

| | M1 | M2 | M3 |
|---|---|---|---|
| Images | none | `pcp`, `agentcore-backend`, `agentcore-frontend`, `model-service`, `mcp-service`, `pinecone-service`, `graph-rag-service`, `guardrails-service`, `region-gateway` — **9** (+1 if the trace backend is ours) | same |
| Databases | `platform`, `agentcore` — **`helix` is never created** | same | same |
| Migrations | platform + agentcore lineages | same | same |
| **Seed** | as S1 | same | same |
| **Bootstrap** | `platformctl bootstrap` — **added**; the original manifest listed it only under S2, so an AgentCore-alone customer got a control plane with no org and no operator | same | same |
| Shape | Doc 07 §8 as revised: **one container, two processes**, **one** database on one server with **two database logins**, one connection string each. *“Two databases on one server” is superseded; two processes is unchanged and is now doing all the work.* | same | same |
| Boot flag | `AGENTCORE_MANAGE_SCHEMA_ON_BOOT=false`; migrations from an init container | same | same |

### The rulings embedded in that table

**R1 — the control plane ships always.** No scenario omits it. It is the identity, session and token issuer for both products.

**R2 — only the databases for products sold are created.** An empty `helix` database on an AgentCore-only customer is a schema that drifts, a backup that costs money and an attack surface with no owner. The three Alembic lineages are already independent, so omitting one is free.

**R3 — the front-end is built per scenario, not flagged at runtime.** Verified feasible and the single strongest licence control available, at zero cost: `src/frontend/src/customization/feature-flags.ts` is a plain TypeScript module of nineteen `export const` booleans (`ENABLE_AGENTCORE = false` at line 10). Vite tree-shakes on constant folding, so a build with it false **does not contain the AgentCore code paths at all**. Extend to scenario-selected files — `feature-flags.both.ts`, `.helix.ts`, `.agentcore.ts` — chosen by a Vite alias driven by a `PRODUCT_SCENARIO` build arg.

**R4 — one registry, one repository per unit, immutable digests.** `pwcreg.azurecr.io/<unit>@sha256:…`, never a mutable tag, every digest recorded in `platform_release_bundles`.

**R5 — the Seed row is not optional.** Following the original manifest literally produced running containers, green migrations, a bootstrap operator — and an **empty `role_actions` table**, so every gated action denies. `decide()` is the union of allows across applicable bindings; a union over an empty set denies everything. Verified: the entire 5,383-line schema pack contains **exactly one `INSERT INTO` statement**, the ten-row `global_control_plane_allowlist` seed at `00_conventions.sql:213`. `roles`, `action_catalogue`, `role_actions`, `platform_policy_floors`, `task_slot_definitions`, `inference_rules`, `feature_flags` and `connector_definitions` are all unseeded. The seed bundle must be versioned, reviewed, applied by an idempotent Job upserting on natural key, and its digest recorded in `platform_release_bundles` beside the image digests so the seed version is part of the support contract.

## 3.5 Why a monorepo is perfectly compatible with selling parts separately

**Plain words.** A supermarket warehouse holds every product the chain sells; a delivery van holds only what one customer ordered. Nobody thinks the warehouse layout constrains the order. **The repository is the warehouse; the shipping manifest is the van.** The picking list, in software, is the Docker build context.

**And the repo already proves it works.** Every one of the six microservice Dockerfiles does `COPY pyproject.toml uv.lock ./` then `RUN uv pip install --system .` then `COPY app ./app` — paths *relative to the build context*, and the context is the service directory, not the repository root. So `docker build src/services/model-service` sees that directory and **nothing else in the repository**. The image physically cannot contain another unit's code.

```bash
REG=pwcreg.azurecr.io; VER=2.4.0

for svc in model-service mcp-service pinecone-service \
           graph-rag-service guardrails-service region-gateway; do
  docker build -t $REG/agentcore-$svc:$VER \
    -f src/services/$svc/Dockerfile src/services/$svc   # context = service dir
done

docker build -t $REG/agentcore-backend:$VER -f docker/agentcore-backend.Dockerfile .   # TO BE WRITTEN

docker build -t $REG/helix-frontend:$VER  -f docker/frontend.Dockerfile --build-arg PRODUCT_SCENARIO=helix_only .
docker build -t $REG/shell-frontend:$VER  -f docker/frontend.Dockerfile --build-arg PRODUCT_SCENARIO=both .

docker build -t $REG/pcp:$VER -f platform/Dockerfile platform/
for u in core gateway workers sandbox copilot; do
  docker build -t $REG/helix-$u:$VER -f helix/$u/Dockerfile helix/$u
done
```

**Three CI jobs are non-negotiable.** `build-matrix` (one job per unit, path-filtered via the existing `dorny/paths-filter` config, pushing by digest); `bundle` (assembles `bundle-{both,helix_only,agentcore_only}.yaml` from the digests and writes a `platform_release_bundles` row — **the manifest is generated, never hand-written**); and `isolation-gate` (check out the monorepo, **delete the AgentCore packages from the workspace entirely**, build the Helix scenario — if it builds and its tests pass, the boundary is real — plus `grep -ri "agentcore\|micore"` over the emitted Helix production bundle asserting zero hits, plus an `import/no-restricted-paths` lint rule so the failure arrives at PR time).

**Ruling: do not introduce Bazel, Nx or Pants.** Docker build contexts plus a path-filtered matrix plus a generated bundle file is sufficient for fourteen units. A build system is a six-month project solving a problem this repository does not have.

**What the customer's registry sees.** An S2 customer mirroring into their own ACR runs `oras copy` for seven repositories. Their registry never contains an `agentcore-*` repository and their pull secret is scoped to seven names. **Even the artefact catalogue leaks nothing about the product they did not buy** — the same discipline the UI applies by omitting rather than greying the product switcher.

## 3.6 Escrow and contractual demands for source

Three distinct asks are routinely confused. Separate them at contract time.

| Ask | What it means | What we give |
|---|---|---|
| **Escrow** | "If PwC exits, we must keep running" | A deposit with NCC / Iron Mountain, released only on defined trigger events |
| **Audit / inspection** | "Our security team must read the code" | Read-only, supervised, clean room, no copy, NDA, named individuals |
| **Full delivery** | "We own it" | A perpetual source licence, priced as a different product |

The monorepo makes the first two a **filtered export rather than a fork**:

```bash
git clone --depth 1 --branch v2.4.0 <origin> /tmp/escrow && cd /tmp/escrow
git filter-repo --force \
  --path helix/ --path platform/ --path src/frontend/ --path packages/ \
  --path docker/frontend.Dockerfile \
  --path infra/terraform/pwc-helix-aca --path infra/helm/pwc-helix
syft . -o cyclonedx-json > sbom.cdx.json
```

Three properties, each a contractual clause. **It is a snapshot, not a branch** — a tarball, no git remote, no ongoing sync, no merge path back. **It must build** — an escrow deposit that does not compile is worthless and is the commonest escrow failure; the release job builds the filtered export in a clean container and compares the image digest against the shipped one, and *a deposit is not valid until that comparison passes*. **It excludes the other product entirely** — only possible because the build contexts are already separated.

### Two blockers before any source-bearing transaction

**Blocker 1 — no licence file.** `find . -iname "LICENSE*" -o -iname "NOTICE*" -o -iname "COPYING*"` returns exactly one hit, `src/frontend/src/alerts/notice`, a UI directory. No `license` field in `src/backend/pyproject.toml` or `src/frontend/package.json`. The strategy set records AgentCore's domain objects as renamed Langflow objects — "agent" from `flow`, "project" from `folder` — and a repository-wide grep for `langflow` now returns **zero** hits, so the lineage has been textually scrubbed while the upstream licence file is absent. Under an MIT-style upstream licence, redistributing a derivative with the copyright notice removed is a licence breach, and a PwC-branded governance product is the worst possible place to have one. **No escrow, audit or delivery may be signed until counsel produces a provenance and third-party attribution report and `LICENSE` plus `NOTICE` are committed.** Helix has no such exposure — it is greenfield — which is a further argument for leading commercially with S2.

**Blocker 2 — the tracked secret.** `git filter-repo --path` is a filter over **history**, so deleting `scripts/keyvault_master.env` today does not remove it from a deposit. Sequence matters and deletion is not the first step:

1. **Rotate** `agentcore-backend-secret-key`, the Azure client secret, the Postgres password and the `region-gateway` `api_key` in `regions.json` in every environment, and confirm rotation before anything else. Treat the signing-key rotation as a forced global logout and schedule it.
2. Remove both files from the working tree, replace with valueless `.example` templates, add `*.env` and `regions.json` to `.gitignore`.
3. **History-rewrite with `git filter-repo --invert-paths` before any deposit, clean room or delivery.**
4. Add secret scanning (gitleaks or trufflehog) as a required CI check and a pre-commit hook. This is cheaper than any other work item here and is currently absent from all of them.
5. Add "no secret material in the deposit" to the escrow acceptance criteria beside "it must build".

## 3.7 What actually enforces the licence — honestly

### The four layers, strongest first

**Layer 0 · Build-time exclusion. Strongest, free, already available.** If the code is not in the image it cannot be enabled. An S2 customer's bundle contains no canvas, their deployment contains no `agentcore-backend` image, their server has no `agentcore` database. To "enable AgentCore" they would have to obtain images they were never given a pull secret for. **Push as much enforcement into this layer as possible** — R3 and R4 are what deliver it.

**Layer 1 · Signed licence token.** Where one image serves multiple entitlements (the shell, the control plane), an Ed25519 JWS with `scenario`, `products[]` (state, `valid_to`, `max_orgs`, `max_seats`), `features`, `deployment_id`, `jti`, `nbf`, `exp`. Private key in PwC's platform Key Vault; public key baked into the `pcp` image. Verified **offline** at boot and every fifteen minutes — which is what makes it work air-gapped. Key rotation is a chart value with a two-key overlap window.

**Layer 2 · Runtime entitlement check.** `GET /platform/v1/me/entitlements`, with §1.8's fail-open-24h rule. **Two clocks that must never be conflated:** control-plane *unreachability* fails open 24h then closed; licence *expiry* goes `active` → `grace` (30 days, banner, full function) → `expired` (mutations return `402`, **reads continue indefinitely**). **Never delete data. Never hard-stop reads.** A kill switch that bricks a governance platform holding a customer's semantic model is a support catastrophe and a reputational one.

**Layer 3 · Telemetry.** Inherent in M1. In M2 an opt-in heartbeat posting `{deployment_id, licence_jti, unit_digests, org_count, seat_count}`, contractually required for the support SLA and **never a gate on function**. It does not exist in M3 and the on-prem contract prices that in.

### The honest part

**Technically, very little stops a determined customer who holds the images.** The backend is Python; `uv pip install --system .` installs readable `.py` files; anyone with the image can `docker run --entrypoint sh` and edit the entitlement check. Python obfuscation is theatre. Signature verification is patched out by the same edit.

**So state the purpose correctly.** The technical layers make accidental or casual over-use **impossible** and deliberate breach **provable**. Provability is real value: the licence `jti` and the unit digests are written into the hash-chained ledger on every boot, so a tampered deployment cannot produce a clean audit record.

**The real commercial controls, and these are what belong in the contract:**

1. **The audit right** — annual inspection of deployment records with liquidated damages calibrated to list price. This is what enterprise software has always relied on and it works because the buyer is a firm with a reputation.
2. **Updates and CVE patches** — the platform depends on FastAPI, SQLAlchemy, psycopg3, ~200 further Python packages, React 18, Vite 6 and seventeen Radix packages. An unpatched fork accumulates disclosed vulnerabilities within months and no PwC customer's own security function will accept that. **This is the strongest control by a wide margin.**
3. **The model dependency** — where PwC brokers Azure OpenAI capacity or holds the Modified Abuse Monitoring approval permitting zero-retention prompts, the customer cannot serve content-classed prompts without us. Where they bring their own, this control is absent; price accordingly.
4. **Assurance value** — the buying reason for a governance platform is that its outputs are defensible. A tampered build cannot be attested. Breaking the licence destroys what they paid for.
5. **The hosted licence service**, which exists only in M1 — another reason M1 should be the default.

**Ruling: build Layers 0, 1 and 2. Do not build a phone-home kill switch.** It cannot work in M3, it converts a network incident into an outage, and its blast radius is the customer's production.

## 3.8 Worked example — Client X buys Helix only, in their own Azure tenant

S2 × M2. Three-year term, 5 orgs, 500 seats, Central India, Marketplace off, Autopilot on.

1. **Contract and licence.** Order form fixes `scenario: helix_only`, ceilings, feature flags, support tier and the audit right. Licensing issues the Ed25519 JWS.
2. **Registry access.** An ACR pull token scoped to exactly seven repositories. They mirror with `oras copy`. **No `agentcore-*` repository is visible to that token.**
3. **Prerequisites, provisioned by them, verified by us.** PostgreSQL Flexible Server **General Purpose** — never Burstable, which disables the built-in PgBouncer and forces a session-mode pooler that leaks `app.org_id` across recycled backends. `pgvector`, PgBouncer transaction mode on 6432, zone-redundant HA. Redis with private endpoint. Service Bus + Event Hubs. Blob with immutability for the ledger's WORM tier. **Two Key Vaults** — a platform vault with purge protection **on**, per-org KEK vaults with purge protection **off**, because purge protection makes cryptographic erasure impossible for 7–90 days while appearing correct. ClickHouse, Gitea, Entra ID with OIDC + SCIM. Azure OpenAI **regional** with a custom subdomain and private endpoint — never "Global Standard" or "DataZone", which route out of region by design and are indistinguishable from regional ones in application code. **File the Modified Abuse Monitoring application now**; without it prompts are retained 30 days and the endpoint carries `content_prohibited=true`. It has lead time and it is gating.
4. **Network.** VNet `10.20.0.0/16`; subnets per §4.7. Private endpoints for Postgres, Key Vault, Blob, Azure OpenAI. Front Door with WAF the **only** public ingress. mTLS between units. Note that private endpoints trigger the ACA Dedicated Plan Management fee even when every app runs on Consumption — price it.
5. **Databases and roles.** Create `platform` and `helix`. **Do not create `agentcore`.** In `platform`: `cp_owner` (`NOLOGIN NOBYPASSRLS`), `cp_app_rw` (non-owning, `NOBYPASSRLS` — the app connects as this), `cp_secrets`, `cp_ro`. **Connecting as the Flexible Server admin login voids every RLS policy** — the admin sits in `azure_pg_admin` and is typically the table owner. Probe `CREATE EXTENSION ltree` in **both** databases before proceeding; extensions are database-wide objects and installing it in `helix` does nothing for `platform`.
6. **Migrations, from Jobs.** `platform` then `helix`. Never from a request-serving process. Assert `alembic heads` returns exactly one revision per lineage.
7. **Seed.** The versioned bundle from R5. Assert `SELECT count(*) FROM platform_role_actions` is non-zero.
8. **Deploy.** `tofu apply` with `pwc-helix-aca`. Six Container Apps: `helix-core` (8100, `minReplicas: 1`), `helix-gateway` (8101, HTTP scaler, warm), `helix-copilot` (**8104**, warm), `helix-workers` (no ingress, KEDA `azure-servicebus`, scale-to-zero), `helix-sandbox` (no ingress, egress-only, scale-to-zero), `helix-frontend` + `pcp` (8007). Keep workers on portable KEDA scalers so the AKS escape hatch stays cheap.
9. **Licence.** The JWS into their platform Key Vault as `platform-licence`. The control plane verifies it against the baked-in public key and writes `platform_entitlements` rows.
10. **Bootstrap.** `platformctl bootstrap …`, once, as a Job. Refuses if any org exists. Creates the org, one `break_glass` operator with a mandatory expiry and a one-time credential, one binding marked `source='bootstrap'`, exempted from the parent-scope trigger and written to the ledger. **Plus the platform-neutral administrative binding from §1.6.**
11. **DNS and certificates.** `helix.clientx.com`, `gw.helix.clientx.com`, `copilot.helix.clientx.com`, their certificates on their Front Door. `api.helix.internal` resolves inside the VNet only. **Only 443 is reachable from the internet.**
12. **Acceptance gates, before sign-off.** A two-org fixture in one connection pool leaks zero rows across every tenant table. No application role reports `rolbypassrls` or `rolsuper`. Every tenant-classified table has a `tenant_isolation` policy and `relforcerowsecurity = true`. `grep -ri "agentcore\|micore"` over the served bundle returns zero. `/platform/v1/me/entitlements` returns exactly `[{product:"helix", state:"active", …}]`. The bootstrap operator can perform one gated action of each risk class. Sever the control plane for **90 minutes** — not for the token TTL — and assert reads served **from the authoritative `platform_` rows by direct SQL** (*this gate previously read "served from the L2 projection"; the projection tables are deleted under the one-database ruling — see §6.6.2 H8 — and the assertion is now stronger, because those reads are **exact rather than stale** and carry no `X-Platform-Staleness` header*), typed `503` with `reason_code` on every mutation, and successful degraded refresh after minute 61 rather than lockout. What genuinely fails when the *service* is down is narrower and is what the gate must enumerate: control-plane **writes**, RS256 token **issuance and refresh**, **approval** transitions, and **secret decryption** — the per-org KEK is held by the service, not the database, so a `platform_secrets` row read directly is ciphertext and useless, which is correct and is a feature.

**If Client X later buys AgentCore**, the delta is an expanded pull token (eight more repositories), **AgentCore's unprefixed tables and its `alembic_version` lineage running into the *same, existing* database** (*this previously read `CREATE DATABASE agentcore`; under the one-database ruling there is no second `createdb` — the delta is a third Alembic lineage against the database that is already there, plus AgentCore's `include_object` deny-list and its `agentcore_app` role and grants*), a re-issued licence with `scenario: "both"`, and a front-end redeploy at `PRODUCT_SCENARIO=both`. The control plane, the identity tree, the people, the bindings, the approvals and the catalogue governance spine are already there and are not migrated. **That upsell path is a direct commercial argument for the control-plane architecture.**

## 3.9 Work items

| # | Item | Gates |
|---|---|---|
| **P-0** | **Rotate the credentials in `scripts/keyvault_master.env` and `regions.json`; add secret scanning to CI** | Everything |
| **P-1** | Write `docker/agentcore-backend.Dockerfile` and `docker/frontend.Dockerfile`; repair `docker-build.yml` and `changes-filter.yaml` | Every scenario, every model |
| **P-2** | Move image tags off `cloudgeometry/*` and `ghcr.io/CloudGeometry/*` | Any sale |
| **P-3** | Scenario-scoped `feature-flags.*.ts` + Vite alias + `PRODUCT_SCENARIO` | S2, S3 |
| **P-4** | `isolation-gate` CI job | S2 |
| **P-5** | `bundle.yaml` generator + `platform_release_bundles` writer | All |
| **P-6** | OpenTofu module `pwc-helix-aca` and Helm chart `pwc-helix` | M2, M3 |
| **P-7** | Licence service: Ed25519 signer, `platform_licence_grants`, verifier, grace state machine | M2, M3 |
| **P-8** | Escrow export target + reproducible-build verification + history rewrite | Escrow |
| **P-9** | **Licence provenance and attribution report; commit `LICENSE` and `NOTICE`** | **All source-bearing transactions** |
| **P-10** | SBOM and cosign signing per unit in CI | M2, M3 |
| **P-11** | **The seed bundle and the `role_actions` matrix** | All — without it the system denies everything |
| **P-12** | Add `uv.lock` to `region-gateway` | Reproducible builds |

---

# 4 · Folder structure and the complete port map

> **DIRECT ANSWER. There is no conflict between the architecture deck and reality — the deck mixes two different kinds of port. 443 is the EDGE port: the single door on the internet, terminated once by Azure Front Door, which distinguishes traffic by hostname and URL path rather than by port number. So "443 · HTTPS" appearing three times on the LLD slide is one true statement about three units, not a contradiction. 8080-style numbers are CONTAINER ports: the socket each process binds inside the private network, where nobody outside can reach it, and every container needs its own distinct one even though all of them are published on the same 443. Verified from the files: AgentCore's monolith is 7860 and its six services are 8001 model, 8002 mcp, 8003 pinecone, 8004 graph-rag, 8005 guardrails, 8006 region-gateway — every one confirmed twice by both EXPOSE and CMD. The control plane takes 8007. Helix's five units take 8100 Core, 8101 Gateway, 8102 Workers, 8103 Sandbox, 8104 Copilot. Reserved bands: 78xx AgentCore, 80xx platform, 81xx Helix, 30xx front-ends in development. One monorepo, one `ports.yaml` at the root that CI checks against every Dockerfile, so a port can never drift again.**

## 4.1 The six services, verified three ways, and where each one now lives

Re-verified for this pass against a third source — the `port: int` default in each service's `app/config.py` — which agrees with both Dockerfile values in every case. **The code has never disagreed with itself about a port. Only prose has.**

| Process | Target folder | EXPOSE | CMD `--port` | `config.py` default | Moves? |
|---|---|---:|---:|---:|---|
| Monolith | `agentcore/src/backend/` | — (no Dockerfile) | — | `main.py:516-519` → 7860 | no |
| **model-service** | **`platform/services/model-service/`** | 8001 | 8001 | `:67` → 8001 | **yes** |
| **mcp-service** | **`platform/services/mcp-service/`** | 8002 | 8002 | `:66` → 8002 | **yes** |
| pinecone-service | `agentcore/src/services/pinecone-service/` | 8003 | 8003 | `:57` → 8003 | no |
| graph-rag-service | `agentcore/src/services/graph-rag-service/` | 8004 | 8004 | `:57` → 8004 | no |
| guardrails-service | `agentcore/src/services/guardrails-service/` | 8005 | 8005 | `:67` → 8005 | no |
| region-gateway | `agentcore/src/services/region-gateway/` | 8006 | 8006 | `:31` → 8006 | no |
| Frontend (nginx) | `agentcore/src/frontend/` | — (no Dockerfile) | `listen 80;` | `nginx.conf:14` | no |
| Frontend (dev) | `agentcore/src/frontend/` | — | — | `config-constants.ts` → `PORT = 3000` | no |

**The brief's "8001–8005ish" was low by one; the range is 8001–8006 inclusive and the earlier caveat that "only 8001 is confirmed" is retired.**

**Two services move folder and both keep their port.** `model-service` and `mcp-service` move to `platform/services/`. The band `8001–8006` therefore stops being an *AgentCore* band and becomes a *service* band spanning two folders; it stays frozen at six members so that 8007 can never be squeezed. **A folder move is a repository change; renumbering a live service is a deployment change** touching ingress, service discovery, every `*_SERVICE_URL` in a production `SettingsService` and any network policy that names a port. It carries real risk and buys nothing.

*Why those two and not the others, in one line each.* **model-service** passes on evidence rather than architecture taste: `components/models/registry_model.py:4` states *"No provider SDKs are imported here"*, the component builds a proxy and delegates with **no fallback path at all**, thirteen AgentCore modules import its client, and Helix needs the same capability for embeddings, judges, Autopilot and Talk-to-Data — so moving the service to sit with the registry it serves resolves an existing production drift instead of compounding it. **mcp-service** passes on catalogue co-location and drift-removal only; Helix does not consume it before P3, and its day-one tool need is `reference_tools` — executable views over governed Helix reference concepts — which mcp-service cannot serve and should not try to. **guardrails-service** splits at the table and code-path level but never at the deployment level: `shield_rulesets.lake_id` is `NOT NULL`, Shield rules are compiler output from an ontology guardrails-service has no access to, and an 8–20 ms enforcement budget forbids a network hop, so Helix builds the Shield inside helix-core and calls guardrails-service only for Tier 2 NeMo from P2. **graph-rag-service** is Neo4j and Doc 11 §3.4 answers the Neo4j question with a flat no. **pinecone-service** is Pinecone SaaS and both `TECH_STACK.md` and Doc 11 rule pgvector in the same database with no second store. **region-gateway**'s *credential* moves to a platform-issued scoped service-account token; its folder does not, because moving the folder would leave the synthetic root superuser exactly where it is.

**The move itself is `git mv` and nothing else, and the timing argument is the strongest available.** Neither moved service imports anything from `agentcore.*` — a recursive search across all six service trees returns nothing; every internal import is `from app.…`, the Dockerfile sets `WORKDIR /app` and copies `app ./app`, and the entrypoint is `app.main:app`. And the move has **zero CI blast radius today**: a search across all 31 workflow files in `agentcore/.github/workflows/` for `src/services`, `model-service` or `mcp-service` returns zero matches, and `.github` sits one level below the repository root so none of them runs at all. Moving the folders **before** the pipelines are hoisted and authored costs one `git mv`; moving them afterwards costs a pipeline rewrite plus a coordinated cutover. **Move model-service first and alone; mcp-service follows only after a full stable release cycle** — model-service is on the critical path of every agent run and you want unambiguous attribution if something breaks.

**One thing the folder move does *not* do, and conflating them is how this goes wrong.** Repointing a moved service at the unified `platform_model_registry` is a separate, later commit in a separate release. The folder move is trivially reversible — revert the `git mv`, restore the previous Key Vault DSN secret value, redeploy the prior image tag, and AgentCore observes nothing at any point in either direction because port, URL, image name and `x-api-key` are unchanged throughout. The table change is not reversible in that way. Keep them apart.

Four defects fall out of this pass, all real:

1. **No Dockerfile for the monolith and none for the front-end** (§3.2). The monolith's 7860 exists only inside an `if __name__ == "__main__":` block that a container `CMD` bypasses.
2. **`region-gateway` has no `uv.lock`** — its build is unpinned.
3. **Two wrong port docstrings in `services/settings/base.py`** — the `guardrails_service_url` docstring documents `http://localhost:8003` when the service listens on **8005**, and the `rag_service_url` docstring documents `http://localhost:8005`, which is guardrails' actual port, for a "unified RAG microservice (Pinecone + Graph RAG)" that has no folder, no Dockerfile and no port. The `pinecone_service_url` and `graph_rag_service_url` docstrings are correct at 8003 and 8004. Net effect: **8003 appears as the documented port for two different services and 8005 is documented for a service that does not exist.** These are docstrings, not values — the real values come from environment — but the `ports.yaml` gate must extend to them, exactly as `06_Decisions_Risks_and_Open_Questions.md` D19.9 already requires. Fix them; they are a live bug, not a typo.
4. **`src/services/region-gateway/regions.json` contains a checked-in credential** — `"api_key": "agentcore-backend-svc-key-001"` on all three region entries, alongside `"api_url": "http://localhost:7860"` for the hub. It confirms 7860 as the hub port and it is a secret in source control.

One structural fact that shapes §4.6: **the monolith does not serve the SPA.** `main.py:29` imports `StaticFiles` but a grep for `mount(` returns nothing. nginx serves the bundle on :80; the monolith serves `/api/` on 7860. Two containers, always.

### The 7860 caveat the review found

The only uvicorn invocation is:

```python
if __name__ == "__main__":
    uvicorn.run("agentcore.main:create_app", host="127.0.0.1", port=7860,
                workers=get_number_of_workers(), log_level="error", reload=True, loop="asyncio")
```

`host="127.0.0.1"` binds loopback — inside a container that is unreachable from nginx, from the ACA probe, and from anything else in the VNet. `reload=True` is a development file-watcher that silently disables the `workers` argument, so `get_number_of_workers()` — `(cpu_count()*2)+1` — has no effect at all. And the whole block is under `if __name__ == "__main__"`, which a container `CMD` bypasses. **So "the monolith is 7860, verified at main.py:519" is true as a citation and misleading as a specification.** P-1 must be written from the deployed configuration, not from this block: `CMD ["uvicorn","agentcore.main:create_app","--factory","--host","0.0.0.0","--port","7860","--workers","$WEB_CONCURRENCY"]`, no `--reload`, worker count as an environment variable rather than a CPU-derived constant (ACA CPU limits make `cpu_count()` report the *host's* cores — `(cpu_count()*2)+1` on a 64-core node is 129 workers in a 1-vCPU container). `--factory` is required because `create_app` is a factory, not an app instance. Mark that `ports.yaml` row `source: verified-from-deployment` rather than `source: repository`, so the map records its own confidence.

## 4.2 Why the six services need no public path

The monolith reaches every microservice through a settings-supplied base URL plus an `x-api-key` header. The browser never calls them. Router prefixes: model `/v1` and `/v1/registry`; mcp `/v1/mcp`; guardrails `/v1/guardrails`; pinecone `/v1/pinecone`; graph-rag `/v1/graph`; region-gateway `/api/regions` plus a cross-region proxy to peer hubs on 7860.

**Ruling: none of the six is published through the reverse proxy.** This is already true and must stay true — `/v1/pinecone` on a public path would be an unauthenticated vector-store API away from a header check. **The folder move changes nothing here.** Four of the six now live under `agentcore/` and two under `platform/`, but all six remain private, all six keep their `x-api-key`, and none of them gains an nginx `location` block. The reverse proxy has no opinion about repository layout.

## 4.3 Reconciling the deck's five Helix units

**Ruling 1 — Core moves from 8080 to 8100.** 8080 is the single most-collided port on a developer machine (Tomcat, Jenkins, Vite preview, half of every proxy tutorial), and Helix is five deployables that must all run on one laptop. Assigning Core a number inside a reserved Helix band gives the other four an obvious home. The deck's *name*, `api.helix.internal/v1`, is what application code and mTLS certificates depend on; the number behind it is a deployment detail. If the client wants 8080 preserved literally, `HELIX_CORE_PORT` overrides it — but the checked-in default is **8100**.

**Ruling 2 — "no endpoint" means no *business* endpoint, not no socket.** Workers must still expose `/healthz`, `/readyz` and `/metrics`, because Container Apps needs a liveness probe and managed Prometheus needs a scrape target. Denying it a port means health is inferred from process liveness, which cannot distinguish "running" from "wedged on a poisoned message". Workers binds **8102**, pod-IP only, no ingress object and no Front Door origin; work still arrives over AMQP 5671. Same shape for **Sandbox on 8103**, reachable only from the Workers and API subnets by network policy, egress restricted to 443 outbound.

**Ruling 3 — Gateway and Copilot keep separate hostnames, and the reason is a security property.** The app shell sets `access_token_ag` as a host-only cookie with `path: "/"` and no `domain` attribute. If the Gateway lived at `app.helix.io/gw`, every MCP call from a third-party IDE would carry that cookie and a Gateway grant would become confusable with a logged-in human session. Separate origin = the cookie cannot ride along = the Gateway can only ever be authorised by its OAuth2 bearer token. Copilot is separated for the same reason plus one more: it dogfoods the public Gateway contract, so it must be an outside guest.

**Ruling 4 — every internal port is HTTP-over-mTLS.** The container listens with plain HTTP on 81xx and the mesh terminates mTLS at the pod boundary. Do not read the deck's `8080 · HTTP` as "unencrypted on the wire".

## 4.4 The complete port map

| # | Process | Product | Internal port | Public hostname + path | Scaling | Internet-reachable |
|---|---|---|---|---|---|---|
| 1 | Frontend / shell (nginx) | shared | **80** | `app.<tenant>.io/` | 2+ replicas | **Yes**, via Front Door |
| 2 | AgentCore monolith | AgentCore | **7860** | `app…/api/*`, `/health*` | 2–10, HTTP scaler | Yes, path-mounted |
| 3 | model-service ⇢ **moved** | **platform** | **8001** | — | 1–5 | No |
| 4 | mcp-service ⇢ **moved** | **platform** | **8002** | — | 1–5 | No |
| 5 | pinecone-service | AgentCore | **8003** | — | 1–3 | No |
| 6 | graph-rag-service | AgentCore | **8004** | — | 1–3 | No |
| 7 | guardrails-service | AgentCore | **8005** | — | 1–5 | No |
| 8 | region-gateway | AgentCore | **8006** | — | 1–2 | No |
| 9 | **Platform Control Plane** | platform | **8007** | `app…/platform/v1/*`, `/.well-known/jwks.json` | **min 2, never 0** | Yes, path-mounted |
| 10 | **Helix Core** | Helix | **8100** | — (`api.helix.internal`) | 2–20 | **No** |
| 11 | **Helix Gateway** | Helix | **8101** | `gw.helix.io/v2`, `/mcp` | warm, min 2 | **Yes**, own origin |
| 12 | **Helix Workers** | Helix | **8102** health only | — | **KEDA, scale-to-zero** | No |
| 13 | **Helix Sandbox** | Helix | **8103** health only | — | **scale-to-zero**, isolated | No |
| 14 | **Helix Copilot** | Helix | **8104** | `copilot.helix.io` | warm, min 1 | **Yes**, own origin |
| — | Postgres | data | 5432 / 6432 | — | managed HA | No |
| — | Redis | data | 6380 TLS | — | managed | No |
| — | Service Bus / Event Hubs | data | 5671 / 9093 | — | managed | No |
| — | Blob, Key Vault, Azure OpenAI, ClickHouse | data | 443 | — | managed | No |

Development ports so a full stack runs on one laptop: AgentCore SPA **3000** (verified `PORT = 3000`, proxying to `BACKEND_PORT` default 7860), shell **3001**, Helix SPA **3002**, `/ops` app **3003**.

**Rows 3 and 4 changed product column, not port column, and that distinction is the whole ruling.** The image name, the ingress, the Container App name, the port, the `MODEL_SERVICE_URL` / `MCP_SERVICE_URL` values in AgentCore's `SettingsService` and the `x-api-key` are all unchanged. AgentCore has no way to observe that either folder moved. The one genuine behaviour change is at the database, and it is a Key Vault **secret-value** change rather than a code change: each service resolves its DSN from a secret named by `<PREFIX>_KEY_VAULT_DATABASE_URL_SECRET_NAME`, so repointing a moved service at a platform application role is a value edit that reverts by putting the old value back. **That is the cleanest lever in the whole programme, and it is also the one that needs a decision** — see §4.10 and the open questions, because all five database-backed services write the AgentCore-owned `package` and `product_release` tables at startup and a moved service would lose that write **silently**.

*Also worth recording against this table:* the one-database ruling changes nothing in it. Ports are process sockets; databases are not processes. The Postgres row stays one row because it always was one server process — what changed is that it now serves one database instead of three.

### The one hole in this map, stated plainly

**UNRESOLVED (2 of 4) — the unified RAG service.** `services/graph_rag_service_client.py:35` resolves `rag_service_url` **or** `graph_rag_service_url`, and `services/pinecone_service_client.py:26` resolves `rag_service_url` **or** `pinecone_service_url`. Both *prefer* the unified URL, and `settings/base.py:444` labels the per-service one "legacy — use `rag_service_url` instead". So the intended production topology is **one** RAG service serving both `/v1/pinecone` and `/v1/graph`, and the two-service arrangement is the fallback. There is no `rag-service` directory, no Dockerfile, no EXPOSE and no `ports.yaml` row for it.

Either it is deployed from an artefact outside this repository — in which case `ports.yaml` is incomplete for the same reason 7860 is unverifiable — or it does not exist and the preferred code path is dead. **This must be resolved by reading the deployed Azure Container Apps configuration before `ports.yaml` is published, not after.** If it exists it takes 7861, from the AgentCore first-party band, because the services band is frozen (§4.5) and 8007+ is platform. If it does not, delete `rag_service_url` and the two client preferences so the code and the map agree. Either way the CI gate must be strengthened so it cannot pass on an incomplete map: **assert that every `*_service_url` setting declared in `settings/base.py` has a corresponding `ports.yaml` row.** That is the check that would have caught this.

## 4.5 Reserved ranges

| Band | Owner | In use | Free | Rule |
|---|---|---|---|---|
| **7860–7899** | AgentCore first-party | 7860 | 7861–7899 | **All new AgentCore processes go here**, not 8008+ |
| **8001–8006** | Microservices — **now spanning two folders** | all six | none | **CLOSED.** Frozen at six members so 8007 can never be squeezed. 8001 and 8002 are owned by `platform/services/`, 8003–8006 by `agentcore/src/services/`. **A service that moves folder keeps its number**; the band is defined by what a process *is*, not by which directory holds its source |
| **8007–8049** | Platform | 8007 | 8008–8049 | 8008 reserved for a standalone outbox dispatcher, 8009 for a migration/backfill job runner, 8010 for the `/ops` BFF |
| **8100–8149** | Helix | 8100–8104 | 8105–8149 | Every new unit gets the next free number and a `ports.yaml` entry in the same PR |
| **8150–8199** | Helix per-tenant / experimental | none | all | Short-lived; never in checked-in config |
| **3000–3099** | Front-end dev servers | 3000 | 3001–3099 | Never appears in a Dockerfile |
| **80, 443** | Edge only | both | — | No application container may bind 443 directly |

The awkwardness — 8007 sitting one above 8006 — is inherited from Doc 07 §2.2 and `infra_decisions.md` §6, which chose it because it was verified free. Keeping it rather than renumbering three published documents is the right trade; the freeze rule removes the only risk it carries.

## 4.6 The repository tree

**[V]** verified to exist today · **[NEW]** to be created · **[GAP]** verified missing and required.

```
aimldevteam/                                    # monorepo root
│
├── ports.yaml                                  # [NEW] THE port map, single source of truth
├── contract.lock.json                          # [NEW] frozen /platform/v1 OpenAPI, diffed in CI
├── docker-compose.dev.yml                      # [NEW] all 14 processes on one laptop
├── README.md
│
├── .github/                                    # [NEW at root — today at agentcore/.github [V]]
│   ├── workflows/
│   │   ├── ci-agentcore.yml · ci-platform.yml · ci-helix.yml · ci-frontend.yml
│   │   ├── port-map-lint.yml                   #   EXPOSE == CMD --port == ports.yaml
│   │   ├── contract-lock-diff.yml              #   identical in all three trees
│   │   ├── db-drift-gates.yml                  #   alembic check + single-head, x3 lineages
│   │   ├── boundary-lint.yml                   #   no agentcore.* import in helix.*/platform.*
│   │   ├── tenancy-gates.yml                   #   FORCE RLS, no rolbypassrls, 2-org leak fixture
│   │   ├── secret-scan.yml                     # [NEW] gitleaks — P-0
│   │   └── visual-regression.yml               #   Storybook + Playwright, both themes
│   ├── actions/install-playwright/action.yml   # [V]
│   └── dependabot.yml                          # [V]
│
├── agentcore/                                  # [V] existing tree, structure preserved exactly
│   └── src/                                    # [V]
│       ├── backend/
│       │   ├── pyproject.toml [V] · uv.lock [V]
│       │   ├── Dockerfile                      # [GAP] must pin 7860, 0.0.0.0, --factory
│       │   └── base/
│       │       ├── alembic.ini                 # [V]
│       │       └── agentcore/
│       │           ├── main.py                 # [V] create_app():255 · uvicorn 7860:519
│       │           ├── alembic/versions/       # [V] 188 revisions, 1 head, lock 112233
│       │           ├── api/ components/ services/ interface/   # [V]
│       │           └── platform_client/        # [NEW] thin adapter over the pcp-client wheel
│       ├── frontend/
│       │   ├── Dockerfile                      # [GAP] nginx, listen 80
│       │   ├── nginx.conf                      # [V] listen 80:14 · include extra-conf.d:23
│       │   ├── vite.config.mts                 # [V] BACKEND_PORT 7860, FRONTEND_PORT 3000
│       │   ├── tailwind.config.mjs             # [V] globs ./src/** — must gain shared/js paths
│       │   └── src/
│       │       ├── routes.tsx                  # [V] 57 path= declarations, 40 page dirs
│       │       ├── components/ui/              # [V] 39 components → extracted to @pwc/ui
│       │       └── customization/
│       │           ├── config-constants.ts     # [V] BASENAME "" · PORT 3000
│       │           ├── feature-flags.ts        # [V] 19 consts, ENABLE_AGENTCORE = false
│       │           └── components/custom-product-selector.tsx   # [V] empty stub, already mounted
│       ├── scripts/
│       │   └── keyvault_master.env             # [GAP] TRACKED SECRET — rotate, remove, rewrite
│       └── services/                           # [V] FOUR services after the move, self-contained
│           ├── pinecone-service/  { Dockerfile 8003 [V] · pyproject [V] · uv.lock [V] · app/ }
│           ├── graph-rag-service/ { Dockerfile 8004 [V] · pyproject [V] · uv.lock [V] · app/ }
│           ├── guardrails-service/{ Dockerfile 8005 [V] · pyproject [V] · uv.lock [V] · app/ }
│           └── region-gateway/    { Dockerfile 8006 [V] · pyproject [V] · uv.lock [GAP]
│                                    · regions.json [V] — CONTAINS A CHECKED-IN api_key · app/ }
│            ⇠ model-service (8001) and mcp-service (8002) MOVED to platform/services/
│
├── platform/                                   # [NEW] the Platform Control Plane — port 8007
│   ├── pyproject.toml · uv.lock                #   ⚠ sqlmodel FORBIDDEN as a dependency —
│   │                                           #     absent from pyproject, not merely unused
│   ├── Dockerfile                              #   EXPOSE 8007 · CMD uvicorn --port 8007
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py                              #   own MetaData() · alembic_version_platform
│   │   │                                       #   version_table_schema="public" (explicit)
│   │   │                                       #   include_object ALLOW-list: platform_ only
│   │   └── versions/                           #   advisory lock 770311 · lock_timeout 60s
│   │                                           #   last step: platform_reconcile_grants()
│   ├── services/                               # [NEW] ⇠ git mv from agentcore/src/services
│   │   ├── model-service/  { Dockerfile 8001 [V] · pyproject [V] · uv.lock [V] · app/ }
│   │   │                     #   PORT, IMAGE NAME, URL and x-api-key ALL UNCHANGED
│   │   │                     #   no `from agentcore` anywhere — verified by grep
│   │   └── mcp-service/    { Dockerfile 8002 [V] · pyproject [V] · uv.lock [V] · app/ }
│   │                         #   PORT UNCHANGED. app/mcp_clients/ is OUTBOUND ONLY —
│   │                         #   contains no server-side MCP code at all
│   ├── seed/                                   # [NEW] action_catalogue, roles, role_actions,
│   │                                           #        provider_catalogue, binding_templates,
│   │                                           #        platform_policy_floors — P-11
│   ├── contract.lock.json                      #   copy, CI-diffed against root
│   └── app/
│       ├── main.py
│       ├── api/    { identity, scopes, bindings, approvals, secrets,
│       │             entitlement, catalogue, ledger, events, oauth }
│       ├── models/ { orgs, org_units, persons, principals, role_bindings,
│       │             catalogue_entries, model_groups, model_endpoints,
│       │             secrets, entitlements, jobs, outbox }
│       ├── rls/                                #   platform_current_org(), policy helpers
│       ├── workers/                            #   escalation timer, rotation, campaigns,
│       │                                       #   upgrade fan-out, erasure, outbox dispatcher
│       └── platformctl/                        #   bootstrap ceremony CLI
│
├── helix/                                      # [NEW] five deployables + schema + SPA
│   ├── core/      { pyproject · uv.lock · Dockerfile EXPOSE 8100
│   │                app/main.py · app/modules/{iam_rbac, approvals, graph, lifecycle,
│   │                catalogue, atlas, pulse_planner, autopilot,
│   │                evals_observability, reconciliation} }
│   ├── gateway/   { Dockerfile EXPOSE 8101 · app/{v2, mcp, grants, masking, citations} }
│   ├── workers/   { Dockerfile EXPOSE 8102 · keda-scaledobject.yaml
│   │                app/{consumers, jobs, compile, pulse, derivation} }
│   ├── sandbox/   { Dockerfile EXPOSE 8103 · app/{runner, policy} }
│   ├── copilot/   { Dockerfile EXPOSE 8104 · app/ — consumes gateway/v2 as an outside guest }
│   ├── db/
│   │   ├── base.py                             # [NEW] helix_metadata = MetaData(...) on a
│   │   │                                       #   SQLAlchemy 2.0 DeclarativeBase.
│   │   │                                       #   ⚠ NEVER sqlmodel.SQLModel.metadata —
│   │   │                                       #   that global is what AgentCore's create_all
│   │   │                                       #   iterates, and create_all runs BEFORE Alembic
│   │   ├── alembic.ini
│   │   ├── alembic/env.py                      #   alembic_version_helix · lock 880412
│   │   │                                       #   version_table_schema="public" (explicit)
│   │   │                                       #   include_object ALLOW-list: helix_ only
│   │   │                                       #   last step: helix_reconcile_grants()
│   │   ├── alembic/versions/
│   │   └── sql_source/                         #   the eight original .sql files, reference only
│   │                                           #   ⚠ PREFIX REWRITE: every CREATE TABLE gains
│   │                                           #   helix_; CREATE SCHEMA helix and
│   │                                           #   SET search_path (00_conventions.sql:46-48)
│   │                                           #   DO NOT SURVIVE; app_*() functions and
│   │                                           #   *_t domains gain helix_ too
│   └── frontend/  { Dockerfile · nginx.conf · vite.config.mts (dev 3002)
│                    src/pages/{lakes, products, atlas, pulse, …} }
│
├── shared/                                     # [NEW] everything both products import
│   ├── python/
│   │   └── pcp-client/                         #   THE pinned wheel
│   │       └── src/pcp_client/
│   │           ├── cache/ { l0_lru.py, l1_redis.py, l2_direct_sql.py, l3_http.py }
│   │           │           #   L2 is a DIRECT READ of platform_ tables in the same
│   │           │           #   database — NOT a projection. It sits ABOVE l3_http.py,
│   │           │           #   not below it. See §6.6.2 H8
│   │           ├── auth/  { client_credentials.py, token_exchange.py, jwks.py }
│   │           └── models/                     #   generated from contract.lock.json
│   ├── js/
│   │   ├── design-tokens/                      #   @pwc/design-tokens — brand.css, light, dark
│   │   │                                       #   EXCLUDED: --datatype-* (14 pairs), --status-*,
│   │   │                                       #   --node-selected, 80 --jse-*, ag-theme-shadcn.css
│   │   ├── ui/                                 #   @pwc/ui — the 39 extracted components/ui/*
│   │   ├── platform-client/                    #   @pwc/platform-client — TS twin of pcp-client
│   │   ├── platform-screens/                   #   @pwc/platform-screens — /platform route subtree
│   │   └── shell/                              #   @pwc/shell — login, product picker, My Work
│   └── proxy/                                  #   nginx drop-ins, one folder per scenario
│       ├── s1-both/       { 10-platform.conf, 20-agentcore.conf, 30-helix.conf }
│       ├── s2-helix/      { 10-platform.conf, 30-helix.conf }
│       └── s3-agentcore/  { 10-platform.conf, 20-agentcore.conf }
│
└── infra/                                      # [NEW]
    ├── terraform/                              #   OpenTofu/Terraform — never Bicep
    │   ├── network/ container-apps/ frontdoor/ data/
    └── aca/                                    #   per-environment ingress + KEDA definitions
```

**Where things live, in plain words.** Helix's five units each have their own directory with their own `pyproject.toml`, `uv.lock` and `Dockerfile` — the identical shape AgentCore's six microservices already use, so there is no new build pattern to learn. `pcp-client` is a versioned wheel; both products pin a version and neither vendors a copy. The PwC design tokens live once and are imported by both SPAs and by `@pwc/ui`, so one file changes the brand in both products, with the exclusion list travelling with the package and CI-enforced. Every Dockerfile sits beside the `pyproject.toml` of the thing it builds; there are none at the monorepo root.

## 4.7 nginx routing, per scenario

AgentCore's shipped `nginx.conf` ends with `include /etc/nginx/extra-conf.d/*.conf;` **inside** the `server` block at line 23. Every route below is a **new file dropped into that folder** — the shipped config is never edited. nginx resolves prefix `location` blocks by **longest match, not declaration order**, so a drop-in `location /helix/api/` correctly beats the `location /` catch-all declared above it at line 16.

### S1 — both products

```nginx
# 10-platform.conf — control plane, mounted in every scenario
location /platform/v1/ {
    proxy_pass         http://platform:8007;
    proxy_http_version 1.1;
    proxy_set_header   Host $host;
    proxy_set_header   X-Forwarded-Proto $scheme;
    proxy_set_header   X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_read_timeout 60s;
}
location = /.well-known/jwks.json { proxy_pass http://platform:8007/.well-known/jwks.json; }

# 20-agentcore.conf — API + SSE. /platform/v1/ is a LONGER prefix than /api/,
# so no ordering hazard exists between the two files.
location /api/ {
    proxy_pass         http://agentcore:7860;
    proxy_http_version 1.1;
    proxy_set_header   Connection "";     # keep-alive for SSE
    proxy_buffering    off;               # build progress streams
    proxy_read_timeout 3600s;
}
location /health       { proxy_pass http://agentcore:7860/health; }
location /health_check { proxy_pass http://agentcore:7860/health_check; }

# 30-helix.conf — Helix Core API + Helix SPA bundle
location /helix/api/ {
    proxy_pass         http://helix-core:8100/;   # trailing slash strips /helix/api
    proxy_http_version 1.1;
    proxy_read_timeout 120s;
}
location /helix/ { alias /usr/share/nginx/html/helix/; try_files $uri $uri/ /helix/index.html; }
```

Everything unmatched — `/`, `/flows/…`, `/platform/users`, `/ops/…` — falls through to the shipped `location /` at line 16 and is served by the SPA router. That is why `/platform/users` (a screen) and `/platform/v1/orgs` (an API) coexist: the API prefix is one segment longer.

**Not proxied at all, deliberately:** 8001–8006, 8100 except via `/helix/api/`, 8102, 8103. **Not proxied because they are separate origins:** Gateway 8101 and Copilot 8104, which are Front Door origins rather than nginx locations.

### S2 — Helix alone

Ship `10-platform.conf` and `30-helix.conf`. Omit `20-agentcore.conf` entirely and mount the Helix SPA at the root:

```nginx
location /api/ { proxy_pass http://helix-core:8100/; proxy_http_version 1.1; }
location /     { root /usr/share/nginx/html; try_files $uri $uri/ /index.html; }
```

No container listening on 7860 or 8001–8006 exists in this deployment. `boundary-lint.yml` additionally builds the Helix SPA with the AgentCore packages absent from the workspace, so "AgentCore" and "MiCore" cannot appear in the bundle.

### S3 — AgentCore alone

Ship `10-platform.conf` and `20-agentcore.conf`. No `/helix/` location, no Helix container. Per Doc 07 §8 as revised, the shape is **one container image, two processes** — AgentCore uvicorn on 7860 and a control-plane uvicorn on 8007 — against **one** database on one server, reached by **two different logins** with one connection string each. *“Two databases on one server” is superseded by the client's one-database ruling; the process separation is unchanged, and the login separation plus the four conditions now carry the isolation the second database used to carry.* The `/platform/*` admin screens still render, because they are a route subtree spliced into the AgentCore SPA rather than a separate app.

## 4.8 Network segmentation

The deck specifies one VNet `10.20.0.0/16` with four subnets. It predates both AgentCore's inclusion and the control plane, so three are missing:

| Subnet | CIDR | Occupants | Source |
|---|---|---|---|
| API | `10.20.1.0/24` | Helix Core 8100 | deck |
| Gateway | `10.20.2.0/24` | Gateway 8101, Copilot 8104 | deck |
| Workers | `10.20.3.0/24` | Workers 8102 | deck |
| Sandbox | `10.20.4.0/24` | Sandbox 8103 | deck |
| **AgentCore** | **`10.20.5.0/24`** | monolith 7860, four services (8003–8006), nginx 80 | **added** |
| **Platform** | **`10.20.6.0/24`** | Control Plane 8007 · *and see the subnet note below for 8001 / 8002* | **added** |
| **Private endpoints** | **`10.20.10.0/24`** | Postgres, Key Vault, Blob, Azure OpenAI, Redis, Service Bus | **added** |

**The control plane gets its own subnet and this is not decoration.** It is the sole issuer of RS256 tokens and the sole holder of per-org KEK references. Placing it in the AgentCore subnet would put any compromised AgentCore microservice on the same segment as the token issuer. Its NSG accepts inbound **only** from the AgentCore subnet, the Helix API subnet and the shell's nginx — never from Gateway, never from Workers, never from Sandbox, never from the internet.

| From → To | Allowed | Reason |
|---|---|---|
| Front Door → nginx :80, Gateway :8101, Copilot :8104 | yes | the only three public origins |
| nginx → AgentCore :7860, Platform :8007, Core :8100 | yes | the three path-mounted backends |
| AgentCore :7860 → services :8001–8006 | yes | existing `*_SERVICE_URL` calls — **unchanged by the folder move** |
| **Core :8100 · Workers :8102 · Copilot :8104 → model-service :8001** | **yes — new** | Helix needs LLM inference, embeddings and judges. This flow does not exist today and must be opened explicitly |
| **Copilot :8104 → guardrails-service :8005** | **yes — new, from P2 only** | Tier 2 NeMo on the conversational surface. **Never** from Gateway :8101 — Doc 17 §C.2 forbids rails on the Gateway hot path |
| AgentCore :7860 → Platform :8007 · Core :8100 → Platform :8007 | yes | `pcp-client` L3 |
| Gateway :8101 → Core :8100 · Workers :8102 → Core, Sandbox | yes | answer and job paths |
| **Sandbox :8103 → anything internal** | **no** | untrusted code; egress 443 out only, FQDN allowlist |
| **Gateway / Workers / Sandbox → Platform :8007** | **no** | they hold no platform credential; they call Core |
| Any → Postgres, Key Vault, Blob | private endpoints only | no public data plane |

Container Apps VNet integration requires a `/27` minimum, so every `/24` is comfortable. Private endpoints trigger the ACA Dedicated Plan Management fee even when every app runs on Consumption; VNet integration alone does not. **That is a cost consequence of this design and should be priced, not discovered.**

**The subnet question the folder move raises, stated rather than assumed.** A `git mv` relocates source, not a network interface. Model-service and mcp-service can perfectly well keep running in the AgentCore subnet from a `platform/` folder, and on the ruling that *a folder move is a repository change, never a deployment change*, that is the correct default: **leave 8001 and 8002 in `10.20.5.0/24` at the moment of the move, so the move genuinely changes nothing observable.** Relocating them to the Platform subnet is a separate, later decision with a real consequence, because the Platform NSG is deliberately narrow — it accepts inbound only from the AgentCore subnet, the Helix API subnet and the shell's nginx, and explicitly **not** from Gateway, Workers or Sandbox. Helix Workers and Copilot both need model-service, so moving 8001 into the Platform subnet would require punching two holes in exactly the NSG whose narrowness is a security ruling. **Recommendation: keep both services in the AgentCore subnet and open the three new flows in the table above; revisit only if a compelling reason appears.** Either way it is a decision to take, not a consequence of the folder name.

**The one-database ruling touches this section in exactly one place**, and it is the private-endpoint row rather than a subnet: Postgres is now one database instead of three behind the same private endpoint, so nothing in the address plan changes. What does change is that a single connection-limit exhaustion, a single disk-full and a single bad migration now reach all three products through that one endpoint.

## 4.9 The gate that stops this drifting

```yaml
# ports.yaml — single source of truth. CI fails if any Dockerfile disagrees.
bands:
  agentcore:          { range: [7860, 7899] }
  services:           { range: [8001, 8006],
                        note: "CLOSED — frozen at six members. Spans TWO folders:
                               8001-8002 platform/services, 8003-8006 agentcore/src/services.
                               A service that moves folder KEEPS its number." }
  platform:           { range: [8007, 8049] }
  helix:              { range: [8100, 8149] }
  frontend_dev:       { range: [3000, 3099], note: "never appears in a Dockerfile" }

processes:
  - { name: agentcore-backend,  port: 7860, dockerfile: agentcore/src/backend/Dockerfile,
      public: "/api/, /health*", scaling: "2-10 http", source: verified-from-deployment }
  # MOVED to platform/ — port, image name, URL and x-api-key all unchanged.
  - { name: model-service,      port: 8001, dockerfile: platform/services/model-service/Dockerfile,           public: null, owner: platform }
  - { name: mcp-service,        port: 8002, dockerfile: platform/services/mcp-service/Dockerfile,             public: null, owner: platform }
  - { name: pinecone-service,   port: 8003, dockerfile: agentcore/src/services/pinecone-service/Dockerfile,   public: null }
  - { name: graph-rag-service,  port: 8004, dockerfile: agentcore/src/services/graph-rag-service/Dockerfile,  public: null }
  - { name: guardrails-service, port: 8005, dockerfile: agentcore/src/services/guardrails-service/Dockerfile, public: null }
  - { name: region-gateway,     port: 8006, dockerfile: agentcore/src/services/region-gateway/Dockerfile,     public: null }
  - { name: platform-cp,        port: 8007, dockerfile: platform/Dockerfile,
      public: "/platform/v1/, /.well-known/jwks.json", min_replicas: 2 }
  - { name: helix-core,    port: 8100, dockerfile: helix/core/Dockerfile,    public: "/helix/api/" }
  - { name: helix-gateway, port: 8101, dockerfile: helix/gateway/Dockerfile, public: "gw.helix.io", origin: frontdoor }
  - { name: helix-workers, port: 8102, dockerfile: helix/workers/Dockerfile, public: null, health_only: true, scale_to_zero: true }
  - { name: helix-sandbox, port: 8103, dockerfile: helix/sandbox/Dockerfile, public: null, health_only: true, scale_to_zero: true, egress_only: true }
  - { name: helix-copilot, port: 8104, dockerfile: helix/copilot/Dockerfile, public: "copilot.helix.io", origin: frontdoor }
```

`port-map-lint.yml` parses every Dockerfile, extracts `EXPOSE` and the `--port` argument of `CMD`, **and the `port: int` default in each service's `app/config.py`**, and asserts all four values agree with `ports.yaml`; that no two rows share a port; that no port falls outside its declared band; **and that every `*_service_url` setting in `settings/base.py` has a row** (§4.4). This is the cheapest possible gate, it **passes on today's code** — every drift found in this analysis was in prose, never in the code — and it would have caught the two wrong docstrings had they been config rather than comment.

**Two more gates belong here, and both are cheap.** An **import-boundary gate**: no file under `platform/` may import `agentcore.*` or `helix.*`. It passes today, verified by grep across all six service trees, and it is what keeps the folder move honest rather than becoming a slow entanglement. And a **schema-contract gate**: instantiate every SQLModel class that maps to each shared physical table and diff its columns and defaults against `information_schema.columns`. **That one fails today** — on three classes against `model_registry` and two against `mcp_registry` — and that is precisely the point: it is a test that finds a real, present, undetected defect on its first run.

**And one release blocker that is not a gate.** From a container on the AgentCore network, `POST http://model-service:8001/v1/chat/completions` with the existing `x-api-key`, then execute one published AgentCore agent end to end. Because `registry_model.py` imports no provider SDKs and offers no fallback, that single call is the difference between "the platform works" and "no agent in production can call an LLM". Run it on every release that touches model-service, and treat a failure as a stop rather than a warning.

## 4.10 What a business stakeholder should take away

**First**, 443 is the door on the street and 8100-something is the door number inside the building — every Helix unit has its own inside number and they all reach the street through the same one door. **Second**, no new port pattern is being invented: the six existing services already do exactly this, and Helix's five units plus the control plane continue the same shape. **Third**, the numbers are written down once and a build check compares every container against them, so the situation where a document says 8003 and the container actually listens on 8005 — true today in two places in AgentCore's own settings file — cannot recur.

**Fourth, and this is the one a stakeholder is most likely to mishear: two services change owner without changing anything a user or an operator can see.** Model-service and mcp-service move from the AgentCore folder to the platform folder because both products need what they do and because the model catalogue they serve is becoming a shared, platform-owned thing. They keep their port numbers, their image names, their internal URLs and their API keys. Nothing is redeployed differently, nothing is renumbered, no downtime is involved, and AgentCore has no way to notice. **The honest framing for a stakeholder is that this is a change of address, not a change of building** — and the reason to do it now rather than later is that the build pipelines have not been written yet, so today it costs one command and in six months it costs a coordinated cutover.

**Fifth, and it belongs in the same conversation because it is the other half of the same simplification: there is now one database, not three.** The three products' tables live in one PostgreSQL database, separated by a name prefix rather than by a database boundary. That is fewer moving parts, one connection host, one extension install and one backup. It also means that a serious database problem is now everybody's problem at once, and that restoring one product to yesterday means restoring all three. That trade was made deliberately and with the costs written down, not discovered afterwards.

---

# 5 · The work-product boundary — does Aman's project appear in Helix?

> **DIRECT ANSWER. No, and you are right to expect that. Aman's project and his three agents live in AgentCore's own tables `project` and `agent`. They are never written to any `helix_` table, never projected, never mirrored, never in any future phase.** *(Revised wording only: this used to say "never written to the `helix` database". Under the one-database ruling the guarantee is unchanged in substance — nothing writes those rows into Helix's namespace — but it is now maintained by the writer and by a `GRANT` rather than by a database boundary. See §5.2.)* **Aditya opening Helix sees the workspace `pwc-hcl` and his people — because the control plane genuinely shares those — and then an empty Lakes list and an empty Context Products list. Nothing is being hidden by a permission check; the rows simply do not exist there, which is a stronger guarantee than an access rule. The control plane shares five things and only five: identity, tenancy, roles, approvals and catalogues. Work products are never shared. An agent is AgentCore's work product; a Lake and a Context Product are Helix's. There is exactly one designed seam, and it runs one way: if Aman's agent consumes a published Helix Context Product, Helix records a *consumer* — a governed access record naming the agent by an opaque string. The agent still does not appear. A registration of it does.**

## 5.1 The principle in plain words

Think of the platform as **one office building with two floors**.

The **landlord** is the Platform Control Plane. The landlord runs the lobby, issues the security passes, maintains the floor plan, keeps the staff directory, holds the list of approved contractors and suppliers, and keeps the incident log. Everyone on every floor uses the landlord's pass and the landlord's supplier list.

**AgentCore is the workshop on floor three.** People there build machines. **Helix is the reference library on floor five.** People there curate and certify knowledge.

Your pass opens both doors, because the landlord issued it once. The floor plan says "pwc-hcl" is a suite and both floors see that suite on the plan. The approved-supplier list — Claude Opus 4.7, the `github` MCP server, the Oracle finance connection — is the landlord's list, so onboarding a supplier once makes them usable on both floors.

But **the machine Aman built on floor three does not teleport to floor five.** It is not hidden from floor five. It is not on floor five. If the library wants that machine to use a reference work, the librarian issues the machine a **reader's ticket** and logs every borrowing. The ticket is a library record. The machine is still on floor three.

The landlord shares *who you are, where you sit, what you may do, who signs off, and which suppliers are approved.* The landlord shares **nothing you make.**

## 5.2 The three tiers — the vocabulary to use in every future conversation

| Tier | Definition | Physical reality | Example |
|---|---|---|---|
| **Shared** | One authoritative row in the `platform_` namespace. Both products read it — directly by SQL where they can, through the control-plane API where they cannot. **Exactly one writer** | Lives once | A person. A workspace. An approval decision. A role binding |
| **Mirrored** → **Unified** | *Superseded.* The old definition read: *"each product keeps a physical serving row whose primary key IS the control-plane id, maintained by an outbox consumer."* **After the catalogue unification there is one physical row, not one per product** (§6.6.1 rows 52–54). The tier does not disappear — it collapses into **Shared** | **Lives once**, not twice | Claude Opus 4.7. The Oracle connection. An MCP server |
| **Local** | Exists in exactly one product's **table namespace**. No control-plane row, no projection, no event, no id in common | Lives once, in one place | An AgentCore **project**. An AgentCore **agent**. A Helix **Lake**. A Helix **Context Product**. A **concept**. An **edge** |

**Work products are always Local**, and the reason is not squeamishness: a work product is the thing the product exists to make, and sharing it would force every schema change in one product through the other product's release train.

> **What the one-database ruling does and does not change about this section.** The three-tier vocabulary survives, and so does the boundary it describes: **an AgentCore agent is never written to a `helix_` table, in any phase, ever.** What changes is the *mechanism* behind the guarantee. It used to be that a connection to `agentcore` simply could not name a `helix` table — a property of the server. It is now that nothing writes such a row, plus a `GRANT` that would refuse it if something tried. **That is still absence rather than a permission check, which is the strong form of the guarantee** — but it is absence maintained by discipline and privilege rather than by physics, and it should be described honestly as such. The **Mirrored** tier is the one real casualty, and it collapses in the direction of *more* shared truth rather than less. Two consequences for the tests in §5.8: **T1's "schema scan of `helix`" becomes a scan of tables matching `helix\_%` in `public`**, and it must additionally assert that the `agentcore_app` role holds no grant on any of them.

## 5.3 The AgentCore side, verified

**`project` is the renamed Langflow folder.** The provenance is visible and worth showing the client because it explains the vocabulary: the migration is literally `alembic/versions/0002_create_folder_table.py` and its `upgrade()` calls `op.create_table("project", …)` — the filename kept the old noun, the DDL already carries the new one. `services/database/models/folder/model.py` contains no model at all; it re-exports from `project/model.py` with backward-compatible aliases.

Verified columns: `id, name, description, auth_settings, org_id → organization.id, dept_id → department.id, owner_user_id, status, created_by, created_at, updated_by, updated_at, deleted_at, deleted_by, user_id → user.id`, with `UniqueConstraint("user_id","name")` and a composite `ForeignKeyConstraint(["org_id","dept_id"] → ["department.org_id","department.id"])`. **Note that composite FK** — a project is anchored to a department *inside the agentcore database*, which is exactly the referential-integrity argument that produced the mirrored tier.

**`agent` is the renamed Langflow flow** (`0003_create_agent_table.py`). Verified: `id, name, description, data (JSON), user_id, tags, locked, org_id, dept_id, project_id → project.id, deleted_at, fs_path, access_type (PRIVATE|PUBLIC), lifecycle_status (DRAFT|PENDING_APPROVAL|PUBLISHED|DEPRECATED|ARCHIVED), cloned_from_deployment_id, updated_at`. `Agent.folder_id` is a SQLAlchemy `synonym("project_id")`, not a column. The `data` column always contains `nodes` and `edges` lists: it is the serialised canvas. **An agent is an executable graph. It acts.**

**The gravitational field.** Thirteen tables carry an enforced foreign key onto `agent.id`: `agent_api_key`, `agent_bundle`, `agent_deployment_prod`, `agent_deployment_uat`, `agent_edit_lock`, `agent_publish_recipient`, `agent_registry`, `approval_request`, `control_panel_uat`, `guardrail_execution_log`, `publish_record`, `teams_app`, `trigger_config`. Exactly one table carries an FK onto `project.id`: `agent` itself.

**That number is the practical argument.** "Showing the agent in Helix" is not one row — it is a thirteen-table dependency cluster in a different database with its own approval records, deployment environments, API keys and Teams bindings. There is no honest way to project it. There is a perfectly honest way to project the *fact that it consumes something*, which is one row.

**Under the target architecture these tables stay in `agentcore`, `public`, lineage `alembic_version`, lock `112233`. Phase 3 adds nothing to them; Phase 6 removes nothing.** They are not touched by this programme at all — a positive finding worth telling the client directly, because it means the highest-risk part of AgentCore is outside the migration blast radius entirely.

## 5.4 The Helix side, verified against v2.0

| Table | Columns | What it is |
|---|---|---|
| `lakes` | `id, org_id, workspace_id, key, name, data_class` | The project-level container holding sources and curated concepts. **It has no environments**; the products built inside it are what compile and version |
| `context_products` | `id, org_id, workspace_id, lake_id, key, concept_selector, source_bindings, current_prod_version, lifecycle, deprecation, rollbacks` | A product built inside a Lake; rollback is a single-column re-point |
| `instance_versions` | `id, org_id, lake_id, product_id, stage (dev\|test\|prod), version, lake_tree_ref, manifest, source_bindings, sidecar, index_set` | The compiled artefact. Dev is the unversioned working compile; test and prod are frozen |
| `product_versions` | `id, org_id, product_id, instance_version_id, version, stage, grants` | The versioned pointer a grant pins to |
| `concepts` | `id, org_id, lake_id, type, body, sensitivity, certification, effective_from/to, recorded_from/to` | Bitemporal graph nodes |
| `edges` | `id, org_id, lake_id, from_concept_id, to_concept_id, edge_type, family, effective_from/to` | Typed, directional, dated relationships |

**Every one carries `lake_id` or is a Lake. Not one carries anything that could reference an AgentCore object. There is no `agent_id`, no `project_id`, no `flow_id` anywhere in the 48-table model.** That is checkable and §5.8 checks it.

### The parallel to show the client

| | AgentCore | Helix |
|---|---|---|
| Container | `project` | `lakes` |
| Anchored to | `dept_id → department.id` | `workspace_id` |
| The anchor is | a **department** | a **workspace** |
| And a department **is** a workspace | ✔ one `platform_workspaces` row, projected into both databases with the same id | ✔ |
| Contents | `agent` rows | `context_products` rows |
| Contents are | executable graphs that **act** | frozen semantic artefacts that are **read** |
| Environments live on | the agent's deployment | the product's compiled version, **never on the Lake** |

Read across and the symmetry is exact at the top and breaks completely at the bottom. **The workspace is shared. Everything inside it is not.** A project and a Lake are siblings under one parent, not two views of one thing.

One further structural difference: Helix's legal scope levels are **org · domain · workspace · lake · product** — five. AgentCore's are **org · department** — two, and its `PermissionChecker` takes no scope argument at all. Helix has two governable levels below the workspace that AgentCore has no concept of, which is a second independent reason the containers cannot be unified: a role binding at `lake` scope has nothing to bind to on the AgentCore side.

**Ruling on the shared scope tree.** The control plane owns the `ltree`. Rows at depth ≤ 3 (`org` → `domain` → `workspace`) are written by its own tenancy API. Rows at depth 4–5 (`lake`, `product`) are written by Helix through `POST /platform/v1/orgs/{org}/scopes` with `owner_product='helix'`, so the platform-wide access-recertification report stays complete. And the boundary becomes a constraint rather than a convention:

```sql
ALTER TABLE platform_scopes ADD COLUMN owner_product text NOT NULL DEFAULT 'platform'
  CHECK (owner_product IN ('platform','agentcore','helix'));

ALTER TABLE platform_role_bindings ADD CONSTRAINT ck_deep_scope_is_helix_only
  CHECK (nlevel(scope_path) <= 3 OR role_product = 'helix');
```

No AgentCore role can ever be bound below workspace. Enforced by Postgres, not by review.

## 5.5 The full side-by-side object map

### Identity, tenancy and governance — Shared

| Object | AgentCore | Helix | Tier |
|---|---|---|---|
| Organisation | `public.organization` | `organizations` | **Shared** (`platform_orgs`), id preserved both sides |
| Department / Workspace | `public.department` | `org_units` (kind=`workspace`) | **Shared**, id preserved |
| Domain (mid-tier) | *none* | `org_units` (kind=`domain`) | **Shared**, invisible to AgentCore |
| Person | `public."user"` | `principals` (type=`human`) | **Shared**; `org_identities.id == public."user".id` |
| Role assignment | `user.role` varchar + two membership tables | `role_bindings` (bitemporal, ltree-scoped) | **Shared**; `user.role` becomes a derived read-only mirror |
| Session / token | `access_token_ag` cookie, HS256 today | — | **Shared**; control plane sole issuer, RS256, JWKS |
| Approval decision | `approval_request`, `model_approval_request`, `mcp_approval_request` | `approval_requests` | **Shared** |
| Secret | Fernet + Key Vault | `secrets` | **Shared**, per-org KEK |
| Entitlement | *none today* | *none today* | **Shared**, net-new (§1) |
| Audit spine | `model_audit_log`, `mcp_audit_log` | `ledger_entries` | **Shared spine**; Helix's answer-class ledger stays Helix-only |

### Catalogues — Mirrored

| Object | AgentCore serving row | Helix serving row |
|---|---|---|
| Model | `public.model_registry` | `model_registry` |
| MCP server | `public.mcp_registry` | `mcp_servers` |
| Data-source connection | `public.connector_catalogue` | `connections` |
| Guardrail | `public.guardrail_catalogue` + `guardrail_version` | `policies` (kind=`shield`) — divergent enforcement |
| Connector driver/manifest | *does not exist* | `connector_definitions` |

### Work products — strictly Local, both directions

| Object | Lives in | Appears in the other product? |
|---|---|---|
| **`project`** | `agentcore` | **No** |
| **`agent`** | `agentcore` | **No** — only as a `consumers` row, §5.6 |
| `agent_deployment_uat` / `_prod`, `agent_api_key` | `agentcore` | No |
| `publish_record`, `product_release`, `release_detail` | `agentcore` | No |
| `knowledge_base` | `agentcore` | **No** — §5.6.4, this is the trap |
| `dataset`, `dataset_run`, `evaluator` | `agentcore` | No |
| `conversation`, `transactions`, `orch_transaction` | `agentcore` | No |
| `vertex_builds`, `agent_edit_lock` | `agentcore` | No |
| Langfuse traces (content-classed) | separate DB | No — permanently two stores |
| **`lakes`**, **`context_products`** | `helix` | **No** |
| `instance_versions`, `product_versions`, `promotions`, `changelogs` | `helix` | No |
| `concepts`, `edges`, `concept_embeddings`, `type_registry` | `helix` | No |
| `governed_logic`, `reconciliation`, `stewardship`, `saved_views` | `helix` | No |
| `capture_state`, `change_events`, `documents`, `discovered_objects` | `helix` | No |
| `autopilot`, `gateway_requests` | `helix` | No |
| **`consumers`** | `helix` | **This is the seam** |

## 5.5.1 Vocabulary mapping is NOT data mapping

The client will hear these word-pairs and it matters that they are labelled correctly. A vocabulary mapping tells you what to call something on a screen. A data mapping tells you that two rows are one row. **Only the first two lines are data mappings.**

| AgentCore word | Helix word | Data mapping? |
|---|---|---|
| department | workspace | **Yes** — one `platform_workspaces` row, id preserved |
| developer | creator | **Yes at the person level** (one `platform_org_identities` row); **no at the role level** — two distinct `platform_roles` rows keyed `UNIQUE (app, key)`, because an AgentCore `developer` must not silently acquire Helix authoring authority |
| department_admin | workspace_admin | Person yes, role no — same rule |
| **project** | **lake** | **NO.** Sibling containers under one workspace. Zero shared rows |
| **agent** | **context product** | **NO.** One acts, one is read. Never unify these nouns |
| knowledge base | lake | **NO.** §5.6.4 |
| approval | approval | **Yes for the decision record**; AgentCore's approval is also a *promotion executor* (Pinecone namespace migration, Neo4j migration) and that part stays local |
| release | promotion | **NO.** Two orders of magnitude apart |
| environment (UAT/PROD) | stage (dev/test/prod) | **NO.** AgentCore mutates a row to promote; Helix *freezes* the candidate with its eval certificate |
| status | lifecycle_state | **NO.** AgentCore's `status` means *health* (`mcp_registry.status` defaults to `'disconnected'`); Helix's means *lifecycle* |
| playground | Context Playground | **NO.** One acts as you; one acts as a chosen consumer through that grant's masking |

## 5.6 The one seam — the consumer record

### 5.6.1 The enumeration

| Candidate | Ruling |
|---|---|
| AgentCore agent consumes a Helix Context Product | **Yes — as a `consumers` row** |
| Helix Context Product used inside an AgentCore agent | **Yes — as an MCP catalogue entry**, §5.6.5 |
| AgentCore agent published into the Helix Marketplace | **No.** `catalogue.kind` admits `pack` and `listing` — Context Packs, not agents |
| AgentCore `knowledge_base` becomes a Helix Lake | **No.** §5.6.4 |
| AgentCore `dataset`/`evaluator` appears in Helix `eval_suites` | **No.** AgentCore grades an agent's *behaviour*; Helix grades a *context product version* and mints the certificate that gates promotion |
| Helix `autopilot` thread appears in AgentCore | **No** |
| Helix concept/edge appears on the canvas | **No.** Only a governed *answer* crosses, at runtime, through the Gateway |

The schema pack's own comment on the table is decisive: *"Deliberately NOT an agent marketplace — the platform catalogues CONSUMPTION; it never builds or hosts agents."*

### 5.6.2 What identifies the agent — a string, and only a string

Postgres cannot express a cross-database foreign key and faking one with a trigger is fourteen new bugs. The chain: on first deployment AgentCore emits `workload.deployed`; the control plane creates a **workload identity** and issues it a service-account principal; `consumers.service_account_id` points at that principal; `consumers.external_ref` carries an opaque, product-namespaced token that **Helix never parses** — it is displayed verbatim and used only for equality and for building a deep link.

**The identifier is `agentcore:{org_id}:{agent_id}` and nothing more.** The original design specified `agentcore:{deployment}:{org_id}:{agent_id}:{environment}:{version}` under `UNIQUE (org_id, external_ref)`, and the review correctly found that this **contradicts the ruling it was meant to implement**: environment and version inside the uniqueness key means redeploying as v4 produces a different ref, which produces a new consumer row, which produces a new grant and a new approval on every redeploy — precisely the regression class this programme forbids. The chain reinforced it, because `UNIQUE (org_id, service_account_id)` would force a per-version service account too.

**Ruling: one consumer per agent, identity stable across every redeploy, environment and version.** Environment and version live where the justification already says the version audit lives: the `installs` JSONB (`[{environment, version, first_seen, last_seen}]`) and every `gateway_requests` row. Version pinning for a regulated workspace is a `policies` rule keyed on the reported version, never a re-graining of the identity. **Test: deploy v3, deploy v4, assert exactly one `consumers` row, one grant, two `installs` entries.**

### 5.6.3 What Helix stores

```sql
CREATE TABLE consumers (
  id                  uuid NOT NULL DEFAULT gen_random_uuid(),
  org_id              uuid NOT NULL DEFAULT app_current_org(),
  service_account_id  uuid NOT NULL,
  name                text NOT NULL,
  kind                text NOT NULL CHECK (kind IN
                        ('agent','copilot','bi','pipeline','sdk','ide','widget','playground')),
  framework           text,                     -- 'agentcore' | 'langgraph' | 'crewai' | …
  external_ref        text,                     -- OPAQUE. Never parsed. Never a foreign key.
  owning_workspace_id uuid,                     -- the CONSUMING workspace (pwc-hcl)
  contact_user_id     uuid,                     -- the human answerable for it (Aman)
  status              text NOT NULL DEFAULT 'active'
                        CHECK (status IN ('active','suspended','revoked','orphaned')),
  last_seen_at        timestamptz,
  orphaned_at         timestamptz,
  usage_counters      jsonb NOT NULL DEFAULT '{}'::jsonb,
  webhooks            jsonb NOT NULL DEFAULT '[]'::jsonb,
  installs            jsonb NOT NULL DEFAULT '[]'::jsonb,
  registered_at       timestamptz NOT NULL DEFAULT now(),
  data_class          data_class_t NOT NULL DEFAULT 'operational_metadata',
  created_at          timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (id), UNIQUE (org_id, id),
  UNIQUE (org_id, service_account_id), UNIQUE (org_id, name), UNIQUE (org_id, external_ref),
  FOREIGN KEY (org_id, service_account_id) REFERENCES principals (org_id, id),
  FOREIGN KEY (org_id, owning_workspace_id) REFERENCES org_units (org_id, id),
  CONSTRAINT ck_agent_consumer_is_external
    CHECK (kind <> 'agent' OR (external_ref IS NOT NULL AND framework IS NOT NULL))
);
```

Note what is **not** there: no `agent_id`, no `project_id`, no canvas, no description copied from AgentCore, no model binding, no prompt. Eleven governance facts and nothing else.

Two column-loss warnings for the consolidation. v2.0's Appendix A compresses `consumers` to `id, org_id, service_account_id, name, usage_counters, webhooks, installs`, dropping `kind`, `framework`, `owning_workspace_id`, `contact_user_id` and `status` — **without `kind` the entire answer to this question is unrepresentable.** And `consumption_grants` must keep `stage`, `subject_type`/`subject_id`, `approval_request_id`, `state` and **`grant_parameter_hash`**, which includes the candidate digest and is what makes a new Dev→Test promotion suspend every active Test grant automatically. v2.0's own rule — *"where this reference and the schema differ, the schema governs"* — settles both.

One correction: the FK above targets `principals`, which is correct only **after** the v2.0 `principals` merge lands. The shipped pack references `service_accounts (org_id, id)`. Gate the DDL on the merge or write the pack's target.

### 5.6.4 The trap — `knowledge_base` is not a Lake

Verified `public.knowledge_base`: `id, name, description, org_id, dept_id, created_by, updated_by`. It is a vector namespace for retrieval **inside** an agent.

A Helix Lake is a governed project container holding bitemporal `concepts` and typed `edges`, a `type_registry`, `governed_logic` SQL templates, `reconciliation` evidence, a `concept_embeddings` partition, and a git-backed versioned tree with signed tags. **Zero structural overlap.** Anyone proposing to "sync knowledge bases into Lakes" is proposing to copy chunks into a semantic graph, which is precisely the thing the product exists to replace.

**Ruling:** if a customer wants the same underlying source in both products they onboard the **connection** once — the mirrored tier — and each product reads it independently. One onboarding act, two independent consumers, no work-product sharing.

### 5.6.5 The reverse direction

A Prod Context Product reaches AgentCore in exactly one way: as a **shared catalogue MCP entry**. `platform_catalogue_entries.resource_type` gains `'context_product_route'`; `attrs` carries `{helix_product_key, pinned_version, gateway_url}`; the AgentCore serving row is a normal `public.mcp_registry` row with `mode='sse'` and `url='https://gw.helix.io/mcp/products/{key}'`. The canvas shows it in the MCP node's server list exactly like `github`. AgentCore never learns what a Lake is.

**One hard precondition.** `mcp_registry.server_name` is **globally unique** today (`unique=True` on the model, and the index is created unique in `v6w7x8y9z0a1_create_mcp_registry_table.py`), and `components/mcp/mcp_node.py` resolves a server by **name** through a first-match linear scan with no org parameter. **Per-org uniqueness must land before any Helix route is registered**, or org B's `helix.hr_core.attrition_answers` becomes bindable from org A's canvas.

**Binding the tool is not being granted the data.** The MCP registry entry is a *route*. The Gateway authorises the agent's own workload token, obtained by RFC 8693 token exchange, not a shared org key. An agent that binds the node without a grant receives `403 {reason_code: "no_grant"}`, and AgentCore must surface that as an actionable *Request access* affordance rather than a red error toast. `mcp_registry` gains `credential_mode = 'workload_identity'` so no static secret is ever provisioned for a Helix route.

### 5.6.6 Registration always starts from the consuming side

**Helix never lists AgentCore agents, and the control plane exposes no endpoint that would let it.** This is deliberate: a Helix "pick an AgentCore agent" dropdown would require a directory endpoint returning AgentCore work products to Helix, which is exactly the boundary we are defending. Initiating from AgentCore removes the endpoint entirely.

| Step | Actor | Where | Writes |
|---|---|---|---|
| 1 | Aman | AgentCore → agent → **Context** tab → *Request access* | — |
| 2 | AgentCore backend | `POST /platform/v1/orgs/{org}/approval-requests`, `action_key='helix.grant.consume'` | `platform`: `platform_approval_requests`, ledger, outbox `approval.requested` |
| 3 | The **producing** workspace's admin (not Aman — maker ≠ checker) | Approvals inbox, either SPA | `platform`: `platform_approval_decisions`, ledger, outbox `approval.resolved` |
| 4 | Control plane | on approval | `platform`: `platform_workload_identities`, service-account principal, outbox `consumer.registered` + `grant.issued` |
| 5 | Helix outbox consumer | idempotent on `(entity, seq)` | `helix`: `consumers` ×1, `consumption_grants` ×1, `ledger_entries` ×1 |
| 6 | AgentCore outbox consumer | idempotent | `agentcore`: `public.mcp_registry` (the route, if absent), `public.agent_context_binding` ×1 |

Helix's Consumers page stays a **create** surface for the seven non-agent kinds and a **read-and-revoke** surface for `kind='agent'`.

### 5.6.7 Retirement — the gap the review found, and it is the worst one

`workload.retired` appears in the CI event allowlist. **Nothing emits it.** The design specified exactly one new outbound call on the agent path — `workload.deployed` on publish. Verified, the delete surface exists and was untouched: `api/agent.py:745 @router.delete("/{agent_id}")` and `api/agent.py:859 @router.delete("/")` (bulk), plus the soft-delete path via `deleted_at`.

So Aman deletes his agent. AgentCore removes or tombstones the row. The control plane is not told. The workload identity stays valid, the service-account principal stays active, `consumers.status` stays `'active'`, `consumption_grants.state` stays live. **If the deployment container is still running — and deleting a canvas row does not stop a deployed container — the agent keeps calling `gw.helix.io/mcp` with a valid workload token and keeps receiving governed HR context.** Helix's Consumers page shows it as healthy. The only stop is a manual Revoke button operated by an administrator who received no signal that anything changed.

This is silent, it is on the security-relevant direction of the seam, and it falsifies the exact question — "who is using HR's context" — that justifies the consumer record's existence.

**Fix, in three parts because event delivery can be missed and containers outlive rows:**

1. **Emit `workload.retired` from all three paths** — `DELETE /{agent_id}`, the bulk `DELETE /`, and soft-delete — in the same transaction as the local write, through the outbox, keyed on the stable ref. The control plane retires the workload identity and **suspends the service-account principal**, so the token exchange fails at the next refresh rather than merely at the next grant check. Helix sets `status='orphaned'`, `orphaned_at=now()`, and revokes the grants.
2. **A reaper backstop.** The Gateway already writes `consumers.last_seen_at`; suspend any `kind='agent'` consumer whose owning agent has not been confirmed live within N days.
3. **Periodic reverse attestation.** AgentCore publishes the set of live agent ids per org; Helix orphans consumers absent from it.

Add **T6** to the CI gates: create agent → register consumer → delete agent → assert the grant is revoked and a subsequent Gateway call returns 403.

### 5.6.8 What each administrator sees

| Screen | Product | Shows | Does **not** show |
|---|---|---|---|
| Agent → **Context** tab | AgentCore | Products this agent consumes; grant state; scopes; masking-policy *name*; expiry; request-a-change | Concepts, edges, Lake contents, other consumers, any Test/Dev version |
| Catalogue → **Context Products** | AgentCore | Prod-stage products visible to the caller's scope: key, name, version, owner, description, *Request access*. Entitlement-gated — invisible without a Helix entitlement | `concept_selector`, `source_bindings`, instance versions, anything below Prod |
| Consumption → **Consumers** | Helix | `Claims Triage (AgentCore)`, kind=agent, framework=agentcore, owning workspace `pwc-hcl`, contact Aman, last seen, request volume, error rate, **Revoke** | The canvas, nodes, prompts, model choice, the project, the other two agents |
| Consumption → **Grants** | Helix | product, pinned version, stage, scopes, masking, row filter, TTL, state | — |
| Access → **Workload identities** | Platform | Both sides joined, one row per workload, with the ledger | — |

The Helix consumer row carries a **deep link** — `/agentcore/agent/{id}` — which navigates the shell to AgentCore. It does not embed AgentCore data in a Helix page. The one-origin, path-mounted shell is what makes that a link rather than an integration.

## 5.7 The client scenario, walked end to end

Naming the database and table for every write. **`platform` · `agentcore` · `helix`.**

**Step 0 · Super Admin creates department "pwc-hcl".** Today **impossible as a first-class act** — `api/departments.py` exposes exactly one route, `@router.delete`; `api/organizations.py` exposes exactly one, `@router.delete`. Departments exist only as a side effect of `POST /api/v1/users/`. Under the target it becomes `POST /platform/v1/orgs/{org}/workspaces`.

| DB | Table | Rows |
|---|---|---|
| `platform` | `platform_org_units`, `platform_scope_app_entitlements` | 1 + 1 per app — `scope_path = org.pwc.pwc_hcl` |
| `platform` | `platform_ledger_entries`, `platform_outbox` | 1 each — `workspace.created` |
| `agentcore` | `public.department` | 1 — `id` = the scope id; plus `platform_scope_id`, `scope_type`, `scope_path` |
| `helix` | `org_units` | 1 — `kind='workspace'` |

**Precondition:** `department.admin_user_id` is `NOT NULL` today and Aditya does not exist yet at this instant. The NULLABLE migration and `DEPT_ADMIN_FROM_BINDINGS` must ship **before** `POST /workspaces` is enabled, or the first workspace wedges the outbox consumer on a poison message with no approval path.

**Step 1 · Aditya onboarded as department admin.**

| DB | Table | Rows |
|---|---|---|
| `platform` | `platform_persons`, `platform_principals`, `platform_role_bindings` | 1 each — `workspace_admin @ org.pwc.pwc_hcl` |
| `agentcore` | `public."user"` | 1 — `id == principals.id`; `role='department_admin'` **derived** |
| `helix` | `principals` (type=`human`), `role_bindings` | 1 each — role `workspace_admin` |

One human, one binding of record, two role *names*. The vocabulary/data distinction in miniature.

**Step 2 · Aditya onboards 10 users, including Aman (developer).** Ten repetitions of Step 1. **But whether Aman gets a Helix binding at all is a deliberate decision, not an automatic consequence.** If `pwc-hcl`'s binding template is `agentcore_only`, Aman gets **no** `helix.role_bindings` row. This is the §1 lever applied per person.

**Step 3 · Aman creates project "Claims Automation".** `POST /api/v1/projects/` → `api/projects.py:223`. Sets `user_id`, `owner_user_id`, `created_by`, `updated_by` to Aman; resolves `org_id`/`dept_id` from `_get_scope_memberships`; rejects with `400` if a `developer` has no active department mapping.

| DB | Table | Rows |
|---|---|---|
| `agentcore` | `public.project` | **1** |
| `platform` | — | **0. No call, no outbox event, no ledger entry.** |
| `helix` | — | **0** |

**Step 4 · Aman creates 3 agents under it.**

| DB | Table | Rows |
|---|---|---|
| `agentcore` | `public.agent` | **3** — `project_id` set, `data = {nodes, edges}`, `lifecycle_status='DRAFT'`, `access_type='PRIVATE'` |
| `agentcore` | `public.vertex_builds` | n, on build |
| `agentcore` | `publish_record`, `agent_deployment_uat`, `agent_api_key` | on publish |
| `platform` | `platform_approval_requests` + `platform_approval_decisions` + ledger | **on publish only — the decision travels, the agent does not** |
| `helix` | — | **0. In this step and in every step of this scenario.** |

**Step 5 · Aditya opens Helix.** Workspace switcher shows `pwc-hcl` ✔. People shows the users **who hold a Helix role binding** — possibly zero, per step 2. Approvals inbox is live and shared from day one. Catalogue → Models / MCP / Connections shows every approved, mirrored object. **Lakes: empty. Context Products: empty. Consumers: empty. Atlas: empty.** Ledger shows workspace-creation and identity-creation entries only.

He is not seeing an empty list because a filter excluded three rows. `SELECT count(*) FROM helix_lakes WHERE workspace_id = 'pwc-hcl'` returns 0 because nothing ever wrote there. **Absence is a stronger guarantee than an ACL, and it is the guarantee the client asked for.**

**Step 6 · The seam, if and only if asked for.** As §5.6.6. Note the approver is the admin of the **producing** workspace — if the Lake `hr_core` lives in `human_capital`, that workspace's admin decides, not Aditya. Maker ≠ checker holds across workspaces by construction, because the engine compares two identities rather than reading a permission string.

**Step 7 · Runtime.** Per Gateway call: `helix_gateway_requests` ×1 and `helix_ledger_entries` ×1 (answer class, Merkle-batched). `transactions` ×1 (AgentCore's own unprefixed table) plus a content-classed Langfuse trace in Langfuse's own backing store — **not** a fourth namespace in the shared database, and not an exception to the one-database ruling, which governs the three products' tables and says nothing about a self-hosted third-party observability backend. **Two audit trails, permanently, joined only by `correlation_id` / `trace_id` / W3C `traceparent`** — because one is content-free by mandate and the other carries prompts and completions, and merging them would make the managed trace backend unlawful.

**Step 8 · Aditya's view now.** Consumers shows one row, "Claims Triage (AgentCore)". Still no project. Still no canvas. Still zero rows in `helix` referencing `agent.id`.

## 5.8 Proving the boundary holds — CI gates

The boundary must be a build failure, not a review comment.

| # | Test | Assertion |
|---|---|---|
| **T1** | Prefix scan of `helix\_%` in `public` | No column named `agent_id`, `project_id`, `flow_id`, `folder_id`. **Revised:** the old assertion was *"no FK to any object outside the `helix` database"*, which a database boundary made true for free. In one database a foreign key onto `public.agent` is now *syntactically possible*, so the assertion becomes a real test rather than a restatement: **no foreign key from any `helix_` table to any unprefixed table, and none to any `platform_` table other than the three unified catalogues and the scope tables on the checked-in allow-list.** Plus: `agentcore_app` holds zero grants on any `helix_` table |
| **T2** | Opacity gate | `consumers.external_ref` is never `split`, `parse`d or pattern-matched anywhere in Helix outside one allowlisted `format_consumer_label()` |
| **T3** | Event allowlist | The Helix consumer's handler map equals exactly: `org.created`, `workspace.created`, `workspace.archived`, `identity.created`, `identity.suspended`, `binding.granted`, `binding.revoked`, `approval.resolved`, `entitlement.changed`, `catalogue.updated`, `secret.rotated`, `session.revoked`, `consumer.registered`, `grant.issued`, `grant.revoked`, `workload.retired`. Anything else dead-letters |
| **T4** | **The absence test** | Drive the **real** AgentCore API: create workspace → create person → `POST /projects/` → create 3 agents. Assert `helix_lakes`=0, `context_products`=0, `consumers`=0, `concepts`=0, and that the Helix consumer received exactly two event types |
| **T5** | Name-collision test | An AgentCore project named `hr_core` and a Helix Lake keyed `hr_core` in the same workspace both exist with no uniqueness conflict and no cross-product resolution |
| **T6** | **Retirement test** | Create agent → register consumer → delete agent → assert grant revoked and a subsequent Gateway call returns 403 |

**T4 is the one to demo to the client.** It is the executable form of the answer to this question.

## 5.9 Why the answer stays no if cross-visibility is ever asked for

State this proactively. To make an AgentCore agent genuinely visible in Helix you would need: a projection of `public.agent`; a projection of `public.project`; projections of the thirteen FK-dependent satellites or a decision to break their integrity at the boundary; a resolution of `access_type`/`lifecycle_status` against Helix's `lifecycle`; a decision about whether `agent.data` — which contains prompts and is therefore **content-classed** — may sit alongside operational metadata (v2.0's own build assertion says it may not: *"a content column appears on a control-plane table"* fails the release); and a second writer on tables that today have one.

That is not an integration. That is a merge of two products, and it converts every AgentCore canvas release into a Helix schema migration.

**The seam delivers the actual business value — "who is using HR's context, on what version?" — for one table and six columns. Take the seam. Refuse the merge.**

---

# 6 · The revised schema — do we really need 189 tables?

> **DIRECT ANSWER. No, and you have already been handed most of the answer. Three models are in circulation: the executable SQL pack (189 tables), the SDD and deck figure (191, which is simply an older generation of the same pack and should be retired editorially), and your own Data Architecture v2.0 of 23 July (48 tables). The smallest is the newest and it is a genuine consolidation, not a summary — roughly 25 tables of its compression are free and are adopted verbatim. But it goes too far in about a dozen places, and more importantly the question is framed wrongly: under the agreed Platform Control Plane, Helix does not own the whole schema — the control plane owns a large part of it. The number that matters is per **namespace**. Our ruling is 51 control-plane tables and 64 Helix tables: about 114 distinct designs against 189, plus a net gain of one table inside AgentCore. That is your "around 100", reached on evidence rather than by rounding down — and it is a better answer to the client than 103 would have been, because 103 did not survive the first foreign key the build tries to create.** **REVISED for the client's one-database ruling: all of them now live in ONE database, separated by table-name prefix — AgentCore unprefixed, `platform_`, `helix_`. That ruling also unlocked physically unifying the three catalogues, which takes the totals to platform 54, Helix 61, AgentCore ~67 and the physical count to ≈182. The old headline "no database above 64" is now false and must not be repeated; what replaced the guarantee is a namespace maintained by grants and migration filters rather than a boundary enforced by the server.**

## 6.1 The three models

| Model | Where | Size | Status |
|---|---|---|---|
| Executable DDL pack | `helixdocx\schema\00–07*.sql`, 8 files, 5,383 lines | **189** distinct base tables | The only model a database can be pointed at. Does not currently execute (§6.8) |
| SDD / Doc 16 / architecture deck | Prose citation | **191** | **A stale citation, not a rival model.** An older physical copy of the same pack contains 191 `CREATE TABLE` statements. Seven tables were deleted (`concepts_dev/test/prod`, `edges_dev/test/prod`, `lake_instances`) when stage moved from the Lake to the product version; five were added (`platform_operators`, `platform_operator_actions`, `platform_versions`, `platform_upgrades`, `schema_migrations`). **Retire "191".** |
| `Context_Helix_Data_Architecture` v2.0, 23 July 2026 | The supplied PDF | **48** in 7 domains (6·8·6·7·8·8·5) | The newest artefact in the pack, with a complete column-level Appendix A |

I re-counted the pack: 191 raw `CREATE TABLE` matches, minus `concept_embeddings_p%s` (a dynamic partition template) and one parse artefact from a `format()` string inside `app_ensure_partitions()`, gives **189**. Distribution 1 / 24 / 25 / 24 / 24 / 31 / 41 / 19. 164 tables receive `app_apply_tenancy`, leaving 25 global. 16 tables receive `app_make_immutable`. `global_control_plane_allowlist` holds exactly ten seeded rows with written rationales. All independently verified.

**The 48-table model is not a summary of the 189.** It is a different physical design reaching the same functional surface through three declared compressions: bounded child collections live on the parent row as JSONB; related variants share one table behind a `kind` discriminator; history travels with the row. All three are legitimate. The question is where each stops paying.

## 6.2 Where v2.0 is right — adopted verbatim

| v2.0 merge | Replaces | Why it holds |
|---|---|---|
| `org_units` (kind: domain\|workspace) | `domains`, `workspaces` | `scope_path ltree` already encodes the hierarchy. **But see the correction below** |
| `principals` (type: human\|service_account) | `users`, `service_accounts` | Decisive argument *for*: every "who did this" column must reference both. Two tables force a polymorphic reference or two nullable FKs on dozens of columns. Per-type constraints survive: `CHECK ((type='service_account') = (client_secret_hash IS NOT NULL))` |
| `role_bindings` (kind: binding\|delegation\|elevation) | `role_bindings`, `delegations`, `elevation_grants` | One revocation path, one live-binding partial index, one set of four structural triggers. Three tables meant three places to forget last-admin protection |
| `capture_state` (engine discriminator) | `cdc_slots`, `trigger_installations`, `webhook_subscriptions`, `sync_schedules` | Per-engine CHECKs survive on the discriminator. **Four, not five — see §6.3.4** |
| `identity_providers.group_maps` JSONB | `idp_groups`, `idp_group_role_maps` | Rewritten wholesale on each SCIM sync, read as one blob at login, never queried independently |
| `instance_versions.source_bindings` / `.sidecar` JSONB | `instance_source_bindings`, `metadata_sidecars` | Frozen at compile, bounded by the product's source count, always read with the version |
| `context_products.rollbacks` / `.deprecation` JSONB | `rollbacks`, `deprecations` | Rollback is a single-column re-point; the history is bounded and read with the product |
| `object_refs` (kind: blob\|git_repo) | `object_store_refs`, `git_repositories` | Same shape, same lifecycle, same reaper |
| `type_registry` | `node_type_registry`, `edge_type_registry`, `type_constraints`, `sub_ontologies` | One governed, versioned type system. Constraints are per-type documents; namespaces are a column |
| `governed_logic` (kind: sql_template\|metric\|rule) | `governed_sql_templates`, `executable_metrics`, `decision_rules` | Same authoring path, approval, compile step and freeze at promotion |

That is roughly 25 tables of genuinely free compression. **The client should be told the exercise has already been done once, competently.**

**One correction to the `org_units` merge.** Its stated justification — "identical columns, identical RLS, identical lifecycle; they differed only by whether the row had children" — is factually wrong and the review caught it. `domains` carries `policy_floor_id` and `archived_at`; `workspaces` carries `domain_id` with an enforced FK, a four-state `status` CHECK, `sunset_at` and `created_by`. Six differing columns and two different lifecycles. **And both declare `UNIQUE (org_id, key)`, so a domain keyed `finance` and a workspace keyed `finance` collide on merge** — which would surface as a provisioning failure in a customer tenant rather than at design review. Keep the merge; constrain as `UNIQUE (org_id, kind, key)`; carry the six columns as nullable with `CHECK (kind <> 'workspace' OR status IS NOT NULL)` and `CHECK (kind <> 'domain' OR parent_id IS NULL)`; and assert in the migration that no `(org_id, key)` pair currently exists as both.

## 6.3 Where v2.0 goes too far

For each `kind`-discriminated table I asked four questions: **do the kinds share a lifecycle, an access pattern, an approval path and a retention rule?** Where the answer is no, they should not share a table. Two mechanical checks decide the rest: **per-kind constraints must remain expressible as CHECKs on the discriminator**, and **per-kind triggers must remain expressible with a `WHEN` clause**. If either becomes application code, the merge has converted a database guarantee into a promise.

### 6.3.1 `catalogue` (8 kinds) — the clearest junk drawer, containing a tenancy contradiction

`mcp_server | mcp_tool | skill | reference_tool | pack | listing | internal_listing | access_request`.

- **`listing` cannot live here at all.** `marketplace_listings` sits in `01_global_control_plane.sql` with **no `org_id`**, a `publisher_org_id`, `UNIQUE (publisher_org_id, asset_type, key, semver)`, and an allowlist entry whose written rationale is *"the shop is cross-org by nature"*. v2.0's `catalogue` is org-scoped with FORCE RLS. Put a listing in it and **every listing becomes invisible to every organisation except the publisher's** — the marketplace stops being a marketplace.
- **`access_request` is not a catalogue asset.** It is a workflow object with a state machine, an assignee, an SLA and an approval decision; sharing a table with the asset means sharing its retention rule.
- **`mcp_tool` needs its own row.** `mcp_servers.manifest_hash` is `NOT NULL`, and Doc 07 §5.3 rules that manifest demotion is **tool-level** with a non-overridable floor: a tool whose classification escalates `read → write` is disabled immediately. A JSONB path cannot carry `NOT NULL`, and a per-tool floor needs a per-tool row with its own `lifecycle_state`.

**Ruling:** dissolves into `platform_marketplace_listings` + `platform_publishers` (global), `helix_listing_installs`, `platform_catalogue_entries` + `platform_catalogue_tools` (the governance spine), `platform_mcp_servers` (the **one** unified physical table after the catalogue unification, not one row per product) + `helix_mcp_tools` (which carries the cascading foreign key onto it — native and database-enforced, because a name prefix severs nothing), and `helix_catalogue_assets` (kind: skill | reference_tool | pack | internal_listing — four kinds that genuinely do share a lifecycle, an approval and a retention rule). `access_request` becomes a `platform_approval_requests` row with `action_key='catalogue.access'`.

### 6.3.2 `analytics` (4 kinds) — mixes a global table with a tenant table, and a metric with an inbox

**`isolation_metrics` is declared with `org_id uuid NULL`** and allowlisted with the rationale *"an unset-context event has no session to write into"*. It is the tenancy-breach counter. An RLS predicate `org_id = app_current_org()` can never match NULL, so folding it into an org-scoped table makes **the one table that records tenancy failures unwritable at exactly the moment a tenancy failure occurs.** And a notification is not a metric: recipient, channel, read state, weeks of retention, its own row-level access. **Ruling:** `platform_isolation_metrics` (global, allowlisted); `helix_analytics` (rollup | cost | scorecard | anomaly_rate); `helix_notifications` separate.

### 6.3.3 `governance` (6 kinds) — config and evidence in one table, with self-referential retention

`retention`, `legal_hold` and `siem_sink` are low-volume admin config read by a reaper — a fair merge. `classification` is a per-artefact output at concept and document volume that already has a home on `concepts.sensitivity` — **drop the table; classification is a column on the classified row.** `incident` and `anomaly` are security cases read only by the security team under a different retention policy — **`helix_security_incidents`.** And v2.0 states that retention is set per artefact type *in the `governance` table*; if incidents also live there, the table defines its own retention. Avoid.

**One correction on `security_incidents`.** The existing table already declares `kind text NOT NULL` (the incident *type*) alongside `source text CHECK (source IN ('anomaly','report','probe','pentest'))` — so the promotion relationship is **already modelled, on `source`**, and a `kind ∈ (incident, anomaly)` discriminator collides with a column of the same name and a different meaning. `anomaly_detections` in turn has its own `kind` CHECK (a detector taxonomy) plus `baseline`, `observed`, `z_score`, `window`, `ledger_entry_id`. **Ruling: reuse `source`, carry the detector taxonomy as `detector_kind` and the statistics as a `detection jsonb`, both nullable under `CHECK (source <> 'anomaly' OR detector_kind IS NOT NULL)`, and add the `owner_id` column the incident CHECK assumes but which the table does not have.**

### 6.3.4 `capture_state` — a cardinality error inside an otherwise sound merge

The constraint test passes. The **grain** test was never run and it fails. Verified natural keys:

```
cdc_slots              UNIQUE (org_id, connection_id, slot_name)                 ~1 per connection
sync_schedules         UNIQUE (org_id, connection_id, lake_id)                   ~1 per connection
webhook_subscriptions  UNIQUE (org_id, connection_id, provider_subscription_id)  ~1 per connection
capture_watermarks     UNIQUE (org_id, connection_id, entity)                    N per connection
```

`capture_watermarks.entity text NOT NULL` is a captured table name. A large ERP connection captures hundreds to thousands of entities, each with its own cursor, `last_captured_at`, `consecutive_failures` and `snapshot_hash`. A CDC connection therefore produces one slot row and N watermark rows, all stamped `engine='cdc'` — at which point `CHECK (engine <> 'cdc' OR slot_name IS NOT NULL)` forces `slot_name` onto all N and `UNIQUE (org_id, connection_id, slot_name)` collapses them to one. **Either the constraint is unenforceable or the watermarks are unstorable.** Independently, watermarks are UPDATEd every capture cycle while the other three are written at configuration time — merging a hot-update stream into a config table produces bloat and contention on the config path.

**Ruling: merge four, not five.** Retain `helix_capture_watermarks` keyed `UNIQUE (org_id, connection_id, entity)` with its cascading FK onto `connections`, plus a `capture_state_id` so a watermark points at the capture it belongs to.

### 6.3.5 `atlas_activity` (6 kinds) — dissolve entirely

| Kind | What it really is | Destination |
|---|---|---|
| `view` | User-owned durable configuration with its own share ACL | `helix_saved_views` |
| `bulk_op` | Leased work with progress and a rollback token — needs `FOR UPDATE SKIP LOCKED`, a lease, a reaper | `helix_jobs` |
| `transfer` | Leased work producing an artefact | `helix_jobs` + `object_refs` |
| `scorecard` | A pre-aggregated metric with a grain and a bucket | `helix_analytics` |
| `glossary`, `ai_assist` | Engagement telemetry, not governed data | The columnar store v2.0's own physical map already provisions |

A table that must simultaneously support a lease reaper, a share ACL and a time-bucketed aggregate is not one table.

### 6.3.6 `platform_config` (4 kinds) — merges across the tenancy boundary

`feature_flags` has `PRIMARY KEY (key)` and **no `org_id`**; `org_feature_overrides` is org-scoped and RLS-forced. v2.0's `platform_config` has no `org_id` in Appendix A but carries `override` as a kind, so per-org configuration would live in a global, non-RLS table keyed by a free-text `scope` column.

The original consolidation proposed one `platform_settings` with a nullable, allowlisted `org_id`. **The review is right that this is worse, and the reason is precise:** `ci_tenant_tables_without_policy` explicitly exempts anything named in `global_control_plane_allowlist`. So allowlisting the merged table is not bookkeeping — **it is the mechanism that turns RLS off**, and org A's overrides would sit in an unpoliced table beside org B's with the CI assertion told to look away.

**Ruling: two tables.** `platform_settings` (global defaults, **no `org_id` at all**, therefore never picked up by the assertion and needing no allowlist row) and `platform_org_settings` (absorbing `org_feature_overrides` + `org_policy`, `org_id NOT NULL`, tenancy-applied, `UNIQUE (org_id, key)`). **The rule to write down: a nullable `org_id` is a request to disable RLS, and it is only ever correct when the row genuinely cannot know its tenant** — true of `isolation_metrics`, false of a per-org override.

`task_slot_definitions` is **dropped** to `CREATE DOMAIN task_slot_t`, matching the pack's own "no native enums, use `CREATE DOMAIN`" convention and removing a cross-database FK.

**And `inference_rules` stays in the `platform_` namespace, not Helix.** The actual table is `(key text PRIMARY KEY, kind, expression jsonb, default_enabled boolean, severity)` — **no `org_id`, a global rule identifier as the primary key, and a platform-shipped default.** It is product-shipped data, the same shape as `action_catalogue` and `connector_definitions`. Merging it into the org-scoped, FORCE-RLS `helix_type_registry` would require either duplicating rule `'R7'` into every org at provisioning (and re-duplicating on every release) or leaving org-less rows inside a FORCE-RLS table where no session can read them. Per-org enablement is a `kind='inference_enablement'` row in `helix_type_registry` referencing the rule key.

### 6.3.7 The immutability losses — the single largest category of over-merge

`app_make_immutable()` does **two independent things**: `REVOKE UPDATE, DELETE, TRUNCATE … FROM app_rw` **and** a statement-level `BEFORE UPDATE OR DELETE` trigger raising `42501`. **A JSONB column on a mutable row can carry neither.** You cannot revoke UPDATE on a column while permitting it on the row.

Five must stay separate and the arguments are individually decisive:

- **`approval_decisions`** — `CREATE TRIGGER approval_decisions_floors BEFORE INSERT` is the maker ≠ checker enforcement. Doc 07 §4.5 deletes AgentCore's `reset-status` route precisely because a resolved decision must not be mutable; folding it into a mutable parent reintroduces the defect being removed.
- **`role_binding_history`** — "who granted whom what, when" is the most audit-relevant fact in an RBAC system.
- **`secret_versions`** — two reasons. The column-privilege split (`REVOKE ALL … FROM app_rw` then a column-list `GRANT SELECT`) is what makes "the application cannot read secret material" a database fact. And decisively, `secret_versions_one_active` is a *partial unique index*, and dual-credential rollover requires **two live ciphertexts simultaneously** — a single `material bytea` column cannot hold two.
- **`ledger_anchors`** — structurally impossible to merge. `ledger_entries` has its `tenant_isolation` policy replaced by SELECT-only and INSERT-only policies; **no UPDATE or DELETE policy exists at all**, so RLS denies by default on top of the REVOKE and the trigger. You cannot write into a field of an append-only table. Separately, an anchor covers a `(from_seq, to_seq)` **range** — it is not a child of one entry.
- **`decision_ledger_answers`** — `data_class = 'content'` (question, answer, governed SQL) while `ledger_entries` is operational metadata; RANGE-partitioned at ~10⁹/year; subject to erasure and masking obligations the seven-year WORM ledger is not.

**And the review found four more that were disposed of behind a broken forward reference** — ten immutable tables were dismissed with "see §5", and §5 was about the database split. Four of the ten do **not** move somewhere stronger:

- **`concept_revisions`** was dropped on the grounds that `concepts` is bitemporal. But `concepts` is not in any immutable array — its superseded rows are retained *by convention*. An enforced-immutable revision table replaced by a mutable table's convention. **Keep.**
- **`type_registry_versions`** merged into the mutable `type_registry`. A published ontology version becomes silently editable; "publishes are ledgered" is detection, not prevention. **Keep.**
- **`eval_certificates`** merged into the mutable `eval_runs`. The certificate is what **gates promotion to Prod**; `content_hash NOT NULL` and `pass_rate NOT NULL` become editable. Cardinality-legal for JSONB (`UNIQUE (org_id, eval_run_id)`), but a promotion gate must not be rewritable. **Keep.**
- **`changelog_revisions`** may fold, because the parent is *deliberately* the one mutable release artefact — the pack's own comment says the changelog lives outside the dossier precisely so it does not break the dossier's immutability claim. **State that explicitly rather than filing it under "stronger".**

### 6.3.8 `secret_usage_events` — the merge the pack itself warns against

The original consolidation folded it into `platform_ledger_entries` on the grounds that "the guarantee moves somewhere strictly stronger". The immutability guarantee does move. **The throughput guarantee moves backwards, and the pack says so in prose.**

`07_ledger_and_infrastructure.sql` carries a block headed *"HONEST CONSTRAINT, stated because it drives a real design decision: a per-org monotonic sequence with a hash of its predecessor is a SERIALIZATION POINT… At governance volumes (10³–10⁵/day/org) that is free. At consumption volumes (10⁶–10⁹/day) it is not."* The chain is therefore tiered, and `trg_ledger_chain()` takes `pg_advisory_xact_lock(hashtextextended(NEW.org_id::text, 42))` for the prefix set `('identity','access','approval','promotion','secret','marketplace','connection','lake')` — **`secret` is in the synchronous list.**

Meanwhile `secret_usage_events` is `PARTITION BY RANGE (at)` with `event IN ('create','update','use','rotate','revoke','delete','reveal_breakglass')` — the `'use'` value fires on every credential fetch by every connector, job and Gateway call — with a detector index `(org_id, secret_id, at DESC)` and the comment *"Feeds credential-usage anomaly detection."* **Decisively, it already carries `ledger_entry_id`: the pack has already modelled this as a high-volume stream linked to a low-volume chain.**

**Ruling: retain `platform_secret_usage_events` as a partitioned table.** Ledger only the governance-class subset — `create`, `rotate`, `revoke`, `delete`, `reveal_breakglass` — and leave `use` and `update` in the usage stream. The table saved to pay for it comes from merging the `access_reviews` campaign header into `platform_approval_requests` with `action_key='access.recertify'`, not from the credential audit stream.

### 6.3.9 `governance_dossiers` — the largest silent capability drop

Eight words disposed of this table ("dropped to `platform_model_endpoints.retention_terms` + evidence in object storage") and **only one of its two arms was addressed.** Verified at `06_consumption_hub_marketplace_autopilot.sql:518`:

```sql
subject_type text NOT NULL CHECK (subject_type IN ('model','framework')),
framework    text NULL CHECK (framework IN ('basel','aml','gxp','csrd','esg','dpdp',
                                            'gdpr','eu_ai_act','posh','soc2','iso27001')),
regulation_concept_ids uuid[],  control_concept_ids uuid[],
coverage jsonb, gaps jsonb, scope jsonb, intended_use text, data_flows jsonb,
eval_run_ids uuid[], incidents jsonb, approvals jsonb, as_of date, export_ref text,
CHECK ((subject_type = 'model')     = (model_registry_id IS NOT NULL)),
CHECK ((subject_type = 'framework') = (framework IS NOT NULL))
```

with its own dedicated index `(org_id, framework, as_of DESC) WHERE subject_type = 'framework'` at line 548, separate from the model uniqueness index at 546.

`platform_model_endpoints.retention_terms` has no place for eleven named regulatory frameworks, no place for coverage and gap analysis, and — decisively — **no place for `regulation_concept_ids` and `control_concept_ids`, which point at `helix_concepts`.** *The original sentence continued “… in the `helix` database, so the link cannot even be expressed from the platform database”. That half is superseded and, usefully, it now cuts the other way: in one database a `platform_` table can hold a **real, enforced foreign key** into `helix_concepts`, so the link is not merely expressible but checkable by PostgreSQL. The argument for keeping these columns is therefore stronger than when it was written, not weaker — what was a boundary objection is now a plain omission.* Roughly half the table, an EU AI Act / GDPR / Basel / SOC 2 compliance-mapping surface joined to the semantic graph, was deleted without a sentence acknowledging it. **For a governance product being sold to PwC, "regulatory framework coverage mapped onto the semantic graph" is close to the buying reason.**

**Ruling: split along the discriminator the table already declares.** The `subject_type='model'` arm folds into `platform_model_registry` as a `governance jsonb` column — 1:1, bounded, always read with the model, passes all seven JSONB tests. The `subject_type='framework'` arm becomes **`helix_compliance_dossiers`**, a retained table keeping `framework`, the two concept-id arrays, `coverage`, `gaps`, `as_of`, `export_ref` and its index, and keeping the composite FKs onto `concepts` that only a Helix-resident table can hold.

### 6.3.10 Two cardinality inversions

**`gateway_agents` → `connections.agent` JSONB** and **`external_secret_backends` → `secrets.backend_ref`.** One on-prem connector agent serves *many* connections and has its own version, heartbeat and health; one Key Vault configuration is referenced by hundreds of secrets. Folding either into its children duplicates the record N times and removes the single place it can be marked unreachable. Both stay.

**The rule this exposes: JSONB is for a child collection on its parent. Applying it in reverse duplicates configuration and removes the row that owns a lifecycle.**

### 6.3.11 Two places where we go *more* granular than v2.0

- **`evaluations` splits into `eval_suites` + `eval_runs`** (plus `eval_certificates`, §6.3.7). A golden suite is a long-lived curated asset with its own approval and years of retention; a run is a high-frequency execution record.
- **`autopilot_messages` stays out of `autopilot.thread` JSONB.** A design conversation grows monotonically, and every JSONB append rewrites the entire row under MVCC with TOAST churn. Append-heavy unbounded child ⇒ its own table.

### 6.3.12 Durable artefacts must not be reaped with the queue

The `jobs` merge (ten tables into one) is one of the two biggest wins in the model and it is correct in the main. But `simulations` carries `hypothesis jsonb NOT NULL`, `impact_report`, `affected_products`, `affected_consumers`, `answer_diffs_ref`, is `data_class 'content'`, and has its own browse index `(org_id, lake_id, created_at DESC)`. **It is a what-if analysis a steward reads weeks later to justify a decision — an artefact, not a unit of work.** A queue reaper deletes completed rows on a horizon of days. **Retain `helix_simulations`.** For `sync_runs`, `derivation_jobs` and `reconciliation_sweeps` the history is genuinely operational: either add `retain_until timestamptz` to `jobs` and make the reaper honour it, or state explicitly that connection-health history is served from the columnar store — the precedent already exists for `connection_health_history`.

### 6.3.13 `policies` — the largest legitimate merge, with one hazard to close

Eight tables into one: `masking_policies`, `row_filter_policies`, `quota_policies`, `shield_rulesets`, `gate_policies`, `install_policies`, `queue_assignment_rules`, `model_budgets`. All are versioned rule documents, admin-authored, approval-gated, snapshotted into a frozen artefact and evaluated at a defined point. **Nothing anywhere in the pack holds a foreign key onto any of the eight**, so the merge severs nothing.

**But `consumption_grants` carries three separate columns — `masking_policy_id`, `row_filter_policy_id`, `quota_policy_id`.** Today those id spaces are naturally disjoint because they are three tables; after the merge nothing prevents `masking_policy_id` from holding a shield ruleset's id. That is a silent misconfiguration **on the Gateway's masking path** — the worst possible place for one.

**Ruling:** key `helix_policies` as `UNIQUE (org_id, id, kind)` and re-point the three grant columns as composite FKs with generated discriminator columns:

```sql
ALTER TABLE consumption_grants
  ADD COLUMN masking_policy_kind text GENERATED ALWAYS AS ('masking') STORED,
  ADD FOREIGN KEY (org_id, masking_policy_id, masking_policy_kind)
      REFERENCES policies (org_id, id, kind);
```

That restores at the database level exactly the discipline three separate tables gave for free, for three generated columns. Enumerate all eight partial unique indexes in the migration rather than discovering them — the natural keys are mutually incompatible (`(org_id,name,version)` on masking, `(org_id,scope,target_id)` on quota, `(org_id,lake_id,version)` on shield, `(org_id,level,target_id,slot_key)` on budgets) — and `shield_rulesets.lake_id NOT NULL` becomes `CHECK (kind <> 'shield' OR lake_id IS NOT NULL)`.

### 6.3.14 `tool_invocations` — a NOT NULL that cannot be satisfied

Merging `tool_invocations` into `model_invocations` is sound for the JSONB half (a model turn's tool calls are bounded and read with the turn, and the parent is itself immutable). The `kind='tool'` half is not: **`model_invocations.model_registry_id` is `NOT NULL`, and a standalone MCP tool invocation through the Gateway has no model.** The row cannot be written. Cost attribution also breaks — `tokens_in`, `tokens_out`, `cost_usd` are meaningless for a tool call, and every cost aggregate would need a new `WHERE kind = 'model'` predicate it does not have today. **Ruling: keep only the JSONB half and route standalone Gateway tool calls to `helix_gateway_requests`**, which is where they physically arrive and which is already partitioned for that volume. That costs nothing and removes the discriminator entirely.

## 6.4 What v2.0 correctly keeps separate

Credit where due. Five things are kept out of the compression and each is right for a different reason.

| Table | Why it stays alone |
|---|---|
| `ledger_entries` | Three-layer immutability (no UPDATE/DELETE policy · REVOKE · blocking trigger), per-org monotonic `seq`, SHA-256 hash chain |
| `gateway_requests` | ~10⁹ rows/year, RANGE-partitioned, with a planned exit to the columnar store. A volume boundary |
| `model_invocations` | High volume, partitioned, immutable, and the cost-attribution grain |
| `change_events` | ~10⁸–10⁹/year, daily-partitioned, durable dedupe key, dead-letter lane. Replayability depends on it being its own stream |
| `concept_embeddings` | Classified **content**; HASH-partitioned 32 ways on `lake_id`; a vector is invertible enough to reconstruct sensitive text, so it must never leave the region. A security *and* a performance boundary |

**The principle behind all five — high volume and security boundaries are never consolidated — is correct and is carried forward unchanged.**

## 6.5 The split arithmetic — why "189 vs 48" is the wrong comparison

Doc 07 moves identity, the scope tree, role bindings, sessions and token issuance, approvals, secrets, entitlement, catalogue governance, the ledger spine and the outbox **out of both products** into a Platform Control Plane on port 8007, with its own Alembic lineage (`alembic_version_platform`, advisory lock 770311), its own roles, and FORCE RLS from day one.

**Superseded: this section previously read "its own `platform` database, schema `cp`".** There is one database and the separation is a table-name prefix. Everything else in the sentence holds — the lineage, the lock, the roles and the RLS are unchanged and are, if anything, more load-bearing now that they are the only separation there is.

| Namespace | Tables | Movement |
|---|---|---|
| `platform_` | **51** | 25 global tables from file 01 + 25 identity/approval/secret tables from file 02, consolidated to 40, plus 11 net-new |
| `helix_` | **64** | 58 core (files 03–07 consolidated) + 6 control-plane projection tables |
| *unprefixed* (AgentCore) | **70** | 69 physical today, **+6** projections and a shadow counter, **−5** at the contract phase |
| **New build across both new namespaces** | **114 distinct designs** | (115 physical rows under the old model, because `global_control_plane_allowlist` existed once per database — **see the note below; one database means one allowlist table**) |

**One database on the existing Azure Flexible Server — no additional Azure line item, and now not even a second `createdb`.** The old sentence here read *"PostgreSQL cannot join across databases, which is why the catalogue is not physically moved and why the L2 projection tables exist."* **Both halves of that are now false, and both consequences are collected in §6.6:** the catalogue *is* physically moved and unified, and the L2 projection tables *are* deleted. **The single-database decision is what unlocked both.** The counts above are the pre-unification figures and are kept here so the arithmetic of the split remains auditable; §6.6 carries the revised totals.

**One immediate saving: `global_control_plane_allowlist` collapses from two tables to one.** It existed once per database purely because a CI discipline table cannot be read across a database boundary. In one database there is one `platform_control_plane_allowlist`, carrying rows for all three namespaces with their written rationales. The 115-versus-114 footnote above therefore retires; the physical count and the design count are now the same number.

### The split was not free, and three of its four costs have now been refunded

**Three enforced foreign keys were severed by the boundary that nobody enumerated, and all three are now healed by the ruling rather than by a workaround.** The original analysis stopped at the fourteen onto `connections`, `model_registry_entries` and `mcp_servers` that the brief named. The review found three more created *by the split itself*, and each was given a re-homing fix. **None of the three is severed by a name prefix, so none of the three fixes is forced any longer.** They are recorded here because the placements they produced are still defensible on their own merits, and because a reader who remembers the argument deserves to know it has been withdrawn rather than quietly deleted:

1. `connector_installs.connector_definition_id uuid NOT NULL REFERENCES connector_definitions(id)`. The old fix moved `connector_definitions` into the `helix` database. **Now: the foreign key holds wherever the parent sits, so the placement is a free choice.** Keeping it in the Helix namespace remains reasonable — there is no second consumer of connector drivers today, since AgentCore's `connector_catalogue` is a data-source connection registry rather than a driver shelf — but it is now a preference, not a constraint.
2. `pack_slot_bindings → listing_installs (org_id, id) ON DELETE CASCADE` — one of file 06's nine cascades, the one that cleans up template bindings when a Context Pack is uninstalled. The old fix kept `listing_installs` in `helix` and accepted `listing_installs.listing_id` as *"the unenforced cross-database reference"*. **Now there is no such thing as an unenforced cross-database reference here: `listing_id` becomes a real foreign key onto `platform_marketplace_listings`.** That is a strict improvement and it should be taken.
3. `access_requests → internal_listings (org_id, id)`. The old fix kept `access_requests` in `helix` adjacent to `catalogue_assets` and raised a `platform_approval_requests` row alongside. **Now: keep the placement, because the second reason still stands and was always the better one** — it keeps `access_requests.justification` free text out of the control-plane tables, which is a data-classification argument rather than a foreign-key one, and data classification is unaffected by the ruling.

**The fourth cost is not refunded, and it must not quietly disappear from the headline.** The platform control plane was specified with no way to do asynchronous work: an outbox but no queue, no worker inventory, no scheduler and no notification inbox — yet it owns approvals with SLAs and escalations, secret rotation policies, access-review campaigns of ~10⁴ items, per-placement upgrade fan-out, cryptographic erasure, and the outbox dispatcher itself. **`platform_jobs` and `platform_notifications` are still required.** That was never a database-boundary problem; it was a missing capability in a service, and collapsing three databases into one does not give a service a scheduler.

**And one pairing the split broke is now cleanly repaired.** `job_dispatch` and `org_quotas` are a matched pair in the allowlist — the seeded rationales are *"cross-org fair scheduling without a tenant session"* and *"the weighted fair scheduler must compare orgs"*. The original put `org_quotas` in the control plane and merged `job_dispatch` into `helix_jobs`, which is org-scoped, FORCE-RLS'd, and declared `data_class 'content'` with a `payload jsonb NOT NULL`. A dispatcher confined to one org cannot do cross-org weighted-fair scheduling, and re-allowlisting `jobs` to fix that would breach the allowlist's own rule that *"none of them may carry a content-classed column"*. **The slim `helix_job_dispatch` ruling stands unchanged** — job_id, org_id, kind, priority, weight, scheduled_for, state, lease_expires_at, no payload, so the no-content rule holds, allowlisted. **What goes away is the workaround attached to it:** the old text projected `platform_org_quotas` into Helix as a sixth L2 table, `cp_org_quota`, purely so the dispatcher could read policy and queue in one query. In one database it reads `platform_org_quotas` directly under a SELECT grant and joins it to `helix_job_dispatch` natively. **The projection is deleted; the dispatcher gets its one query anyway.** `workers.leased_org_id` likewise re-points at `platform_org_units` directly rather than at a projected copy.

## 6.6 THE REVISED MASTER TABLE LIST

**Regrouped by namespace, in one database.** This list was previously grouped by *database* — one subsection each for `platform`, `helix` and `agentcore`. It is now grouped by **table-name prefix inside `public`** of the single database. **Every keep / merge / split / drop mark and every reason below is preserved verbatim from the three-database version; not one table design changes.** What changed is the physical name and the container.

| Namespace | Owner | Grouping below | Naming rule |
|---|---|---|---|
| *no prefix* | AgentCore | §6.6.3 | The 69 existing names are **not renamed**. New AgentCore tables also take no prefix, and are appended to the checked-in table list that replaces `hard_delete.py`'s runtime `SQLModel.metadata` scan |
| `platform_` | Platform Control Plane | §6.6.1 | Every table `platform_<name>`. The six tables already beginning with the word "platform" — `platform_operators`, `platform_operator_actions`, `platform_versions`, `platform_upgrades`, `platform_settings`, `platform_policy_floors` — **already satisfy the rule and are not doubled** |
| `helix_` | Helix | §6.6.2 | Every table `helix_<name>`, verified by a CI check that no `CREATE TABLE` in the schema pack lacks the prefix |

**The rule extends past tables, and this is the part a reader will miss.** `public` is one namespace for functions, composite types, domains, enums and sequences too, and all of them collide. So `app_current_org()` → `helix_current_org()`, `app_apply_tenancy()` → `helix_apply_tenancy()`, `app_make_immutable()` → `helix_make_immutable()`, `app_touch_updated_at()` → `helix_touch_updated_at()`; `data_class_t` → `helix_data_class_t`, `stage_t` → `helix_stage_t` and every other domain in the pack; `cp_current_org()` → `platform_current_org()`. Sequence and index names are derived from the table name by PostgreSQL and inherit the prefix automatically, so the pack's `CREATE INDEX ON tbl (...)` form is safe unchanged.

**Two structural changes flow from the one-database ruling and are marked in place below rather than silently applied.** The three catalogues are **physically unified** into the `platform_` namespace (§6.6.1 section F, and the three vacated rows in §6.6.2 H4 and H1). The **L2 projection tables are deleted** (§6.6.2 H8). Both are consequences of the ruling, both are net simplifications, and both are argued where they appear.

Legend: **K** keep · **M** merge (absorbs the listed tables) · **S** split (out of a v2.0 table) · **D** drop · **N** net-new · **⇢** moved to another namespace.

### 6.6.1 Namespace `platform_` — 51 tables, **54 after catalogue unification**

#### A · Platform and tenancy (12)

| # | Table | Act | Purpose · reason |
|---|---|---|---|
| 1 | `platform_orgs` | K | Tenant root; slug, home_region, residency_family, isolation_mode, five-state status |
| 2 | `platform_tenant_placement` | K | Which physical placement serves an org — resolved *before* a tenant session exists. Allowlisted global |
| 3 | `platform_operators` | K | Root identities; outside the org model, hold no binding, structurally unable to read tenant content |
| 4 | `platform_operator_actions` | K | Append-only cross-org operator log. **Not** merged into the ledger: the chain is per-org sequenced and a cross-org act has no org to sequence into |
| 5 | `platform_versions` | M | Released platform versions. Absorbs `schema_migrations` as `migrations` JSONB — bounded, never queried independently; the three `alembic_version*` tables are the operational truth |
| 6 | `platform_upgrades` | M | Per-placement upgrade fan-out with state. Absorbs `placement_migrations` — a placement migration *is* the per-placement row of an upgrade |
| 7 | `platform_settings` | M | **Global defaults only. No `org_id` at all**, so the tenancy assertion never sees it and no allowlist row is needed. Absorbs `feature_flags` |
| 8 | `platform_org_settings` | N | Per-org overrides and policy. Absorbs `org_feature_overrides` + net-new `org_policy`. `org_id NOT NULL`, tenancy-applied, `UNIQUE (org_id, key)` |
| 9 | `platform_policy_floors` | K | The four invariants no configuration may collapse. **Not** `roles.floors` JSONB — three triggers guard it, and an UPDATE to a mutable `roles` row must not disable maker ≠ checker |
| 10 | `platform_org_quotas` | K | Cross-org quota comparison for the weighted-fair scheduler. Allowlisted global — it must legitimately compare orgs. Projected into `helix` as `cp_org_quota` |
| 11 | `platform_isolation_metrics` | K | Tenancy-breach counters. **`org_id` NULL by design** — an unset-context event has no session to write into. Cannot be RLS-forced; therefore cannot be a `kind` of `analytics` |
| 12 | `platform_inference_rules` | K | Product-shipped global graph inference rules (`key text PRIMARY KEY`, no `org_id`). **Stays here, not in Helix** — §6.3.6 |

#### B · Erasure and keys (2)

| # | Table | Act | Reason |
|---|---|---|---|
| 13 | `platform_org_kms_keys` | K | Per-org KEK references and destruction records. **Not** `orgs.kms_keys` JSONB — the destruction record must survive the tenant data; on the org row it dies with the org |
| 14 | `platform_deletion_certificates` | K | Proof of erasure. Same argument: proof must outlive what it erased |

#### C · Identity and access (12)

| # | Table | Act | Reason |
|---|---|---|---|
| 15 | `platform_org_units` | M | Domains and workspaces as one `ltree` tree. Absorbs `domains` + `workspaces`. **`UNIQUE (org_id, kind, key)`**, per §6.2 |
| 16 | `platform_identity_providers` | M | Per-org IdP config. Absorbs `idp_groups` + `idp_group_role_maps` as `group_maps` JSONB |
| 17 | `platform_persons` | **N** | One row per human across orgs. **Net-new from Doc 07** — no `persons` table exists in the pack. RLS not exempt; policy is membership-derived |
| 18 | `platform_principals` | M | One identity per person or machine per org, `type ∈ (human, service_account, autopilot)`. Absorbs `users` + `service_accounts`. `id` preserved from `public."user".id` so ~66 AgentCore FK columns are untouched |
| 19 | `platform_role_bindings` | M | Scoped, bitemporal. Absorbs `delegations` + `elevation_grants` via `kind`. Ships with four structural triggers, the one-live-binding partial index, and `CHECK (nlevel(scope_path) <= 3 OR role_product = 'helix')` |
| 20 | `platform_role_binding_history` | K | Immutable append-only. **Not** JSONB — `app_make_immutable` cannot apply to a column |
| 21 | `platform_roles` | K | `UNIQUE (app, key)`, **no closed CHECK** — §6.7 |
| 22 | `platform_action_catalogue` | K | Versioned vocabulary of gated actions, namespaced `agentcore.*` / `helix.*` |
| 23 | `platform_role_actions` | K | The `(role, action)` seed matrix. **Not** `roles.actions` JSONB: JSONB cannot carry an FK to `action_catalogue`, so a renamed key would silently drop a permission with no error; and "which roles grant `product.publish`?" is a standing access-review requirement |
| 24 | `platform_binding_templates` | N | "Every AgentCore creator here also gets Helix `creator` + `context_engineer`." Makes the client's one-act requirement true at workspace level |
| 25 | `platform_sessions` | K | `auth_time`/`acr` drive MFA freshness on gated actions |
| 26 | `platform_org_session_policy` | N | `UNIQUE (org_id, setting_key)`. Replaces AgentCore's `timeout_settings`, which has **no `org_id`** — one session timeout for every tenant is a correctness defect |

#### D · Approvals and reviews (4)

| # | Table | Act | Reason |
|---|---|---|---|
| 27 | `platform_approval_policies` | K | Per-scope, per-action quorum, SLA and floor source |
| 28 | `platform_approval_requests` | M | Absorbs `approval_escalations` (JSONB), `post_hoc_reviews`, **`access_review_campaigns`** (as `action_key='access.recertify'`) and the *decision half* of catalogue `access_requests` |
| 29 | `platform_approval_decisions` | K | Immutable. **Not** JSONB — `approval_decisions_floors BEFORE INSERT` is the maker ≠ checker enforcement |
| 30 | `platform_access_review_items` | K | ~10⁴ per campaign under concurrent reviewers. **Not** JSONB: unbounded collection ⇒ lost updates and a full-row rewrite per decision |

#### E · Secrets (4)

| # | Table | Act | Reason |
|---|---|---|---|
| 31 | `platform_secrets` | M | Absorbs `rotation_policies` as `rotation` JSONB |
| 32 | `platform_secret_versions` | K | Column-privilege split + partial unique index + dual-credential rollover all require rows |
| 33 | `platform_secret_usage_events` | **K** | **Restored.** Partitioned by `at`, `(org_id, secret_id, at DESC)`, `ledger_entry_id`. Only the governance-class subset is ledgered — §6.3.8 |
| 34 | `platform_external_secret_backends` | K | A parent of many secrets — never folded into its children |

#### F · Catalogue governance (7)

| # | Table | Act | Reason |
|---|---|---|---|
| 35 | `platform_catalogue_entries` | N | The governance spine: one row per governed object per org — identity, owning scope, visibility, `lifecycle_state`, approval, epoch, **`apps` (§2.2)**. **Revised:** the old reason ended *"each product's physical row is keyed on this `id`"*. There is now **one** physical row, not one per product, and it shares this primary key — spine plus one row, full stop |
| 36 | `platform_catalogue_tools` | N | Per-tool classification and `lifecycle_state`, so the `read → write` escalation floor is per-tool enforceable |
| 37 | `platform_model_groups` | N | The stable id an AgentCore flow serialises into saved agent JSON |
| 38 | `platform_model_endpoints` | N | Region- and snapshot-specific rows; retention class, `content_prohibited`, ceilings |
| 39 | `platform_provider_catalogue` | N | Cleared providers. Replaces Helix's unusable seven-value provider CHECK, which six of AgentCore's nine live provider keys violate |
| 40 | `platform_resource_grants` | M | Absorbs **`resource_usage_grants` only**. Verified: it declares `resource_type` CHECK + `resource_id uuid NOT NULL` and **no FK clauses**, so nothing is severed. **`mcp_tool_grants` does NOT move** — §6.6.2 note |
| 41 | `platform_entitlements` | N | Which apps an org has bought. Realised as `platform_org_app_entitlements` + `platform_scope_app_entitlements` + `platform_principal_app_restrictions` (§1.4) — **three tables, counted as three below**; this row names the concept |
| **52** | **`platform_model_registry`** | **N, unified** | **The single physical catalogue row, replacing AgentCore's `model_registry` and Helix's `model_registry_entries`.** Carries **both** `id uuid PRIMARY KEY` (AgentCore's plain FK target, including `guardrail_catalogue.model_registry_id`) **and** `UNIQUE (org_id, id)` (Helix's composite FK target). `platform_model_registry.id = platform_catalogue_entries.id`, a shared primary key. **Three reconciliations are real work and must not be waved at:** `model_registry.org_id` is nullable at `services/database/models/model_registry/model.py:63` and must become `NOT NULL` before the composite FK can exist — a hard precondition, and the backfill revision already exists in the tree; the `environment` vocabulary **already disagrees in production**, backend `{uat, prod}` defaulting `uat` against model-service's `{test, uat, prod}` defaulting **`test`**, so the unified column takes the superset `{test, uat, prod}`; and the scalar `environment` must be reconciled against the `environments` array column added by a later revision — one representation, ruled before the backfill |
| **53** | **`platform_mcp_servers`** | **N, unified** | Same pattern, replacing AgentCore's `mcp_registry` and Helix's `mcp_servers`. Same dual-uniqueness shape. `transport ∈ (sse, streamable_http, stdio)`, `url` NULLABLE with a **partial** `UNIQUE (org_id, url) WHERE url IS NOT NULL` so stdio rows are permitted without abandoning endpoint uniqueness, `UNIQUE (org_id, server_name)`. Note the drift being absorbed: mcp-service defaults `deployment_env='DEV'` against the monolith's `'UAT'`, and `'DEV'` is not a value the monolith's own comment considers legal |
| **54** | **`platform_connections`** | **N, unified** | Same pattern, replacing AgentCore's `connector_catalogue` and Helix's `connections`. **Takes the Helix shape, which is strictly richer** — `scope_path ltree`, `integration_method`, `politeness`, `environment_class`, `read_only_verified` — and AgentCore's rows import into it. **The eleven `ON DELETE CASCADE` foreign keys from the Context Pulse tables land here and are real, enforced constraints**, which is exactly what a database boundary made impossible and a name prefix does not |

*Counting note, revised. Rows 35–39 and 41 are six designs, and `entitlements` expands to the three tables of §1.4, so section F carried 7 named rows and 9 physical tables at 51 total. **Rows 52–54 add the three unified catalogue tables, taking the namespace to 54.** They are numbered out of sequence deliberately, so that the original 1–51 numbering stays stable for anyone holding the earlier document.*

> **The three unified catalogues, and the price of unifying them.** These three rows are the whole of the reversal described in §2.0 and §6.5. **07 §3.3's "each product keeps its own physical serving row" is superseded, and the single-database decision is what unlocked it** — fourteen enforced foreign keys were severed by a database boundary and none of them is severed by a name prefix. What disappears is the second copy, the outbox hop that kept the two copies in step, and the entire widen/narrow materialisation defect class of §2.5.
>
> **And the price, which must appear wherever the unification is cited and never on its own:** unifying the catalogues makes a future move of Helix to its own server **harder**, not easier. Three foreign keys that today cross nothing would then cross a server boundary and would have to be severed and reimplemented. **Unifying the catalogues buys simplicity now and costs separability later. Both halves of that sentence travel together.**
>
> **The migration is expand-contract and its last step is the only irreversible one in the programme.** Create the three tables alongside the existing ones with a one-directional trigger while AgentCore stays the writer; flip the writer and create Helix's thirteen foreign keys against the new parents; only then re-point `guardrail_catalogue.model_registry_id` and drop `model_registry`, `mcp_registry` and `connector_catalogue`. **Do not drop on a schedule — drop on evidence.** Baseline `pg_stat_user_tables.seq_scan` and `idx_scan` for each of the three and drop only after a full retention window with a flat counter.

#### G · Marketplace (2)

| # | Table | Act | Reason |
|---|---|---|---|
| 42 | `platform_publishers` | K | Cross-org marketplace identity. Global by nature |
| 43 | `platform_marketplace_listings` | K | The cross-org shop. **Cannot** be an org-scoped `catalogue` kind — it would become invisible to every org but the publisher's |

#### H · Ledger and plumbing (6)

| # | Table | Act | Reason |
|---|---|---|---|
| 44 | `platform_ledger_entries` | K | Control-plane governance acts. Per-org `seq`, hash-chained, three-layer immutable |
| 45 | `platform_outbox` | K | Written in the same transaction as the business row, drained by product consumers, gap-detectable `seq bigserial` |
| 46 | `platform_dedupe_keys` | K | Per-product consumer idempotency namespace |
| 47 | `platform_service_clients` | N | Per-deployment EC P-256 public JWKs, scopes, `owner_identity_id NOT NULL` |
| 48 | `platform_identity_reconciliation_exceptions` | N | Rows where AgentCore's scalar `user.role` disagrees with its membership `role_id` at import |
| 49 | `platform_global_control_plane_allowlist` | K | The relations permitted to carry `org_id` without being tenant-owned, each with a written rationale. **The CI discipline table; adding a row is a reviewable act** |

#### I · Work and notification (2) — **added by the split**

| # | Table | Act | Reason |
|---|---|---|---|
| 50 | `platform_jobs` | N | Leased, `FOR UPDATE SKIP LOCKED`. Absorbs the escalation timer, rotation executor, campaign generator, upgrade fan-out, erasure worker and outbox dispatcher. **Without it, every asynchronous obligation the control plane owns has nothing to lease from** |
| 51 | `platform_notifications` | N | Per-recipient, read state, own retention. An approval with a quorum and an SLA that cannot notify an approver is a queue nobody looks at |

### 6.6.2 Namespace `helix_` — 64 tables, **61 after catalogue unification**, and lower again once H8 is netted

**Three rows leave this namespace for `platform_` and are marked ⇢ in place rather than deleted**, so their reasons stay readable: `connections` (H1 row 4), `model_registry` (H4 row 34) and `mcp_servers` (H4 row 37). **The H8 block is deleted outright** and the reason is at the head of that block. Numbering is unchanged throughout, so a reader holding the earlier document can follow row for row.

#### H1 · Connect and Pulse (10)

| # | Table | Act | Reason |
|---|---|---|---|
| 1 | `helix_connector_definitions` | **K, moved** | The global driver/manifest/certification shelf. **Moved from `cp` to preserve `connector_installs`' NOT NULL FK** (§6.5). Allowlisted global-in-helix |
| 2 | `helix_connector_installs` | K | Per-org adoption of a driver |
| 3 | `helix_gateway_agents` | K | On-prem connector runtimes. **Not** `connections.agent` JSONB — one agent serves many connections (cardinality inversion) |
| 4 | ~~`helix_connections`~~ ⇢ **`platform_connections`** | **⇢ moved, §6.6.1 row 54** | The original reason read: *"the eleven `ON DELETE CASCADE` foreign keys land here — **this table cannot move databases**."* **That was true and it is exactly why it can move now.** It is not moving databases; it is taking a different prefix in the same database, and PostgreSQL enforces a foreign key regardless of the parent's name. All eleven cascades survive, re-pointed at `platform_connections (org_id, id)` with identical semantics. The design is otherwise unchanged: absorbs `connection_scopes` as `scopes` JSONB, `permitted_operations text[] NOT NULL DEFAULT '{select}'`, and it takes the Helix shape into the unified table because the Helix shape is the richer one |
| 5 | `helix_discovered_objects` | M | Absorbs `discovered_schemas` (a schema is an object of `object_type='schema'`) and `columns` JSONB |
| 6 | `helix_connection_health` | M | One row per connection. Absorbs `freshness_slos` and a **bounded last-30 ring**; the full series goes to the columnar store. `connection_health_history` dropped from PostgreSQL |
| 7 | `helix_capture_state` | M | Absorbs `cdc_slots` + `trigger_installations` + `webhook_subscriptions` + `sync_schedules` behind `engine`. **Four, not five** |
| 8 | `helix_capture_watermarks` | **K** | **Restored.** `UNIQUE (org_id, connection_id, entity)` — N per connection, update-hot. §6.3.4 |
| 9 | `helix_change_events` | K | Daily-partitioned, deduped, replayable, dead-letter as a state. Absorbs `schema_drift_events` as `kind='schema_drift'` — a better home than an unbounded JSONB time series on `discovered_objects` |
| 10 | `helix_documents` | K | Ingested documents for unstructured sources |

#### H2 · Lifecycle and Promotion (10)

| # | Table | Act | Reason |
|---|---|---|---|
| 11 | `helix_lakes` | K | The project container. No environments, does not compile |
| 12 | `helix_instance_versions` | M | Absorbs `instance_source_bindings`, `metadata_sidecars`, `manifests`, `serving_indexes` as JSONB. *Disclosed cost:* `manifests`' whole-table immutability becomes a conditional trigger `WHEN (OLD.stage <> 'dev')` with no REVOKE — accepted, because dev compiles must stay UPDATE-able |
| 13 | `helix_promotions` | M | `kind ∈ (standard, emergency)`. Absorbs `gate_runs` (JSONB) and `emergency_patches`. `promotion_state_transitions` **dropped** — each transition becomes a ledger row, strictly stronger than a table trigger. `release_dossiers` **dropped to a WORM blob**, but `dossier_ref` + `dossier_digest` must be carried on **all four** referencing tables (`promotions`, `changelogs`, `eval_certificates`, `product_versions`) — the original carried it on one, orphaning three references — plus `dossier_retain_until` on `product_versions` so the retention obligation stays queryable |
| 14 | `helix_changelogs` | M | The one deliberately mutable release artefact. Absorbs `changelog_revisions` |
| 15 | `helix_eval_suites` | S | Long-lived, approved, years of retention. Absorbs `eval_questions` as JSONB |
| 16 | `helix_eval_runs` | S | Executions. Absorbs `eval_results` and `uat_signoffs` as JSONB |
| 17 | `helix_eval_certificates` | **K** | **Restored, immutable.** It is what gates promotion to Prod; `content_hash NOT NULL` and `pass_rate NOT NULL` must not be rewritable. §6.3.7 |
| 18 | `helix_simulations` | **K** | **Restored.** A what-if artefact a steward reads weeks later, `data_class 'content'`, own browse index — not a unit of work to be reaped with the queue. §6.3.12 |
| 19 | `helix_context_products` | K | Absorbs `rollbacks`, `deprecations` as JSONB |
| 20 | `helix_product_versions` | K | `current_prod_version` re-point is the one-column rollback |

#### H3 · Graph and Atlas (10)

| # | Table | Act | Reason |
|---|---|---|---|
| 21 | `helix_type_registry` | M | Absorbs `node_type_registry`, `edge_type_registry`, `type_constraints`, `sub_ontologies`, plus `kind='inference_enablement'` rows referencing `platform_inference_rules` |
| 22 | `helix_type_registry_versions` | **K** | **Restored, immutable.** A published ontology version must not be silently editable |
| 23 | `helix_concepts` | K | Bitemporal graph nodes. **Drop v2.0's `revisions` JSONB** — v2.0 carries both bitemporal columns *and* the JSONB; one is dead weight |
| 24 | `helix_concept_revisions` | **K** | **Restored, immutable.** `concepts` is not in any immutable array; its superseded rows are retained by *convention*, and a convention is not a guarantee |
| 25 | `helix_edges` | K | Typed, directional, dated relationships in five families |
| 26 | `helix_concept_embeddings` | K | 1536-dim, HASH-partitioned ×32 on `lake_id`, `data_class='content'`, never leaves the region. **`stage` must be resolved before the partitions are created** — §6.8 |
| 27 | `helix_governed_logic` | M | Absorbs `governed_sql_templates`, `executable_metrics`, `decision_rules` |
| 28 | `helix_reconciliation` | M | Absorbs `reconciliation_runs`, `graph_proposals`, `authoritative_assignments`, `mapping_rules` |
| 29 | `helix_stewardship` | M | Absorbs `proposals` (+`proposal_items`, `proposal_comments` as JSONB), `review_queue_items`, `certifications`, `ownership_assignments`, `change_requests`, `drift_dq_items`, `document_merge_proposals`, **and catalogue `access_requests`** — all are human work items with an assignee, a state and one approval path, and keeping access requests here preserves their FK onto `catalogue_assets`. `data_class = 'content'` |
| 30 | `helix_saved_views` | S | User-owned durable views with their own share ACL. Split out of `atlas_activity` |

Also dissolved from `atlas_activity`: `bulk_operations` and `data_transfers` → `jobs`; `quality_scorecards` → `analytics`; `glossary_engagements` and `ai_assist_events` → the columnar store.

#### H4 · Consumption, Models and Catalogue (14)

| # | Table | Act | Reason |
|---|---|---|---|
| 31 | `helix_consumers` | K | **The seam (§5.6).** Absorbs `product_webhooks`, `agent_install_registrations`. `consumer_usage_counters` dropped — counters in Redis, durable rollups in `analytics`. **Must retain `kind`, `framework`, `owning_workspace_id`, `contact_user_id`, `status`**, which v2.0's Appendix A drops |
| 32 | `helix_consumption_grants` | M | Absorbs `cross_org_grants` as `kind ∈ (internal, cross_org)` with real **columns** for `counterparty_org_id` and `residency_family_verified`, because the residency CI assertion must query them — **and `mcp_tool_grants` as `kind='tool'`**, carrying `mcp_tool_id` nullable under `CHECK (kind <> 'tool' OR mcp_tool_id IS NOT NULL)` with `FOREIGN KEY (org_id, mcp_tool_id) REFERENCES mcp_tools (org_id, id)` and its own `WHERE revoked_at IS NULL` partial unique index. **Must retain `grant_parameter_hash`** — without it a Dev→Test promotion silently stops suspending Test grants. `access_tokens` and `legacy_share_tokens` dropped — tokens in Redis, mints ledgered |
| 33 | `helix_gateway_requests` | K | ~10⁹/year, partitioned. **Also the destination for standalone Gateway tool calls** (§6.3.14) |
| 34 | ~~`helix_model_registry`~~ ⇢ **`platform_model_registry`** | **⇢ moved, §6.6.1 row 52** | Was *"the physical serving row, primary key = `platform_model_groups.id`"*. **There is now one physical row rather than one per product**, and its primary key is `platform_catalogue_entries.id`. Everything it absorbs travels with it unchanged — `model_health_probes` and `model_rollouts` as an `ops` ring, and `governance_dossiers`' `subject_type='model'` arm as a `governance` JSONB column. `helix_task_slot_mappings` (row 35) stays in this namespace and re-points its foreign key at the unified parent |
| 35 | `helix_task_slot_mappings` | K | **Not** `model_registry.task_slots` JSONB: `task_slot_mappings_judge_independence` compares `model_family` across two slot rows, and the mapping is many-to-many between versions and slots |
| 36 | `helix_model_invocations` | K | Partitioned, immutable, the cost-attribution grain. Absorbs `tool_invocations` **as `tool_calls` JSONB only** — not as `kind='tool'` rows, because `model_registry_id` is `NOT NULL`. Gains `workload_class` and `span_id` |
| 37 | ~~`helix_mcp_servers`~~ ⇢ **`platform_mcp_servers`** | **⇢ moved, §6.6.1 row 53** | Was the physical serving row that the cascading FK from `06_consumption…:592` landed on; that cascade is re-pointed and still enforced. All column rulings travel unchanged: `transport ∈ (sse, streamable_http, stdio)`, `url` NULLABLE with a **partial** `UNIQUE (org_id, url) WHERE url IS NOT NULL`, `UNIQUE (org_id, server_name)`. **Note what does *not* move: `manifest_hash` pinning and the automatic drop to `needs_reapproval` are Helix requirements that mcp-service does not implement today**, so the unified table carries the columns while the enforcement stays a Helix-side gate on adoption |
| 38 | `helix_mcp_tools` | K | `manifest_hash NOT NULL`; the per-tool `read → write` demotion floor. **Stays in the Helix namespace** — this is a per-tool classification and risk surface with no AgentCore counterpart, and it re-points its foreign key at `platform_mcp_servers` |
| 39 | `helix_catalogue_assets` | M | Absorbs `skills`, `reference_tools`, `internal_listings`, `pack_slot_bindings` behind `kind`. `reference_tool_data` dropped to object storage |
| 40 | `helix_listing_installs` | **K, kept here** | Org-scoped and tenancy-applied in the pack. **Keeping it in `helix` preserves `pack_slot_bindings`' cascading FK**; `listing_id` becomes the unenforced cross-database reference, which is the right place for it (§6.5) |
| 41 | `helix_compliance_dossiers` | **N/S** | **The `subject_type='framework'` arm of `governance_dossiers`, restored** — eleven named regimes, `regulation_concept_ids`, `control_concept_ids`, `coverage`, `gaps`, `as_of`, `export_ref`, and its `(org_id, framework, as_of DESC)` index. Only a Helix-resident table can hold the FKs onto `concepts`. §6.3.9 |
| 42 | `helix_autopilot` | M | One row per design thread. Absorbs `autopilot_briefs`, `composition_plans`, `plan_items`, `mediation_checkpoints`, `autopilot_memory`. `mediation_decisions` dropped — written to `ledger_entries` with `action='autopilot.mediation'` |
| 43 | `helix_autopilot_messages` | S | Append-heavy, monotonically growing, hot path. Every JSONB append would rewrite the whole parent row under MVCC |
| 44 | `helix_mcp_tools` grants | — | *(no separate table — see row 32)* |

*Row 44 is a cross-reference, not a table. H4 carried 13 physical tables plus the cross-reference row, and the 64 total counted 13. **Rows 34 and 37 have now moved to `platform_`, so H4 carries 11**, and rows 32 and 38 re-point their foreign keys at the unified parents.*

#### H5 · Policy (1)

| # | Table | Act | Reason |
|---|---|---|---|
| 45 | `helix_policies` | M | Absorbs `masking_policies`, `row_filter_policies`, `quota_policies`, `shield_rulesets`, `gate_policies`, `install_policies`, `queue_assignment_rules`, `model_budgets`. **Eight into one, the largest legitimate merge in the model.** Keyed `UNIQUE (org_id, id, kind)` with generated-discriminator composite FKs from `consumption_grants` (§6.3.13). Per-kind CHECKs on the discriminator; the gate floor survives as `BEFORE INSERT OR UPDATE … WHEN (NEW.kind = 'gate')` |

#### H6 · Ledger and Governance (7)

| # | Table | Act | Reason |
|---|---|---|---|
| 46 | `helix_ledger_entries` | K | Helix product-plane acts. **Two ledgers by ruling** — §6.6.4 |
| 47 | `helix_decision_ledger_answers` | K | Content-classed answer record, partitioned by `at`. Absorbs `decision_evaluations` — a governed decision's evaluation trace *is* part of its answer record |
| 48 | `helix_ledger_anchors` | K | Merkle roots over a `(from_seq, to_seq)` **range**. Cannot be a field on an append-only table |
| 49 | `helix_governance` | M | Absorbs `retention_policies`, `legal_holds`, `siem_export_sinks`. `classification_results` **dropped** — classification is a column on the classified row |
| 50 | `helix_security_incidents` | M | Absorbs `anomaly_detections` via the **existing `source` column**, not a new `kind` (which collides). Adds `detector_kind`, `detection jsonb`, `owner_id`. §6.3.3 |
| 51 | `helix_analytics` | M | Absorbs `analytics_rollups`, `cost_attribution`, `quality_scorecards`, anomaly-rate aggregates |
| 52 | `helix_notifications` | S | Per-recipient inbox with read state, a channel and weeks of retention. Not a metric |

#### H7 · Infrastructure (7)

| # | Table | Act | Reason |
|---|---|---|---|
| 53 | `helix_jobs` | M | Durable leased queue. Absorbs `sync_runs`, `derivation_jobs` (+events as JSONB), `reconciliation_sweeps`, `bulk_operations`, `data_transfers`, `webhook_deliveries`, `schedules` (as `kind='schedule'` templates). Gains `retain_until` so operational history is not reaped on the queue's horizon |
| 54 | `helix_job_dispatch` | **K, slim** | **Restored.** Allowlisted, cross-org readable, **no payload column** so the no-content rule holds: job_id, org_id, kind, priority, weight, scheduled_for, state, lease_expires_at. Cross-org weighted-fair scheduling cannot run inside a FORCE-RLS table (§6.5) |
| 55 | `helix_outbox` | K | **Not** `jobs.outbox` JSONB. Atomicity with the business write and a gap-detectable `seq` both die inside a JSONB column on a leased row |
| 56 | `helix_dedupe_keys` | K | **Not** `jobs.dedupe` JSONB — a dedupe check on the table you are leasing from puts a lookup in the lock path |
| 57 | `helix_object_refs` | M | Absorbs `git_repositories` as `kind='git_repo'` |
| 58 | `helix_workers` | K | Pool inventory with heartbeat; allowlisted global-in-helix. "Which workers are dead" must not scan the job table. `leased_org_id` **re-points at `platform_org_units` directly**, not at a projected copy |
| 59 | ~~`helix_global_control_plane_allowlist`~~ | **D** | Was *"the same CI discipline table, per database"* — it existed once per database precisely because a discipline table cannot be read across a database boundary. One database, one table: `platform_control_plane_allowlist` (§6.6.1 row 49) carries the rows for all three namespaces with their written rationales. **The discipline is unchanged; the duplication is gone** |

#### H8 · Control-plane projections (L2) — **DELETED, all six**

**Ruling: L2 as a set of physically duplicated projection tables is deleted. The four-level cache keeps four levels; level 2 becomes a direct SQL read of `platform_` tables in the same database, and it moves *above* HTTP rather than below it.**

L2 existed for one reason: `SELECT` across a database boundary is impossible in PostgreSQL, and `postgres_fdw` is prohibited. **Neither premise holds.** A product can now read, join, and hold a foreign key into `platform_` tables directly. The revised stack is **L0** in-process LRU (60s, keyed on `cap_epoch` / `catalogue_epoch`) → **L1** product-namespaced Redis (15 min) → **L2 direct SQL read** → **L3** HTTP to the control-plane service, used only for writes and for anything requiring control-plane business logic. `cap_epoch` still travels as a token claim, so the authorisation hot path still performs zero network I/O — that argument is unchanged.

*The `postgres_fdw` prohibition survives untouched. The one-database ruling removes the reason anyone would want it and does not soften the ban; CI asserts zero rows in `pg_foreign_server` and `pg_foreign_table`.*

| # | Table | Act | What replaces it |
|---|---|---|---|
| 60 | ~~`cp_identity`~~ | **D** | Direct read of `platform_principals` |
| 61 | ~~`cp_scope`~~ | **D** | Direct read of `platform_org_units` |
| 62 | ~~`cp_binding`~~ | **D** | Direct read of `platform_role_bindings`. **This was "the degraded-mode authorisation resolver" and the degraded mode genuinely improves** — see below |
| 63 | ~~`cp_catalogue`~~ | **D** | Direct read of `platform_catalogue_entries`, which is now also the only physical catalogue row rather than a copy of one (§6.6.1 rows 52–54) |
| 64 | ~~`cp_entitlement`~~ | **D** | Direct read of the three entitlement tables of §1.4 |
| 65 | ~~`cp_org_quota`~~ | **D** | Direct read of `platform_org_quotas`, joined natively to `helix_job_dispatch` — which is the one query §6.5 wanted and could not have |

**Availability improves, and the degraded-mode story must be rewritten to say so rather than merely dropping the old text.** Previously, control plane down meant reads served from an outbox-fed projection with unbounded staleness, an `X-Platform-Staleness` header and a `platform.degraded` log. Now, control-plane **service** down means reads are served from the authoritative rows themselves: **exact, not stale**. There is no projection lag because there is no projection, and **there is no `X-Platform-Staleness` header for catalogue reads.** What genuinely fails when the service is down is narrower and should be enumerated as such: control-plane **writes**; RS256 token **issuance and refresh**, mitigated by refresh-ahead and by the permanent break-glass local authentication path; **approval** transitions; and **secret decryption**, because the per-org KEK is held by the service and not by the database — a `platform_secrets` row read directly is ciphertext and useless, which is correct and should be stated as a feature.

**Three consequences that must be carried, not glossed.**

1. **Condition 4 needs a third grant category the original brief did not cover.** "Each role gets rights only on its own tables" does not permit a direct read. Direct reads require a narrow, **explicit, checked-in allow-list** of `platform_` tables readable by product roles — the three unified catalogues, `platform_catalogue_entries`, and the scope and binding tables products must join. `GRANT SELECT` only, **never** `INSERT`/`UPDATE`/`DELETE`, and CI asserts the granted set equals the checked-in list exactly. Whether that is one list or one per product is a real choice; per-product is tighter and is recommended.
2. **The RLS policies on those tables must admit the product roles**, under the same `org_id = platform_current_org()` predicate — otherwise a direct read returns zero rows and looks exactly like missing data.
3. **AgentCore cannot use L2 on day one.** A repository-wide search across the AgentCore backend for `set_config`, `current_setting`, `ROW LEVEL SECURITY` and `CREATE POLICY` returns **nothing**. AgentCore never sets a transaction-local tenant context, so a read of an RLS-protected `platform_` table raises `tenant context not set` (ERRCODE 28000) from the fail-closed accessor. **Ruling: Helix and the platform use L2 direct reads from the outset; AgentCore reads the catalogue over L3 HTTP until it adopts `SELECT set_config('app.org_id', $1, true)` per request transaction.** That is a phased ruling with an explicit unblocking condition, not a hedge.

**Counting note.** The numbering above runs to 65 because row 44 is a cross-reference rather than a table, so the original physical count was **64**. Three rows move to `platform_` (H1 row 4, H4 rows 34 and 37), taking it to **61** — the figure to quote. The six H8 rows and row 59 are additionally deleted by the rulings above; that residue is deliberately **not** netted into a headline figure here, because the governing design instructs a physical recount when the platform lineage first exists. **Quote 61, and recount rather than arithmetic.**

### 6.6.3 Namespace: *unprefixed* — AgentCore's existing names, ~70 tables (69 today, net +1), **~67 after contract**

**New AgentCore tables take no prefix, matching the existing 69**, and must additionally be appended to the checked-in table list that replaces `hard_delete.py`'s runtime `SQLModel.metadata` scan — that list is now the only enumeration of AgentCore's tables that a human maintains, and it is what `agentcore_reconcile_grants()` iterates instead of `pg_tables` (because "everything unprefixed" would sweep in anything an operator left behind).

| Table | Act | Reason |
|---|---|---|
| `cp_identity`, `cp_scope`, `cp_binding`, `cp_catalogue`, `cp_entitlement` | N ×5, **then D** | Created as specified, then **retired once AgentCore adopts transaction-local org context** and can read `platform_` tables directly (§6.6.2 H8, consequence 3). They are not deleted on day one, because until that gate AgentCore has no other way to read control-plane state without a network hop on every request. **Phased, with an explicit unblocking condition** |
| `cp_principal_apps` | N | The entitlement gate and the epoch the middleware compares against (§1.8). **Survives H8's deletion on its own merits** — it is an authorisation gate, not a catalogue cache, and AgentCore is the one reader that cannot take the direct-read path until it sets an org context |
| `shadow_authz_mismatch` | N | Counter for the `AUTHZ_SOURCE=shadow` window; must read zero for a sustained period before cutover |
| `agent_context_binding` | N | `(agent_id, catalogue_entry_id, grant_id, state, requested_by, created_at)` so the agent's Context tab renders locally and never calls Helix synchronously |
| `organization`, `department`, `"user"` | **K** | **Not L2 and they do not go away.** These are AgentCore's own tables carrying control-plane ids, kept because 61 tables carry `org_id` and roughly 66 FK columns point at `user.id`. They survive for **referential-integrity** reasons that have nothing to do with caching. **Do not conflate them with the H8 projections** — an updater who deletes these has misread the ruling |
| `role_permission`, `permission`, `role`, `user_organization_membership`, `user_department_membership` | D ×5 | Dropped at the contract phase, in that order, each gated on a zero-valued dual-read metric |
| `user.role`, `user.is_superuser`, the five denormalised user columns, `department.admin_user_id` | D (columns) | Become derived / projection-maintained, then dropped. **`user.created_by` is kept permanently** — a real FK used by delete-safety logic |
| `model_registry`, `mcp_registry`, `connector_catalogue` | **K, then D at contract** | **Superseded: these were "physical serving rows … not moved".** They are now **unified into `platform_model_registry`, `platform_mcp_servers` and `platform_connections`** (§6.6.1 rows 52–54) and dropped at the final gate. Until then they survive as trigger-fed shadows so every existing AgentCore read path keeps working untouched, and for that whole window they still need nullable `app_scoped_out_at` with a **server-side DEFAULT in the DDL** (mandatory — three SQLModel classes map to `model_registry` and the microservices do not run migrations) plus `CHECK (app_scoped_out_at IS NULL OR is_active = false)` (§2.7). **This is the −3 that takes ~70 to ~67** |
| `guardrail_catalogue` | **K, permanently** | **The exception, and it is deliberate.** It stays AgentCore-owned and unprefixed, because guardrails-service stays in AgentCore and the Helix Anti-Pattern Shield is a different object entirely — `shield_rulesets.lake_id` is `NOT NULL`, its rules are compiler output from an ontology, and its 8–20 ms budget forbids a network hop. Its `model_registry_id` foreign key re-points at `platform_model_registry.id` at the contract gate and stays enforced. It keeps `app_scoped_out_at` and the CHECK permanently |
| `project`, `agent` and the thirteen tables holding an FK onto `agent.id` | **K, untouched** | Say this to the client explicitly: **the highest-risk part of AgentCore is outside the migration blast radius entirely** |
| `package`, `product_release` | **K, decide explicitly** | All five database-backed services write these at startup via `sync_packages_to_db()`. Under per-product grants, a service that has moved to the platform role loses that write and it fails **silently** — `main.py` wraps the call in `try/except` with the comment *"startup should not fail on package sync issues"*, so the service boots and the inventory quietly stops updating. **Short term: grant the platform role `INSERT`/`UPDATE` here as an explicit, documented, test-asserted single exception. Correct, at P1: move to `platform_package` / `platform_product_release`**, which is where a cross-product SBOM belongs anyway, and collapse the six identical `package_inventory.py` copies into one shared module |

### 6.6.4 One deviation stated explicitly — two ledgers, one contract

**RE-EXAMINED under the one-database ruling. The ruling survives; one of its two legs has been replaced.**

The original reasoning was: *Doc 07 gives the control plane "the ledger spine"; Doc 03 forbids cross-database joins; both hold, so there are two hash chains.* **The second premise is withdrawn** — there is no cross-database join left to forbid. The ruling therefore has to be re-derived rather than repeated, and it does survive:

- `platform_ledger_entries` — control-plane governance acts (identity, bindings, approvals, secrets, catalogue governance, operator acts).
- `helix_ledger_entries` + `helix_decision_ledger_answers` — Helix product-plane acts and the answer chain.

**Leg one, replaced.** The old form was *"an append that must survive a control-plane outage cannot be a remote write."* Under one database a Helix write to `platform_ledger_entries` would be a local SQL write, so on its face that argument evaporates. **It does not, because of Condition 4:** product roles hold `SELECT` and only `SELECT` on `platform_` tables — never `INSERT`, `UPDATE` or `DELETE` — so Helix physically cannot append to the control-plane chain and must go through the control-plane service over HTTP, which is precisely what fails during a control-plane outage. **The conclusion is unchanged and the mechanism is now a grant rather than a database boundary.** That is a weaker guarantee, honestly stated: a grant is editable by anyone with a `psql` prompt; a database boundary was not.

**Leg two, unchanged, and it was always the stronger one.** A ~10⁹/year content-classed answer stream is not something you route through another product's service and another product's write path, and its data class, partitioning and retention are Helix's to own. That argument never depended on a database boundary and is untouched.

Identical DDL pattern, identical three-layer immutability, joined by `correlation_id` / `trace_id` / `span_id`. AgentCore gets no ledger of its own; its acts are ledgered in the `platform_` chain through the facade.

**One new cost belongs here rather than being discovered during a restore drill.** The two chains now live in one database, so a bad migration, a `DROP SCHEMA public CASCADE` or a point-in-time restore reaches **both** at once. Under three databases an auditor could restore one chain without touching the other; they cannot now. **If the audit function requires the two chains to be independently recoverable, that requirement is no longer met** — and that is a governance conversation, not a schema change. Raise it explicitly.

## 6.7 The JSONB decision rule — the teachable test

An engineer applies **seven questions** to any child collection. **All seven must answer "no" for JSONB. One "yes" and it is its own table.**

| # | Question | If yes → table, because |
|---|---|---|
| 1 | **Is it unbounded?** Does it grow with time or usage rather than with a fixed parent attribute? | Every JSONB append rewrites the whole parent row under MVCC, with TOAST churn. `autopilot_messages`, `access_review_items`, `capture_watermarks` |
| 2 | **Is it queried without the parent?** "All open review items assigned to me, across campaigns" | You cannot index your way to a cross-parent scan of JSONB arrays without unnesting every row |
| 3 | **Does it need its own foreign key?** | JSONB cannot carry an FK. `role_actions → action_catalogue`: rename an action key and a permission silently disappears with no error |
| 4 | **Does a hot path need an index on a child attribute?** Range, ordering, or a partial index | GIN answers containment. It does not answer `ORDER BY`, `BETWEEN`, or a partial unique index. `secret_versions_one_active` |
| 5 | **Does it have its own lifecycle?** A state machine, an approval, an immutability guarantee, or a different retention rule | `app_make_immutable()` revokes UPDATE on a **table**. You cannot revoke UPDATE on a column and permit it on the row. `approval_decisions`, `role_binding_history`, `ledger_anchors`, `eval_certificates` |
| 6 | **Does it need its own access control?** Row- or column-level, different from the parent | Column privileges are per-column of a table. `secret_versions.material` is readable only by `app_secrets`; inside a JSONB blob metadata and ciphertext become one privilege |
| 7 | **Is it appended on a hot path?** | Write amplification and row contention. Tokens and usage counters belong in Redis |

And the mirror test for `kind` discriminators — **all four must hold**: same lifecycle · same access pattern · same approval path · same retention rule. Plus two mechanical checks (**per-kind constraints must remain CHECKs on the discriminator; per-kind triggers must remain expressible with a `WHEN` clause**) and two the review added:

- **Grain.** Do all kinds share a cardinality against the parent? `capture_watermarks` is N-per-connection where its four siblings are one-per-connection, and that alone breaks the merge (§6.3.4).
- **Direction.** JSONB is for a child collection on its parent. If the "child" is referenced by many parents — `gateway_agents`, `external_secret_backends` — the merge is inverted.

**One further discipline the review is right to insist on: declare the resulting `data_class` for every merged table explicitly.** Three merges combine content-classed and operational-metadata tables and thereby promote the whole merged table to content class, inheriting stricter residency and retention: `stewardship`, `catalogue_assets` and `object_refs`. It is a one-word column per row and it is the input to the residency and retention engines. The same applies to `platform_outbox`, which the pack declares `data_class 'content'` with `payload jsonb NOT NULL` — **either restrict control-plane outbox payloads to identifiers and epochs (which is all the consumer contract needs, since it re-reads through `pcp-client`) and re-declare it `operational_metadata`, or state in writing that the platform database is in-region per placement.**

## 6.8 The persona and role-key discrepancy

**Data Architecture v2.0 §20** names six human personas — Super Admin, Domain Admin, Workspace Admin, Creator, Reviewer, Consumer — plus three non-persona identities: Service Account, Root, Autopilot.

**`01_global_control_plane.sql:201-216`** declares `roles.key text NOT NULL UNIQUE` with a **closed eleven-value CHECK**: `super_admin, workspace_admin, creator, reviewer, consumer, service_account, integration_engineer, context_engineer, product_owner, data_steward, approver_risk`, and a `COMMENT ON TABLE` reading *"There is deliberately no domain_admin or lake_admin role. 'Domain Admin' is workspace_admin bound at domain scope — presentation, not a role."*

They are reconcilable, and **both are partly wrong**:

- **`domain_admin` is correctly absent from the SQL.** v2.0 itself says a Domain Admin "is simply a Workspace Admin bound one level up" — it is a *scope*, not a role. Listing it as a persona beside that definition is an internal inconsistency in v2.0. **It is a UI label.**
- **`root` is correctly absent from both as a role** — it is `platform_operators`, outside the org model, holding no binding. Note this is the **exact opposite** of AgentCore, where `root` is *in-tenant* and `get_permissions_for_role("root")` unions every row of the permission table. **Do not let the two words converge.**
- **`autopilot` must not be a role.** v2.0 says Autopilot always acts "as the named human and never approving its own work". **Ruling: add `autopilot` as a third value of `principals.type`, with a floor forbidding any `role_bindings` row whose subject is of that type.** Representing it as a plain service account would make "Autopilot graded its own work" undetectable by the maker-checker engine, which compares two identities.
- **`service_account` must not be a role key.** v2.0 is right that service accounts "hold grants, never a binding". It is `principals.type`, and the SQL contradicts itself by also making it a role.
- **The five specialists are not rivals to the six personas.** Both models' `roles` tables carry `is_bundle` and `splits_into`, so `creator` and `reviewer` are *bundles* that split into `context_engineer` / `integration_engineer` / `product_owner` and `data_steward` / `approver_risk`. **v2.0 simply does not enumerate the split targets, and its six-column RBAC matrix therefore leaves the five split roles with no declared permission set anywhere.** Report that as a gap: v2.0's Appendix A is a column index, not a substitute for the role model.

**Ruling — adopt this:**

```sql
CREATE TABLE platform_roles (
  id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  app            text,                  -- 'helix' | 'agentcore' | NULL = platform-neutral
  key            text NOT NULL,
  display_name   text NOT NULL,
  is_bundle      boolean NOT NULL DEFAULT false,
  splits_into    uuid[],
  min_scope_type scope_type_t,
  can_approve    boolean NOT NULL DEFAULT false,
  is_read_only   boolean NOT NULL DEFAULT false,
  UNIQUE (app, key)                     -- NOT globally unique
  -- NO closed CHECK on key
);
```

**The closed CHECK must go, and this is not a preference.** AgentCore contributes seven role keys and **five of the seven are absent from the eleven-value list**. A globally-unique key with a closed CHECK is unshippable in a two-product platform: it cannot hold both vocabularies, and `super_admin` means materially different things in each. The four invariants are enforced by `platform_policy_floors` and its triggers, **not** by a CHECK on a role name.

**And the seed gap is worse than previously stated.** Verified: the entire 5,383-line pack contains **exactly one `INSERT INTO` statement** — the ten-row allowlist seed. `roles`, `action_catalogue`, `role_actions`, `platform_policy_floors`, `task_slot_definitions`, `inference_rules`, `feature_flags` and `connector_definitions` are all unseeded. `role_actions.action_key` references `action_catalogue(key)`, so the matrix cannot be seeded until the vocabulary exists. **And `platform_policy_floors` — the table this ruling relies on to enforce maker ≠ checker after removing the closed CHECK — is empty, so the floors it is supposed to guarantee are currently guaranteed by nothing.** Removing an enforced constraint in exchange for an unenforced one is not an improvement. **Add a CI assertion that `platform_policy_floors` is non-empty and that every `roles` row has at least one `role_actions` row.**

## 6.9 The migration consequence — the first engineering task

**Whichever model wins, the DDL must run green first.** Verified against the shipped files:

| # | File · line | Defect | Fix |
|---|---|---|---|
| 1 | `04_lifecycle_and_promotion.sql:96-101` | `ALTER TABLE context_products ADD CONSTRAINT …` executes 416 lines before `CREATE TABLE context_products` at `:514`. Forward reference | Move the block to end of file 04. Already `DEFERRABLE INITIALLY DEFERRED`; nothing else changes |
| 2 | `05_graph_and_atlas.sql:155-157` | `concepts_current_uk … (org_id, lake_id, stage, namespace, path)` — `concepts` has no `stage` column; the file's own comment at `:104` says so | **A design decision, not a typo** — residue of the partial stage-removal refactor. Recommend dropping `stage` from the index; **route to the Doc 06 owner in writing** |
| 3 | `03_connect_and_pulse.sql:462` | `CREATE INDEX ON derivation_jobs (org_id, lake_id, stage, state)` — no `stage` column | Same decision. Moot under the revised model, where `derivation_jobs` merges into `jobs` |
| 4 | `05_graph_and_atlas.sql:257` | **`concept_embeddings.stage stage_t NOT NULL`** — embeddings are stage-scoped while the concepts they embed are not. **A third residue the original inventory missed** | Same decision, and **decide it before the partitions are created**: dropping a NOT NULL column across 32 HASH partitions with live HNSW indexes is a rebuild |
| 5 | `02_identity_approvals_secrets.sql:386` | `COMMENT ON TABLE elevation_grants IS '… the 'administration <> visibility' floor …'` — unescaped single quotes. Parse error | Dollar-quote: `IS $c$…$c$;`. Do not double the quotes; the file uses `''` elsewhere and mixing reintroduces the bug |
| 6 | `00_conventions.sql:226, 237, 254, 264, 272` | The five `ci_*` views lack `WITH (security_invoker = true)`, so `ci_views_without_security_invoker` returns itself and its four siblings on a clean install | Add it to all five. The assertion is **correct** — conform, do not exempt |

Plus **two identifiers that appear zero times in 5,383 lines** and cannot be added retroactively, because every row written before the column exists is permanently unattributable: **`workload_class`** (`CREATE DOMAIN workload_class_t AS text CHECK (VALUE IN ('authoring','evaluation','maintenance','consumption'))`, added to `model_invocations` and `jobs` — the enforcement key for the rule that consumption is throttled last) and **`span_id`** (added to `ledger_entries`, `gateway_requests`, `model_invocations`, `jobs`, `decision_ledger_answers` — `trace_id` exists in five places and `correlation_id` in two, so correlation works at trace granularity only).

### The CI suite does not cover the `platform_` namespace, and this is a real hole — now a worse one

**And the one-database ruling makes this hole strictly worse, because the discriminator the suite uses no longer discriminates.**

All five `ci_*` views filter `WHERE n.nspname = 'helix'`. `app_apply_tenancy()` hardcodes `TO app_rw, app_secrets, app_ro` and `app_make_immutable()` hardcodes `REVOKE … FROM app_rw`. **Under the three-database design the failure was that the suite would inspect only `helix`, return zero rows for `platform` no matter what was wrong with it, and the helpers would fail outright against the control plane because those roles did not exist there — leaving the 51 highest-blast-radius tables with no structural assertion at all. Under one database it is worse in a new way: there is no `helix` schema, so `n.nspname = 'helix'` matches nothing and every view returns zero rows — a suite that passes perfectly while inspecting nothing whatsoever.** A conformance suite that is vacuously green is more dangerous than one that is absent, because absence is visible.

**Three changes, and they are not optional.** First, the views must filter by **table-name prefix within `public`** rather than by schema: `WHERE n.nspname = 'public' AND c.relname LIKE 'helix\_%'`, with a `platform_`-filtered sibling of each. Second, both helpers must be parameterised on the role set, since the roles are now `helix_owner` / `helix_app_rw` / `helix_app_secrets` / `helix_app_ro` and `platform_owner` / `platform_app_rw` / `platform_secrets` / `platform_app_ro` — the bare `app_rw` names are ambiguous in a shared database and are renamed for that reason. Third, add the assertion that fails if **either namespace** has zero `ci_*` views defined, so the *absence* of the suite is itself detectable — which is exactly the failure mode the prefix change would otherwise create silently.

**Nine further CI tests land with them, and all nine must exist *before* the things they guard do.** A test written after the thing it guards is a test written to pass. They are: `test_version_tables_are_distinct`; `test_agentcore_boots_with_foreign_tables` (provision a scratch database, run AgentCore's lineage to head, create `helix_probe`, `platform_probe` and `alembic_version_helix`, assert `command.check()` does **not** raise); `test_autogenerate_emits_no_foreign_drop` (the one that catches a filter regression before somebody runs the generated script — the quiet failure mode); `test_metadata_registries_are_disjoint`; `test_no_sqlmodel_in_helix_or_platform`; `test_grants_are_namespace_exclusive`; `test_no_role_is_privileged`; `test_force_rls_on_every_tenant_table`; and `test_no_foreign_data_wrapper`.

**The caveat that rides on three of those nine.** `test_grants_are_namespace_exclusive`, `test_no_role_is_privileged` and `test_force_rls_on_every_tenant_table` all assume the connecting account is not an administrator. **If AgentCore connects in production as the Azure Flexible Server admin, they pass while proving nothing** — an admin reads every table in its own database regardless of grants, and a `BYPASSRLS` account voids `FORCE ROW LEVEL SECURITY` while every policy still appears to exist. Until the production account is identified, those three are statements of intent rather than proofs of isolation, and must be labelled as such. **Unknown — must be verified.**

### Sequencing — the single best judgement in this analysis, extended

**Fix the six defects and add the two columns against the 189-table pack first** — roughly two engineer-days — so there is a green, loading baseline and a working conformance suite *before* the consolidation is applied. Then apply the consolidation as a second, reviewable pass whose exit criterion is **all five `ci_*` views returning zero rows in BOTH databases** (which requires parameterising them first, and which is currently impossible). Building the consolidated model directly from prose means the first time anything loads is also the first time the tenancy contract is tested.

**Budget 8–12 engineer-days** for the baseline revision including defect fixes, missing columns, the role-key change, the partition-provisioning path, the seed bundle and a clean load-and-verify cycle. **That line item does not currently exist in the project plan.**

**One prerequisite invisible from the schema.** `app_touch_updated_at()` is defined at `00_conventions.sql:139-141` and **never attached to a single table**, and a repository-wide grep for `onupdate` across AgentCore's models returns zero. Neither product self-maintains a modification timestamp, so **neither `updated_at` may be used as a synchronisation watermark.** Any periodic consistency check between the control plane and a projection must be a **nightly full-table checksum**, not a windowed diff. Decide deliberately whether to attach the trigger in the baseline migration; do not discover this in production.

## 6.10 The headline for the client

- **189 → about 114 net-new designs across the product**, in **one database under three name prefixes**: `platform_` 51, `helix_` 64, AgentCore's unprefixed 69 at net +1 — **and then ≈182 in total once the catalogues are unified**, which the one-database ruling is what unlocked. Platform 51 → 54, Helix 64 → 61, AgentCore ~70 → ~67.
- **The line that must not be repeated: "no single database above 64."** That was the old headline and it is now false — one database holds all of them. **What replaced the guarantee is a namespace, not a server.** The boundary is per-product `GRANT`/`REVOKE` plus three Alembic `include_object` filters, and it is a decision taken with the costs written down rather than a risk that was argued away: every new table needs its revoke; the three filters are load-bearing forever, AgentCore's failing loudly at boot and the other two failing quietly in a generated script; blast radius spans all three products; and **point-in-time recovery is all-or-nothing — you cannot restore Helix to Tuesday without restoring AgentCore to Tuesday.**
- **48 was close, and it was your own paper.** Roughly 25 tables of its compression are adopted verbatim. Fourteen of its merges are reversed, each for a named, verifiable reason: a cross-org marketplace cannot live in a FORCE-RLS org table; a nullable-org breach counter cannot carry an RLS predicate; an append-only ledger cannot have a field written into it after the fact; a partial unique index and a column-privilege grant cannot exist inside JSONB; a parent cannot be folded into its children; an N-per-parent child cannot share a table with four one-per-parent siblings; and a per-credential-fetch stream cannot sit behind the advisory lock every approval must also queue behind.
- **Three of its tables get *bigger*, not smaller** — `evaluations` splits three ways, `autopilot_messages` comes back out, and `governance_dossiers` splits along its own discriminator to preserve a regulatory-compliance surface that was silently dropped.
- **`policies` and `jobs` are the two biggest wins**: eight tables and nine tables respectively collapsed into one each, and both pass every test cleanly.
- **The split cost four things and the ruling has refunded three of them.** The three foreign keys severed by the boundary are no longer severed at all, and one of them (`listing_installs.listing_id`) becomes a real enforced constraint where it was previously an unenforced cross-database reference. The `cp_org_quota` projection disappears and the scheduler gets its one query natively. `global_control_plane_allowlist` collapses from two tables to one. **The fourth cost is not refunded and must stay in the headline: `platform_jobs` and `platform_notifications` are still required**, because that was never a boundary problem — it was a service with approvals, SLAs and escalations and nothing to lease work from.
- **Two further simplifications the ruling unlocked, both genuine and both with a stated price.** The catalogues are physically unified, so fourteen foreign keys that a database boundary would have severed are real enforced constraints instead — at the cost of making a future move of Helix to its own server harder rather than easier. And the L2 projection tables are deleted, so a control-plane **service** outage now yields **exact** reads rather than stale ones — at the cost of a third grant category, RLS policies that must admit product roles, and a phased adoption because AgentCore cannot read directly until it sets a transaction-local org context.
- **The number the client should track is now per *namespace*, not per database**, because there is one database — and the thing that makes one department, one person, one model and one approval work across both products is the control plane, not the container it sits in.
- **One question still gates the honesty of every tenancy claim above.** What database account AgentCore connects as in production is unknown. If it is the Flexible Server administrator, the grant boundary does not hold and the RLS guarantee cannot be claimed. **One query answers it. Run it before Gate 3.**

---

## Decisions required

Ordered by what blocks the most. Each names a decider and the thing it gates.

**N0-series — the one-database ruling and the microservice boundary. These are decided, not open; they are listed so that every downstream decision can point at them.**

| Ref | Decision | Status | Decider | Gates |
|---|---|---|---|---|
| **N0.1** | **One PostgreSQL database, named `agentcore`, three table-name prefixes inside `public`. AgentCore's 69 tables are not renamed.** | **RULED by the client.** Not reopened here. The rename would touch 188 revisions, ~66 FK columns and six microservices for cosmetic symmetry | Client | Everything below |
| **N0.2** | **The four conditions ship together and are all CI-tested:** separate version tables · `include_object` in all three `env.py` · separate `MetaData()` with `sqlmodel` forbidden in `helix`/`platform` · per-product `GRANT`/`REVOKE` | **Mandatory. Any one missing is a production incident, not a review comment.** Conditions 2 and 3 are complementary — `include_object` does not cover `create_all`, which AgentCore calls first | Architect | The platform and Helix lineages |
| **N0.3** | **Land AgentCore's `include_object` filter alone, first, and soak it in production** before anything else in the programme starts | **Yes.** It is a pure no-op while no foreign table exists, it is the single lowest-risk highest-value change available, and without it the first boot after any `helix_` or `platform_` table exists raises `RuntimeError` and halts startup | AgentCore platform owner | Every subsequent gate |
| **N0.4** | **Reverse the catalogue split: unify into `platform_model_registry`, `platform_mcp_servers`, `platform_connections`,** each carrying both `id uuid PRIMARY KEY` and `UNIQUE (org_id, id)` | **Yes, and say plainly that the single-database decision is what unlocked it.** Fourteen enforced FKs were severed by a database boundary; none is severed by a name prefix. **Price, stated alongside every citation: it makes a future move of Helix to its own server harder, not easier** | Architect + data architect | §2, §6.6.1 rows 52–54, §6.6.2 rows 4/34/37 |
| **N0.5** | **Delete the L2 projection tables; L2 becomes a direct SQL read of `platform_` tables, above HTTP rather than below it** | **Yes.** Requires a third grant category — an explicit checked-in `SELECT`-only allow-list, CI-asserted to match exactly — and RLS policies admitting the product roles. **AgentCore is phased**: HTTP until it adopts `set_config('app.org_id', …)` | Architect | §6.6.2 H8, §6.6.3, §1.8 |
| **N0.6** | **`model-service` → `platform/services/model-service` (8001) and `mcp-service` → `platform/services/mcp-service` (8002). The other four stay. Every service keeps its port** | **Yes.** model-service on evidence — no provider-SDK fallback anywhere in AgentCore, both products need inference, and the move resolves an existing production drift; mcp-service on catalogue co-location only, with Helix adoption at P3. **Move model-service first and alone** | Architect + AgentCore platform owner | §4, `ports.yaml`, the CI gates |
| **N0.7** | **The folder move and the `__tablename__` repoint are separate commits in separate releases** | **Yes, and it is not negotiable.** The first is trivially reversible — revert the `git mv`, restore the prior Key Vault DSN value, redeploy the prior tag, and AgentCore observes nothing. The second is not. Conflating them means a failure could be either | Delivery lead | §4.1, §5 |
| **N0.8** | **Accept the cost ledger as written** — grant-and-filter boundary rather than a server boundary; every new table needs its revoke; three filters load-bearing forever; blast radius and **all-or-nothing PITR** across three products; six extensions now inside AgentCore's database | **Yes, with eyes open.** Recorded as decisions taken, never as risks mitigated. No document may present any line of this as engineered away | Architect + client risk owner | Every backup, restore and incident conversation |

| Ref | Decision | Recommendation | Decider | Gates |
|---|---|---|---|---|
| **N1** | **Which data model is the build target, now that v2.0 is in play?** | **Build against the 189-table pack as the executable baseline, apply the consolidation of §6.6 as a second reviewable pass, and re-issue v2.0 as the logical domain contract reconciled table by table.** This supersedes D1's "adopt 48 as the logical contract, build 189" only in that the consolidation is now specified rather than deferred. **Quote ≈182 physical tables, not 185 and not "no database above 64", and recount physically when the platform lineage first exists** | Architect + data architect | Every table, migration, ORM model and screen that persists anything |
| **N2** | Is the schema identifier for the product dimension `app` (values `agentcore`, `helix`), with `scope_type='product'` reserved for Context Products? | **Yes.** One word with two meanings in one schema is a defect waiting for a `WHERE` clause | Architect | All of §1 and §2 |
| **N3** | Is entitlement stored at three levels — org licence, scope usage, principal **narrowing only** — with `scope_id` on the restriction table from day one? | **Yes.** Narrowing-only makes an entitlement leak structurally impossible; `scope_id` added later is a migration against a live unique constraint and a live resolver | Architect + client platform owner | The workspace-creation form |
| **N4** | Do `platform_roles` become `UNIQUE (app, key)` with the closed eleven-value CHECK removed? | **Yes — and it blocks everything.** Five of AgentCore's seven roles are absent from the eleven, and `super_admin` means materially different things in each product. **Conditional on N5**, because removing an enforced constraint for an unenforced one is not an improvement | Client RBAC owner | The identity backfill, and therefore Phases 3–6 |
| **N5** | Publish the `role_actions` seed matrix and the `platform_policy_floors` seed as reviewed artefacts | **Yes, before any capability work.** The pack contains exactly **one** `INSERT INTO` statement in 5,383 lines. Every capability claim in this document set is currently unfalsifiable, and the floors that replace the removed CHECK are guaranteed by an empty table | Architect + client RBAC owner | N4, the seed bundle, and any install that a person can use |
| **N6** | Is `AUTH_REDIS_SECURITY_KEYS_ENABLED=true` a Gate-0 item with a production soak? | **Yes.** Both the writer and the reader early-return on the default, so token revocation is very likely inert today. **Entitlement revocation is a new guarantee this design introduces and must be sold as such**, not assumed | AgentCore platform owner | §1.8, and the enforcement half of §1 |
| **N7** | Does narrowing an entitlement or a catalogue scope ever DELETE? | **No, never.** Narrowing disables; a physical delete is a separate, later, operator-executed, ledgered act gated on a zero reference count. Saved flows carry the model id as a **string with no foreign key**, so a delete breaks agents with no database error at all | Architect + client risk owner | §1.6, §2.6 |
| **N8** | Does widening a catalogue entry's app scope always require approval, or only when it carries a credential? | **Always**, for safety. A client risk owner may want the lighter rule for credential-free entries such as guardrail definitions | Client risk owner | §2.5 |
| **N9** | Is the default delivery model **M1 Managed SaaS**, with M2 priced as an exception and M3 priced as a separate product? | **Yes.** Every licence-enforcement problem disappears in M1, and M3 removes Azure OpenAI, Entra ID, Front Door, Managed Redis, Service Bus and ClickHouse Cloud while forcing the AKS path that `TECH_STACK.md` treats as an escape hatch | Partner + delivery lead | Pricing, P-6, P-7 |
| **N10** | Is a **Seed** step added to all nine manifest cells, and is `platformctl bootstrap` added to S1 and S3? | **Yes.** Without it, install completes and every gated action denies | Delivery lead | Any install |
| **N11** | Accept that Helix Core moves from the deck's **8080** to **8100**, keeping `api.helix.internal/v1` unchanged? | **Yes.** One number for five units gives no room, and 8080 is the most-collided port on a developer machine. `HELIX_CORE_PORT` preserves 8080 if a sponsor has been shown the slide | Helix platform owner | `ports.yaml`, `infra/terraform` |
| **N12** | Are Gateway and Copilot **separate hostnames** rather than paths on the app origin? | **Yes**, and it is a security ruling with a UX cost. The host-only `access_token_ag` cookie would otherwise ride along on every MCP call from a third-party IDE and make a Gateway grant confusable with a human session | Security owner | Front Door origins, two extra certificates |
| **N13** | Does the boundary hold as stated — work products are always local, the only seam is a consumer record, and no cross-visibility is built? | **Yes, and demo T4.** Thirteen tables carry an FK onto `agent.id`; there is no honest way to project it | Product owner + client | §5, and every future "can we show X in Y" request |
| **N14** | Is the consumer grain **one per agent**, with environment and version in `installs` and version pinning expressed as a `policies` rule? | **Yes.** Per-version identity forces a new grant and a new approval on every redeploy — the regression class this programme forbids | Client platform owner | §5.6 |
| **N15** | Is `workload.retired` emitted from all three AgentCore delete paths, with a reaper and reverse attestation as backstops? | **Yes, and it is not optional.** Without it a deleted agent's still-running container keeps a valid token, an active consumer and a live grant with no signal to anyone | AgentCore platform owner | §5.6.7, T6 |
| **N16** | Are there **two hash-chained ledgers** (`platform_` and `helix_`), or must audit have exactly one? | **Two, and the ruling survives the one-database decision on re-derived grounds.** The old second leg — "must not cross a database boundary" — is withdrawn. What replaces it is Condition 4: product roles hold `SELECT` and only `SELECT` on `platform_` tables, so Helix physically cannot append to the control-plane chain and must go over HTTP, which is what fails during an outage. The volume and data-class argument is unchanged. **A new consequence needs an audit answer: the two chains now share one database, so PITR reaches both at once and they are no longer independently recoverable.** If audit insists on one chain, the answer stream is demoted to a non-chained store — **a governance change, not a schema change** | Client audit function | §6.6.4 |
| **N17** | Rotate the credentials in `scripts/keyvault_master.env` and `regions.json`, then history-rewrite before any deposit | **Immediately, in that order.** The application secret key signs HS256 tokens for any user; `git filter-repo --path` filters history, so deleting the file today does not remove it from an escrow deposit | Security owner + AgentCore platform | **Everything**, and P-8/P-9 |
| **N18** | Commit `LICENSE`, `NOTICE` and a third-party attribution report | **Before any source-bearing transaction.** No such file exists anywhere in the repository, and the Langflow lineage has been textually scrubbed while the upstream licence is absent | Counsel | Escrow, audit, source delivery |
| **N19** | Resolve the `stage` question on `concepts`, `derivation_jobs` **and `concept_embeddings`** in one written answer | **One decision, three call sites.** `concept_embeddings.stage` is HASH-partitioned ×32 with HNSW indexes per partition, so changing it after the partitions exist is a rebuild | Doc 06 owner | The Alembic baseline |
| **N20** | Re-target the five `ci_*` views from **schema** to **table-name prefix**, and parameterise both tenancy helpers on the role set | **Yes, and it is now urgent rather than merely important.** As shipped they filter `n.nspname = 'helix'`; under one database there is no `helix` schema, so **every view returns zero rows and the suite passes while inspecting nothing.** A vacuously green conformance suite is more dangerous than an absent one. Filter `n.nspname='public' AND relname LIKE 'helix\_%'`, ship a `platform_` sibling of each, and add the assertion that fails when either namespace has zero `ci_*` views | Data engineering | The consolidation's exit criterion |
| **N21** | **Land all nine namespace CI tests before the objects they guard exist** — `test_version_tables_are_distinct`, `test_agentcore_boots_with_foreign_tables`, `test_autogenerate_emits_no_foreign_drop`, `test_metadata_registries_are_disjoint`, `test_no_sqlmodel_in_helix_or_platform`, `test_grants_are_namespace_exclusive`, `test_no_role_is_privileged`, `test_force_rls_on_every_tenant_table`, `test_no_foreign_data_wrapper` | **Yes.** A test written after the thing it guards is a test written to pass. `test_autogenerate_emits_no_foreign_drop` is the one that matters most, because the Helix and platform filter failures are **quiet** — a `drop_table` in a generated script — while AgentCore's is loud | Data engineering | Every lineage |
| **N22** | **Confirm the three advisory lock ids and check them in** — AgentCore 112233 (verified at `alembic/env.py:95`, do not change), platform 770311, Helix **880412 (proposed, verified against nothing)** | **Confirm before Gate 3.** `pg_advisory_xact_lock` keys are per-database. Under three databases a collision was harmless; under one it silently blocks another product's deploy for `lock_timeout` and then fails it | Data engineering | Concurrent deploys across the three lineages |
| **N23** | **Do `package` and `product_release` stay AgentCore-owned, or become `platform_package` / `platform_product_release`?** | **Grant a documented, test-asserted exception now; move to `platform_` at P1.** Six writers call `sync_packages_to_db()` at startup; under per-product grants a moved service loses the write and **fails silently**, because the call is wrapped in `try/except` so the service still boots. A silent stop is the worst kind. Moving also collapses six identical `package_inventory.py` copies into one | AgentCore platform owner | §4.4, §6.6.3, the two folder moves |
| **N24** | **Do the moved services keep the AgentCore subnet, or move to the Platform subnet?** | **Keep the AgentCore subnet at the moment of the move**, so the move genuinely changes nothing observable, and open the three new Helix→8001/8005 flows explicitly. Moving them into the Platform subnet would require punching holes in exactly the NSG whose narrowness is a security ruling | Security owner + platform owner | §4.8, `infra/terraform` |
| **N25** | **Is the `platform_` `SELECT` allow-list granted to product roles one list, or one per product?** | **Per product.** One list is simpler; per-product is tighter, and CI must assert whichever is chosen equals the checked-in list exactly | Architect | §6.6.2 H8 consequence 1 |
| **N26** | **The database name on a greenfield install.** The shared database is `agentcore` for the existing estate; a Helix-only sale has no legacy database to inherit that name | **A deployment variable defaulting to the same literal**, so one chart serves every scenario. **Do not rename the existing production database** — the rename buys a nicer noun for every connection string, Key Vault secret and pipeline variable in the estate | Delivery lead | The Helix-only manifest |

---

## Open questions

Things that genuinely cannot be answered from the artefacts on this machine. Each names what would answer it.

**BLOCKING — answer this before anything that asserts tenancy ships:**

0. **What database account does AgentCore connect as in production?** If it is the Azure Flexible Server administrator, Condition 4 does not hold: an administrative account with `CREATEROLE` can grant itself membership of `helix_owner` and read everything in the database, and a `BYPASSRLS` or superuser account voids `FORCE ROW LEVEL SECURITY` on every `helix_` and `platform_` table while every policy still appears in `pg_policies`. **Under three databases this was survivable — an administrator on `agentcore` was still outside `helix`. Under one database it is not.** The decision has converted a latent concern into a live gate. The only checked-in evidence points the wrong way: `scripts/keyvault_master.env:6` gives `postgresql+psycopg://postgres:***@localhost:5432/agentcore` — username `postgres`, the superuser. That is a localhost value and may not be the production string, but it is the only artefact in the repository. Answered by one query, not by inference:

    ```sql
    SELECT r.rolname, r.rolsuper, r.rolbypassrls, r.rolcreaterole, r.rolcreatedb,
           pg_has_role(r.rolname, 'azure_pg_admin', 'member') AS is_azure_pg_admin
    FROM pg_roles r WHERE r.rolname = current_user;
    ```

    **Remediation if the answer is what the evidence suggests:** create `agentcore_app` as `LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEROLE NOCREATEDB`, transfer ownership of the 69 existing tables to it, and repoint the connection string. It necessarily holds `CREATE ON SCHEMA public`, because AgentCore runs `create_all` and `alembic upgrade heads` from inside the request-serving process — but that is contained, since an owner is exempt only from policies on tables *it* owns and every `helix_`/`platform_` table is owned elsewhere and carries `FORCE`. The residual hole is that `agentcore_app` could create a table *named* `helix_something` and confuse the filters; close it with a `ddl_command_end` event trigger on `CREATE TABLE` that rejects a prefixed name created by the wrong role. **That event trigger is the one place where the boundary regains a structural enforcement mechanism, and it guards namespace ownership rather than reads.**

0b. **Does AgentCore's runtime role own the 69 existing tables, or is ownership held by a separate account?** Determines whether the ownership transfer above is needed and how large it is.

0c. **What is the Flexible Server tier and its configured `max_connections`?** The connection budget is now shared across one server by AgentCore's pool (20 + 30 overflow per worker × `(cpu_count()*2)+1` workers), the control plane and five Helix services. It cannot be sized without this, and Burstable would additionally disable the built-in PgBouncer. **No number is invented anywhere in this document.**

**Unresolved by design, flagged in the body:**

1. **The I2 cascade transaction (§1.6, UNRESOLVED 1).** Does the entitlement narrowing cascade run in one transaction with the binding revocations — in which case a large subtree could hold a long transaction — or in two, in which case a mid-batch raise from last-admin protection leaves the entitlement committed and the bindings half-revoked? The right answer is almost certainly one atomic transaction with I5 as the pre-check, but it needs a measurement of realistic subtree size against real tenancy data first. **Do not build the cascade until that measurement exists.**
2. **The unified RAG service (§4.4, UNRESOLVED 2).** Both service clients *prefer* `rag_service_url` and `settings/base.py` marks the per-service URLs legacy, yet there is no `rag-service` directory, Dockerfile or port. Either it is deployed from an artefact outside this repository — making `ports.yaml` structurally incomplete — or the preferred code path is dead. **Answered only by reading the deployed Azure Container Apps configuration.**
3. **What actually runs AgentCore's monolith on 7860 in production (UNRESOLVED 3).** No Dockerfile exists. The only `uvicorn.run` binds `127.0.0.1` with `reload=True` inside `if __name__ == "__main__"` — a development default, not a production specification, with the worker count silently disabled. The image, its `CMD` and its worker count are **unknown and must be verified** before P-1 is written. The same applies to the front-end nginx container.
4. **Whether AgentCore's provenance permits redistribution at all (UNRESOLVED 4).** The repository has no `LICENSE`, no `NOTICE`, no `license` field in either manifest, and zero remaining textual Langflow references. This is not a question an architect can answer. **Counsel must.**

**Product and commercial:**

5. Can a person hold different entitlements in two workspaces of one org — Helix-only in one, both in another? The design now supports it via `scope_id`, but the UX assumes it is rare. If it is common, the person-level control needs a different shape.
6. Is per-app seat counting contractually required? `seat_ceiling` is specified and nothing enforces it. Enforcement needs a decision on the behaviour at the ceiling — hard reject the binding, or allow and alert.
7. When a workspace is created, is the binding-template default `both`, `helix_only` or `agentcore_only`? **A business decision, not a technical one**, and it decides whether Aman gets a Helix principal at all in step 2 of §5.7.
8. Does PwC broker Azure OpenAI capacity for BYO-cloud customers, or do they bring their own? The difference between a hard commercial dependency and none, and it materially changes S2/S3 pricing.
9. Is an escrow agent already contracted, and what are the agreed release triggers?
10. Will the support contract be scoped to unit digests in a named `platform_release_bundles` row? That is the mechanism that makes "unsupported because you modified it" provable rather than arguable.
11. Is the Front Door SKU Premium (Private Link origin, ~$330/month) or Standard? Standard cannot keep the three public units off the public internet at the origin side. **A cost decision with a security consequence, made nowhere in the pack.**
12. Is M3 genuinely in commercial scope, or should it be declined? Deck slide 1 commits to it; the prerequisite footprint is a different product.

**Technical, answerable only against a live system:**

13. **Is the trace backend ours or the customer's prerequisite?** No manifest cell deploys one, yet §5.7 step 7 makes the two-audit-trail split a permanent architectural commitment and the repository has a `langfuse/` directory. Self-hosted Langfuse needs its own Postgres, ClickHouse, Redis and blob storage — a materially different S3 footprint either way.
14. What is the count of existing `model_registry` rows whose `id` appears in `agent.data` JSON? This decides whether the narrowing impact check is a footnote or a migration project, and it can only be measured against a production restore.
15. Should catalogue rows created before the control plane existed (`org_id IS NULL`) be visible to root during the transition? `_can_access_model` returns False on `not row.org_id` **before** any role logic, but the root short-circuit sits **above** that line — so NULL-org rows **are** fully visible to root today. The count, and how many were created by a root user, must be measured before the backfill is scheduled.
16. **Is `ltree` permitted via the `azure.extensions` allowlist, and is the deployed pgvector ≥ 0.8?** *Revised: this was "in both the `helix` and `platform` databases". There is one database, so it is now **one** `CREATE EXTENSION` pass for all six — `pgcrypto`, `citext`, `ltree`, `vector`, `btree_gin`, `pg_trgm` — which is a genuine simplification.* **And a genuine cost that must travel with it: those six extensions now live inside AgentCore's own database, which today installs zero extensions.** The change-advisory conversation is materially different from the one already filed, because the blast radius of an extension problem now includes a live production system. Long lead time; file it early.

16b. **Which provider adapters must model-service gain for Helix?** Helix's `model_registry_entries` provider CHECK admits `bedrock`, `mistral` and `self_hosted`, none of which model-service implements today; the overlap with its eight existing adapters is five of seven. `self_hosted` in particular pairs with a `gateway_agent_id` column for on-premise GPU. **Is that P1 or P3?** It sizes the work the folder move does *not* do.

16c. **Does the Helix Gateway consume MCP servers as a client, or only expose an MCP endpoint?** It does both, and they are entirely different software — the Gateway's `/mcp` is a *server* surface for which mcp-service contains no code at all, while the inbound MCP Server Catalogue is a P3 client requirement. **What is unresolved is whether `platform_mcp_servers` genuinely serves two consumers or one**, which is the whole case for the mcp-service move. Not answerable from the schema, because the table is a governance registry either way.

16d. **Does Helix's MCP Server Catalogue require Streamable HTTP at P3, or will SSE and STDIO suffice?** `mcp_clients/session_manager.py:191–196` accepts `stdio` and `sse` and raises `ValueError` on anything else, while the MCP ecosystem has moved to Streamable HTTP. An inbound catalogue of *external* servers will meet Streamable-HTTP servers. That plus `manifest_hash` pinning are the two preconditions of Helix adoption, and together they size the mcp-service work.

16e. **Under one database, does `backend_service_api_key`'s blast radius now extend past AgentCore?** It resolves at step 3 of the *generic* `get_current_user` to a non-persisted `is_superuser=True, role="root"` user with no `org_id`, so it is root on every authenticated AgentCore endpoint. **Whether that reaches `platform_` or `helix_` rows depends entirely on what database role the process holds** — which is open question 0. Trace it before the microservice boundary is called settled.
17. Should `app_touch_updated_at()` be attached in the baseline migration? It is defined and attached to nothing, and neither product self-maintains `updated_at`, so it can never be a synchronisation watermark either way. **The decision must be deliberate, not discovered.**
18. Confirm the per-tenant volumes the consolidation is sized against — 10⁶–10⁷ concepts and edges, ~10⁷ embeddings, 10⁸–10⁹ change events/year, 10⁹+ gateway requests/year. **Three JSONB rulings flip if the real numbers are two orders of magnitude lower.**
19. Is `pinecone-service` (8003) plus `graph-rag-service` (8004) being consolidated? See open question 2; if they merge, one port frees up.
20. Does the Sandbox run on ACA Dynamic Sessions or as an ordinary container? If Dynamic Sessions, it is not an app with a port at all and row 13 of the port map collapses to a session-pool resource. **Decide before `infra/terraform` is written.**
21. Does PwC's network team accept a seven-subnet VNet, and is `10.20.0.0/16` free in the PwC estate? The deck's four subnets are "representative" by its own caption; three were added here without review by anyone with authority over the address space.
22. **Which of the three physical schema copies is the team actually editing?** Three divergent copies exist on one machine (191 tables, 189, 189). Only one can be the source of truth; the other two should be deleted or clearly marked superseded before someone fixes a defect in the wrong file.
23. Is cross-org consumption ever permitted — an AgentCore agent in org A consuming a Helix product in org B? `consumption_grants.cross_org_grant_id` and the synthetic non-loginable service-account pattern exist in the pack. **Scoped out of v1 here.**
24. Test-stage auto-resume: what is the per-workspace default when the consumer is an AgentCore agent — auto-resume for developer velocity, or re-approve for control? Internal Test grants may auto-resume; cross-org Test grants must not.
25. Does retaining a consumer record naming a deleted workload satisfy the org's retention schedule? Confirm with legal before §5.6.7's orphaning behaviour ships.

**Added by the one-database ruling and the microservice boundary:**

26. **How many `model_registry` rows currently have `org_id IS NULL`?** `services/database/models/model_registry/model.py:63` declares it nullable, and the composite `UNIQUE (org_id, id)` that Helix's foreign keys require cannot be satisfied by a NULL-org row. The `NOT NULL` change is a hard precondition of the catalogue phase. **This decides whether it is a formality or a data-cleanup exercise with a business decision attached** — which org do orphaned rows belong to? Measurable only against a production restore.

27. **Does the unified `platform_model_registry` carry the scalar `environment` column, the `environments` array, or both?** Both exist in AgentCore today, added by separate revisions. **This must be ruled before the backfill, not during it.** The related and already-proven defect: the backend declares `ModelEnvironment` as `{uat, prod}` defaulting `uat` while model-service declares `{test, uat, prod}` defaulting **`test`** — two definitions of one table, disagreeing on a default, in production now. The unified column takes the superset.

28. **Does AgentCore consume `connector_catalogue` rows anywhere that assumes the AgentCore column shape rather than the richer Helix shape?** The unified `platform_connections` takes the Helix shape, so the reverse-direction shadow trigger must be able to project every column AgentCore actually reads. Answerable by grep plus a read of the handlers; not yet done.

29. **Is guardrails-service on the AgentCore hot path today?** Already listed as an operational unknown in 07. If it is, the Doc 17 tiering is a latency change and not only a schema change, and it also decides whether Helix can share the same deployment at P2.

30. **Is the AgentCore `guardrail_catalogue` intended to stay AgentCore-owned permanently, or become a platform catalogue eventually?** This design rules it stays, which is what keeps guardrails-service in AgentCore. **A later change of mind reopens the guardrails-service placement**, so record the ruling rather than letting it be assumed.

31. **Who owns the migration of the three `model_registry` SQLModel classes into one, and when does it land relative to the folder move?** The design sequences it strictly after, and the owner is unnamed. Related and mandatory regardless of placement: **guardrails-service must stop reading `model_registry` directly and call `GET /v1/registry/models/{id}/config` on model-service *before* the table is renamed, not after** — otherwise the rename breaks it. That single change also deletes one of the three drifting classes.

32. **Is the region-gateway multi-region topology — India hub, Saudi Arabia and Egypt spokes — live in production today, or aspirational?** It changes the urgency of retiring the synthetic root superuser rather than the decision to retire it.

33. **Does the shared-code duplication get consolidated, and when?** Verified by content hash across the six services: `package` exists in **six** identical copies (the monolith plus all five database-backed services, sixteen columns each); `app/utils/crypto.py` has **four distinct variants across five services**; `app/utils/key_vault.py` has **five distinct variants across five services**, no two alike; and `app/services/rate_limiter.py` is vendored verbatim into two services **behind a header comment warning that divergence would break the shared Redis bucket — and it has already diverged by 28 lines.** Six copies that agree today are six copies that will disagree eventually. All of it belongs in `shared/`, and the folder move is the natural moment to start.





