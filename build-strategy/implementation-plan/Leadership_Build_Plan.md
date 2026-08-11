# Context Helix + AgentCore — End-to-End Build Plan

**30 July 2026 → 15 September 2026 · five developers · one product demo on Friday 4 September**

This is the plan for building one platform that carries two products: **AgentCore**, the agent-builder already in production, and **Context Helix**, the semantic context layer being built now. It shows what happens in what order, what runs in parallel, who owns each piece, and what the four-week checkpoint will demonstrate.

---

## 1 · What is actually being built

Three things, not one — and they have to happen in a particular order.

| | What it is | Why it exists |
|---|---|---|
| **The shared spine** | A platform control plane holding identity, tenancy, RBAC, approvals, secrets and the model/MCP catalogues | So a department is created **once** and both products see it. So a model is onboarded **once** and both products can use it. |
| **AgentCore, adapted** | The existing product, its shared concerns lifted out into the spine, restyled to PwC | So it stops owning identity and starts consuming it — without a single regression for the live customer |
| **Context Helix** | The new product, built ground-up on that spine | The semantic context layer that agents, IDEs and BI tools consume |

Plus the thing that makes them one product rather than two: **the integration** — Helix Context Products consumed by AgentCore agents on the canvas, and by external agents through MCP.

---

## 2 · The timeline at a glance

```mermaid
gantt
    dateFormat YYYY-MM-DD
    axisFormat %d %b
    title Build calendar — 30 Jul to 15 Sep 2026

    section Foundation
    Sprint 0 · all five together   :crit, s0, 2026-07-30, 2026-08-07

    section Parallel tracks
    Sprint 1 · build out           :s1, 2026-08-10, 2026-08-21
    Sprint 2 · feature complete    :s2, 2026-08-24, 2026-09-04
    Sprint 3 · integrate & harden  :s3, 2026-09-07, 2026-09-15

    section Checkpoint
    PRODUCT DEMO                   :milestone, crit, 2026-09-04, 0d
```

| Sprint | Dates | Days | What it delivers |
|---|---|---|---|
| **0 · Foundation** | Thu 30 Jul – Fri 7 Aug | 7 | The repository, the database, the API contract, the local environment, the safety net |
| **1 · Build out** | Mon 10 Aug – Fri 21 Aug | 10 | The control plane, the AgentCore surgery, the semantic core |
| **2 · Feature complete** | Mon 24 Aug – Fri 4 Sep | 10 | Connect, Pulse, Atlas, Autopilot, Catalogue — **ends at the demo** |
| **3 · Integrate & harden** | Mon 7 Sep – Tue 15 Sep | 7 | Gateway, lifecycle, the cross-product integration, hardening |

**34 working days × 5 developers = 170 engineer-days.**

---

## 3 · The one thing that cannot be parallelised

**Sprint 0 is all five developers working together on the same foundation.** No feature work happens. This is deliberate, and three hard blockers make it unavoidable:

**Nobody can commit code yet.** The monorepo does not exist. `.github` currently sits one directory too deep, which is why all 31 CI workflows are dormant and nothing is being tested today.

**Nothing can authenticate.** Every Helix screen needs identity, and identity lives in a control plane that does not exist.

**No database schema exists.** Roughly 112 new tables have to be designed and baselined before anyone writes data-access code.

> **The unlock.** Sprint 0 ships the platform API **contract and a mock server** on day seven. From 10 August the Helix developers build against the mock while the real control plane is built beside them. Without that single artifact, three developers sit idle for two weeks waiting for Aditya.

**From 10 August, four tracks run genuinely in parallel.**

---

## 4 · Who does what

| Developer | Sprint 0 | Sprint 1 · 10–21 Aug | Sprint 2 · 24 Aug–4 Sep | Sprint 3 · 7–15 Sep |
|---|---|---|---|---|
| **Aditya** | Foundation | **Platform control plane** — identity, tenancy, RBAC, approvals | Platform — entitlement, catalogue, secrets, admin screens | Lifecycle + Gateway |
| **Ather** *(new)* | Ramp + foundation | Platform, pairing with Aditya | **Connect & Pulse** with Basu | Connect & Pulse |
| **Basu** | Foundation | **AgentCore decoupling** — the live surgery | **Connect & Pulse** (lead) | Connect & Pulse + integration support |
| **Pranjal** | Foundation | **Context Graph** — ontology, type registry, reconciliation | **Autopilot** + Catalogue Hub | Marketplace + **the integration** |
| **Aman** | Foundation | **Bitemporal + retrieval** — the serving path | **Context Atlas** + HITL surfaces | Evaluations + observability + ledger |

### Two deliberate changes from the earlier plan

**Aditya moves onto the platform track.** His original scope — RBAC, Approval Engine, Tenancy & credentials — *is* the control plane now that shared concerns have moved out of AgentCore. Keeping him on a separate governance track would mean building the same thing twice.

**Ather starts on the platform, then moves to Connect & Pulse.** Extraction work is well-specified and structured, which is the right first month for a new joiner pairing rather than leading. From 24 August he joins Basu — two people on the largest remaining workstream.

---

## 5 · Sprint 0 · Foundation — 30 July to 7 August

Seven days. All five developers. Nothing else can start until this lands, so it gets the whole team.

| # | Task | What it covers |
|---|---|---|
| **F1** | **Monorepo restructure** | Create the `CorePlatform` tree: `platform/`, `agentcore/`, `helix/`, `shared/`, `deploy/`, `docs/` · move existing AgentCore source with git history preserved · move `model-service` and `mcp-service` into `platform/services/` keeping their ports · declare a push freeze window and who may not commit during it |
| **F2** | **CI reactivation** | Move `.github` from `agentcore/.github` to the repository root — this is why 31 workflows are dormant · add per-product path filters so Helix work cannot fail an AgentCore build · define the required checks that gate every PR from Sprint 1 |
| **F3** | **Database foundation** | One database, three table namespaces (`agentcore` unprefixed, `platform_`, `helix_`) · baseline migrations for the two new namespaces · the four safety conditions: separate Alembic version tables, migration filters in all three configs, separate metadata objects, per-product grants · four CI tests that prove each condition holds · **the production role query** that determines whether tenant isolation can be honestly claimed |
| **F4** | **Platform API contract + mock** | The full `/platform/v1` OpenAPI document · every endpoint, request and response shape, error code · the token claims including product entitlement · a running mock server, seeded · **this is the artifact that unlocks all parallelism** |
| **F5** | **Shared packages** | PwC design tokens — palette, type scale, spacing (expressed in px, not rem, because AgentCore sets a 14.5px root) · the platform client library in Python and TypeScript · database conventions and tenancy helpers |
| **F6** | **Local development environment** | Docker compose for the full stack and for the 9-process minimum set · nginx routing so everything is on one origin · a ports register with a CI collision check · one-command bootstrap · verify one login carries across both products |
| **F7** | **AgentCore safety net** | Capture golden snapshots of all 57 frontend routes, the API surface and a seeded database **before anyone touches AgentCore** · wire the suite into CI so it runs on every PR for the rest of the programme · this is what makes "nothing breaks" provable rather than hoped for |
| **F8** | **Ather onboarding** | Environment running · the reading list in order · a first real merged PR · pairing schedule with Aditya · budget ~3 days |
| **F9** | **Secrets rotation** | The committed credentials file — 27 values, live since March. Rotate before deleting, because history remains in every clone. **Owned by the AgentCore team**, tracked here but not funded from this budget |
| **F10** | **Ways of working** | Branch from `main-new`, trunk-based with short-lived branches · who reviews what across tracks · migration review rules · the definition of done that applies to every task in the programme |

**Exit gate — Friday 7 August.** All ten green, or Sprint 1 does not start. Everything downstream assumes this foundation holds.

---

## 6 · Sprint 1 · Build out — 10 to 21 August

Four tracks, parallel. By 21 August: a platform that authenticates a real person, an AgentCore that still works exactly as before, and a Helix graph that holds and serves meaning.

### Aditya + Ather — Platform Control Plane

| Task | What it covers |
|---|---|
| Service skeleton | FastAPI app on port 8007 · its own metadata and migration lineage · health and readiness probes · container image |
| **Identity** | Entra ID sign-in and user sync · token issue, refresh, revoke · entitlement carried as a token claim so authorisation does no network call · what happens to AgentCore's existing login during the transition |
| **Tenancy** | Organisations and the domain/workspace tree · the scope path that drives visibility · row-level security switched on and forced · the four database roles · composite keys so a cross-tenant reference cannot be expressed |
| **RBAC** | All six personas and the three non-human identities · one live binding per person, breadth from scope · the action catalogue · the page-level access map for all eight navigation areas · **a smoke test per persona per area** |
| **Approval engine** | Maker-checker as one generic engine · every gated action: new connection, promote to Test, publish to Prod, share, role grant, credential reveal, break-glass · shared queue with claim and timeout · escalation on SLA breach · the four floors, each with the test proving it cannot be configured away |

### Basu — AgentCore Decoupling

| Task | What it covers |
|---|---|
| Boot-hazard guards | Add the migration filters AgentCore currently lacks — without them it refuses to start once new tables appear · guard the three known startup failure paths |
| **Identity tables move out** | Expand-contract on the eight identity tables: add, dual-write, backfill, dual-read, prove, cut over, contract · never a big-bang rename · rollback defined at every step |
| Service relocation | `model-service` and `mcp-service` move folder, keep ports · resolve the duplicate table definitions that already disagree between the services and the backend |
| Non-regression discipline | The golden snapshot suite stays green through every change · any red is a stop-the-line |
| Restyle groundwork | Replace the brand-red literals across 11 files · leave the functional colours alone — the flow-graph and grid tokens are how a user reads a canvas |

### Pranjal — Context Graph & Ontology

| Task | What it covers |
|---|---|
| **Concepts and edges** | The two physical tables and their indexes · typed, directional, dated relationships in five families |
| Type registry | Node and edge types, their validation constraints, versioning · per-source sub-ontologies preserved beneath the canonical layer |
| Ontology objects | Entities, Metrics, Rules and Skills as first-class objects with owners and versions |
| Governed logic | SQL templates, executable metrics, decision rules and their evaluation records |
| **Reconciliation agent** | Matchers, evidence assembly and scoring, the proposal lifecycle, authoritative-source assignment · never a silent merge — a human decides, and the constraint enforces it |
| OKF engine port | Port the working engine from the prototype · a differential test proving it behaves identically |

### Aman — Bitemporality & Retrieval

| Task | What it covers |
|---|---|
| **Bitemporal graph** | Valid time and record time on both concepts and edges · superseded rows retained, never overwritten · the indexes that make as-of queries fast |
| As-of resolution | Ask a question as the meaning stood on any past date · the test proving a frozen version reads the graph exactly as it was at freeze |
| Embeddings | Vector storage in the same database, partitioned per lake · classified as content and never leaving the region |
| **Retrieval path** | Seed from search, walk the typed edges, return a connected subgraph · the sub-4-second budget broken down hop by hop |
| Constraint completeness | Any governing rule attached to a concept in play is **always** included and never ranked out for looking dissimilar — because the rule that must veto an answer rarely shares its vocabulary |

---

## 7 · Sprint 2 · Feature complete — 24 August to 4 September

Ends at the demo. Everything in this sprint is subordinate to the demo thread landing.

### Aditya — Platform completion & admin surface

| Task | What it covers |
|---|---|
| Entitlement | Which products an organisation bought, at org / workspace / user level · the two rules that keep it consistent |
| **Catalogue unification** | One physical model registry, MCP server list and connection catalogue serving both products · onboard a model once, use it in both · the migration that unifies existing rows without breaking foreign keys |
| Secrets service | Envelope encryption with a per-organisation key · written once, only ever used, never read back · rotation and panic-rotate · no reveal endpoint outside dual-control break-glass |
| **Shell & admin screens** | Login, product picker, and every administration screen — the one genuinely shared application · members, bindings, policies, identity provider, quotas |

### Basu + Ather — Context Connect & Context Pulse

| Task | What it covers |
|---|---|
| **Connector SDK** | The formal contract: test, discover, read, capture, health · registration, versioning, a certification test-suite |
| Scheduling & reliability | Retries with backoff, checkpointing, watermarks, connection usage scoping, the health board |
| **Connector wave** | Relational databases, generic REST driven by OpenAPI, SFTP and object storage, SharePoint and document stores · least-privilege script and read-only verification before save, per family |
| Discovery | Source structure and columns captured, sensitive-field hints, drift detection against the snapshot |
| **Pulse backbone** | The change-event envelope and queue · all four capture tiers — log-based CDC, triggers, webhooks, scheduled snapshots |
| **The three lanes** | Live data never versions · derived metadata applies automatically · anything that changes *meaning* is held for a human. The field-restriction that makes lane two incapable of touching a definition, and the test that proves it |
| Freshness | Badges, SLOs, sync policies, dead-letter, replay and backfill |

### Pranjal — Autopilot & Catalogue Hub

| Task | What it covers |
|---|---|
| **Brief → Plan → Approve → Execute** | Plain-language intake with files inline · the plan as a *reviewable artifact*, not a chat transcript · approval before anything runs · execution narrated against the approved plan |
| Mediation checkpoint | Where the agent's proposals become human decisions — map, keep, park |
| Resident thread | The conversation that never closes · session memory · a correction typed in months later |
| **The governance ceiling** | The Autopilot holds the acting person's permissions exactly and no more · it prepares, it never approves · every act dual-signed "Maya (via Autopilot)" in git, the ledger and the review record |
| Catalogue Hub | Model registry against the unified platform catalogue · task-slot routing with fallbacks and budgets · **the judge model carved out of self-service**, so nobody can weaken the grader of their own work |
| Reference tools | Currency, calendar and tax as governed, date-stamped data — not model output |

### Aman — Context Atlas & HITL

| Task | What it covers |
|---|---|
| **Atlas workbench** | The steward's governance surface over every concept at scale — 23 screens, the largest single group |
| Structured editors | Forms and pickers per type, **no YAML** · a metric builder with live source preview · the business glossary face for non-technical experts |
| Review & proposals | Review queues with assignment routing · change proposals with semantic diff · the certification ladder with expiry |
| **HITL reconciliation** | Conflict cards for identity, overlap and collision · the provenance panel · the drift queue · the document side-by-side viewer |
| Blast radius | What breaks if we change this — shown *before* anyone approves |
| Quality scorecards | Per-domain governance measures that feed the promotion gates |

---

## 8 · Sprint 3 · Integrate & harden — 7 to 15 September

Seven days. The Gateway opens, lifecycle completes, and the two products become one platform.

### Aditya — Lifecycle, Promotion & Gateway

| Task | What it covers |
|---|---|
| **Versioning model** | A lake has no environments — it is the project container. Stages belong to the *product version*. Two products in one lake promote independently |
| **Promotion state machine** | Requested → Frozen → Gates → Approval → Materialising → Promoted, with the rejection and expiry paths · one promotion in flight per product · atomic switch-over, so a failed promotion never leaves a half-built product |
| The gates | Dev→Test is a light freeze with evaluation *advisory*. Test→Prod is the real gate: the evaluation floor, a production-classed source, and a human who is not the maker. Explain why evaluations gate the exit from Test rather than the entry |
| Rollback & retirement | Re-point to a previous signed version in seconds, no recompile · deprecate → sunset → archive, with the sunset date computed from promises already made to consumers |
| **The Gateway** | Scoped, expiring tokens · grants with masking and row filters · quotas with honest throttling · instant revocation and kill-switch |
| **Cross-org sharing** | The one door between organisations — executes in the producer's context, three approvals across two tenants, two ledger writes. One audited module |

### Pranjal — The Integration

| Task | What it covers |
|---|---|
| **Helix node on the AgentCore canvas** | A first-class node a builder drags in · pick a Context Product from a dropdown · the grant resolved at build and run time · what the builder sees when a grant expires, a product is deprecated, or Helix is unavailable |
| Consumer registration | An AgentCore agent registers as a consumer and holds a scoped, expiring, revocable grant · **one row in Helix per agent — the agent itself is never written to Helix**, which is what keeps the products separable |
| **MCP server** | The spec-compliant endpoint, tool definitions, handshake and auth |
| **IDE installation** | One command into VS Code, Claude Code, Codex and Cursor · the config each writes · a smoke test per client |
| Marketplace | Internal context exchange, listing and request-to-grant, consumer registry, pack import as proposals |
| Playground | Available as a lens wherever there is something to test — and it acts *as a chosen consumer*, not as you |

### Aman — Evaluations, Ledger & Observability

| Task | What it covers |
|---|---|
| **Golden evaluations** | Suite generator, judge-based harness, signed certificates bound to the promoted version |
| The compound release rule | Not one flattering percentage — an observed pass rate, a sound lower bound, a minimum case count, and a perfect score on every safety-critical category. A pass rate is never shown without its sample size |
| **Anti-pattern shield** | Refuses known-wrong answers at retrieval — the clearest white space in the category |
| **Decision ledger** | Hash-chained, append-only, three independent layers of immutability · every governed answer, who asked, what answered, from which version |
| Observability | Traces explain, metrics measure, the ledger proves — kept distinct · content banned from telemetry, enforced by a build-time test |
| Learning loop | Signal → proposal → human decides → promote → **measured**. Kept only if the problem actually stopped |

### Basu + Ather — Connect & Pulse hardening

Error-queue tuning, replay and backfill at volume, connector certification tests, freshness SLO hardening, connector documentation — plus support to the integration track, since Pulse feeds what the Gateway serves.

---

## 9 · Running through every sprint

Three things are nobody's single sprint and everybody's constant obligation.

| | What it means |
|---|---|
| **Frontend & design system** | Each developer builds the screens for their own domain against the shared token package. Three frontends — AgentCore, Helix, and the shared shell — one visual language. Two rules on every screen: the interface never enforces, it only *reflects* (a control you may not use is shown disabled with the reason, never hidden); and access-denied is a first-class screen that names the permission you would need |
| **Testing** | Unit and integration per task · the AgentCore non-regression suite green on every PR · tenancy isolation tests that prove no cross-customer read · visual regression against the golden snapshots |
| **Deployment** | Container images per service · environment promotion · database backup verified before every cutover · rollback rehearsed, not assumed |

---

## 10 · What the 4 September demo shows

One continuous thread, watched end to end, with no cuts:

1. **One login.** A single sign-in, then a product picker.
2. **AgentCore, untouched.** Everything works exactly as the customer knows it — now in PwC colours.
3. **Create a workspace once.** In the shared admin console. Add a developer.
4. **Switch to Helix.** No second login. The same workspace and the same people are already there.
5. **Connect a source.** Credentials go to the vault and are never shown again.
6. **Compose a lake.** Brief the Autopilot in plain words; it returns a plan; a human approves it before anything runs.
7. **Curate in Atlas.** A steward edits a definition and certifies it.
8. **Promote.** Dev → Test → Prod through the gates, with an evaluation certificate and a human approval.
9. **Consume it two ways.** Ask the question in the Helix Copilot — and then watch **an AgentCore agent answer the same question from the same Context Product**, on the canvas.

Step 9 is the one that matters. It is the proof that these are one platform and not two products in a folder.

---

## 11 · The capacity picture, stated honestly

The budget is **170 engineer-days**. Sprint 0 consumes 35 on foundation with no feature output, and Ather's ramp takes roughly 3 more. That leaves about **132 engineer-days of feature work**.

Against that: 183 net-new screens, ~112 new tables, live surgery on a production system, and the integration layer.

Detailed estimation of the first three workstreams came back at **73.75 engineer-days against 42 available** — roughly 1.7× over. Extrapolated across all nine, the full scope is in the region of **220–250 engineer-days**.

Vibe-coding tools genuinely compress UI scaffolding, three to five times over. They do **not** compress schema design, expand-contract migration against a live production database, or integration testing at anything like that rate.

**What this means:** the platform spine, the AgentCore adaptation, the Helix core and the integration path — the P0 and P1 scope, around 129 of the 223 screens — is what 132 days buys. The remaining 94 screens, largely P2 and P3 depth, extend past mid-September.

**Three options, and this is a leadership decision:**

| Option | What it means |
|---|---|
| **Extend** | Add a Sprint 4, roughly 16–25 September, and land the remainder |
| **Cut** | Ship P0 + P1 by 15 September, schedule P2/P3 as a follow-on release |
| **Add** | A sixth developer would need to start by **10 August** to help rather than hinder |

The plan is built so that whichever is chosen, the demo on 4 September is unaffected.

---

## 12 · The risks worth watching

| Risk | Why it matters | How the plan handles it |
|---|---|---|
| **Sprint 0 slips** | Everything downstream assumes it | Hard gate on 7 Aug; five people on it, not one |
| **AgentCore regression** | A live customer is using it | Golden snapshots captured before any change; expand-contract throughout |
| **The contract is late** | Three developers idle for two weeks | Contract and mock are the highest-priority Sprint 0 item |
| **Scope exceeds the window** | Already visible in the estimates | Stated openly above; decision requested this week |
| **Ather ramps slowly** | One fifth of capacity | Paired with Aditya on structured work, not left to self-start |

**Separately and urgently:** a file of 27 production secrets is committed to the AgentCore repository and has been since March. Rotation must happen before deletion, because the values remain in every existing clone. Owned by the AgentCore team, tracked outside this budget, but it should not wait for the build to finish.

---

## 13 · Decisions needed this week

| # | Decision | Owner | Needed by |
|---|---|---|---|
| 1 | Which database account AgentCore connects as in production — this determines whether the customer-isolation guarantee can be honestly claimed | AgentCore team | **Before 30 Jul** |
| 2 | Extend, cut, or add — the capacity decision in section 11 | Leadership | **Before 10 Aug** |
| 3 | Confirm Ather's start date and access | Delivery | Before 30 Jul |
| 4 | Confirm the demo audience and what they most need to see on 4 Sep | Product | Before 24 Aug |
| 5 | Commission the licence-provenance check on the AgentCore codebase | Legal | Before any client IP conversation |

---

*Detailed task breakdowns for the delivery team sit alongside this document. This page is the plan; those are the instructions.*
