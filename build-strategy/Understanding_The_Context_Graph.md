# Understanding the Context Graph

**The core of the platform, explained in plain words — what "semantic", "context" and "ontology" actually mean, how a Context Product gets built from raw data sources through OKF, and how the Autopilot makes the meaning layer better over time. Told end to end through one worked example.**

---

## Part 1 · The problem, in one question

A support manager asks:

> *"What was our first-response time for enterprise customers last month, and did we breach any SLAs?"*

Every piece of data needed to answer this exists. It is in Zendesk, in Salesforce, and in a policy document on SharePoint. And yet no AI system can answer it reliably. Here is why — five separate reasons, and none of them is about the model being weak.

**"Enterprise" is not a fact, it is a decision.** Salesforce has a `Tier` field. Zendesk has an organisation tag. They disagree on 7% of customers. And neither is the definition Finance uses, which is contract value above ₹50 lakh. Which one did the manager mean?

**"First response" is three different things.** Time from ticket creation to any agent reply? Or to the first *human* reply, ignoring the auto-acknowledgement? And does the clock run overnight, or only during business hours? Each choice gives a different number, and all three are defensible.

**"Last month" is ambiguous.** Calendar month, or the fiscal period that ends on the 25th?

**"Breach" depends on when.** The SLA policy changed on 1 April — enterprise first response tightened from four hours to two. A March ticket answered in three hours was fine. The same ticket in April is a breach. Any system that reads only today's policy will answer March wrongly.

**And the customer records do not line up.** The same company is `Acme Corp Pvt Ltd` in Salesforce and `acme` in Zendesk. Nobody told either system they are the same.

A model given these three systems will produce a confident number. It will be wrong, and nobody will know which of the five reasons caused it.

**This gap — between having the data and knowing what it means — is what the Context Graph closes.**

---

## Part 2 · The five words, one at a time

### Data

The raw rows. `ticket_id: 88412`, `created_at: 2026-03-14T09:02Z`, `org_id: 4471`, `priority: P1`.

Data tells you *what was recorded*. It tells you nothing about what it means or whether you may look at it.

### Semantic

**Semantic means "to do with meaning" — as opposed to "to do with names or storage".**

Two examples make the difference obvious.

The column is called `first_reply_at`. That is a **name**. What it *means* — the moment a human agent first replied, excluding the automated acknowledgement, measured only during business hours — is the **semantics**. Two companies with the identical column name can mean two different things by it.

The other direction: Zendesk calls it `requester`, Salesforce calls it `contact`. Different names, same meaning. A system that works on names sees two things. A system that works on semantics sees one.

> **Semantic layer** = a layer that records what things *mean*, so that everything above it — agents, dashboards, copilots — draws on the same meaning rather than each re-deriving it from column names and guesswork.

### Context

**Context is everything you need to know in order to answer a question correctly.**

For our question, the context is not "the tickets table". It is:

- what an enterprise customer is (a **definition**)
- what first-response time is (another **definition**, with a formula)
- what the SLA target was **on the date in question** (a **rule**, with dates)
- which system is the trustworthy source for customer tier (a **decision** somebody made)
- and the live numbers themselves (**data**, fetched at the moment of asking)

Notice that four of those five are *not data*. They are meaning, decisions and rules. That is the part every AI project rebuilds from scratch, gets slightly wrong, and cannot defend afterwards.

### Ontology

The word sounds academic. It is not.

> **An ontology is an agreed list of the kinds of things that exist in your business, and the rules about how they may relate to each other.**

Think of it as the grammar of your business.

In a support organisation, the kinds of things are: `Customer`, `Contact`, `Ticket`, `Agent`, `Entitlement`, `SLA Target`, `Escalation`, `Policy`, `Metric`, `Business Rule`.

And the grammar says which sentences are allowed:

- A `Ticket` is **raised by** a `Contact` — allowed.
- A `Contact` **belongs to** a `Customer` — allowed.
- A `Ticket` is **governed by** an `SLA Target` — allowed.
- A `Ticket` is **raised by** an `SLA Target` — meaningless. The grammar forbids it.

An ontology is what stops your meaning layer becoming a pile of loose notes. It is why, when someone adds a new concept, the platform can check it makes sense before anyone downstream depends on it.

In Helix this lives in the **type registry**. Each type declares what information it must carry, which relationships it may take part in, and who has to review it. Built-in types cover the common ground; a customer can register their own — `Regulation`, `Control`, `Risk`, `Case`, `Vendor` — and industry packs ship as ready-made registries.

### Graph

A graph is **dots and arrows**. Nothing more mysterious than that.

- **The dots** are called **concepts**. One concept = one unit of meaning. "Enterprise Customer" is a concept. "First Response Time" is a concept. "SLA Policy v2, effective 1 April" is a concept.
- **The arrows** are called **edges**. An edge says how two concepts relate — and crucially, it says *which kind* of relationship it is.

Physically, in Helix, this is **two database tables**. One for the dots, one for the arrows. There is no exotic graph database, and that is a deliberate decision explained later.

---

## Part 3 · Why the arrows are the whole trick

Most systems that store "relationships" store an untyped link: *A is related to B*. That is nearly useless, because it does not say *how*.

Helix types every arrow, and groups them into families. This is the single most important design decision in the platform, so it is worth going through them.

| Family | Example arrows | What it lets you do |
|---|---|---|
| **Grounding** | `grounded_in`, `derived_from`, `measures` | Trace any answer back to the exact table, column or document it came from |
| **Structure** | `joins_via`, `part_of`, `instance_of` | Work out how to join two tables correctly, and how numbers roll up |
| **Governance** | `governs`, `constrains`, `owned_by` | Know which rule controls which thing, and who is accountable |
| **Time** | `supersedes`, `effective_from/to` | Answer "what was true in March?" |
| **Quality** | `contradicts`, `duplicates`, `exemplifies` | Spot two rules that disagree, before a customer does |
| **Expertise** | `invokes`, `diagnoses`, `serves` | Attach *how an expert reasons* to the thing being reasoned about |
| **Consumption** | `surfaced_by`, `consumed_by`, `feeds` | Know what breaks downstream if you change something |

### Why this matters — a concrete example

Someone proposes dropping the column `zendesk.tickets.first_reply_at`.

With untyped links, you can see it is "related to" some things. Useless.

With typed arrows you can *walk*:

```
first_reply_at
  ←grounded_in←   "First Response Time" (metric)
                     ←measures←   "Ticket" (entity)
                     ←governs←    "SLA Policy v2" (rule)
                     ←surfaced_by→ "Support Exec Dashboard"
                     ←consumed_by→ "Support triage agent"
                     ←feeds→       "Support Health" (published product)
```

In one traversal you can say: *dropping this column breaks one metric, one SLA rule, one dashboard, one live agent and one published product* — and you can name their owners. **Before** anyone touches it.

That is not a nice-to-have. That is the difference between a change that is reviewed and a change that causes an incident.

---

## Part 4 · The two clocks

This is the part people find hardest, and it is also the thing that makes Helix defensible in a regulated conversation. It is worth slowing down.

**Every concept and every arrow carries two dates, not one.**

### Clock 1 · Valid time — *when was this true in the business?*

The SLA policy changed on 1 April. So:

- SLA Policy v1: valid **until 31 March**
- SLA Policy v2: valid **from 1 April**

If someone asks about a March ticket, the graph must use v1. Not because of when the file was uploaded — because of when the policy was *in force*.

### Clock 2 · Record time — *when did the platform learn it?*

The new policy was actually loaded into the platform on 12 April, backdated to the 1st. So:

- SLA Policy v2: **valid from** 1 April, but **recorded on** 12 April

### Why you need both

Two genuinely different questions:

> **"What was the SLA target on 20 March?"**
> Answered with **valid time**. Four hours. That is a business question.

> **"What did we believe the SLA target was on 5 April?"**
> Answered with **record time**. Still four hours — because we had not loaded v2 yet. That is an audit question.

The second one is the one that saves you in a dispute. If a customer challenges a breach report published on 5 April, you can prove what the platform knew at the moment it published, not just what turned out to be true later.

### And it does one more job

A published Context Product is *frozen* — its answers must not drift. But the underlying lake keeps being curated every day.

Rather than copying the whole graph at freeze time, the frozen version simply **pins a record-time coordinate**. Every lookup it makes is filtered to *the graph as it was recorded at that instant*. Stewards keep working underneath; the certified version's answers stay exactly where they were.

> **Record time serves the version. Valid time serves the question.** Two clocks, two jobs, both needed.

---

## Part 5 · What OKF is, and why it matters

**OKF — Open Knowledge Format.** It is how a concept is written down.

A concept is a **markdown file**. It has two parts.

**The frontmatter at the top** carries the structured facts a machine reads:

```yaml
---
id: metric-first-response-time
type: Metric
title: First Response Time
owner: priya.sharma@company.com
certification: certified
effective_from: 2026-04-01
grounded_in:
  - source-zendesk-tickets
measures:
  - entity-ticket
governed_by:
  - rule-sla-targets-v2
sensitivity: internal
---
```

**The body underneath** carries the explanation a human reads:

```markdown
# First Response Time

The elapsed time from when a ticket is created to when a **human agent**
first replies. The automated acknowledgement does **not** count.

The clock runs only during business hours for the customer's region.
A ticket created at 6pm Friday and answered at 9:30am Monday has a
first-response time of 30 minutes, not 63 hours.

## Formula
    business_minutes_between(ticket.created_at, first_human_reply.created_at)

## Common mistake
Do not use `first_reply_at` directly from Zendesk — it includes the
auto-acknowledgement and will understate the number by roughly 90%.
```

Plus an `index.md` listing every concept in the lake.

### Why this format is a good decision

**A human can read it.** A support lead can open the file and check the definition is right. No special tool, no database access.

**A machine can parse it.** The frontmatter is structured. The relationships are machine-readable.

**Git can version it.** Every change to a definition is a diff, with an author and a timestamp, reviewable like code.

**And an AI can navigate it without any infrastructure at all** — read `index.md`, pick the relevant concepts, follow their links. This is called **progressive disclosure**, and it is OKF's central idea.

### The elegant bit: the Gateway does exactly the same thing, faster

Here is the insight worth understanding, because it explains why Helix does not need exotic technology.

When you have 200 concepts, an AI can literally read the index and follow the links. That works.

When you have 50,000, it cannot — the index alone will not fit in the context window, and following links one at a time would take five model round-trips and blow the four-second budget.

So the Gateway makes **two substitutions, and nothing more**:

| OKF by hand | What the Gateway does instead |
|---|---|
| Read `index.md` to find relevant concepts | **Search** the concept titles and descriptions |
| The AI follows links one at a time | **The server walks the links** — one database query per hop |

That is all. The principle is identical; only the mechanics scale. And the hand-walked version stays fully supported — a coding agent in VS Code navigates the concepts itself, and an exported bundle is just files on disk that anyone can read.

---

## Part 6 · Building a Context Product — the four stages

Now the main event. We have three sources and no meaning. Here is how a Context Product gets built.

**The sources:**

| System | What it holds |
|---|---|
| **Zendesk** | Tickets, requesters, organisations, agents, ticket SLA policies, satisfaction ratings |
| **Salesforce** | Accounts, contacts, entitlements, contract values, renewal dates |
| **SharePoint** | Support SLA Policy (v1 and v2), Refund Policy, Escalation Matrix, Warranty Terms |

**The critical rule that shapes everything:** the platform never merges these in one blind pass. It runs four stages, and a human decides at stage three.

---

### Stage 1 · EXTRACT — each source keeps to itself

Each source becomes its **own separate mini-ontology**, with its own name prefix. Nothing is compared across sources yet. This is deliberate.

```
zendesk.*        Organization · Requester · Ticket · Agent · SLAPolicy · Satisfaction
salesforce.*     Account · Contact · Entitlement · Opportunity
docs.*           SupportSLAPolicy_v1 · SupportSLAPolicy_v2 · RefundPolicy ·
                 EscalationMatrix · WarrantyTerms
```

At the end of stage 1, `zendesk.Organization` and `salesforce.Account` are **strangers**. The platform has not guessed that they might be the same thing.

**Why hold back?** Because a wrong guess here poisons everything downstream, silently. If the platform quietly decides these are the same and it is wrong for 9% of records, every number built on top is wrong by 9% and nobody will ever find out why.

Also extracted: the source-local joins each system already knows about — Zendesk knows a Ticket belongs to an Organization. Those are safe because they come from the system itself, not from a guess.

---

### Stage 2 · RECONCILE — the agent finds the overlaps and proposes

Now the **Reconciliation Agent** compares the mini-ontologies. It uses four kinds of evidence:

1. **Name similarity** — `Organization` and `Account` are semantically close
2. **Schema shape** — both have a name, a domain, a created date, an owner
3. **Value overlap** — it samples actual values and measures how much they intersect
4. **Observed joins** — if someone has historically written queries joining these, that is strong evidence

And it produces **proposals with evidence and a confidence score**. It **never merges anything on its own.**

Here is what it finds:

| # | Proposal | Type of conflict | Evidence |
|---|---|---|---|
| 1 | `zendesk.Organization` **is the same as** `salesforce.Account` | **Identity** | Email domain matches on 91% of records; company name matches after normalisation on 88% |
| 2 | Customer tier held in **both** systems | **Overlap** | Zendesk org tag vs Salesforce `Account.Tier`. They **disagree on 7%** |
| 3 | `zendesk.Status` vs `salesforce.Status` | **Semantic collision** | Both called "Status". Zendesk: New/Open/Pending/Solved/Closed. Salesforce: Prospect/Active/Churned. **Completely different meanings** |
| 4 | `zendesk.Requester` vs `salesforce.Contact` | **Synonymy** | Same real-world thing, different names |
| 5 | Priority encodings differ | **Format conflict** | Zendesk P1/P2/P3/P4 vs Escalation Matrix High/Medium/Low — and there are four levels on one side, three on the other |
| 6 | 340 Zendesk organisations with **no** Salesforce account | **Drift** | Almost certainly self-serve signups who never became CRM accounts |

Look at proposal 3 closely, because it shows something people miss. Here the agent's job is **not** to merge. It is to *stop* a merge. Two fields called "Status" that mean entirely different things must stay separate and clearly named — `TicketStatus` and `AccountStatus`. A naive system matching on column names would collapse them and produce nonsense forever.

---

### Stage 3 · MEDIATE — a human decides, every time

The proposals arrive in front of a person — in the Autopilot conversation, and in the Atlas review queue. Nothing proceeds until they are answered.

Here is Priya, the support operations lead, working through them:

**Proposal 1 — identity.** *Approved.* One canonical `Customer` entity now bridges both systems. But the underlying `zendesk.Organization` and `salesforce.Account` **survive underneath as grounding** — so "which system said this?" stays answerable forever.

**Proposal 2 — the tier disagreement.** This is the interesting one. Priya cannot just pick a winner arbitrarily; she has to think about *which system is actually in charge of this fact*.

> Salesforce is where contracts are signed. Tier follows the contract. **Salesforce is the source of truth for customer tier.**

She records this as an `authoritative_for` arrow. Two consequences follow automatically:

- Every future answer about tier reads Salesforce, not Zendesk.
- **Pulse now runs a drift check.** When the two systems disagree in future, that is not silently resolved — it becomes a data-quality item for a human. A disagreement is a signal, not a coin flip.

**Proposal 3 — the status collision.** *Kept separate.* Renamed to `TicketStatus` and `AccountStatus`. Priya adds a note explaining why, so nobody re-proposes the merge in six months.

**Proposal 4 — synonym.** *Approved.* Canonical `Contact`.

**Proposal 5 — priority mapping.** Approved, with a genuine judgement call: Zendesk P1 and P2 both map to "High" in the Escalation Matrix, because the matrix was written before the fourth priority level was added. Priya records the mapping *and* flags that the Escalation Matrix needs updating.

**Proposal 6 — the 340 orphans.** **Parked, not guessed.** They go to a data-quality queue. Somebody in Revenue Ops needs to decide whether self-serve users count as customers for SLA purposes. Until they decide, the platform does not pretend to know.

> **The rule that runs through all of this: the agent proposes, the human disposes, and anything unresolved is parked rather than guessed.** That single discipline is why the resulting numbers can be defended.

---

### Stage 4 · UNIFY — the canonical layer emerges

Now the approved decisions become real structure. Canonical entities appear **above** the source namespaces:

```
                        Customer                    ← canonical
                       /        \
        zendesk.Organization   salesforce.Account   ← still there, as grounding
```

The full canonical set for this lake:

`Customer` · `Contact` · `Ticket` · `Agent` · `Entitlement` · `SLA Target` · `Escalation` · `Satisfaction Rating`

And three properties fall out of having done it this way:

**Provenance forever.** Every canonical fact can be traced to the system that supplied it.

**Lakes grow, they are never rebuilt.** Add a fourth source next year — say, a live-chat tool — and it becomes a fourth mini-ontology, reconciled against what already exists, mediated, unified. The existing graph is not disturbed.

**Disagreements become visible.** The `authoritative_for` decisions are now monitored. Drift surfaces as work, not as silent error.

---

## Part 7 · Meaning attaches to the canonical layer

The structure exists. Now the actual meaning gets built on top of it. This is where the value is.

### Floor 1 · Glossary — the words people argue about

| Term | The definition, with the nuance that matters |
|---|---|
| **Enterprise customer** | Salesforce tier = Enterprise **or** annual contract value ≥ ₹50 lakh. *Tier alone misses 11% of the customers Finance counts as enterprise.* |
| **First response time** | Creation to first **human** reply, in **business hours** for the customer's region. The auto-acknowledgement does not count. |
| **Business hours** | 9am–6pm local to the customer's region, excluding that region's public holidays. Computed via the calendar tool — never by a model. |
| **Resolution time** | Creation to `Solved`. **Not** to `Closed` — closure is automatic after four days and would inflate the number. |
| **Reopened ticket** | A ticket returning from `Solved` to `Open`. Counts against first-time-fix, not against first response. |
| **Breach** | First response exceeded the SLA target **that was in force on the ticket's creation date**. |

Look at how much genuine business knowledge is in that table. None of it is in any database. It lives in people's heads, and gets re-derived — differently — by every new dashboard.

### Floor 2 · Business rules — with their sources

| Rule | Content | Grounded in |
|---|---|---|
| **SLA targets v2** | Enterprise: first response 2h, resolution 8h · Business: 4h / 24h · Standard: 8h / 72h | Support SLA Policy v2, §2 — **effective 1 April** |
| **SLA targets v1** | Enterprise: 4h / 12h · Business: 8h / 48h · Standard: 24h / 5 days | Support SLA Policy v1 — **until 31 March** |
| **Escalation** | P1 escalates to the duty manager after 1 hour without response, regardless of tier | Escalation Matrix §3 |
| **Refund eligibility** | Full refund within 30 days; pro-rata to 90 days; none after, unless an SLA breach is proven | Refund Policy §4 |

Note the two SLA rules coexisting, each with its dates. Neither is deleted. `v2 supersedes v1` is an arrow, and the dates decide which one applies to any given question.

### Floor 3 · Metrics — the actual formulas

**First Response Time** = `business_minutes(ticket.created_at → first_human_reply.created_at)`, excluding auto-replies, using the customer's regional calendar.

**Breach rate** = `tickets breaching the SLA in force at creation ÷ total tickets`, by tier.

**Backlog** = tickets not `Solved`, aged into buckets.

**First-time-fix rate** = `1 − (reopened ÷ solved)`.

### And then the graph catches something

The inference layer runs and proposes a `contradicts` arrow:

> **Escalation Matrix §3** says a P1 escalates after **1 hour** without response.
> **SLA Policy v2 §2** says an enterprise first response target is **2 hours**.

So a P1 ticket from an enterprise customer, answered in 90 minutes, is simultaneously **within SLA** and **an escalation failure**. Two policies, written by two teams, quietly disagreeing.

This proposal lands in Priya's review queue. In a normal company, this inconsistency surfaces during a customer escalation review, months later, in the worst possible circumstances.

> **The graph does not just store meaning. It patrols it.**

---

## Part 8 · The question, answered end to end

Back to where we started. A support manager asks the copilot:

> *"What was our first-response time for enterprise customers last month, and did we breach any SLAs?"*

Here is exactly what happens.

**1 · The door.** The Gateway checks who is asking, what they are allowed to see, and switches on masking for anything they may not see.

**2 · Seed.** One search across the concepts lands on `First Response Time`, `Enterprise Customer` and `SLA Targets`.

**3 · Walk.** The server follows the arrows out from those concepts — two hops. Physically this is two indexed database queries. It picks up: the `Ticket` entity, the `Customer` entity, the business-hours calendar tool, the escalation rule, and — critically — **both** SLA policy versions.

**4 · Pick the right version.** "Last month" is March. The date filter selects **SLA v1** — four hours for enterprise — and excludes v2. This is what stops the answer being silently wrong.

**5 · Fetch the live numbers.** No ticket data is stored in the graph. The `grounded_in` arrows say where it lives, and a governed, read-only query runs against Zendesk and Salesforce **in place**. Customer tier comes from Salesforce, because that was Priya's stage-3 decision. Business-hours arithmetic is done by the calendar tool, not by the model.

**6 · Answer, cite, record.** One model call assembles the answer from about eight whole concepts — not fifty shredded text fragments:

> **"Average first response for enterprise customers in March was 3 hours 12 minutes, against a 4-hour target under SLA Policy v1 (in force until 31 March). 6 of 214 enterprise tickets breached. Note: 3 of those 6 were also escalation failures under Escalation Matrix §3, which requires escalation after 1 hour for P1 — this policy conflicts with the SLA target and is under review."**
>
> *Sources: First Response Time (metric, certified) · SLA Policy v1 §2 · Escalation Matrix §3 · Enterprise Customer (glossary) · live data from Zendesk and Salesforce*

And every part of that is recorded permanently — the question, the definitions used, the query that ran, the citations, who asked.

### The two things flat document-search could never do

**It could never fetch the tier.** That is a database row. Searching documents will never find it.

**It could never pick v1 over v2.** That choice is *structural* — it comes from a `supersedes` arrow and a date comparison. It is not a similarity signal. A search engine looking for text similar to the question would find both policies and blend them, producing "4 or 2 hours" — which is worse than no answer.

---

## Part 9 · The invariant that makes it trustworthy

One rule deserves to be stated on its own, because it is the difference between a system that is usually right and one you can rely on.

> **Any rule attached to a concept in play is ALWAYS included in the context. It is never ranked out by similarity, budget, or top-k.**

Why this matters: **rules that must veto an answer rarely share vocabulary with the question.**

Ask *"can we refund this customer?"* and the rule that must be applied is *"no refunds after 90 days without a proven SLA breach."* A similarity search ranks that low — it shares almost no words with the question. So a normal retrieval system drops it, and the model gives a confident, wrong, unqualified yes.

In Helix, the refund rule is attached to the Refund concept by a `governs` arrow. Attachment — not similarity — is its route into the context. It cannot be ranked out.

The same protection extends to **Skills** — packaged expert reasoning attached to an entity or metric. Diagnostic know-how is exactly the low-similarity, high-value content that flat search discards.

And it is written as a **testable invariant**, not an aspiration: every evaluation run checks *was every attached rule present in the context that produced this answer?*

---

## Part 10 · Where the Autopilot fits

Everything above describes what the graph *is*. The Autopilot is how it gets **built** and how it gets **better**.

The important thing to understand first: **the Autopilot never acts on its own authority.** It holds exactly the permissions of the person using it, and no more. It prepares; a human approves. Every action it takes is signed with both names — "Priya (via Autopilot)" — in the version history, in the permanent record, and in the review queue. An AI-made edit is never anonymous.

### Job 1 · Building the first draft — Brief → Plan → Approve → Execute

The old way of doing this is a black-box button: pick your sources, press "transform", then spend six weeks fixing what the machine guessed.

The Autopilot inverts the order.

**Brief.** Priya types, in plain English:

> *"This lake is customer support for our India and SEA regions. Enterprise means the Salesforce tier or contract value over ₹50 lakh. Business hours are 9 to 6 local. Anything with customer contact details is confidential."*

She drags in the three policy documents and a spreadsheet of the SLA targets.

**Plan.** The Autopilot reads the documents, inspects the actual source systems, and comes back — **not with a finished lake**, but with a plan and a set of sharp questions:

> *Zendesk organisations and Salesforce accounts overlap on 91% of email domains — shall I treat them as the same customer?*
>
> *Tier is held in both systems and they disagree on 7%. Which one is in charge?*
>
> *Both systems have a field called "Status" and they mean different things. I will keep them separate unless you tell me otherwise.*
>
> *340 Zendesk organisations have no Salesforce match. I will park these rather than guess.*
>
> *I will not attempt to reconcile the priority scales — Zendesk has four levels and your Escalation Matrix has three. That needs a human decision.*

That last line matters as much as the rest. **A good plan says what it will not do.**

The plan is a **reviewable document**, not a chat transcript. Priya can read it, edit it, and approve it. It is versioned. It can be diffed.

**Approve.** She adjusts two things and approves.

**Execute.** The build runs *against the approved plan*, narrating what it is doing. Where the plan could not settle something — usually because the answer only becomes visible once the data is actually read — execution **pauses at a mediation checkpoint** and asks.

### Job 2 · The conversation that never closes

Three months later, the company adds a live-chat channel.

Priya does not start a new project. She types into the **same thread**:

> *"We've added Intercom for live chat. Chats should count towards first response the same way tickets do."*

The Autopilot proposes: a fourth mini-ontology, reconciliation against the existing graph, a revised First Response Time definition that spans both channels, and a warning that **historical comparisons will break** unless the metric is versioned. It offers to version it.

The graph grows. It is not rebuilt.

### Job 3 · Making the meaning better over time

This is the part that compounds, and it runs on a rule that never bends:

> **A signal is never an edit.**

Signals arrive constantly, and most need nobody to report them:

- A concept retrieved a thousand times but never actually cited in an answer — **dead weight**
- A cluster of questions the lake cannot answer — **a coverage gap nobody thought to report**
- Nine people thumbs-down the same answer — **something is wrong**
- A citation that no longer resolves — **a broken link**
- Two rules that disagree — **a contradiction**

The Autopilot gathers these into **ranked, evidenced proposals**. A human decides which to pursue. The chosen fix becomes an ordinary edit, rides the ordinary gates — Dev, Test, Prod, with an evaluation certificate and someone who is not the author approving it.

**And then the step most systems skip: it is measured.**

Two weeks later, did the thumbs-down rate actually fall? If yes, the change is kept. If no, it is **automatically reverted**, and the pattern that generated it is suppressed so the loop stops re-proposing the same failed idea.

> The platform does not teach the model. It teaches the **meaning** — and it proves every improvement or takes it back.

### What the Autopilot may never do

| It can | It cannot |
|---|---|
| Read your sources and propose structure | Merge two entities on its own |
| Draft definitions and rules | Approve its own work |
| Propose that two rules contradict | Resolve the contradiction |
| Prepare a release | Publish a release |
| Suggest an improvement | Apply it without measurement |

---

## Part 11 · Why it runs on ordinary PostgreSQL

A fair question: if this is a graph, why not a graph database?

**Because the graph is two tables, and the questions are shallow.**

A graph engine like Neo4j earns its keep on **deep, unbounded** traversals — fraud rings ten hops across millions of nodes, where you do not know the shape of the answer in advance.

Helix's questions resolve in **two or three hops by design**, because stewards curated the links deliberately. And a shallow, bounded hop is just an indexed database lookup.

Recall what the whole traversal in Part 8 actually was:

```sql
SELECT * FROM edges WHERE from_id IN (205, 101);   -- hop 1
SELECT * FROM edges WHERE from_id IN (...);        -- hop 2
```

Two queries. Plus a date filter for the version choice, and a similarity search for the seed — which uses `pgvector`, in the same database. **No second store, no new operational burden.**

And because every consumer goes through one internal Graph API rather than touching the tables directly, if measurements ever show this straining, the engine can be swapped underneath without anything else changing. That is a decision made on evidence, later — not on fashion, now.

---

## Part 12 · The same machinery, on a harder domain

Everything above used customer support because it is easy to follow. The pattern is identical on much harder ground. Briefly, HR:

**Sources.** Workday · a payroll interface database · nine HR policy documents on SharePoint.

**Stage 2 finds:** Workday `Worker` matches payroll `EMP_MASTER` on 97% of rows via a padded ID rule. Grade is held in **both** and 3.1% disagree. Basic pay is in both — but they mean different things: Workday holds *intended* compensation, the payroll register holds *actually paid*. Status codes differ, and payroll has a code — `AB`, absconding — that Workday cannot express at all.

**Stage 3, the human decides:** Workday owns grade and status. **The payroll register owns amounts actually paid** — so every settlement calculation must use it. `AB` becomes a governed *Absconding* state, a real Indian-HR concept the global system had no room for. Forty-one payroll records with no Workday match are **parked**, not guessed.

**The meaning that attaches** is where the real value sits: *attrition means voluntary exits only* — conflating it with total turnover misstates the number by 20–30%. *CTC is not take-home.* *Notice period is 60 days for G6 and above, and buyout is computed on basic, not gross* — and companies genuinely differ on that, so it must be explicit.

**And the graph catches a real contradiction:** the Leave Policy encashes earned leave on **basic**; the Full & Final SOP, written two years earlier by a different team, computes it on **gross**. In most companies this surfaces when a departing employee disputes their settlement. Here it lands in a reviewer's queue before anyone leaves.

Same four stages. Same typed arrows. Same two clocks. Same rule that the machine proposes and the human disposes.

---

## The whole thing in ten lines

1. **Data** is rows. **Meaning** is what they signify. The gap between them is where AI projects fail.
2. **Semantics** = meaning, as opposed to names. Two columns with the same name can mean different things; two with different names can mean the same thing.
3. **Ontology** = the agreed kinds of things in your business, and the grammar of how they may relate.
4. **The graph** is dots (concepts) and arrows (typed relationships) — physically two PostgreSQL tables.
5. **The arrows are the product.** Typed relationships give lineage, correct joins, blast radius, version choice and contradiction detection. Untyped links give none of it.
6. **Two clocks.** Valid time answers *what was true then*. Record time answers *what did we believe then*. You need both.
7. **OKF** writes each concept as a markdown file — human-readable, machine-parseable, git-versioned. The Gateway industrialises the same navigation.
8. **Four stages build a lake:** extract each source separately, reconcile with evidence, **a human mediates**, then unify — with the source layer preserved underneath forever.
9. **The Autopilot proposes; it never decides.** It drafts a reviewable plan, asks sharp questions, states what it will not do, and signs every action with a human's name.
10. **A signal is never an edit.** Improvements are proposed, human-approved, promoted through gates, and then *measured* — kept only if they actually helped, reverted if they did not.

---

*This document explains the concepts. The engineering tasks that build them are in the implementation plan; the architecture that runs them is in the deck.*
