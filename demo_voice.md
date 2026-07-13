# Context Helix — Demo Voiceover Script

**Total runtime:** ~8 min 51 sec · **Pace:** read at a measured ~130–140 wpm (each block is sized to finish inside its window with a little breathing room).
**Tip:** leave a short beat of silence between blocks; don't rush — the text is intentionally slightly under-length so you're never racing the clock.

> Timestamp note: the runbook listed two blocks both starting at 3:38. I've split them as **3:38–3:50** (index & log) and **3:50–4:04** (Context Atlas) so they don't overlap.

---

### 0:00 – 0:18 · Landing — Introducing Context Helix  `(18s · 40w)`
> Meet Context Helix — the enterprise context fabric powering intelligent agents. Most AI agents fail on one thing: they don't know your business. Helix weaves scattered enterprise data into one governed, living context layer that any agent can trust.

### 0:18 – 0:22 · Login  `(4s · 9w)`
> We sign in — governed from the very first click.

### 0:22 – 0:32 · Context Analytics — RBAC, six users  `(10s · 21w)`
> Context Analytics — our command center. Six users, each governed by role-based access. Empty now — by the end, it all goes live.

### 0:32 – 0:40 · Context Connect — the connectors  `(8s · 18w)`
> Context Connect — one hub for every source. Databases, warehouses, SaaS apps, and files: connected in place, never copied.

### 0:40 – 0:52 · Connecting PostgreSQL  `(12s · 28w)`
> Let's connect a live database — our Neon-managed PostgreSQL. We add the credentials, name the connection, and run a test. In seconds, we're securely wired to production data.

### 0:52 – 1:08 · The source tables in Neon (incl. Bonus)  `(16s · 33w)`
> Instantly, Helix discovers the schema — thirty-one real enterprise tables. Employees, compensation, leave, training, recruitment — even a Bonus table. This is the raw system of record: rows and columns, no business meaning yet.

### 1:08 – 1:25 · Connecting the policy documents (Q1)  `(17s · 39w)`
> Structure is only half the story. We also connect a folder of unstructured policy documents — PDFs and spreadsheets — like this Remote and Hybrid Work Policy for Q1. Read in place, and ready to be understood alongside the data.

### 1:25 – 1:36 · Context Composer — new project "HR Operations"  `(11s · 21w)`
> Now, Context Composer — where raw sources become governed meaning. We create a new project, "HR Operations," and describe its purpose.

### 1:36 – 1:45 · Choosing sources, starting the transform  `(9s · 19w)`
> We select our sources — the database and the documents — and kick off the transformation into a Context Lake.

### 1:45 – 2:24 · The transformation — ontology is authored  `(39s · 84w)`
> Now the magic. Helix reads every table and every document, and compiles them into governed business ontology. Foreign keys become join concepts. Raw columns become metrics, glossary terms, and business rules. Policy documents are summarized, extracted, and linked to the exact tables they govern. AI authors the meaning; humans stay in control. In under a minute, thirty-one tables and a stack of documents become a single, connected knowledge graph — every concept versioned, cited, and traceable to its source. This is your enterprise, understood.

### 2:24 – 2:36 · The Context Graph  `(12s · 27w)`
> The Context Graph — your enterprise as a living brain, not a scatter plot. Concepts, entities, metrics, documents — searchable, filterable by legend, every node and edge explorable.

### 2:36 – 2:54 · The 31 source tables; search HR Bonus  `(18s · 40w)`
> Here are all thirty-one source tables, grounded at the base of the graph — their relationships and connectivity mapped automatically. Let's search for a specific concept: the HR Bonus table. Helix pinpoints it instantly, showing how it connects across the enterprise.

### 2:54 – 2:58 · The Bonus table in Neon (cross-reference)  `(4s · 9w)`
> Here's that same Bonus table, live in the database.

### 2:58 – 3:16 · Bonus concept detail → Employee entity  `(18s · 39w)`
> On the right, the full concept: overview, schema, relationships, examples, citations, and joins — all captured as governed frontmatter. Bonus links to Employee, so we open the Employee entity — surrounded by its metrics, glossary, business rules, and anti-patterns.

### 3:16 – 3:21 · Business Rule — Active Employee Definition  `(5s · 11w)`
> Here's a governed business rule — the definition of an active employee.

### 3:21 – 3:38 · Documents — Remote & Hybrid Work Policy  `(17s · 34w)`
> Now the documents. We open the Remote and Hybrid Work Policy. Helix extracted its content, captured metadata and citations, and linked it to the concepts it governs — unstructured text, now structured and traceable.

### 3:38 – 3:50 · Index & log files  `(12s · 25w)`
> Everything is git-backed and transparent. An index file maps the entire lake, and a log file records every change — timestamped, attributed, and fully auditable.

### 3:50 – 4:04 · Context Atlas — human-in-the-loop  `(14s · 30w)`
> Context Atlas — the full catalog of business context in your lake. This is where human expertise comes in: reviewers browse every artifact, edit, add files, and approve what reaches production.

### 4:04 – 4:19 · Reviewing the Pay Grade concept  `(15s · 33w)`
> Here, a reviewer opens the Pay Grade concept — inspecting its frontmatter and body, applying domain expertise to confirm the meaning is correct. This is governed, human-in-the-loop AI — nothing reaches an agent unchecked.

### 4:19 – 4:23 · Adding new files, resyncing  `(4s · 9w)`
> He can also add files and resync the lake.

### 4:23 – 4:32 · Context Pulse — capturing change  `(9s · 20w)`
> Enterprises never stand still. Context Pulse captures every change at the source — whether made by humans, agents, or scheduled jobs.

### 4:32 – 4:39 · Confirming Live Capture is on  `(7s · 15w)`
> We open our PostgreSQL source and confirm that live capture is switched on and watching.

### 4:39 – 5:05 · Making live changes in the source  `(26s · 58w)`
> Now let's change the source directly — exactly as a real system would. We create a brand-new table for recognition awards. We insert fresh records. And we modify existing rows. These are ordinary database operations — the kind happening across your enterprise every second — made by any app, any user, or any autonomous agent. Helix is watching all of it.

### 5:05 – 5:15 · Changes captured → Sync Now  `(10s · 22w)`
> Back in Live Capture, every change is detected. We could auto-sync on a schedule — or trigger it now, with Sync Now.

### 5:15 – 5:31 · The dynamic re-sync  `(16s · 36w)`
> The lake re-derives itself in real time — re-modeling only what changed, authoring new concepts, and updating the Context Graph. No full rebuild, no data team, no downtime. Your context stays alive as your business moves.

### 5:31 – 5:52 · Updated graph — Recognition Award concept  `(21s · 42w)`
> Here's the updated graph. The new Recognition Award concept was captured automatically, already wired into the ontology with fresh relationships — linking directly to the Employee entity, which we visualize in context. New data in, new governed meaning out — with zero manual modeling.

### 5:52 – 6:32 · Q2 docs — versioned & linked by voice  `(40s · 88w)`
> Now, an unstructured change. We upload the new Q2 policy documents. But this time, watch how we govern them — by voice. We simply tell the platform what we want: "Keep both versions and link them." Helix, powered by speech recognition, interprets the request, computes the semantic diff between Q1 and Q2, and proposes the change — versioning the policy and cross-linking old to new. We review, we approve, and the lake re-syncs. A quarterly policy update that used to take a data team days — done in seconds, by voice.

### 6:32 – 6:47 · Updated graph with Q2 documents  `(15s · 33w)`
> And here's the graph again — now carrying both policy versions. The Q2 documents are captured, summarized, and linked into the ontology, sitting right alongside Q1. A complete, time-aware history of your context.

### 6:47 – 7:10 · Context Ops — golden dataset & LLM-as-Judge  `(23s · 47w)`
> Before anything ships, Context Ops. This is where we test, version, publish, and share our context product. We upload a CSV of ground-truth questions — a golden dataset. Helix runs LLM-as-a-Judge evaluations against it, grading every answer for correctness. Governance isn't a promise here — it's measured.

### 7:10 – 7:14 · Publish the release  `(4s · 8w)`
> Tests pass — and we publish the release.

### 7:14 – 7:22 · HR Copilot — empty (not yet shared)  `(8s · 17w)`
> The HR Copilot — an external agent on its own space. Nothing's been shared with it yet.

### 7:22 – 7:40 · Published bundle → sharing (MCP, REST, Curl)  `(18s · 37w)`
> Here's our published bundle, fully versioned — and exportable. Now we flip on sharing, and Helix exposes it through every integration path an agent could need: Model Context Protocol, REST API, and Curl — each secured with token-based authentication.

### 7:40 – 7:56 · Copilot goes live — notice-period question  `(16s · 35w)`
> Back in the Copilot — the lake is now live to the agent. The user can simply chat. Let's ask what changed in the notice-period policy — and instantly, we get a grounded, cited answer.

### 7:56 – 8:15 · More questions — grounded in the lake  `(19s · 41w)`
> He digs deeper — training enrollments, then recognition awards. Every answer is precise, because the Copilot isn't just wired to the raw database — it's grounded in Helix's governed lake. Live data plus trusted meaning: an agent that truly knows the business.

### 8:15 – 8:33 · The Decision Ledger — observable & auditable  `(18s · 39w)`
> Every one of those answers is accountable. The Decision Ledger records each interaction — the question, the user, the context lake, the data sources, the governed SQL, and the outcome. Full observability, timestamped and audit-ready — enterprise AI you can trust.

### 8:33 – 8:51 · Back to Analytics — the payoff · Close  `(18s · 41w)`
> Finally, back to Context Analytics — now fully alive. Every KPI and metric is populated from the run we performed. The admin can deep-dive into any lake, or any user. From scattered data to agent-ready context — that's Context Helix. Thank you.
