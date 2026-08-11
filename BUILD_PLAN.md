# Build Plan — the meaning layer, end to end

Ordered, dependency-first, with the proof for each phase stated before it is built.
Companion to `ONTOLOGY_STATE_OF_PLAY.md`, which is the assessment this plan answers.

---

## The bar, stated once and applied to every phase

You said it plainly: *not like you implement Context Pulse and it is hard-coded and does not
work on the actual data sources.* So every phase below is only "done" when all six hold.

| | Definition of done |
|---|---|
| **1 · Real data path** | The feature runs against a live source in `deploy/compose/`. No fixture, sample or constant on the product path. If a list of domains, prefixes or keywords is hard-coded anywhere in the compile path, the phase is not done — there is already a test that fails on this and it stays. |
| **2 · Hardened backend** | Alembic migration · `FORCE RLS` on every new table · composite FK into tenant tables · typed error envelope with `reason_code` and `remediation` · no `SELECT *` · parameterised SQL only · statement-count bounds on hot paths. |
| **3 · Real UI** | A screen a non-engineer can operate. Not a JSON dump behind a button. Empty, loading, error, denied and partial states all designed. Keyboard operable. Same PwC surface as the rest — no dark panels, no blue stock. |
| **4 · Human in the loop** | Anything the machine infers is **proposed**, never written. The human decision surface exists and is reachable from where the work is. |
| **5 · A test that fails on regression** | Not a smoke test. A test that asserts the *behaviour*, including a negative control where one is meaningful. |
| **6 · Proven live, and shown to you** | I run it against the real source and paste the actual output — counts, page numbers, the refusal text. Not "this should work". |

**One rule I will hold to across all of it:** if a phase turns out to be bigger than I said, you
hear that when I find out, not at the end.

---

## The order, and why it is this order

```
0 · Proving ground ─┬─ 1 · Document pipeline ─┬─ 2 · Embeddings ─┐
                    │                         │                  │
                    └─ 3 · Connectors ────────┴──────────────────┼─ 4 · Ontology Hub
                                                                 │        │
                                                                 │        ↓
                                                                 └─ 5 · Entity resolution
                                                                          │
                                                                          ↓
                                                                    6 · Pulse
                                                                          │
                                                                          ↓
                                                                7 · Patients-360 walkthrough
                                                                          │
                                          8 · Validation ─ 9 · Rules ─ 10 · RDF ─ 11 · Deferred UI
```

Phases 0–7 are the critical path to a live Patients-360 demo. Phases 8–11 harden and extend
after there is something real to harden.

---

# Phase 0 · The proving ground

**Nothing below can be honestly tested without real sources, so this is first.**

### Ships
- `deploy/compose/docker-compose.yml` — PostgreSQL 16 + pgvector, MySQL (OpenMRS backend),
  MinIO, MongoDB, Redpanda, Valkey. Health-gated startup ordering, pinned image digests.
- **OpenMRS with its demo dataset** — real synthetic patients, visits, providers, observations,
  diagnoses. This is the anchor: Patients-360 is built on genuine clinical data, not rows I made up.
- `scripts/seed_fortis.py` — generates the rest of the Fortis world:
  - a **HIS** schema in Postgres with declared foreign keys (so join rules come from real keys)
  - a **CRM** schema (contacts, insurers, corporate clients)
  - a **billing/ERP** schema (invoices, claims)
  - **real files** — digital PDFs, DOCX, XLSX, PPTX, and **genuinely scanned PDFs** rendered to
    image with no text layer, so OCR is actually proven rather than assumed
  - deliberate identity collisions: the same patient as `patient_id`, `person_uuid`,
    `PolicyHolder` and an email, so Phase 5 has something real to resolve
  - deliberate contradictions between systems, so mediation is not a formality

### Proof
`docker compose up`, then `scripts/verify_env.py` prints service health, table counts, file counts
by type, and asserts at least one PDF has **no extractable text layer**.

**Size: M** · No frontend.

---

# Phase 1 · Document pipeline

The largest single unlock. Everything unstructured depends on it.

### Ships — backend
- **docling** replaces `pypdf`. Accepts `.pdf .docx .pptx .xlsx .xls .csv .txt .md .png .jpg .tiff`.
  OCR via Tesseract/EasyOCR with `force_full_page_ocr` for scanned pages.
- New table **`helix_passages`** — `text`, `page`, `section`, `heading_path`, `ordinal`,
  `document_concept_id`, `content_hash`, `embedding halfvec(1536)`, HNSW index, RLS.
  Passages are **evidence, not concepts** — never in the type registry, never certified.
- **The chunking cascade**, structure-first:
  1. docling `HybridChunker` — headings, sections, tables, page anchors. **A table is one chunk
     regardless of size.**
  2. size correction — split at the next boundary down, never mid-sentence; merge small
     segments but **never across a heading**
  3. **heading path prepended** to each chunk's embedded text
  4. embedding-similarity fallback, only for documents with no structure at all
  5. furniture removal — repeating headers, footers, page numbers
  - The tokenizer is configured from the bound embedding model, so chunks cannot silently
    overflow and truncate.
- Resumable, batched ingest. `MAX_FILES` raised with a per-batch commit, so a failure at
  document 14,000 resumes rather than restarts.

### Ships — frontend
- **Document viewer**: original on the left, passages on the right with page anchors; clicking a
  passage scrolls the original. Corrections are made on the extraction, never by retyping.
- **Ingest console**: live progress, per-file outcome, refusals with the reason on the row.

### Proof
Ingest the Phase-0 corpus. I show you: total passages, a **scanned** PDF's OCR'd text with its
page numbers, a table that survived as one chunk, and a refused file with its stated reason.
Test asserts the inversion case — a chunk containing an exclusion clause carries `Exclusions` in
its heading path.

**Size: L**

---

# Phase 2 · Embeddings, governed

### Ships — backend
- **An `embed` task slot** in the model catalogue. Today there is none, so embedding would be the
  one model call in the platform that nothing governs — allowlist, ledger, swap without deploy.
- Embedding job over concepts **and** passages, with the content-hash short-circuit so
  re-embedding unchanged text costs zero model calls.
- `halfvec(1536)` — 2 bytes per dimension, roughly 1.8 GB for 600K passages instead of 3.6 GB.
- Backfill of the existing 80 concepts.

### Ships — frontend
- The `embed` slot in the model catalogue, with the same binding UI as the other slots.
- **Coverage indicator** per lake: *"embedded 12,481 of 12,481 · last run 4m ago"*, because an
  embedding table that silently stops filling is invisible otherwise.

### Proof
`helix_concept_embeddings` and `helix_passages` non-zero. A question whose answer is only
reachable by vector seeding returns the right concept and would fail on lexical alone. A second
run reports zero model calls.

**Size: M**

---

# Phase 3 · Connectors

Seven, chosen for capability coverage rather than logo coverage. Each is a full SPI
implementation — `manifest · auth · test() · discover() · profile() · read() · capture() ·
health()` — with honest capability flags and a generated grant script including the
FUTURE/DEFAULT clause.

| Order | Connector | Against | Proves | Tier |
|---|---|---|---|---|
| 3.1 | **PostgreSQL** (harden existing) | seeded HIS | declared FKs → real join rules | T2 trigger |
| 3.2 | **MySQL / MariaDB** | OpenMRS | the SPI is not Postgres-shaped | T4 watermark |
| 3.3 | **Files & folders** (now via docling) | local dir | scanned + digital documents | T5 snapshot |
| 3.4 | **S3 / object store** | MinIO | key/secret auth, bucket semantics | T6 events |
| 3.5 | **REST / FHIR** | OpenMRS FHIR | no schema to introspect | T4 cursor |
| 3.6 | **MongoDB** | Mongo CE | schemaless discovery — the hard case | T5 |
| 3.7 | **Change feed** | Redpanda | the only honest "live" badge | T1 |

Two framework-level behaviours, built once and inherited by all seven:
- `object_count == 0` emits *"0 objects discovered — verify metadata grants"*, **never
  "connected successfully"**.
- PII auto-classification at `discover()` time, surfaced for steward confirmation rather than
  applied silently.

### Ships — frontend
Auth is **method-first**: pick source type, pick auth *method*, render that method's fields —
so MinIO asks for a key and secret and never for a connection string. Capability flags shown
honestly, including `deletes_detectable`, which is the flag teams forget and the one that
silently corrupts a lake.

### Proof
Per connector, against the live container: discovered object count, a profile result, and the
capability flags. Plus the honest-failure case — a connection with no metadata grant reporting
zero objects rather than success.

**Size: XL** — this is the longest phase. I will report per connector, not at the end.

---

# Phase 4 · Ontology Hub

The centrepiece, and the direct answer to *"where do I create ontologies?"*

### Ships — backend
- `helix_ontology_packs` + `helix_pack_items`. A pack is **concepts and the typed edges between
  them**, plus constraints — not a list of terms.
- **Pack import** as a batched proposal: accept the pack, every concept and edge lands in the
  existing review queue, edit or discard individually. **Nothing is written without a human click.**
- **A Healthcare · Patient 360 pack**, seeded from OGIT namespaces and Schema.org so the content
  is standards-grounded rather than invented by me.
- **OKF bundle import** — finally closing the loop so OKF is a way *in*, not only a way out.
- **Induction, propose-only, two sources:**
  - from discovered relational schemas — embedding match against the pack's concepts
  - from **passages** — ontology-guided extraction, so a policy PDF can propose
    `Insurance Claim` with `grounded_in` edges to the passages that justified it
  - generate-and-judge, with the existing rule that judge and answer models cannot share a family

### Ships — frontend
- **Hub browse → preview → accept.** The preview shows the impact before the decision: how many
  concepts, how many edges, what collides with what already exists.
- **An ontology canvas.** Nodes and typed edges, drawn. Create a relationship by dragging between
  two concepts and choosing its type from the registry, with validation-as-you-draw — *"a Metric
  must measure an Entity"* fails on the canvas, not at promotion.
- **Per-type templates** so a new Business Rule opens pre-structured.

### Proof
From an empty lake: accept the Healthcare pack → I show the exact concept and edge counts landing
as proposals → accept in the queue → the graph renders Patient → HAS_VISIT → Visit →
HAS_DIAGNOSIS → Diagnosis. Test asserts **zero concepts exist before the human click**.

**Size: XL**

---

# Phase 5 · Entity resolution, actually exercised

`helix_mediation_checkpoints` has **0 rows**. This code has never run in this system.

### Ships
- Harden `cheap_pass` / `deep_pass`. Value overlap **counted by SQL** — a number, never a model
  estimate. Observed join paths mined from query history.
- All five conflict types, each with its correct resolution, and `park` as a first-class outcome
  that blocks nothing and guesses nothing.
- `authoritative_for` at **attribute level** — OpenMRS authoritative for clinical status, the
  billing system for amounts actually paid.
- Approving an overlap resolution **automatically registers a Pulse drift check**.

### Ships — frontend
The mediation drawer is built and unreachable. It becomes reachable from both doors — the
Autopilot thread and the Atlas conflict queue — with the two sub-ontology nodes side by side and
the evidence quoted.

### Proof
The same patient across four systems. I show: **zero canonical entities before the click**, the
conflict card with its measured overlap percentage, the merge, and the source namespaces
surviving underneath so *"which system said this?"* stays answerable.

**Size: L**

---

# Phase 6 · Pulse, end to end

### Ships
- **The derivation loop** — the missing half. Map a change event to affected concepts through the
  `grounded_in` dependency closure → debounce (10k row-changes in one table become one refresh) →
  execute → **gate where meaning changes** → reconciliation sweep.
- All five tiers against real sources: **T1** Redpanda, **T2** Postgres trigger with an
  install/uninstall script a DBA can review, **T4** watermark on MySQL and FHIR, **T5** snapshot
  diff on files and MinIO, **T6** MinIO bucket events.
- **Passage-level diffing** — a changed policy re-embeds only the passages that changed, not all
  800.

### Ships — frontend
Pulse tab showing the **honest** tier per connection (no fake "live" badges), freshness SLO,
watermark position, DLQ depth, and the review items raised — each naming the concepts affected.

### Proof
Two demonstrations, side by side:
- change a patient's phone number → flows silently, no review item
- change a clause in the insurance policy PDF → **a review item appears naming the concepts
  grounded in the changed passages**, and nothing in the graph moves until a human accepts

*Data flows; meaning waits for a human* — demonstrated, not asserted.

**Size: L**

---

# Phase 7 · The Patients-360 walkthrough

Not a feature. The rehearsed run, from an empty database to a cited answer, with a script that
verifies each step so it cannot rot.

Connect 7 sources → discover → accept the Healthcare pack → Autopilot proposes concepts from
schemas and passages → human reviews → mediate the patient identity conflict → compile → ask
*"which diabetic patients had an MRI in the last six months with a claim pending?"* → get the
answer **with citations down to page and section** → change a source → watch Pulse route it.

**Size: M** · Ships the runbook and a `verify_demo.py` that runs the whole path headless.

---

# Phase 8 · Ontology validation, three tiers

Adopting the model from the AWS accelerator, which maps onto our queue almost without translation.

| Tier | Severity | Effect |
|---|---|---|
| `tier1_blocking` | error | blocks the release |
| `tier2_scoring` | warning | lowers the scorecard |
| `tier3_review` | info | raises a queue item |

Plus **SHACL shapes per node type** — a standard way to express the validation our editors already
do by hand — and **ELK** as the reasoner (fast, sufficient, and the right profile for large
imported vocabularies). Frontend: a validation report on the pack and on the lake, wired into the
existing scorecards with drill-through to the failing concepts.

**Size: L**

---

# Phase 9 · Executable decision rules

Today `Business Rule` is prose. This gives it an evaluator: trigger predicates over **governed
metrics**, condition tiers, typed exceptions, an authority chain, effective dates, and
`invokes`/`overridden_by` so rules compose instead of contradicting silently.

Frontend: a structured rule builder, and *"evaluate this rule against these live values"* — which
returns the action, the authority chain and every exception checked, all cited.

**Proof:** the Fortis high-risk-patient rule fires against **real OpenMRS patient data**, not a
worked example.

**Size: L**

---

# Phase 10 · RDF, OWL and a SPARQL door

Turtle in and out. OKF ↔ RDF mapping. **pyoxigraph as a side-car** — project the graph in, run the
reasoner or a SHACL validation or a SPARQL query, discard. Postgres stays the system of record;
RDF is a lens. Optionally a virtual-graph endpoint over bound sources following the Ontop/VKG
pattern.

Export fidelity is stated honestly in the UI: concepts survive, the typed edge families flatten.

**Size: M**

---

# Phase 11 · The deferred UI surfaces

From the User Journey audit, still outstanding: §1 Stage Matrix Board · Release Calendar ·
First-Run Console; §4 Gateway API Explorer · Deprecation & Sunset · Kill-Switch; §7 Break-Glass ·
Delegation & Recertification · IdP-SCIM.

§1 needs a schema change before any of it can be real, so it is last rather than first.

**Size: XL**

---

## How I will work it

- **One phase at a time, sequentially.** No parallel agents.
- **I report at the end of each phase** with the live output, not at the end of the plan.
- **If a phase grows, you hear it when I find out.** Phase 3 and Phase 4 are the two I expect to
  be largest, and I will report per connector within Phase 3 rather than going quiet for it.
- **Nothing is marked done until all six criteria at the top hold** — particularly criterion 1.

The first thing I will build is Phase 0, because every claim in every later phase is unverifiable
without real sources to make it against.
