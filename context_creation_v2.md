# Creating a Context Product — v2, from scratch

Supersedes `context_creation.md`. Everything below was verified against the
running platform, and it differs from v1 in four ways that change what you will
actually see on screen:

| | v1 | v2 |
|---|---|---|
| **Execute plan** | blocking POST that timed out at 30s | detached — returns in ~2s and **streams live** |
| **Open questions** | five, mostly answerable from the schema | one, and it names what it ruled out |
| **Answering them** | nowhere to reply | **conversation in Compose**, questions are buttons |
| **Entity names** | `drugs` → `Drugs` | `drugs` → **Drug**, aligned to your adopted vocabulary |

---

## What you already have

| Catalogue | Item | State |
|---|---|---|
| Connections | `Med_DB1` — postgres, T4 | active |
| Connections | `Med-DB2` — postgres, T4 | active |
| Connections | `MedAssist KB` — files, T5 | active |
| Models | `gpt-5.4-mini` → `llm_model` | active |
| Models | `text-embedding-3-small` → `embedding_model` | active |
| Task slots | `autopilot.plan` · `autopilot.chat` · `graph.induct` · `atlas.summarise` · `retrieval.answer` · `index.embed` | mapped |

Schema at `0021_method_evaluations`.

> **The Catalogue is supply; a product states demand.** Approving a connector
> for the workspace is not the same act as deciding a product reads it.

---

## Where the model is used, and where it is not

This is the question v1 could not answer honestly, so it is worth stating before
you start.

**Deterministic — a model would be strictly worse.** Table mappings, join rules
from declared foreign keys, cardinality, sensitivity proposals from your rules.
Every one traces to a column or a key that discovery actually found. The plan
banner says so.

**The model, because nothing else gets there.**

- **Entity naming.** `dosing_rules` → `Dose Schedule`. No amount of string
  processing reaches that; v1's `_humanise` produced "Dosing Rules", which is
  the table name re-cased.
- **Descriptions**, with a rejection guard: a sentence that merely restates the
  table name is discarded in favour of the rule-derived one.
- **Vocabulary alignment** against the ontology you adopted.
- **The conversation** — answering your open questions.

**One call per plan**, batched. Every entity carries `named_by`, so you can see
which names a machine judged. **With no model bound it degrades to the
mechanical name and says so** — the deterministic result is the floor, not a
fallback that loses work.

---

# Part A · Lake and Product

### A.1 · Create the Lake

**Sidebar → Lakes → New lake** → `MedAssist Clinical`

A lake is a **holder** — a name, a domain, a set of products. No environments.
Its Overview reads **SOURCES CHOSEN · 0 — of 3 your Catalogue offers**, which is
correct: nothing has been given to it.

### A.2 · Create the Product

**Products → New Context Product** → `Clinical Support Copilot`,
☑ **Compile its own meaning layer**.

The product now owns a layer that **wins over the lake's shared layer on the
same path**. A second product in the same lake can disagree without duplicating
anything.

### A.3 · Choose its sources

**Overview → Sources it compiles from → Choose sources** → tick all three.

Resolution is **product → lake → nothing**. If neither has chosen, a compile is
refused with `422 compile.sources.unchosen` rather than running over zero
sources — a compile of nothing *succeeds*, which looks like a pass.

### A.4 · Pick the representation

**Product → Methods.** Four cards; the active one carries an orange rule,
unavailable ones are greyed **with their reason**.

| Method | Best at | State |
|---|---|---|
| **`okf_files`** | **Portability and provenance — the bundle explains itself and survives the platform** | **← this run** |
| `pg_edges` | Scale, tenancy, two clocks | platform default; measured winner on MRR and latency |
| `fuseki_rdf` | Inference and interop — transitive closure in one query | live (see D.1) |
| `neo4j_graphrag` | Multi-hop path finding | placeholder |

**Choose `okf_files`.** It is the representation this walk uses throughout, and
it is the one where you can see what was built without the platform: a git-able
markdown tree where every relationship is a link inside a file.

Two things about the choice:

- **Set it before you execute.** It is read at compile time, so switching
  afterwards does not retro-render a bundle — you would recompile.
- **Changing it later does not recompile.** Existing meaning stays exactly as it
  is until you run a compile, because rebuilding a graph as a side effect of a
  settings change is the kind of surprise that costs a steward a day.

`pg_edges` is the platform *default* — what a product gets when nobody chooses —
and it wins the measured comparison in Part E on ranking and latency. That is a
reason to compare them (Part E), not a reason to start there.

---

# Part B · Compose — the part that changed most

**Product → Compose.** The banner confirms you are writing into this product's
own layer.

### B.1 · Open the thread, post the brief

Click **Open thread**, then write in the Brief box:

> *Clinical decision support. I care about drug safety — interactions,
> contraindications, restricted antimicrobials — and about triage against the
> protocol documents. Do not include anything that identifies a patient.*

**Post brief.** This writes no meaning. The right-hand rail fills with **what
the Autopilot heard** — your exclusions, your scope terms — beside your own
words, so a mis-extraction is visible before anything acts on it.

Read that rail. If your patient-identification exclusion is not in it, fix the
brief rather than discovering it after the compile.

### B.2 · Draft a plan

**Draft a plan.** You get an artefact, not a chat scroll:

```
OBJECTS READ  12   ENTITIES PROPOSED  8   JOINS FROM DECLARED KEYS  7
SENSITIVITY PROPOSALS  1
```

**The entity names are the visible change.** On this schema:

| source table | name | named by | aligns with |
|---|---|---|---|
| `dosing_rules` | **Dose Schedule** | autopilot.plan | Dose Schedule |
| `drugs` | **Drug** | autopilot.plan | Drug |
| `vitals` | **Vital Sign** | autopilot.plan | Vital Sign |
| `interactions` | **Drug Interaction** | autopilot.plan | — |
| `prescriptions` | **Prescription** | autopilot.plan | — |

Singular, business nouns, and three of eight matched to terms your adopted
ontology supplied. `aligns_with` is a **proposal a steward reviews**, never
applied — and the model can only propose a term the pack actually offered, so it
cannot align to a concept that does not exist.

If you have adopted no vocabulary yet (Part C), names are still inferred from
columns; only the `aligns_with` column stays empty.

### B.3 · Read the open questions — there should be about one

v1 asked five, four of which the schema already answered. It now reads the
**declared foreign keys**: on `allergies`, the source itself says `patient_id`
references `patients`, so `allergy_id` is the grain and there is no question.

What survives is genuinely ambiguous:

> ``prescriptions`` has 2 candidate identifiers (rx_id, drug_code) that the
> schema does not resolve. Which one is the grain?
> *already ruled out by declared keys: encounter_id*

**Will not do** reports the rest: *"Not asking about the grain of 7 table(s) —
their declared foreign keys already say which column identifies the row."*

### B.4 · Answer it — the conversation is right there

Below the plan is **Conversation**, with a **Waiting on you** strip. The open
question is a **button**. Click it, and it becomes the context for your reply:

```
answering  `prescriptions` has 2 candidate identifiers…
you  rx_id is the grain; drug_code references drugs.
bot  Understood: `rx_id` is the grain, and `drug_code` references `drugs`.
     I'll carry that into the next plan revision.
```

That is a real `gpt-5.4-mini` call through the `autopilot.chat` slot, persisted
to the thread. The answer is **tagged to its question** rather than floating in
a transcript somebody has to correlate afterwards.

> This lives here rather than in the top-right Autopilot drawer on purpose. The
> drawer asks the platform about itself from anywhere; this is the working
> conversation about *this build*, and it belongs beside the artefact.

⌘↵ sends. The thread outlives the run — follow-ups later resolve against
recorded decisions, not a scraped transcript.

### B.5 · Approve

**Approve plan.** You are approving your own plan, deliberately: Dev is ungated,
and this is the operator approving their own working compile. Four-eyes applies
at promotion, not here.

### B.6 · Execute — and watch it

**Execute plan.** The button returns in about **two seconds** and the console
narrates for roughly **90–110 seconds** while the run works. That gap is the
point: the work is minutes of round trips to a remote database, and the button
is no longer waiting for it.

```
EXTRACT     Reading the 3 sources this product selected, one namespace each
            → "Cross-namespace edges: 0 — the sub-ontologies are strangers"
RECONCILE   Identity questions raised from measured value overlap. NOT decided.
MEDIATE     ⏸ PAUSED — waits for you
UNIFY       (runs only after every question is settled)
```

> **In v1 this timed out.** The compile ran inside the HTTP request — minutes of
> round trips behind a 30-second browser ceiling — so the screen said *"the API
> did not answer in time"* while the compile ran to completion, and the obvious
> next move was to start a second one. It is now detached: the run gets a job
> id, and the console reads the events the runner persists as it writes them. A
> refresh mid-run **resumes** rather than losing the story.

### B.7 · Settle MEDIATE

When it pauses, the conflict cards load **automatically**. Each shows both
readings side by side with the evidence — *"these two share 86% of email
values"*, counted in SQL, not estimated.

`map` shows exactly what it will create before you confirm. **Zero canonical
entities exist until you click.** `park` is a legitimate outcome: it blocks
nothing and guesses nothing.

Then the run resumes and UNIFY writes.

---

### B.8 · What your OKF run produced

You chose `okf_files` in §A.4, so the compile you just ran rendered a bundle.
Verified end to end over your three sources:

```
plan promised   7 joins from declared keys
compile ->      method=okf_files   concepts=12   relationships=7   (~100s)
graph ->        12 nodes, 7 edges, read from the bundle
                method=okf_files  stale=false  generation=1

   allergies.md      -joins_via-> patients.md
   encounters.md     -joins_via-> patients.md
   prescriptions.md  -joins_via-> encounters.md
   vitals.md         -joins_via-> encounters.md
```

Twelve concepts because EXTRACT writes one per discovered object across the
three sources. Seven joins because that is how many foreign keys your schemas
declare — **transcribed, not inferred**. Nothing crosses a source boundary:
that is MEDIATE's decision and a human's to make.

The archive holds one `.md` per concept plus a generated `index.md` per
directory. A relationship is `[patients](patients.md)` **inside the body** — no
table, no schema, nothing outside the file.

`index.md` is generated **per directory** (§8), so a 10k-concept bundle never
produces one flat file: you open the root, follow one link down, read only what
you need.

**Product → Graph** parses the bundle's own links, not the edge table — the
response carries `method: okf_files` and a note saying so, and node ids are
**paths** (`med_db1/tables/allergies.md`) rather than database ids. That is how
you can tell at a glance which store answered.

A link to something the bundle lacks becomes a **ghost node**, because an
incomplete export must not look complete. And if the rendering ever dropped a
relationship, the graph would show the loss rather than covering it with a query
against a store the bundle does not contain — which is the entire reason this
method reads its own artifact.

> The archive is a `bytea` column capped at **64 MB** with a refusal rather than
> a truncation. Object storage is the right home and is not built.


---

# Part C · Ontology — and why to do it before the plan

**Product → Ontology.** Adopting here writes into **this product's own layer**;
the lake stays untouched.

### C.1 · See how much your data evidences

Open **Clinical Vocabulary (Schema.org Health)** — 72 classes:

> **15 of 72 concepts are evidenced by your 12 discovered object(s).**
> 9 grounded in a table · 6 seen in a column · 57 no counterpart

Each row cites its evidence: *"'drug' appears in the table **drugs**"*,
*"'mrn' appears in **patients.mrn**"*. Name overlap against your schema, counted
here — **no model, and never a sampled value**, because reading values is the
`profile()` side of a security boundary a preview must not cross.

### C.2 · Adopt the evidenced set

**Evidenced only** is the default. Tick extras deliberately —
`MedicalCondition` and `MedicalContraindication` are unevidenced but your
protocol documents discuss both.

The button says **Adopt into this product**. Collisions default to **keep mine**.

> **Do this before drafting the plan.** The adopted terms become the naming
> prior — that is how `dosing_rules` becomes `Dose Schedule` rather than
> `Dosing Rules`. Adopt afterwards and you get the vocabulary without the
> alignment until you redraft.

---

# Part D · The other representations

Everything in Parts A–C is identical — same lake, same product, same sources,
same brief, same plan, same MEDIATE. **Only the rendering differs.** That is the
point of the pluggable layer, and it is what makes the comparison in Part E a
fair one.

To try another, set it on **Methods** and recompile.

### D.0 · `pg_edges` — the platform default

Concepts as rows, relationships as rows carrying one of twenty-four registered
types across seven families, with per-type direction and cardinality enforced at
write time.

What it gives you that the bundle does not:

- **Two independent clocks.** *"What did we say in March?"* (record time) and
  *"what was true in March?"* (valid time) are different queries.
  **Product → Govern → Time travel.**
- **Row-level security**, enforced by the database per row rather than per file.
- **Indexed reads.** `graph()` is two queries; the OKF graph fetches an archive,
  unzips it and parses every concept. At twelve concepts that is imperceptible;
  at forty thousand it is not.

### D.1 · `fuseki_rdf` — inference

Works with no Fuseki deployed, projecting into an in-process RDF store — real
SPARQL, **process-local**. For a real triple store:

```bash
cd Ontology-Innovation-Hub/ontocast-main/docker/fuseki
docker compose up -d
```

Then register it in **Catalogue → Connections** as kind `fuseki`, endpoint
`http://localhost:3030`, dataset `helix`. Configuration comes from the
Catalogue, never environment variables.

One **named graph per scope**; the graph name is built in exactly one function
so no query can omit it. Edges are written twice on purpose —
`rdfs:subClassOf` for inference, plus the Helix type so the round trip does not
lose which of the twenty-four families it was.

**Product → Interchange** gives Turtle, SPARQL, SHACL and OKF health.

> **The limitation to know.** With the in-process store, the comparison in
> Part E scores this method at **zero coverage**: the API server has a different
> store than any process that projected into it. That is correct behaviour, not
> a bug. Deploy Fuseki before evaluating this method.

---

# Part E · Choosing with numbers

**Product → Methods → Comparison.**

### E.1 · Write a labelled question set

| Question | Expected |
|---|---|
| what dose schedules do we hold | `…/dose_schedule`, `…/maximum_dose_schedule` |
| drug safety information | `…/drug`, `…/drug_class` |
| clinical guidelines for triage | `…/medical_guideline` |
| what vital signs are recorded | `…/vital_sign` |
| allergy substances | `…/substance` |

Unlabelled questions measure latency and coverage and are **excluded from every
accuracy figure** — never counted as misses.

### E.2 · Compile under each method, then run

The comparison scores **retrieval**, so each method answers from whatever it
last projected. A method that never compiled scores zero coverage — true, and
visibly different from answering badly.

### E.3 · What it produced here

```
method              MRR   P@10  cover  median ms
pg_edges          1.000  0.140   1.00      245.9
okf_files         0.600  0.244   0.80      268.5
fuseki_rdf        0.000  0.000   0.00      240.2   ← in-process store, D.1
```

`pg_edges` ranks the right concept first every time and is fastest. `okf_files`
has **better precision** — a higher proportion of its results are correct — but
ranks them lower. A real characteristic difference between indexed ranking and
bundle text search.

### E.4 · The default follows the evidence

`recommended_default` reads the latest run:

```json
{ "method": "pg_edges", "basis": "evaluation on mrr", "measured_at": "…" }
```

With nothing on record it says *"no evaluation has run — chosen on read
latency"* rather than claiming a winner.

**Three refusals built in:** an unlabelled set says accuracy was *not* measured
(three methods agreeing on a wrong answer is not evidence); a tie broken by
latency says so; unavailable methods are recorded as **skipped with their
reason**, because "three compared" when one could not run is a different claim.

---

# Part E.5 · Fixed after v2 was first written

Three defects sat between the Methods picker and a working run. All are fixed
and verified; they are listed because each one *looked* like something else.

| What you would have seen | What it actually was |
|---|---|
| Method saved, compile produced typed rows and no bundle | **The compile ignored the picker.** It ran the shared spine and stopped — the setting saved, displayed, and nothing acted on it |
| Plan promised "7 joins from declared keys", graph had none | **Connectors emit two foreign-key shapes** and EXTRACT read one. Every Postgres source produced zero joins. The plan and the Lineage tab both normalised, so only the compile was wrong — and disconnected concepts read as a modelling problem rather than a parsing bug |
| Graph looked right under `okf_files` | **It was the Postgres graph wearing the label.** The graph endpoint did not dispatch either. Caught because node ids came back as UUIDs, which the OKF reader never produces — it uses paths |

The lesson worth carrying: each was invisible because a *different* reader of
the same data was correct. Check which store answered, not just whether the
answer looks plausible.

---

# Part F · Still not built

| Gap | Consequence |
|---|---|
| **Neo4j + GraphRAG** | Registered placeholder; contract in `app/compile/method_neo4j.py` |
| **Object storage** | OKF archives capped at 64 MB in `bytea`; you will reach it at 10k documents |
| **Fuseki in-process persistence** | Not durable, not shared across processes — deploy Fuseki to evaluate method 3 |
| **Deleting a compiled lake or product** | `409 delete.retained_by_privilege` — the app role has no DELETE on concepts, by design. Retire/archive is the right fix and is not built |

---

## Shortest path

1. **Lakes → New lake** → `MedAssist Clinical`
2. **Products → New Context Product**, tick *own meaning layer*
3. **Overview → Choose sources** → all three
4. **Ontology** → adopt the evidenced 15 ← *before the plan, so naming aligns*
5. **Methods** → **`okf_files`** — set it *before* compiling; it is read at
   compile time
6. **Compose** → Open thread → Post brief → **read the right rail**
7. **Draft a plan** → check the entity names → answer the open question in **Conversation**
8. **Approve** → **Execute** → watch it stream → settle MEDIATE
9. **Graph** → `/` to search, double-click to walk
10. **Methods → Comparison** → five labelled questions → Run

Then switch to `pg_edges`, recompile, and run the comparison again — two
numbers instead of two opinions.
