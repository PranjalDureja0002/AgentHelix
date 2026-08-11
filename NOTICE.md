# Third-party notices

PwC AgentHelix incorporates material from the projects below. This file records
what was taken, under which licence, and where it lives in this repository, so
the obligation travels with the code rather than with anyone's memory of it.

Two of these licences impose obligations on **distribution of derived work**, and
one of those obligations is share-alike. Read the Schema.org entry before
shipping a customer-facing product built on those packs.

---

## OGIT — Open Graph for IT

| | |
|---|---|
| **Source** | https://github.com/arago/OGIT |
| **Copyright** | arago GmbH / Almato AI GmbH |
| **Licence** | MIT |
| **Obligation** | Retain copyright and licence notice. |

**What is used.** The class and verb definitions of seven enterprise namespaces,
mined into ontology packs by [`scripts/mine_ogit.py`](scripts/mine_ogit.py). No
OGIT source code is copied; the packs are derived data.

**Where.** Packs `ogit_*` in the ontology catalogue — Utilities & Energy, IT
Operations & Service Management, Financial Services, Manufacturing & Supply
Chain, Sales & Marketing, Risk Legal & Compliance, Data & Knowledge, HR &
Workforce, Project Delivery.

---

## FIBO — Financial Industry Business Ontology

| | |
|---|---|
| **Source** | https://spec.edmcouncil.org/fibo/ |
| **Copyright** | EDM Council Inc. and Object Management Group Inc. |
| **Licence** | MIT |
| **Obligation** | Retain copyright and licence notice. |

**What is used.** Six branches of the production release, imported through the
generic RDF importer: Securities, Derivatives, Debt Instruments, Credit &
Lending, Financial Service Providers, Business Entities.

**Note on completeness.** The Securities pack is **truncated** — it carries the
300 classes nearest the branch root out of 376, and the pack description says so.
It is not a complete rendering of FIBO Securities and must not be described as
one.

**Where.** Packs `fibo_*`.

---

## Schema.org

| | |
|---|---|
| **Source** | https://schema.org/ |
| **Licence** | **Creative Commons Attribution-ShareAlike 3.0** (CC BY-SA 3.0) |
| **Obligation** | **Attribution AND share-alike.** |

**Read this before shipping.** CC BY-SA is the only copyleft licence in this
list. Distributing an adaptation of Schema.org terms obliges you to license that
adaptation under CC BY-SA 3.0 or a compatible licence. That is a decision about a
customer deliverable, not a build-time detail, and it is why the Ontology Hub
shows each pack's licence on the pack screen rather than burying it here.

If a customer engagement cannot accept share-alike terms on derived vocabulary,
use the FIBO, OGIT or W3C packs, or author the concepts directly.

**What is used.** Five branches of the class hierarchy: MedicalEntity,
Organization, FinancialProduct, Product, Event.

**Where.** Packs `schemaorg_*`.

---

## W3C vocabularies — PROV-O, ORG, SKOS, DCAT

| | |
|---|---|
| **Source** | https://www.w3.org/ |
| **Licence** | W3C Software and Document Licence |
| **Obligation** | Retain notice; do not imply W3C endorsement. |

**What is used.** The published RDF/Turtle vocabularies, imported by namespace.

**Where.** Packs `w3c_prov`, `w3c_org`, `skos_vocab`, `dcat_catalogue`.

---

## FOAF

| | |
|---|---|
| **Source** | http://xmlns.com/foaf/spec/ |
| **Licence** | Creative Commons Attribution 1.0 (attribution only, no share-alike) |

**Where.** Pack `foaf_agents`.

---

## AWS Context Ontology Accelerator

| | |
|---|---|
| **Source** | https://github.com/aws-samples/context-ontology-accelerator |
| **Copyright** | Amazon.com, Inc. or its affiliates |
| **Licence** | Apache License 2.0 |
| **Obligation** | Retain notice, state changes. |

**What is used.** The three-tier validation model — blocking / scoring / review —
adapted into
[`helix/core/app/graph/pack_validation.py`](helix/core/app/graph/pack_validation.py).

**Changes made.** The tier model and severity vocabulary are the accelerator's.
Added here: a blocking check against Helix's own edge-type registry
(`allowed_source_types` / `allowed_target_types`), which has no counterpart
upstream; iterative rather than recursive cycle detection, so a deep graph cannot
exhaust the stack; and connectivity split into two findings — isolated concepts
report informationally, fragmentation scores — because a single "disconnected"
finding fired on every pack and therefore distinguished nothing.

---

## OntoCast

| | |
|---|---|
| **Source** | https://github.com/growgraph/ontocast |
| **Copyright** | growgraph |
| **Licence** | Apache License 2.0 |
| **Obligation** | Retain notice, state changes. |

**What is used.** The critic-loop *pattern* from `agent/criticise_ontology.py`
and the evaluation criteria from `prompt/criticise_ontology.py`, adapted into
[`helix/core/app/graph/critic.py`](helix/core/app/graph/critic.py): bounded
iteration with a visit cap, severity-graded fixes carrying source evidence, the
`success OR score > 90` gate, and a systemic summary kept apart from individual
fixes.

**No OntoCast code is copied, and OntoCast is not a dependency.** It is built on
LangChain and LangGraph, and installing it downgrades this project's `torch`,
which breaks the docling document-conversion path. The pattern was adopted; the
package was not.

**Changes made.** The deterministic checks run first and always, with no model
involved, and a model is consulted only for what a rule cannot decide — inverting
OntoCast's model-first flow. A model's score cannot exceed what the deterministic
findings support. The loop proposes and never writes.

---

## Open Knowledge Format (OKF)

| | |
|---|---|
| **Source** | https://github.com/GoogleCloudPlatform/knowledge-catalog |
| **Copyright** | Google LLC |
| **Licence** | Apache License 2.0 |

**What is used.** The OKF v0.2 specification itself — the frontmatter families,
the actor convention, trust tiers, the attested-computation contract, and the
three conformance rules — implemented in
[`helix/core/app/okf/`](helix/core/app/okf/). No Google code is copied; the
format is the contribution and this is an independent implementation of it.

**How it is verified.** Google's four reference bundles are used as a test
fixture: `tests/okf/test_conformance.py` asserts that our checker finds all four
conformant with zero warnings. A validator that fails the reference
implementation is wrong about the spec, and this is how we find out.

**The reference agent's authoring prompt**, adapted in
[`app/graph/authoring.py`](helix/core/app/graph/authoring.py). Three of its
rules are reproduced because they are right: `description` is *one sentence*
(it is used verbatim in generated `index.md` files, so a paragraph breaks the
index); the body leads with **grain** — *one row per X* — before the schema; and
a producer must never invent a field, partition or count absent from the
metadata.

**Where we deliberately differ.** The reference agent asks a model for the whole
document. We ask a model for the sentence only, and derive the grain, tags, time
axis and query patterns from the schema — free, deterministic and re-checkable,
and with nothing for a model to hallucinate a column into. Measured on a live
source: given a terse schema the model paraphrased the table name back
("A table representing individual claims with their details"), which is strictly
worse than the derived sentence that names the grain and the source. So model
output that restates the title or references fewer than two real columns is
discarded in favour of the derived one. Nothing here writes — every draft is an
assist event awaiting a steward's accept, edit or reject.

---

## okf-mcp-server

| | |
|---|---|
| **Source** | https://github.com/lorsabyan/okf-mcp-server |
| **Licence** | MIT |

**What is used.** The health-signal taxonomy from its `okf_health_report` tool,
adapted in [`app/okf/conformance.py`](helix/core/app/okf/conformance.py). Its
separation of *stale* (past a declared expiry), *aging* (untouched for a year)
and *undated* (no timestamp at all) is better than the single "out of date"
bucket we would otherwise have shipped — they are three different conversations
with three different owners. No code is copied; the implementation is ours.

---

## okf-schema

| | |
|---|---|
| **Source** | https://github.com/gsemet/okf-schema |
| **Licence** | MIT |

**What is used.** Two conventions, in
[`app/okf/schemas.py`](helix/core/app/okf/schemas.py) and
[`app/okf/conformance.py`](helix/core/app/okf/conformance.py): a `_schema/`
directory holding one JSON Schema per type, discovered by a concept's `type`
field; and treating a bundle as a graph so broken links, orphans and backlinks
can be derived.

**Where we deliberately differ.** okf-schema states plainly that it is
opinionated and knowingly stricter than OKF permits — it *requires* `type` to be
registered. Our generated schemas always set `additionalProperties: true` and
never enumerate types across files, because SPEC §4.1 requires producers to be
allowed extra keys and §11 forbids rejecting unknown types. A schema of ours
that closed either would make our own exports non-conformant.

---

## Simple Icons

| | |
|---|---|
| **Source** | https://github.com/simple-icons/simple-icons |
| **Licence** | **CC0 1.0 Universal** (the icon files) |
| **Obligation** | None for CC0. **Trademark obligations are separate and are not waived by CC0.** |

**What is used.** Around twenty brand marks, imported individually into
[`app/components/BrandMark.tsx`](helix/frontend/src/components/BrandMark.tsx) —
PostgreSQL, MongoDB, MySQL, Snowflake, Databricks, Redis, Kafka, Airflow,
Elasticsearch, Google Cloud, Anthropic, Mistral and others. The package declares
`sideEffects: false`, so named imports tree-shake and only the marks the product
draws reach the bundle rather than all 3,453.

**Why marks are missing, and why we do not draw them ourselves.** Simple Icons
has removed OpenAI, AWS (including S3 and DynamoDB), Microsoft and Azure,
Oracle, and Salesforce (including Tableau) at those companies' request. Those
providers render as a **lettermark on the brand's own colour** instead.
Redrawing a mark a brand-icon project was asked to take down would be a worse
decision than not having it, and it would be ours rather than theirs.

**The basis for using the marks we do use.** A brand's mark is shown only to
identify that brand's own product where the platform connects to it or names
it — nominative use. No mark implies endorsement, affiliation, or that the
provider has certified anything here. CC0 covers our right to copy the *file*;
it says nothing about the *trademark*, and Simple Icons' own disclaimer is
explicit that the two are separate questions.

**Our own objects never get a logo.** A Lake, a Product, an Ontology and an
Atlas render through `ObjectMark` — a stroke glyph in the PwC accent ramp.
Inventing a logo for a noun is how a product ends up with forty of them.

---

## Runtime dependencies

Python and JavaScript package licences are recorded in
`helix/core/pyproject.toml` and `helix/frontend/package.json` and resolved by the
respective package managers. This file covers material **incorporated into this
repository's own source and data**, which dependency manifests do not capture.
