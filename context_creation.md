# Creating a Context Product — three ways, end to end

You have four representations to choose from and three of them are live. This
walks each one from the sources you already have to a working, queryable context
graph, then shows how to decide between them with numbers rather than argument.

---

## What you already have

Verified against the running platform, not assumed:

| Catalogue | Item | State |
|---|---|---|
| Connections | `Med_DB1` — postgres, T4 | active · **5 objects** discovered |
| Connections | `Med-DB2` — postgres, T4 | active · **3 objects** discovered |
| Connections | `MedAssist KB` — files, T5 | active · **4 objects** discovered |
| Models | `gpt-5.4-mini` (openai) | active · slot `llm_model` |
| Models | `text-embedding-3-small` (openai) | active · slot `embedding_model` |
| Task slots | `autopilot.plan` · `autopilot.chat` · `graph.induct` · `atlas.summarise` · `retrieval.answer` | mapped |

Nothing below asks you to add a source or a model.

> **The Catalogue is supply; a product states demand.** Approving a connector for
> the workspace is *not* the same act as deciding a product reads it. Everything
> here starts by choosing from that shelf.

---

## The four methods, and what each is actually for

| Method | Key | What it is best at | State |
|---|---|---|---|
| **OKF v0.2 files** | `okf_files` | Portability and provenance. The bundle explains itself to any markdown reader and survives this platform | ✅ live |
| **PostgreSQL typed edges** | `pg_edges` | Scale, tenancy, two clocks. Twenty-four typed edge families with enforced constraints | ✅ live · **default** |
| **RDF triple store** | `fuseki_rdf` | Inference and interop. Transitive closure in one query; any SPARQL tool can read it | ✅ live |
| **Neo4j + GraphRAG** | `neo4j_graphrag` | Multi-hop path finding across a dense graph | ⬜ placeholder |

**What every method shares and cannot fork:** tenancy (row-level security),
the hash-chained ledger, and the **MEDIATE** checkpoint where identity questions
stop for a human. A method decides *how meaning is represented* — never who may
see it, what is recorded, or when a person is asked.

---

# Part A · The setup all three share

### A.1 · Create the Lake

**Sidebar → Lakes → New lake**

| Field | Value |
|---|---|
| Name | `MedAssist Clinical` |
| Description | `Clinical decision support across the EHR, the formulary and the governing protocols.` |

A lake is a **holder**. It carries a name, a domain and a set of products, and
nothing else. It has no environments — no Dev Lake, no Prod Lake.

Its Overview reads **SOURCES CHOSEN · 0 — of 3 your Catalogue offers**. That is
correct: nothing has been given to it yet.

### A.2 · Create the Product

**Products → New Context Product**

| Field | Value |
|---|---|
| Name | `Clinical Support Copilot` |
| Description | `Drug safety, triage, and the protocols governing both.` |
| ☑ | **Compile its own meaning layer** |

Tick the box. The product now owns a layer that **wins over the lake's shared
layer on the same path**, so a second product in this lake can disagree about
what a concept means without either duplicating the other.

### A.3 · Choose its sources

**Product → Overview → "Sources it compiles from" → Choose sources**

Tick all three. Save.

```
SOURCES CHOSEN · 3   —  of 3 your Catalogue offers
   [x] Med_DB1        5 objects
   [x] Med-DB2        3 objects
   [x] MedAssist KB   4 objects
```

Resolution is **product → lake → nothing**. If neither has chosen, a compile is
refused with `422 compile.sources.unchosen` rather than quietly running over
zero sources — a run that compiles nothing *succeeds*, which is the worst
available outcome because it looks like a pass.

### A.4 · Pick the representation

**Product → Methods**

Four cards. The active one carries an orange rule; unavailable ones are greyed
**with their reason** rather than hidden. Pick one — the next three parts assume
you picked that part's method.

> Changing the method **does not recompile**. Existing meaning is untouched
> until you run a compile. Rebuilding a graph as a side effect of a settings
> change is the kind of surprise that costs a steward a day.

---

# Part B · Method 1 — OKF v0.2 files

**Choose this when** the bundle itself matters: you want a git-able markdown
tree, you need to hand meaning to someone without handing them the platform, or
provenance has to be readable by a human with no tools.

### B.1 · Set the method

**Product → Methods → OKF v0.2 files → Use this method**

### B.2 · Compose

**Product → Compose → Open thread**, write a brief in your own words:

> *Clinical decision support. I care about drug safety — interactions,
> contraindications, restricted antimicrobials — and about triage against the
> protocol documents. Do not include anything that identifies a patient.*

Draft the plan, review the **Will not do** panel, approve, execute.

### B.3 · What lands

Four stages stream: EXTRACT → RECONCILE → **MEDIATE** (pauses for you) → UNIFY.
Settle the identity questions, then the bundle renders:

```
RENDER   15 concepts, 6 relationships → 18 files, 8.6 KB archive, generation 1
```

Eighteen files: fifteen concepts plus three `index.md`. Each concept is:

```markdown
---
type: Source Table
title: encounters
description: Table `encounters` in medassist_ehr, with 2 column(s).
resource: postgres://medassist_ehr/public/encounters
status: draft
domain: medassist_ehr
sensitivity: internal
---

Read from `public.encounters` in **medassist_ehr**.

## Columns

- `id` — uuid
- `patient_id` — uuid

## instance of

- [patients](patients.md)
```

**The relationship is the link.** `[patients](patients.md)` is the whole edge —
no table, no schema. That is why the bundle is portable.

### B.4 · Progressive disclosure — the large-corpus answer

`index.md` is generated **per directory**, never as one flat file:

```
index.md                       →  okf_version: "0.2"
medassist_ehr/index.md         →  * [tables](tables/index.md) - 2 concepts
                                  * [documents](documents/index.md) - 1 concepts
medassist_ehr/tables/index.md  →  * [encounters](encounters.md) - Table `encounters`…
```

At 10,000 concepts you open the root, follow one link down, and read only the
directory you need. This is §8 of the spec, not something invented here — and it
is the fix for the index-iteration latency problem.

### B.5 · Read it back

**Product → Graph.** The explorer parses the **bundle's own links** — it does not
touch the edge table. Search with `/`, click a node to light its neighbourhood,
double-click to walk from it.

If the rendering ever lost a relationship, the graph would show the loss rather
than covering it with a query against a store the bundle does not contain. A
link to something the bundle lacks becomes a **ghost node**, because an
incomplete export must not look complete.

### B.6 · Where the bundle lives

One archive per compile generation, with a manifest row beside it.
`source_digest` is compared on every read, so a bundle rendered before the
concepts moved is reported **stale** rather than served as current.

> **Known limit.** The archive is a `bytea` column, capped at **64 MB** with a
> refusal rather than a silent truncation. Object storage is the right home;
> the manifest already carries `object_ref_id` and the backend is not built. At
> 10,000 documents you will reach that cap.

---

# Part C · Method 2 — PostgreSQL typed edges

**Choose this when** you need scale, row-level tenancy, or time-travel. It is the
current default and the measured winner on ranking and latency.

### C.1 · Set the method

**Product → Methods → PostgreSQL typed edges → Use this method**

### C.2 · Compose

Identical to B.2 — same thread, same brief, same plan, same MEDIATE pause. The
pipeline is shared; only the rendering differs.

### C.3 · What lands

Concepts as rows in `helix_concepts`, relationships as rows in `helix_edges`
carrying one of **twenty-four registered types across seven families**, with
per-type direction and cardinality enforced at write time.

```
84 concepts stamped with your product's id · the lake's shared layer stays at zero
```

### C.4 · What this representation gives you that the others do not

- **Two independent clocks.** *"What did we say in March?"* (record time) and
  *"what was true in March?"* (valid time) are different queries.
  **Product → Govern → Time travel.**
- **Typed relationships.** `joins_via` and `same_as` are different assertions
  with different consequences. Flattened to "related", that distinction is gone.
- **Row-level security.** Enforced by the database, per row, not per dataset.

### C.5 · Read it back

**Product → Graph** — two indexed queries, which is why it is fastest.
**Product → Lineage** — the ER view, read from your sources' **declared foreign
keys** (`Med_DB1` has 4, `Med-DB2` has 3), never inferred.

---

# Part D · Method 3 — RDF triple store (Apache Jena Fuseki)

**Choose this when** you want inference — transitive closure, `owl:sameAs`
reasoning — or interop with anything else that speaks SPARQL.

### D.1 · Decide where the triples go

**Without a Fuseki deployed**, this method still works: it projects into an
in-process RDF store (`pyoxigraph`). Real SPARQL, real triples.

> **That store is process-local.** It does not survive a restart, and the API
> server has a different store than any background job. Every compile says so in
> its warnings. Good enough to explore the representation; **not** good enough to
> evaluate it — see D.5.

**With Fuseki** (free, Apache 2.0), stand it up and register it:

```bash
cd Ontology-Innovation-Hub/ontocast-main/docker/fuseki
docker compose up -d
```

Then **Catalogue → Connections → Connect a source**, type `fuseki`, endpoint
`http://localhost:3030`, dataset `helix`, with credentials if `shiro.ini` sets
them. Configuration comes from the **Catalogue**, never from environment
variables — an env var would put one customer's triple store in a process-wide
global.

### D.2 · Set the method and compose

**Product → Methods → RDF triple store → Use this method**, then Compose as
before.

### D.3 · What lands

One **named graph per scope**:

```
https://helix.pwc.com/rdf/lake/<lake-id>/product/<product-id>
```

A triple store has no row-level security, so isolation is structural: the graph
name is built in exactly one function and no read or write can omit it.

Concepts become triples with `rdfs:label`, `skos:definition` and Helix
properties. Edges are written **twice, deliberately**:

```turtle
<…/drug> <http://www.w3.org/2000/01/rdf-schema#subClassOf> <…/substance> .
<…/drug> <https://helix.pwc.com/rdf/edge/instance_of>      <…/substance> .
```

The standard predicate buys inference; the Helix type means the round trip does
not lose which of the twenty-four families it was. That double-write is what
avoids the fidelity loss an RDF export normally takes.

### D.4 · Query it

**Product → Interchange** — Turtle download, SPARQL, SHACL validation, OKF
health. Or point any SPARQL tool at your Fuseki. Transitive closure is one query:

```sparql
SELECT ?c WHERE {
  GRAPH <https://helix.pwc.com/rdf/lake/…/product/…> {
    ?c rdfs:subClassOf+ <https://helix.pwc.com/rdf/concept/…/medical_entity> .
  }
}
```

`rdfs:subClassOf+` is the whole argument for this representation. In the other
two, that is a recursive CTE or a link walk somebody has to write and cap.

### D.5 · The limitation to know before you evaluate

With the in-process store, **the comparison in Part E will score this method
at zero coverage** — the API server's store is empty because a different process
projected into it. That is correct behaviour, not a bug, and the warnings say
so. Deploy Fuseki before evaluating this method.

---

# Part E · Choosing between them, with numbers

**Product → Methods → Comparison**

### E.1 · Write a question set

Add questions a consumer would genuinely ask, each with the **concept paths a
good answer must surface**:

| Question | Expected |
|---|---|
| what dose schedules do we hold | `…/dose_schedule`, `…/maximum_dose_schedule` |
| drug safety information | `…/drug`, `…/drug_class` |
| clinical guidelines for triage | `…/medical_guideline` |
| what vital signs are recorded | `…/vital_sign` |
| allergy substances | `…/substance` |

A question with no expected paths still measures latency and coverage, and is
**excluded from every accuracy figure** — never counted as a miss.

### E.2 · Compile under each method

The comparison scores **retrieval**, so each method answers from whatever it
last projected. A method that has never compiled scores zero coverage — a true
statement about it, and visibly different from answering badly.

So: set method → compile → repeat for each. Then run the comparison.

### E.3 · Read the result

Measured on this MedAssist corpus, 5 labelled questions:

```
method              MRR   P@10  cover  median ms
pg_edges          1.000  0.140   1.00      245.9
okf_files         0.600  0.244   0.80      268.5
fuseki_rdf        0.000  0.000   0.00      240.2   ← in-process store, see D.5
```

- **MRR** — how high the first correct concept lands. `1.000` means always first.
- **P@10** — proportion of the top ten that were expected.
- **Coverage** — questions that returned anything at all.

**What this particular run says:** `pg_edges` ranks the right concept first every
time and is fastest. `okf_files` has *better precision* — a higher proportion of
its results are correct — but ranks them lower. That is a real characteristic
difference between indexed lexical ranking and bundle text search, and it is the
kind of thing that cannot be argued, only measured.

### E.4 · The default moves with the evidence

The platform default is **not a constant**. `recommended_default` reads the most
recent evaluation and reports the winner with its metric and date:

```json
{ "method": "pg_edges", "basis": "evaluation on mrr",
  "measured_at": "2026-08-10T12:01:14Z" }
```

With no run on record it says *"no evaluation has run — chosen on read latency"*
rather than claiming a winner.

**Three refusals built into the harness**, because the alternative flatters:

- An **unlabelled** set measures latency and coverage and says accuracy was *not*
  measured. Three methods agreeing on the wrong answer is not evidence.
- A **tie on accuracy** broken by latency says so, so it does not read as an
  accuracy verdict.
- **Unavailable methods are recorded as skipped with their reason.** "Three
  compared" when one could not run is a different claim from "four compared".

---

# Part F · What is not built

Stated plainly so you do not discover it mid-demo.

| Gap | Consequence |
|---|---|
| **Neo4j + GraphRAG** | Registered placeholder. Every entry point returns a typed refusal with remediation; the contract for implementing it is in `app/compile/method_neo4j.py` |
| **Object storage** | OKF archives live in a `bytea` column capped at 64 MB. At 10k documents you will hit it. `helix_object_store_refs` exists with no backend |
| **Fuseki in-process persistence** | Not durable and not shared across processes. Deploy Fuseki to evaluate method 3 |
| **Deleting a compiled lake or product** | Refused with `409 delete.retained_by_privilege` — the app role has no DELETE on concepts, by design. Retire/archive is the right fix and is not built |

---

## The shortest path, if you want one run

1. **Lakes → New lake** → `MedAssist Clinical`
2. **Products → New Context Product** → `Clinical Support Copilot`, tick *own meaning layer*
3. **Overview → Choose sources** → all three → Save
4. **Methods** → leave `pg_edges` (the measured default)
5. **Compose** → open thread → brief → draft plan → approve → execute → settle MEDIATE
6. **Graph** → `/` to search, double-click to walk
7. **Methods → Comparison** → add five labelled questions → Run

Then switch to `okf_files`, recompile, and run the comparison again. That is the
whole argument for the pluggable layer: you will have two numbers instead of two
opinions.
