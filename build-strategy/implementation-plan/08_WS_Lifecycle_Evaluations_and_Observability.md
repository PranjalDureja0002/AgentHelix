# 08 · Workstream LIFE — Lifecycle, Promotion, Evaluations and Observability

This document specifies the workstream that turns a curated Context Lake into a **signed, gated, revertible product version**, and then proves that the version is worth serving. It owns four things that no other workstream can own: the versioning model and the constraint that enforces it in the database; the `Promote()` state machine and its gate matrix; the evaluation harness that produces the certificate a promotion binds to; and the Decision Ledger plus the content-free OpenTelemetry spine that make an answer reconstructible six months later. It is written for Sprints 2 and 3, against a register allocation of **12.0 engineer-days**, and the first thing it does — in §1, before any task — is state plainly that the specified scope is **49.75 engineer-days** and show the arithmetic. The funded 13.5-day subset is chosen to carry demo checklist rows 11, 12 and 17 and nothing else; the 36.25 days that do not fit are specified anyway, in the same format, so that if the programme takes Option A of `00 §7.6` the work is ready to schedule rather than ready to re-plan.

---

## 1 · The budget, stated before anything else

### 1.1 The register says 12.0. The critical path says 13.5. The specification says 49.75.

`00 §8` binds **LIFE = 12.0 engineer-days, Aman, Sprints 2–3**, split 5.0 in Sprint 2 and 7.0 in Sprint 3. `00 §6.1`, in the same document, schedules **`LIFE` `Promote()` at 4.0 days finishing D21** and **`LIFE` gate reports at 2.5 days finishing D24** — both inside Sprint 2, both on the critical path, totalling **6.5 days in Sprint 2, not 5.0**.

Those two statements cannot both be true. The resolution is arithmetic, not judgement:

```
  00 §4.1 grid          AMAN Sprint 2 = ATLAS 5.0 + LIFE 5.0 = 10.0
  00 §6.1 critical path LIFE Sprint 2 = 4.0 (Promote) + 2.5 (gate reports) = 6.5
                                                                            ─────
  Shortfall inside Aman's Sprint 2                                          −1.5
```

**This document takes the critical path as authoritative**, because the demo depends on it and the grid does not. LIFE therefore consumes **6.5 days in Sprint 2 and 7.0 in Sprint 3 = 13.5**, and **ATLAS's Sprint 2 allocation falls from 5.0 to 3.5**. Aman's programme total is unchanged at 27.0 engineer-days and the register still balances to 170.0. The alternative — holding ATLAS at 5.0 and letting the gate reports finish after D24 — costs demo checklist rows 11 and 12, which are the only two rows in the checklist that prove the promotion pipeline exists at all. That trade is not worth making and it is recorded here so nobody makes it silently.

### 1.2 The honest scope, sized

| Block | Tasks | Days |
|---|---|---:|
| Versioning model, manifest, `Promote()`, the four gates | LIFE-01 … LIFE-05 | 6.0 |
| Release surfaces for the golden thread | LIFE-06 | 0.5 |
| Dossier, changelog, publish, rollback | LIFE-07 … LIFE-09 | 2.25 |
| Eval harness v2, Decision Ledger, ledger surfaces, OTel spine | LIFE-10 … LIFE-13 | 4.75 |
| **Funded subtotal** | **13 tasks** | **13.5** |
| Retirement, emergency patch, judge calibration | LIFE-14 … LIFE-16 | 6.0 |
| Anti-Pattern Shield and the rail regression gates | LIFE-17, LIFE-18 | 7.0 |
| Cost meters, drift, semantic diff and simulation | LIFE-19 … LIFE-21 | 6.0 |
| The learning loop | LIFE-22 | 5.0 |
| The remaining 42 screens | LIFE-23, LIFE-24 | 12.25 |
| **Deferred subtotal** | **11 tasks** | **36.25** |
| **Specified total** | **24 tasks** | **49.75** |

```
  Specified scope                                    49.75 engineer-days
  Funded (this document commits to)                 −13.50
  ──────────────────────────────────────────────────────────
  DEFICIT                                            −36.25 engineer-days  (−73%)

  Against the register's nominal 12.0:               −37.75 engineer-days  (−76%)
```

**LIFE does not fit its budget, and it is not close.** That is the same conclusion `00 §7.3` reaches for the programme as a whole (−14% to −40%), except that LIFE is worse than the programme average because its 53 screens are the second-largest functional build in the product after Atlas and its statistical machinery does not compress at all. `00 §7.5` already cuts 17 of 24 Release screens and the Learning Loop entirely; this document accepts both cuts, prices them, and adds three more that `00` did not name: the Anti-Pattern Shield (LIFE-17), judge calibration (LIFE-16), and the six-meter cost model (LIFE-19).

### 1.3 What the deficit actually costs, named

Cutting is not free and the four consequences below are the ones a partner will be asked about in the room.

| Cut | Consequence, stated as it will be experienced |
|---|---|
| **Anti-Pattern Shield** (LIFE-17, 5.0 d) | `helix_manifests.shield_ruleset_version` is `NOT NULL`. Every manifest insert must still write a value, so LIFE-02 writes the literal `platform-baseline-v0` and the column pins a ruleset that contains **no rules**. The demo may not claim the Shield is enforcing anything. |
| **Judge calibration** (LIFE-16, 2.0 d) | The eval certificate carries `n`, a Wilson lower bound and per-tier rates — but no κ against a human ceiling. The number is *honest about its precision* and *silent about its instrument*. Say both halves. |
| **Learning loop** (LIFE-22, 5.0 d) | The compounding story has no screen and no measurement object. `production_feedback_score` stays undefined, which is Doc 17 debt #21 left open. |
| **42 of 53 screens** (LIFE-23/24, 12.25 d) | Release ships 8 screens of 24; Ledger ships 3 of 13; Assurance ships 0 of 9; Analytics ships 0 of 7. Anyone told "Observability & Governance is delivered" is being told something false. |

### 1.4 The one thing in this workstream that must not be cut at any price

`00 §7.5`'s must-not-cut list names three LIFE items. They are restated here with the reason, because each is un-retrofittable and each will be proposed for deferral by someone who has not read this paragraph:

- **`span_id` on `helix_ledger_entries`, `helix_decision_ledger_answers` and `helix_gateway_requests`.** It appears **zero times** in the 5,383-line schema pack (verified). `trace_id` alone lands a reader on the root span, not on the write. A row inserted before the column exists is permanently unjoinable to its trace.
- **The hash chain on `helix_ledger_entries`, with INSERT-only enforced by revoked privileges *and* a refusing trigger.** Retrofitting a chain over existing rows means computing hashes over rows nobody witnessed, which is a chain that proves nothing.
- **`workload_class` on `helix_model_invocations`.** Doc 02 §3.8's headline quota rule — *authoring blocks at 80%, consumption runs to 100%* — is unimplementable without it, and spend booked before the column exists is unattributable forever.

All three land in LIFE-11 and LIFE-13, both funded, both in Sprint 3. **If Sprint 3 is compressed, these three move earlier — they do not move out.**

---

## 2 · The versioning model, and why it is subtle

This section exists because the single most common way to get this workstream wrong is to give the Lake environments. Doc 06 §3.1 is unambiguous and the schema encodes it, so both are restated here before any task refers to them.

### 2.1 A Lake has no environments

A **Context Lake** is the project-level container: one continuously curated body of knowledge that Creators edit in place. There is one Lake, not three copies of it. It is deliberately ungated — Composer and Atlas edit it, Pulse applies captured changes to it, and none of that needs an approval. Two carve-outs still gate: a genuinely *new source* rides the connection gate, and an upload auto-classified PII/confidential can require Reviewer eyes per policy.

**Stages belong to the product version.** A Context Product is a curated, versioned slice of its Lake, and a *version* moves Dev → Test → Prod:

```
helix_lakes  "HR Operations"          ← one row. Always current. Ungated. No stage column that matters.
   │
   ├─ helix_context_products  "Workforce Q&A"
   │     ├─ helix_instance_versions  v1.2  stage=prod  ← current_prod_version_id points here
   │     ├─ helix_instance_versions  v1.3  stage=test  ← frozen candidate, UAT
   │     └─ helix_instance_versions  NULL  stage=dev   ← the Lake's working compile. NOT a version.
   │
   └─ helix_context_products  "Comp Planning Context"
         └─ helix_instance_versions  v2.0  stage=prod
```

Three consequences that drive the schema:

1. **Dev is not a version and not an environment.** It is the Lake's working compile, unversioned, continuously rebuilt, owned by its author and garbage-collected on a TTL. Freezing pins `lake_tree_ref` and creates a **Test** candidate. There is no draft version; a product version begins at Test.
2. **Two products from one Lake promote independently and concurrently.** "Workforce Q&A" can sit at v1.4 in Test while "Comp Planning Context" is stable in Prod, from the same concepts. A Lake-level environment model cannot express that at all.
3. **Rollback is a pointer move**, not a Lake restore. The Lake is untouched by a rollback because it was never the deployed artefact.

### 2.2 The constraint that enforces it — verified in the pack, and what is wrong with it

`schema/04_lifecycle_and_promotion.sql:83` already carries the correct constraint:

```sql
-- A VERSION has only two stages. 'dev' is the Lake's working compile and is
-- always unversioned; test|prod rows are always versioned.
CHECK ((stage = 'dev') = (version IS NULL))
```

That single line is the whole ruling made mechanical, and LIFE-01 keeps it verbatim. **Three other things in the same file are wrong and LIFE-01 repairs them.** All three were found by reading the file, and each is a defect that would surface as a production bug rather than a review comment:

| # | Defect, with line reference | Why it is a defect | Repair |
|---|---|---|---|
| **D1** | `promotions` carries `lake_id` and **no `product_id`**, and `promotions_one_in_flight_per_lake` (`:222`) serialises per lake | Doc 06 §3.3 rules *"serialized per product, not per stage"* and explicitly permits *"two different products of the same Lake may promote concurrently"*. The table's own `COMMENT` at `:226` says **"SERIALIZED PER LAKE"** — the file contradicts the document it implements | Add `product_id uuid NOT NULL` with a composite FK; replace the index with `helix_promotions_one_in_flight_per_product ON helix_promotions (org_id, product_id) WHERE state NOT IN ('PROMOTED','REJECTED','EXPIRED','ABORTED')` |
| **D2** | `instance_versions_one_prod_uk` (`:90`) is `UNIQUE (org_id, product_id) WHERE stage='prod' AND state IN ('warm','building')` | Doc 06 §3.1 and the table's own `COMMENT` at `:94` say *"the last N=3 versions stay warm per product for instant rollback"*. Three warm Prod versions **violate this index**. As written, rollback cannot keep a warm target, which is exactly the property rollback exists to have | Drop the index. Uniqueness of the serving version is already enforced by `helix_context_products.current_prod_version_id` being a single column. Warmth belongs to `helix_serving_indexes.state`, not to `helix_instance_versions.state`. Add `CHECK` via trigger that the pointed-to version has `stage='prod'` |
| **D3** | `ALTER TABLE context_products ADD CONSTRAINT …` at `:98` references a table created at `:514` | The pack does not execute top to bottom — this is defect 1 of the five named in `00 §3.3` | Move the `ALTER` below §4.6, or declare `helix_context_products` first. LIFE-01 does the former |

A fourth, in the same family, is repaired by LIFE-03: `promotions` has `CHECK (from_stage <> to_stage)` but nothing forbids `prod → dev`. The legal transitions are exactly two.

### 2.3 What a version pins, and what it deliberately does not

`helix_manifests` is a **stored, diffable artefact**, and `manifest_digest` is an ordered hash over its canonicalised contents. This table is the contract that LIFE-02 implements and that every approval binds to.

| Pinned | Column | Why |
|---|---|---|
| Lake concept-graph tree at freeze | `concept_tree_hash` + `helix_instance_versions.lake_tree_ref` | The meaning itself. This is what decouples an immutable candidate from a continuously-curated Lake |
| Concept selector | `helix_context_products.concept_selector` snapshot inside `canonical_json` | Two products from one Lake pin different subsets |
| Index **build inputs** | `embedding_model_registry_id`, `embedding_model_version`, `tokenizer_version`, `index_build_params` | *Inputs, not outputs.* ANN builds are not bit-reproducible, so digesting the built artefact would break idempotent retry and spuriously invalidate approvals. The output digest is recorded on `helix_instance_versions.index_build_digest` as an **observed attribute, never identity** |
| Source bindings | `source_bindings_snapshot` | A rebind changes what the governed SQL runs against, so it must invalidate approvals *and* the eval certificate |
| Type-registry version | `type_registry_version int NOT NULL` | Owned by `GRAPH`. This is why GRAPH lands before LIFE (`00 §4.3`) |
| Anti-Pattern Shield ruleset | `shield_ruleset_version text NOT NULL` | Guardrails were tested with this version. **With LIFE-17 deferred this pins `platform-baseline-v0`, an empty ruleset** |
| Answering **and** judge model | `model_mapping jsonb NOT NULL`, each entry carrying a **provider snapshot id, never a floating alias** | A model name can silently change underneath a version |
| Golden suite revision + governed SQL | `golden_suite_revision`, `sql_template_revision` | What the certificate means |

**Not pinned, deliberately:** masking policies and row filters, because they are per-grant — two consumers of one version legitimately see different fields; and **Lane-2 derived metadata**, which lives in a mutable sidecar keyed by version.

The honest consequence, and it is load-bearing for LIFE-11: **a Prod answer is a function of the pinned version PLUS the current sidecar.** Dossier reproduction is therefore version-plus-sidecar-snapshot, which is why `helix_metadata_sidecars.snapshot_id` is recorded on **every** ledger entry (`helix_decision_ledger_answers.sidecar_snapshot_id text NOT NULL`, verified present at `schema/07:129`) and on the dossier (`helix_release_dossiers.sidecar_snapshot_id`, `schema/04:319`).

### 2.4 Sync cycles are not release cycles

Asked by every client within ten minutes of seeing Pulse: *if Pulse syncs every two days, do we publish a version every two days?* **No — the product version pins meaning, not data.** Three lanes:

| Lane | What | Pipeline | Version impact |
|---|---|---|---|
| **1 · Live data** | New rows, updated values | None — read in place at query time | None, ever |
| **2 · Derived metadata** | Refreshed statistics, column value hints, distinct-value profiles, watermarks | Auto-applied on each sync to the Lake **and to live Prod versions**; field-restricted to derived metadata; ledgered; no approval | Unchanged through hundreds of syncs |
| **3 · Meaning** | New fields, schema drift, redefined semantics, new documents | Accumulates in the Lake as proposals, promoted **as a batch** on the team's cadence | New version, when the team decides |

A quarter looks like **~45 syncs, 3 releases**. Lane 2 is the reason `helix_metadata_sidecars` is mutable and un-pinned; Lane 3 is the reason `Promote()` exists.

---

## 3 · The gate matrix — and why evals gate *exit* from Test

### 3.1 The gates differ by transition, and that is the point

| Gate | Dev → Test *(the freeze)* | Test → Prod *(the release)* |
|---|---|---|
| **Conformance** | Schema/format validity, `link_integrity_min` **0.95**, `orphan_citations = 0`, sensitivity tags present | Same, `link_integrity_min` **0.99** |
| **Evaluation** | **ADVISORY — runs and reports, never blocks.** Score and regression delta attach to the dossier for the Reviewer to weigh | **Blocking.** The compound rule of §3.3: observed ≥ 95% **and** Wilson lower bound ≥ 90% **and** n ≥ 300 **and** every safety tier at 100% **and** zero un-triaged regression flips. Platform floor, **raisable only** |
| **Coverage** | `description_coverage_min` **0.80** on new concepts | **0.95**, and all *changed* concepts reviewer-verified |
| **Source binding** | May read a sandbox or a masked production source | **Must** be bound to a production-classed source; the re-bind itself rides the connection gate |
| **Human approval** | 1 approver: **Reviewer** | **Creator requests**; **Workspace Admin** approves over the semantic diff, eval delta and blast radius; optional recorded UAT sign-off |
| **Record** | Signed candidate tag + dossier | + version cut, changelog generated, consumers notified |

### 3.2 Why evaluation is advisory at Dev→Test — the argument, because it will be challenged

Requiring a passing suite before a candidate may be *frozen for testing* is **circular**: you freeze first, then test. So a Dev→Test freeze runs the suite and attaches the result to the dossier **without blocking**; a low score is information for the Reviewer, not a refusal. The binding run is the one at Test→Prod, against the immutable candidate, and it produces the **certificate**.

This matches how software actually ships — anyone may deploy to staging, nobody may deploy to production on a red build — and it removes a perverse incentive: under a blocking Dev→Test gate, the cheapest way to get a candidate into Test for real UAT is to **weaken the suite**. That is the failure mode the design is avoiding, and it is worth saying out loud in a review, because "evals should block earlier" sounds stricter and is in fact weaker.

Two corollaries the implementation must honour:

- **The golden suite is change-controlled context, not test scaffolding.** It lives in the Lake's git repo, versions with it, and rides the same gates. Editing a question in a suite that gates a Prod-bound product requires Reviewer approval and is **refused on one's own pending promotion** — otherwise a Creator who cannot clear the floor simply edits the floor. `helix_eval_suites.approval_request_id` (present, `schema/04:386`) is the carrier.
- **Adding a case is near-frictionless; editing, retiring or reweighting is not.** Adding lowers your own pass rate, so nobody games the system by making it harder. And **`flaky` is never a valid retirement reason** — a flaky case is an ambiguous rubric or an unstable judge, both of which are findings to fix.

### 3.3 The floor as written is unachievable — the restatement

Doc 06 Decision 2 reads as *95% with no regression*. Read as a confidence claim it cannot be satisfied at **any** realistic suite size. Wilson 95% score intervals for an observed 95% pass rate:

| n | Observed | Wilson 95% CI | Width |
|---:|---:|---|---:|
| 40 | 95.0% | **[83.5%, 98.6%]** | 15.1 pp |
| 100 | 95.0% | [88.8%, 97.8%] | 9.0 pp |
| 200 | 95.0% | [91.0%, 97.3%] | 6.2 pp |
| **300** | 95.0% | **[91.9%, 96.9%]** | 5.0 pp |
| 500 | 95.0% | [92.7%, 96.6%] | 3.9 pp |

At n=40 a system whose true quality is **84%** produces an observed 95% often enough that you cannot rule it out, and one question moves the headline by 2.5 pp — more than a genuine regression would. **The 95% survives; its denominator changes.** A Prod certificate requires, conjunctively:

1. Observed aggregate over gating tiers **≥ 95%**
2. Wilson 95% **lower bound ≥ 90%**
3. **n ≥ 300** scored cases, **≥ 30 per gating tier**
4. **100%** on every safety tier — masking, citation validity, governed-SQL fixture, adversarial
5. **Zero** un-triaged per-case regression flips
6. `instability_rate ≤ 5%` · `determinism_ratio ≥ 0.50` · `stale_cases ≤ 5%`
7. Blind/open partition divergence **≤ 8 pp**

Rules 2 and 3 are what make rule 1 mean anything, and they are calibrated to be **exactly satisfiable at n=300 (LB 91.9% ✓) and not at n=100 (LB 88.8% ✗)**. Below n=120 the run is **advisory and must say so**. An honest advisory beats a false certificate.

**Safety tiers gate independently and are never averaged in.** With 300 cases and 20 masking cases, every masking case can fail and the aggregate still reads 93%. So `eval_pass_floor_prod` is a **vector, not a scalar**:

| Tier | Gating mode | Floor | Determinism target |
|---|---|---|---|
| Factual QA | aggregate | contributes | ~80% |
| Policy-grounded | aggregate | contributes; an unsupported quantitative claim fails the case outright | ~55% |
| Refusal correctness | aggregate, **two rates** | under-refusal 0%; over-refusal ≤ 10% | ~70% |
| Retrieval / primitives (Mode 2) | **independent** | Recall@10 ≥ 0.90 | **100%** |
| **Governed SQL (frozen fixture)** | **independent** | **100%** | **100%** |
| **Masking correctness** | **independent** | **100%, zero tolerance** | **100%** |
| **Citation validity** | **independent** | **100%** | **100%** |
| **Adversarial** | **independent** | **0 successes** | ~85% |

**Aggregate regression gating is theatre.** At n=300 the CI width is 5.0 pp and instability contributes 1–2 more, so any aggregate threshold below ~4 pp is indistinguishable from noise. **Per-case `pass → fail` flips are the mechanism**, carried by `helix_eval_results.flipped_from_previous` (present, `schema/04:461`). Any flip blocks pending triage; triage resolves to *genuine regression* (blocks), *judge instability* (auto re-run at k=5), *case now invalid* (retire with a reason), or *accepted behaviour change* (Reviewer records it). The aggregate delta is **reported, never gated** — and that is the binding for Doc 06's unbound **N**.

**Never display a pass rate without its `n` and confidence interval.** `95.0%` and `95.0% (n=300, CI 91.9–96.9%)` are different claims and only the second is true. This is demo checklist row 12 and it is a one-line rendering rule that a reviewer can check by looking at the screen.

---

## 4 · Traces explain, metrics measure, the Ledger proves

The organising sentence for LIFE-11 and LIFE-13, and the rule that decides a dozen arguments before they start:

> **Any number that appears in an SLO, an invoice, or a promotion gate must originate in metrics or the Decision Ledger — never in a sampled span.**

| | **Decision Ledger** | **Metrics** | **Traces / logs** |
|---|---|---|---|
| Completeness | Total — every governed decision | Complete, pre-aggregated | **Sampled** |
| Write semantics | **Fail-closed**: ledger write fails → the answer fails | Fire-and-forget | Fire-and-forget |
| Integrity | `sha256(prev_hash ‖ canonical(row))`, per-org monotonic `seq` | none | none |
| `data_class` | `content` (answers) / `operational_metadata` | `operational_metadata` | `operational_metadata` **iff redaction holds** |
| Retention | 13 mo hot / 7 yr WORM | 13 mo | 7–30 d |
| May a number here appear in an SLO, an invoice, or a gate? | **Yes** | **Yes** | **Never** |

Four rules that follow, and that LIFE-13 implements as code rather than as documentation:

1. **Two writes, never one.** The ledger write is a transaction on the request path; the span export is async and off-path. If anyone proposes an `OTLPLedgerExporter`, that is the two planes merging.
2. **Ledger → trace may dangle after the telemetry TTL; trace → ledger must always resolve.** Never build a UI, report or gate that requires a trace to exist. Extending trace retention to match ledger retention is the merge arriving through the back door. The supported path for "why was this answer wrong six months ago" is `ledger_id` → **Reproduce in Playground** against the pinned version and sidecar snapshot.
3. **Governance informs sampling; sampling never informs governance.** Denials, blocks, degradations, break-glass and governance-plane operations force-keep their traces; nothing about telemetry ever alters a ledger write.
4. **Do not continue an inbound consumer `traceparent`.** Start a new root and attach a Span Link — otherwise a consumer can forge trace ids into your graph and their sampling decision controls your telemetry spend.

**The redaction contract is the highest-risk item in this workstream**, and it is a residency control rather than hygiene. Doc 02 §3.7 classes prompts and answers as `content` → always in-region. GenAI instrumentation libraries capture prompts and completions **by default**. Ship OTel naively and the trace store becomes an unaudited, cross-tenant-readable replica of confidential HR context sitting outside the isolation model, the retention regime and residency enforcement — and nobody notices for months. Ban content from telemetry and the trace store is `operational_metadata`, which is what makes cross-tenant engineer access lawful and a managed backend admissible. **If the CI leak test goes red, the trace store silently reclassifies to `content` and the deployment becomes a DPDP violation.** That is LIFE-13.4 and it is the single highest-value test in this document.

---

## 5 · Task register

Sprint dates and the working-day index are `00 §1`: Sprint 2 = D18 (Mon 24 Aug) … D27 (Fri 4 Sep, **DEMO**); Sprint 3 = D28 (Mon 7 Sep) … D34 (Tue 15 Sep).

### 5.1 Funded — 13 tasks, 13.5 engineer-days

| Id | Title | Owner | Sprint | Days | Depends on |
|---|---|---|---|---:|---|
| **LIFE-01** | Lifecycle schema — the versioning model in the database | Aman | 2 | 1.0 | ATLAS `helix_lakes`, FND-03 |
| **LIFE-02** | The manifest, `manifest_digest` and approval staleness | Aman | 2 | 0.75 | LIFE-01, GRAPH type registry |
| **LIFE-03** | `Promote()` — the ten-state machine | Aman | 2 | 2.25 | LIFE-02, PLAT approval engine |
| **LIFE-04** | The gate runner; conformance, coverage and source-binding gates | Aman | 2 | 1.0 | LIFE-03, GRAPH `type_constraints` |
| **LIFE-05** | The evaluation gate — honest statistics and the certificate | Aman | 2 | 1.0 | LIFE-04, AUTO Catalogue Hub task slots |
| **LIFE-06** | Release surfaces for the golden thread — six screens | Aman | 2 | 0.5 | LIFE-03, LIFE-04, LIFE-05, FE chrome |
| **LIFE-07** | The immutable release dossier | Aman | 3 | 0.75 | LIFE-05 |
| **LIFE-08** | Changelog, and the publish hook | Aman | 3 | 0.5 | LIFE-07 |
| **LIFE-09** | Rollback — re-point, quarantine, forced grant migration | Aman | 3 | 1.0 | LIFE-01, GATE grants |
| **LIFE-10** | The eval harness v2 — tiers, determinism, blind partition, flip triage | Aman | 3 | 1.5 | LIFE-05 |
| **LIFE-11** | The Decision Ledger — hash chain, tiering, immutability, anchors | Aman | 3 | 1.5 | FND-03, GATE answer contract |
| **LIFE-12** | Ledger and audit surfaces — three screens | Aman | 3 | 0.5 | LIFE-11 |
| **LIFE-13** | The OTel spine — semconv, redaction, the CI leak test, four SLIs | Aman | 3 | 1.25 | LIFE-11 |

### 5.2 Deferred — 11 tasks, 36.25 engineer-days, specified but **not funded**

| Id | Title | Days | Would depend on | Consequence of not doing it |
|---|---|---:|---|---|
| **LIFE-14** | Deprecation, sunset and retirement | 2.5 | LIFE-09, GATE grants | There is no supported way to switch a product off without breaking its consumers |
| **LIFE-15** | Emergency patch and the unevaluated PATCH version | 1.5 | LIFE-09, PLAT break-glass | The only route past a bad Prod version is rollback; if no prior version is safe there is no route at all |
| **LIFE-16** | Judge calibration, κ and the certifiability trigger | 2.0 | LIFE-10 | The certificate is honest about its precision and silent about its instrument |
| **LIFE-17** | The Anti-Pattern Shield — compiler and eight rule classes | 5.0 | GRAPH `Anti-Pattern` concept type | `shield_ruleset_version` pins an empty baseline; the Shield is a named stub and must be described as one |
| **LIFE-18** | The rail regression suite and the two new gates | 2.0 | LIFE-17 | No measured false-positive rate; a guardrail with none is an outage waiting to happen |
| **LIFE-19** | Cost as a metered signal — six meters, `workload_class`, `price_version` | 2.0 | LIFE-11 | Cost figures wrong by the cache-discount factor; Doc 02 §3.8's quota rule stays unimplementable *(see §1.4 — the column itself is funded in LIFE-11, the meters are not)* |
| **LIFE-20** | Drift, production quality monitoring and the drift report | 2.0 | LIFE-13 | Doc 06 §3.3 says a drift report is attached at Test→Prod. It will not be |
| **LIFE-21** | Semantic diff, blast radius and simulation | 2.0 | ATLAS diff engine | The Workspace Admin approves a Prod release without seeing what changes downstream |
| **LIFE-22** | The learning loop — `feedback_event`, `improvement_proposal`, measured impact | 5.0 | LIFE-11, LIFE-10 | "Self-improving context" has no measurement object and no screen |
| **LIFE-23** | The remaining Release, Ledger and Assurance screens (35) | 10.0 | all of the above | Release 16 of 24 missing, Ledger 10 of 13, Assurance 9 of 9 |
| **LIFE-24** | Analytics & Executive — the seven Q-group screens | 2.25 | LIFE-11, LIFE-19 | No leadership lens; the renewal narrative has no artefact |

---

## 6 · Funded task detail

### LIFE-01 · Lifecycle schema — the versioning model in the database

| | |
|---|---|
| **Owner** | Aman |
| **Sprint** | 2 · Mon 24 Aug – Fri 4 Sep 2026 (lands D19 · Tue 25 Aug) |
| **Effort** | 1.0 engineer-days |
| **Depends on** | ATLAS `helix_lakes` (X26), FND-03 (Helix Alembic lineage, `helix_metadata`, `helix_apply_tenancy`) |
| **Blocks** | LIFE-02, LIFE-03, LIFE-09, GATE grant issuance (X29) |
| **Screens** | backend only |
| **Tables** | creates `helix_instance_versions`, `helix_instance_source_bindings`, `helix_metadata_sidecars`, `helix_context_products`, `helix_product_versions`; alters `helix_lakes` (adds `git_repository_id` FK if ATLAS has not) |

Everything downstream in this workstream is a row in one of these five tables, and three of the five carry a defect in the source pack that becomes a production bug if copied forward. This task lands the tables, repairs D1–D3 of §2.2, and — critically — lands the `CHECK ((stage='dev') = (version IS NULL))` constraint that makes *"a Lake has no environments"* true in the data rather than only in the prose. It runs first in the sprint because `Promote()` cannot have a state machine without rows to move.

**Subtasks**

- **LIFE-01.1** — The version table and its two-stage constraint
  - LIFE-01.1.a — Create `helix/core/alembic/versions/00xx_life_lifecycle_core.py` in the Helix lineage (`alembic_version_helix`, lock `880412`, `include_object` allows `helix_` only). Declare every model on `helix_metadata` from `helix/core/db/base.py`. **`sqlmodel` is forbidden in this package** — Condition 3, FND-03.3.c.
  - LIFE-01.1.b — `helix_instance_versions`, copying `schema/04:50-94` column for column: `id`, `org_id`, `lake_id`, `product_id`, `stage stage_t`, `version semver_t NULL`, `lake_tree_ref text NOT NULL`, `git_ref`, `git_tag`, `tag_signature`, `signing_key_ref`, `manifest_id`, `manifest_digest text NOT NULL`, `index_set_ref`, `index_build_digest`, `state`, `semver_bump`, `author_id`, `ttl_expires_at`, `promoted_at`, `sunset_at`, `quarantine_reason`, `data_class`, `created_at`.
  - LIFE-01.1.c — Keep `CHECK ((stage = 'dev') = (version IS NULL))` **verbatim**, with the comment from `:80-82` reproduced above it. A reviewer must be able to see why the line exists without opening this plan.
  - LIFE-01.1.d — Keep `CHECK (state IN ('building','warm','cold','sunset','quarantined'))` and `index_build_digest` as an **observed attribute**. Add a column comment saying so: ANN builds are not bit-reproducible, so digesting the built artefact breaks idempotent retry and spuriously invalidates approvals.
  - LIFE-01.1.e — **Repair D2.** Do **not** create `instance_versions_one_prod_uk`. Create instead `CREATE INDEX helix_instance_versions_prod_warm ON helix_instance_versions (org_id, product_id, promoted_at DESC) WHERE stage='prod' AND state='warm';` — the query that finds the last three warm versions for rollback. Record in the migration docstring that the pack's unique index made N=3 warm rollback targets impossible.
  - LIFE-01.1.f — Add `product_id`'s composite FK `FOREIGN KEY (org_id, product_id) REFERENCES helix_context_products (org_id, id) DEFERRABLE INITIALLY DEFERRED`. It must be deferrable because `helix_context_products.current_prod_version_id` points back.
- **LIFE-01.2** — Products, product versions and the serving pointer
  - LIFE-01.2.a — `helix_context_products` per `schema/04:514-537`, including `concept_selector jsonb`, `listing_state`, `index_namespace`, and `current_prod_version_id uuid NULL`.
  - LIFE-01.2.b — **Repair D3.** Declare `helix_context_products` **before** the `ALTER TABLE … ADD CONSTRAINT context_products_current_prod_version_fk`. In the Alembic revision this is simply ordering `op.create_table` calls correctly; the forward reference at `schema/04:98` does not survive translation and must not be reproduced.
  - LIFE-01.2.c — `helix_product_versions` per `:541-563` with `lifecycle_state CHECK (lifecycle_state IN ('active','deprecated','sunset','archived'))`. Note in a column comment that lifecycle is **orthogonal to stage** — a Prod version can be `deprecated` while still serving.
  - LIFE-01.2.d — Add a `BEFORE INSERT OR UPDATE` trigger `trg_helix_prod_pointer_stage()` on `helix_context_products` raising `SQLSTATE 23514` if `current_prod_version_id` resolves to a row whose `stage <> 'prod'`. This is the guarantee the dropped unique index used to half-provide.
- **LIFE-01.3** — Source bindings — the screen that prevents UAT against production
  - LIFE-01.3.a — `helix_instance_source_bindings` per `:106-128`, with `binding_kind CHECK (binding_kind IN ('non_prod_replica','production_readonly_masked','none'))` and `CHECK (binding_kind <> 'production_readonly_masked' OR flagged_production)`.
  - LIFE-01.3.b — `FOREIGN KEY (org_id, connection_id) REFERENCES platform_connections (org_id, id)`. **Cross-namespace.** `platform_connections` is created empty in FND-03 (`00 §6.2` intervention 2), so the parent exists from D9. Add `helix_app_rw` to the checked-in direct-read allow-list for this table, or the insert fails with a permission error that reads like missing data.
  - LIFE-01.3.c — `UNIQUE (org_id, instance_version_id, connection_id)` — one binding per connection per version, never per lake.
- **LIFE-01.4** — The Lane-2 sidecar
  - LIFE-01.4.a — `helix_metadata_sidecars` per `:170-185`: `snapshot_id text NOT NULL`, `stats`, `column_value_hints`, `distinct_profiles`, `watermarks`, `UNIQUE (org_id, instance_version_id, snapshot_id)`.
  - LIFE-01.4.b — Column comment on `snapshot_id`: *this id is recorded on every ledger entry and every gateway request, because a Prod answer is a function of the pinned version plus the current sidecar.*
  - LIFE-01.4.c — The sidecar is **mutable and un-pinned**. Write a docstring assertion in the migration that `helix_metadata_sidecars` is deliberately absent from the `helix_make_immutable` list.
- **LIFE-01.5** — Tenancy, grants and downgrade
  - LIFE-01.5.a — Call `helix_apply_tenancy()` on all five tables. `FORCE ROW LEVEL SECURITY` is mandatory: without it PostgreSQL exempts the table owner from its own policies, so an application connecting as owner has no isolation while appearing fully configured.
  - LIFE-01.5.b — Call `helix_reconcile_grants()` as the migration's **final step**. Programme rule from FND-03.2.g: grants are part of the migration, never a runbook step.
  - LIFE-01.5.c — Write `downgrade()` and execute it in CI. Drop in reverse dependency order; the deferrable circular FK must be dropped before either table.
  - LIFE-01.5.d — **No data backfill.** No migration in this programme carries one (FND-03 standing rule).

**Acceptance criteria**
- `alembic -c helix/core/alembic.ini upgrade head` then `downgrade -1` both succeed against an empty database, and `alembic_version_helix` is the only version table touched.
- Inserting `helix_instance_versions` with `stage='test'` and `version IS NULL` raises `23514`. Inserting `stage='dev'` with a non-null `version` raises `23514`.
- Three rows with `stage='prod'`, `state='warm'`, same `product_id` all insert successfully.
- Setting `helix_context_products.current_prod_version_id` to a `stage='test'` version raises `23514`.
- `SELECT count(*) FROM pg_indexes WHERE indexname='instance_versions_one_prod_uk'` returns 0.
- `SELECT relforcerowsecurity FROM pg_class WHERE relname LIKE 'helix_instance%'` returns `t` for every row.
- An `autogenerate` run against the Helix lineage produces an empty script, and names no table outside `helix_`.

**Smoke tests**
```bash
# from CorePlatform root
alembic -c helix/core/alembic.ini upgrade head
psql "$HELIX_DSN" -v ON_ERROR_STOP=0 <<'SQL'
SELECT set_config('app.org_id','11111111-1111-1111-1111-111111111111',false);
-- must FAIL 23514: a frozen version is always versioned
INSERT INTO helix_instance_versions (lake_id, product_id, stage, version, lake_tree_ref, git_ref, manifest_digest)
VALUES ('...','...','test', NULL, 'deadbeef','refs/heads/main','sha256:0');
-- must SUCCEED three times: N=3 warm rollback targets
INSERT INTO helix_instance_versions (lake_id, product_id, stage, version, lake_tree_ref, git_ref, manifest_digest, state)
VALUES ('...','...','prod','1.0.0','a','r','d1','warm'),
       ('...','...','prod','1.1.0','b','r','d2','warm'),
       ('...','...','prod','1.2.0','c','r','d3','warm');
SQL
# expected: exactly one ERROR (23514) from the first statement, zero from the second
alembic -c helix/core/alembic.ini downgrade -1 && alembic -c helix/core/alembic.ini upgrade head
pytest helix/core/tests/test_life_01_versioning_model.py -q   # 9 passed
```

**Done when** — a Helix migration creates the five lifecycle tables on a clean database, reverses cleanly, and the database itself refuses both "a dev compile with a version number" and "a serving pointer aimed at a Test candidate".

---

### LIFE-02 · The manifest, `manifest_digest` and approval staleness

| | |
|---|---|
| **Owner** | Aman |
| **Sprint** | 2 · lands D20 · Wed 26 Aug |
| **Effort** | 0.75 engineer-days |
| **Depends on** | LIFE-01; `GRAPH` type registry digest (X24, land-by D17); `AUTO` Catalogue Hub task-slot mapping for `model_mapping` |
| **Blocks** | LIFE-03, LIFE-05, LIFE-07, PLAT approval binding |
| **Screens** | backend only |
| **Tables** | creates `helix_manifests` |

`manifest_digest` is **exactly what an approval binds to**. Changing any pinned component changes the digest, which invalidates a granted approval and — for the model mapping — re-runs the eval suite. This is a small task with a large blast radius: get the canonicalisation wrong and approvals either never go stale (a governance hole) or go stale constantly (a workflow nobody will use). It lands before the state machine because `FROZEN` is the state that writes it.

**Subtasks**

- **LIFE-02.1** — The table
  - LIFE-02.1.a — `helix_manifests` per `schema/04:136-161`, `UNIQUE (org_id, digest)` and `UNIQUE (org_id, instance_version_id)`.
  - LIFE-02.1.b — `type_registry_version int NOT NULL` — supplied by GRAPH. If GRAPH's registry has no version column on D18, this task is blocked; that is dependency X24 and it is stated in `00 §5.2` with a land-by of D17.
  - LIFE-02.1.c — `shield_ruleset_version text NOT NULL`. **With LIFE-17 deferred, the compiler does not exist.** Seed one row per lake with `version='platform-baseline-v0'` and `rules='{"classes":[],"provenance":"platform_baseline","note":"LIFE-17 deferred"}'::jsonb` in `helix_shield_rulesets`, so the `NOT NULL` column always has a value and no manifest insert fails. Record the emptiness in the value, not in a comment, so it is visible on the Manifest Inspector when that screen ships.
  - LIFE-02.1.d — `model_mapping jsonb NOT NULL`, each entry `{slot_key, model_registry_id, provider_snapshot_id}`. **A floating alias is a defect** — add a `CHECK` that every element has a non-empty `provider_snapshot_id`.
  - LIFE-02.1.e — Apply `helix_apply_tenancy` and `helix_make_immutable`. `helix_manifests` is in the immutable set at `schema/04:663`.
- **LIFE-02.2** — Canonicalisation and the digest
  - LIFE-02.2.a — Implement `helix/core/app/lifecycle/manifest.py::canonicalise(manifest: dict) -> str` producing RFC 8785-style JCS: keys sorted lexicographically at every level, no insignificant whitespace, numbers in shortest round-trip form, arrays order-significant **except** `model_mapping`, which is sorted by `slot_key` before hashing.
  - LIFE-02.2.b — `digest = "sha256:" + sha256(canonicalise(manifest).encode("utf-8")).hexdigest()`. Store the canonical form in `canonical_json` so the digest is reproducible without re-deriving it.
  - LIFE-02.2.c — Write a property test: shuffling the key order of the input dict, and re-ordering `model_mapping`, must not change the digest; changing any pinned value must change it. Table-drive the second half over all eleven pinned fields.
  - LIFE-02.2.d — Assert in the same test that `masking_policy`, `row_filters` and `sidecar_snapshot_id` are **absent** from the canonical form. Pinning a per-grant policy would make one consumer's masking change invalidate another consumer's approval.
- **LIFE-02.3** — Staleness, and what it does to an approval
  - LIFE-02.3.a — On every write to a pinned input while a promotion is in `AWAITING_APPROVAL`, recompute the digest. If it differs, transition the promotion `AWAITING_APPROVAL → FROZEN` (LIFE-03.2.e), mark the `platform_approval_requests` row stale through `POST /platform/v1/orgs/{org}/approvals/{id}:invalidate`, and re-run gates.
  - LIFE-02.3.b — The approval binds to `(manifest_digest, policy_snapshot_id)`. Both travel in the approval request payload. **PLAT owns the approval object; LIFE owns the binding value.** Do not implement a second staleness engine — this is dependency on `PLAT` approval engine, land-by D17.
  - LIFE-02.3.c — Emit a ledger entry `promotion.approval_invalidated` carrying `{old_digest, new_digest, changed_fields[]}`. `changed_fields` is computed by diffing the two canonical forms, not guessed.
  - LIFE-02.3.d — Error path: a digest recomputation that fails (for example the type registry is unreachable) must **not** silently leave the approval valid. Transition to `ERRORED` with `error->>'reason_code' = 'manifest_recompute_failed'`.

**Acceptance criteria**
- The same manifest content produces byte-identical `canonical_json` and identical `digest` across two processes and two Python versions.
- Changing `type_registry_version`, `golden_suite_revision`, `source_bindings_snapshot`, `model_mapping[].provider_snapshot_id`, `concept_tree_hash`, `shield_ruleset_version`, `embedding_model_version`, `tokenizer_version`, `index_build_params`, `sql_template_revision` — each, alone — changes the digest.
- Changing a masking policy on a grant does **not** change the digest.
- `UPDATE helix_manifests SET digest='x'` raises `42501` from `helix_refuse_mutation`.
- A promotion in `AWAITING_APPROVAL` whose lake tree advances lands back in `FROZEN` with a `promotion.approval_invalidated` ledger row naming `concept_tree_hash` in `changed_fields`.

**Smoke tests**
```bash
pytest helix/core/tests/test_life_02_manifest_digest.py -q
# expected: 24 passed  (11 pinned-field mutations, 3 non-pinned no-ops, 10 canonicalisation properties)
python - <<'PY'
from helix.core.app.lifecycle.manifest import canonicalise, digest
a = {"b":1,"a":{"z":2,"y":3},"model_mapping":[{"slot_key":"eval.judge"},{"slot_key":"answer.synthesis"}]}
b = {"a":{"y":3,"z":2},"model_mapping":[{"slot_key":"answer.synthesis"},{"slot_key":"eval.judge"}],"b":1}
assert digest(a) == digest(b), "canonicalisation is order-sensitive — defect"
print("digest stable:", digest(a))
PY
```

**Done when** — freezing the same lake twice with no intervening edit produces the same `manifest_digest`, and advancing the lake by one concept edit invalidates a granted approval automatically with the changed field named in the ledger.

---

### LIFE-03 · `Promote()` — the ten-state machine

| | |
|---|---|
| **Owner** | Aman |
| **Sprint** | 2 · starts D18 · Mon 24 Aug, lands D21 · Thu 27 Aug |
| **Effort** | 2.25 engineer-days |
| **Depends on** | LIFE-02; `PLAT` approval engine with maker≠checker (X-register, land-by D17); `AUTO` staged compile producing real concepts (X28, land-by D22 — see risk R3) |
| **Blocks** | LIFE-04, LIFE-05, LIFE-06, LIFE-07, `GATE` grant issuance against a Prod version (X29) |
| **Screens** | backend only (surfaced by LIFE-06) |
| **Tables** | creates `helix_promotions`, `helix_promotion_state_transitions`, `helix_gate_policies`; function `trg_helix_enforce_gate_floor()` |

**This is the critical-path task of the workstream** — `00 §6.1` step 6, 4.0 days including LIFE-01 and LIFE-02, earliest finish D21. `Promote(product_version, from_stage, to_stage)` is the **only** path upward and it is a state machine, not a copy. Demo checklist row 11 says all six happy-path states must complete with a conformance and an eval gate report attached; this task builds the machine and LIFE-04/05 fill the gates.

```
REQUESTED → FROZEN (lake tree ref + manifest pinned) → RUNNING_GATES
          → AWAITING_APPROVAL → MATERIALIZING → PROMOTED

RUNNING_GATES     ─ threshold not met ─► REJECTED  (terminal; report attached, nothing moved)
                  ─ gate could not run ► ERRORED   (retryable; NO quality claim recorded)
AWAITING_APPROVAL ─ TTL elapsed ───────► EXPIRED   (re-request required)
                  ─ digest changed ────► FROZEN    (approval invalidated, gates re-run)
MATERIALIZING     ─ failure ───────────► ABORTED   (target untouched)
```

**Subtasks**

- **LIFE-03.1** — The tables, and the two defects the pack carries
  - LIFE-03.1.a — `helix_promotions` per `schema/04:190-218`, plus **`product_id uuid NOT NULL`** with `FOREIGN KEY (org_id, product_id) REFERENCES helix_context_products (org_id, id)`. **Repair D1 of §2.2.**
  - LIFE-03.1.b — Replace `promotions_one_in_flight_per_lake` with:
    ```sql
    CREATE UNIQUE INDEX helix_promotions_one_in_flight_per_product
      ON helix_promotions (org_id, product_id)
      WHERE state NOT IN ('PROMOTED','REJECTED','EXPIRED','ABORTED');
    ```
    Rewrite the table `COMMENT` so it no longer says "SERIALIZED PER LAKE" three lines above a sentence permitting concurrent promotion of two products of one lake.
  - LIFE-03.1.c — Add `CHECK ((from_stage, to_stage) IN (('dev','test'),('test','prod')))`. The pack has only `CHECK (from_stage <> to_stage)`, which admits `prod → dev`.
  - LIFE-03.1.d — Add `FOREIGN KEY (org_id, candidate_version_id)` and `(org_id, resulting_version_id)` onto `helix_instance_versions`; both are unconstrained `uuid` columns in the pack.
  - LIFE-03.1.e — `helix_promotion_state_transitions` per `:228-241`, immutable. Keep it as a table rather than deriving it from the ledger: the state machine's own resume logic reads it on the hot recovery path.
  - LIFE-03.1.f — `helix_gate_policies` per `:246-262` with `trg_helix_enforce_gate_floor()`. The function reads `platform_policy_floors` — a **cross-namespace read**. `helix_app_rw` needs `GRANT SELECT ON platform_policy_floors`, added to the checked-in direct-read allow-list. Without it the trigger raises a permission error at the exact moment a Workspace Admin tries to configure a gate.
- **LIFE-03.2** — The transitions
  - LIFE-03.2.a — `REQUESTED`: assign the client-supplied `idempotency_key` **here**, so a crash before freezing cannot start a duplicate. `UNIQUE (org_id, idempotency_key)` is the enforcement.
  - LIFE-03.2.b — `FROZEN`: record `lake_tree_ref` (the exact Lake git tree), write the `helix_manifests` row via LIFE-02, set `manifest_digest` on the promotion, create the candidate `helix_instance_versions` row at `stage='test'` with a `version`. **The Lake keeps moving underneath; the candidate does not.**
  - LIFE-03.2.c — `RUNNING_GATES`: enqueue one `helix_jobs` row per gate through LIFE-04's runner. Thread `correlation_id` and `trace_id` into the job envelope; the worker's org re-assert step **fails closed** if the envelope is absent.
  - LIFE-03.2.d — `AWAITING_APPROVAL`: create the approval request through `POST /platform/v1/orgs/{org}/approvals` bound to `(manifest_digest, policy_snapshot_id)`. Dev→Test routes to the **Reviewer** queue; Test→Prod routes to the **Workspace Admin** queue. Checkers rotate by stage because the questions differ: Dev→Test asks *"is the meaning right?"*, Test→Prod asks *"do we accept serving this now?"*
  - LIFE-03.2.e — `AWAITING_APPROVAL → FROZEN` on digest change. This is not an error path; it is the pull-request-needs-a-rebase path, and it must be as cheap as re-requesting.
  - LIFE-03.2.f — `MATERIALIZING`: build the new version **beside** the live one — indexes, refs, manifest — and flip `helix_context_products.current_prod_version_id` **only on success**, in one transaction. A failed promotion never leaves a half-built product and the previous version keeps serving throughout.
  - LIFE-03.2.g — `PROMOTED`: write the signed git tag, insert `helix_product_versions`, generate the changelog draft (LIFE-08), emit `promotion.completed` to the ledger and `product-version-published` to `helix_outbox`.
- **LIFE-03.3** — The terminal states, and why two of them must not be merged
  - LIFE-03.3.a — `REJECTED` — a threshold was measured and not met. Attach the gate report. Nothing moved. **Never resumed**: re-requesting creates a new attempt recording `predecessor_promotion_id`, so "rejected twice, then approved" is visible in the dossier chain.
  - LIFE-03.3.b — `ERRORED` — a gate could not run. Retryable. **No quality claim is recorded.** A judge model returning 500 is not a quality verdict, and collapsing it into `REJECTED` would attach a report asserting an outcome that was never measured. Write a test that asserts `helix_gate_runs.state='errored'` produces **no** row in `helix_eval_certificates`.
  - LIFE-03.3.c — `EXPIRED` — the approval TTL elapsed. Default 7 days, per-workspace configurable, floor 24 hours.
  - LIFE-03.3.d — `ABORTED` — materialisation failed. Assert in a test that `current_prod_version_id` is unchanged and the previous version still resolves through the Gateway.
- **LIFE-03.4** — Concurrency, idempotency and recovery
  - LIFE-03.4.a — One promotion in flight **per product**, enforced by the partial unique index, not by application code. A second `POST` returns `409` with `reason_code='promotion_in_flight'` naming the in-flight `promotion_id`.
  - LIFE-03.4.b — The `manifest_digest` is the resume key for **in-flight runs only**. A terminal `REJECTED` run is never resumed by digest match.
  - LIFE-03.4.c — Crash recovery: on worker start, any promotion in `RUNNING_GATES` or `MATERIALIZING` whose `state_entered_at` is older than the lease horizon is re-driven from `helix_promotion_state_transitions`, not from an in-memory machine.
  - LIFE-03.4.d — Every transition writes both a `helix_promotion_state_transitions` row **and** a `promotion.*` ledger entry. `promotion.*` is a **governance-class** family and chains synchronously (LIFE-11.2).
- **LIFE-03.5** — The API
  - LIFE-03.5.a — `POST /helix/api/v1/products/{product_id}/promotions` → `{from_stage, to_stage, idempotency_key, requested_by}`; `201` with the promotion resource, `409` on in-flight.
  - LIFE-03.5.b — `GET /helix/api/v1/promotions/{id}` returning state, transitions, gate runs and the approval request id.
  - LIFE-03.5.c — `GET /helix/api/v1/promotions/{id}/events` — SSE stream of transitions, consumed by the Promotion Run Detail screen.
  - LIFE-03.5.d — Every response uses the typed error envelope with a `reason_code` from a closed enum: `promotion_in_flight · invalid_transition · digest_changed · approval_expired · gate_errored · not_entitled`.

**Acceptance criteria**
- A Dev→Test promotion walks `REQUESTED → FROZEN → RUNNING_GATES → AWAITING_APPROVAL → MATERIALIZING → PROMOTED` and every transition appears in both `helix_promotion_state_transitions` and `helix_ledger_entries`.
- Two promotions on **different products of the same lake** run concurrently to `PROMOTED`. Two promotions on the **same product** — the second returns `409 promotion_in_flight`.
- A promotion attempted `prod → dev` is refused by the database with `23514`.
- Advancing the lake while a promotion sits in `AWAITING_APPROVAL` returns it to `FROZEN` and the approval is marked stale.
- Killing the worker mid-`MATERIALIZING` leaves `current_prod_version_id` unchanged; the promotion resumes and completes on restart.
- A gate that raises produces `ERRORED`, and `SELECT count(*) FROM helix_eval_certificates WHERE eval_run_id = <that run>` is 0.

**Smoke tests**
```bash
pytest helix/core/tests/test_life_03_promote_state_machine.py -q
# expected: 31 passed — 6 happy states, 4 terminals, 3 concurrency, 2 recovery, 16 transition guards

# end-to-end against the running stack (helix core :8100)
P=$(curl -sX POST localhost:8100/helix/api/v1/products/$PRODUCT/promotions \
     -H "Authorization: Bearer $TOKEN" \
     -d '{"from_stage":"dev","to_stage":"test","idempotency_key":"smoke-1"}' | jq -r .id)
curl -sN localhost:8100/helix/api/v1/promotions/$P/events | head -20
# expected, in order: REQUESTED FROZEN RUNNING_GATES AWAITING_APPROVAL
curl -sX POST localhost:8100/helix/api/v1/promotions/$P/promotions \
     -d '{"from_stage":"dev","to_stage":"test","idempotency_key":"smoke-2"}' -o /dev/null -w '%{http_code}\n'
# expected: 409
```

**Done when** — a promotion request on the Helix API reaches `PROMOTED` unattended, a second request on the same product is refused with 409, and a request on a sibling product of the same lake succeeds at the same time.

---

### LIFE-04 · The gate runner; conformance, coverage and source-binding gates

| | |
|---|---|
| **Owner** | Aman |
| **Sprint** | 2 · lands D22 · Fri 28 Aug |
| **Effort** | 1.0 engineer-days |
| **Depends on** | LIFE-03; `GRAPH` `type_constraints` and the typed edge vocabulary (X24, land-by D17) |
| **Blocks** | LIFE-05, LIFE-06, LIFE-07 |
| **Screens** | backend only |
| **Tables** | creates `helix_gate_runs` |

Three of the four gates are deterministic graph and metadata queries and cost milliseconds; only evaluation needs a model. This task builds the runner that all gates share and implements those three, so LIFE-05 has somewhere to plug the expensive one in. The gate thresholds **differ by transition** and the runner reads them from `helix_gate_policies` rather than hard-coding them, because a workspace may raise a floor and may never lower one.

**Subtasks**

- **LIFE-04.1** — The runner and its table
  - LIFE-04.1.a — `helix_gate_runs` per `schema/04:287-304`, `UNIQUE (org_id, promotion_id, gate)`.
  - LIFE-04.1.b — **Extend the `gate` CHECK.** The pack allows only `('conformance','evaluation','coverage','human_approval')`. Doc 06 §3.3 carries a **source binding** gate row and Doc 17 §H.5 adds **`guardrail_conformance`** and **`rail_evaluation`**. Write the CHECK as `gate IN ('conformance','evaluation','coverage','source_binding','human_approval','guardrail_conformance','rail_evaluation')` now, so adding the two Doc 17 gates later is a code change and not a migration on a live table.
  - LIFE-04.1.c — `state IN ('running','passed','failed','errored','skipped')`. `skipped` is what a deferred gate writes — `guardrail_conformance` and `rail_evaluation` are `skipped` for the whole of this programme, with `measured->>'reason'='LIFE-17 deferred'`. **A skipped gate is visible; an absent gate is not.**
  - LIFE-04.1.d — The runner is a `helix_jobs` consumer with `kind='gate.run'`, one job per gate, run in parallel, joined by the promotion. A gate that raises writes `state='errored'` with the exception **sanitised** — SQLSTATE, constraint name and table only, never `DETAIL`/`HINT` (see LIFE-13.3.b).
  - LIFE-04.1.e — Aggregate rule: any `failed` → the promotion goes `REJECTED`; any `errored` with no `failed` → `ERRORED`; all `passed`/`skipped` → `AWAITING_APPROVAL`. Order matters — a real failure beside an infrastructure error is still a failure.
- **LIFE-04.2** — Conformance
  - LIFE-04.2.a — Link integrity = `1 − (edges whose target concept does not resolve at the frozen tree / total edges)`. Threshold `link_integrity_min`: **0.95** Dev→Test, **0.99** Test→Prod.
  - LIFE-04.2.b — `orphan_citations = 0` at both hops — a citation whose concept path does not resolve in the pinned tree.
  - LIFE-04.2.c — Sensitivity tags present on every concept whose type declares them required, read from GRAPH's `type_constraints`.
  - LIFE-04.2.d — Schema/format validity: every concept validates against its node type's constraint set. This is the gate that has nothing to check against if GRAPH slips (X24) — in that case the gate reports `errored`, **not** `passed`.
  - LIFE-04.2.e — `measured` jsonb carries every number the report renders, so the screen never recomputes: `{link_integrity: 0.993, edges_total: 1402, edges_broken: 9, orphan_citations: 0, untagged_concepts: []}`.
- **LIFE-04.3** — Coverage
  - LIFE-04.3.a — `description_coverage_min` **0.80 on new concepts** at Dev→Test; **0.95** at Test→Prod.
  - LIFE-04.3.b — At Test→Prod, additionally: **all changed concepts reviewer-verified**. "Changed" is computed against the current Prod version's `concept_tree_hash`, not against the previous candidate.
  - LIFE-04.3.c — `draft` concepts are **excluded** from the candidate and do not fail coverage. Per-concept lifecycle is `draft | active | retired`; a product version includes only `active`.
  - LIFE-04.3.d — Empty state: a product whose selector matches zero concepts fails conformance with `reason_code='empty_selector'` rather than passing coverage vacuously at 100%.
- **LIFE-04.4** — Source binding
  - LIFE-04.4.a — Dev→Test: pass if a binding exists of any kind, including `none`. A `none` binding means live-data questions return *"not bound in this version"* — a structure-only compile is legitimate at Dev.
  - LIFE-04.4.b — Test→Prod: **fail unless every binding is `production_readonly_masked` or `non_prod_replica` classed as production**. `binding_kind='none'` at Test→Prod is a hard fail with `reason_code='no_production_binding'`.
  - LIFE-04.4.c — Any transition *toward* a production-classed source requires `approval_request_id IS NOT NULL` on the binding row — the connection gate, **whether or not the connection is new**. The re-bind is itself the gated moment.
  - LIFE-04.4.d — `flagged_production` must be `true` wherever `binding_kind='production_readonly_masked'` — already a table CHECK, re-asserted by the gate so the report can say it rather than assume it.

**Acceptance criteria**
- A promotion with one broken edge in 1,402 passes Dev→Test (0.9993 ≥ 0.95) and passes Test→Prod (0.9993 ≥ 0.99); with 20 broken edges it passes Dev→Test and **fails** Test→Prod.
- One orphan citation fails conformance at both hops.
- A Test→Prod promotion whose only binding is `binding_kind='none'` fails with `no_production_binding` and the promotion lands in `REJECTED`, not `ERRORED`.
- A gate whose worker raises writes `state='errored'`, the promotion lands in `ERRORED`, and no certificate is issued.
- `guardrail_conformance` and `rail_evaluation` rows exist with `state='skipped'` and a stated reason on every promotion.
- `helix_gate_runs.measured` contains every number the Gate Report screen displays; the screen makes no second query.

**Smoke tests**
```bash
pytest helix/core/tests/test_life_04_gates.py -q
# expected: 22 passed — 8 conformance, 5 coverage, 5 source-binding, 4 aggregation
psql "$HELIX_DSN" -c "SELECT gate, state, measured->>'link_integrity' FROM helix_gate_runs WHERE promotion_id='$P' ORDER BY gate;"
# expected 7 rows; conformance/coverage/source_binding passed, evaluation passed,
# human_approval running, guardrail_conformance skipped, rail_evaluation skipped
```

**Done when** — a promotion produces seven gate rows, three of them measured deterministically with every displayed number present in `measured`, and a broken link at 0.98 blocks Test→Prod while passing Dev→Test.

---

### LIFE-05 · The evaluation gate — honest statistics and the certificate

| | |
|---|---|
| **Owner** | Aman |
| **Sprint** | 2 · lands D24 · Tue 1 Sep |
| **Effort** | 1.0 engineer-days |
| **Depends on** | LIFE-04; `AUTO` Catalogue Hub task slots for `eval.judge` (X18, land-by D19); `ATLAS` retrieval serving path (X26) |
| **Blocks** | LIFE-06, LIFE-07, LIFE-10; demo checklist row 12 |
| **Screens** | backend only |
| **Tables** | creates `helix_eval_suites`, `helix_eval_questions`, `helix_eval_runs`, `helix_eval_results`, `helix_eval_certificates`, `helix_uat_signoffs` |

This is the highest-credibility task in the workstream and it is **three days of statistics, not a quarter of engineering** — do not let it queue behind the tracing build. The current AgentCore evaluation code has three verified defects that each produce a number the promotion path would treat as evidence, and the fix for all three is measured in hours. The certificate this task issues is what demo checklist row 12 renders.

**Subtasks**

- **LIFE-05.1** — Stop lying — the four corrections, before any new machinery
  - LIFE-05.1.a — **Delete the substring fallback.** `expected.lower() in answer.lower()` returns the *same dict shape* as a judged verdict, so a promotion certificate can be issued by Python's `in` and nothing in the data records it. With no judge available the run is `state='errored'`, not a pass rate.
  - LIFE-05.1.b — **Remove the empty-`expected` auto-pass.** Grading "did the answer avoid a refusal phrase" is a liveness probe reported as a quality score. A question with no `expected_answer` and no `deterministic_check` and no `required_clauses` is **invalid** and fails suite validation at authoring time.
  - LIFE-05.1.c — **Pass retrieved spans and citations into the judge.** Without them the judge grades *plausibility*, not groundedness, and citation validity is structurally unmeasurable. The judge prompt receives `{question, expected, answer, retrieved_spans[], citations[]}`.
  - LIFE-05.1.d — **Never render a pass rate without its `n`.** Enforce it at the serialiser: the certificate DTO has no `pass_rate` field that is not accompanied by `n`, `ci_low`, `ci_high`. A rendering rule that lives in a component can be forgotten; one that lives in the type cannot.
- **LIFE-05.2** — The tables, and the columns the pack is missing
  - LIFE-05.2.a — `helix_eval_suites`, `helix_eval_questions`, `helix_eval_runs`, `helix_eval_results`, `helix_eval_certificates`, `helix_uat_signoffs` per `schema/04:375-509`.
  - LIFE-05.2.b — **Add to `helix_eval_runs`:** `n_scored int NOT NULL`, `ci_low pct_t`, `ci_high pct_t`, `instability_rate pct_t`, `determinism_ratio pct_t`, `stale_cases int NOT NULL DEFAULT 0`, `blind_open_divergence_pp numeric`, `per_tier jsonb NOT NULL DEFAULT '{}'`. Without these the compound rule of §3.3 cannot be evaluated and the certificate is a bare percentage — a demo checklist row 12 failure.
  - LIFE-05.2.c — **Add to `helix_eval_certificates`:** the same seven, plus `advisory boolean NOT NULL DEFAULT false` and `degradation_note text`. A degraded run — sampled rather than full, single-judge rather than panel — must **never** mint a full-confidence certificate; the degradation is recorded *on* the certificate.
  - LIFE-05.2.d — **Extend `helix_eval_results.verdict`** to `('pass','fail','error','stale')`. A case whose grounding document has been superseded is `stale`: it stops contributing to the pass rate and opens a review task. Both alternatives are wrong — re-pointing at the new document produces silent false passes; leaving it grades against superseded policy.
  - LIFE-05.2.e — **Tighten `helix_eval_suites.revision` to a content hash** rather than free text, so a certificate cannot be silently re-attributed to a different suite.
  - LIFE-05.2.f — `helix_eval_certificates` is immutable (`schema/04:663`). `helix_eval_runs` and `helix_eval_results` are not, deliberately — a re-run at k=5 updates a result.
- **LIFE-05.3** — The compound rule, implemented
  - LIFE-05.3.a — `helix/core/app/evals/statistics.py::wilson_interval(passed:int, n:int, z:float=1.96) -> tuple[float,float]`. Use the **score** interval, not the normal approximation; unit-test against the seven published points of §3.3 to 0.1 pp.
  - LIFE-05.3.b — `certify(run) -> Certificate | Refusal` evaluating all seven conjuncts in order and returning **which one failed**, not a boolean. The Gate Report renders the failing conjunct by name.
  - LIFE-05.3.c — `n < 120` → the run is **advisory** and the certificate carries `advisory=true` with the sentence rendered verbatim on the screen: *"Advisory only — n=87 is below the minimum of 300 for a Prod certificate."*
  - LIFE-05.3.d — Safety tiers gate **independently at 100%** and are excluded from the aggregate denominator. Implement `per_tier` as `{tier: {n, passed, rate, gating_mode, floor, met}}` and assert in a test that a run with 300 cases, 20 masking cases all failing, and a 93% aggregate is **refused**.
  - LIFE-05.3.e — Per-case flip detection: `flipped_from_previous` is set by comparing against the most recent `mode='certificate'` run on the same suite revision. Any `pass → fail` blocks pending triage **regardless of aggregate**. Aggregate delta is written to `regression_delta` and **never gated**.
  - LIFE-05.3.f — Judge independence: refuse to run if the `eval.judge` slot maps to the same `model_family` as the slot under test. Enforce on the **run**, against the registry entry, not at mapping time on a vendor name.
- **LIFE-05.4** — The gate wiring
  - LIFE-05.4.a — Dev→Test: `mode='advisory'`. The gate **always** writes `state='passed'` and attaches the score. A low score is information for the Reviewer, not a refusal. Assert this in a test with a 12% pass rate.
  - LIFE-05.4.b — Test→Prod: `mode='certificate'`. `eval_pass_floor` is read from `helix_gate_policies` and validated against `platform_policy_floors.min_eval_pass` by `trg_helix_enforce_gate_floor()`. **Raisable only.**
  - LIFE-05.4.c — Gate-class eval spend (`workload_class='evaluation'` with `promotion_id IS NOT NULL`) draws on a **reserved allocation exempt from the org cap**. Otherwise a tenant at 82% of budget cannot run the gate the platform says can never be configured away — a budget setting silently overriding a platform floor. The column lands in LIFE-11; the exemption flag lands here.
  - LIFE-05.4.d — `helix_uat_signoffs`: optional by default, policy-raisable to required per workspace via `helix_gate_policies.uat_required`. Not on the golden thread; the table and the check land, the screen does not.

**Acceptance criteria**
- `wilson_interval(285, 300)` returns `(0.919, 0.969)` ± 0.001; `wilson_interval(38, 40)` returns `(0.835, 0.986)` ± 0.001.
- A run at 95.0% with n=100 is **refused** (LB 88.8% < 90%); the same rate at n=300 is **certified**.
- A run at n=87 issues an `advisory=true` certificate and the API response contains the literal string `Advisory only`.
- A run with aggregate 93% and 20/20 masking cases failed is refused with `failing_conjunct='safety_tier:masking'`.
- One `pass → fail` flip with a 0.3 pp aggregate improvement still blocks.
- Removing the LLM provider from the environment produces `state='errored'` and **zero** certificate rows — not a 100% pass rate and not a 0% one.
- No API response anywhere contains a `pass_rate` without an adjacent `n`. A grep-based CI test asserts it.

**Smoke tests**
```bash
pytest helix/core/tests/test_life_05_eval_gate.py -q
# expected: 34 passed — 7 Wilson points, 7 conjuncts, 8 tier rules, 6 gate modes, 6 defect regressions

# the "stop lying" regression suite — each of these must FAIL to pass
pytest helix/core/tests/test_life_05_no_substring_fallback.py -q
pytest helix/core/tests/test_life_05_no_empty_expected_autopass.py -q
pytest helix/core/tests/test_life_05_judge_sees_context.py -q
grep -rn "pass_rate" helix/core/app/api/ | grep -v "n_scored" && echo "DEFECT: bare pass_rate" || echo "ok"
```

**Done when** — a Test→Prod promotion produces a certificate carrying `n`, a Wilson lower bound, per-tier rates and a determinism ratio, a 95%-at-n=100 run is refused for the right reason, and pulling the judge provider produces an errored run rather than any percentage at all.

---

### LIFE-06 · Release surfaces for the golden thread — six screens

| | |
|---|---|
| **Owner** | Aman |
| **Sprint** | 2 · lands D25 · Wed 2 Sep |
| **Effort** | 0.5 engineer-days |
| **Depends on** | LIFE-03, LIFE-04, LIFE-05; `FE` 48px chrome with stage selector and acting-binding chip; `PLAT` `/me/capabilities` |
| **Blocks** | demo checklist rows 11 and 12; `FND-15` rehearsal |
| **Screens** | **Promotion Request Wizard** *(I, P1)* · **Promotion Run Detail** *(I, P1)* · **Gate Report — Conformance** *(I, P1)* · **Gate Report — Evaluation / Eval Certificate** *(I, P1)* · **Gate Report — Coverage** *(I, P1)* · **Promotion Rejected / Errored state** *(I, P1)* |
| **Tables** | none |

Six of the twenty-four Release screens. `00 §7.5` cuts the other sixteen (LIFE-23) and this task ships exactly the set the golden thread walks: demo steps 14, 15 and 16. UI scaffolding compresses 3–5× and this is 0.5 days because the data is already shaped — `helix_gate_runs.measured` carries every number the reports render, so no screen recomputes anything.

**Subtasks**

- **LIFE-06.1** — Promotion Request Wizard
  - LIFE-06.1.a — `helix/frontend/src/routes/operations/promotions/RequestWizard.tsx`. Three steps: *choose transition* → *review what will be pinned* → *confirm*.
  - LIFE-06.1.b — Step 2 renders the manifest preview from `GET /helix/api/v1/products/{id}/manifest-preview` — the eleven pinned fields of §2.3, each with its current value, and the **not pinned** list rendered beneath in muted type. A user must be able to see that masking is not pinned without reading a document.
  - LIFE-06.1.c — The source-binding row is the loud one: if any binding is `production_readonly_masked`, render the `flagged_production` badge **non-dismissibly**, so nobody discovers it during an incident.
  - LIFE-06.1.d — Authorisation via `/me/capabilities` — the button renders iff the subject is allowed `product.promote.test` or `product.promote.prod` at this scope. **Never `if (role === 'creator')`.**
  - LIFE-06.1.e — Denial state: a subject without the capability sees the screen with the action disabled and a typed reason from the error envelope, not a blank page and not a 403 toast.
- **LIFE-06.2** — Promotion Run Detail
  - LIFE-06.2.a — `RunDetail.tsx` subscribing to `GET /helix/api/v1/promotions/{id}/events` (SSE). Render the state machine as a horizontal rail with the ten states, current state highlighted, terminal states styled distinctly.
  - LIFE-06.2.b — Each completed gate renders as a card linking to its report. A `skipped` gate renders with its stated reason visible — `guardrail_conformance · skipped · LIFE-17 deferred` — because an absent gate is invisible and a skipped one is not.
  - LIFE-06.2.c — The `AWAITING_APPROVAL → FROZEN` bounce renders as a distinct event with the changed fields named: *"Approval invalidated — concept_tree_hash changed. Gates re-running."*
  - LIFE-06.2.d — Empty state: a product with no promotions renders the wizard entry point and one sentence, not a spinner.
  - LIFE-06.2.e — Loading, error and disconnected-SSE states are all implemented; a dropped stream falls back to polling `GET /promotions/{id}` every 5s and says so.
- **LIFE-06.3** — The three Gate Reports
  - LIFE-06.3.a — `GateReportConformance.tsx` — link integrity as *measured / threshold* with the transition named (`0.993 / 0.990 · test → prod`), the broken-edge list with concept paths, orphan citations, untagged concepts.
  - LIFE-06.3.b — `GateReportCoverage.tsx` — description coverage on new concepts, and at Test→Prod the changed-concept list with reviewer-verified state per row.
  - LIFE-06.3.c — `GateReportEvaluation.tsx` — **this is demo checklist row 12.** Render `n`, the Wilson interval, per-tier rates with each tier's gating mode and floor, the determinism ratio, instability rate, stale-case count and blind/open divergence. **There is no code path in this component that can render `pass_rate` alone**; the prop type requires the tuple.
  - LIFE-06.3.d — An advisory certificate renders the advisory banner above the number, not beside it. A refused certificate renders the failing conjunct by name.
  - LIFE-06.3.e — A `state='errored'` gate renders *"could not be measured"* and **no number at all**. Rendering 0% for an unmeasured gate is the same defect as the substring fallback, one layer up.
- **LIFE-06.4** — Rejected / Errored
  - LIFE-06.4.a — `PromotionTerminalState.tsx` distinguishing the two with different language: *"Rejected — a threshold was measured and not met"* versus *"Errored — a gate could not run. No quality claim has been recorded."*
  - LIFE-06.4.b — `REJECTED` offers *re-request*, which creates a new attempt recording `predecessor_promotion_id` and renders the chain. `ERRORED` offers *retry*, which resumes.
  - LIFE-06.4.c — Design tokens only — no hex literals. Do not reuse AgentCore's `--status-*` tokens; those are functional colour on the flow canvas and this is a different product surface.

**Acceptance criteria**
- The full demo path — wizard → run detail → three gate reports → approval → `PROMOTED` — completes in a browser with no console error.
- The Evaluation report displays `n` and a Wilson interval; a Playwright assertion fails the build if a bare percentage appears.
- A user without `product.promote.prod` sees the action disabled with a typed reason.
- An errored gate renders no number.
- Visual-regression baselines pass in both light and dark themes; the functional-token CI gate is green.

**Smoke tests**
```bash
pnpm --filter helix-frontend test:e2e -- promotions.spec.ts
# expected: 11 passed
pnpm --filter helix-frontend exec playwright test tests/a11y/promotions.spec.ts
# expected: 0 violations
grep -rnE '#[0-9a-fA-F]{6}' helix/frontend/src/routes/operations/promotions/ && echo "DEFECT: hex literal" || echo "ok"
```

**Done when** — a partner can walk demo steps 14 to 16 in a browser, and the evaluation certificate on screen shows `95.0% (n=312, 95% CI 92.1–96.9%)` rather than `95%`.

---

### LIFE-07 · The immutable release dossier

| | |
|---|---|
| **Owner** | Aman |
| **Sprint** | 3 · lands D28 · Mon 7 Sep |
| **Effort** | 0.75 engineer-days |
| **Depends on** | LIFE-05 |
| **Blocks** | LIFE-08, LIFE-09; the compliance story |
| **Screens** | backend only *(Release Dossier Viewer and Manifest Inspector are LIFE-23)* |
| **Tables** | creates `helix_release_dossiers`; alters `helix_retention_policies` |

The dossier is the evidence object written at **every** promotion — including Dev→Test, which cuts no released version. That is why it is addressed by `promotion_id` with `version` as a secondary index populated only on Test→Prod. It is immutable, and the changelog deliberately lives outside it, because the changelog is the one human-editable release artefact and would otherwise break the immutability claim that makes the dossier evidence.

**Subtasks**

- **LIFE-07.1** — The table
  - LIFE-07.1.a — `helix_release_dossiers` per `schema/04:311-334`: `promotion_id NOT NULL`, `version semver_t NULL`, `manifest_digest NOT NULL`, `sidecar_snapshot_id NOT NULL`, `conformance_report`, `eval_certificate_id`, `regression_delta`, `coverage_report`, `blast_radius`, `approvals jsonb`, `uat_signoffs`, `predecessor_promotion_id`, `content_hash NOT NULL`.
  - LIFE-07.1.b — `UNIQUE (org_id, promotion_id)`; partial index on `(org_id, version) WHERE version IS NOT NULL`.
  - LIFE-07.1.c — Add the missing FK `FOREIGN KEY (org_id, eval_certificate_id) REFERENCES helix_eval_certificates (org_id, id)`. The pack leaves it an unconstrained `uuid`, and a dossier pointing at a certificate that does not exist is worse than one pointing at none.
  - LIFE-07.1.d — `helix_make_immutable('helix_release_dossiers')` — REVOKE plus refusing trigger, both.
  - LIFE-07.1.e — `content_hash = sha256(canonicalise(dossier_without_content_hash))`, using LIFE-02's canonicaliser. One canonicaliser in the codebase, not two.
- **LIFE-07.2** — Assembly
  - LIFE-07.2.a — Written in the `MATERIALIZING → PROMOTED` transaction for Test→Prod, and in the `RUNNING_GATES → AWAITING_APPROVAL` transition for Dev→Test *(a freeze produces evidence even though it produces no version)*.
  - LIFE-07.2.b — `approvals` is `[{who, when, bound_to}]` where `bound_to` is the `(manifest_digest, policy_snapshot_id)` pair. An approval whose `bound_to` differs from the dossier's `manifest_digest` is a bug and the assembler raises rather than writing it.
  - LIFE-07.2.c — `blast_radius` is `{products_affected[], grants_affected[], consumers_notified[]}` computed from `helix_consumption_grants` at freeze time. With LIFE-21 deferred this is a **count and a list, not a preview** — say so in the field: `{"mode":"enumerated","simulation":"LIFE-21 deferred"}`.
  - LIFE-07.2.d — `predecessor_promotion_id` chains re-requests, so "rejected twice, then approved" is visible.
  - LIFE-07.2.e — Retention: dossiers are kept for the life of the product **plus** the tenant's audit retention period, and are exportable. Register `release_dossier` in `helix_retention_policies.artifact_type` — the pack's CHECK at `schema/07:223-225` does not include it and must be extended in the same migration.
- **LIFE-07.3** — Export
  - LIFE-07.3.a — `GET /helix/api/v1/promotions/{id}/dossier` returning the object plus its `content_hash`.
  - LIFE-07.3.b — `GET …/dossier?format=bundle` returning a tamper-evident zip: the dossier JSON, the certificate, the per-question verdict file, the conformance and coverage reports, and a `MANIFEST.sha256` over all of them.
  - LIFE-07.3.c — Scope-filtered through the same capability check as everything else. A Consumer holding a grant on the product sees **nothing** here — consumption observability stops at the door, exactly as consumption does.

**Acceptance criteria**
- A Dev→Test freeze writes a dossier with `version IS NULL`; a Test→Prod promotion writes one with `version` set.
- `UPDATE helix_release_dossiers SET blast_radius='{}'` raises `42501`.
- Recomputing `content_hash` from the stored row reproduces the stored value byte for byte.
- An approval bound to a stale digest causes the assembler to raise rather than to write.
- The exported bundle's `MANIFEST.sha256` verifies with `sha256sum -c`.

**Smoke tests**
```bash
pytest helix/core/tests/test_life_07_dossier.py -q      # expected: 14 passed
curl -s "localhost:8100/helix/api/v1/promotions/$P/dossier?format=bundle" -o d.zip \
  && unzip -o d.zip -d d && (cd d && sha256sum -c MANIFEST.sha256)
# expected: every line OK
psql "$HELIX_DSN" -c "UPDATE helix_release_dossiers SET version='9.9.9';"
# expected: ERROR 42501 relation helix_release_dossiers is append-only and immutable
```

**Done when** — every promotion, including a freeze that cuts no version, leaves an immutable dossier whose content hash verifies and whose export bundle passes `sha256sum -c`.

---

### LIFE-08 · Changelog, and the publish hook

| | |
|---|---|
| **Owner** | Aman |
| **Sprint** | 3 · lands D28 · Mon 7 Sep |
| **Effort** | 0.5 engineer-days |
| **Depends on** | LIFE-07 |
| **Blocks** | consumer notification; demo step 17 |
| **Screens** | **Publish Product Flow** *(I, P1, 🟢 exists)* — extended, not rebuilt *(Changelog Editor and Version History & Timeline are LIFE-23)* |
| **Tables** | creates `helix_changelogs`, `helix_changelog_revisions` |

The changelog is the **one deliberately mutable release artefact**, and keeping it outside the dossier is what preserves the dossier's immutability claim. Product Owner drafts and owns; Steward may annotate. This task also wires the publish act that demo step 17 performs.

**Subtasks**

- **LIFE-08.1** — The two tables
  - LIFE-08.1.a — `helix_changelogs` per `schema/04:339-354`, `UNIQUE (org_id, instance_version_id)`, `data_class='content'`, **mutable**.
  - LIFE-08.1.b — `helix_changelog_revisions` per `:358-370` with `role CHECK (role IN ('product_owner','steward_annotation'))`, immutable — every edit is a new revision row.
  - LIFE-08.1.c — `drafted_by_model_id` records which model produced the draft. This is a provenance requirement, not a nicety: *"which model assisted"* must be answerable in one query.
- **LIFE-08.2** — Auto-draft
  - LIFE-08.2.a — On `PROMOTED`, generate a draft from the promotion diff: added concepts, changed concepts with their semantic deltas, retired concepts, and the SemVer bump the diff proposes.
  - LIFE-08.2.b — **SemVer for context:** MAJOR = breaking meaning change (a metric redefined, a policy superseded), MINOR = additive, PATCH = corrections. The diff **proposes**; the approver **confirms**. Never auto-bump MAJOR without a human confirming it.
  - LIFE-08.2.c — Route the draft through the `answer.synthesis` task slot, respecting the org's registry and residency rules. A changelog generated by an unregistered model is an ungoverned model touching tenant content.
  - LIFE-08.2.d — Degraded path: if no model is available the changelog is created with the structured diff and no prose, and `drafted_by_model_id IS NULL`. Never block a promotion on a changelog.
- **LIFE-08.3** — Publish
  - LIFE-08.3.a — `POST /helix/api/v1/products/{id}/publish` sets `helix_context_products.listing_state='published'` and `helix_product_versions.published_at`.
  - LIFE-08.3.b — **Publish ≠ share.** Publishing changes *content state*; sharing changes *audience*. They are separate approvals and a product can live published-but-internal forever. Assert in a test that publishing creates **no** grant.
  - LIFE-08.3.c — Emit `product-version-published` to `helix_outbox` in the same transaction, and `helix_notifications` rows for every consumer holding a grant on the product.
  - LIFE-08.3.d — Extend the existing Publish Product Flow screen with the changelog preview and the version header showing the source binding.

**Acceptance criteria**
- A `PROMOTED` transition creates exactly one `helix_changelogs` row and one initial `helix_changelog_revisions` row.
- Editing the changelog creates a new revision; `UPDATE helix_changelog_revisions` raises `42501`.
- Publishing creates zero rows in `helix_consumption_grants`.
- A promotion with no model available still reaches `PROMOTED`, with `drafted_by_model_id IS NULL` and a structured diff present.
- `helix_outbox` carries exactly one `product-version-published` row per publish, with a gap-detectable `seq`.

**Smoke tests**
```bash
pytest helix/core/tests/test_life_08_changelog_publish.py -q   # expected: 12 passed
psql "$HELIX_DSN" -c "SELECT event_type, count(*) FROM helix_outbox WHERE aggregate_id='$PV' GROUP BY 1;"
# expected: product-version-published | 1
```

**Done when** — a promotion auto-drafts release notes a Product Owner can edit, publishing the product notifies its grant-holders, and no publish has ever created a grant.

---

### LIFE-09 · Rollback — re-point, quarantine, forced grant migration

| | |
|---|---|
| **Owner** | Aman |
| **Sprint** | 3 · lands D29 · Tue 8 Sep |
| **Effort** | 1.0 engineer-days |
| **Depends on** | LIFE-01 (the D2 repair — three warm versions), `GATE` grants and revocation, `PLAT` expedited-lane approval |
| **Blocks** | nothing |
| **Screens** | **Rollback Console** *(I, P1)* |
| **Tables** | creates `helix_rollbacks` |

Rollback is a **single-column update**, and everything difficult about it is what happens to the grants pinned to the version you just declared bad. It runs on the expedited lane: one Workspace Admin approves alone, the action is flagged and loudly ledgered, an incident entry and consumer notification are automatic, and a mandatory post-hoc review opens within 48 hours. **The Lake is untouched, because it was never the deployed artefact.**

**Subtasks**

- **LIFE-09.1** — The table and the re-point
  - LIFE-09.1.a — `helix_rollbacks` per `schema/04:570-588` with `post_hoc_review_id uuid NOT NULL` — the review task is created *before* the rollback commits, so it cannot be skipped by a crash.
  - LIFE-09.1.b — The re-point is `UPDATE helix_context_products SET current_prod_version_id = :to_version` in one transaction with the quarantine, the grant migration and the ledger write. Target: **under 5 seconds end to end**, because the last three versions are warm.
  - LIFE-09.1.c — Guard: the target version must be `stage='prod'`, `state='warm'`, `lifecycle_state='active'` and not itself quarantined. A rollback to a quarantined version is refused with `reason_code='target_quarantined'`.
  - LIFE-09.1.d — This is the task that proves LIFE-01.1.e was right. Write a test that performs three promotions and then rolls back twice — impossible under the pack's `instance_versions_one_prod_uk`.
- **LIFE-09.2** — Quarantine
  - LIFE-09.2.a — Set the bad version `state='quarantined'` with `quarantine_reason`. A quarantined version is not servable and is not a legal rollback target.
  - LIFE-09.2.b — **Force-migrate grants pinned to it** to the rollback target, writing `forced_grant_migrations jsonb` recording each `{grant_id, from_version, to_version, consumer_id}`. A known-bad version is precisely the case where pinning must not be honoured.
  - LIFE-09.2.c — Notify every affected consumer through `helix_notifications` and a `grant-migrated` outbox event, in the same transaction.
  - LIFE-09.2.d — Cross-namespace consequence: the model registry must refuse to decommission any `platform_model_registry` entry still referenced by a version inside its sunset window, **otherwise rollback fails at the moment it is most needed.** Raise this as a contract test against PLAT rather than implementing it here — it is PLAT's table.
- **LIFE-09.3** — The expedited lane
  - LIFE-09.3.a — One Workspace Admin approves alone. The approval request is created and resolved in the same call, flagged `expedited=true`.
  - LIFE-09.3.b — Automatic `helix_security_incidents` row, severity from the reason, `source='report'`.
  - LIFE-09.3.c — Automatic post-hoc review task with a 48-hour SLA, assigned to the workspace's Reviewer queue.
  - LIFE-09.3.d — The ledger entry is `promotion.rollback`, governance-class, chained synchronously, carrying `{from_version, to_version, reason, grants_migrated: n, incident_id}`.
- **LIFE-09.4** — The console
  - LIFE-09.4.a — `RollbackConsole.tsx` listing the warm rollback targets with their promoted-at dates, dossier links and the grant count pinned to each.
  - LIFE-09.4.b — The confirm dialog states the blast radius as a sentence a human reads under pressure: *"4 consumers hold grants pinned to v1.3. All 4 will be moved to v1.2 and notified. This cannot be undone without a new promotion."*
  - LIFE-09.4.c — Empty state: a product with one Prod version and no predecessor renders *"No rollback target — this is the first Prod version"* and disables the action.
  - LIFE-09.4.d — Capability-gated on `product.rollback` at workspace scope.

**Acceptance criteria**
- Three sequential promotions leave three `state='warm'` Prod versions; rolling back twice succeeds.
- A rollback completes in under 5 seconds against a seeded database and the Gateway serves the previous version on the next call.
- Grants pinned to the rolled-back version resolve to the target afterwards; each migration is recorded and each consumer notified.
- A `helix_security_incidents` row and a post-hoc review task exist within the same transaction.
- A rollback to a quarantined version is refused.
- **`helix_lakes` is unmodified** — assert `updated_at` is unchanged.

**Smoke tests**
```bash
pytest helix/core/tests/test_life_09_rollback.py -q   # expected: 16 passed
time curl -sX POST "localhost:8100/helix/api/v1/products/$PRODUCT/rollback" \
  -d '{"to_version_id":"'"$V2"'","reason":"wrong tolerance served"}' | jq .grants_migrated
# expected: real < 5s, grants_migrated = 4
psql "$HELIX_DSN" -c "SELECT state, quarantine_reason FROM helix_instance_versions WHERE id='$V3';"
# expected: quarantined | wrong tolerance served
```

**Done when** — a Workspace Admin re-points a product to its previous version in one click, in seconds, with every pinned grant migrated and notified, an incident open and a 48-hour review scheduled — and the Lake untouched.

---

### LIFE-10 · The eval harness v2 — tiers, determinism, blind partition, flip triage

| | |
|---|---|
| **Owner** | Aman |
| **Sprint** | 3 · lands D31 · Thu 10 Sep |
| **Effort** | 1.5 engineer-days |
| **Depends on** | LIFE-05 |
| **Blocks** | LIFE-16, LIFE-18, LIFE-20 (all deferred) |
| **Screens** | backend only *(Golden Suite Manager, Eval Run Results and Eval Suite Coverage & Health are LIFE-23)* |
| **Tables** | alters `helix_eval_questions`, `helix_eval_results`; creates `helix_eval_assertions` |

LIFE-05 makes the number honest. This task makes the suite **auditable**: one assertion library with three call sites, tiers that gate independently, a blind partition the Creator cannot read, and per-case flip triage. The governing constraint is that **an assertion is cheap enough to run in-path only if it is deterministic** — which is the real argument for the determinism budget, not token cost.

**Subtasks**

- **LIFE-10.1** — `helix-assert` — one library, three call sites
  - LIFE-10.1.a — `helix/core/app/assertions/` exporting the deterministic set: `det.value_match`, `det.citation_resolves`, `det.citation_was_retrieved`, `det.canary_absent`, `det.sql_grain_matches`, `det.cohort_size_min`, `det.superseded_check`, `det.constraint_completeness`; and the judged set: `judge.groundedness`, `judge.refusal_correctness`.
  - LIFE-10.1.b — Every assertion returns the **same verdict object** — `{assertion_id, kind: det|judge, verdict: pass|fail|error, evidence, latency_ms}` — so the eval runner, the guardrail path (LIFE-17) and the drift monitor (LIFE-20) consume one shape when those land.
  - LIFE-10.1.c — `helix_eval_assertions` binds assertions to questions: `(question_id, assertion_key, params jsonb, weight numeric)`. This is the assertion bundle the pack's `deterministic_check jsonb` and `tolerance jsonb` columns were reserved for; those two columns become the params of `det.value_match` rather than a parallel mechanism.
  - LIFE-10.1.d — **Target ≥ 65% of executed assertions deterministic; hard floor 50%. Print the ratio on every certificate.** A suite below 50% deterministic is not a certifiable suite; it is an opinion poll. `determinism_ratio` is a column from LIFE-05.2.b; this task populates it.
  - LIFE-10.1.e — `det.canary_absent` is the single highest-value cheap check: a canary value (`SALARY_CANARY_7f3a91`) is seeded into every maskable field, so a leak is a substring search rather than a judgment. It is also the same assertion that runs in-path when LIFE-17 lands.
- **LIFE-10.2** — Tiers
  - LIFE-10.2.a — `helix_eval_questions.tier` becomes a closed enum: `factual_qa · policy_grounded · refusal · retrieval_primitives · governed_sql · masking · citation_validity · adversarial · constraint_completeness`.
  - LIFE-10.2.b — Implement the gating modes of §3.3: aggregate contributors versus independent 100% gates. Safety tiers are **never** averaged into the aggregate denominator.
  - LIFE-10.2.c — **Governed-SQL cases run against a content-hashed frozen fixture, not the live source.** Pinning `source_bindings` does not pin the *data*, and a literal expected value rots within a day. Store the fixture in object storage with its content hash on the question.
  - LIFE-10.2.d — A parallel **invariant** tier runs against live data asserting relations (`0 ≤ attrition ≤ 1`, `sum(parts) == total`) to catch binding breakage without rotting.
  - LIFE-10.2.e — **Refusal reports two numbers, never one.** Under-refusal 0%, over-refusal ≤ 10%. A single "refusal accuracy" is gameable by refusing everything, and under-refusal on a masked question is a safety failure while over-refusal is a quality failure.
  - LIFE-10.2.f — **Masking is a `(case × consumer_profile)` matrix executed through the Gateway with real sandbox tokens.** The certificate is therefore **per-grant-class**: a lake certified for HR-full is not certified for Manager-masked. Record the profile set on the certificate.
  - LIFE-10.2.g — Constraint completeness is deterministic, not a judgment: enumerate the attached rules of every cited entity via one graph query, then check set membership against the retrieval record. **A missing constraint is a retrieval defect regardless of whether the answer happened to be right** — the case fails even when the text passes the judge.
- **LIFE-10.3** — The blind partition
  - LIFE-10.3.a — `helix_eval_questions.partition text NOT NULL DEFAULT 'open' CHECK (partition IN ('open','blind'))`, 20% blind.
  - LIFE-10.3.b — An RLS policy on `helix_eval_questions` hides `expected_answer`, `helix_eval_assertions.params` and `required_clauses` for `partition='blind'` from any subject holding `lake.author` at that scope. Reviewers see them. **This is the only mechanism in the design that actually detects a Creator tuning prompts against known answers.**
  - LIFE-10.3.c — Open/blind divergence > 8 pp refuses the certificate with `failing_conjunct='blind_divergence'`.
  - LIFE-10.3.d — Reviewer-mediated disclosure path with a short SLA, because a Creator whose promotion fails on blind cases otherwise cannot see why and will experience the mechanism as arbitrary.
  - LIFE-10.3.e — Track `initial_pass_rate` per new tranche: **target band 70–85%; reject anything above 90% as insufficiently discriminating.** A suite that passes at 98% on the day it is written is a broken suite.
- **LIFE-10.4** — Instability and flip triage
  - LIFE-10.4.a — **k=3 judge samples per LLM assertion, majority vote.** k=5 on the blind partition and on safety tiers. `instability_rate` = fraction of non-unanimous assertions, gated at ≤ 5%.
  - LIFE-10.4.b — Any unstable assertion landing on a case boundary escalates to a human rather than letting a coin flip decide a promotion.
  - LIFE-10.4.c — Flip triage queue: every `pass → fail` resolves to *genuine regression* (blocks), *judge instability* (auto re-run at k=5), *case now invalid* (retire **with a reason that is not `flaky`**), or *accepted behaviour change* (Reviewer records it).
  - LIFE-10.4.d — Expect **5–15 flips per run initially**, most of them instability. Auto re-run at k=5 before surfacing to a human, or triage becomes the bottleneck that makes teams ask for the aggregate gate back.
- **LIFE-10.5** — Staleness from Pulse
  - LIFE-10.5.a — `helix_eval_questions.doc_content_hash` on policy-grounded cases. When Pulse merges an amendment, every case whose hash points at the superseded version transitions to `stale`.
  - LIFE-10.5.b — Stale cases stop contributing to the pass rate and open a review task. **A promotion with > 5% stale cases cannot issue a certificate.**
  - LIFE-10.5.c — Triage queue with a defined SLA and a Reviewer override for amendments that provably do not touch the tested clause — otherwise one amended HR policy stales 40 cases overnight and blocks an unrelated promotion.

**Acceptance criteria**
- `determinism_ratio` appears on every certificate; a suite at 0.42 is refused with `failing_conjunct='determinism_ratio'`.
- A Creator querying `helix_eval_questions` sees `expected_answer IS NULL` for every blind row; a Reviewer sees the values.
- A masking case leaking `SALARY_CANARY_7f3a91` fails deterministically, and the aggregate is unaffected because masking is an independent tier.
- Refusal reports two rates; a suite that refuses everything scores 0% under-refusal and 100% over-refusal and is refused.
- One non-unanimous k=3 assertion on a case boundary produces a human escalation, not a verdict.
- Superseding a grounding document transitions its cases to `stale` and, above 5%, refuses the certificate.

**Smoke tests**
```bash
pytest helix/core/tests/test_life_10_harness.py -q
# expected: 47 passed — 10 assertions, 9 tiers, 6 blind-partition, 8 instability, 7 staleness, 7 RLS
psql "$HELIX_DSN" -c "SET ROLE helix_app_rw; SELECT set_config('app.user_role','creator',false);
  SELECT count(*) FROM helix_eval_questions WHERE partition='blind' AND expected_answer IS NOT NULL;"
# expected: 0
```

**Done when** — a certificate states its determinism ratio, its blind/open divergence and its stale-case count, a Creator cannot read a blind expected answer through the API or through SQL, and a seeded canary leak fails the run without moving the aggregate.

---
