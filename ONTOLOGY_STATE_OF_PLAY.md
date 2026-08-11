# The Meaning Layer — State of Play

**A written assessment before any code is changed.**
Date: 7 August 2026 · Scope: ontology, knowledge graph, OKF, Autopilot, Pulse, document ingest

Every number in this document was read out of the running system or the source tree, not
estimated. Where something does not exist, it says so plainly. The point of this document is
to be *usable as a plan*, which it cannot be if it flatters the current build.

---

## 0 · The five questions, answered in one page

| # | Your question | Short answer |
|---|---|---|
| **1** | Can the platform build Patients-360 as the Fortis document describes? | **Roughly half of it.** The spine — glossary, entities, mappings, graph, product, consumption — is real and working. Three things the document treats as central are missing: an **ontology authoring surface**, an **executable rule engine**, and **entity resolution that has ever actually run**. |
| **2** | Is there a genuine Ontology Hub or template? | **No.** There is a type registry (11 node types, 24 edge types) and per-type forms, but nothing that lets a human *design an ontology* — no starter packs, no visual modelling, no import of a standard vocabulary. This is the single biggest gap and the repos you cloned address it directly. |
| **3** | Where are we, honestly? | Part 1 below, feature by feature, with counts. |
| **4** | 10,000 mixed documents, scanned and digital, with Pulse keeping the graph fresh? | **No — not today.** Five specific blockers, all fixable, listed in Part 4. The file cap is 2,000, there is no OCR, `.pptx` and images are not accepted, the embedding table is **empty**, and Pulse has no derivation loop. |
| **5** | Do I need RDF, SPARQL, OWL, HermiT, triple stores? | **Some yes, some no.** Part 5 explains each in plain words. My recommendation: **adopt RDF/OWL as an *export and import* format, and SHACL as a validation language. Do not move the system of record onto a triple store.** Reasons given. |

---

# Part 1 — Where we actually are

## 1.1 The ontology backbone

**This exists and is stronger than the UI makes it look.**

Read from the live registry:

```
NODE TYPES (11)
  Anti-Pattern · Attested Computation · Business Rule · Document · Entity
  Few-Shot Example · Glossary Term · Metric · Process · Skill · Source Table

EDGE TYPES (24)
  applies_to · constrains · consumed_by · contradicts · derived_from · diagnoses
  duplicates · exemplifies · feeds · governs · grounded_in · instance_of · invokes
  joins_via · maps_via · measures · mitigates · owned_by · part_of · same_as
  serves · supersedes · surfaced_by · synonym_of
```

Twenty-four *typed* edge kinds is a real ontology backbone. Most catalogue products ship one
relationship called "related to". The Fortis document's `HAS_VISIT`, `HAS_DIAGNOSIS`,
`WORKS_IN`, `UNDER_POLICY` are all expressible today as instances of these families.

The live graph:

| | Count |
|---|---|
| Live concepts (`recorded_to IS NULL`) | **80** |
| Edges | **66** |
| Concept embeddings | **0** ⚠ |
| Lakes | 6 |
| Context products | 9 |
| Discovered source objects | 14 |

**The zero matters.** `LexicalSeeder`, `VectorSeeder` and `HybridSeeder` are all written
(`app/retrieval/seed.py`), and the vector path is selectable per lake. But nothing has ever
been embedded, so today every retrieval falls back to lexical matching. Semantic search — the
thing that finds "bonus payouts" from a table whose text never says "bonus" — is code-complete
and unfed.

## 1.2 Human in the loop

**This is the strongest part of the build, and it is genuinely unusual.**

- Seven types are authorable through **structured forms, not YAML**: Glossary Term, Metric,
  Business Rule, Entity, Anti-Pattern, Process, Skill. `Source Table` and `Document` are
  deliberately excluded — those are discovered, not typed by hand.
- Editing meaning **resets certification**, through one write path with no bypass.
- The review queue, proposals, semantic diff, conflict cards, certification ladder, quality
  scorecards, bulk operations and time-travel are all built.
- Maker ≠ checker is enforced structurally, not by convention.

What is missing is not governance. It is the **modelling surface** that should sit in front of
it — see 1.3.

## 1.3 Ontology creation — the gap

There is **no ontology hub, no template, no starter pack, and no visual designer.** Searching
the source for any notion of an ontology template returns nothing.

Concretely, today a domain expert building Patients-360 must:

1. Create `Patient` as an Entity — one form.
2. Create `Visit` as an Entity — another form.
3. Create the `part_of` or `feeds` edge between them — a third action.
4. Repeat, one concept and one edge at a time, for all fourteen concepts in the Fortis
   document.

There is no screen that says *"Healthcare · Patient 360 — this pack contains Patient, Visit,
Diagnosis, Encounter, Claim and the eleven relationships between them; review and accept."*
That is what an Ontology Hub is, and it does not exist.

This is also why Compose feels thin. Compose is a *pipeline runner* — brief, plan, execute. It
was never designed to be the place you **model** meaning. The modelling surface is simply
absent, and Compose is standing in for it.

## 1.4 The knowledge graph

Working: bitemporal concepts (business time and record time, both), supersede-and-insert with
`DELETE` revoked at the grant, typed edges with directionality and cardinality constraints,
neighbourhood traversal bounded at depth 3, unbounded `impacted_by` blast radius with a cycle
guard, and `as_of` resolution on both clocks independently.

Missing: any graph **visualisation worth the name** for modelling (as opposed to browsing), and
inference beyond the propose-only rules already written.

## 1.5 OKF v0.2

Implemented — reader, writer and trust families, 909 lines. Permissive conformance holds: a
concept carrying only `type` is accepted, unknown keys survive a round trip, v0.1 documents are
migrated on read. The bundle round-trips.

**But it is not yet an end-to-end story**, because nothing imports an OKF bundle *as a starting
ontology*. OKF today is an export format and an internal serialisation. The obvious use — ship a
Healthcare OKF bundle, import it, get Patients-360's skeleton in one action — is not wired.

## 1.6 Autopilot

| Piece | State | Evidence |
|---|---|---|
| Threads | Working | 5 threads |
| **Structured memory** | **Working** | **26 rows**, five kinds: `decision`, `preference`, `definition`, `constraint`, `open_question`; supersession by write-plus-pointer, never `UPDATE … SET`; `resolve_memory(thread, kind, as_of)` |
| Briefs | Working | 9 briefs, versioned, prose retained verbatim |
| Composition plans | Working | 15 plans, **344 plan items** |
| Mediation checkpoints | **Never exercised** | **0 rows** |

Memory is real and better than it looks — *"the rule we discussed yesterday"* resolves against
decision objects rather than a scraped transcript, and `as_of` makes *"what did we decide in
August?"* answerable.

**Zero mediation checkpoints is the notable number.** Entity resolution — Fortis Step 7, merging
`Patient_ID` / `PatientNo` / `Policy Holder` into one patient — has `cheap_pass` and `deep_pass`
written in `app/graph/reconcile.py`, and the human decision surface has never once been reached
in this system. It is untested in the only way that counts.

## 1.7 File support — the honest list

From `app/connect/files.py`:

```
TEXT      .txt .md .markdown .rst .log
TABULAR   .csv .tsv .xlsx .xls
DOCUMENT  .pdf .docx

MAX_FILES  2,000
MAX_BYTES  64 MB
```

Extraction uses `pypdf` (text layer only), `python-docx`, and `openpyxl` (first 5 sheets).

**Not accepted:** `.pptx`, `.ppt`, `.doc`, images of any kind (`.png`, `.jpg`, `.tiff`),
`.eml`/`.msg`, `.html`.
**No OCR of any kind.** A scanned PDF is accepted, yields no text, and becomes a `draft`
concept that states it has no text layer. That is honest behaviour, and it is not a solution.

## 1.8 Pulse

`app/pulse/events.py`, 470 lines: the `ChangeEvent` envelope, **T4** watermark polling and
**T5** snapshot diff. That is all.

Missing: the derivation loop. Nothing maps a change event to the affected concepts through the
graph's dependency closure, debounces, re-derives and gates. So today Pulse can *detect* that a
document changed. It cannot *update the meaning* that depended on it.

## 1.9 Not present at all

- **Executable decision rules.** `Business Rule` is an authorable concept — prose plus
  structure. There is no evaluator. Nothing in the source references a decision-rule table.
  Fortis Step 5 — *"IF age > 60 AND diabetic AND blood sugar > 220 THEN high risk"* firing
  automatically — cannot happen.
- **RDF, OWL, SPARQL, SHACL, Turtle** — no trace anywhere in the codebase.
- **Ontology templates or starter vocabularies.**
- **Document chunking** — documents become one concept each, whole.

---

# Part 2 — Could we build Patients-360 today?

Walking the Fortis document step by step.

| Fortis step | Helix today | Verdict |
|---|---|---|
| **1 · Raw Data Layer** | Connector SPI with capability flags. SQL and local files ship. | ⚠ **Partial** — no Oracle ERP, Salesforce, PACS, SharePoint or FHIR connector. The *framework* is right; four connectors are unwritten. |
| **2 · Metadata Discovery** | `discover()` / `profile()` split as a security boundary; 14 objects discovered live | ✅ **Yes** |
| **3 · Business Glossary** | `Glossary Term` type, structured editor, synonym chips, endorse/flag | ✅ **Yes** — and better than the document asks for |
| **4 · Ontology Creation** | Types and edges exist; **no designer** | ❌ **The gap.** Expressible, not authorable at a sensible speed |
| **5 · Business Rules** | `Business Rule` as prose + structure; **no evaluator** | ⚠ **Half.** You can *record* the rule. It will never *fire* |
| **6 · Semantic Mapping** | `grounded_in` and `maps_via` edges; mapping rules | ✅ **Yes** |
| **7 · Entity Resolution** | `cheap_pass` + `deep_pass` + mediation drawer, **0 checkpoints ever created** | ⚠ **Written, unproven** |
| **8 · Knowledge Graph** | Bitemporal typed graph, traversal, blast radius | ✅ **Yes** |
| **9 · Context Layer** | Retrieval with constraint completeness; Gateway Mode 1 `ask` and Mode 2 primitives | ✅ **Yes** |
| **Context Product** | Lake → Product overlay; 9 products live | ✅ **Yes** — and the product-owned meaning layer is more sophisticated than the document imagines |
| **Agent / BI consumption** | Mode 1, Mode 2, bundle export | ✅ **Yes** for agents. ⚠ No BI semantic endpoint |

**So:** you could stand up Patients-360 today and it would work end to end — but you would
hand-build the ontology one form at a time, your business rules would be documentation rather
than logic, and the moment two systems disagreed about who a patient is, you would be exercising
a code path that has never run.

---

# Part 3 — The four repositories

I read each one. They are not four versions of the same thing; they occupy four different
positions, and three of them are directly useful.

## 3.1 OntoCast — *the most immediately valuable*

`growgraph/ontocast` · Python · Apache 2.0

An agentic pipeline that turns documents into a knowledge graph. Its LangGraph workflow:

```
Convert to Text → Chunk → Summarize Chunks → Update Ontology → Normalize Ontology
   → Consolidate Ontology → Render Facts → Merge Facts → Validate Facts
   → Structural Check → Consistency Critic → Serialize
```

**What is worth taking:**

1. **`docling` for document conversion.** This is the single highest-value item in all four
   repos for you. Docling handles PDF, DOCX, PPTX, XLSX and images, with pluggable OCR —
   EasyOCR, RapidOCR, Tesseract — and a `force_full_page_ocr` option. It replaces our
   `pypdf`-text-layer-only path and **directly unblocks your 10,000-document use case**.
2. **The ontology *co-evolution* loop.** Each document may propose ontology changes, which are
   normalised and consolidated before facts are rendered against them. This is exactly the
   Ontology Hub behaviour we lack — the ontology grows *from* the documents rather than being
   hand-built first.
3. **Two critics** — `criticise_ontology` and `criticise_facts` — plus a `Structural Check` and
   a `Consistency Critic` before serialisation. We have propose-only, which is the same
   instinct; their loop is more developed.
4. **`graph_diff.py` and `graph_version_manager.py`** — graph-level diffing and versioning.
5. **`facts_invariants.py`** — invariants asserted over extracted facts. Very close in spirit to
   our constraint-completeness rule.

**What not to take:** its storage model. It writes to a triple store; we have a bitemporal
Postgres graph with row-level security. Ours is the right choice for a multi-tenant enterprise
product — see Part 5.

## 3.2 Context Ontology Accelerator (AWS) — *the closest architectural sibling*

`Scan → Model → Serve`, which is almost exactly our Connect → Compile → Gateway.

**What is worth taking:**

1. **Three-tier validation.** From `validation/schemas.py`:

   | Tier | Severity | Effect |
   |---|---|---|
   | `tier1_blocking` | `error` | blocks |
   | `tier2_scoring` | `warning` | scored |
   | `tier3_review` | `info` | flagged for a human |

   This maps onto our review queue and certification ladder almost without translation, and it
   gives us a principled answer to *"which ontology problems stop a release and which ones just
   lower a score?"* — a question we currently answer ad hoc.

2. **Ontology induction from relational schemas**, using embedding-based matching
   (`table_to_ontology.py`) plus a **generate-and-judge** strategy (`rigor_ontology.py`) where
   one model proposes and a second model judges. We already forbid a judge and an answer model
   from sharing a family — we have the governance and not the induction.

3. **Grounding against foundational ontologies** — Schema.org, Dublin Core, PROV-O, FOAF, FIBO.
   Rather than inventing `Patient` from nothing, match it to an established vocabulary. This is
   the seed of an Ontology Hub.

4. **VKG — Virtual Knowledge Graph, via Ontop.** This one deserves attention: it translates
   SPARQL into SQL against the source database, **without moving any data**. That is our
   "read in place" principle, expressed in the semantic-web idiom, with a mature engine behind
   it. If we ever want to answer a graph-shaped question directly against Oracle without
   copying rows, this is the technique.

5. **A proposal review workflow** (`proposals.py`) — same instinct as ours.

## 3.3 ndoli — *small, and one idea worth stealing*

A personal knowledge graph in Turtle files. Three tiers:

- **Tier 1 · Ontology** — the classes and relationships (the theory)
- **Tier 2 · Controlled vocabularies** — the actual entities (contacts, projects)
- **Tier 3 · Observations** — dated, immutable records of what happened

Two things worth having:

1. **The Observation tier.** *"Each observation is a dated, immutable record. Create a new
   instance rather than editing an existing one."* This is our supersede-and-insert discipline
   expressed in RDF — pleasing confirmation that the design is conventional in the field rather
   than idiosyncratic.
2. **OWL and SHACL declared side by side.** Its comment says it exactly: *"OWL handles
   semantics; SHACL shapes document expected structure. Shapes are descriptive, not enforced."*
   That distinction is the clearest one-line explanation of the two I have seen, and it is the
   right model for us — see Part 5.

## 3.4 OGIT — *a vocabulary, not a tool*

3,466 Turtle files across roughly fifty domain namespaces — Accounting, Audit, Auth, Compliance,
Data, Datacenter, Documents, Factory, and so on. It is a *published ontology* with a governance
model, not software.

**Worth taking:**

1. **The starter vocabularies themselves.** Import a namespace, get a hundred typed concepts.
   This is Ontology Hub content, ready-made and openly licensed.
2. **`dcterms:valid "start=2026-06-25;"`** — temporal validity on a term. We already have
   bitemporality; this is the same idea expressed in a standard.
3. **`ogit:validation-type "fixed"` with `ogit:validation-parameter "<csv>"`** — closed
   enumerations declared in the vocabulary itself. We should do this in our type registry.
4. **"Evolution over standardization"** as the contribution principle, plus attribution to the
   *organisation* rather than an individual. That is the right governance stance for a type
   registry that many teams contribute to.

---

# Part 4 — The 10,000-document use case

**Can we do it today? No.** Here is precisely what stops it, in the order it would break.

| # | Blocker | Where | Fix |
|---|---|---|---|
| 1 | `MAX_FILES = 2_000` — 10,000 files are refused before anything starts | `app/connect/files.py` | Raise the cap and make ingest resumable and batched; a single 10,000-file transaction is the wrong shape anyway |
| 2 | **No OCR.** Scanned PDFs and images produce empty text | `app/connect/files.py` | Adopt **docling** from OntoCast — PDF/DOCX/PPTX/XLSX/images with EasyOCR / RapidOCR / Tesseract |
| 3 | `.pptx` and images not accepted at all | `SUPPORTED` set | Same fix as #2 |
| 4 | **No chunking.** One document becomes one concept, whole | ingest path | A 400-page policy must chunk, and chunks must carry provenance back to page and section |
| 5 | **0 embeddings.** Semantic retrieval is unfed | `helix_concept_embeddings` | Wire the embedding job; the seeder code already exists |
| 6 | **Pulse cannot update meaning.** T4/T5 detect change; nothing re-derives | `app/pulse/` | Build the derivation loop: map → debounce → execute → gate |

**And one thing that is genuinely right already.** You said *"a normal RAG-like solution but
using our platform, not traditional RAG"* — and the difference is the part we have. Traditional
RAG shreds documents into vector chunks and hopes similarity retrieves the right ones. Helix's
constraint-completeness rule guarantees that a governing rule reaches the answer **even when it
shares no vocabulary with the question** — a payroll-pause rule reaching a leave question. That
is the actual product difference, it is built, and it is tested with 24 fixtures and a negative
control.

So the honest position: **the hard, differentiating half is done; the boring, industrial half —
OCR, chunking, scale, freshness — is not.**

Rough shape of the work: items 1–4 are the document pipeline (docling plus chunking plus
resumable batch ingest); item 5 is a job; item 6 is the largest, because incremental derivation
touches the graph's dependency closure.

---

# Part 5 — The vocabulary, in plain words

You said you do not fully follow these terms. Here is each one, what it actually is, and
whether you need it.

### RDF — *a way of writing facts as three-part sentences*

Every fact is **subject → predicate → object**. "Rahul — hasVisit — Visit123". That is a
*triple*. A pile of triples is a graph.

**We already do this.** Our `helix_edges` table is subject, predicate, object — `from_concept`,
`edge_type`, `to_concept`. RDF is a standard *notation* for what we already store.

### Turtle (`.ttl`) — *the readable file format for RDF*

```turtle
kg:rahul  a           schema:Patient ;
          schema:name "Rahul Sharma" ;
          ndoli:hasVisit kg:visit_123 .
```

That is three triples about one subject. Nothing more exotic than that. `@prefix` lines at the
top are just abbreviations for long URLs.

**Verdict: worth having as an import/export format.** It is how you would ingest OGIT's fifty
namespaces, or hand a client's ontology to another tool.

### OWL — *the language for saying what a class MEANS*

OWL lets you state things a database cannot: "every Patient is a Person", "a Patient can have at
most one primary physician", "`hasParent` is the inverse of `hasChild`", "these two classes can
never overlap".

The payoff is **inference** — state that `Cardiologist` is a subclass of `Doctor`, and a query
for doctors returns cardiologists without anyone writing that rule twice.

**Verdict: the *ideas* yes, the full language no.** Our type registry already carries
directionality, permitted source and target types, and cardinality. That is the useful 20% of
OWL. Full OWL brings decidability problems most enterprises never need.

### SHACL — *the language for saying what a record must LOOK like*

Where OWL says what a Patient *means*, SHACL says a Patient node *must have* a name, exactly one
date of birth, and a phone number matching a pattern.

The distinction, as ndoli puts it: **OWL handles semantics; SHACL documents structure.**

**Verdict: this is the one I would actually adopt.** It is a standard way to express exactly the
validation our structured editors do by hand, and it would let a client bring their own shapes.

### SPARQL — *SQL, but for graphs*

```sparql
SELECT ?patient WHERE {
  ?patient a :Patient ; :hasDiagnosis :Diabetes ; :hasTest ?mri .
  ?mri :date ?d . FILTER(?d > "2026-02-01"^^xsd:date)
}
```

That is the Fortis document's *"which diabetic patients had an MRI in the last six months"*.

**Verdict: worth offering as a query interface eventually, not as the engine.** Our Gateway
Mode 2 primitives (`search`, `get_concept`, `traverse`, `query_data`) already answer these
questions; SPARQL would be a second, standards-based door onto the same graph.

### Reasoners — HermiT, ELK

A **reasoner** reads your OWL and works out consequences you did not state, and tells you when
you have contradicted yourself — "you said every Patient is a Person and that Rahul is a Patient
but not a Person; that is inconsistent."

- **HermiT** — complete and thorough; handles rich OWL; slower.
- **ELK** — deliberately limited to a simpler OWL profile (EL) so it can be *very* fast on large
  ontologies. SNOMED CT, the medical vocabulary with 350,000 concepts, is the classic ELK case.

The AWS accelerator runs HermiT as its **tier-1 blocking** validator — an inconsistent ontology
does not ship.

**Verdict: valuable, and only once you have an Ontology Hub worth checking.** A reasoner over
80 concepts is theatre. A reasoner over an imported healthcare vocabulary is a genuine safety
net.

### Triple stores — Apache Fuseki, pyoxigraph

A **triple store** is a database whose native unit is the triple, and which speaks SPARQL.

- **pyoxigraph** — embedded, in-process, no server. OntoCast's default. Perfect for "hold this
  ontology in memory, reason over it, throw it away".
- **Apache Fuseki** — a real server, for a persistent shared graph.

**Verdict — and this is the important recommendation: do not move the system of record onto a
triple store.**

Our Postgres graph gives us four things a triple store would cost us dearly:

1. **Row-level security** — our entire multi-tenant isolation model is Postgres `FORCE RLS`.
   Triple stores do not have per-row tenancy.
2. **Bitemporality** — both business time and record time, on every concept.
3. **The immutable hash-chained ledger**, in the same transaction as the write.
4. **Maker ≠ checker**, enforced by database constraint.

Rebuilding those on Fuseki would be a year of work to end up where we started.

**Instead: use a triple store as a side-car.** Project the graph into in-memory pyoxigraph when
you need to run a reasoner, validate SHACL shapes, or answer a SPARQL query — then discard it.
Postgres stays the truth; RDF becomes a lens.

### OBDA / VKG — *the one that fits us best*

**Ontology-Based Data Access.** You declare a mapping — "the `patients` table's `pid` column is
a `:Patient`" — and an engine such as **Ontop** rewrites incoming SPARQL into SQL against the
real database. No copying. No sync. The graph is *virtual*.

This is the AWS accelerator's `vkg` package, and it is **the semantic-web world independently
arriving at our read-in-place principle.** Of everything in Part 5, this is the technique most
worth a serious look.

---

# Part 6 — What I would build, in order

Sequenced so each step is useful on its own, not only at the end.

### 1 · Ontology Hub — starter packs *(the biggest single win)*

A screen that offers curated packs — Healthcare · Patient 360, Financial Services, Retail,
Manufacturing — each a set of concepts *and* the typed edges between them. Accept the pack,
review it in the existing queue, edit anything, discard the rest. Seed the packs from OGIT's
namespaces and from Schema.org, so the content is standards-grounded rather than invented.

*This directly answers your question 2, and turns Patients-360 from fourteen forms into one
review.*

### 2 · Document pipeline — docling, OCR, chunking

Replace `pypdf` with docling. Accept PPTX and images. OCR scanned pages. Chunk long documents
with provenance back to page and section. Raise the file cap and make ingest resumable.

*This unblocks your question 4 and is the largest practical unlock in the list.*

### 3 · Feed the embeddings

A job over existing concepts, then on every write, with the content-hash short-circuit that is
already designed. Turns on vector and hybrid seeding, which are already written.

### 4 · Ontology validation, three tiers

Adopt the AWS tier model — blocking / scoring / review — as the ontology's own quality gate,
wired into the existing scorecards. Add SHACL shapes per node type. Add a reasoner (ELK first;
it is fast and sufficient) once packs exist to check.

### 5 · Executable decision rules

Give `Business Rule` an evaluator, so the Fortis high-risk-patient rule fires instead of merely
being documented. This is a substantial piece — trigger predicates over governed metrics,
condition tiers, typed exceptions, an authority chain — and it is the difference between a
catalogue and a platform.

### 6 · Pulse derivation loop

Map change events to affected concepts through the dependency closure, debounce, re-derive, and
gate where meaning changes. *Data flows; meaning waits for a human.*

### 7 · RDF/OWL import–export, and a SPARQL door

Turtle in and out. Then optionally a virtual-graph endpoint over bound sources, following the
Ontop/VKG pattern.

---

## One closing note

The thing worth saying plainly: **the parts of this platform that are hard to build are largely
built**, and the parts that are missing are mostly conventional. Governance, bitemporality,
tenancy, constraint completeness, attestation, maker-checker — those are the parts that take a
year and that competitors skip. An ontology template gallery, an OCR pipeline and a chunker are
work, but they are known work.

The gap between where this is and where the Fortis document imagines it is narrower than the
Compose screen currently suggests. What is missing most is not capability — it is a surface that
lets a domain expert *see and shape the meaning layer*, instead of filling in one form at a time.
