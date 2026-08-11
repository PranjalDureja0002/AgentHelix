# Context Helix — End-to-End Build Strategy

**This folder is the build strategy for Context Helix: what exists today across three codebases, how Helix and AgentCore coexist without either breaking the other, what must be built, in what order, and what leadership must rule on before code is written. It is a proposal, not a record of decisions taken. Every load-bearing claim is cited to a file and line; where a source is missing or contradicts itself, the documents say so rather than filling the gap with an assumption.**

> **The topology, in one paragraph, because it has changed and every document in this set now reflects it.** There is **one** PostgreSQL database — the existing production `agentcore` on the existing General Purpose Azure Flexible Server — holding all three products, namespaced **by table-name prefix inside `public`**: AgentCore keeps its 69 existing unprefixed names, the platform control plane takes `platform_`, Helix takes `helix_`. The earlier ruling of three databases on one server is **superseded** wherever it appears; each occurrence is marked in place and points to [07](07_Platform_Control_Plane.md) §2.2, which governs. Four conditions make it safe and all four are mandatory and CI-tested: separate Alembic version tables; `include_object` filters in **all three** `env.py` files; separate processes with separate `MetaData()`; and per-product `GRANT`/`REVOKE`. **The costs are real, were accepted with eyes open, and are stated rather than mitigated:** the tenancy boundary between products is now a privilege table plus three Python functions rather than a property of the server; every new table needs its revoke; the three filters are load-bearing forever; the blast radius spans all three products; and point-in-time recovery is all-or-nothing — Helix cannot be restored to Tuesday without restoring AgentCore to Tuesday. **One question remains open and blocking: what database account AgentCore connects as in production.** If it is the Flexible Server administrator, the per-product grants do not constrain it and no document in this set may claim the tenancy boundary is enforced. See [07](07_Platform_Control_Plane.md) §6.2.

---

## Start here

Read **[00_Executive_Brief.md](00_Executive_Brief.md)** first. It is the ten-minute read and it carries the verdict, the scope arithmetic, and the five rulings needed this week. Everything else is a deep-dive that stands on its own.

If you read only one paragraph: Context Helix is architecturally sound and buildable, and the coexistence with AgentCore is achievable — shared concerns move out of AgentCore into a Platform Control Plane that both products consume. The client has set the timeline aside and asked for the correct product, so the numbers in this set are presented as **dependency order and effort**, not as a race against a date: 223 screens, 183 of them net-new, against a plan of record funding 106 engineer-days of development plus roughly 20 inferred for test and deployment. That is the cost of the full product stated honestly, not a shortfall to be argued about.

> **Constraint change — read this before anything else.** The client has confirmed that **modifying AgentCore is permitted and expected**: schema changes, table migrations, UI changes and code refactors are all in scope, and the timeline is explicitly not a constraint. "Nothing may break" means **no regressions**, achieved by expand-contract migration — add, dual-write, dual-read, prove, cut over, contract — not by avoidance. **[07](07_Platform_Control_Plane.md) is now the target architecture for the combined product** and supersedes the earlier read-only-mirror design in full. Where any other document in this set still assumes "zero AgentCore changes" for a *shared concern* — identity, tenancy, RBAC, approvals, secrets, catalogues, entitlement, the shell — 07 governs. The **infrastructure** rulings elsewhere have since moved on with the client's second decision: ~~separate database~~ is **superseded** — there is one database with three table-name prefixes — while the separate Redis namespace, the separate Alembic lineage (now three lineages in one database, with distinct version tables and distinct advisory-lock ids `112233` · `770311` · `880412`) and blast-radius discipline all stand, and the last of those matters more than it did, because the blast radius is now larger.

---

## The document set

| # | Document | Scope |
|---|---|---|
| 00 | [Executive Brief](00_Executive_Brief.md) | The verdict, the scope arithmetic against the live plan of record, the five blocking rulings, and the recommended immediate actions |
| 01 | [The As-Is Baseline](01_As_Is_Baseline.md) | What actually exists today — AgentCore's backend, data layer, RBAC, catalogues, frontend and infrastructure; Context Helix as designed; the POC as built. Verified, with corrections |
| 02 | [Integration and Non-Regression Architecture](02_Integration_Architecture.md) | How the two products share infrastructure without either breaking the other: **the one shared database and its three table-name namespaces**, Redis, Blob, Key Vault, the three Alembic lineages and the contract that keeps them apart, identity, entitlement, RBAC mapping, catalogue reuse, and the blast-radius register — which is now larger, and says so |
| 03 | [Data Architecture, Schema Strategy and Migration](03_Data_Architecture_and_Migration.md) | The 189-vs-191-vs-48 table ruling, the schema defects that stop the DDL executing, the RLS tenancy contract at SQL-statement level, **the single-database topology and its four mandatory conditions**, the naming standard that replaces schema qualification, the catalogue unification and the deletion of the L2 projection tables, the Alembic port across three lineages in one database, the honest cost ledger, and the tenancy conformance suite |
| 04 | [The PwC Design System and the Two-Product Theming Strategy](04_PwC_Design_System_and_Theming.md) | What the PwC sources do and do not establish, the shared token package, the three-orange problem, the `@pwc/ui` extraction and the rendering strategy for shared screens, and the five-step AgentCore restyle |
| 05 | [Build Roadmap and Workstreams](05_Build_Roadmap_and_Workstreams.md) | The critical path, the reconciliation with the plan in execution, the nineteen workstreams with complexity bands, the phase gates as testable exit criteria, the greenfield inventory, and the long-lead items |
| 06 | [Decisions, Risks and Open Questions](06_Decisions_Risks_and_Open_Questions.md) | The decision register, the risk register, the risks that were disproved, pre-existing AgentCore defects to baseline, document defects to fix, and what information must still be obtained |
| 07 | [The Target Architecture — One Platform, Two Products](07_Platform_Control_Plane.md) | **The target architecture for the combined product.** Shared concerns move *out* of AgentCore into a Platform Control Plane and both products consume them: the ownership table (including what only *looks* shared), the full `/platform/v1` contract, the unified catalogues with Claude Opus 4.7 traced end to end, the phase-by-phase expand-contract migration with backfills, flags, cutovers, rollbacks and non-regression tests, the unified shell and admin surface, first-class Helix nodes on the AgentCore canvas, the three selling scenarios, degraded modes, and the adversarial findings still open |

### Plain-language companions

| Document | Scope |
|---|---|
| [User Journey — How a Person Actually Uses the Combined Platform](User-Journey.md) | What happens from the login page onwards, followed through five named people: how one sign-in routes to the right product, which screens the two products share and which belong to only one, what infrastructure is shared and what is kept apart, and what lives under which of the three table-name prefixes in the one shared database — including the catalogue unification and what it costs, explained honestly. **The right entry point for a business stakeholder, and for anyone asking how login and routing work.** |
| [New Clarifications — Six Client Questions Answered](new_clarifications.md) | Six questions the client asked after 07 was ruled, answered against the new 48-table Data Architecture v2.0 and the CH_Architecture LLD slide: per-product entitlement (can a department be Helix-only — four levels, the administration controls, validation, enforcement and revocation); catalogue scoping for models, MCP, connections and guardrails with the widen and narrow flows; what physically ships when Helix or AgentCore is sold separately — three delivery models, a nine-cell shipping manifest, escrow, and an honest section on what actually enforces a licence; the verified port map and the full monorepo tree; the work-product boundary, proving an AgentCore project and its agents never appear in Helix; and **the revised master table list — 189 designs become 51 `platform_` tables plus 64 `helix_` tables, and then ≈182 physical tables in total (platform 54, Helix 61, AgentCore ~67) once the catalogues are unified**, all inside the one shared database. **The right entry point for anyone asking "can we scope a department to one product" or "how many tables do we really need".** |
| [Clarifications 2.0 — The Short Answers, Delivery, Structure and How to Run It](clarifications2.0.md) | The follow-up to the above: the six questions answered in a paragraph each, then what physically changes hands when a client demands the Helix code and IP rights (three folders, never `agentcore/`, and the licence-provenance blocker that must be audited first); the final `CorePlatform` folder structure with the shipping map; whether the two products share one frontend (**no — three frontends, three shared layers**); the complete list of what to start and on which ports; and the single URL to open in development. **The right entry point for anyone asking "what do I actually run" or "what do we give a client who wants the code".** |
| [Infrastructure Decisions — Explained in Plain Words](infra_decisions.md) | The four infrastructure decisions — **one PostgreSQL database with three sets of table name-tags**, shared Redis, Alembic migrations, and how the backends start up — explained without assuming any PostgreSQL background, with worked examples, and with the accepted costs of the one-database ruling stated in plain words rather than buried. **Written to be handed to a project manager or sponsor.** The technical version of the same material is in [02](02_Integration_Architecture.md) and [03](03_Data_Architecture_and_Migration.md). |

---

### Appendices — source briefings

These three sources were read during authoring and are preserved verbatim because each is load-bearing and none had been opened before. **They predate both the constraint change and the single-database ruling, and have deliberately not been reconciled**: they are evidence of what the sources say, not statements of the target design. Where any of them assumes AgentCore cannot be modified, [07](07_Platform_Control_Plane.md) governs. **The same applies to database topology**, and A1 in particular is explicit about it: its §11 recommendation of *"separate Helix database on the shared Flexible Server"* (and the matching lines in its Decisions and Open questions) is **superseded** by the client's one-database ruling and is left standing only as a record of what the source argued. Read those passages as history, never as the target.

| # | Appendix | File | Why it matters |
|---|---|---|---|
| A1 | Doc 10 · Platform Infrastructure, Scale & Reliability — full briefing for the infrastructure workstream | [`A1_Doc10_Infrastructure_Briefing.md`](A1_Doc10_Infrastructure_Briefing.md) | The only MVP-to-production migration map in the whole Helix pack, plus the reference deployment topology, the six-step non-big-bang sequence and four decisions for leadership |
| A2 | Gap-Fill 2 · The Adoption Pack — the AgentCore-to-Helix Seam Nobody Opened | [`A2_Adoption_Pack_AgentCore_Seam.md`](A2_Adoption_Pack_AgentCore_Seam.md) | The six standard invocation points (ENRICH, VALIDATE, DECIDE, ROUTE, HITL, OBSERVE), the P2P walkthrough that becomes the first integration test, the 40 chatless workflows, and the Motherson finding |
| A3 | The Plan of Record — `Overall_Project_Dev_Plan.xlsx` Reconstructed, Re-derived and Reconciled | [`A3_Plan_of_Record_Reconstructed.md`](A3_Plan_of_Record_Reconstructed.md) | `Overall_Project_Dev_Plan.xlsx` recovered cell by cell: the four tracks, every task, the re-derived effort totals, the week-by-week schedule and the gap analysis |

---

## Reading paths by audience

- **Business stakeholder / sponsor** — [User-Journey](User-Journey.md), then 00. The journey document is written in plain language and follows named people through real working days; it is the shortest route to understanding what is actually being built.
- **Partner** — 00, then the *Decisions required* section of 06. Roughly twenty minutes.
- **Anyone asking how login and routing work** — [User-Journey](User-Journey.md) §2 and §5, then 07 §7 for the precise version.
- **Engineering lead** — 00 → 05 → 07 → 02 → 03. This is the dependency order; 07 sits early because its `/platform/v1` contract must be frozen before either product codes against it.
- **Anyone answering "do we have to add the users twice?"** — 07 alone, then [User-Journey](User-Journey.md) §3.2 for the plain-language version of the same answer.
- **Anyone asking "can we scope a department, a model or an MCP server to one product only?"** — [new_clarifications](new_clarifications.md) §1 and §2. Sections 1 and 2 are self-contained and each opens with a plain-words answer.
- **Anyone asking "how many tables do we really need?"** — [new_clarifications](new_clarifications.md) §6, which supersedes 03's deferral of the consolidation and carries the master table list per namespace — `platform_`, `helix_` and AgentCore's unprefixed set, all in the one shared database. Read D1 and the new D19 register in [06](06_Decisions_Risks_and_Open_Questions.md) alongside it — D19.1 is the data-model ruling and supersedes the second half of D1.
- **Anyone asking "what do we hand a customer who buys only one product?"** — [new_clarifications](new_clarifications.md) §3, then §4 for the ports and the repository layout that make it possible.
- **Anyone asking "will an AgentCore project show up in Helix?"** — [new_clarifications](new_clarifications.md) §5. The answer is no, and §5.7 walks the client's own scenario naming the namespace and table for every write.
- **Data and platform engineering** — 03 → [new_clarifications](new_clarifications.md) §6 → 02 → 01 §2, §6. Start with the schema ruling; nothing can be persisted until it is made.
- **Security, risk and compliance** — 02 §2–§5 → 03 §4 → 06. The tenancy contract and the blast-radius register are the substance.
- **Design and frontend** — 04 → 01 §5 → 05 §3 (Experience workstream). Read 04's opening correction before sourcing any brand asset.
- **Anyone joining the four delivery tracks** — 05 §2, which reconciles this plan with the one already in execution.

---

## Glossary

| Term | Meaning |
|---|---|
| **Context Fabric** | The Helix platform as a whole: connect, compile, govern, serve. |
| **Context Lake** | One governed, compiled body of business context — concepts, ontology, documents, lineage. |
| **Context Product** | The versioned, tested, publishable bundle cut from a Lake. |
| **Concept** | The atomic unit of governed meaning: an entity, metric, glossary term, business rule or anti-pattern. |
| **Composer** | The build plane — where context is drafted and compiled. |
| **Atlas** | The curate plane — the stewardship workbench: queues, change proposals, certification. |
| **Pulse** | The sync plane — change capture from source systems at scale. |
| **Ops** | The release plane — lifecycle, promotion, environments, rollback. |
| **Ledger** | The audit plane — the hash-chained, immutable record of every governed decision. |
| **Consumption Gateway** | The read-only, policy-enforcing API and MCP surface that agents consume. |
| **Autopilot** | The plan-first conversational assistant: brief → plan → approve → execute → resident. |
| **Catalogue Hub** | The registry for models, MCP servers and tools — the surface with the largest overlap with AgentCore. |
| **Context Graph** | The semantic core: typed ontology registry, bitemporal context, reasoning, GraphRAG. |
| **AgentCore** (aka **MiCore**) | The existing low-code agent-builder platform Helix must coexist with. Unrelated to AWS Bedrock AgentCore. |
| **OKF** | Open Knowledge Format — the file format the proof-of-concept uses to represent concepts as governed markdown. |

---

## Provenance

Derived on **28 July 2026** from a seventeen-agent discovery pass over:

- the **AgentCore** codebase at `agentcore/` — backend, frontend, six microservices (two of which now move to `platform/`, keeping their ports), 188 Alembic migrations;
- all **24 Context Helix markdown documents** in `helixdocx/` — nineteen numbered design notes plus `README.md`, `TECH_STACK.md`, `Atlan_Detailed.md`, `Adoption.md` and `Adoption_Workflows.md` — including the previously unread Doc 10 and the Adoption pack;
- the **8 SQL schema files** in `helixdocx/schema/` — **5,383** lines of DDL and 189 `CREATE TABLE` statements, both re-counted directly (the "5,596 lines" that circulated in the discovery pass could not be reproduced and is withdrawn);
- the **SemanticPlatform proof-of-concept** ("Cortex");
- the **five formal leadership PDFs** — SDD, Data Architecture, Governance/Tenancy/Lifecycle, User Journey, Semantic Platform PDD v2 — plus `CH_Architecture.pptx`;
- the **PwC brand assets** available on the authoring machine;
- and the **live plan of record**, `Overall_Project_Dev_Plan.xlsx`.

Findings were then put through three adversarial reconciliation passes — a conflict register, a shared-services and non-regression analysis, and a completeness critique — each of which re-read the primary sources rather than trusting the discovery output. Several first-pass claims were corrected as a result; where the reconciliation layer disagreed with the discovery layer, the reconciliation layer governs. Corrections that survived into these documents are recorded in [01 §11 and §11.1](01_As_Is_Baseline.md).

**The set was then reconciled to the target architecture** after the client lifted the constraint that AgentCore could not be modified — *"I never said we cannot modify or change anything in AgentCore. If needed we will change its schema, add / delete / modify tables, change the UI for common reusability"* — and set the delivery window aside — *"Leave the timeline aside. I need the perfect Product."* Documents 00, 01, 02, 03, 04, 05, 06, [User-Journey](User-Journey.md), [infra_decisions](infra_decisions.md) and this README were revised against [07](07_Platform_Control_Plane.md), which is the governing document for every shared concern. The three appendices were deliberately left unreconciled, for the reason given above. A final cross-document consistency audit was then run over the whole set: every figure appearing in more than one document was re-derived from the source tree, and the corrections it produced are listed in [01 §11.1](01_As_Is_Baseline.md).

**Reconciled to the single-database decision and the microservice boundary — 29 July 2026.** The client ruled the database topology directly — *"Ok. Then I will proceed with 1 DB only. Please update all docs accordingly with this approach now."* — and asked, in the same pass, where the shared microservices belong now that the model and MCP catalogues are platform-level. The whole set was revised against those two rulings and then audited end to end for consistency.

- **One database, three table-name prefixes.** Every passage specifying three databases is marked superseded in place, with a pointer to [07](07_Platform_Control_Plane.md) §2.2, rather than deleted — the three-database reasoning was sound when it was made and is not disowned; it is now paid for differently, and 07 §6.2's cost ledger is that bill. Named targets carried the mark: 00 §Ruling 2 and §217; 01 §724 item 2, §729 item 2, and the §1 reconciliation preamble; 02 §2.1, §240, §361 row 3, §404, §425; 03's opening paragraph and §7.4; 07 §2.2, §3.3, §6.2 and §9.
- **Two rulings the single database reversed, and both are genuine simplifications rather than concessions.** The **catalogue split is reversed** — the catalogues are physically unified into `platform_model_registry`, `platform_mcp_servers` and `platform_connections`, because all fourteen enforced foreign keys were severed by a *database* boundary and none is severed by a *name prefix*. And the **L2 local projection tables are deleted** — L2 becomes a direct SQL read of the `platform_` tables and moves *above* HTTP rather than below it, so degraded-mode reads are now exact rather than stale. Both reversals name the single-database decision as what unlocked them, and both carry their price: unification makes a future move of Helix to its own server harder, not easier.
- **The microservice boundary is settled.** `model-service` (8001) and `mcp-service` (8002) move to `platform/services/`; `pinecone-service` (8003), `graph-rag-service` (8004), `guardrails-service` (8005) and `region-gateway` (8006) stay in AgentCore. A service that moves folder keeps its port, its image name, its URL and its API key. **A port transposition was found and corrected across the set**: earlier prose had guardrails at 8003 and pinecone at 8005. They are the other way round, verified three ways for all six services — Dockerfile `EXPOSE`, Dockerfile `CMD --port` and the `port: int` default in `app/config.py`, which agree in every case. The code has never disagreed with itself; only the prose had.
- **What the audit checked, and what it could not close.** Every figure appearing in more than one document was re-derived: 223 screens · 183 net-new · P0 39 · P1 90 · P2 67 · P3 27; 106 engineer-days; 188 Alembic revisions and 61 explicit `__tablename__` declarations, both re-counted from the tree; 189 `CREATE TABLE` statements in 5,383 lines of the shipped schema pack, re-counted; and the table totals, which move with the unification to platform 54 · Helix 61 · AgentCore ~67 · **≈182**, to be recounted physically when the platform lineage first runs rather than quoted from memory. **One blocking question could not be answered from the repository and is flagged in every document that asserts the tenancy contract: what database account AgentCore connects as in production.** The only checked-in evidence — `scripts/keyvault_master.env:6`, username `postgres` — points the wrong way. It is answered by one query against production, not by inference.

**One caveat on completeness.** The real **PwC Brand manual is not on the authoring machine**; every colour, type and layout value in document 04 is either transcribed from the PwC Office theme, measured from official PwC publications, or explicitly flagged as derived and awaiting a brand ruling. None is invented.
