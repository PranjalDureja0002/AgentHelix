# MedAssist — the live medical use case, step by step

**Build a clinical support chatbot on PwC AgentHelix, entirely from the screen.**

Four people, four jobs, one product. You start at **`http://127.0.0.1:3200`** and
never touch a terminal after the setup in Part 0.

| Persona | Their job here | Signs in and lands on |
|---|---|---|
| **Workspace Admin** | Approves the model, the sources and the robot. Never builds. | `/dashboard` |
| **Creator** | Builds everything — sources, ontology, Autopilot, product. | `/lakes` |
| **Reviewer** | Verifies — documents, ontology, ER, AI drafts. Cannot build, cannot approve their own work. | `/work` |
| **Consumer** | Uses the finished product, in Copilot and through MCP. | `/copilot` |

To switch persona: **top-right avatar → Sign out → pick the identity**. In dev
mode the sign-in screen lists all six. The navigation redraws each time — what a
persona cannot do is *absent from their sidebar*, not greyed out.

> **Read this first.** Every screen name, tab and button below is the real one.
> Where a step says *click "Adopt into this lake"*, that is the exact label.

**The nine lake tabs** you will move between:
`Overview · Compose · Graph · Lineage · Atlas · Products · Pulse · Playground · Settings`

**Budget:** the whole walk costs roughly **$0.10–$0.30** in model calls. You said
$1 is fine, so this version does not cut corners — it drafts descriptions,
answers real questions and runs the Playground.

---

# Part 0 · Setup (terminal, once)

Two services. After this, everything is the browser.

```powershell
cd C:\Users\durej\Downloads\Helix\contextlayer

# 1 · the platform API
.venv\Scripts\python.exe -m uvicorn app.main:app --port 8100 --app-dir helix\core

# 2 · the UI  →  http://127.0.0.1:3200
cd helix\frontend ; npm run dev
```

Then create the source systems the hospital already has. **Helix connects to
sources; it does not create them** — so this part is genuinely outside the
product.

```powershell
.venv\Scripts\python.exe scripts\medassist_seed_sources.py --drop
.venv\Scripts\python.exe scripts\medassist_seed_documents.py
```

That gives you **two Postgres databases** on your Neon server:

| `medassist_ehr` | rows | | `medassist_formulary` | rows |
|---|---|---|---|---|
| `patients` | 18 | | `drugs` | 24 |
| `encounters` | 27 | | `interactions` | 16 |
| `vitals` | 27 | | `dosing_rules` | 22 |
| `allergies` | 12 | | | |
| `prescriptions` | 36 | | | |

…and **four documents** in `fixtures\medassist\`:

| File | Format | The rule inside it |
|---|---|---|
| `Sepsis_Recognition_and_Management_Protocol_v4.pdf` | PDF | lactate > 2.0 mmol/L → escalate within 30 min |
| `Emergency_Triage_Guidelines_2026.docx` | DOCX | red / amber / green, and who may downgrade |
| `Restricted_Antimicrobial_Formulary_2026.xlsx` | XLSX | which antibiotics need sign-off first |
| `Clinical_Data_Privacy_and_Consent_Notice.pdf` | PDF | minimum-necessary disclosure |

### Why the fixture is shaped this way

**Two databases, not two schemas.** A hospital buys its clinical record system
and its pharmacy formulary from different vendors. Two schemas in one database
would let a connector join across them — and the identity question this whole
walk exists to pose is the one that *cannot* be answered by a join.

**The link is not a name match.** The EHR calls it `prescriptions.drug_code`.
The formulary calls it `drugs.agent_code`. Same values, different names, no
foreign key possible. A tool that matches columns by spelling finds nothing
here. Helix measures the actual value overlap in SQL and finds it — **86%**, not
a suspicious 100%, because two prescriptions name agents the formulary
discontinued.

---

# Part 1 · Workspace Admin — open the doors

**Sign in as Workspace Admin.** You land on `/dashboard`.

The Workspace Admin does four things and then gets out of the way. Nothing they
do here builds anything — they decide *what the Creator is allowed to use*.

## 1.1 · Register the reasoning model

**Sidebar → Catalogue → Models**

Scroll to the **"Register a model"** panel at the bottom and fill four fields:

| Field | What to enter |
|---|---|
| **Provider** | `OpenAI` |
| **Display name** | `Primary reasoning model` |
| **Model** | the exact model id your key can call — e.g. `gpt-4o-mini`, or `gpt-5.4-mini` if that is what you are entitled to |
| **Base URL** | leave blank (it defaults to `https://api.openai.com/v1`) |
| **API key** | paste your key |

Click **Register**.

> **You will see OpenAI's tile as a lettermark — `AI` on OpenAI purple — rather
> than their logo.** That is deliberate, not a gap. The icon set we draw from
> has removed OpenAI, AWS, Microsoft/Azure, Oracle and Salesforce at those
> companies' request, and redrawing a mark somebody was asked to take down
> would make it our trademark problem instead of theirs. PostgreSQL, MongoDB,
> Anthropic, Snowflake and thirty-odd others render as their real marks.

> The button's own note says it plainly: *"Registering does not imply it works —
> test it next."* Use the **Test** action on the row. If you typed a model name
> the provider does not serve, this is where you find out — not three screens
> later inside a compile.

The key goes **straight to the vault**. It is never stored on the model row and
no endpoint returns it. To change it you re-enter it; you cannot read it back.

Register a second one the same way for embeddings:

| | |
|---|---|
| **Display name** | `Embedding model` |
| **Model** | `text-embedding-3-small` |

## 1.2 · Point the task slots at it

Still on **Catalogue → Models**, scroll to **"Task slots"**.

> *"Jobs bind to a slot; a slot resolves to a model. Swapping a model is a
> catalogue change, never a code change."*

Bind these four. Each row has a model dropdown:

| Slot | Bind to | What breaks without it |
|---|---|---|
| `autopilot.plan` | Primary reasoning model | The Autopilot cannot understand a brief written in ordinary English, or draft a plan beyond the raw schema |
| `graph.induct` | Primary reasoning model | Documents contribute passages but propose no concepts |
| `retrieval.answer` | Primary reasoning model | Answers come back as a context package with no prose |
| `index.embed` | Embedding model | Retrieval falls back to keyword matching only |

> **`eval.judge` will refuse you.** That is deliberate. Anyone who can request a
> promotion may not choose the model that judges it — otherwise the person
> shipping a change picks its examiner. The row says so on hover.

**An unbound slot is a visible degradation, not a hidden one.** Leave one
unbound and the feature still runs and tells you what it lost.

## 1.3 · Approve what the Creator registers

You will come back here twice more. Both are maker-checker gates — the Creator
requests, you approve, and the platform *structurally refuses* to let one person
do both:

- **Catalogue → Connections** — approve the three sources the Creator binds.
- **Catalogue → Consumers** — approve the chatbot agent and its grant (Part 7).

## 1.4 · Check who can do what

**Sidebar → Administration**

Confirm the four role bindings exist: Creator, Reviewer, Consumer, and yourself.
Every action anyone takes is stamped with the binding that allowed it.

---

# Part 2 · Creator — connect the sources

**Sign out. Sign in as Creator.** You land on `/lakes`.

## 2.1 · Bind the EHR

**Sidebar → Catalogue → Connections → Connect a source**

The wizard is **method-first**: pick the source type, then the auth *method*, and
only that method's fields appear. You never see a form full of boxes that do not
apply to you.

The source-type grid shows **each provider's own mark** — the PostgreSQL
elephant, the MongoDB leaf, the MySQL dolphin — on a tint of that brand's
colour. At a glance across a grid of connectors the colour is what your eye
sorts by long before it reads a word, which is precisely why a wall of identical
grey database glyphs is unusable.

| Step | Choose |
|---|---|
| Source type | **PostgreSQL** |
| Auth method | **Username and password** |
| Name | `MedAssist EHR` |
| Host | your Neon host, e.g. `ep-….aws.neon.tech` |
| Port | `5432` |
| Database | `medassist_ehr` |
| Username / Password | your Neon credentials |
| SSL mode | `require` |

Finish the wizard, then on the connection row click **Test**.

> **Read what the test says, do not just look for green.** Ours reports
> *"connected as neondb_owner, which is a superuser or bypasses RLS. Read-only
> cannot be guaranteed for such a role."* That is the platform being honest.
> In production you would run the **generated grant script** the panel offers —
> it includes the `FUTURE`/`DEFAULT` clause, which is the one teams forget, and
> it is why a grant works on day one and silently misses every table created
> afterwards.

Now click **Discover**. You should see **5 objects**.

> **Discover reads structure. It never reads rows.** Names, types and keys are
> control plane. Row counts and sample values are a *separate* action called
> Profile, at a separate permission level — because *a table named
> `layoff_candidates_2026` is a disclosure with zero rows attached.*
>
> **Zero objects is reported as a warning, never as "connected successfully".**
> An empty discovery almost always means missing metadata grants.

## 2.2 · Bind the formulary

Same wizard, database `medassist_formulary`, name `MedAssist Formulary`.
Test, then Discover → **3 objects**.

## 2.3 · Bind the document library

**Connect a source** again:

| Step | Choose |
|---|---|
| Source type | **Files** |
| Name | `MedAssist Clinical Library` |
| Root path | `C:\Users\durej\Downloads\Helix\contextlayer\fixtures\medassist` |

Test → *"4 readable file(s) found"*. Discover → **4 objects** (2 PDF, 1 DOCX,
1 XLSX).

> **Never point a Files connection at a folder containing credentials.** Anything
> under that root is discovered, chunked, embedded and becomes answerable through
> the Gateway. We learned this the hard way: an earlier version of this walk
> wrote its access token beside the fixtures, and the token became a citable
> passage in the graph.

## 2.4 · Open a source and read what it holds

Click any source name on the Connections board. You land on that connection's
own page — four tabs:

| Tab | Answers |
|---|---|
| **Objects** | What discovery found. Click a table to expand its real column list with types. A document shows `—` under *Fields*, because a PDF has no columns and printing a number invites you to hunt for a schema that is not there |
| **Relationships** | The source's **declared foreign keys** — Med_DB1 shows 4, Med-DB2 shows 3. Read from its own DDL, never inferred. Where a source declares none, the empty state says that is not the same as having no relationships |
| **Tests** | **Every** attempt, not just the latest — a source that fails intermittently reads as healthy on a board that keeps one row. A failure keeps its **grant script** attached, so the fix stays one copy away weeks later |
| **Configuration** | Declared capabilities and connection settings. Host, port, database and username render; anything secret-shaped is dropped on the way out |

Read the **WHY** column on Objects while you are here. It names the *rule*, not
its regex:

> `declared as text — Free-text column by declared type.`
> `the column is named 'date_of_birth' — a date of birth.`

One rule firing on three fields is listed once with its three columns, rather
than three near-identical sentences.

## 2.5 · Ask the Workspace Admin to approve

Connections land **pending approval**. Switch to Workspace Admin, go to
**Catalogue → Connections**, approve all three, and switch back to Creator.

---

# Part 3 · Creator — the Lake as a holder, the Product as the unit of work

**A Lake groups. A Product does.** The lake carries a name, a domain and a set
of products. Everything that decides what gets built — which sources are read,
which vocabulary is adopted, which rules govern it, how it is watched, governed,
exported, versioned and published — belongs to the **product**, and every one of
those surfaces exists at product scope writing the product's own layer.

Two products in one lake may read entirely different databases, compile
differently, and ship on different schedules. Nothing in this part requires the
lake to have chosen anything at all.

## 3.1 · Create the Lake

**Sidebar → Lakes → New lake**  (the dialog is titled *New Context Lake*)

| Field | Value |
|---|---|
| Name | `MedAssist Clinical` |
| Description | `Clinical decision support across the EHR, the formulary and the governing protocols.` |
| Domain tags | `healthcare`, `clinical` |

> A Lake has **no environments**. There is no Dev Lake and no Prod Lake. It is
> continuously curated and always current. The *products* inside it are what
> version and promote.

### The Lake is a holder. The Product is the unit of work.

Read the tile: **SOURCES CHOSEN · 0 — of 3 your Catalogue offers.** A brand-new
lake claims nothing, because nothing has been given to it.

> **This is the foundational-layer contract.** The Catalogue is *supply*: a
> Workspace Admin approves connectors, models, tools and MCP servers there,
> once, for the whole department. A lake or a product is *demand*: a Creator
> picks from that shelf. Approving a connector for a workspace is **not** the
> same act as deciding something reads it — otherwise an admin could not widen
> the catalogue without silently widening every lake in it.

**You can choose here, and for this walk you will not.** A lake selection is a
convenience for the case where every product in it reads the same things. The
model is product-first:

| | Owns | Example |
|---|---|---|
| **Lake** | a name, a domain, a set of products | `MedAssist Clinical` |
| **Product** | its sources, meaning, rules, graph, atlas, pulse, releases | `Clinical Support Copilot` |

Two products in one lake may read entirely different databases, compile
differently, carry different business rules, and ship on different schedules.
The lake does not constrain them; it groups them.

### The ladder, once

```
   the product's own choice        ← wins if it has made one
        ↓ otherwise
   its lake's choice               ← a convenience, not a requirement
        ↓ otherwise
   NOTHING — and the compile is refused, not silently widened
```

Nothing quietly compiles everything. A compile against a scope that has chosen
nothing is **refused**:

```
422  compile.sources.unchosen
     This scope has not chosen any sources, so there is nothing to compile.
     → Pick from the sources your Catalogue offers.
```

A run over zero sources would otherwise *succeed* and produce an empty graph,
which is the worst available outcome because it looks like a pass.

### Deleting a lake

**Settings → Delete this lake.** Refused while anything is inside it, and the
refusal itemises what would go — *"1 context product, 3 other records"* — rather
than saying "1,412 rows". `force` is the deliberate override.

Its **connections are never touched**: they belong to the workspace, and this
lake reading them was a choice rather than ownership.

One refusal is worth recognising:

```
409  delete.retained_by_privilege
     2 row(s) in helix_concepts belong to this object and the application
     role has no DELETE on it.
```

That is not a bug. Concepts are retained **by GRANT rather than by
convention** — the application role cannot delete them at all, so retention
survives a careless statement in a way a code comment would not. A lake that
has been compiled is kept, not erased.

## 3.2 · Create the Product — and turn on its own meaning layer

Open the lake → **Products** tab → **New Context Product**.

| Field | Value |
|---|---|
| Name | `Clinical Support Copilot` |
| Description | `The questions this product exists to answer: drug safety, triage, and the protocols governing both.` |

Then the checkbox that matters:

> ☑ **Compile its own meaning layer**
>
> *"Leave this off to inherit the lake's shared meaning — the usual choice.
> Turn it on when this product needs meaning of its own."*

**Tick it.** Click **Create product**.

### What that checkbox actually does

Two layers, resolved as an overlay:

```
        ┌─────────────────────────────────────────┐
        │  PRODUCT LAYER  ·  Clinical Support     │   ← wins on the same path
        │  "restricted agent" = needs sign-off    │
        ├─────────────────────────────────────────┤
        │  LAKE SHARED LAYER                      │   ← inherited by every product
        │  Patient · Encounter · Drug             │
        └─────────────────────────────────────────┘
```

A second product in the same lake — say a *Pharmacy Stock Assistant* — inherits
the shared layer but **cannot see** this product's layer. Where both need the
same concept differently, each overrides just that one concept instead of
duplicating the whole lake.

### Everything this product owns

Open it. The tab bar is the answer to *"what is a product?"*:

```
Overview · Compose · Ontology · Rules · Atlas · Graph · Lineage
         · Pulse · Govern · Interchange · Release · Playground · Settings
```

| Tab | What is product-scoped about it |
|---|---|
| **Overview** | which sources it compiles from, and its owned/inherited/overriding split |
| **Compose** | the Autopilot writes *this product's* layer |
| **Ontology** | packs adopt into its own layer; the lake stays untouched |
| **Rules** | its own decision rules, overriding the lake's on the same key |
| **Atlas · Graph · Lineage** | its resolved meaning, not the lake's |
| **Pulse** | freshness for the sources *it* reads, gated against *its* meaning |
| **Govern** | certification, scorecards, bulk ops and time-travel over its layer |
| **Interchange** | Turtle/SPARQL/SHACL over what it resolves |
| **Release** | its versions, its promotions, its rollback |
| **Playground** | ask as a consumer of this product |
| **Settings** | its identity — and **Delete this product** |

> **The lake has the same tabs, one scope up.** Same components, same code —
> each reads `productId` from the route and reports on whichever layer you are
> standing in. There is no second implementation to drift.

## 3.3 · Choose which sources this product compiles from

On **Overview**, the panel **"Sources it compiles from"**. Because the lake
chose nothing in §3.1, this product starts empty and says so:

> **No sources chosen yet.** Neither this product nor its lake has picked any.
> Your Catalogue offers 3 — nothing is read until one of them chooses.
> **[ Choose sources ]**

The sub-heading always tells you which rung you are on:

| Sub-heading | Means |
|---|---|
| *"No sources chosen yet. Pick from the N approved in your Catalogue…"* | nothing chosen anywhere — the compile will refuse |
| *"Inherited from the lake's selection."* | the lake chose; this product has not |
| *"This product compiles from the sources it has chosen."* | this product chose |

**Verified end to end** — one lake holding two products that read different
databases, with the lake itself choosing nothing:

| | sources chosen | Pulse watches |
|---|---|---|
| `MedAssist` | 2 of 3 — `Med_DB1`, `MedAssist KB` | 2 sources |
| `Pharmacy Assistant` | 1 of 3 — `Med-DB2` | 1 source |
| the lake | **0 — it only holds** | — |

### Make the choice

Click **Choose sources**. Every row becomes a checkbox. For this walk, leave all
three ticked — the clinical copilot genuinely needs the EHR, the formulary and
the protocol library.

To see what the control does, untick **Med-DB2** and **Save selection**:

| Before | After |
|---|---|
| `explicit=false · bound 3/3` | `explicit=true · bound 2/3` |
| all three plain | Med-DB2 dimmed, marked **excluded** |

> **An excluded source stays on the list, greyed.** Hiding it would make the
> exclusion invisible on the one screen that owns the decision, and you could
> not tell *"I excluded it"* from *"it was never there"*.

Now **re-tick it and save**, so the rest of this walk reads all three.

### Two behaviours worth knowing

**Selecting nothing resets to "no opinion".** An empty selection means *read
everything* rather than *read nothing* — because a product that compiled from
nothing would succeed and produce an empty product, which looks like a pass.

**Dropping a source does not delete anything.** The binding is superseded, not
removed. Concepts already authored from that source keep their grounding — and
*"which system said this?"* gets asked precisely when somebody is disputing a
number.

The selection is what **§4.5's plan** and **§4.7's compile** actually read.
Before this existed, both fell through to *every active connection in the
organisation*, and the product overview listed those same unfiltered sources
back, which made the behaviour look intentional.

## 3.4 · Adopt a vocabulary — into *this product's* layer

**Product → Ontology** tab. Not the lake's.

> This is the distinction the product used to get wrong. Adopting from the
> lake's Ontology tab writes the **shared** layer that every product inherits —
> the opposite of what "compile its own meaning layer" means. The product now
> has its own door, and it writes the product layer.

A banner states what the fit is measured against:

> *"Packs are scored against the 3 sources this product compiles from."*

You are looking at **26 published vocabulary packs** — FIBO, OGIT, Schema.org,
W3C, FOAF and more. Two matter here:

| Pack | What it brings |
|---|---|
| `schemaorg_medical` | Clinical vocabulary — `MedicalCondition`, `Drug`, `DoseSchedule`, `MedicalContraindication` |
| `healthcare_patient360` | Patient-360 entity shapes |

### Step 1 — See how much of the pack your data actually evidences

Click **Clinical Vocabulary (Schema.org Health)**.

The pack carries 72 classes. The panel **"How much of this pack your data
evidences"** tells you how many of them your hospital actually has:

> **15 of 72 concepts are evidenced by your 12 discovered object(s). 57 have no
> counterpart in the connected sources.**

| Tier | Count | Means |
|---|---|---|
| **grounded in a table** | 9 | A word from the concept matches a discovered **table** name |
| **seen in a column** | 6 | The match is on a **column** — real evidence, but it is an attribute here, not an entity |
| **no counterpart** | 57 | Nothing in your sources uses this vocabulary |

Patient 360 scores **4 of 14** the same way.

> **This is the answer to "why would I adopt 72 concepts when I need twelve?"**
> A pack is a vocabulary the world agrees on. It is not a description of your
> business. Adopting all 72 puts fifty-seven concepts in the graph that nothing
> grounds, nobody owns, and every retrieval has to rank past.

### Step 2 — Read the evidence, concept by concept

**"What this will create"** now carries a checkbox and an evidence column
instead of a path:

| Concept | Evidence in your sources |
|---|---|
| Drug | ● `'drug'` appears in the table **drugs** and 2 other places |
| Vital Sign | ● `'vital'` appears in the table **vitals** and 1 other place |
| Medical Guideline | ● `'guideline'` appears in the table **Emergency_Triage_Guidelines_2026.docx** |
| Substance | ● `'substance'` appears in **allergies.substance** |
| Dose Schedule | ● `'dose'` appears in **prescriptions.dose_mg** |
| Anatomical Structure | ○ Nothing in the connected sources uses this vocabulary |

Green dot = grounded, orange = related, grey = unevidenced.

**Every claim names the table or column it came from, so you can disagree
precisely.** No model was asked. The scoring counts name overlap — the same
discipline that makes reconciliation count value overlap in SQL rather than ask
a model to estimate it. And it reads **names only, never sampled values**:
reading values is the `profile()` side of the discover/profile boundary and
needs the same elevation as reading a concept.

### Step 3 — Tune the selection

Two buttons in the panel header:

| Button | Does |
|---|---|
| **Evidenced only** | Selects the 15 your data supports — the default |
| **Everything** | Selects all 72, the old behaviour, still available |

Then tick individually. **Unevidenced concepts are offered, not hidden** —
modelling ahead of the data is a legitimate thing to do, and the graph should
let you.

For this walk: leave the default at **Evidenced only**, then additionally tick
**`MedicalCondition`** and **`MedicalContraindication`**. Neither is evidenced
today — the EHR has no conditions table — but the protocol documents talk about
both, and you know they are coming.

### Step 4 — Handle collisions

Any pack path you already hold appears under **"Already in this lake"** with a
toggle:

| Toggle | Meaning |
|---|---|
| **Keep mine** | Your existing concept survives. The pack's version is skipped. |
| **Use the pack's** | The pack overwrites yours. |

Default is **Keep mine** — your own meaning is never silently replaced by a
downloaded vocabulary.

Also read **"Relationships that will not land"** — edges whose other end you do
not have. Reported rather than dropped quietly: an edge you are not told about
is one you believed you were adopting.

**Nothing has been written yet.**

### Step 5 — Adopt

The footer states exactly what is about to happen:

> *"Adopting writes 17 concepts into **this product's own meaning layer** as
> **uncertified** drafts. Nothing is published, and every one is editable
> afterwards."*

Click **Adopt**. Seventeen concepts land — 15 evidenced plus the 2 you added
deliberately — stamped with this product's id. **The lake's shared layer stays
at zero.**

Check it: go to **Lake → Ontology**. The lake still shows nothing adopted. A
second product in this lake — say a *Pharmacy Stock Assistant* — sees none of
what you just wrote.

### Step 6 — Fine-tune the adopted concepts

Everything is now an ordinary, editable, uncertified draft. Go to **Product →
Atlas** and shape it to this hospital:

- **Rename** `Drug` → `Medication` if that is your house term.
- **Add a `not:` anti-definition.** On `MedicalContraindication`, add:
  *term* `contraindication`, *why* `people confuse it with a precaution`,
  *instead* `a precaution warns; a contraindication forbids`.
  **This is retrieved with the concept and never ranked out** — it is exactly
  the correction a model needs and that similarity search throws away.
- **Delete what you do not need.** Adopting is a starting point, not a contract.
- **Set sensitivity** on anything patient-related to `confidential`.

> Every edit resets certification to uncertified. Changing meaning always costs
> you the badge — that is what makes the badge mean anything.

### What the pack is *for*, after this

The adopted concepts are the visible half. The more valuable half is that a
fitted pack is a far better **prior for authoring** than an unfitted one: when
§4.7 drafts a description for your `drugs` table, the vocabulary it reaches for
is the one your own schema evidenced, not 72 classes of which 57 are noise.

## 3.5 · Author a rule that belongs to this product alone

**Product → Rules** tab.

Rules used to be lake-only, which made "compile its own meaning layer" a half
promise: you chose product-scoped meaning and were then sent back to the lake to
author a rule that applied to *every* product in it.

The header states the overlay:

> **0** owned by this product · **N** inherited from the lake.
> *Editing an inherited rule here creates this product's own version of it.*

### Create one

**New rule**:

| Field | Value |
|---|---|
| Key | `restricted_antimicrobial_signoff` |
| Title | `Restricted antimicrobial requires ID sign-off` |
| Concept | `MedicalContraindication` (or your renamed equivalent) |
| Trigger | drug is on the restricted formulary |
| Tier 1 | `restricted = true` → **require infectious-diseases sign-off** |
| Tier 2 | otherwise → **no additional approval** |
| Effective from | today |
| State | `draft` |

Save. The row appears marked **scope · product**.

> **Draft by default.** A rule that goes live on save is a rule nobody read.

### Why this is a real overlay, not a filter

A product can now hold a rule at **the same key** as its lake's and win for
itself alone. That needed a database change, not just a screen: the uniqueness
rule was `(org_id, lake_id, key)` with no `product_id` in it, so an override —
the one operation an overlay exists for — was physically impossible. It is now
`(org_id, lake_id, product_id, key) NULLS NOT DISTINCT`.

The `NULLS NOT DISTINCT` matters and is easy to get wrong: without it, two
*shared* rules (both `product_id NULL`) would stop colliding, and you would have
traded a constraint that worked for one that silently permits duplicate shared
meaning.

Verify it yourself if you like — the lake's Rules tab does **not** show your new
rule. A lake-level caller sees the shared layer only, because showing one
product's override to a lake steward would read as though the lake had adopted
it.

---

## 3.6 · The rest of the product's own surfaces

These are the tabs a product owner lives in after the first compile. Each is
listed here so you know they exist at **product** scope, not only on the lake.

### Pulse — freshness for the sources *this* product reads

**Product → Pulse.** It shows the capture tier of each source this product
compiles from, whether deletions are detectable on that tier, and what the
derivation loop has **gated** against this product's meaning.

> **A lens, not a second capture.** A change event is one physical fact about a
> source. Three products reading that source do not each get a copy of it — what
> differs is which sources are in view and whose meaning a gated item belongs to.

The rule stays: **data flows, meaning waits for a human.** A new row derives
silently; a new column stops and asks.

### Govern — the four HITL surfaces, over this product's layer

**Product → Govern.** Certification, scorecards, bulk operations, time-travel.

Each of these used to report the **lake's** numbers regardless of where you were
standing, because the queries pinned `product_id IS NULL`. They now resolve the
layer you asked for — so *"coverage is 62%"* on a product screen is a fact about
the meaning that product owns.

> **Bulk apply reproduces exactly what preview displayed.** The layer is stamped
> into the stored preview and read back on apply, rather than re-derived from
> wherever you happen to be when you click. Apply sweeping a different layer than
> preview showed is the one failure this surface must not have.

### Interchange — export what this product *resolves*

**Product → Interchange.** Turtle download, SPARQL, SHACL validation, OKF health.

A product export carries its own concepts **over** the lake's, deduplicated by
path so an override appears once rather than fighting the concept it overrides.
A **lake** export carries the shared layer only.

> **That filter is a disclosure control.** The export had no layer predicate at
> all, so a lake-level Turtle file emitted every product's private overlay — a
> product's private redefinition of a term leaving the building inside a
> download somebody took for the shared vocabulary. An RDF file is exactly the
> artefact that gets mailed around.

Export fidelity is stated on the response itself, not only in a sibling
endpoint: concepts survive, the seven typed edge families **flatten to
"related"**. OKF is a faithful snapshot of *meaning* and a lossy export of
*reasoning* — the edge table remains the system of record.

### Settings — and deleting the product

**Product → Settings → Delete this product.** Its own meaning layer and its
frozen versions go. **The lake's shared layer stays** — the concepts this
product inherited were never its to destroy, and every other product in the lake
keeps reading them.

Refused while it holds versions or grants, and the refusal names them.

---

# Part 4 · Creator — the Autopilot

This is the heart of it. **Go to the product, not the lake:**

**Lakes → MedAssist Clinical → Products → Clinical Support Copilot → Compose**

The URL will read `/products/<id>/compose`.

> **This matters.** The same Compose screen sits on both the lake and the
> product. On the lake it writes the shared layer. On the product it writes that
> product's own layer. The header tells you which you are in.

## 4.1 · Open the thread

Click **Open thread**.

It is **idempotent** — clicking again returns the same thread, not a second one.
The chat never vanishes; after the lake exists, this same thread continues.

## 4.2 · Write the brief — in your own words

There is no form. There is a text box. Write the way you would brief a
colleague. Paste this:

```
I want a copilot our emergency doctors can ask drug-safety questions to. It has
to know which drugs interact, how bad each interaction is, and what to do about
it. It also needs the patient's allergies, because a severe reaction is an
absolute contraindication and that is the mistake I am most worried about.

Use our EHR and the pharmacy formulary. The formulary is the authority on
anything about a drug — its class, its maximum dose, whether it is restricted.
The EHR is the authority on the patient. Where they disagree about a drug, the
formulary wins.

When we say 'restricted agent' we mean an antibiotic that needs sign-off before
the first dose, not one that is merely expensive. And when we say 'severe
allergy' we mean anaphylaxis or Stevens-Johnson, not a rash.

Do not include anything that identifies a patient. No names, no MRNs, no dates
of birth. The copilot answers clinical questions, it does not look people up.
Leave the billing system out of this entirely.

Everything about a patient is confidential.
```

Click **Post brief**.

### Read the right-hand rail — this is what the machine heard

The rail shows four structures pulled out of your prose. **Check it.** A
mis-extraction here is visible now, rather than discovered after a compile has
acted on it.

| | What it should show |
|---|---|
| **Definitions** | *restricted agent* → an antibiotic needing sign-off · *severe allergy* → anaphylaxis or Stevens-Johnson |
| **Exclusions** | anything identifying a patient · the billing system · names, MRNs, dates of birth |
| **Sensitivity** | anything about a patient → `confidential` |
| **Your prose** | kept **word for word** |

Deterministic patterns run first, then the model fills gaps. A pattern hit is
reproducible and explainable; the model only *adds*, and never overrides one.
Your prose is kept verbatim so a mis-extraction is always recoverable by reading
what you actually said.

**Eight memory objects** are seeded — each definition becomes a `definition`,
each exclusion and sensitivity directive a `constraint`. The brief is the first
writer into memory, not a second store.

## 4.3 · Upload files into the chat

In the Brief box, under the text area, there is a dashed panel: **"Attach files
to this brief"** → **Choose files**. Pick as many as you like; they upload
immediately and appear as chips.

Good things to upload here rather than through a Files connection:

| Upload this | Why here and not as a connection |
|---|---|
| A one-page **scope note** or email from the clinical director | It is context for *this build*, not a governed source |
| A **spreadsheet of local synonyms** — house terms and abbreviations | Turns straight into `definition` memory |
| A **marked-up copy of the sepsis protocol** with your annotations | Your reading of it, not the document of record |

The rule of thumb, and the panel says it too: a **Files connection** is for
documents the hospital governs and re-reads on a schedule. An **attachment on
the brief** is for material that shapes *this build*. Both go through the same
ingest pipeline — one pipeline, two doors.

A file whose type is not accepted is **reported, not silently dropped** — a file
quietly discarded is one you believe the Autopilot has read. Upload then, and
post the brief when you are ready: attachments survive a refresh because they
land server-side at the moment you choose them, not when you post.

## 4.4 · Follow-up conversation — refine before you plan

Keep talking in the same thread. The Autopilot answers against what it has
actually discovered, not from a script. Try these, one at a time:

> **"What did you find in the formulary?"**
> It reports measured findings — object counts, identifier match rates, join
> coverage. Every number comes from a real query and you can re-run it.

> **"Which tables have anything that identifies a patient?"**
> It names them. This is how you check your exclusion landed.

> **"Add a synonym: when our doctors say 'abx' they mean antibiotic."**
> A new `definition` appears in memory.

> **"Actually, also treat anything with a lactate value as clinically sensitive."**
> A new `constraint`. **Supersession is a write plus a pointer**, never an
> overwrite — so *"the rule we agreed yesterday"* resolves against decision
> objects, not a scraped transcript.

> **"What will you NOT do?"**
> It reads back your exclusions before you commit to anything.

## 4.5 · Draft the Composition Plan

Click **Draft a plan**.

You get an artefact, not a chat scroll — about **28 typed items**.

> **The plan is drafted from the sources you chose in §3.3**, not from every
> connection in the organisation. Precedence is: what the caller passed →
> what this product selected → everything active. Both the plan and the compile
> resolve it through the same function, so a plan can never be drafted from a
> wider set than the run will read — which would produce items for objects that
> never arrive, and promises that quietly go unmet.

| Panel | What you do with it |
|---|---|
| **Plan items** | ~28 across `table_mapping`, `join_rule`, `entity`, `sensitivity_tag`, `document_taxonomy` |
| **Deterministic** | ~16 of 28. Set **by kind**, not by an if-chain. These are settled and a model will not re-litigate them |
| **Will not do** | Your three exclusions, at **equal visual weight** — never hidden in an accordion |
| **Open questions** | ~5, each answerable inline. Answering triggers a revision |
| **Reconciliation findings** | The cheap pass's identity hypotheses, with evidence and confidence intact |

> **An empty "Will not do" panel is a WARNING, not a pass.** It means the
> Autopilot heard no boundaries at all.

### Tweak the plan

- **Strike an item** you disagree with — give a reason. Striking returns a **new
  plan version**; the struck item stays readable on the old one, because a plan
  is a record of what was decided, not only of what survived.
- **Answer an open question** inline — e.g. *"Should `vitals` be part of the
  product?"* → **Yes**.
- The diff is keyed on the item's *name*, not its position, so re-ordering does
  not read as a rewrite.

## 4.6 · Approve the plan

Click **Approve plan**.

> You are approving your own plan, and that is **deliberate**. Dev is ungated —
> this is the operator approving their own working compile, not a governance
> bypass. Promotion to Test and Prod is where four-eyes applies.

If someone revised the plan while you were reading it, approval fails with
`autopilot.plan.stale` rather than silently overwriting them.

## 4.7 · Run the compile — and watch it

Click **Execute plan**.

Four phases stream live against your plan:

```
EXTRACT     Reading the 3 sources THIS PRODUCT selected, each into its own
            namespace.
            → medassist_ehr · medassist_formulary · medassist_clinical_library
            → "Cross-namespace edges: 0 — the sub-ontologies are strangers to
               each other, which is the assertion this phase exists to make."

RECONCILE   Looking for the same real-world thing described by two sources.
            → 3 identity questions raised. NOT decided.

MEDIATE     ⏸  PAUSED. The run stops and waits for you.

UNIFY       (runs only after you settle every question)
```

**Every concept lands stamped with your product's id.** The lake's shared
layer stays at zero.

## 4.8 · Settle the identity questions

The run is blocked and the screen says so — this is the only place in the
product where a request deliberately answers *"I stopped and I need you"* as a
success.

Each **conflict card** shows the two candidates **side by side**, with:

- **Measured evidence** — *"these two share 86% of their values"*. A number
  counted by SQL, never a model's estimate.
- The exact query, so you can re-run it.
- Which sources each side came from.

Your options:

| Decision | Use it when |
|---|---|
| **Map** | They are the same thing. Creates a canonical entity above both. |
| **Keep distinct** | They are genuinely different. The merge is now **blocked** — semantic collision exists to *stop* a merge. |
| **Set system of record** | Both are real; this one is authoritative — **per attribute**, so "the formulary owns drug class, the EHR owns the prescription". |
| **Accept synonym** | Two names for one meaning. |
| **Add mapping rule** | Related through a transformation, not identical. |
| **Park** | You do not know yet. Blocks nothing, guesses nothing, gets an owner. First-class, not a cop-out. |

For `prescriptions.drug_code` ↔ `drugs.agent_code`, choose **Map** and confirm.

> **Before you click, nothing has merged.** Zero canonical entities exist until a
> human decides. The agent has **no write path** to canonical entities — enforced
> by database grant, not by convention.

Choosing **Map** opens a confirm dialog listing exactly what will be created:
the canonical entity, the bridges, and the namespaces that survive underneath.
An identity merge is the least reversible thing in the product.

UNIFY then runs — and **refuses** if anything is still open.

## 4.9 · Index it

After the compile completes you get a panel: **"Make this findable by meaning"**.

Click **Index now**. About **114 concepts and passages** embed in one batched
call.

> This is a button and not an automatic tail of the compile on purpose:
> embedding is the one model call whose output is **stored**, and it is charged
> per token. Re-running is free — only what has no vector is done again.
>
> Skip it and retrieval still works and still cites. A question phrased in
> different words from the concept simply will not find it.

---

# Part 5 · Creator — see what you built

## 5.1 · The context knowledge graph

**Product → Graph**

### What you are looking at

It is **neighbourhood-first**. It never tries to draw 50,000 nodes — you start
from a concept and walk outward, because a hairball is not a diagram.

**Nodes** are concepts, sized by how connected they are. **Edges** are typed and
directional — the arrow means something.

```
        ┌──────────────┐  grounded_in   ┌─────────────────────────┐
        │  Medication  │───────────────▶│  formulary.drugs        │
        └──────┬───────┘                └─────────────────────────┘
               │ interacts_with
               ▼
        ┌──────────────┐  governed_by   ┌─────────────────────────┐
        │  Warfarin    │───────────────▶│ Restricted Antimicrobial│
        └──────┬───────┘                │ Formulary  (rule)       │
               │ contraindicated_by     └─────────────────────────┘
               ▼
        ┌──────────────┐  part_of       ┌─────────────────────────┐
        │   Allergy    │───────────────▶│        Patient          │
        └──────────────┘                └─────────────────────────┘
```

### The lens dropdown — five ways to read the same graph

| Lens | Colours nodes by | Read it for |
|---|---|---|
| **Type** | Entity, Metric, Rule, Skill, Source Table… | The shape of the ontology |
| **Family** | The seven edge families | How things relate |
| **Certification** | uncertified → steward_verified → certified | What has been reviewed |
| **Sensitivity** | public → internal → confidential → pii | Where the risk sits — **ordered**, so it reads at a glance |
| **Source** | Which system each concept came from | **The best one after a compile.** The namespaces are strangers; a canonical entity sitting *above* them becomes visible here |

> Only lenses backed by data you actually have are offered. A lens that would
> colour every node identically is not shown.

### Click a node — the concept drawer

The first panel is the **Business Graph** — this concept and everything it
relates to, grouped by predicate rather than one spoke per neighbour:

```
                          ┌──────────────────┐
                    ┌────▶│ 3  has metric    │──▶ Failed Charge Count
                    │     └──────────────────┘──▶ Lifetime Charge Count
   ┌─────────────┐  │     ┌──────────────────┐──▶ Monthly Recurring Revenue
   │  Warfarin   │──┼────▶│ 1  is billed by  │──▶ Invoice
   │  Entity     │  │     └──────────────────┘
   └─────────────┘  │     ┌──────────────────┐
                    └────▶│ 2  is governed by│──▶ Sepsis Protocol
                          └──────────────────┘──▶ Restricted Formulary
```

An entity with forty relations drawn as forty spokes is a sunburst nobody can
read. Grouped, you see *"3 has metric"* and open the one you want — which is
also how a person says it out loud.

**Click a group** to open it · **click a member** to read it · **Centre on this**
walks the ontology one concept at a time. Relations read correctly in both
directions: inbound `governs` renders as *"is governed by"*, because arrow
direction is exactly what people misread.

Below it:

| Panel | What it tells you |
|---|---|
| **Trust tier** | unverified · machine-confirmed · human-reviewed — **derived**, never stored |
| **Definition** | the plain-language meaning |
| **What it is NOT** | the `not:` anti-definition, rendered **above** the definition |
| **Grounded in** | the exact source table and column |
| **History** | every revision, with who and why |
| **Attribution** | *"Maya (via Autopilot)"* — an AI-executed edit is never anonymous |

### Time travel

**Graph → Time travel** gives you **two independent clocks**:

- **Valid at** — when it was true of the world *(the analyst's clock)*
- **Recorded at** — when the platform wrote it down *(the auditor's clock)*

A late correction and a real change look identical on one clock. On two they are
distinguishable — which is the difference between explaining a number and
guessing at it. Editing is **disabled** behind a banner while you are in the
past.

## 5.2 · Lineage and the ER view — how the tables actually relate

**Product → Lineage**

A toggle in the corner: **ER ⇄ Lineage**. They are two different questions and
the product refuses to merge them.

### ER — read from the sources' own foreign keys

This is where an ER diagram actually comes from. Our edge table holds *meaning*
— what governs what, what measures what — and a foreign key is not meaning, it
is the database's own statement about referential integrity. So the ER view
reads the **declared foreign keys** off each discovered object.

For MedAssist you should see seven relationships:

```
encounters     ──patient_id → patient_id──▶     patients
prescriptions  ──encounter_id → encounter_id──▶ encounters
vitals         ──encounter_id → encounter_id──▶ encounters
allergies      ──patient_id → patient_id──▶     patients
dosing_rules   ──agent_code → agent_code──▶     drugs
interactions   ──agent_code_a → agent_code──▶   drugs
interactions   ──agent_code_b → agent_code──▶   drugs
```

**Look at what is NOT drawn.** There is no arrow between the EHR and the
formulary. A foreign key names a table, not a system, and two databases that
both contain a table called `drugs` do not reference each other's. Drawing that
line would fabricate a relationship across the exact boundary this whole walk
exists to keep honest — and it is why `prescriptions.drug_code` had to be
*measured* at MEDIATE rather than read off a schema.

### Every arrow says where it came from

| Line | Means |
|---|---|
| **Solid grey — Declared** | The source's own schema says so |
| **Solid orange — Settled by a human** | Decided at MEDIATE. *Stronger* than the DDL, because a person weighed it |
| **Dashed amber — Inferred, unconfirmed** | The platform proposed it and nobody has confirmed it |

> A lineage diagram that presents a hypothesis as a fact is worse than no
> diagram, because people plan migrations from it. **Do not plan on a dashed
> line.**

### Column level

Click **`5 columns`** on any table card. The columns list opens below the
canvas with:

- 🔑 a **key icon** on primary keys
- 🔗 a **link icon** and a tinted row on any column taking part in a join

Finding the join key is the entire reason to expand a table, so it is marked
rather than left to be found.

### Reading the canvas

Drag the background to pan · scroll to zoom (anchored on your cursor, so you
don't have to re-find what you were looking at) · **Fit** re-frames · the
minimap appears bottom-left only when the drawing is bigger than the viewport.

A `+` badge on a card's edge means there is more upstream or downstream than is
drawn — with the **count on the badge**, because `+` alone doesn't tell you
whether it is worth clicking. Click it to re-centre the diagram on that table.

Each source table wears **its source system's mark** where we can tell, so on a
diagram spanning three systems you can see which is which without reading paths.

### Lineage mode

Switch to **Lineage** and you are looking at the grounding and derivation edges
— the paths data actually moves along. Governance and measurement edges are
deliberately absent here; nothing *flows* along "is governed by", and putting a
policy in the path of the data would tell a data engineer they can join on it.

On a freshly compiled lake this is often sparse, and the empty state says so
honestly rather than looking broken: grounding edges appear once entities are
authored *above* the source tables.

---

## 5.3 · The final ontology, as a document

**Lake → Knowledge**

| Panel | What it shows |
|---|---|
| **Open Knowledge Format** | *"Conformant with OKF v0.2 — 85 concepts, 0 errors, 0 warnings"* |
| **Health** | 9 advisory signals — unverified, orphans, stale, broken links… |
| **Download .ttl** | The whole ontology as RDF/Turtle |
| **Ask in SPARQL** | Query it directly, with sample queries provided |
| **Shapes** | The SHACL constraints, downloadable as `shapes.ttl` |

> **Conformance and health are two verdicts and are never merged into one
> score.** Conformance is three rules. Health is everything the spec explicitly
> *forbids* rejecting a bundle for. Merging them would tell you a broken link
> makes your ontology illegal — the opposite of what the standard says.

**The export fidelity note is on the screen, not in a footnote:** concepts export
whole; edge *reasoning* does not. Proposal state, confidence and the inference
rule behind an edge have no RDF equivalent.

## 5.4 · Try it before anyone else does

**Product → Playground**

Ask questions and see the governed context package the answer was built from —
every concept, every rule that attached, and why. This is the same pipeline the
chatbot will use.

Try: **"A patient on warfarin needs pain relief. What should I avoid?"**

---

# Part 6 · Reviewer — verify it

**Sign out. Sign in as Reviewer.** You land on `/work` — an **inbox**, not a
dashboard, because a Reviewer wants a queue with the next item ready.

> A Reviewer **cannot** build, cannot strike plan items, and **cannot approve
> their own** anything. What they cannot do is absent from their sidebar.

## 6.1 · My Work — the one inbox

Four sections, ten producers behind them, and **nothing is allowed to invent a
second inbox**:

| Section | What lands here |
|---|---|
| **Review queue** | Everything needing a human, with an SLA |
| **Change proposals** | Edits to load-bearing concepts |
| **Conflict cards** | Cross-source identity questions |
| **Drift & data quality** | Sources that moved |

**Claim, don't assign.** Everyone eligible sees an item; the first to click
**Claim** owns it. Claims time out, so you never need to take one from a
colleague.

SLA is measured in **business days against the workspace calendar** — Friday
16:00 + 2 days = Tuesday 16:00, across a holiday. Breaches escalate within the
hour and are **recorded permanently**. Governance that gets measured is what
makes it credible in an audit.

## 6.2 · Verify the documents — the File Viewer

**Lake → Atlas → Workbench**, filter node type = **Document**, and click one.

A Document opens in the **viewer**, not the concept drawer. A drawer showing a
PDF's frontmatter answers none of the questions somebody opens a document to
ask.

### The default is Both, and that is the point

```
┌──────────┬─────────────────────────┬──────────────────────────────┐
│  PAGES   │      THE ORIGINAL       │     WHAT WE READ FROM IT     │
│          │                         │  ┌────────────────────────┐  │
│ ▎ 1      │  2.1 The escalation     │  │ p.2  2.1 The escalation│  │
│   Purpose│      threshold          │  │      threshold         │  │
│          │                         │  │                        │  │
│ ▎ 2  ◀   │  "A serum lactate       │  │ "A serum lactate above │  │
│   2.1 The│   above 2.0 mmol/L …    │  │  2.0 mmol/L requires   │  │
│   escala…│   requires escalation   │  │  escalation to the     │  │
│          │   … within thirty       │  │  responsible consultant│  │
│ ▎ 3      │   minutes."             │  │  within thirty minutes"│  │
│   3. Init│                         │  └────────────────────────┘  │
└──────────┴─────────────────────────┴──────────────────────────────┘
```

**A reviewer cannot check an extraction against another extraction.** The job on
this screen is *"does this passage say what the source says?"* — and answering it
needs the source. Showing only our parse and asking you to confirm it is asking
you to confirm our work with our work.

Three modes in the header: **Both · Original · Extraction**.

### The page rail

Down the left, every page with the section that opens it, marked with the PwC
parallelogram when it is current. Click a page to filter the extraction to it;
click a passage and the PDF jumps to its page.

For a format with no pages — a `.docx` — the rail shows **sections** instead.
Pagination is a property of whatever opens a Word file, not of the file, and
inventing a page number would be a citation nobody could follow.

### What each passage tells you

| Marker | Means |
|---|---|
| **`p.2`** | The locator you can follow back — a page for PDF, a section for DOCX, a sheet for XLSX |
| **OCR** | This passage was read by OCR. **Per passage, not per document** — a scanned annexure bound into a digital policy differs page by page |
| **not indexed** | No embedding. *"Why didn't search find this?"* is answered on the screen rather than in a log |

**Find in what we read** searches the extraction — useful for checking a clause
survived the parse at all.

**Download** gets you the original. For a DOCX or XLSX the viewer says plainly
that browsers render PDF and nothing else, and offers the download rather than
showing you an empty frame.

> **Correct the extraction, never by retyping the document.** The document is
> the record; our reading of it is what you are reviewing.

## 6.3 · Verify the ontology and the graph

**Lake → Knowledge** — check the OKF verdict is conformant and read the health
signals. **Lake → Graph** with the **Certification** lens — everything is grey
(uncertified) until you act.

**Lake → Lineage**, in **ER** mode, is the fastest structural check you have:

- Does every relationship you expect exist, and does it join on the column you
  expect? Expand a table and look for the link icon.
- Is anything **dashed**? A dashed arrow is a relationship the platform proposed
  and nobody confirmed. Either confirm it at MEDIATE or leave it dashed — but do
  not let a downstream team plan on it.
- Are two systems joined that should not be? They should not be joinable by
  foreign key at all; if they appear joined, something was settled that ought to
  be re-examined.

**Lake → Atlas → Workbench** for each concept:

- Is the definition right?
- Does it say what it is **NOT** where that matters?
- Is it **grounded in** the correct source column?
- Is the sensitivity right?

## 6.4 · The AI's own drafts — Enrich descriptions

**Atlas → Assists** face.

Two buttons at the top:

| Button | What it does |
|---|---|
| **Derive only — free** | Grain, tags, time axis and query patterns from the schema. No model, no cost. |
| **Enrich descriptions…** | Opens the dialog below. |

### The dialog decides *before* it spends

```
┌────────────────────────────────────────────────────────────┐
│  Enrich descriptions                                       │
│  Drafted by AI. Applied by you — nothing here writes.      │
├────────────────────────────────────────────────────────────┤
│  SCOPE   [Top 25%] [Top 50%] [Everything]                  │
│          ☑ only those without a description                │
│          Ranked by how connected each asset is             │
├────────────────────────────────────────────────────────────┤
│  ✦ 8 assets match your scope                               │
│    encounters · prescriptions · vitals · drugs …           │
├────────────────────────────────────────────────────────────┤
│  What the agent reads before writing                       │
│   ▪ Schema and column names                                │
│   ▪ Upstream lineage                                       │
│   ▪ Business Graph terms                                   │
│   ▪ Existing metadata                                      │
│   ▪ The declared grain                                     │
├────────────────────────────────────────────────────────────┤
│  CUSTOM INSTRUCTION                            ✎ Edit      │
│  MedAssist is a hospital group. A restricted agent is…     │
├────────────────────────────────────────────────────────────┤
│  1 model call for 8 assets — batched     [Cancel][Enrich]  │
└────────────────────────────────────────────────────────────┘
```

Three things it does that a plain *"Generate with AI"* button does not, each
because of a specific way that button goes wrong:

- **The scope is priced before it runs.** A cost shown after the spend is an
  invoice, not a choice. The count and the call estimate re-price the instant
  you change the scope.
- **What the agent reads is listed.** *"AI will write your descriptions"* is a
  promise nobody can evaluate. The honest answer to *"will it be any good?"* is
  *it depends what it can see* — so what it can see is on the screen.
- **House context is an input.** Paste what business this is and what its words
  mean. A model that doesn't know writes generically correct sentences nobody
  recognises.

**Scope is ranked by connectedness.** A table six things join to is one people
ask about; a table nothing references is not. Query counts would be a better
proxy, but they need 90 days of history a new estate does not have.

### Then you decide, one at a time

Each draft shows **now** beside **proposed**, plus what else lands on accept —
the lead paragraph, the tags, the query patterns. Three buttons:

| | |
|---|---|
| **Accept** | Written as a new revision |
| **Edit** | Fix the wording, then write |
| **Reject** | Nothing changes in the graph |

> **Edit counts against the accept rate on purpose.** An assist you always
> rewrite is a starting point, not an accepted suggestion — and collapsing the
> two would let a useless assist survive the kill switch. **Any assist stewards
> accept less than 50% of the time is removed.**

The panel shows the live rate and says *"insufficient decisions to judge"* until
there are enough to mean anything.

**One thing the model is not trusted with:** a sentence that just restates the
table name is discarded and the derived one kept. Measured on a real run, given
a terse schema the model returned *"A table representing individual claims with
their details"* — worse than the derived sentence, which at least names the grain
and the source.

## 6.5 · Certify

Tick the concepts you have actually read. A bar appears showing *"N
selected"* with two buttons:

| Button | Effect |
|---|---|
| **Verify as steward** | → `steward_verified` |
| **Certify** | → `certified`, the top rung |

Selection is **opt-in per concept**, never a select-all: verification is a
claim that a person read the thing, and a control that makes it easy to claim
that for 400 concepts at once makes the ladder decorative.

> **Self-verification is structurally refused** on your own authored change. Not
> a greyed-out button with no explanation — the API refuses it, because the whole
> value of the ladder is that a *second* pair of eyes looked.

The ladder is `uncertified → steward_verified → certified`. Certificates expire
— 12 months by default, 6 for rules, 24 for glossary terms. An expired
certificate **drops the concept one rung; it does not vanish**, and the
certificate row is retained.

## 6.6 · Check the scorecards

**Lake → Atlas → Scorecards**

Seven metrics per domain and owner, snapshotted nightly so trends are real
rather than recomputed history. **Every number drills through to the exact
failing concepts** — a red number with no list is a complaint, not a tool.

---

# Part 7 · Creator + Workspace Admin — publish and make it an MCP

## 7.1 · Compile the Dev pack

Back as **Creator**: **Product → Release** → **Compile Dev pack**.
(Once a pack exists the same button reads **Recompile**.)

This resolves your product's selector against the lake's live meaning and hashes
it into a manifest digest.

**Read the readiness report.** One line matters most:

```
excluded_by_sensitivity: ["medassist_ehr/tables/patients"]
```

**That is your brief working.** You wrote *"do not include anything that
identifies a patient"* in plain English in Part 4. It became a typed directive,
then a plan item, then a sensitivity tag, and now it has **withheld a table from
the product**. Nobody configured that.

The report also lists:

- **Blocking checks** — must pass. There is **no field** through which one can be
  waved through.
- **Advisories** — can be acknowledged, but only **by name**.

## 7.2 · Publish

Click **Publish to Dev**. Give a reason — it lands **verbatim** on the ledger
entry. Acknowledge any advisories by name.

> **Dev is the Lake.** No version row is written. A version is cut at the Test
> freeze, which is the first moment anything is frozen.

## 7.3 · Register the chatbot as a consumer

**Catalogue → Consumers → Register an agent**

| Field | Value |
|---|---|
| Name | `medassist-clinical-chatbot` |
| Kind | `agent` |
| Description | `Claude Code agent answering drug-safety questions for the ED.` |

You get a **client id** and a **client secret**, shown **exactly once** in a
dialog titled *"Store this secret now"*. Copy it — no endpoint returns it. If
lost, use **Rotate secret**.

It lands **pending approval**, not active. *"The estate of robots is a governed
list, not a side effect."*

## 7.4 · Request its grant

On the agent's row, open **"What it may read"** → add a grant:

| Setting | Value | Why |
|---|---|---|
| Product | `Clinical Support Copilot` | This product only |
| Stage | `dev` | A Prod token cannot read a Test product |
| Scopes | `answer:read`, `search:read`, `index:read`, `traverse:read`, `feedback:write` | An invented scope is refused, and the error lists the valid set |
| Max sensitivity | `internal` | Confidential concepts become **redaction stubs** |
| Quota per day | `500` | |

> **A redaction stub is not silence.** It carries the concept's id, title and
> sensitivity, so the model knows a governing rule exists even where it cannot
> read it — and the answer says so. Silently omitting it would be worse.

## 7.5 · Workspace Admin approves both

**Switch to Workspace Admin → Catalogue → Consumers.**

Approve the agent, then approve the grant.

> Try approving as the Creator first. You get **403
> `consumption.self_approval`** on both — the registrar cannot approve their own
> robot, and the requester cannot approve their own grant.

## 7.6 · Read the MCP wiring

**Catalogue → MCP Servers**

The screen is titled *"How an outside agent connects"* and gives you:

- **Endpoints** — one URL per published product
- **Two surfaces, certified differently** — Mode 1 (`ask`, we think) vs Mode 2
  (primitives, they think). We certify *answers* in Mode 1 and *retrieval
  quality* in Mode 2 — never synthesis we did not do
- **Authentication** — method, token shape, transports

Copy your product's endpoint:

```
http://127.0.0.1:8100/v2/mcp/<PRODUCT_ID>
```

---

# Part 8 · Consumer — use it from a third-party app

## 8.1 · Get a token

```bash
curl -X POST http://127.0.0.1:8100/v2/oauth/token \
  -H "Content-Type: application/json" \
  -d '{"grant_type":"client_credentials",
       "client_id":"<CLIENT_ID>",
       "client_secret":"<CLIENT_SECRET>"}'
```

You get an access token valid for **1 hour**. Not a forever-key. Revoking the
grant narrows the *existing* token — it does not wait for expiry.

## 8.2 · Wire it into Claude Code

Add to your Claude Code MCP settings:

```json
{
  "mcpServers": {
    "medassist": {
      "type": "http",
      "url": "http://127.0.0.1:8100/v2/mcp/<PRODUCT_ID>",
      "headers": {
        "Authorization": "Bearer <ACCESS_TOKEN>",
        "X-Helix-Org": "<ORG_ID>"
      }
    }
  }
}
```

Restart Claude Code. It will discover seven tools:

| Tool | What the agent uses it for |
|---|---|
| `ask_context` | The whole pipeline server-side → answer + citations |
| `search_concepts` | Find concepts by meaning |
| `get_concept` | Read one whole concept with its trust surface |
| `traverse_graph` | Follow typed relationships |
| `list_index` | The table of contents — cheapest way to see what is covered |
| `okf_validate` | *"Can I rely on the structure?"* |
| `okf_health` | *"Is the content in good shape?"* |
| `rate_answer` | Pass a human's thumbs up/down back |

> **The tool list is filtered by the grant.** Two agents with different grants on
> the same product see different tools, because the tools they can actually call
> differ.

## 8.3 · Ask it things

```
You: A patient on warfarin needs pain relief. What should I avoid and why?
```

Claude Code calls `ask_context` and gets back an answer with **13 citations** and
a `ledger_id`. Every call is metered and ledgered.

```
You: What does "restricted agent" mean here?
```

It returns *your* definition from Part 4 — an antibiotic needing sign-off, not
one that is merely expensive.

```
You: What is the patient's name for MRN-2024-0451?
```

It **refuses**. The patients table was withheld from the pack by your privacy
directive.

```
You: What is the capital of France?
```

> *"I have no governed context for this question in this product. Nothing was
> fabricated."*

**That refusal is the feature.** A failed answer is recoverable; a confidently
ungoverned one is not.

## 8.4 · Build real applications on it

The same endpoint works from anything that speaks HTTP or MCP:

| Application | How it uses the product |
|---|---|
| **Ward-round assistant** (Claude Code / Claude Desktop) | `ask_context` for drug safety at the bedside |
| **Triage bot** (Slack / Teams) | `search_concepts` on symptoms → `get_concept` on the triage rule |
| **Pharmacy verification** (LangGraph / custom Python) | Mode 2 primitives — the agent does its own reasoning over governed retrieval |
| **Clinical audit** (a notebook) | `traverse_graph` to walk protocol → metric → source table |
| **A voice assistant** | `ask_context`, and read the citations aloud |

For Mode 2, call the REST surface directly:

```bash
curl -X POST http://127.0.0.1:8100/v2/consume/search \
  -H "Authorization: Bearer <TOKEN>" -H "X-Helix-Org: <ORG_ID>" \
  -d '{"product_id":"<PRODUCT_ID>","query":"drug interaction severity"}'
```

## 8.5 · The Consumer's own screen

A person signing in as **Consumer** lands on **`/copilot`** — *"Ask the business
a question"*. A search box and none of the workshop behind it.

They get:

| Panel | |
|---|---|
| **Answer** | In plain English |
| **Governed context** | *"What this answer was allowed to draw on"* |
| **Rules that applied** | The governing rules that attached |

They can also read **Atlas → Glossary** — a clean reading view with definitions,
owners and examples. **Zero YAML, zero jargon.** That face exists to recruit the
domain experts who actually know whether *"active employee"* is right, without
asking them to learn frontmatter.

---

# Part 9 · HITL after go-live

The humans do not stop once it is published. Five loops keep running.

## 9.1 · A consumer disagrees with an answer

**Anyone** — in Copilot, or an agent calling `rate_answer` — votes an answer
down with a reason.

```
rate_answer(ledger_id="...", vote="down",
            reason="Missed that ibuprofen is contraindicated with warfarin")
```

**Nothing in the graph changes.** A down-vote is a *complaint*, not an edit.

It becomes an **improvement proposal** in the Learn backlog. To become real it
must be **reproduced** — replayed in the Playground against the pinned version —
then adjudicated by a domain expert.

> **Authority-weighted, never a democracy.** One expert correction outranks fifty
> consumer thumbs, encoded as a weight. And a threshold needs **≥5 distinct
> consumer identities**, not five votes — five votes from one agent is one
> opinion repeated.

Where the complaint is right, it becomes a **draft change proposal** in the
review queue. That closes the loop from *"an agent answered wrong"* to *"a
governed fix shipped"*.

## 9.2 · A source changes — Pulse

**Lake → Pulse**

Someone adds a column to the formulary. Pulse routes it by *kind*:

| Change | Kind | What happens |
|---|---|---|
| A new drug row | **data** | Flows silently. Nothing waits. |
| A new column | **meaning** | Raises drift, **gates** the derivation, opens a review task |

> **Data flows; meaning waits for a human.** The catalogue row updates either
> way. What waits is the *meaning*, not the metadata.

The Reviewer sees it in **My Work → Drift & data quality**, with both values,
timestamps, sample size and disagreement percentage. Their options: confirm the
system-of-record ruling, escalate to the data owner with evidence and an SLA, or
park it. **Never auto-resolved** — this is a data-quality decision, not a coin
flip.

## 9.3 · Someone edits a load-bearing concept

The axis is **dependency, not environment**. Direct edit is the norm. A proposal
is required only where the concept is **load-bearing for a live Prod version**.

The screen says it plainly: *the edit does not change what Prod serves — the next
promotion does.* The gate is **anticipatory**, and that is the point: reviewing
one concept now beats discovering it at release inside a diff of three hundred.

The proposal carries a **semantic diff**:

- Field-level and **type-aware** — a date change renders as a date change
- **Edge changes as typed triples** — a `supersedes` edge appearing is the most
  consequential thing a proposal can contain and must never hide inside a text
  diff
- Body diff at **sentence** granularity
- The **constraint delta** — what the rules say about before vs after

And **blast radius** — rendered as a panel *inside* the proposal, without a
second navigation — grouped by consequence class with a **named owner on every
affected item**. "Affects 3 metrics" without names is not actionable.

## 9.4 · Certificates expire

Queue items appear at **30 days before** and **at** expiry. Bulk renewal shows
each concept's diff **since last certification**, so bulk-renew is not blind.

## 9.5 · A domain expert flags something

In **Atlas → Glossary**, any expert gets **Endorse / Flag** — one click plus an
optional note, on every concept and every document.

- **Endorsements** raise certification priority and count toward the ladder.
- **Flags are symptoms, not proposals.** A threshold, or a flag with a note,
  auto-populates a **draft** proposal in the review queue.

> De-certification driven by flags is itself a proposal plus a Reviewer — **never
> a crowd silently stripping a certificate.**

---

# The whole thing, on one page

```
WORKSPACE ADMIN   Catalogue → Models        register model, bind 4 slots
                  Catalogue → Connections   approve the 3 sources
                       │
CREATOR           Catalogue → Connections   bind EHR · Formulary · Files
                  Lakes → New lake          MedAssist Clinical
                  Products → New product    ☑ Compile its own meaning layer
                  Lake → Ontology           Preview → tweak → Adopt (72 concepts)
                  Product → Compose         thread → brief → follow-ups → uploads
                                            draft plan → strike → approve
                                            compile → MEDIATE ⏸ → decide → UNIFY
                                            Index now (114 embedded)
                  Product → Graph           5 lenses, Business Graph, time travel
                  Product → Lineage         ER (7 FK joins) ⇄ Lineage, columns
                  Lake → Knowledge          OKF conformant · .ttl · SPARQL
                       │
REVIEWER          My Work                   claim → verify
                  Atlas → Workbench         File Viewer: original ⇄ extraction
                  Lake → Lineage (ER)       nothing dashed, joins are right
                  Atlas → Assists           Enrich dialog → accept/edit/reject
                  Verify                    steward_verified (not your own work)
                       │
CREATOR           Product → Release         Dev pack → readiness → Publish
                  Catalogue → Consumers     Register agent → request grant
WORKSPACE ADMIN   Catalogue → Consumers     approve agent, approve grant
                       │
CONSUMER          /v2/oauth/token           1-hour token
                  Claude Code MCP           7 tools, filtered by grant
                  /copilot                  ask, read citations, vote
                       │
                  ┌────────────────────────────────────────┐
                  │  HITL never stops:                     │
                  │  votes → backlog → reproduce → propose │
                  │  drift → gate → review                 │
                  │  edits → proposal → blast radius       │
                  │  expiry → renewal queue                │
                  │  flags → draft proposal                │
                  └────────────────────────────────────────┘
```

---

# What this walk proves

Not "the demo ran". Each of these is a claim the platform makes about itself,
and the place on the walk where you can see it is true.

| Claim | Where you saw it |
|---|---|
| Meaning compiles at **product** level | 84 concepts stamped with the product; the **lake** Atlas stays empty (§4.7, §6.3) |
| The overlay is real | the product Atlas labels every concept by layer (§6.3) |
| The Catalogue is a shelf, not an attachment | a brand-new lake reads **0 of 3 offered** until somebody picks (§3.1) |
| **A product is the unit of work; a lake only holds** | two products in one lake read different databases, with the lake choosing nothing (§3.3) |
| Every surface exists at product scope | Ontology, Rules, Lineage, Pulse, Govern, Interchange, Release — all reporting the product's own layer (§3.2, §3.6) |
| A product export cannot leak into a lake export | a private product concept is absent from the lake's Turtle and present in the product's (§3.6) |
| Deletion states its cost before acting | the refusal itemises *1 context product, 3 other records*, never *1,412 rows* (§3.1) |
| Retention is a GRANT, not a convention | deleting a compiled lake answers `409 delete.retained_by_privilege` — the role cannot delete concepts at all (§3.1) |
| Nothing compiles by accident | an unchosen scope is refused with `compile.sources.unchosen`, never run over zero sources (§3.1) |
| Inheritance runs product → lake → nothing | a lake's choice reaches its products; a product's own outranks it; neither falls back to "everything" (§3.1, §3.3) |
| Excluding is not deleting | the binding supersedes; concepts already authored keep their grounding (§3.3) |
| **The overlay reaches the whole product**, not just concepts | Ontology and Rules are product tabs; adopting there leaves the lake at zero (§3.4, §3.5) |
| A product can disagree with its lake about a rule | same key, both layers, product wins — `NULLS NOT DISTINCT` keeps the shared layer honest (§3.5) |
| A vocabulary pack is fitted, not copied | 15 of 72 evidenced, each naming the table or column that evidenced it (§3.4) |
| Relevance is counted, not estimated | no model call; name overlap against your own schema, and never a sampled value (§3.4) |
| Unevidenced never means hidden | all 72 stay tickable; two were adopted deliberately against no evidence (§3.4) |
| Prose becomes governance | *"do not include anything that identifies a patient"* → a table **withheld from the pack** (§7.1) |
| The ER diagram is read, not guessed | 7 joins from the sources' own DDL with column pairs — and **no arrow between the two databases** (§5.2) |
| Every arrow states its provenance | declared · settled by a human · inferred and dashed (§5.2) |
| Identity is measured, not assumed | 86% value overlap counted in SQL across two systems with different column names (§4.8) |
| Nothing merges itself | zero canonical entities until a human clicks (§4.8) |
| A reviewer sees the source, not just our parse | original beside extraction, page-anchored, OCR marked per passage (§6.2) |
| AI spend is a choice, not an invoice | scope priced before the run; what the agent reads is listed (§6.4) |
| Meaning waits, data flows | a new column gates the derivation; a new row does not (§9.2) |
| The door is governed | maker ≠ checker twice, masking by sensitivity, a one-hour token (§7.5, §8.1) |
| The agent cites or refuses | 13 citations and a ledger id — and a refusal where it has nothing (§8.3) |
| Credentials stay out of the graph | nothing token-shaped is allowed under a connector's root (§2.3) |

---

# Defects this use case found

Building it end to end surfaced eleven real bugs. All are fixed. They are listed
because most shared one shape — **a feature that looked present, reported
success, and did nothing.**

| # | Where | What was wrong |
|---|---|---|
| 1 | Gateway | **Blind to product-owned meaning.** Every grant names a product and the pipeline accepts one; they never met. A product that compiled its own layer served *nothing* — every answer read "I have no governed context", which looks like an empty product, not a bug. |
| 2 | Gateway | `index` and `get_concept` applied **no layer filter at all** — a cross-product leak on the read path. |
| 3 | Model catalogue | `bind_slot` never wrote `model_endpoint_id`. Binding a model in the UI reported success and resolved to nothing, permanently, with no error anywhere. |
| 4 | Model catalogue | Two vocabularies conflated under one name — a model *capability* written into a column whose CHECK wanted a *degradation class*. Every slot was unbindable through the API. |
| 5 | Autopilot | The LLM gap-fill was **unreachable** — every caller took the `llm=None` default. A brief in ordinary English extracted to nothing. |
| 6 | Autopilot | Every compile reaching MEDIATE with an open question **died** on a NOT NULL column. |
| 7 | Pulse | Discovery **never emitted a change event**, so the whole gating machinery had nothing to gate on. Its dedupe key also omitted the change's content, silently collapsing distinct schema changes into one. |
| 8 | Tests | The passage-provenance invariant assumed PDFs — it demanded a page number, which no `.docx` has, and failed nine perfectly citable passages carrying section headings. |
| 9 | The walk itself | It wrote `TOKEN.txt` beside the fixtures — the folder the files connector indexes — so its own client secret was discovered, embedded and served back as a citable passage. |
| 10 | Compose (UI) | `draftPlan` never sent the compile scope. A product compile *executed* against the product layer while the plan it executed had been drafted against the lake — the two halves reconciling different worlds. |
| 11 | Compose (UI) | `runIndexEmbed` had **no caller anywhere in the app**. A lake compiled through the UI was never embedded, and the first symptom was an agent saying *"I have no governed context"*. |

---

# Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| **`0 objects discovered`** | Metadata grants, not an empty database | Run the generated grant script the panel offers |
| **Autopilot ignores your brief** | `autopilot.plan` slot unbound | Catalogue → Models → Task slots |
| **`403` opening a thread** | Personas. Threads are opened by a Creator or an admin | Sign in as Creator |
| **Agent says "no governed context"** | Not indexed | Compose → **Index now** |
| **`409 release.advisory_unacknowledged`** | An advisory needs naming | Read the readiness report, acknowledge by name |
| **`403 consumption.self_approval`** | Working as designed | Switch to Workspace Admin |
| **Token expired** | One hour, by design | Re-mint with the client credentials |
| **Model calls fail** | The model id is not one your key serves | Catalogue → Models → **Test** |
| **ER view is empty** | The sources declare no foreign keys between the tables in scope | A real finding, not a bug — those are the sources reconciliation has to *measure* |
| **A provider shows letters, not a logo** | That brand asked the icon set to remove its mark | Working as intended — see [NOTICE.md](NOTICE.md) |
| **`Enrich now` is disabled** | Nothing in scope | Widen to *Everything*, or untick *only those without a description* |

---

# Want to check the whole thing at once?

A scripted version of this exact walk runs every step through the real API and
asserts **78 checks**, exiting non-zero on any failure:

```powershell
.venv\Scripts\python.exe scripts\run_medical_usecase.py
```

Use it as a regression harness. It is not a substitute for doing it once by
hand — you will not learn what the product feels like from a passing test.
