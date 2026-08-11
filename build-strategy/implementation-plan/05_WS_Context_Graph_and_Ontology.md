# Workstream GRAPH · The Context Graph, Ontology and Trust Layer

**Prefix `GRAPH` · Owner PRANJAL (lead), with a separable trust sub-track proposed for ATHER · Sprints 1–3**

**The graph is the product.** Everything else in Context Helix is logistics — Connect moves bits, Pulse keeps them fresh, the Gateway serves them — but the reason an agent's answer is *right* is the web of typed meaning in between. This workstream builds that web.

**This document is a rewrite, not an edit.** Google shipped **Open Knowledge Format v0.2** on 23 July 2026, and v0.2 makes provenance, trust, freshness, lifecycle and — critically — **attestation** first-class. The earlier draft of this workstream treated OKF as a file format for concepts. That is now the smaller half of the story. Task IDs are renumbered from the earlier draft because the trust layer is genuinely new scope, not a reshuffle.

---

## 0 · What changed, and why

OKF v0.2 §1 states the problem better than we had:

> *Increasingly, a knowledge corpus is not authored once and then read: it is continuously written and maintained by agents. When most concepts are machine-generated, a consumer needs answers that a plain markdown-plus-frontmatter convention does not make first-class:*
> 1. *What was this created from, and how was it verified?* (**provenance**)
> 2. *How much should I trust it?* (**trust**)
> 3. *Is it still true?* (**freshness**)
> 4. *Is it the current version?* (**lifecycle**)
> 5. *Was this number produced the way we said it must be?* (**attestation**)

We had partial answers to four of those and **no answer at all to the fifth**. That gap is worth stating plainly, because it is the difference between a demo and a product an auditor accepts:

> Helix today can say: *"here is the answer, here is the query that produced it, here are the citations."*
>
> It cannot say: *"and I can prove the query that actually ran is the sanctioned one, not something the model improvised."*
>
> **A citation attached to improvised SQL is not evidence. It is decoration.**

Attested Computation closes that. This workstream now builds it — tasks GRAPH-08 through GRAPH-11.

---

## 1 · Coverage cross-check against OKF v0.2

Every field family in the published specification, against what the platform had. The ⚠️ and ❌ rows are the work this rewrite adds.

| OKF v0.2 (spec §) | What it is | Helix as previously designed | Verdict |
|---|---|---|---|
| `type` — required (§4.1) | The kind of concept | Type registry with required frontmatter, allowed relationships, review policy | ✅ **Ahead of the spec** |
| Links between concepts (§6.1) | Markdown links, **untyped** | Seven typed edge families | ✅ **Ahead** — see §1.1 |
| `sources` (§5.1) | Materials a concept derives from | `grounded_in` edges | ⚠️ **Partial** — we have the edge, not the entry shape |
| `sources[].author` · `usage_count` · `last_modified` · `usage_window` (§5.1) | Per-source credibility signals | Nothing equivalent | ❌ **Gap** → GRAPH-06 |
| Per-claim footnote attribution (§5.1) | `[^source-id]` keyed to `sources[].id` | Citations are per-answer, not per-claim | ❌ **Gap** → GRAPH-06 |
| `generated: {by, at}` (§5.2) | Who wrote the current content | Dual attribution *"Maya (via Autopilot)"* exists, not in this shape | ⚠️ **Reshape** → GRAPH-06 |
| `verified: [{by, at}]` (§5.2) | Who **confirmed** it — a list, independent of `generated` | Certification ladder | ⚠️ **Mismatch** → GRAPH-07 |
| Trust tiers (§5.3) | **Derived** from `verified`, keyed on the `human:` prefix | Certification state **stored** | ⚠️ **Reshape** → GRAPH-07 |
| Actor convention (§7) | `<producer>/<version>` · `human:<id>` · `process:<id>` | Not specified | ❌ **Gap** → GRAPH-07 |
| `status` (§5.4) | draft \| stable \| deprecated | draft \| active \| retired | ⚠️ **Vocabulary mismatch** → GRAPH-06 |
| `stale_after` (§5.5) | Absolute date on the **concept** | Expiry on the **certification** | ⚠️ **Both needed** → GRAPH-06 |
| **`Attested Computation`** (§10) | Sanctioned computation as its own concept | `governed_logic` holds SQL templates | ❌ **Major gap** → GRAPH-08 |
| `runtime` / `parameters` (§10.2) | The typed, parameter-only surface | Templates exist; the parameter contract does not | ❌ **Gap** → GRAPH-08 |
| `executor` + `receipt` (§10.2) | How it runs; what evidence a run must return | Nothing | ❌ **Gap** → GRAPH-09 |
| `attester` (§10.2) | **Deterministic, no-LLM** code that judges a receipt | Nothing | ❌ **Gap** → GRAPH-10 |
| The gate (§10.5 step 6) | *Refuse to display a failing attestation* | Nothing | ❌ **Gap** → GRAPH-11 |
| `index.md` / `log.md` (§8, §9) | Progressive disclosure; update history | Partial | ⚠️ → GRAPH-05 |
| `okf_version: "0.2"` (§12) | Declared in bundle-root `index.md` | Not specified | ❌ **Gap** → GRAPH-05 |
| Permissive conformance (§11) | Never reject for missing optional fields | Not specified | ❌ **Gap** → GRAPH-05 |
| **`not:`** — the anti-definition | Not in the spec; **present in the reference bundle** | `Anti-Pattern` exists as a separate type | ⚠️ **Adopt inline** → GRAPH-03 |

### 1.1 · What Helix has that OKF does not — and why the export is one-way

The spec is explicit (§6.1): *"A link from concept A to concept B asserts a relationship. The specific kind … is conveyed by the surrounding prose, not by the link itself. Consumers that build a graph view typically treat all links as directed edges of an **untyped** relationship."*

So the seven edge families — the layer that gives lineage, join planning, blast radius, version selection and contradiction detection — **flatten to "related" on the way out.** `supersedes`, `governs` and `authoritative_for` all become the same thing.

> **An OKF export is a faithful snapshot of *meaning* and a lossy export of *reasoning*.** A re-import cannot rebuild the walk.

Therefore: **OKF v0.2 is the interchange format; the Helix edge table remains the system of record.** Round-trip is documented as one-way for edge semantics until a typed-edge extension exists. Google shipping a trust layer makes conformance *more* worthwhile, not less — but it does not make OKF our storage model.

---

## 2 · The gap nobody has closed: read authority is not act authority

A separate finding, from outside the OKF work, and the most consequential thing in this document.

The industry framing is converging on governed context, an **authorization boundary**, then actions:

```
  SOURCES              GOVERNED CONTEXT            ┃ POLICY ┃        ACTIONS
  unstructured  ──▶    permission-aware retrieval  ┃ CHECK  ┃  ──▶   send message
  inputs               source provenance           ┃        ┃        update record
                       summary · decision          ┃  only  ┃        assign task
                       task extraction             ┃allowed ┃        trigger workflow
                                                   ┃through ┃
```

> *"Permission to read a channel should not automatically become permission to send a customer message, change a record or trigger an external workflow. Every transition from context to action needs provenance, policy and an accountable owner."*

**In the combined product, that boundary is the seam between Helix and AgentCore.** Helix is read-only by construction — it has no write path to any source system. AgentCore acts. The architecture already places the boundary correctly. **What is missing is that nothing states or enforces the rule at the crossing.**

The failure mode is concrete. An AgentCore agent holds a Helix grant. It asks *"is customer X eligible for a refund?"* and receives a governed, cited, attested **yes**. It then issues the refund.

The *decision* was governed. The *action* was not. The grant authorised a read and nothing more — but no component checked, because none was asked to.

**Three rules this workstream asserts:**

1. **A Helix consumption grant confers read authority only.** It never implies authority to write, send, trigger or transact anywhere.
2. **Every action taken on the strength of a governed answer carries its own authorisation, its own accountable owner, and a ledger entry linking back to the answer that informed it.** The answer's ledger reference becomes the action's provenance.
3. **The two ledger entries stay distinct.** Helix records *what it said*; AgentCore records *what it did*. Joined by reference, never merged — "we answered a question" and "we moved money" are different classes of event.

> **Cross-track:** this is a **GATE** obligation, not a GRAPH one. It is recorded here because the graph produces the governed answer, and because it was found during this rewrite. **It is not in GATE's task list and needs an owner before Sprint 3.**

---

## 3 · Task register

| Task | Title | Owner | Sprint | Days | Depends on |
|---|---|---|---|---|---|
| **GRAPH-01** | Concepts and edges — schema, two clocks, indexes | Pranjal | 1 | 1.5 | FND-03 |
| **GRAPH-02** | The typed edge vocabulary — seven families | Pranjal | 1 | 0.75 | GRAPH-01 |
| **GRAPH-03** | Type registry, constraints and the anti-definition | Pranjal | 1 | 1.5 | GRAPH-01 · PLAT-07 |
| **GRAPH-04** | Graph API v0 — the only way anyone reads the graph | Pranjal | 1 | 1.5 | GRAPH-02 |
| **GRAPH-05** | OKF v0.2 reader, writer and conformance | **Ather** | 1 | 1.25 | GRAPH-01 |
| **GRAPH-06** | Trust families — `sources`, `generated`, `status`, `stale_after` | **Ather** | 1 | 1.0 | GRAPH-05 |
| **GRAPH-07** | Actors, `verified`, and derived trust tiers | **Ather** | 1 | 0.5 | GRAPH-06 |
| **GRAPH-08** | Attested Computation — the concept type and contract | **Ather** | 2 | 1.0 | GRAPH-06 · GRAPH-03 |
| **GRAPH-09** | Executors and the receipt contract | **Ather** | 2 | 1.25 | GRAPH-08 |
| **GRAPH-10** | The attester harness — deterministic, sandboxed, no LLM | **Ather** | 2 | 1.5 | GRAPH-09 |
| **GRAPH-11** | The display gate — refuse a failing attestation | **Ather** | 2 | 0.75 | GRAPH-10 |
| **GRAPH-12** | Staged compile · EXTRACT — namespaced sub-ontologies | Pranjal | 1 | 1.5 | GRAPH-03 · CONN-01 |
| **GRAPH-13** | The Reconciliation Agent — matchers and evidence | Pranjal | 1 | 2.0 | GRAPH-12 |
| **GRAPH-14** | The conflict taxonomy and proposal lifecycle | Pranjal | 2 | 1.0 | GRAPH-13 |
| **GRAPH-15** | Mediation, `authoritative_for`, drift registration | Pranjal | 2 | 1.25 | GRAPH-14 · PLAT-07 |
| **GRAPH-16** | The constraint layer — advisory in Lake, blocking at gate | Pranjal | 2 | 1.0 | GRAPH-03 |
| **GRAPH-17** | Inference rules — propose-only, permanently | Pranjal | 3 | 1.25 | GRAPH-04 |
| **GRAPH-18** | The OKF engine port from the prototype | **Ather** | 1 | 1.0 | GRAPH-05 |
| **GRAPH-19** | Graph screens — capability group F, 14 screens | **Aman** | 2 | 2.5 | GRAPH-04 · FE-02 |
| **GRAPH-21** | The seed strategy — lexical-first, glossary expansion, vector as measured fallback | Pranjal | 1 | 1.25 | GRAPH-04 |
| **GRAPH-20** | Persona smoke matrix and conformance suite | Pranjal | 3 | 1.0 | all |
| | | | | **26.25** | |

### 3.1 · Budget arithmetic, stated rather than absorbed

**Demand 25.0 engineer-days. Pranjal's Sprint 1 capacity is 10.0.** That is 150% over — worse than the earlier draft's 16.75, because the trust layer is genuinely new work.

**The workstream does not fit one developer**, and no estimate-shaving changes that. Three transfers close it:

**Transfer 1 — the trust sub-track to ATHER (7.5 days: GRAPH-05, 06, 07, 08, 09, 10, 11, 18).**
Not load-shedding — the correct shape. The trust layer is unusually *separable*: frontmatter families, a receipt contract and a deterministic attester, behind a clean interface, **with an externally published specification to build against**. Almost no coupling to graph internals. For a new joiner pairing rather than leading, a well-specified sub-track with a published spec is the best possible first month.

**Transfer 2 — the 14 graph screens to AMAN (2.5 days, Sprint 2).**
Atlas *is* the curation surface, the graph screens *are* curation screens, and both mount the same concept editor, review-queue row and proposal card. One track is cheaper than two.

**Transfer 3 — inference and the smoke matrix to Sprint 3 (2.25 days).**
Both are P2 by design; neither blocks the 4 September demo.

**After the transfers:** Pranjal 9.75 (S1) · 3.25 (S2) · 2.25 (S3) — Ather 3.75 (S1) · 4.5 (S2) — Aman +2.5 (S2).

**If refused:** Sprint 1 delivers the semantic core, **group F ships zero screens** — the demo has a graph API and no graph page — and the trust layer is not built at all this window, meaning we ship a context platform that cannot answer OKF's fifth question.

---

## 4 · The tasks

---

### GRAPH-01 · Concepts and edges — schema, two clocks, indexes

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 1 · 10–21 Aug |
| **Effort** | 1.5 engineer-days |
| **Depends on** | FND-03 (database foundation, `alembic_version_helix`, advisory lock 880412) |
| **Blocks** | all GRAPH · ATLAS-01 · LIFE-05 · GATE-04 |
| **Screens** | backend only |
| **Tables** | `helix_concepts`, `helix_edges` |

The two tables the product rests on. A traversal is a pair of indexed reads — there is no graph engine, and this is where that claim is earned or lost. Bitemporal columns land here even though ATLAS owns their semantics, because retro-fitting time to a live table is expensive.

**Subtasks**

- **GRAPH-01.1** — `helix_concepts`
  - GRAPH-01.1.a — Core: `id uuid`, `org_id uuid NOT NULL`, `lake_id uuid NOT NULL`, `concept_key text NOT NULL` (the OKF Concept ID — bundle-relative path minus `.md`), `type text NOT NULL`, `title`, `description`, `resource`, `body text`, `frontmatter jsonb`
  - GRAPH-01.1.b — Two clocks: `effective_from/to` (valid time), `recorded_from/to` (record time). **Superseded rows retained, never overwritten**
  - GRAPH-01.1.c — Governance: `data_class` (content \| operational_metadata), `sensitivity` (public \| internal \| confidential \| pii)
  - GRAPH-01.1.d — `UNIQUE (org_id, lake_id, concept_key, recorded_from)` — one row per revision
  - GRAPH-01.1.e — `UNIQUE (org_id, id)` so a cross-tenant foreign key cannot be expressed
- **GRAPH-01.2** — `helix_edges`
  - GRAPH-01.2.a — `id`, `org_id`, `lake_id`, `from_concept_id`, `to_concept_id`, `edge_type`, `family`, `properties jsonb`
  - GRAPH-01.2.b — The same two clocks, same retention rule
  - GRAPH-01.2.c — `inferred_by text NULL`, `proposal_state` (proposed \| accepted \| rejected) — an inferred edge is **never active until accepted**
  - GRAPH-01.2.d — Composite FKs on `(org_id, from_concept_id)` and `(org_id, to_concept_id)`
- **GRAPH-01.3** — Indexes, each justified against a named query
  - GRAPH-01.3.a — `(org_id, lake_id, from_concept_id) WHERE recorded_to IS NULL` — the forward hop, hottest path in the product
  - GRAPH-01.3.b — `(org_id, lake_id, to_concept_id) WHERE recorded_to IS NULL` — the reverse hop, for blast radius
  - GRAPH-01.3.c — `(org_id, lake_id, type)` — type-filtered listing
  - GRAPH-01.3.d — `(org_id, lake_id, recorded_from, recorded_to)` — the record-time filter a frozen version applies to every traversal
  - GRAPH-01.3.e — GIN on `frontmatter` — trust-family queries without a column per field
  - GRAPH-01.3.f — Full-text on `title || description || body` — the seed search
- **GRAPH-01.4** — Tenancy
  - GRAPH-01.4.a — `ENABLE` **and** `FORCE ROW LEVEL SECURITY` on both
  - GRAPH-01.4.b — Policy `USING (org_id = helix_current_org())`, **fail-closed** — missing tenant context raises, never returns zero rows
  - GRAPH-01.4.c — Grants to `helix_app` only; no grant to any AgentCore role

**Acceptance criteria**
- A two-hop traversal over 100,000 edges returns under 50 ms p95, via index scan, no sequential scan.
- Editing a concept creates a new row and closes the previous `recorded_to`; the previous row is still readable.
- Connecting as `agentcore_app` and selecting from `helix_concepts` fails on permissions.
- With no tenant context, any select raises rather than returning empty.

**Smoke tests**
```bash
pytest helix/core/tests/graph/test_schema.py -v
psql -c "EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM helix_edges
         WHERE org_id=$1 AND lake_id=$2 AND from_concept_id = ANY($3) AND recorded_to IS NULL;"
# PASS: Index Scan, never Seq Scan; < 25ms per hop
```

**Done when** — a developer can edit a concept and still read the original version as it stood before the edit.

---

### GRAPH-02 · The typed edge vocabulary — seven families

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 1 · 10–21 Aug |
| **Effort** | 0.75 engineer-days |
| **Depends on** | GRAPH-01 |
| **Blocks** | GRAPH-04 · GRAPH-16 · ATLAS-13 · LIFE-08 |
| **Tables** | `helix_edge_types` |

The arrows are the product. This makes relationship kinds first-class and machine-actionable — exactly what OKF's untyped links cannot do.

**Subtasks**

- **GRAPH-02.1** — Register the seven families
  - GRAPH-02.1.a — **Grounding**: `grounded_in`, `derived_from`, `measures` → lineage, citation precision
  - GRAPH-02.1.b — **Structure**: `joins_via`, `part_of`, `instance_of` → SQL planning, rollups
  - GRAPH-02.1.c — **Governance**: `governs`, `constrains`, `mitigates`, `owned_by` → compliance mapping, blast radius
  - GRAPH-02.1.d — **Time**: `supersedes` → version selection
  - GRAPH-02.1.e — **Quality**: `contradicts`, `duplicates`, `exemplifies` → contradiction and dedup detection
  - GRAPH-02.1.f — **Expertise**: `invokes`, `diagnoses`, `applies_to`, `serves` → Skills attached to entities, metrics, personas
  - GRAPH-02.1.g — **Consumption**: `surfaced_by`, `consumed_by`, `feeds` → reverse impact to dashboards, agents, products
- **GRAPH-02.2** — Per-type declaration: directionality, permitted source/target types, cardinality, inferable or not
- **GRAPH-02.3** — Consumption-family edges are **automatic and propose-only** — from the Consumer Registry and Gateway citation logs, landing for confirmation, never hand-drawn
- **GRAPH-02.4** — Migrate existing untyped links, emitting an unmapped-link report rather than a silent default

**Acceptance criteria**
- An edge with an unregistered type is rejected, and the error names the valid types for that source/target pair.
- A `governs` edge from Metric → Business Rule is rejected; the direction is Rule → Metric.
- Every consumption-family edge is created `proposed`.

**Smoke tests**
```bash
pytest helix/core/tests/graph/test_edge_vocabulary.py -v
# PASS: 7 families; direction violations rejected; consumption edges propose-only
```

**Done when** — a developer cannot create a relationship the vocabulary forbids, and the error says what they may create instead.

---

### GRAPH-03 · Type registry, constraints and the anti-definition

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 1 · 10–21 Aug |
| **Effort** | 1.5 engineer-days |
| **Depends on** | GRAPH-01 · PLAT-07 (approval engine) |
| **Blocks** | GRAPH-12 · GRAPH-16 · ATLAS-08 |
| **Tables** | `helix_type_registry`, `helix_type_registry_versions` |

Types become a governed registry, not an enum. **Ontology sprawl is the failure mode of every catalogue product ever sold**, so registering a type is an approved act.

**Subtasks**

- **GRAPH-03.1** — A type declares four things
  - GRAPH-03.1.a — `required_frontmatter`
  - GRAPH-03.1.b — `allowed_relationships` — which edge types, in which direction
  - GRAPH-03.1.c — `constraints` — validation rules (GRAPH-16 enforces)
  - GRAPH-03.1.d — `review_policy` — author, approver, certification expiry
- **GRAPH-03.2** — Built-ins: `Entity`, `Metric`, `Business Rule`, `Glossary Term`, `Document`, `Source Table`, `Anti-Pattern`, `Skill`, `Process`, `Attested Computation`, **`Few-Shot Example`**
  - GRAPH-03.2.a — **`Skill`** — capability statement, `serves[]` personas, `invokes[]` deterministic artifacts, body is a reasoning playbook. Constraint: must `invoke` ≥1 deterministic artifact **and** `serve` ≥1 persona. Markdown carries *when and why*; the bound artifact carries the deterministic *how*
  - GRAPH-03.2.b — **`Attested Computation`** — the OKF v0.2 type; contract fields in GRAPH-08
  - GRAPH-03.2.c — **`Few-Shot Example`** — a governed question/answer exemplar. Frontmatter: `question`, `expected` (the answer or the SQL), `intent`, `difficulty`, `tags`, and **`role`** — either `exemplar` (may enter a prompt) or `gate` (a release test, **never** entered into a prompt). Constraint: an example must `exemplifies` at least one concept, so it is reachable by attachment rather than by similarity alone. Governed like any other concept — verified, versioned, certified, and flagged for re-verification when the thing it exemplifies changes
  - GRAPH-03.2.d — The taxonomy that ends three-way overlap: **a Skill reasons · a Decision Rule evaluates · a Process maps**
- **GRAPH-03.3** — **The anti-definition (`not:`)** — adopted from the OKF v0.2 reference bundle, which carries it as a producer extension
  - GRAPH-03.3.a — Schema: a list of `{ term, why, instead }` on any concept
  - GRAPH-03.3.b — Worked shape, from the reference bundle's gross-margin metric: `term: "revenue minus product cost only"` · `why: "the pre-FY2026 definition … could not be reconciled to the general ledger"` · `instead: "revenue minus full COGS"`
  - GRAPH-03.3.c — **Anti-definitions are always retrieved with their concept and never ranked out** — the same invariant that protects governing rules. *"Attrition is not turnover"* is exactly the correction a model needs and similarity search discards
  - GRAPH-03.3.d — Renders in Atlas **above** the definition, not below it
- **GRAPH-03.4** — Executable Decision Rules as a registry template: `trigger` (predicates over governed metrics) · `tiers` (condition → action bands) · `exceptions` (typed references to overriding concepts) · `authority` (proposer/approver via org concepts) · `effective` dates · `invokes` / `overridden_by` so rules **compose instead of contradicting silently**
- **GRAPH-03.5** — Custom type registration through the approval engine, with an impact preview showing how many existing concepts a change would invalidate
- **GRAPH-03.6** — Registry versioning: a type change gives existing concepts a grace period — advisory in the Lake, blocking only from the **next** promotion

**Acceptance criteria**
- Registering a custom type without approval fails; with approval it succeeds and is versioned.
- A `Skill` with no `invokes` edge fails validation, naming the constraint.
- Changing required fields shows the invalidation count **before** the approver decides.
- A concept carrying `not:` returns its anti-definitions on every retrieval that returns the concept.

**Smoke tests**
```bash
pytest helix/core/tests/graph/test_type_registry.py -v
curl -s localhost:8100/v1/types -H "$AUTH" | jq '[.[] | select(.builtin)] | length'
# PASS: 10 built-ins; unapproved registration → 403
```

**Done when** — a Workspace Admin can register a type, sees what it would break before approving, and a Creator gets validation while authoring.

---

### GRAPH-04 · Graph API v0 — the only way anyone reads the graph

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 1 · 10–21 Aug |
| **Effort** | 1.5 engineer-days |
| **Depends on** | GRAPH-02 |
| **Blocks** | ATLAS-02 · ATLAS-13 · GATE-04 · LIFE-08 · GRAPH-19 |
| **Screens** | backend only |

**Nobody touches `helix_concepts` or `helix_edges` directly.** That discipline is what lets the storage engine be swapped later on measured evidence rather than replaced in a panic.

**Subtasks**

- **GRAPH-04.1** — The four primitives. **Two are bounded and two are not — the distinction is deliberate and must never be blurred**
  - GRAPH-04.1.a — `neighborhood(node, depth, edge_types[], as_of)` — **BOUNDED. Depth capped at 3**, explicit `400` above it. This is the *retrieval* primitive, and the cap exists to keep the context window small, not because the graph cannot go further. Implemented as N successive indexed `SELECT`s, one per hop
  - GRAPH-04.1.b — `paths(from, to, max_depth)` — returns the **path**, so a citation reads *"Bonus → measures → Compensation Rule v2.1"* rather than four disconnected chips
  - GRAPH-04.1.c — `impacted_by(concept)` — **UNBOUNDED transitive closure** over the grounding and consumption families, implemented as a `WITH RECURSIVE` CTE with a visited-set cycle guard and a hard node ceiling. **This one must not be capped at 3**: a real blast radius runs column → metric → rule → product → dashboard → agent, which is five hops, and stopping early reports a change as safe when it is not
  - GRAPH-04.1.d — `as_of(date)` — resolves valid time and record time independently
  - GRAPH-04.1.e — **Multi-hop is native, not bolted on.** A→B→C is `neighborhood(A, depth=2)`; *“is C reachable from A?”* is `paths(A, C)`. Neither materialises anything. **Walking a path at query time is free; asserting a new direct A→C edge as fact is inference, and inference is propose-only (GRAPH-17)** — the graph will suggest the shortcut, never draw it unasked
  - GRAPH-04.1.f — Every traversal carries a `max_nodes` ceiling and returns `truncated: true` rather than silently returning a partial answer
- **GRAPH-04.2** — **The constraint-completeness invariant**, implemented here rather than in retrieval
  - GRAPH-04.2.a — Any concept reachable by `governs` or `constrains` from a seed enters an `always_include` block
  - GRAPH-04.2.b — Any `Skill` reachable by `diagnoses` or `applies_to` likewise
  - GRAPH-04.2.c — Any `not:` anti-definition on any included concept likewise
  - GRAPH-04.2.d — **The `always_include` block is assembled before any similarity ranking, budget truncation or top-k cut, and cannot be removed by any of them.** *"Never pause payroll runs without approval"* shares no vocabulary with the question it must veto — which is precisely why attachment, not ranking, is its route in
- **GRAPH-04.3** — Publish the OpenAPI fragment on **10 August**, before implementation, so ATLAS and GATE generate clients and build against a mock rather than waiting
- **GRAPH-04.4** — Every response carries the record-time coordinate it resolved at

**Acceptance criteria**
- `neighborhood` at depth 2 over 100k edges returns under 100 ms p95.
- A seeded entity with an attached `governs` rule returns that rule **even with the result budget set to 1**.
- Depth 4 returns a 400 naming the cap.
- Two calls with different `as_of` return different versions.

**Smoke tests**
```bash
pytest helix/core/tests/graph/test_graph_api.py::test_constraint_completeness -v
# PASS: the attached rule survives budget=1 — the single most important test in this workstream
```

**Done when** — ATLAS and GATE are building against the published contract and the constraint-completeness test is green in CI.

---

### GRAPH-05 · OKF v0.2 reader, writer and conformance

| | |
|---|---|
| **Owner** | **Ather** |
| **Sprint** | 1 · 10–21 Aug |
| **Effort** | 1.25 engineer-days |
| **Depends on** | GRAPH-01 |
| **Blocks** | GRAPH-06 · GRAPH-18 |

Read and write conformant OKF v0.2 bundles. The spec is short, published and self-contained — the right first substantial task for a new joiner.

**Subtasks**

- **GRAPH-05.1** — The reader
  - GRAPH-05.1.a — Parse frontmatter and body; Concept ID is the bundle-relative path minus `.md` (§2)
  - GRAPH-05.1.b — **Permissive conformance (§11).** A concept carrying only `type` is fully conformant. MUST NOT reject for: missing optional fields · unknown `type` · unknown extra keys · broken cross-links · missing `index.md`
  - GRAPH-05.1.c — **Preserve unknown keys on round-trip** (§4.1) — never drop a producer extension
  - GRAPH-05.1.d — Resolve all three path forms (§6.2): absolute URL · bundle-relative `/…` · relative
  - GRAPH-05.1.e — v0.1 fallbacks (§13.1): legacy `timestamp` when `generated` absent; legacy `# Citations` body list when `sources` absent
- **GRAPH-05.2** — The writer
  - GRAPH-05.2.a — One file per concept, frontmatter then body
  - GRAPH-05.2.b — Favour structural markdown — headings, lists, tables, fences — over freeform prose (§4.2)
  - GRAPH-05.2.c — Conventional headings: `# Schema`, `# Examples`, `# Computation`
  - GRAPH-05.2.d — Bundle-relative links beginning `/` as the recommended form (§6.1)
- **GRAPH-05.3** — Reserved files
  - GRAPH-05.3.a — Per-directory `index.md`: sections of `* [Title](url) - description` (§8), description lifted from the linked concept
  - GRAPH-05.3.b — `log.md`: ISO date headings newest-first, `**Creation**` / `**Update**` / `**Deprecation**` prefixes (§9)
  - GRAPH-05.3.c — Declare `okf_version: "0.2"` in the bundle-root `index.md` — **the only place frontmatter is permitted in an index** (§12)
  - GRAPH-05.3.d — The `references/` convention (§6.3) for executors, attesters and mirrored external material
- **GRAPH-05.4** — Conformance checker: assert every non-reserved `.md` parses and carries a non-empty `type`, and reserved files follow §8/§9. **Warnings, not failures, for everything else**
- **GRAPH-05.5** — Round-trip against the **four reference bundles shipped with the spec** — `acme_retail`, `crypto_bitcoin`, `ga4`, `stackoverflow` — read, write, diff, assert no semantic loss

**Acceptance criteria**
- All four reference bundles round-trip with no loss of frontmatter, body or link targets.
- A concept with only `type: Foo` is accepted.
- A producer extension key survives read → write unchanged.
- The exported bundle-root `index.md` declares `okf_version: "0.2"`.

**Smoke tests**
```bash
pytest helix/core/tests/okf/test_roundtrip.py -v
python -m helix.okf validate ./exports/hr-ops-lake/
# PASS: 4/4 reference bundles clean; conformance reports 0 errors
```

**Done when** — a Helix lake exports to a directory the reference agent shipped with the spec can consume unmodified.

---

### GRAPH-06 · Trust families — `sources`, `generated`, `status`, `stale_after`

| | |
|---|---|
| **Owner** | **Ather** |
| **Sprint** | 1 · 10–21 Aug |
| **Effort** | 1.0 engineer-days |
| **Depends on** | GRAPH-05 |
| **Blocks** | GRAPH-07 · GRAPH-08 |
| **Tables** | `helix_concept_sources` |

Four of OKF's five questions, made first-class. **A consumer decides how much to rely on an answer from exactly these fields.**

**Subtasks**

- **GRAPH-06.1** — `sources` (§5.1)
  - GRAPH-06.1.a — Entry shape: `resource` (**required**), `id`, `title`
  - GRAPH-06.1.b — `resource` may be a followable artifact **or a scope descriptor it cannot follow** — *"all queries in BigQuery project X"*. The reader must not choke on the second
  - GRAPH-06.1.c — Credibility signals per entry: `author` (actor convention) · `usage_count` · `last_modified`
  - GRAPH-06.1.d — `usage_window: { from, to }` as a sibling, framing every `usage_count`; an entry may override it
  - GRAPH-06.1.e — **Record signals, never a score.** The spec is explicit: a stored score is *"subjective, unportable across consumers, and goes stale"*. Credibility is inferred at read time
  - GRAPH-06.1.f — Read `usage_count` as **liveness and trend**, not ranking — a scheduled query's executions and a human's deliberate dashboard views do not carry equal weight
  - GRAPH-06.1.g — When a `resource` points at another concept, map it to a `grounded_in` edge so OKF `sources` and Helix edges stay one fact, not two
- **GRAPH-06.2** — **Per-claim attribution (§5.1)**
  - GRAPH-06.2.a — Footnotes whose label is a `sources[].id`: `The table is sharded daily.[^ga4-schema]`
  - GRAPH-06.2.b — The label is the **join key**; resolve through the matching entry, never by parsing footnote prose
  - GRAPH-06.2.c — Keyed, not positional, because *"agents constantly rewrite these documents: a positional index misattributes silently the moment the list is reordered"*
  - GRAPH-06.2.d — Surface per-claim attribution in the Gateway answer, so a citation points at the sentence it supports
- **GRAPH-06.3** — `generated: { by, at }` (§5.2) — `by` required, an actor; `at` marks the last **meaningful** change, distinguishing a recent edit from a stale fact
- **GRAPH-06.4** — `status` (§5.4) — `draft | stable | deprecated`; **absent means `stable`**
  - GRAPH-06.4.a — Map Helix's `draft | active | retired` onto OKF's words and **adopt OKF's vocabulary** — divergence costs interoperability for nothing
  - GRAPH-06.4.b — `deprecated` concepts are kept for links and history, exactly as the reference bundle keeps `gross-margin-legacy` so historical reports stay reproducible
- **GRAPH-06.5** — `stale_after` (§5.5) — an **absolute date**, not a TTL, *"so the staleness decision is a plain date comparison with no reference to when the concept was read"*
  - GRAPH-06.5.a — Distinct from certification expiry: `stale_after` is a property of the **content**; expiry is a property of the **review**. Keep both
  - GRAPH-06.5.b — The staleness sweep raises an Atlas queue item **ahead of** the date, not after

**Acceptance criteria**
- Two footnoted claims resolve to the correct sources by `id`, and still do after the `sources` list is reordered.
- A source whose `resource` is a scope descriptor parses without error.
- A concept with no `status` is treated as `stable`.
- The sweep flags a concept the day before `stale_after`, not the day after.

**Smoke tests**
```bash
pytest helix/core/tests/okf/test_trust_families.py -v
pytest helix/core/tests/okf/test_footnote_attribution.py::test_survives_reorder -v
# PASS: attribution survives reordering — the failure mode the spec names
```

**Done when** — a Gateway answer shows, per sentence, which source backed it, and a steward sees which concepts go stale next month.

---

### GRAPH-07 · Actors, `verified`, and derived trust tiers

| | |
|---|---|
| **Owner** | **Ather** |
| **Sprint** | 1 · 10–21 Aug |
| **Effort** | 0.5 engineer-days |
| **Depends on** | GRAPH-06 |
| **Blocks** | GRAPH-08 · LIFE-07 |

Who confirmed this, and what that counts for. The spec's design beats ours in one specific way, and we adopt it: **the tier is derived, not stored.**

**Subtasks**

- **GRAPH-07.1** — The actor convention (§7)
  - GRAPH-07.1.a — `<producer>/<version>` for agents — ours becomes `helix_autopilot/claude-opus-5`
  - GRAPH-07.1.b — `human:<id>` — `human:maya.sharma@company.com`
  - GRAPH-07.1.c — `process:<id>` — `process:pulse-nightly`
  - GRAPH-07.1.d — **The `human:` prefix is load-bearing** — trust classification keys off it, so producers MUST use it for hand-authored or human-confirmed content
- **GRAPH-07.2** — `verified` (§5.2)
  - GRAPH-07.2.a — A **list** of `{ by, at }`. Multiple entries capture independent checks — a human sign-off *and* a nightly process
  - GRAPH-07.2.b — **A bare mapping MUST be read as a one-element list** — a normative consumer requirement (§11), not a convenience
  - GRAPH-07.2.c — Independent of `generated.at` — content can change without re-confirmation; facts can be re-confirmed without regeneration
  - GRAPH-07.2.d — "How recently verified" is the **latest** `at`
- **GRAPH-07.3** — Trust tiers (§5.3), **derived at read time, never stored**
  - GRAPH-07.3.a — No `verified` ⇒ **unverified**
  - GRAPH-07.3.b — `verified` by non-`human:` actors only ⇒ **machine-confirmed**
  - GRAPH-07.3.c — `verified` by any `human:` actor ⇒ **human-reviewed**
  - GRAPH-07.3.d — **Tiers are advisory signals, not access control.** A concept with no trust frontmatter is still consumable and MUST NOT be rejected
- **GRAPH-07.4** — Reconcile with Helix certification: `uncertified` → unverified · `steward_verified` → human-reviewed with the steward as actor · `certified` → human-reviewed plus a certification record carrying expiry. **The ladder stays; the tier becomes derived rather than a second stored state that can drift from it**
- **GRAPH-07.5** — Autopilot dual attribution in OKF shape: `generated: { by: helix_autopilot/… }` **plus** `verified: { by: human:maya… }` — which is *"Maya (via Autopilot)"* rendered in the standard's vocabulary

**Acceptance criteria**
- A bare `verified` mapping parses as a one-element list.
- Trust tier is computed on read and stored in no column.
- A concept verified only by `process:` reports machine-confirmed; adding a `human:` verifier promotes it with no other change.
- An unverified concept is returned by the Gateway, tagged, not withheld.

**Smoke tests**
```bash
pytest helix/core/tests/okf/test_trust_tiers.py -v
# PASS: bare mapping → one-element list; tier derived; unverified still consumable
```

**Done when** — every concept reports a tier matching its `verified` list, and no tier is stored anywhere.

---

### GRAPH-08 · Attested Computation — the concept type and contract

| | |
|---|---|
| **Owner** | **Ather** |
| **Sprint** | 2 · 24 Aug – 4 Sep |
| **Effort** | 1.0 engineer-days |
| **Depends on** | GRAPH-06 · GRAPH-03 |
| **Blocks** | GRAPH-09 · GRAPH-10 · GRAPH-11 |
| **Tables** | `helix_attested_computations` |

**The fifth question, and the one we could not previously answer:** *was this number produced the way we said it must be?*

The reference bundle makes the stakes concrete: *"A receipt whose executed SQL drops any of the four LEFT JOINs on `cogs_full` will fail attestation, because canonicalized-SQL equality includes the join graph."*

**Subtasks**

- **GRAPH-08.1** — A computation is **its own concept** (§10.1), not a field on a metric. Three reasons we inherit:
  - GRAPH-08.1.a — `runtime` defines what `parameters` mean — a parameter is a SQL bind variable, a dbt var or a Python argument depending on it
  - GRAPH-08.1.b — One computation, many consumers — the same one backs a metric, a dashboard and a report
  - GRAPH-08.1.c — Trust state is **per computation** — revenue, profit and margin each verify and attest independently
- **GRAPH-08.2** — Contract fields (§10.2)
  - GRAPH-08.2.a — `runtime` — **required for this type**: `postgres` · `bigquery` · `dbt` · `python` · `looker`
  - GRAPH-08.2.b — `parameters` — `{ name, type, required }`, the typed named holes
  - GRAPH-08.2.c — `computation` — optional path, used **instead of** the body fence
  - GRAPH-08.2.d — `executor: { resource, receipt }` → GRAPH-09
  - GRAPH-08.2.e — `attester: { resource }` → GRAPH-10
- **GRAPH-08.3** — Two forms (§10.3): inline fence under `# Computation` for short computations reviewed alongside the contract; `computation:` file path for long, generated, or already-shared-with-other-tooling ones
- **GRAPH-08.4** — **The parameter-only surface — the rule that makes attestation mechanical**
  - GRAPH-08.4.a — *"The agent MAY only supply **values** for the declared parameters; it MUST NOT author or edit the computation."* Enforced: the Autopilot's tool surface exposes parameter binding and has **no path to computation text**
  - GRAPH-08.4.b — Binding into the executable artifact is the **consumer's** job; the attester independently re-derives the same binding
  - GRAPH-08.4.c — Because comparison is on the **expanded, compiled artifact** the receipt carries, a rewritten query, a swapped computation file **or a mutated dependency** all fail
- **GRAPH-08.5** — Authoring in Atlas: structured contract editor, syntax-highlighted computation, and a preview of what the attester will compare
- **GRAPH-08.6** — **Deprecation removes the sanctioned computation.** The reference bundle's retired metric has none and says why: *"when it was retired, its SQL was deleted from the sanctioned set."* A deprecated metric must not remain attestable

**Acceptance criteria**
- An Attested Computation without `runtime` fails validation.
- Both an inline fence and a `computation:` path is rejected as ambiguous.
- The Autopilot can bind parameter values and has no API surface that edits computation text.
- Deprecating a metric detaches its computation, which then reports unavailable.

**Smoke tests**
```bash
pytest helix/core/tests/attest/test_computation_contract.py -v
# PASS: runtime required; ambiguous source rejected; agent cannot author SQL
```

**Done when** — a steward can author a sanctioned computation with typed parameters, and no agent has a path to change its text.

---

### GRAPH-09 · Executors and the receipt contract

| | |
|---|---|
| **Owner** | **Ather** |
| **Sprint** | 2 · 24 Aug – 4 Sep |
| **Effort** | 1.25 engineer-days |
| **Depends on** | GRAPH-08 |
| **Blocks** | GRAPH-10 |

The executor runs the computation and returns **the evidence the attester judges**. Getting the receipt shape right is what makes the check mechanical rather than a judgement call.

**Subtasks**

- **GRAPH-09.1** — The executor is itself a `Skill` concept — the reference bundle's `run-on-bq.md` is `type: Skill`, aligning exactly with our Skill type
- **GRAPH-09.2** — The PostgreSQL executor, modelled on the reference BigQuery skill
  - GRAPH-09.2.a — Load the computation from the fence or the `computation:` file
  - GRAPH-09.2.b — **Bind as named parameters. Never string-interpolate** — *"the attester will reject a receipt whose `executed_sql` shows literal substitution"*
  - GRAPH-09.2.c — Submit read-only, against the connection the `grounded_in` edge names, under the caller's masking policy
  - GRAPH-09.2.d — Label the query with the concept path for auditability
  - GRAPH-09.2.e — On runtime failure return `result: null` with `error:` set — so the attester distinguishes *"sanctioned SQL that failed"* from *"the executor ran the wrong SQL"*
- **GRAPH-09.3** — The receipt (§10.2) — exactly the fields `executor.receipt` declares. For SQL runtimes `[job_id, executed_sql, result]`
  - GRAPH-09.3.a — `executed_sql` is **what the engine actually ran**, parameters shown as `@name` — **read back from the engine, never echoed from what we sent**
  - GRAPH-09.3.b — `result` is the first row's cells in declared select-order
  - GRAPH-09.3.c — **The receipt is a runtime artifact, never stored in the bundle** (§10). It goes to the ledger, not the graph
- **GRAPH-09.4** — **Never modify the computation.** If parameters cannot be bound, refuse with an error receipt. *"Do NOT rewrite the SQL to work around missing parameters."*
- **GRAPH-09.5** — `dbt` (receipt `[run_id, compiled_sql, result]`) and `python` executors are P2; the contract is defined now so adding one later is registration, not redesign

**Acceptance criteria**
- `executed_sql` is read back from the database's own view; a test that tampers with the sent SQL still produces a receipt showing what actually ran.
- String interpolation instead of binding produces a receipt that fails attestation.
- A missing required parameter returns an error receipt and submits no query.
- The receipt appears in the ledger and in no graph table.

**Smoke tests**
```bash
pytest helix/core/tests/attest/test_executor_postgres.py -v
pytest helix/core/tests/attest/test_receipt_is_not_echoed.py -v
# PASS: executed_sql comes from pg_stat_activity, not from the caller
```

**Done when** — running a sanctioned computation returns a receipt that proves what ran, independently of what the caller claims it sent.

---

### GRAPH-10 · The attester harness — deterministic, sandboxed, no LLM

| | |
|---|---|
| **Owner** | **Ather** |
| **Sprint** | 2 · 24 Aug – 4 Sep |
| **Effort** | 1.5 engineer-days |
| **Depends on** | GRAPH-09 |
| **Blocks** | GRAPH-11 |

Deterministic code that inspects a receipt and returns a verdict. **No LLM. No network.** It is the only thing between a governed answer and a plausible fabrication.

**Subtasks**

- **GRAPH-10.1** — The harness
  - GRAPH-10.1.a — Signature matching the reference implementation: `attest(*, sanctioned_sql, receipt, claimed_value) -> {ok, reason, details}`
  - GRAPH-10.1.b — Runs in the **Sandbox** unit — no platform credentials, no outbound network, hard timeout
  - GRAPH-10.1.c — Registered per computation via `attester.resource`, resolved through `references/`
- **GRAPH-10.2** — The two checks
  - GRAPH-10.2.a — **Provenance**: canonicalise both the sanctioned computation and `receipt.executed_sql` — strip block and line comments, collapse whitespace, uppercase **known keywords only** (leave identifiers alone) — then compare. Named bind variables compare symbolically
  - GRAPH-10.2.b — **Fidelity**: the value about to be displayed equals the first cell of `receipt.result` — **re-read from the receipt, never taken from the model's text**
- **GRAPH-10.3** — Canonicalisation and its deliberate limits
  - GRAPH-10.3.a — **Equality includes the join graph.** Dropping a `LEFT JOIN` changes the canonical form and fails — the exact protection the reference COGS example relies on
  - GRAPH-10.3.b — Document what it does **not** normalise: alias renaming, predicate reordering, semantically equivalent rewrites. These fail closed. **A false negative is a refused answer; a false positive is a fabricated one** — the asymmetry is the point
  - GRAPH-10.3.c — Ship a golden corpus: 20 cases that must pass, 20 that must fail, each with a one-line reason
- **GRAPH-10.4** — Verdict `{ ok, reason, details }`, with `details.job_id` on success so the verdict links to the engine's own log
- **GRAPH-10.5** — Adversarial suite — each MUST return `ok: false`
  - GRAPH-10.5.a — Model-authored SQL substituted for the sanctioned computation
  - GRAPH-10.5.b — A dropped `LEFT JOIN` in an otherwise identical query
  - GRAPH-10.5.c — Literal interpolation instead of parameter binding
  - GRAPH-10.5.d — A correct receipt with a `claimed_value` that does not match `result`
  - GRAPH-10.5.e — A receipt missing `executed_sql`
  - GRAPH-10.5.f — A swapped `computation:` file with frontmatter unchanged

**Acceptance criteria**
- All six adversarial cases return `ok: false` with distinct, human-readable reasons.
- Zero network calls and zero model invocations — asserted by a test that fails the build if either occurs.
- Attestation completes within 50 ms for a 100-line computation.
- A semantically equivalent but textually different query fails, and the message says so rather than implying fraud.

**Smoke tests**
```bash
pytest helix/core/tests/attest/test_attester_adversarial.py -v
pytest helix/core/tests/attest/test_attester_is_hermetic.py -v
# PASS: 6/6 refused; 0 network calls; 0 model invocations
```

**Done when** — a deliberately rewritten query cannot produce a displayed number, and the refusal says which check failed.

---

### GRAPH-11 · The display gate — refuse a failing attestation

| | |
|---|---|
| **Owner** | **Ather** |
| **Sprint** | 2 · 24 Aug – 4 Sep |
| **Effort** | 0.75 engineer-days |
| **Depends on** | GRAPH-10 |
| **Blocks** | GATE-04 |
| **Screens** | attestation badge and refusal state across Copilot, Playground, Atlas |

The loop is worthless if a failing verdict is logged and the number shown anyway. **This makes refusal the default path, not an option.**

**Subtasks**

- **GRAPH-11.1** — The gate (§10.5 step 6)
  - GRAPH-11.1.a — **Refuse to display a failing attestation.** The executor skill states it as a post-condition: *"Do not display the value to the user until the attester returns `verdict: ok`"*
  - GRAPH-11.1.b — Implement as a **fail-closed wrapper** — a value from an Attested Computation cannot reach a response payload except through a function requiring a passing verdict
  - GRAPH-11.1.c — On failure return a structured refusal naming the failed check — **never a fallback number, never a hedge**
- **GRAPH-11.2** — Staleness
  - GRAPH-11.2.a — `today >= stale_after` → **warn or refuse**, configurable per lake, default warn
  - GRAPH-11.2.b — For `confidential` or `pii` concepts the default is **refuse**, and lowering it needs a Workspace Admin approval
  - GRAPH-11.2.c — The warning names the date and the concept, so the reader knows what to re-verify
- **GRAPH-11.3** — Surface the verdict on success — *"so trust is visible"*. A badge opening onto the job id, the canonical comparison, and the verifying actor
- **GRAPH-11.4** — **Verification and attestation are distinct, and both appear (§10.6)**
  - GRAPH-11.4.a — `verified` confirms the **definition** still matches policy — doc-level, slow, stored
  - GRAPH-11.4.b — Attestation confirms a single **run** produced the value the sanctioned way — per-call, runtime, not stored
  - GRAPH-11.4.c — *"A concept with a stale definition can still attest cleanly, and a freshly-verified definition still requires attestation on each run"* — show both independently, **never collapse them into one tick**
- **GRAPH-11.5** — Every verdict, pass or fail, writes a ledger entry: concept, job id, verdict, actor

**Acceptance criteria**
- A forced failing verdict produces a refusal; the number appears nowhere in the payload, including debug fields.
- A stale `pii` concept refuses by default; lowering that requires an approval.
- The answer UI shows verification and attestation as two separate indicators.
- Every verdict reaches the ledger within one second.

**Smoke tests**
```bash
pytest helix/core/tests/attest/test_display_gate.py -v
grep -rn "claimed_value" helix/core/app/serving/ | grep -v "attest_or_refuse"
# PASS: no code path reads claimed_value outside the gate wrapper
```

**Done when** — a deliberately broken attestation produces a refusal on screen and the ledger shows why.

---

### GRAPH-12 · Staged compile · EXTRACT — namespaced sub-ontologies

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 1 · 10–21 Aug |
| **Effort** | 1.5 engineer-days |
| **Depends on** | GRAPH-03 · CONN-01 |
| **Blocks** | GRAPH-13 |

**A lake built from N sources is never merged in one blind pass.** Extraction produces one namespaced sub-ontology per source and makes **no cross-source guesses at all**.

**Subtasks**

- **GRAPH-12.1** — One namespace per source — `workday.*`, `payroll.*`, `docs.*` — carried as a prefix on `concept_key`
- **GRAPH-12.2** — Extracted deterministically, from the source itself
  - GRAPH-12.2.a — Tables, columns, types, nullability, declared foreign keys, row-count estimates
  - GRAPH-12.2.b — Sampled distinct values per column, bounded and masked before anything sees them
  - GRAPH-12.2.c — Source-local joins the system itself declares — safe because they are not inferences
- **GRAPH-12.3** — Proposed by the Autopilot, marked as proposals
  - GRAPH-12.3.a — Which tables are entities versus junction or audit tables
  - GRAPH-12.3.b — Draft definitions and descriptions
  - GRAPH-12.3.c — Rules and glossary terms from uploaded documents, **each carrying its `sources[]` entry and footnote id** so the citation exists from birth
- **GRAPH-12.4** — **The invariant this stage exists to hold: at the end of extraction, sub-ontologies are strangers.** No `same_as`, no canonical entity, no cross-source edge. A wrong guess here is invisible and permanent
- **GRAPH-12.5** — Sub-ontologies **survive** after unification as grounding, so *"which system said this?"* stays answerable forever
- **GRAPH-12.6** — Incremental: adding a source to a standing lake produces a new sub-ontology reconciled against the existing graph. **Lakes grow; they are never rebuilt**

**Acceptance criteria**
- Extracting three sources produces three namespaces and **zero** cross-namespace edges.
- Every AI-proposed concept carries `generated.by` naming the Autopilot actor.
- Every rule extracted from a document carries a `sources[]` entry resolving to that document.
- Re-running extraction on an unchanged source is a no-op.

**Smoke tests**
```bash
pytest helix/core/tests/compile/test_extract_isolation.py -v
# PASS: 0 cross-namespace edges after extraction
```

**Done when** — a three-source lake shows three sub-ontologies in the graph explorer with no arrows between them.

---

### GRAPH-13 · The Reconciliation Agent — matchers and evidence

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 1 · 10–21 Aug |
| **Effort** | 2.0 engineer-days |
| **Depends on** | GRAPH-12 |
| **Blocks** | GRAPH-14 · ATLAS-14 |
| **Tables** | `helix_reconciliation_proposals` |

Compares sub-ontologies and produces **typed proposals with evidence and confidence**. It never merges. **The LLM generates hypotheses; SQL measures them.**

**Subtasks**

- **GRAPH-13.1** — Cheap pass, at **plan time**, so identity questions appear inside the Composition Plan before execution
  - GRAPH-13.1.a — Name similarity across entities and columns
  - GRAPH-13.1.b — Schema-shape similarity — column count, types, key structure
  - GRAPH-13.1.c — Sampled value overlap, bounded
- **GRAPH-13.2** — Deep pass, **post-extraction**, because some conflicts are invisible until the data is read
  - GRAPH-13.2.a — Full value overlap **by SQL** — *"`EMP_CODE` = `IN` + zero-padded `Employee_ID` holds on **97%** of rows"*. **A counted number, never a model estimate**
  - GRAPH-13.2.b — Embedding similarity over concept descriptions, via the platform model service on 8001 — never a direct provider SDK
  - GRAPH-13.2.c — Observed join paths mined from query history where available — the strongest evidence there is, because somebody already joined these in anger
- **GRAPH-13.3** — Every proposal carries: both candidates, the conflict type, **evidence with its measurement**, a confidence band, and the exceptions enumerated so a human sees what they are accepting
- **GRAPH-13.4** — **The agent has no write path to `helix_edges` for canonical or cross-source edges.** It writes proposals. Enforced by grant, not convention
- **GRAPH-13.5** — Execution **pauses at a mediation checkpoint** for anything the plan did not settle. Unresolved proposals are **parked, never guessed**

**Acceptance criteria**
- Every proposal carries a measured percentage produced by SQL, re-verifiable by re-running the stated query.
- The agent's database role cannot insert into `helix_edges`.
- A lake with unresolved proposals cannot be promoted past Dev.
- A genuine 97% key match produces one identity proposal with the 3% exceptions enumerated.

**Smoke tests**
```bash
pytest helix/core/tests/compile/test_reconciliation_evidence.py -v
psql -U helix_recon -c "INSERT INTO helix_edges ..."   # PASS: permission denied
```

**Done when** — reconciliation on the HR fixture produces the five documented proposals, each with a number a reviewer can re-verify.

---

### GRAPH-14 · The conflict taxonomy and proposal lifecycle

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 2 · 24 Aug – 4 Sep |
| **Effort** | 1.0 engineer-days |
| **Depends on** | GRAPH-13 |
| **Blocks** | GRAPH-15 · ATLAS-14 |

Five conflict types, each with a different correct resolution. **One exists to *prevent* a merge, and that is the one people forget.**

**Subtasks**

- **GRAPH-14.1** — The taxonomy
  - GRAPH-14.1.a — **Overlap** — same fact, two owners. *Grade in both, 3.1% disagree.* → steward designates a system of record via `authoritative_for`; Pulse drift-checks thereafter
  - GRAPH-14.1.b — **Identity** — two nodes, one real thing. *97% key match.* → `same_as` proposal, canonical entity bridging both, **human confirms, never auto-merged**
  - GRAPH-14.1.c — **Semantic collision** — same name, different meaning. *`TicketStatus` vs `AccountStatus`.* → **keep distinct and qualified. Here the reconciler's job is to block a collapse**
  - GRAPH-14.1.d — **Synonymy** — different names, same meaning. → `synonym_of`
  - GRAPH-14.1.e — **Format/code conflict** — same fact, different encodings; or a code with no counterpart. → mapping-rule concepts via `maps_via`
- **GRAPH-14.2** — Lifecycle `proposed → approved | rejected | parked`, with actor, timestamp and reason on every transition
- **GRAPH-14.3** — **Parked is a first-class outcome, not a deferral** — blocks nothing, guesses nothing, appears in a data-quality queue with an owner
- **GRAPH-14.4** — A rejection records **why**, so it is not re-raised on the next compile. Re-raising a settled question is how a review queue loses its audience

**Acceptance criteria**
- A semantic-collision proposal offers "keep separate" as the **default**.
- A rejected proposal with a recorded reason is not re-proposed on re-compile.
- Parked proposals appear in the data-quality queue with a named owner.

**Smoke tests**
```bash
pytest helix/core/tests/compile/test_conflict_taxonomy.py -v
# PASS: 5 types; collision defaults to keep-separate; rejection durable
```

**Done when** — a reviewer sees five distinct decision shapes, and "same name, different meaning" defaults to keeping them apart.

---

### GRAPH-15 · Mediation, `authoritative_for`, drift registration

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 2 · 24 Aug – 4 Sep |
| **Effort** | 1.25 engineer-days |
| **Depends on** | GRAPH-14 · PLAT-07 |
| **Blocks** | CONN-08 (Pulse drift checks) |

Where a human decides, and where that decision becomes machinery rather than a note in a document.

**Subtasks**

- **GRAPH-15.1** — Decisions surface in **two places from one row** — conflict cards in Atlas, decisions in the Autopilot thread. Same decision, two doors. Build the drawer once, mount it twice
- **GRAPH-15.2** — **`authoritative_for` — the decision that steers retrieval forever**
  - GRAPH-15.2.a — Edge shape: source concept → canonical attribute, with deciding actor and reason
  - GRAPH-15.2.b — **Attribute-level, not entity-level.** Workday is authoritative for grade and status; the salary register for amounts actually paid. Whole-entity ownership cannot express that, and settlement maths depends on it
  - GRAPH-15.2.c — Retrieval consults `authoritative_for` when an attribute is available from two groundings, with no per-query configuration
- **GRAPH-15.3** — **Drift registration** — approving an overlap resolution **automatically** registers a Pulse drift check. *A disagreement becomes a data-quality queue item, not a silent coin-flip.* Registration is automatic; forgetting is not an option
- **GRAPH-15.4** — Unification: canonical entities emerge **above** the namespaces; sub-ontology nodes survive beneath as grounding
- **GRAPH-15.5** — Every decision writes a ledger entry — proposal, evidence, decision, actor, reason

**Acceptance criteria**
- An attribute available from two groundings resolves to the authoritative one with no query-time configuration.
- Approving an overlap resolution creates a Pulse drift check with no further action.
- Canonical entity and both sub-ontology nodes are all present and traversable after unification.
- Every decision is reconstructible from the ledger, including the evidence it rested on.

**Smoke tests**
```bash
pytest helix/core/tests/compile/test_authoritative_for.py -v
pytest helix/core/tests/compile/test_drift_auto_registration.py -v
# PASS: attribute-level authority honoured; drift check auto-created
```

**Done when** — Maya approves the grade decision once, and every later answer reads Workday for grade while Pulse watches the disagreement.

---

### GRAPH-16 · The constraint layer — advisory in the Lake, blocking at the gate

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 2 · 24 Aug – 4 Sep |
| **Effort** | 1.0 engineer-days |
| **Depends on** | GRAPH-03 |
| **Blocks** | LIFE-04 |
| **Tables** | `helix_constraint_violations` |

**Constraints are properties of the concept; what is staged is *enforcement*.** The same rule set governs authoring gently and release strictly.

**Subtasks**

- **GRAPH-16.1** — Kinds: required-edge cardinality (*"a Metric must `measure` ≥1 Entity and be `grounded_in` ≥1 Source Table"*) · required frontmatter (*"a Business Rule must have an owner and a citation"*) · value predicates · cross-concept invariants
- **GRAPH-16.2** — Staged enforcement
  - GRAPH-16.2.a — **In the Lake: advisory.** Flagged, never blocked. Half-built concepts are normal while authoring
  - GRAPH-16.2.b — **At Test → Prod: blocking.** Violations are conformance-gate inputs. Nothing ungoverned reaches a consumer
- GRAPH-16.3 — Validation as you type in the Atlas structured editors, so constraints are met before save rather than discovered at release
- GRAPH-16.4 — Sensitivity inheritance as a constraint: a concept derived from `pii` grounding cannot be `public` without a recorded steward override
- GRAPH-16.5 — Violations render as a standing report and feed the quality scorecards

**Acceptance criteria**
- A Metric with no `measures` edge saves in the Lake with a warning and blocks a Test → Prod promotion.
- Marking a pii-derived concept public requires an override recorded with an actor.
- The violation report matches exactly what the gate would block.

**Smoke tests**
```bash
pytest helix/core/tests/graph/test_constraints_staged.py -v
# PASS: same violation — advisory in Dev, blocking at the gate
```

**Done when** — a Creator can build freely and a release cannot ship a concept that breaks its own type's rules.

---

### GRAPH-17 · Inference rules — propose-only, permanently

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 3 · 7–15 Sep |
| **Effort** | 1.25 engineer-days |
| **Depends on** | GRAPH-04 |
| **Blocks** | nothing |

The graph starts working for us — **explainably**. No black-box graph ML anywhere in the trust path.

**Subtasks**

- **GRAPH-17.1** — Impact propagation — traverse the grounding closure from a change event → Pulse blast-radius previews, promotion diffs
- **GRAPH-17.2** — Downstream impact — traverse the consumption family → *"changing this affects Dashboard X, Agent Y, Product Z"*, reaching external BI and agents
- **GRAPH-17.3** — Sensitivity inheritance — auto-flag at the conformance gate
- **GRAPH-17.4** — **Contradiction detection** — two active rules `constrain` the same entity incompatibly → a `contradicts` edge proposed. *The rule that catches Basic-versus-Gross before an employee disputes their settlement*
- **GRAPH-17.5** — Gap detection — entity with no metrics, table with no coverage, rule with no owner → coverage scorecards
- **GRAPH-17.6** — Rollup consistency — `part_of` hierarchies validate that child metrics aggregate to parents where declared
- **GRAPH-17.7** — **Every inferred fact is written back as a proposed edge with `inferred_by: rule R7`.** Humans accept or reject in Atlas. **Propose-only is permanent, not a phase** — explainability is the brand

**Acceptance criteria**
- No inference rule can create an active edge; every output is `proposed`.
- Every proposed edge names the rule that produced it.
- The two contradictory encashment rules in the HR fixture produce exactly one `contradicts` proposal.

**Smoke tests**
```bash
pytest helix/core/tests/graph/test_inference_propose_only.py -v
psql -c "SELECT count(*) FROM helix_edges WHERE inferred_by IS NOT NULL AND proposal_state='accepted' AND accepted_by IS NULL;"
# PASS: 0 — no inferred edge is ever active without a named human
```

**Done when** — the HR fixture surfaces its known contradiction as a queue item, and nothing inferred is live until someone accepts it.

---

### GRAPH-18 · The OKF engine port from the prototype

| | |
|---|---|
| **Owner** | **Ather** |
| **Sprint** | 1 · 10–21 Aug |
| **Effort** | 1.0 engineer-days |
| **Depends on** | GRAPH-05 |
| **Blocks** | nothing |

The client ruled **hybrid** — port the working engine, rebuild the spine. This is the port plus the proof it still behaves the same.

**Subtasks**

- **GRAPH-18.1** — Inventory the prototype's engine — 544 lines across 10 files at `C:\Users\durej\Downloads\SemanticPlatform`. Record, file by file, what is ported verbatim, adapted, or dropped
- **GRAPH-18.2** — Port into `helix/core/app/okf/`, adapted to **v0.2 rather than v0.1** — the prototype predates `generated` / `verified` / `sources`
- **GRAPH-18.3** — **Differential test against a golden corpus** — run both engines over the same inputs, assert identical output; any deliberate difference is listed with its reason
- **GRAPH-18.4** — v0.1 → v0.2 migration for prototype-era content: `timestamp` → `generated.at`; body `# Citations` → `sources` entries

**Acceptance criteria**
- The differential test passes on the full corpus, or every difference is documented with a reason.
- Prototype-era concepts migrate with no loss of citation content.

**Smoke tests**
```bash
pytest helix/core/tests/okf/test_engine_port_differential.py -v
# PASS: N/N golden cases identical; documented differences listed
```

**Done when** — the ported engine produces byte-identical output on every golden case, or the differences are deliberate and written down.

---

### GRAPH-19 · Graph screens — capability group F

| | |
|---|---|
| **Owner** | **Aman** *(transferred — see §3.1)* |
| **Sprint** | 2 · 24 Aug – 4 Sep |
| **Effort** | 2.5 engineer-days |
| **Depends on** | GRAPH-04 · FE-02 |
| **Screens** | **all 14 of capability group F** |

**Subtasks**

- **GRAPH-19.1** — Graph Explorer — **neighbourhood-first; never draw 50,000 nodes.** Open to a curated overview of domains and hubs, expand on demand, level-of-detail clustering
- **GRAPH-19.2** — Overlay lenses: freshness · quality · sensitivity · usage heat · version diff · **the conflict lens**, drawing unresolved proposals on the graph itself, each opening into its decision
- **GRAPH-19.3** — Concept detail drawer — frontmatter, body, edges, **trust tier, `status`, `stale_after`, attestation badge**
- **GRAPH-19.4** — Impact / blast-radius explorer — *what breaks if we change this*, **before** anyone approves
- **GRAPH-19.5** — Time-travel explorer — the graph as it stood on any past business date
- **GRAPH-19.6** — Constraint violation report
- **GRAPH-19.7** — Type registry browser and the custom-type registration flow
- **GRAPH-19.8** — Saved views and story mode
- **GRAPH-19.9** — Performance budget: **first meaningful render under 1.5 s at 50,000 concepts**, enforced by a test that fails the build

**Acceptance criteria**
- A 50,000-concept lake renders its overview under 1.5 s and never attempts a full draw.
- Every concept detail view shows trust tier, status and staleness.
- The conflict lens opens directly into the mediation decision.

**Smoke tests**
```bash
npm run test:e2e -- graph-explorer.spec.ts
npm run test:perf -- --fixture=50k-concepts
# PASS: first render < 1500ms; no full-graph draw attempted
```

**Done when** — a steward opens a large lake, sees where the conflicts are, and clicks one straight into its decision.

---

### GRAPH-20 · Persona smoke matrix and conformance suite

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 3 · 7–15 Sep |
| **Effort** | 1.0 engineer-days |
| **Depends on** | all GRAPH · PLAT-06 |

The workstream's own conformance gate.

**Subtasks**

- **GRAPH-20.1** — **Six personas × every graph operation** — read concept, traverse, propose edge, accept proposal, register type, author computation, run attestation. A positive and a negative test per pair
- **GRAPH-20.2** — The four invariants, as permanent tests
  - GRAPH-20.2.a — **Constraint completeness** — every attached rule, Skill and anti-definition present in the context that produced the answer
  - GRAPH-20.2.b — **Propose-only inference** — no inferred edge active without a named human
  - GRAPH-20.2.c — **Extraction isolation** — no cross-namespace edge before mediation
  - GRAPH-20.2.d — **Attestation gate** — no value from an Attested Computation displayed without a passing verdict
- **GRAPH-20.3** — Tenancy conformance — every graph endpoint asserted for no cross-tenant read
- **GRAPH-20.4** — OKF v0.2 conformance against all four reference bundles, in CI

**Acceptance criteria**
- 48 persona × operation combinations covered, positive and negative.
- All four invariants have a test that fails the build if violated.
- The suite runs in under four minutes.

**Smoke tests**
```bash
pytest helix/core/tests/conformance/ -v --tb=short
# PASS: 4/4 invariants; 48/48 persona cases; OKF conformance green on 4 bundles
```

**Done when** — the four invariants are enforced by CI rather than by anyone remembering them.

---

## 4A · Three ways to find a concept — and which one we build

Everything in this workstream assumes the graph can be *searched*. That word hides a design decision with real consequences for accuracy, latency, cost and how many moving parts we operate. Three approaches are genuinely viable. This section records all three, the honest trade between them, and the ruling.

### The three approaches

| | **1 · Index browsing** *(OKF-native)* | **2 · Database search + edge walk** | **3 · Embeddings + edge walk** |
|---|---|---|---|
| How a concept is found | Read `index.md`, pick a folder, read its index, open concepts | One SQL query over titles, descriptions and bodies | Embed the question, nearest-neighbour over vectors |
| Who navigates | **The agent**, one hop per model call | The server | The server |
| Technology | Files on disk | PostgreSQL full-text (GIN) + `pg_trgm` + glossary edges | PostgreSQL + `pgvector` (HNSW) + an embedding model call |
| Round trips per question | **5–7** | **1** | **1** |
| Seed latency | ~2–3 s per hop (model calls) | **~8 ms** | ~20 ms + **~150 ms external embedding call** |
| Handles synonyms | Only if a steward wrote the alias | Via **governed `synonym_of` edges** | Statistically, without curation |
| Handles paraphrase | Poorly | Moderately | **Well** |
| External dependency in the hot path | The model | **None** | **The embedding provider** |
| Works offline | **Yes** | No | No |
| Scales past ~5,000 concepts | **No** | Yes | Yes |

### Where each one genuinely belongs

**Approach 1 is not a fallback — it is the offline product.** It is how a human browses a lake, and it is the *only* way to navigate an exported bundle on a customer's laptop, where there is no server, no index and no credentials. It is also how a coding agent walks a bundle in a repository. We generate `index.md` at every level and we always will. What we do **not** do is use it as the runtime retrieval path, because at 800 concepts it costs 5–7 model round trips and 12,000 tokens per question, and at 5,000 it stops working altogether.

**Approach 2 is the ruling for the Gateway.** One query, ~8 ms, no external dependency, and — the part specific to us — **we already curate a synonym layer.** `churn --synonym_of--> attrition` is an edge a human approved, produced by the reconciliation agent. Expanding a query through those edges before searching gives a domain-correct, auditable synonym expansion that a generic vector store cannot match, because in a given business "churn" may deliberately *not* mean "attrition" and the glossary can say so.

**Approach 3 is a measured upgrade, not a default.** Embeddings answer one question better than lexical does: *what if the asker's words share no vocabulary with the curated concept?* — *"are we losing our best engineers?"* against `Regretted Attrition`. That is a real gap. It is also a **measurable** one.

### The two things that make lexical-first defensible

**Seeding is not retrieval.** Every step after the seed is identical across approaches 2 and 3 — the same edge walk, the same `always_include` block, the same version filter, the same governed SQL, the same attestation. **The parts that make an answer *correct* do not change.** Only the entry point does.

**The graph is forgiving of imperfect seeding, and a vector store is not.** Take *"are we losing our best engineers?"* Lexical misses `Regretted Attrition` entirely — but it hits `Employee` from "engineers", and two hops from `Employee` reaches the attrition metrics through `measures` edges. **A partial hit recovers.** With top-k vector search, a miss returns nothing at all. This property is why the seeding method matters less here than it would in a document-chunk system.

### On latency, precisely

Against a ~2.5-second budget dominated by the synthesis call, a ~140 ms difference in seeding is roughly 5% — **on the mean, it barely matters, and it would be dishonest to claim otherwise.**

The argument is the **tail**. Embedding the incoming question is a network call to the model service and on to the provider. External calls have fat tails; a p99 of 500 ms is unremarkable. Approach 2 removes **one external dependency from the hot path of every single question**, which is worth more than the average saving.

### The ruling

> **Build approach 2. Instrument it. Add approach 3 only if the evaluation suite shows a recall gap that matters.**
>
> This is the same discipline as choosing PostgreSQL over a graph engine: take the simpler thing, keep it behind the Graph API, and let measurement decide. The evaluation design already carries a retrieval tier with a Recall@10 target — run it both ways on the same golden suite and the answer is a number, not an argument.

If a gap does appear, the upgrade has a better shape than always-on hybrid:

> **Vector as fallback, not default.** Run lexical + glossary expansion first. If it returns fewer than *N* seeds above a confidence threshold, *then* embed the question and run vector search. Hard questions pay the 150 ms; the common path never does.

**One rule holds under all three approaches, and it is not negotiable:** the `always_include` block must never depend on the seeding method. Rules and Skills arrive by *attachment*, before any ranking or truncation. Whichever route finds the seeds, the rule that must veto the answer still cannot be dropped.

### What this changes in the schema

`helix_concept_embeddings` is still specified in GRAPH-01 and ATLAS, and the column definitions stay. What changes is **when it is populated and read**: not in the Sprint 1–2 serving path, and only after a measured recall gap. Specifying the table now and filling it later costs nothing; retro-fitting a vector column onto a live table costs a migration.

---

### GRAPH-21 · The seed strategy — lexical-first, glossary expansion, vector as measured fallback

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 1 · 10–21 Aug |
| **Effort** | 1.25 engineer-days |
| **Depends on** | GRAPH-04 |
| **Blocks** | GATE-04 (the Gateway `ask` pipeline) |
| **Screens** | backend only |
| **Tables** | none new — reads `helix_concepts`, `helix_edges` |

Implements approach 2 above, behind an interface that makes approach 3 a configuration change rather than a rewrite.

**Subtasks**

- **GRAPH-21.1** — The lexical seed
  - GRAPH-21.1.a — `tsvector` column over `title || ' ' || description || ' ' || body`, weighted A/B/C respectively, with a GIN index
  - GRAPH-21.1.b — `pg_trgm` similarity as a second signal for typos and partial words (`attrit` → `attrition`)
  - GRAPH-21.1.c — Rank with `ts_rank_cd`, blended with trigram score; return the top *N* with their scores, never a bare list
  - GRAPH-21.1.d — Filter by `org_id`, `lake_id` and the caller's record-time coordinate **inside the query**, never afterwards
- **GRAPH-21.2** — **Glossary expansion — the part that replaces what embeddings would do**
  - GRAPH-21.2.a — Before searching, expand the query through `synonym_of` edges and any `aliases` on glossary concepts
  - GRAPH-21.2.b — Expansion is **one hop only**, and only across `synonym_of` — expanding transitively drifts the query
  - GRAPH-21.2.c — Log which expansions fired, so a steward can see that *"churn"* found *"attrition"* because they approved that edge. This is the auditability an embedding cannot offer
  - GRAPH-21.2.d — An unmatched term with no glossary entry is a **coverage signal** — it feeds the Atlas queue as *"people are asking about X and we have no concept for it"*
- **GRAPH-21.3** — The interface that keeps approach 3 cheap to adopt
  - GRAPH-21.3.a — `Seeder` protocol with one method: `seed(query, lake, as_of, limit) -> [(concept_id, score, why)]`
  - GRAPH-21.3.b — `LexicalSeeder` is the only implementation in this window. `VectorSeeder` and `HybridSeeder` are stubs with tests, so adding one later is a registration, not a refactor
  - GRAPH-21.3.c — The seeder is selected per lake by configuration, so a single tenant can be switched for an A/B without a deploy
  - GRAPH-21.3.d — `why` on every seed — which term matched, which expansion fired, which signal ranked it. Retrieval that cannot explain itself cannot be tuned
- **GRAPH-21.5** — **Exemplar selection — attach first, then rank, and never contaminate the gate**
  - GRAPH-21.5.a — Examples reach the context by the **`exemplifies` edge**, not by similarity. An example attached to the `Spend` metric is relevant to any spend question regardless of whether it shares vocabulary with it — which is exactly the case similarity search gets wrong
  - GRAPH-21.5.b — Rank **within** the attached set, never across the whole corpus. Signals, in order: **intent diversity** (never five examples of one shape — use the `intent` field), **difficulty coverage** (at least one non-trivial case), certification tier and freshness, and **utilisation** — which exemplars preceded answers that were actually cited, read from the ledger
  - GRAPH-21.5.c — **Budget: 3—6 exemplars, not 15—20.** Returns diminish fast, and irrelevant examples actively mislead by pulling the model toward the wrong shape. **The Helix-specific reason to need fewer: the governed rules are already in context via `governs` edges, so an exemplar no longer has to carry them.** Make the number configurable per lake and default it low
  - GRAPH-21.5.d — **The contamination rule, enforced in code.** An example with `role: gate` **may never enter a prompt**, and an example with `role: exemplar` **may never gate a release**. Mixing them means the pass rate measures whether the model can copy an example it was handed — which is memorisation, not capability. A CI test asserts the two sets are disjoint
  - GRAPH-21.5.e — **Exemplars decay silently, and the graph is what catches it.** When a `Metric` a set of examples `exemplifies` changes, every attached example is flagged for re-verification. In a flat examples file this is invisible until an answer is wrong
  - GRAPH-21.5.f — Import path for an existing corpus: map `question`/`sql`/`intent`/`tags`/`difficulty` straight onto the frontmatter, then **attach each example to the concepts it exercises**. Any rules carried in a file header become `Business Rule` concepts with `governs` edges, not repeated preamble — so they arrive by constraint completeness and cannot be dropped
- **GRAPH-21.4** — Instrumentation, because the ruling above is only honest if it is measured
  - GRAPH-21.4.a — Record per question: seed count, top score, whether any expansion fired, whether the `always_include` block added concepts the seeder missed
  - GRAPH-21.4.b — **The headline metric: how often did the answer's cited concepts include something the seeder did *not* find?** A high number means the edges are carrying the seeder, which is fine — but a *rising* number means seeding is degrading
  - GRAPH-21.4.c — Wire the retrieval evaluation tier so Recall@10 runs on every candidate change to the seeder

**Acceptance criteria**
- Seeding returns in under 15 ms at p95 over a 5,000-concept lake, with no external network call.
- A query for *"churn"* returns the `Attrition` concept, and the response's `why` names the `synonym_of` edge that made it happen.
- Swapping `LexicalSeeder` for the `VectorSeeder` stub requires a configuration change and no code change in the calling pipeline.
- A term with no concept and no glossary entry produces a coverage-queue item.

**Smoke tests**
```bash
pytest helix/core/tests/retrieval/test_lexical_seeder.py -v
pytest helix/core/tests/retrieval/test_glossary_expansion.py::test_churn_finds_attrition -v
pytest helix/core/tests/retrieval/test_seeder_is_hermetic.py -v
# PASS: p95 < 15ms; synonym expansion explained; 0 network calls
```

**Done when** — the Gateway answers from a lexical seed with no embedding call anywhere in the path, and a steward can see exactly why each concept was found.

**Budget note:** GRAPH-21 adds 1.25 days, taking the workstream to **26.25**. It was previously implicit inside GRAPH-04 rather than absent; splitting it out makes the cost visible rather than adding it.

---

## 5 · Risks specific to this workstream

| Risk | Why it matters | Mitigation |
|---|---|---|
| **The workstream is 2.5× its owner's capacity** | Sprint 1 delivers a graph API and no graph page; the trust layer is not built | §3.1 transfers, decided by **Fri 8 Aug** — before Sprint 1 starts, not during it |
| **Canonicalised-SQL equality is brittle** | An alias rename fails attestation and users learn to ignore the badge | Fail closed, but make the reason precise and non-accusatory; ship the 40-case golden corpus; **track the false-refusal rate as an operational metric from day one** |
| **Reconciliation over-merges** | A wrong `same_as` silently corrupts every downstream number | Agent has no write path to canonical edges; every proposal carries a measured percentage; collision defaults to keep-separate |
| **Ontology sprawl** | 200 types where 30 would do; the registry stops being useful | Registration is an approved act; impact preview before approval; quarterly type-count review |
| **Typed edges do not survive OKF export** | A customer round-trips a bundle and loses the reasoning layer | Documented as one-way in §1.1 **and in the export UI itself**; the edge table remains the system of record |
| **The attester becomes a bottleneck** | 50 ms per answer at 10⁹ answers a year is material | Measure from day one; attestation caching is explicitly deferred by the spec (§12) and is our P2 lever |
| **`usage_count` is read as a score** | A ranking built on it will be wrong | The spec warns of this directly; surface it as liveness and trend, never as a number to sort by |
| **v0.2 is version 0.2** | The spec defers the receipt wire format, the attester ABI, sandboxing and caching (§12) | Build to the interface, not the packaging; keep the attester behind a registry so a future ABI is a swap, not a rewrite |

---

## 6 · Open questions

1. **Who owns the read-versus-act boundary (§2)?** Nothing currently enforces that a Helix grant confers no action authority. It belongs to GATE, it is not in GATE's task list, and it **needs an owner before Sprint 3**.
2. **Does the Helix Gateway consume MCP as a client, or only expose an endpoint?** Decides whether `platform_mcp_servers` serves two consumers or one — the whole case for moving mcp-service to the platform.
3. **`helix_saved_graph_views`** is consumed by GRAPH-19.8 but created by no task. Assign to GRAPH-01's migration or to ATLAS.
4. **Attestation for non-SQL runtimes.** The spec defers dbt and Looker, where comparison shifts *"from SQL equality to model-and-binding equality"*. Is `postgres` alone enough for the first release?
5. **Attester packaging.** OKF fixes the interface, not the packaging (§1). Python files under `references/`, or sandboxed containers? The sandboxing cost differs by an order of magnitude.
6. **`stale_after` defaults.** The spec gives none. Require one per type in the registry, or leave it optional and accept that most concepts will never carry one?
7. **Advisory lock `880412`** is proposed and verified against nothing. Confirm it is unused before checking it in.
8. **Where does the receipt live?** Explicitly *not* in the bundle. We propose the ledger — but a receipt carrying `result` may contain confidential values, so it needs its own retention and masking rule.
9. **Do we contribute the typed-edge extension upstream?** OKF is vendor-neutral and in the open. Our seven families are the layer the spec lacks. Proposing them costs little and would make our export lossless.

---

*Companion reading: [Understanding_The_Context_Graph.md](../Understanding_The_Context_Graph.md) explains these concepts in plain words; [the HR walkthrough](../Understanding_The_Context_Graph_HR_Walkthrough.md) applies them to real data.*
