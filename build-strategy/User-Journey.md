# User Journey — How a Person Actually Uses the Combined Platform

**This document answers four questions in plain language: when someone signs in, how do they end up in the right product; which screens do the two products share and which belong to only one; what infrastructure is shared and what is kept apart; and what lives in which database. It answers them by following named people through real working days — Priya setting up a new part of the business, Rahul adding her four developers, Aman building an agent in the morning and a Context Lake in the afternoon, and finally Aman dragging a "Query Context Lake" node onto his agent canvas, which is the whole point of building two products that know about each other. There is one login page, one directory of people, one approval inbox and one catalogue of models. There are two products, **one database** and one Azure server — the client has ruled that the three products share a single PostgreSQL database, distinguished by table-name prefixes rather than by database boundaries, and §5 and §6 have been rewritten to that ruling. Where something is genuinely done twice, this document says so rather than glossing over it — after the single-database ruling there is exactly **one** such place, and it is explained. The governing technical document is [07 · The Target Architecture](07_Platform_Control_Plane.md); where this document simplifies, 07 has the precise version.**

---

## 1 · The one-screen summary

```
                            ┌─────────────────────────┐
                            │   ONE LOGIN PAGE        │
                            │   pwc sign-in (Entra)   │
                            └───────────┬─────────────┘
                                        │
                        ┌───────────────▼────────────────┐
                        │  PLATFORM CONTROL PLANE        │
                        │  Who are you?                  │
                        │  Which organisation?           │
                        │  Which workspaces?             │
                        │  What are you allowed to do?   │
                        │  Which products did you buy?   │
                        └───────────────┬────────────────┘
                                        │
              ┌─────────────────────────┼─────────────────────────┐
              │                         │                         │
       entitled to BOTH          entitled to ONE           entitled to NONE
              │                         │                         │
    ┌─────────▼─────────┐     ┌─────────▼─────────┐     ┌─────────▼─────────┐
    │  PRODUCT PICKER   │     │  straight into    │     │  "no access yet"  │
    │  two cards        │     │  that product     │     │  + who to contact │
    └────┬─────────┬────┘     └───────────────────┘     └───────────────────┘
         │         │
   /agentcore   /helix          ← switching later is a dropdown in the
    (agents)    (context)          top bar. No second sign-in, ever.
         │         │
         └────┬────┘
              │
      /platform  ← the SHARED admin and catalogue screens.
                   Same screens, same data, whichever product you are in.
```

**Routing, in three lines.** Everyone lands on the same login page and signs in with their normal PwC account. The control plane looks the person up once and returns three things: who they are, which workspaces they belong to, and which products their organisation has bought. The shell then sends them to the only product they are entitled to, or shows a two-card picker if they have both.

**Screens, in three lines.** Roughly a dozen screens are *shared* — the catalogue screens (Models, MCP Servers, Connections, Guardrails), the administration screens (Users, Access, Workspaces, Approvals, Quotas, Secrets, Audit), and the "My Work" inbox. Everything to do with building and running an agent is AgentCore-only. Everything to do with Context Lakes, ontologies, promotion pipelines and the Gateway is Helix-only.

**Infrastructure, in three lines.** One Azure PostgreSQL Flexible Server, one Redis, one Blob Storage account, one web front door, one Grafana. Inside most of those, the two products keep their own compartment: their own key prefix, their own container, their own URL path. The database is now the exception, and deliberately so: the client has ruled one shared database, with the compartment drawn by table-name prefix and by database privileges rather than by a database boundary. §5.3 states what that costs.

**Database, in three lines.** **One** database on that one server, and it is the existing production one, named `agentcore`. Inside it, three sets of tables that never overlap: AgentCore keeps the 69 table names it has today, unprefixed; every new control-plane table is named `platform_…`; every Helix table is named `helix_…`. Identity, workspaces, approvals, secrets and the governance record of every catalogue item are the `platform_` tables; agents, flows and canvases are AgentCore's; Context Lakes, concepts and ontologies are the `helix_` tables. Writes still cross only through one API — but reads may now be a plain SQL join, which is what makes §6.4 much simpler than it used to be.

---

## 2 · The login journey, step by step

### 2.1 What the person does

There is **one** login page. It carries the PwC lockup and a single "Sign in with your PwC account" button. Below it, for a small number of break-glass operators only, there is a username and password box — that exists for the day the control plane is unavailable, and §8 explains why.

Priya opens the platform URL. She clicks sign in. Her browser bounces to Microsoft Entra, which is PwC's corporate directory. If she is already signed in to Entra on that machine — which she usually is — she sees a consent-free flash and comes straight back. If not, she types her corporate email and password and completes multi-factor authentication exactly as she does for Outlook.

She never types a password into our product. That is the point of using Entra.

### 2.2 What happens behind the scenes

Four things happen between her click and her first screen.

**One — Entra proves who she is.** Entra hands back a signed token that says "this is priya.sharma@pwc.com, and her Entra object id is `<a stable identifier>`". That token proves identity and nothing else. It says nothing about organisations, workspaces or permissions.

**Two — the control plane resolves who she is *here*.** The shell passes that Entra token to the Platform Control Plane. The control plane looks up the person by Entra object id and finds her *organisation identity* — the row that says "in the organisation PwC, this human is Priya, status active". One human can hold an identity in more than one organisation; the same human is one `person` record with one or more `org_identity` records hanging off it.

**Three — the control plane works out what she may do.** It reads her *role bindings*. A binding is a small sentence: "Priya holds the role `super_admin` at the scope `org.pwc`". Scopes are a tree — organisation, then domain, then workspace — so a binding made high up applies to everything beneath it, and a binding made low down applies only there. Breadth comes from binding higher, not from collecting more roles.

**Four — the control plane issues the session token.** It mints one signed token containing her subject id, her organisation, her scope, and a small number called `cap_epoch` — a counter that changes whenever her permissions change. That token is what both products accept. The cookies are named `access_token_ag` and `refresh_token_ag` and are set on the single origin with no domain attribute, which is a slightly technical way of saying: one website, one session, and moving between products does not require a new one.

`cap_epoch` deserves one sentence in plain words, because it is the reason the platform stays fast and stays up. Because the number travels *inside the token*, each product can check "does this person have permission to press this button?" entirely from memory, with no call to the control plane at all. And because the number changes the moment Rahul revokes someone's access, the old cached answer is invalidated by construction rather than by anyone remembering to clear a cache.

### 2.3 What she sees next

The control plane also returns her **entitlements** — which products her organisation has bought and are currently live. Three outcomes:

| Situation | What she sees |
|---|---|
| Entitled to **both** products | A two-card picker: "Agent Builder" and "Context Helix". She picks one. The shell remembers her choice for next time. |
| Entitled to **one** product | No picker at all. She lands directly on that product's home screen. The other product's name appears nowhere — not greyed out, not disabled, **absent**. Existence never leaks. |
| Entitled to **none** | A short, polite page: "Your account is active but no product has been assigned to you yet", with the name of her workspace admin and a request button. Not an error, not a 403, not a blank screen. |

The rule that a product a tenant has not bought is *omitted rather than greyed* matters commercially as well as aesthetically. A Helix-only customer must never be able to deduce from our user interface that an agent product exists.

### 2.4 Switching products later, without signing in again

Once she is inside a product, the top bar carries a product dropdown next to the organisation selector. Choosing the other product changes the URL from `/agentcore/...` to `/helix/...` and re-renders the page. It does **not** sign her out, does not ask for a password, and does not go back to Entra. Both products sit on one origin and honour the same session cookie, so the switch costs one page transition.

The switcher already has a home in AgentCore's header today: there is an empty placeholder component rendered in the app header, sitting behind a feature flag that is currently off. Implementing that placeholder and turning the flag on is how the switcher arrives, without rewriting AgentCore's chrome.

*Footnote for the technically minded: the shell is path-mounted, not host-mounted — `/`, `/agentcore`, `/helix`, `/platform`, `/ops`. The alternative, giving each product its own hostname, would have made shared sessions much harder. See 07 §7.1.*

---

## 3 · Five named scenarios

### 3.1 Priya, Super Admin, day one

Priya has just been made responsible for a new engagement. She needs a place for it to live and someone to run it.

She signs in. She is entitled to both products, so she gets the picker; she picks either one, because what she is about to do lives in the shared Administration section and looks identical from both sides. She opens **Administration → Workspaces**.

She clicks **New workspace**. She types the name `PwC-HC1-Ext`, chooses where it sits in the tree (directly under the `PwC` organisation), and picks Rahul from the people directory as its Workspace Admin. She saves. It takes about forty seconds.

Three things are now true, and all three matter.

**She did it once.** There is no second form in a second product. The workspace was created in the control plane, which is the single writer for workspaces, and the control plane immediately pushed a copy into each product's own tables. AgentCore sees a department called `PwC-HC1-Ext`; Helix sees a workspace called `PwC-HC1-Ext`; they are the same object with the same identifier.

**Rahul's authority is a binding, not a column.** In today's AgentCore a department has exactly one admin, stored as a single mandatory field. Under the target design, "Rahul administers this workspace" is a *role binding* — which means the workspace can have two admins during a handover, or briefly none during a reorganisation, without the database refusing to save.

**This capability did not exist before.** This is worth being blunt about, because it is easy to assume the control plane is *replacing* something. It is not. **AgentCore has no Departments screen and no Organizations screen at all.** In its route table, departments and organisations appear only as filter dropdowns inside the admin page; departments come into existence today as a side effect of creating a user, and the only department API endpoint is a delete. The Workspaces screen is a capability being *added*, not taken away.

### 3.2 Rahul, Workspace Admin: adding four developers — and the one honest caveat

Rahul signs in the next morning. He opens **Administration → Users**, clicks **Invite**, and adds four people: Aman, Meera, Sunil and Kavita. For each he picks the workspace `PwC-HC1-Ext` and the role `creator` — what AgentCore has historically called `developer`.

He does this once. All four appear immediately in both products. Their identity, their email, their workspace membership and their AgentCore authority carry across with zero re-entry. This is exactly what the client asked for and it is genuinely delivered.

**Now the honest part.** Being a `creator` in AgentCore means "you may build and run agents here". It does **not**, by itself, mean "you may create a Context Lake and publish a Context Product in Helix". Helix's own vocabulary separates those responsibilities into distinct named roles — `context_engineer`, `product_owner`, `data_steward` — because governing meaning is a different job from building a workflow, and the whole premise of Helix is that those two jobs have different accountability.

So there is a second grant. If we stopped there, the client's sentence — *added once, honoured twice* — would be true for identity and false for authority, and someone would have to grant Helix rights person by person, forever.

**Binding templates are how that is fixed.** Rahul opens the workspace once and sets a rule in plain language:

> *In this workspace, anyone added as an AgentCore creator is also a Helix `creator` and `context_engineer` at this scope.*

He approves it once, and it is recorded in the audit trail and comes up for recertification on a schedule. From that moment, every person he adds to `PwC-HC1-Ext` — the four today and the fourteenth next quarter — receives both sets of authority automatically as they are created.

The accurate sentence for the client, and the one worth using in a room, is this: **identity and workspace membership carry over with zero re-entry; product-specific authority is granted once per workspace by template, rather than once per person.** That is one extra act in the entire life of a workspace, not one per hire — and it is deliberate, because silently granting governance authority to everyone who can drag a node onto a canvas would be a control failure, not a convenience.

*Footnote: today AgentCore's `super_admin` and `department_admin` hold identical 47-key permission lists, which means AgentCore genuinely cannot tell those two roles apart by permission. Scoped bindings are what finally allow it to. See 07 §3.1.*

*Second footnote, stated as risk rather than as fact: the definitive table of "which role may perform which action" — every `(product, role, action)` triple — has not yet been published as a reviewed artefact. Until it is, statements of the form "a creator can do X" are claims rather than proofs. This is open item A in 07 §10 and decision D21.*

### 3.3 Aman, developer: an agent in the morning, a Context Lake in the afternoon

Aman signs in at nine. He is entitled to both products and his last choice was AgentCore, so the shell takes him straight there.

**Morning.** He opens the agent canvas and builds an invoice-triage flow: an input node, an extraction step, a Registry Model node, a conditional router, a human approval step. When he opens the model dropdown on the Registry Model node, he sees the models his organisation has approved, including Claude Opus 4.7, which Priya onboarded a fortnight ago. He never onboarded a model, never pasted an API key, never asked anyone for a credential. He picks the model, tests the flow in the Playground, and requests publication to UAT. That request lands in Rahul's inbox.

**Lunch.** Aman clicks the product dropdown in the top bar and chooses Context Helix. The page changes. He is not asked to sign in. His organisation, his workspace, his name in the corner and his approval inbox are all the same. The chrome is 48 pixels tall in both products because it is literally the same component.

**Afternoon.** In Helix he opens **Context Lakes → New Lake** and creates `HC1-Finance-Context`. He can do this because the `context_engineer` binding arrived automatically from Rahul's template — he did not have to ask for it and Rahul did not have to grant it to him individually. He connects it to the finance database using a Connection that already exists in the shared catalogue, imports a first set of concepts, and drafts a business rule about matching tolerances.

When he needs a model for Helix's answer-synthesis step, he opens the model picker and sees **the same Claude Opus 4.7**. Not a copy, not a lookalike, not a re-onboarded twin — the same governed catalogue entry, with the same identifier, the same approval history and the same retention classification.

At six o'clock Aman has used one login, one workspace, one model and two products. The only thing that changed between morning and afternoon was the URL path.

### 3.4 Priya onboards Claude Opus 4.7 — one form, one approval, and the honest count of decisions

Anthropic releases a new model. Priya opens **Catalogue → Models → Add** from whichever product she happens to be in.

She fills in one form:

- Display name: `Claude Opus 4.7`
- Model id: `claude-opus-4-7`
- Family: `claude-opus`
- Kind: generation
- Regions: she multi-selects the regions the organisation has provisioned
- Credential: she pastes the API key, which goes straight into the secret store and is never shown again
- Retention: she selects the data-retention class and attaches the contract evidence
- Availability: she ticks "request UAT and PROD together"

She presses **Submit**. One approval request goes to Rahul. He reads it, sees the whole payload on one screen, and clicks **Approve**. From Priya's point of view and from Rahul's, this was one form and one click.

**Now the honest count.** That single approval request contains **three or four separate recorded decisions**, and they are recorded separately because three or four genuinely different things were decided:

| Decision | Why it cannot be merged away |
|---|---|
| **Onboard the model** — this SKU, from this provider, at these regions, may be used in this organisation | The core decision. |
| **Retention attestation** — the contract with Anthropic carries zero-retention and no-training terms, so this endpoint may receive prompts that contain business content | This is a **contract fact, not a technical fact**. No system anywhere can derive it by inspecting an endpoint; someone has to have read the contract and be accountable for saying so. It carries legal consequence. |
| **Promote to PROD in AgentCore** — AgentCore's own environment promotion | AgentCore already treats UAT→PROD as an approval-gated act that also deactivates the row while pending. The design does not remove that; it folds the request into the same form. |
| **Raise visibility to the whole organisation** *(only if she does)* | Making a model visible beyond the creating workspace already triggers a super-admin approval in AgentCore today. If Priya leaves visibility at her own workspace — the default — this fourth decision does not arise. |

The user experience is one screen and one click. The ledger records three or four decisions, because that is what actually happened, and an audit six months later must be able to see each one with its own reason code and its own approver.

Two consequences worth stating so nobody is surprised:

**Nothing blocks if the retention attestation is not there.** If the organisation has not yet completed retention attestation for Anthropic, the model still onboards, still appears in both products, and still works. It simply carries a flag saying "not cleared for content-bearing prompts", which constrains Helix immediately and constrains AgentCore not at all — because AgentCore has no content classification today. The model is usable on day one; the flag binds only when Helix tries to route a content-classed prompt at it.

**Aman never sees any of this.** He sees a model in a dropdown. Every one of those decisions was made once, by the two people whose job it is.

*Footnote: what makes "one onboarding, both products" work mechanically is a split between a stable model **group** — the thing a saved agent flow points at, forever — and one or more **endpoints** beneath it, which are the region- and snapshot-specific physical rows. Pinning to a dated snapshot later, or adding a European region next year, changes an endpoint and never the group, so no saved AgentCore flow is disturbed. 07 §5.1 has the schema.*

### 3.5 Aman drags "Query Context Lake" onto his canvas — this is the payoff

Three weeks later, Aman's invoice-triage agent is running in production. It works, but it has a problem that nobody has named yet.

Buried inside the canvas, in the conditional router and the human-approval node, is a small table of business rules: *if the variance is within ±2%, pass it straight through; otherwise send it to a human*. That table is a JSON blob inside the saved flow. It has no version other than "whoever saved the flow last". It has no approval. It has no test. It has no diff. Nobody outside the engineering team can read it, and nobody can prove when it changed. Every PwC client's delegation-of-authority thresholds and matching tolerances are sitting in exactly that shape today, inside somebody's canvas.

That is precisely the problem Helix exists to solve — and it is sitting inside the other product.

**So Aman opens his flow and does three things.**

He drags a **Query Context Lake** node onto the canvas. Its Context Product selector is a dropdown populated from the grants his agent holds — not a free-text box, so he cannot point it at something he is not entitled to read. He picks `HC1-Finance-Context v3`.

He drags a **Governed Decision** node next to it. This node asks the Context Lake the question the router used to answer by itself, and returns four grouped outputs — straight-through, verify, approve, reject — each carrying the action, the chain of authority behind it, and an evaluation trace that cites the governing rule *by name and version*.

He opens the human-approval node and changes its trigger mode to **Governed (Helix)**. The business-rules table on that node goes empty and disappears.

**An empty business-rules table is the cleanest possible demonstration of what these two products are for, and it should be the demo.** The rule did not vanish; it moved somewhere it can be governed.

The first time this agent asks Helix for anything, it does so as a registered consumer with its own grant, and that first grant needs approval — routed through the same inbox Rahul already uses for everything else. At run time the node authenticates as the agent, never as Aman, using a short-lived token.

**And now the part that sells the whole platform.** A month later the finance policy changes: the tolerance moves from ±2% to ±1.5%. Meera, the data steward, edits the rule in Helix. She promotes it Dev → Test → Prod through Helix's gates, where an evaluation suite runs against it and a reviewer approves it.

The next invoice the agent processes behaves differently.

Nobody redeployed AgentCore. Nobody opened the canvas. Nobody edited a JSON blob. There is a full audit trail showing who changed the rule, who reviewed it, what the tests said, and exactly which invoices were decided under which version. **That is the product thesis, and it is testable as a single acceptance test.**

*Footnote, stated honestly: this seam is not free of unknowns. Five of the roughly nine Gateway permission scopes it needs have not been named yet; a field used to join a Helix ledger entry to an AgentCore trace does not exist in the Helix schema and must be added; and one transport mode plus its authentication needs to be added to AgentCore's MCP session manager. These are named as gate blockers in 07 §7.5 and §11 (Gate 9), not hidden.*

---

## 4 · Which screens are common, which are unique

This is the section the client asked for directly. Three tables.

### 4.1 Screens served by the control plane, seen identically in both products

These render from one code package and are spliced into whichever product the user currently has open, so they look and behave the same on both sides and there is exactly one implementation.

| Screen | What it does | Status against AgentCore today |
|---|---|---|
| **Users** | The people directory: invite, suspend, view identity | **Replaces** AgentCore's admin user list. Same job, better model. |
| **Access** | Role bindings: who holds what role, at which scope, granted by whom, expiring when | **Replaces** AgentCore's Access Control page — which today is hard-restricted to `root` on every route, making everything beneath that gate unreachable code. |
| **Workspaces** | Create, rename, archive and nest workspaces; assign workspace admins | **NET-NEW.** No such screen exists in AgentCore. |
| **Organisations** | Organisation record, region, residency, status | **NET-NEW.** No such screen exists in AgentCore. |
| **Approvals / My Work** | One inbox: AgentCore publish approvals, Helix approvals, recertifications, expiring delegations | **Replaces and merges** AgentCore's approval page and HITL approvals page. Runtime pauses appear in a separate, clearly-labelled band, because a paused workflow is not a governance decision. |
| **Models** | The model catalogue: onboard, approve, pin, decommission | **Replaces** AgentCore's Model Catalogue. |
| **MCP Servers** | The MCP registry: register, probe, review tool manifests | **Replaces** AgentCore's MCP Servers page. |
| **Connections** | Data-source connections: host, port, database, credential reference, test | **Replaces** AgentCore's "Connectors" page — **and is renamed**, see the note below. |
| **Guardrails** | The safety-rail catalogue and its versions | **Replaces** AgentCore's Guardrails page — the safety-rail half of it only, see the note below. |
| **Quotas / Cost Limits** | Rate and spend ceilings and allocations | **Replaces** AgentCore's Cost Limits page, which today has no route guard at all while its menu link is role-gated. |
| **Secrets** | Named secrets, versions, rotation. Material is never displayed | **NET-NEW** as a screen. |
| **Audit** | The tamper-evident record of governed decisions | **Replaces** AgentCore's two narrow audit tables with something hash-chained and append-only. |
| **Session & timeout policy** | Session lifetimes, per organisation | **Replaces** AgentCore's timeout settings, which today has one global setting shared by every tenant. |

**Two naming notes that must not be skipped, because selling them wrongly would be a mis-sale.**

*"Connectors" is a misnomer and the page should be renamed to **Connections**.* AgentCore's connector catalogue carries host, port, database name, username, a password secret reference and an SSL flag, and its providers are PostgreSQL, Oracle, SQL Server, MySQL, Azure Blob, SharePoint and Outlook. It is a **data-source connection registry**, and it is genuinely the same object as Helix's connections table. But Helix splits the concept into three levels — a global driver shelf, a per-organisation adoption of a driver, and the individual connection instance — and AgentCore has only the third. Two of the three levels are net-new, and Context Pulse (change capture, watermarks, sync runs) is not shared at all. **Sell the merge of one level; do not sell whole-page reuse.**

*"Guardrails" is two different objects wearing one word.* The safety-rail catalogue — "may this be said?" — is genuinely shared and its design is already good enough to adopt as-is. The Anti-Pattern Shield, which is Helix's headline guardrail item, is a different thing entirely: it belongs to a Context Lake, and its rules compile from Anti-Pattern concepts in an ontology. AgentCore has no lakes, no ontology and no concepts. **There is zero reuse there and the client must not be told there is.**

### 4.2 Screens unique to AgentCore

These are what an agent-building product is, and none of them moves.

| Screen | What it is |
|---|---|
| Agent builder canvas (`/agent/:id`) | The node editor. The core of the product. |
| Agents list and folders (`/agents`) | Saved flows, organised. |
| Agent Catalogue (`/agent-catalogue`) | Published agents, browsable. |
| Playground (`/playground/:id`) | Chat with an agent, acting as yourself. |
| Orchestrator Chat (`/orchestrator-chat`) | Multi-agent conversation surface. |
| Components (`/components`) | The node/component library. |
| Workflows (`/workflows`) — the screen behind today's `view_control_panel` permission, and the one 07 renames **Agent Runtime** | Running agents and their state. |
| Knowledge Bases (`/knowledge-bases`) | AgentCore's own document stores. |
| Vector DB (`/vector-db`) | Vector store catalogue. |
| Files and Assets (`/files`, `/assets`) | Uploaded files and assets. |
| Packages (`/packages`) | Package management. |
| Release Management (`/release-management`) | **Agent** release. Not to be confused with Helix's 24-screen promotion pipeline — they are two orders of magnitude apart. |
| Evaluation (`/evaluation`) | AgentCore's evaluation surface. |
| Observability Dashboard (`/observability-dashboard`) | AgentCore's own tracing views (Langfuse-backed). |
| Admin dashboard (`/dashboard-admin`) | The default landing page for most roles today. |
| Help & Support, Account (`/help-support`, `/account`) | Standard chrome. |

A note on the **Playground**, because the two products both have one and they are not the same instrument. AgentCore's Playground chats *as you*. Helix's Context Playground acts *as a chosen consumer*, through that consumer's grant, with its masking and row filters applied. Testing as yourself proves nothing about what a consumer will actually see.

### 4.3 Screens unique to Helix

Helix's specified inventory is **223 screens**, of which **183 are net-new**, split by priority as P0 39 · P1 90 · P2 67 · P3 27. The groups, and which are Helix-only:

| Group | Screens | Helix-only? |
|---|---|---|
| A · Shell & Dashboard | 11 | Partly — the shell is shared |
| B · Identity, Access & Approvals | 20 | **No — this is the shared set in §4.1** |
| C · Tenancy & Super Administration | 9 | **No — shared** |
| D · Connect | 11 | Mostly Helix-only (Connections is shared) |
| E · Composer & Autopilot | 8 | **Helix only** |
| F · Context Graph | 14 | **Helix only** |
| G · Context Atlas | 23 | **Helix only** |
| H · Context Pulse | 11 | **Helix only** |
| I · Release, Promotion & Rollback | 24 | **Helix only** |
| J · Gateway, Grants & Consumers | 11 | **Helix only** |
| K · Context Playground | 4 | **Helix only** |
| L · Decision Ledger, Audit & Compliance | 13 | Partly — the ledger spine is shared |
| M · Catalogue Hub | 15 | Partly — Models/MCP/Connections/Guardrails are shared |
| N · Assurance | 9 | **Helix only** |
| O · Platform Operations *(Root only)* | 8 | Separate console, see below |
| P · Marketplace & Ecosystem | 11 | **Helix only** |
| Q · Analytics & Executive View | 7 | **Helix only** |
| R · New Consumer Surfaces | 7 | **Helix only** |
| S · Public, Cross-Cutting & State | 7 | Shared where they are error and empty states |
| **Total** | **223** | |

Group O — **Platform Operations** — is a genuinely separate application mounted at `/ops`, reachable only by platform operators. It is separate on purpose: it must remain usable when the tenant-facing applications are down or mid-migration, which is exactly when you need it.

### 4.4 What is being replaced, moved, retired or kept — the one-line answers

- **Replaced by a shared screen:** admin user list, access control, approvals, HITL approvals, model catalogue, MCP servers, connectors (→ Connections), guardrails (safety-rail half), cost limits, timeout settings.
- **Moved into the sidebar for the first time:** the administration screens. Today `/admin`, `/access-control` and `/cost-limits` are reachable only from an avatar dropdown, which is the actual reason nobody finds them.
- **Retired:** one AgentCore endpoint that resets a resolved approval back to pending — its own docstring calls it "kept for testing/demo utility", and it mutates a settled governance record in production. It is deleted, not migrated.
- **Kept, permanently and unchanged in purpose:** the canvas, agents, the Playground, the agent catalogue, packages, evaluation, and AgentCore's own observability views.
- **Added where nothing existed:** Workspaces, Organisations, Secrets, and the delegation, recertification and break-glass surfaces.

---

## 5 · Infrastructure — what is shared, what is separate

The governing principle used to be one sentence: *share the server, share nothing inside it.* **The client has ruled that the database is an exception to it**, and the principle now reads: **share the server; share the database; share nothing else inside it.** Sharing an Azure *resource* — a database server, a cache instance, a storage account, a vault — buys one bill, one operations team, one backup regime and one network perimeter. Sharing a *namespace inside* that resource still buys nothing for Redis, Blob or Key Vault, and those stay separated. For the database the client has taken the trade knowingly, and §5.3 states what was traded away rather than pretending nothing was.

### 5.1 The table

| Component | Shared or separate | Why, in one sentence |
|---|---|---|
| **Azure PostgreSQL Flexible Server** | **Shared — one server** | One bill, one backup regime, no extra Azure cost. |
| **The database inside it** | **Shared — one, named `agentcore`** | The client's ruling. It is the existing production database; we neither create a new one nor rename this one, because a rename means every connection string, every Key Vault secret and every pipeline variable changes in exchange for a nicer noun. |
| **Tables inside the database** | **Separate — by name prefix** | AgentCore keeps its 69 existing unprefixed names; new control-plane tables are `platform_…`; Helix tables are `helix_…`. The 69 are *not* renamed — that is 188 migration revisions and roughly 66 foreign-key columns rewritten for cosmetic symmetry. |
| **Database logins** | **Separate — one set per product** | `agentcore_app`, `platform_owner`/`platform_app_rw`/…, `helix_owner`/`helix_app_rw`/… Each login is granted rights only on its own tables, and the grants are re-applied by a function that every migration calls as its last step, so "somebody must remember" becomes "the build fails if it did not happen". |
| **Migration lineages** | **Separate — three** | Three Alembic version tables (`alembic_version`, `alembic_version_platform`, `alembic_version_helix`), three advisory-lock numbers, and a filter in each so no product's migration tool can see — or propose dropping — another's tables. This is the machinery that makes one database safe; §5.3 says what happens if any of it is removed. |
| **Backups and point-in-time recovery** | **Shared — necessarily** | One database means one restore point. **You cannot restore Helix to Tuesday without restoring AgentCore to Tuesday.** This is the single most severe operational consequence of the ruling and it should be understood before it is needed rather than during an incident. |
| **Connection pooler** | **Separate endpoint each** | Helix requires transaction-mode pooling; AgentCore's runtime uses server-side prepared statements that break under it, so a shared pooler in Helix's required mode would break AgentCore. One database, still two pooler endpoints. |
| **Redis** | **Shared instance, separate key namespaces** | One cache instance saves a real monthly bill; every key is prefixed by product so the two cannot poison each other's session, permission and rate-limit caches. **Conditional:** AgentCore ships six unauthenticated cache routes today, one of which flushes the whole database — sharing is only safe once that is fixed, which is a Gate 0 item. Until then, a separate instance. |
| **Blob Storage** | **Shared account, separate containers** | Container names are entirely environment-driven and self-provisioning, so name divergence alone avoids collision; access is granted at container scope, never account scope. |
| **Key Vault** | **Separate vaults** | Key Vault grants access at *vault* scope, so a shared vault would let Helix's identity read AgentCore's master signing key — which both signs every AgentCore token and derives the key encrypting AgentCore's stored credentials. |
| **Key Vault, within Helix** | **Split into two** | Infrastructure keys need purge protection ON; per-organisation encryption keys need it OFF, because purge protection would make cryptographic erasure quietly impossible for up to 90 days while appearing to work. |
| **Message queue** | **Effectively separate** | AgentCore has RabbitMQ, disabled by default. Helix uses a durable job queue held in its own `helix_` tables. Do not adopt a broker merely because one exists. |
| **Observability** | **Two backends, one dashboard layer** | AgentCore's traces carry prompt and completion **content** by design; Helix's are content-free **by mandate**, which is what makes a managed backend lawful for it. Opposite data classifications cannot share a store. They unify at Grafana and nowhere lower. |
| **Web front door** | **Shared — one origin** | One hostname, path-mounted. This is what makes one session work across both products and what makes deep links work. AgentCore's nginx config already ends with an include directive, so the extra paths are dropped-in files rather than an edit to a shipped config. |
| **Entra (corporate directory)** | **Shared** | One corporate sign-in, because there is one company. |

### 5.2 The runtime picture — what actually runs

```
                    ┌───────────────────────────────────────────┐
   browser ────────▶│  ONE ORIGIN  (nginx)                      │
                    │                                           │
                    │   /              → shell (login, picker)  │
                    │   /agentcore/*   → AgentCore SPA          │
                    │   /helix/*       → Helix SPA              │
                    │   /platform/*    → shared admin screens   │
                    │                    (mounted INTO whichever│
                    │                     product is loaded)    │
                    │   /ops/*         → Platform Operations    │
                    │                    (separate app, Root)   │
                    │                                           │
                    │   /api/*         → AgentCore backend      │
                    │   /platform/v1/* → control plane          │
                    │   /helix/api/*   → Helix backend          │
                    └───────────────────────────────────────────┘

  PROCESSES
  ─────────
  AgentCore monolith            :7860
    pinecone-service            :8003
    graph-rag-service           :8004
    guardrails-service          :8005
    region-gateway              :8006
  Platform Control Plane        :8007   ← the one new always-on process
    model-service               :8001   ← moved folder, same port
    mcp-service                 :8002   ← moved folder, same port
  Helix backend                 gateway · compiler · atlas
```

Port 8007 was chosen for the control plane precisely because AgentCore already holds 7860 and 8001–8006, so nothing collides.

**Two of AgentCore's six microservices move to the platform**, because the client asked the obvious follow-up question: if the model catalogue and the MCP catalogue are now platform-level, should the services that serve them be too? For **model-service** and **mcp-service** the answer is yes — they belong beside the catalogue they read, and doing so removes a live defect, because those two services each carry their *own* private copy of the catalogue table definition and the copies have already drifted apart in production. The other four stay in AgentCore: `pinecone-service` and `graph-rag-service` because Helix does not use Pinecone or Neo4j at all, `guardrails-service` because Helix's headline guardrail is a different object built from Helix's own ontology, and `region-gateway` because it proxies between AgentCore regions and nothing else.

**Nothing about that move is visible from outside.** Each service keeps its port, its container image name, its URL and its API key; moving a folder is a change to the repository, not to the deployment. The full reasoning, service by service, is in the microservice-boundary ruling that accompanies [07](07_Platform_Control_Plane.md).

**The `/platform` screens are not a third single-page application.** They are a route subtree exported as a shared package and spliced into whichever product router is currently loaded. That is what preserves the persistent top bar and the global keyboard palette when a user moves from an agent canvas straight into the Users screen. Only `/ops` is a genuinely separate application.

**And the deployment shape for a customer who buys AgentCore alone, specified once because earlier drafts gave conflicting answers:** one container, two processes — the AgentCore server and a control-plane server — against **one** database on one PostgreSQL server, with **two different logins** and one connection string each. *This supersedes the earlier "two databases on one server" formulation, which appeared in this document and in [00](00_Executive_Brief.md); the governing text is [07](07_Platform_Control_Plane.md).* Still not one *process*, because an in-process control plane would run as AgentCore's database role and void the isolation guarantee the entire tenancy argument rests on — that reason is untouched by the ruling. And the reason a second database was previously demanded — that the control plane's tables must be unreachable by AgentCore's automatic table-creation sweep — is now met differently: the control plane declares its own table registry rather than sharing AgentCore's, so the sweep cannot see its tables to create or drop them.

### 5.3 What the single database costs, stated plainly

The ruling is made and this document does not re-argue it. It does record the bill, because a business reader who signs off the saving should know what was bought with it.

- **The wall between products is now a set of permissions and three configuration files, not a property of the server.** Previously, a connection to `agentcore` simply could not *name* a Helix table. Now it can, and what stops it is a privilege grant plus a filter in each product's migration tool. Both are correct today; both are editable by anyone with commit access.
- **Those three filters are load-bearing forever.** Remove AgentCore's and AgentCore refuses to start on its next restart — loud, immediate, obvious. Remove Helix's or the platform's and the failure is quiet: the next auto-generated migration proposes dropping every table belonging to the other products. A build check exists specifically to catch the quiet one.
- **Everything now shares a blast radius.** One bad migration, one exhausted connection limit, one full disk affects all three products, and — the point worth repeating — **restoring one product to an earlier point in time restores all three.**
- **Six PostgreSQL extensions Helix needs are now installed inside AgentCore's own database.** That is a genuine simplification (they are installed once, not twice) and a genuine exposure, and it was previously cited as a reason to use a separate server. Accepted.
- **Moving Helix onto its own server later is now harder, not easier** — a filtered export and a rename rather than a straight copy, plus the severing of the catalogue foreign keys that §6.4 is about to make native. Simplicity now, separability later; both halves are true.

**And one thing that is not yet settled, which every claim about tenancy in this document depends on.** We do not know what database account AgentCore uses in production. If it is the Azure server's administrator account, then per-product permissions do not actually constrain it — an administrator reads everything in its own database whatever the grants say — and the isolation described above would be an intention rather than a guarantee. Under three databases this was survivable; under one it is not. It is answered by running a single query against the production server, it is the first gate in the plan, and until it is answered this document flags the guarantee as **unverified**.

---

## 6 · Database — what is common, what is unique

### 6.1 One database, three sets of table names

*This section is rewritten. It previously described three databases — `platform`, `agentcore` and `helix` — on one server. That ruling is superseded by the client's single-database decision; the governing text is [07](07_Platform_Control_Plane.md).*

There is one database. It is the one AgentCore runs against in production today and it is called `agentcore`. Inside it, a table's name says which product owns it:

| Set of tables | Named | Roughly how many | What lives in them |
|---|---|---|---|
| **AgentCore** | no prefix — the existing names, unchanged | ~67 | Agents, flows, canvases, components, projects, folders, files, knowledge bases, packages, releases, runtime state — plus small projection copies of organisations, workspaces and users. |
| **Platform control plane** | `platform_…` | ~54 | People, organisations, the workspace tree, role bindings, sessions and token issuance, approval policies and decisions, secrets, entitlements, the **catalogue itself** — now one physical copy, see §6.4 — the audit ledger spine, and the outbox that feeds both products. |
| **Helix** | `helix_…` | ~61 | Context Lakes, concepts, the ontology, bitemporal context, the graph, Atlas queues, Context Pulse capture, promotion pipelines, Gateway grants, evaluation suites, the decision ledger. |

**AgentCore's existing tables are deliberately not renamed.** Renaming 69 live tables would touch 188 historical migration scripts, roughly 66 foreign-key columns and six microservices, in one deployment, against a production system, to gain a tidier naming convention. It is not worth it, and the asymmetry is useful: because AgentCore is defined as "everything without a prefix", every AgentCore table added in future is covered automatically with no configuration change.

Each product keeps its own migration lineage, its own version-tracking table (`alembic_version` for AgentCore — unchanged — plus `alembic_version_platform` and `alembic_version_helix`) and its own advisory lock number (`112233` for AgentCore, `770311` for the platform, `880412` for Helix). Under three databases those three numbers being different was tidiness; under one database it is a hard requirement, because they now share one lock space and reusing a number would let a slow Helix migration stall an AgentCore deployment outright.

*Footnote on the counts. Helix's table count in the executable SQL is 189, of which the figures above reflect the subset in the revised design after the catalogue unification in §6.4 removed the duplicated serving rows: platform 51 → 54, Helix 64 → 61, AgentCore ~70 → ~67, total ~182. Competing artefacts still claim 191 and 48 Helix tables and that ruling is open — see 03. Recount when the platform tables are actually created rather than quoting any of these figures from memory.*

### 6.2 Why identity sits in the platform tables

Because there must be exactly **one writer**. If both products could write to the people directory, they would disagree, and then someone would build a reconciliation loop, and reconciliation loops are how two systems drift apart slowly enough that nobody notices until an audit. So the control plane writes, and each product receives a copy through an outbox — one direction only, no reverse path.

Each product keeps a local copy of the small number of identity rows it needs to join against, because a product must be able to answer "who owns this agent?" with a database join, not a network call. Those copies are maintained by one writer and are never edited locally. In effect they are foreign keys that happen to sit in another product's table set — and they survive the single-database ruling unchanged, because they exist for referential integrity, not because a cross-database read was impossible. Sixty-one AgentCore tables carry an `org_id` and around sixty-six foreign-key columns point at `user.id`; those constraints need a local parent row whatever the database topology is.

### 6.3 Why agents sit in AgentCore's tables and lakes sit in Helix's

Because nothing else needs them. An agent flow is meaningless to Helix; a Context Lake's ontology is meaningless to AgentCore. Putting either in a shared place would create a dependency with no benefit, and would make one product's release cycle a constraint on the other's. The single-database ruling changes nothing here: ownership of a table is about who writes it, not about which database it sits in.

### 6.4 The catalogue — the part the single-database ruling made *simpler*

*This section previously explained, at length, why there could **not** be one models table. That explanation was correct under three databases and is now superseded; the governing text is [07](07_Platform_Control_Plane.md). This is the clearest single improvement the client's ruling buys, and it is worth reading even if the old version was never read.*

Here is the thing everybody expects: "if the model catalogue is shared, surely there is one models table somewhere."

**There now is.** Under the three-database design there could not be, for one concrete reason: **PostgreSQL cannot enforce a foreign key that points into another database**, and there are **fourteen** enforced foreign keys pointing at exactly the tables we wanted to move — thirteen in Helix's schema and one in AgentCore's:

- **eleven** onto `connections`, ten of them from Context Pulse tables (change-capture slots, change events, capture watermarks, sync schedules, sync runs, derivation jobs, freshness targets, schema-drift events, gateway agents) plus one from the lifecycle pack;
- one onto `model_registry_entries` and one onto `mcp_servers` from the consumption hub;
- and AgentCore supplies the fourteenth: its guardrail catalogue points at its model registry, so a safety rail that invokes a model must resolve through the registry. That is the single strongest existing convergence between the two products, and under the old design it was the first casualty of a physical move.

Eleven of the fourteen are `ON DELETE CASCADE` and the other three simply *refuse* a delete that would orphan something. Moving the catalogue across a database boundary lost both halves at once, so we did not move it — and the price was two physical copies of every catalogue row, one per product, kept aligned by machinery.

**All fourteen of those constraints were severed by a database boundary. Not one of them is severed by a name prefix.** PostgreSQL enforces foreign keys freely within a database and does not care what the parent table is called. The entire argument for keeping two copies was cross-database reach, and cross-database reach is no longer the situation. **So the ruling reverses: there is one physical catalogue table per object, it lives in the platform set, and both products point their existing foreign keys straight at it.** One `platform_model_registry`, one `platform_mcp_servers`, one `platform_connections`. No triggers, no reconciliation, no second copy to keep aligned, nothing to drift.

**What this is worth, in the terms a business reader cares about.** It removes an entire class of "the two products disagree about a model" incident, because there is no longer anything for them to disagree about. It removes the alignment machinery that would have had to be built, tested and operated forever. And it makes the answer to the client's own question — "is the model catalogue really shared?" — a plain yes instead of a qualified one.

**What it costs, said in the same breath every time this is cited.** Unifying the catalogue makes a future move of Helix onto its own server *harder*, because three foreign keys that today cross nothing would then cross a server boundary and have to be severed and reimplemented. Simplicity now, separability later. And it is real schema work rather than a stroke of a pen: three concrete mismatches must be reconciled first — AgentCore's model registry allows a row with no organisation and Helix's design does not; the two products already disagree about the list of valid environments (`{uat, prod}` in AgentCore's main backend, `{test, uat, prod}` in its own model-service, today, in production); and AgentCore's connector catalogue is a thinner shape than Helix's connections table and its rows have to be imported into the richer one.

### 6.5 Worked example — following Claude Opus 4.7 into the database

Priya submits the form from §3.4, choosing two regions. Here is exactly where the rows land. **This example got shorter.** In the previous edition it had three boxes, two outbox arrows and two copies of the same model; the single-database ruling and the catalogue unification in §6.4 reduce it to one box with everything pointing into it — and that reduction is the improvement, not a simplification of the drawing.

```
  ┌──────────────── ONE DATABASE:  agentcore ────────────────────────────────────┐
  │                                                                              │
  │  PLATFORM TABLES                                                             │
  │  ───────────────                                                             │
  │  platform_model_groups              1 row                                    │
  │    id            = G  (a UUID — the identity of "Claude Opus 4.7" forever)   │
  │    provider      = anthropic        model_id = claude-opus-4-7               │
  │    model_family  = claude-opus      kind     = generation                    │
  │    lifecycle_state = active         owning_scope_id = PwC-HC1-Ext            │
  │                                                                              │
  │  platform_model_endpoints           2 rows  (one per region)                 │
  │    E1: group_id = G, region = <region A>, snapshot, credential ref, ceilings │
  │    E2: group_id = G, region = <region B>, snapshot, credential ref, ceilings │
  │                                                                              │
  │  platform_model_registry            THE catalogue row — one, not two         │
  │    id = G                           ◄── AgentCore points a plain key here    │
  │    UNIQUE (org_id, id)              ◄── Helix points a composite key here    │
  │                                                                              │
  │  platform_secrets + platform_secret_versions   the key, encrypted per org    │
  │  platform_approval_requests         1 row   (Rahul's single click)           │
  │  platform_approval_decisions        3–4 rows (see §3.4)                      │
  │  platform_ledger_entries            the immutable record of all of it        │
  │                                                                              │
  │        ▲                                              ▲                      │
  │        │ real, enforced foreign key                   │ real, enforced FK    │
  │        │                                              │                      │
  │  AGENTCORE TABLES                            HELIX TABLES                    │
  │  ────────────────                            ────────────                    │
  │  guardrail_catalogue                         helix_task_slot_mappings        │
  │    .model_registry_id ──► G                    bind to the same row          │
  │    (the 14th FK — now native)                helix_ Context Pulse tables     │
  │                                                cascade from the same         │
  │                                                platform_connections rows     │
  └──────────────────────────────────────────────────────────────────────────────┘

  WHAT AMAN SEES ON THE CANVAS:
    "Claude Opus 4.7 | claude-opus-4-7 | G"
                                      └── the group id, saved into his flow.
    At run time: G → resolve for his home region → E1 → the real endpoint.
```

Two things to notice. **There is no longer an outbox arrow for the catalogue**, because there is no second copy to feed — the outbox survives for identity and workspace projections (§6.2), which exist for a different reason. And **the fourteen foreign keys are now ordinary database constraints again**: delete a connection and its capture slots, watermarks and sync runs are removed by PostgreSQL itself; try to decommission a model still bound to a live task slot and PostgreSQL refuses. Under the three-database design both of those behaviours had to be rebuilt in application code.

The important property is unchanged: **`G` never changes.** Pin to a dated snapshot next month — that edits an endpoint. Add a European region next year — that adds an endpoint. Decommission one region — that retires an endpoint. Aman's saved flow, which has the string `G` inside it, keeps working through all of it, and nobody has to open a canvas.

*Two footnotes for anyone checking against the code. AgentCore's model registry has **no status column at all** — so the lifecycle state is a new column, not a repurposed one; and AgentCore's MCP registry `status` column already means connection **health**, not lifecycle, so the target column name is deliberately different. Both are set out in 07 §3.4 and §6.6.*

### 6.6 What is shared and what is not, in one table

Columns are now table *namespaces* inside the one database, not separate databases.

| Concern | `platform_` | AgentCore (unprefixed) | `helix_` |
|---|---|---|---|
| People, organisations, workspaces | **Owner** | copy | copy |
| Role bindings, permissions | **Owner** | — | — |
| Sessions and tokens | **Owner** | — | — |
| Approvals | **Owner** | — | — |
| Secrets | **Owner** | secret *names* only | copy of references |
| Model / MCP / Connection **governance** | **Owner** | — | — |
| Model / MCP / Connection **serving row** | **Owner — one physical row** | reads it, foreign key into it | reads it, foreign key into it |
| Guardrail catalogue (safety rails) | — *(stays AgentCore-owned for now — see the note below)* | **Owner** | — |
| Agents, flows, canvases, components | — | **Owner** | — |
| Knowledge bases, packages, agent releases | — | **Owner** | — |
| Context Lakes, concepts, ontology, graph | — | — | **Owner** |
| Context Pulse (change capture) | — | — | **Owner** |
| Promotion pipeline, Gateway grants | — | — | **Owner** |
| Audit ledger spine | **Owner** | — | extends it |
| Traces | — | Langfuse (content) | OTel (content-free) |

*Two notes on that table. **Guardrails are the one catalogue that does not unify.** The safety-rail catalogue — "may this be said?" — stays where it is, because Helix's headline guardrail, the Anti-Pattern Shield, is a different object that compiles its rules from a Context Lake's own ontology and has to run inside Helix to meet its latency budget. Same word, two objects; whether the safety-rail half eventually becomes a platform catalogue is left open rather than assumed. And **"Owner" now means the single writer, not the only reader.** In one database a product can read another's tables directly where it has been granted permission to — which is what makes the catalogue unification in §6.4 work, and what changes the answer in §8.*

---

## 7 · The three selling scenarios, as journeys

### 7.1 A customer who buys both

**Deployed:** the control plane, AgentCore, Helix, the shell, one PostgreSQL server carrying one database with three sets of table names, one Redis with product-namespaced keys.

**At login:** the person signs in once and sees the two-card picker. Their last choice is remembered.

**Screens:** everything in §4 — both products' unique screens, plus the shared administration and catalogue set, plus one My Work inbox spanning both.

**The journey:** exactly the five scenarios in §3. One workspace creation, one set of user invitations, one binding template, one model onboarding, one approval inbox, and agents that consume governed context.

**Absent:** nothing.

### 7.2 A customer who buys Helix only

**Deployed:** the control plane and Helix. No AgentCore, anywhere — not disabled, not present.

**At login:** the person signs in and lands directly in Helix. **There is no picker**, because the switcher suppresses itself entirely when the person holds one entitlement. The words "AgentCore" and "MiCore" appear nowhere in the interface and nowhere in the shipped code bundle, and that is enforced by a build that compiles Helix with the AgentCore packages removed from the workspace altogether.

**Screens:** all the Helix groups, plus the shared administration and catalogue set — which are the *same screens*, because the control plane is the writer in both configurations. There is no "Helix-only version" of the Users screen to build and maintain.

**Setting it up:** the first organisation and the first operator come from a one-time command-line ceremony that runs once against an empty database, creates the organisation, one time-limited break-glass operator and one binding, and refuses to run if any organisation already exists.

**Absent:** the canvas, Agent Runtime, the agent catalogue, the AgentCore Playground.

### 7.3 A customer who buys AgentCore only

This is the configuration where the lifted constraint changes the answer most, and it is worth understanding why.

**Deployed:** AgentCore and the control plane, as one container running two processes against **one** database on one PostgreSQL server, with a separate database login each.

**At login:** straight into AgentCore. No picker. Helix appears nowhere.

**Screens:** all of AgentCore's own screens — plus, for the first time, the shared administration set. **AgentCore's admin screens simply *are* the control-plane screens.**

**What that customer gains, which they cannot buy today:**

- Scoped role bindings instead of a single free-text role field on the user record.
- A real Workspaces management screen, where today the only department endpoint is a delete.
- Delegation, with an expiry.
- Recertification campaigns.
- Break-glass access with a mandatory expiry and a ledger entry per use, instead of a bootstrap backdoor keyed on an environment variable.
- Maker ≠ checker enforced in the database, instead of a live path where an admin can approve their own request.
- **One** approval engine instead of three tables that have already drifted apart.
- Per-organisation encryption keys instead of one global key with a hard-coded fallback.
- Durable scheduling instead of an in-memory scheduler that loses every schedule on restart and double-fires on every replica.
- A tamper-evident ledger instead of two narrow, mutable audit tables.

**The argument to make in the room:** the control plane is not a Helix tax levied on AgentCore. It is the platform AgentCore needed anyway. That is what makes an AgentCore-alone sale worth more than AgentCore alone commands today.

**The real cost, stated plainly:** the control plane becomes a hard dependency, and AgentCore can no longer ship as one container running one process. It *can* still ship against one database — the single-database ruling restored that much — but it is now two processes with two logins, and the second one has to be running. That is a genuine change and §8 is where it is paid for.

---

## 8 · What happens when things go wrong

The control plane is now on the critical path for both products. That is a trade, and it should be sold as one rather than discovered during an incident.

**Reading things keeps working — and the single database made this better, not merely different.** Every product still reads through four descending layers, but the third one has changed: in memory, then Redis, then **the platform tables themselves, read directly**, and only then a call to the control-plane service. Previously that third layer was a *copy* of the control plane's data kept inside each product's own database, and a copy is always some unknown amount out of date. There is now no copy, because there is nothing to copy across. With the control-plane service completely unreachable, AgentCore still shows the model dropdown, still connects to an MCP server it already knows about, and still authorises users correctly — and what it shows is **exact rather than stale**, because it is reading the real rows. The staleness indicator that used to appear on catalogue reads is deleted; there is no staleness to indicate.

**What genuinely stops is narrower, and worth naming precisely.** Control-plane *writes*. Issuing and refreshing sign-in tokens. Approval decisions. And decrypting a secret — because the key that unlocks a secret is held by the control-plane service, not by the database, so reading a secret row directly yields ciphertext and nothing else. That last one is a feature and not a gap: it is exactly the property that makes a shared database acceptable for secrets at all.

*One phased caveat, stated because it will otherwise be discovered. AgentCore cannot use the direct-read layer on day one. Reading a tenancy-protected platform table requires the reader to declare which organisation it is acting for, once per transaction, and AgentCore has no such mechanism anywhere in its codebase today. Until it gains one — which is a named, scheduled step in the plan — AgentCore reads the catalogue over the network as it does now. Helix and the platform use the direct read from the outset.*

**Changing things stops, on purpose.** Any attempt to create a workspace, invite a user, grant a role, onboard a model or approve something fails cleanly with a typed error saying the control plane is unavailable and roughly when to retry. It is never written locally "for now" — a local write is exactly the reconciliation loop this design exists to avoid.

**Licences do not evaporate.** Entitlement checks fail *open* for 24 hours against the last known state, then closed. An outage must not read to a customer as a licence revocation.

**Signing in is the honest weak point, and it has three mitigations.** Access tokens last one hour, and refreshing them normally requires the control plane. Naïvely, that means sixty minutes into an outage, nobody can sign in. So:

1. **A permanent local sign-in path** in each product, restricted to a small break-glass operator set and ledgered on every use. Permanent — not "for one release after migration".
2. **Survivable refresh.** A seven-day refresh token that the *product* can exchange itself using cached keys, producing a read-only, clearly-marked degraded session. That turns a one-hour lockout into a seven-day read-only degradation.
3. **At least two control-plane instances** against a database with automatic failover, with the availability target written into the service agreement next to AgentCore's current one — so the customer sees the trade explicitly.

**How we know it works:** the chaos test severs the control plane for **ninety** minutes, not for the token lifetime. Testing for exactly one hour tests the last hour that works and stops before the hour that does not.

**And one live hazard worth naming to anyone planning the work.** AgentCore's boot sequence today creates missing tables *before* running migrations, and when a migration then finds its table already there, the error handler marks every pending migration as applied without executing it. Any migration carrying a data change would be silently skipped. This programme ships roughly twenty such migrations. Repairing that boot sequence is the first item of the first gate, before any of the architecture in this document is safe to build. It is item 0.1 in 07 §6.1 and risk R31–R42 in [06](06_Decisions_Risks_and_Open_Questions.md).

---

## Decisions required

This document describes a design rather than proposing one, so it opens no new decisions of its own. What it does is make five of the existing ones legible to a non-technical reader, and each is stated here in the terms a business stakeholder actually has to rule on. The full register is [06](06_Decisions_Risks_and_Open_Questions.md); the technical form of each is in [07](07_Platform_Control_Plane.md).

1. **Accept that "added once" is completely true for people and workspaces, and true per workspace rather than per person for what those people are allowed to do.** Identity and workspace membership carry over with zero re-entry. Product-specific authority — who may create a Context Lake, who may publish a Context Product — is granted once per workspace by a template, not once per person. §3.2 is the worked example. *07 D28 · the sentence to use with the client is in §3.2.*
2. **Accept that onboarding a model is one form and one click but three or four recorded decisions.** The extra ones are a retention attestation, which is a contract fact no system can derive; AgentCore's own promotion to production; and, if the model is made visible organisation-wide, a super-admin approval. §3.4 counts them honestly. *07 D23.*
3. **Accept that the control plane becomes something both products depend on to run**, together with the protections in §8 — a permanent emergency sign-in path, a seven-day survivable refresh, at least two instances, and an availability number stated in the service agreement beside AgentCore's current one. *07 D27.*
4. **Approve the shape for a customer who buys AgentCore alone**: one container, two processes, **one** database on one server with a separate login each. §7.3 explains what that customer gains in exchange. *07 D28. Supersedes the "two databases" formulation earlier editions carried.*
5. **Rule on the MiCore name and the Motherson marks**, which appear in AgentCore's page title, two logos, two external links and a support address. This is a commercial and legal question, not an engineering one, and no restyle work may touch `src/assets/` until it is answered. *07 D30.*

---

## Open questions

These are the things this document cannot answer honestly today. Each is either a decision someone must take or a fact someone must obtain.

**The role-to-action matrix has not been published.** Every sentence in §3 of the form "a creator can do X" is currently a claim rather than a proof, because the definitive table of `(product, role, action)` triples does not exist as a reviewed artefact anywhere. Binding templates (§3.2) make the client's requirement true at the workspace level regardless, but they do not substitute for the matrix. *This is 07 decision D21 and it should be produced before anything is built.*

**Whether one human may hold identities in more than one organisation, and whether they switch between them in the product or sign in separately.** Helix's design mandates one identity per organisation; PwC may well want one corporate directory with an in-application switcher. This determines whether the "person" record is ever visible to a user at all. *07 decision D26.*

**Whether the acting-workspace switcher is a filter or an identity.** Until the token carries a scope path and AgentCore's data filters honour it, a switcher that the backend ignores is worse than no switcher, because an administrator may believe a destructive action is scoped when it is not. Until then it ships **labelled as a filter**. *07 §10 item C.*

**What happens to a person who exists in Helix but has never used AgentCore.** AgentCore's user table has a mandatory password and globally unique username and email, so a Helix-only person would consume that namespace and appear in AgentCore's directory and its CSV export. The chosen resolution is to reserve the identity but create the AgentCore row only when the person actually holds an AgentCore entitlement. This is believed correct but has not been proven against the full set of foreign keys, and it is the item most likely to need a second design pass. *07 §10 item D.*

**What happens to approvals that are already in flight on the day of the cutover.** AgentCore routes an approval to one named person; Helix routes to a role pool. A pending request cannot be moved from one model to the other without changing who may decide it — and, because a pending catalogue row is visible only to its requester and its approver, moving the approval also changes who can *see* the item. The plan is to freeze and drain each queue to zero before flipping. That works, but it is an operational commitment with an unbounded tail, and the number of currently-open self-approvals is unknown. *07 §10 item B.*

**Whether the shared login page replaces AgentCore's own login page or sits in front of it.** AgentCore's login page also carries a live defect on the password path that must be fixed separately and first, and the authentication path and the theme must never change in the same pull request. *04 §11.*

**Whether the "MiCore" name and the Motherson marks may be removed.** AgentCore's shipped interface carries that product name in its page title, two logos, two external links and a support email address. PwC theming means replacing all of them, and who owns those marks is a commercial question, not an engineering one. *07 decision D30.*

**What database account AgentCore uses in production — and this one now blocks.** The single-database ruling makes the answer load-bearing in a way it was not before. If AgentCore connects as the Azure server's administrator, then per-product permissions do not constrain it, the isolation described in §5 and §6 is an intention rather than a guarantee, and no document may claim otherwise. Under three databases an administrator on `agentcore` was still outside `helix`; under one database there is no outside. The only evidence in the repository points the wrong way — a checked-in connection string naming the `postgres` superuser — but it is a local-development value and may not be what production uses. One query against the production server settles it, and nothing that asserts tenancy should ship before it is run. *This is the first gate in the plan.*

**Production values that must be read rather than guessed** before any of this is scheduled: whether AgentCore's Langfuse provisioning is switched on in production (if it is, a store containing prompt and completion content exists today with no stated retention policy — a compliance disclosure, not merely a sequencing input); who the platform root email belongs to; whether Redis is running in cluster mode; and whether the `ltree` extension is permitted on the Flexible Server. *07 "Open questions".*

**Four measurements that decide whether a migration step is a footnote or a project:** how many users hold more than one active organisation membership; how many hold **zero**; how many have a role field that disagrees with their membership record; and how many departments have a parent. If that last number is zero, an entire tier of the scope tree can be omitted at first cut.

**Sizing.** The specified scope is 223 screens, 183 of them net-new, against a plan of record funding roughly 106 engineer-days of development plus about 20 of test and deployment. The client has set the timeline aside and asked for the right product, so this should be presented as **dependency order and effort** — the eleven gates in 07 §11 — rather than as a race against a date. But the gap between funded effort and specified scope is real and is set out in [05](05_Build_Roadmap_and_Workstreams.md) and [06](06_Decisions_Risks_and_Open_Questions.md).
