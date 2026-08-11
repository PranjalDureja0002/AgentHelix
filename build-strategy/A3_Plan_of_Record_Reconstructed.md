> **Provenance.** Source: `C:\Users\durej\Downloads\SemanticPlatform\Overall_Project_Dev_Plan.xlsx` (28,841 bytes). The original was never opened or modified. It was copied to `C:\Users\durej\AppData\Local\Temp\claude\c--Users-durej-Downloads-Helix\070a8809-4020-48f5-9481-5fbe032a5ede\scratchpad\plan\plan.zip`, expanded with `Expand-Archive`, and every cell recovered by resolving `xl/worksheets/sheet1..5.xml` against the 344 entries in `xl/sharedStrings.xml`. Workbook metadata (`docProps/core.xml`): created `2026-07-16T09:13:54Z` by `openpyxl`, last modified `2026-07-17T07:06:14Z` by **Pranjal Dureja**. **The plan has not been touched in eleven days.**

# The Plan of Record — `Overall_Project_Dev_Plan.xlsx` Reconstructed, Re-derived and Reconciled

**A live, staffed, five-sheet delivery plan is in execution right now, and no discovery analyst had opened it. It commits four named engineers — Basu, Pranjal, Aditya, Aman — to build Context Helix end to end between Monday 27 July and Friday 28 August 2026, with production deployment and go-live on Friday 4 September. Today is Tuesday 28 July: day two of twenty-five. I re-summed the workbook's only numeric column and confirm **exactly 106 engineer-days** of development (Basu 25 · Pranjal 25 · Aditya 25 · Aman 31) across 22 task rows; Week 7 carries no effort figures at all, so the commonly quoted "~20" is a headcount inference (4 engineers × 5 days), not a value in the sheet. Set against the verified scope — 223 screens, 183 of them net-new, 39 in P0, sized at 350–500 engineer-days for P0 alone and 2,000–3,000 for the full product — the plan funds between 4% and 6% of what the documentation specifies. More seriously, it is internally inconsistent in ways that are arithmetic rather than debatable: Aman is allocated 31 days into a 25-day window (124%, rising to 160% across weeks 3–4); five of the nine development workstreams the plan's own High Level Plan sheet names carry zero days on the development sheet; the workbook contains **zero** occurrences of "AgentCore", "MiCore", "login", "SSO", "Entra", "PwC", "brand", "theme", "design system", "frontend", "React", "screen", "entitlement" or "procurement"; and tenancy — the one thing Doc 02 says must "land together or not at all" — is scheduled for two days in Week 5, eighteen working days after three tracks that persist tenant-scoped data have already begun. The plan is not wrong to exist. It is a demo-grade slice wearing a production-grade vocabulary, and the single most useful thing about it is that it authorises its own revision in its own column header: "Key tasks & sub-tasks (Will be modified once Documents get finalized)". The documents are now finalised. This briefing is the reconciliation that header asks for.**

---

## 1 · Sheet 1 — `Overview`

Dimension `A1:D15`. Rows 9–15 exist as merged, empty, styled placeholders (`A11:D11` … `A15:D15`) — a section was planned and never written.

| Phase | Window | Outcome | Sheet |
|---|---|---|---|
| Week 1 — Documentation & R&D | 20–24 Jul 2026 | Complete architecture & feature documentation pack, reviewed and signed off | W1 - Documentation |
| Weeks 2–6 — Development | 27 Jul – 28 Aug 2026 | All platform features built in four parallel tracks | W2-6 - Development |
| Week 7 — Testing, Depolyment & Sign-off *(sic, `A8`)* | 31 Aug – 4 Sep 2026 | End-to-end testing, Deployment, evaluation runs, UAT, hardening, demo & sign-off | W7 - Testing & Deployment |

Title cell `A1`: *"Context Helix — Overall Project Development Plan"*. There is no phase for design, no phase for integration with AgentCore, and no phase for hypercare beyond the single W7 bullet.

## 2 · Sheet 2 — `High Level Plan` (32 items, 6 phases, **no effort column**)

This is the widest sheet and the one a partner will read. Every one of the 32 status cells reads **`Not Started`** — including items whose deliverables demonstrably exist on disk.

| # | Workstream | Task / Milestone | Key Activities | Deliverable / Artifact | Owner | Timeline | Status |
|---|---|---|---|---|---|---|---|
| — | **PHASE 1 — IDEATION & DISCOVERY** | | | | | | |
| 1 | Strategy | Define product vision, scope & principles | Problem statement, target segments, product principles, high-level scope and out-of-scope items | Product Vision Document | Prachi, Pranjal | W1 (20–24 Jul) | Not Started |
| 2 | Market Research | Market & competitive analysis | Competitor landscape, differentiation, SWOT, customer & market trends | Market Analysis Report | Aman, Pranjal, Aditya | W1 | Not Started |
| 3 | Product Strategy | Define product KPIs & success metrics | Adoption, usage, quality, performance and business-outcome metrics | Product KPI Framework | Prachi, Pranjal, Aditya, Aman | W1 | Not Started |
| — | **PHASE 2 — DOCUMENTATION & DESIGN (W1 · 20–24 Jul)** | | | | | | |
| 4 | Requirements | Business Requirements Document (BRD) | Business objectives, stakeholder & functional/non-functional requirements, scope boundaries, acceptance criteria | BRD | Pranjal | W1 | Not Started |
| 5 | Solution Design | SDD + ADD — software & architecture design | Module decomposition, service/class design, API contracts, logical & physical architecture, technology stack, deployment topology | SDD + ADD | Pranjal | W1 | Not Started |
| 6 | Data Architecture & Governance | Define data architecture, model & lifecycle | Data domains, entities, flows, ownership, retention, lineage & bitemporal model | Data Architecture + Data Model | Aman | W1 | Not Started |
| 7 | Integration & API Design | Context Connect — integration fabric & API contracts | Connector SDK, REST/DB/ETL patterns, on-prem gateway, API specs (OpenAPI), versioning & error handling | API Specifications + Integration Design | Aditya | W1 | Not Started |
| 8 | Security Architecture | Define security, compliance & access model | AuthN/AuthZ, RBAC/ABAC, encryption, secrets, audit logging, DLP, compliance path | Security Architecture + Access Control Matrix | Aditya | W1 | Not Started |
| 9 | DevOps & Environments | CI/CD design & environment strategy | Pipeline stages, Dev/Test/Prod strategy, branching, quality gates, security scans, IaC | CI/CD Design + Environment Strategy | Basu | W1 | Not Started |
| 10 | Delivery Plan | Detailed project plan & sprint roadmap | Sprint plan, dependency mapping, resource allocation, risk mitigation | Project Plan + Sprint Roadmap | Pranjal | W1 | Not Started |
| — | **PHASE 3 — DEVELOPMENT / BUILD (W2–6 · 27 Jul – 28 Aug · 5 weeks)** | | | | | | |
| 11 | Full Stack Development | Build product features end-to-end (UI/UX + APIs + services) | UI components, navigation, state management, backend services, domain logic, APIs, data access & caching — delivered full-stack per feature track | Context Helix Application (all four tracks) | Pranjal, Aditya, Aman, Basu | W2–6 | Not Started |
| 12 | Ontology, Autopilot & Platform Surfaces | Build Ontology, Helix Autopilot & platform surfaces | Semantic core & OKF *enhacement* (sic), Autopilot Mode, Catalogue Hub, Marketplace & Use-Case Hub | Context Graph + Autopilot + Catalogue/Marketplace | Pranjal | W2–6 | Not Started |
| 13 | Context Graph, Atlas & Reconciliation | Build graph core, stewardship workbench & HITL surfaces | Bitemporal context graph & retrieval, Context Atlas workbench, HITL reconciliation surfaces, context format enhancements | Context Graph + Atlas + Reconciliation surfaces | Aman | W2–6 | Not Started |
| 14 | Data Engineering | Build data pipelines & processing layer | Ingestion, transformation, validation, lineage, refresh logic, error handling & monitoring | Data Pipelines + Processing Layer | Basu | W2–6 | Not Started |
| 15 | Integrations — Context Connect + Pulse | Build connectors & change-capture | Connector framework, connector wave, Pulse event backbone, capture & freshness, retries & monitoring | Integration Services + Pulse | Basu | W2–6 | Not Started |
| 16 | Admin & Configuration | Build admin & configuration surfaces | User/admin management, configuration, audit, usage & operational controls | Admin Console / Configuration Portal | Aditya | W2–6 | Not Started |
| 17 | Security Implementation | Implement security controls | RBAC/ABAC, encryption, secrets management, audit logs, access controls & security configs | Security Implementation | Aditya | W2–6 | Not Started |
| 18 | Analytics & Observability | Instrument analytics, telemetry & monitoring | Event tracking, funnel metrics, feature usage & privacy-aware telemetry; dashboards, logs, metrics, traces, alerts & SLOs | Telemetry + Analytics + Monitoring Dashboards | Aman | W2–6 | Not Started |
| 19 | Technical Documentation | Maintain technical & product documentation | Architecture, APIs, data model, deployment, troubleshooting & user guidance kept current with as-built | Technical Documentation Pack | All | W2–6 | Not Started |
| — | **PHASE 4 — TESTING, DEPLOYMENT & SIGN-OFF (W7 · 31 Aug – 4 Sep)** | | | | | | |
| 20 | QA | Create test strategy & test cases | Test scope, cases, data, regression & automation scope, entry/exit criteria | Test Strategy + Test Cases | Pranjal | W7 | Not Started |
| 21 | QA | Execute functional & integration testing | Sprint, regression & integration testing, defect management, reporting | Test Execution Reports | Aman | W7 | Not Started |
| 22 | QA | Conduct performance & load testing | Load, stress, endurance & scalability testing, performance optimization | Performance Test Report | Basu | W7 | Not Started |
| 23 | Security Testing | Conduct security testing (SAST/DAST/Pen) | Static & dynamic analysis, penetration testing, vulnerability assessment, remediation tracking | Security Test Report + Remediation Tracker | Aditya | W7 | Not Started |
| 24 | UAT | User acceptance & business validation | UAT scripts, business scenarios, sign-off criteria, feedback, defect prioritization & closure | UAT Sign-off + Business Validation Report | All | W7 | Not Started |
| 25 | Release Stabilization | Defect remediation & release stabilization | Defect burn-down, regression cycle, release candidate validation, go/no-go readiness | Release Candidate + Defect Closure Report | All | W7 | Not Started |
| 26 | Deployment & Go-Live | Deploy to production & cut over | Prod provisioning, CI/CD release, IaC apply, smoke tests, go-live checklist, monitoring & alerts live, rollback readiness & hypercare | Production Release + Go-Live Checklist | All | W7 | Not Started |
| — | **PHASE 5 — SALES / GTM** | | | | | | |
| 27 | GTM | Develop go-to-market strategy | Target audience segmentation, messaging framework, competitive positioning, launch channels | GTM Strategy Document | Prachi | Post-build | Not Started |
| 28 | GTM | Create product marketing collateral | Product messaging, feature announcements, demo videos, sales decks, FAQs | Marketing Collateral Pack | Pranjal | Post-build | Not Started |
| 29 | Training & Enablement | Develop training & enablement materials | Team training, interactive guides, user & admin manuals, enablement sessions | Training Materials Pack | All | Post-build | Not Started |
| 30 | Communications | Execute launch communications | Launch announcement, email campaigns, partner notifications, release communications | Launch Communications Pack | All | Post-build | Not Started |
| — | **PHASE 6 — POST LAUNCH** | | | | | | |
| 31 | Product Analytics | Track adoption dashboard & product performance | Adoption, usage, satisfaction, feature engagement, operational health & value realization | Adoption Dashboard + Analytics Report | All | Post-launch | Not Started |
| 32 | Continuous Improvement | Prioritize enhancements & roadmap iteration | Feedback, support tickets, analytics, backlog, technical debt & enhancement priorities | Roadmap + Enhancement Backlog | All | Post-launch | Not Started |

**The one comment in the entire workbook is attached to `D16`** (row 11, Full Stack Development), authored by *pranjal dureja*, and it is the only statement anywhere about how 223 screens get built:

> *"Frontend and backend are combined into one full-stack scope — each resource delivers UI/UX and backend together for their track, per current AI-assisted (vibe-coding) development approach."*

This is a load-bearing assumption and it should be surfaced to leadership verbatim. It is the plan's answer to "who builds the UI", and the answer is "the same four backend engineers, with AI assistance, in the same 106 days".

**Fifth named person.** The workbook names **five** people, not four. **Prachi** owns items 1, 3 and 27 and co-leads Demo & sign-off, but has **zero** allocation on the development sheet. Basu is absent from Phase 1 entirely.

## 3 · Sheet 3 — `W1 - Documentation` (19 documents, Mon 20 – Fri 24 Jul 2026)

Target dates are stored as Excel serials; resolved against the 1900 epoch (`1899-12-30 + n`):

| # | Document | Purpose | Target date | Primary | Secondary |
|---|---|---|---|---|---|
| 1 | 01 · RBAC & Approval Workflows | Who can do what, and who signed off | **Tue 21 Jul** (46224) | Pranjal | Aditya |
| 2 | 02 · Tenancy, Isolation & Visibility | Who sees what; where data lives | Tue 21 Jul | Pranjal | Aditya |
| 3 | 03 · Credentials & Secrets | How source credentials are stored & rotated | Tue 21 Jul | Pranjal | Aditya |
| 4 | 04 · Context Connect — Integration Fabric | Every enterprise integration pattern | **Wed 22 Jul** (46225) | Pranjal | Basu |
| 5 | 05 · Context Pulse — Change Capture | Keeping lakes true as sources change | Wed 22 Jul | Pranjal | Basu |
| 6 | 06 · Lifecycle, Environments & Promotion | Dev→Test→Prod for context | **Thu 23 Jul** (46226) | Pranjal | Aditya |
| 7 | 07 · Consumption & Agent Gateway | How agents consume, governed | Thu 23 Jul | Pranjal | Aditya |
| 8 | 08 · Catalogue Hub — Models & Tools | Governed registry for the AI plane | Thu 23 Jul | Pranjal | Aman |
| 9 | 09 · Security, Compliance & Audit | The CISO & auditor view | Thu 23 Jul | Pranjal | Aditya |
| 10 | 10 · Platform Infrastructure & Scale | Reference deployment & reliability | Thu 23 Jul | **Basu** | Pranjal |
| 11 | 11 · Context Graph — Semantic Core | The brain: ontology, time, retrieval | Thu 23 Jul | **Aman** | Pranjal |
| 12 | 12 · Context Atlas — Stewardship Workbench | Human-in-the-loop at scale | Thu 23 Jul | **Aman** | Pranjal |
| 13 | 13 · Marketplace & Ecosystem | Distribution: packs & internal exchange | Thu 23 Jul | Pranjal | Aman |
| 14 | 14 · Use-Case Expansion & New Capabilities | Beyond chat: the growth thesis | **Fri 24 Jul** (46227) | Pranjal | Aditya, Aman |
| 15 | 15 · Helix Autopilot | Conversational, plan-first context engineering | Fri 24 Jul | Pranjal | Aditya |
| 16 | **16 · Observability, Evaluation & Guardrails** | Health, quality & safety of the platform | Fri 24 Jul | **Aditya** | Pranjal, Aman |
| 17 | **17 · Software Design Document (SDD)** | Detailed design for the build teams | Fri 24 Jul | **Aditya** | Pranjal |
| 18 | **18 · Business Requirements Document (BRD)** | Business needs, scope & success criteria | Fri 24 Jul | Pranjal | Aman |
| 19 | **19 · Architectural Design Document (ADD)** | System architecture & technical blueprint | Fri 24 Jul | Pranjal, Basu | Aman, Aditya |

**W1 has no effort column.** Pranjal is nominated primary owner of **14 of 19** documents in a five-day week. What was actually delivered into `C:\Users\durej\Downloads\helixdocx\helixdocx\` is **891,308 bytes** of markdown across the nineteen numbered documents `00`–`18` (roughly 130,000 words), with filesystem creation timestamps of 22–24 Jul 2026. That is measurement, not judgement — but it corroborates the "AI-assisted (vibe-coding)" note on `D16` and should inform how the same approach is costed for code.

**Numbering diverged from the plan, and the divergence matters.**

| Plan slot | What actually shipped |
|---|---|
| `16 · Observability, Evaluation & Guardrails` | shipped as `17_Observability_Evaluation_and_Guardrails.md` (107,065 bytes) |
| — *(no slot)* | **`16_Product_UIUX_Strategy_and_Platform_Design.md` (115,391 bytes)** — the 223-screen inventory, the largest single source of build scope, **written by nobody the plan named, to no plan line item** |
| — *(no slot)* | `18_The_Context_Learning_Loop.md` (44,158 bytes) |
| — *(no slot)* | `00_Executive_Summary_and_Roadmap.md` (174,931 bytes) |
| — *(no slot)* | `Adoption.md` + `Adoption_Workflows.md` (119,007 bytes) — the AgentCore↔Helix seam in business terms |
| `17 · SDD` | delivered as `Context_Helix_SDD.docx` |
| `18 · BRD` | **not present** at `helixdocx\` or `SemanticPlatform\` — unknown; must be obtained from the delivery lead |
| `19 · ADD` | **not present** as a document; `CH_Architecture (1).pptx` and `Context_Helix_Architecture.pptx` may be the proxy — unknown, must be confirmed |

Sheet 2's Phase 1/2 deliverables — Product Vision Document, Market Analysis Report, Product KPI Framework, API Specifications (OpenAPI), Security Architecture + Access Control Matrix, CI/CD Design + Environment Strategy — were not found at either evidence location on this machine. They may exist in SharePoint; that is an unknown, not a finding.

## 4 · Sheet 4 — `W2-6 - Development` (Mon 27 Jul – Fri 28 Aug 2026) — **the only costed sheet**

Header `C2` carries the plan's own escape clause: *"Key tasks & sub-tasks **(Will be modified once Documents get finalized)**"*.

| Owner | Feature / Module | Key tasks & sub-tasks | Window | Effort (days) |
|---|---|---|---|---|
| **TRACK A — BASU · Data & Integration (Context Connect + Context Pulse)** | | | | |
| BASU | Connector framework (SDK) | Connector contract (test / discover / read / capture / health); scheduling, retries, checkpointing; connection usage scoping; health board | W2 · 27–31 Jul | 5 |
| BASU | Connector wave | Support for ERPs, CRMs, DBs; generic REST (OpenAPI-driven); SFTP + object storage; SharePoint/document store | W3 · 3–7 Aug | 5 |
| BASU | Pulse event backbone | Change-event envelope + queue; polling & watermark tiers; schema-drift detection; incremental re-derivation hooks | W4 · 10–14 Aug | 5 |
| BASU | Pulse capture & freshness | Webhook tier; document events; system-of-record drift checks; freshness badges & sync policies | W5 · 17–21 Aug | 5 |
| BASU | Connector hardening & Pulse reliability | Error-queue tuning, replay & backfill, connector certification tests, freshness SLO hardening, connector docs | W6 · 24–28 Aug | 5 |
| | | | **Track A total** | **25** |
| **TRACK B — PRANJAL · Ontology, Autopilot & Platform Surfaces** | | | | |
| PRANJAL | Context Graph — semantic core | Typed edge vocabulary + type registry; source-wise sub-ontologies; Reconciliation Agent (matchers + proposals); executable-rule schema | W2 · 27 Jul–3 Aug | 5 |
| PRANJAL | Helix Autopilot | Brief→Plan→Approve→Execute flow; plan artifact + mediation checkpoint; resident Q&A; session memory (DB/Redis); file uploads in chat | W3–W4 · 3–14 Aug | 7 |
| PRANJAL | Catalogue Hub | Model registry + task-slot routing + budgets; reference tools (FX, fiscal/working-day calendar); skills shelf skeleton | W4 · 10–14 Aug | 3 |
| PRANJAL | Marketplace & Use-Case Hub | Internal context exchange (listing anatomy, request→grant); Consumer Registry; pack export/import format; Analytics command-view upgrades | W5 · 17–21 Aug | 5 |
| PRANJAL | Autopilot & surfaces hardening | Plan-quality tuning, Catalogue/Marketplace polish, cross-surface UX fixes, performance & caching, resident memory tuning | W6 · 24–28 Aug | 5 |
| | | | **Track B total** | **25** |
| **TRACK C — ADITYA · Governance, Lifecycle & Consumption** | | | | |
| ADITYA | RBAC | Persona Models; scoped role bindings (org/domain/workspace/lake); page-level access map; auth hardening | W2 · 27–31 Jul | 5 |
| ADITYA | Approval Engine | Maker–checker request/route/decide; gates: connection, Dev→Test, Test→Prod, share; self-approval prohibition; escalation ladder | W3 · 3–7 Aug | 5 |
| ADITYA | Lifecycle & environments | Dev/Test/Prod lake instances; promotion pipeline with eval + conformance gates; versioning, changelog, rollback pointer | W4 · 10–14 Aug | 5 |
| ADITYA | Consumption Gateway | Service accounts + scoped expiring tokens; grants with masking policy; Test-pinned UAT grants; instant revocation | W5 · 17–19 Aug | 3 |
| **ADITYA** | **Tenancy & credentials** | **Org scoping + row-level isolation pattern; secrets vaulting** | **W5 · 20–21 Aug** | **2** |
| ADITYA | Governance & consumption hardening | Approval edge-cases, promotion-gate tuning, token/grant revocation tests, tenancy isolation checks, audit-log completeness | W6 · 24–28 Aug | 5 |
| | | | **Track C total** | **25** |
| **TRACK D — AMAN · Context Graph, Atlas, Cross Cutting** | | | | |
| AMAN | Bitemporal + graph retrieval | Effective/record time on concepts & edges; as-of resolution; seed + edge-walk serving path (PostgreSQL + pgvector); conflict lens on graph | W3 · 3–7 Aug | 5 |
| AMAN | Context format enhancements | Type registry & templates (incl. executable Decision Rules); frontmatter schema upgrades; standards-aligned serialization; index/link integrity | W2 · 27–31 Jul | 5 |
| AMAN | Context Atlas workbench | Structured editors (no-YAML): rule/metric/glossary forms; Business Glossary face; review queues + assignments; change proposals with semantic diff | W3–W4 · 3–14 Aug | 8 |
| AMAN | HITL reconciliation surfaces | Conflict cards (identity/overlap/collision); provenance panel; drift queue; document side-by-side viewer | W4 · 12–14 Aug | 3 |
| AMAN | Evaluations & Observability | Golden-suite generator; judge-based eval harness + certificates; anti-pattern shield tuning; Connect/Pulse document pipeline support | W5 · 17–21 Aug | 5 |
| AMAN | Graph, Atlas & evaluation hardening | Retrieval performance tuning, reconciliation queue polish, eval golden-suite expansion, observability dashboards finalized | W6 · 24–28 Aug | 5 |
| | | | **Track D total** | **31** |

### 4.1 The effort arithmetic, re-derived

I summed **column E of `sheet4.xml`, 22 populated cells across four merged track blocks** — nothing else in the workbook carries a number.

```
Track A · BASU     5 + 5 + 5 + 5 + 5          = 25
Track B · PRANJAL  5 + 7 + 3 + 5 + 5          = 25
Track C · ADITYA   5 + 5 + 5 + 3 + 2 + 5      = 25
Track D · AMAN     5 + 5 + 8 + 3 + 5 + 5      = 31
                                          -------
GRAND TOTAL (W2–W6 development)              106 engineer-days
```

**Capacity check.** W2–W6 is 25 working days (5 weeks × 5, no public holidays declared in the sheet). Basu, Pranjal and Aditya are each loaded to exactly 25/25 = **100%** — a plan with zero slack, zero meeting time, zero code review and zero defect allowance. **Aman is loaded to 31/25 = 124%**, and the concentration is worse than the average: his W3–W4 window (10 working days) carries *Bitemporal + graph retrieval* (5) + *Context Atlas workbench* (8) + *HITL reconciliation surfaces* (3) = **16 days into 10 = 160%**. Track D is arithmetically undeliverable as written. Two smaller overlaps exist in Track B (Context Graph runs to 3 Aug while Autopilot starts 3 Aug) and Track D's rows are also listed out of chronological order (W3 above W2).

**W1 and W7 are uncosted.** The frequently quoted "~106 dev + ~20 test/deploy = 126" is therefore **106 measured + 20 inferred**. The 20 is `4 engineers × 5 days of Week 7`, not a figure the sheet states. Say so when you quote it.

## 5 · Sheet 5 — `W7 - Testing & Deployment` (Mon 31 Aug – Fri 4 Sep 2026)

Column `C` is headed **`Days`** but contains **date ranges**, not day counts — a defect worth fixing in the source.

| Activity | Scope | "Days" (as stored) | Span | Lead | Support |
|---|---|---|---|---|---|
| End-to-end integration testing | Full journey: connect → compose (Autopilot) → reconcile → Atlas review → promote → publish → share → consume; all tracks exercised together | 31 Aug–1 Sep | 2 | Pranjal | All |
| Evaluation runs & accuracy report | Golden suites executed against Test candidates; judge-graded results; regression vs baseline; accuracy report | 31 Aug–2 Sep | 3 | Aman | All |
| Governance & security verification | RBAC page-map checks per persona; approval matrix walkthrough; tenancy isolation checks; secrets handling review | 1–2 Sep | 2 | Aditya | All |
| Data & sync reliability testing | Connector matrix runs; Pulse sync storms; schema-drift scenarios; freshness SLO verification; failure/retry behaviour | 1–2 Sep | 2 | Basu | All |
| UAT — Playground & consumer agents | Business-style Q&A via Playground; external consumer flow with Test-pinned grants; feedback logged as change requests | 2–3 Sep | 2 | All | — |
| Bug fixes & hardening | Defect triage and closure; performance passes; final documentation refresh against as-built | 2–4 Sep | 3 | All | — |
| **Deployment to production** | Prod environment provisioning, CI/CD release pipeline, IaC apply, smoke tests & rollback readiness | 3–4 Sep | 2 | Basu | All |
| **Go-live & cutover** | Go-live checklist, config & data cutover, monitoring/alerts live, hypercare handover | 4 Sep | 1 | Basu | All |
| Demo & sign-off | End-to-end product demo; accuracy & governance evidence pack; go/no-go and next-phase decisions | 4 Sep | 1 | Pranjal, Prachi | All |

Sum of spans = **18 activity-days**. Basu personally leads three of the nine activities (5 lead-days) while also being "All" on bug-fixing and UAT. **Production provisioning, IaC apply, cutover, the last bug fix and the sign-off demo all land on Friday 4 September** — no stabilisation window, no soak, no rollback rehearsal separate from the cutover itself. Production deployment *begins* (3 Sep) before defect closure *ends* (4 Sep) and on the same day UAT concludes.

## 6 · The week-by-week timeline, with actual dates

| Week | Dates | Weekdays | Content | Status as of Tue 28 Jul 2026 |
|---|---|---|---|---|
| W1 | Mon 20 – Fri 24 Jul 2026 | Mon–Fri | 19 documents; Phase 1 + Phase 2 of the High Level Plan (10 further items) compressed into the same 5 days | **Complete in substance** — 19 numbered docs on disk, created 22–24 Jul. Two named deliverables (BRD, ADD) not located. Tracker still says "Not Started". |
| W2 | Mon 27 – Fri 31 Jul | Mon–Fri | Four tracks start simultaneously: Connector SDK (Basu) · Context Graph semantic core (Pranjal) · RBAC (Aditya) · Context format (Aman) | **In flight — today is day 2 of 25** |
| W3 | Mon 3 – Fri 7 Aug | Mon–Fri | Connector wave · Autopilot begins · Approval Engine · Bitemporal + Atlas begins | |
| W4 | Mon 10 – Fri 14 Aug | Mon–Fri | Pulse backbone · Catalogue Hub · Lifecycle & environments · Atlas cont. + HITL | |
| W5 | Mon 17 – Fri 21 Aug | Mon–Fri | Pulse capture · Marketplace · Consumption Gateway (17–19) **+ Tenancy & credentials (20–21)** · Evaluations | |
| W6 | Mon 24 – Fri 28 Aug | Mon–Fri | Hardening in all four tracks | |
| W7 | Mon 31 Aug – Fri 4 Sep | Mon–Fri | Integration test · evals · governance verification · UAT · bug fixes · **production deployment · go-live · sign-off** | |
| Post-build | undated | | GTM, collateral, training, launch comms | |
| Post-launch | undated | | Adoption dashboard, continuous improvement | |

## 7 · The scheduling inversion — verified, quoted, and dated

**The claim is true.** The row, transcribed exactly from `xl/worksheets/sheet4.xml`, row 20:

```
A20 = ADITYA
B20 = Tenancy & credentials
C20 = Org scoping + row-level isolation pattern; secrets vaulting
D20 = W5 · 20–21 Aug
E20 = 2
```

That is **Thursday 20 and Friday 21 August 2026** — the fourth day of the fifth development week, with one week of hardening left.

The tracks that consume tenancy start on **Monday 27 July**, eighteen working days earlier:

- `A4/B4/D4` — **BASU · Connector framework (SDK) · W2 · 27–31 Jul**, whose own task text includes *"connection usage scoping"* — scoping that has no scope model to hang on until 20 August.
- `A10/B10/D10` — **PRANJAL · Context Graph — semantic core · W2 · 27 Jul–3 Aug** — concepts and edges are tenant-owned tables; every one needs `org_id` and a policy.
- `A16/B16/C16/D16` — **ADITYA · RBAC · W2 · 27–31 Jul**, task text *"scoped role bindings (org/domain/workspace/lake)"* — bindings are *defined by* the scope hierarchy that "Tenancy" delivers three weeks later.
- `A24/B24/D24` — **AMAN · Context format enhancements · W2 · 27–31 Jul**.

`02_Tenancy_Isolation_and_Visibility.md:247` is unambiguous about why this ordering cannot hold:

> *"Move persistence to Postgres (Doc 10 prerequisite); enable RLS **with `FORCE`**, create the `app_current_org()` accessor and the non-owning `app_rw` role, make tenant-scoped unique keys and FKs composite, and switch the pooler to transaction mode with parameterised local context — **these land together or not at all**."*

And `:93`: *"The application connects as a dedicated, non-owning `app_rw` role with `NOBYPASSRLS`, never as a superuser… A `BYPASSRLS` or superuser application role silently voids every policy here."* Doc 02 `:249` adds that the isolation CI suite must exist *"**before** any second real tenant exists"*. Doc 02 §3.9 (`:216–:229`) specifies a thirteen-row threat model whose tests include **seven distinct CI assertions** plus a pooler-configuration deploy check; §5 lists **nine P0 items** for tenancy alone. Two days for "Org scoping + row-level isolation pattern; secrets vaulting" — three separate disciplines, one of which is an entire design document (`03_Credentials_and_Secrets_Management.md`) — is a placeholder, not an estimate.

**The correct order** (per Doc 16 §10 line 718 and Doc 02 §4): executable DDL → database topology, `FORCE` RLS and the non-owning role → identity, bindings and `/me/capabilities` → the P0 chrome → the Approval Engine → the promotion pipeline. Doc 16 line 718 is explicit that the chrome comes first: *"No scope or stage in the UI at all. **Every screen below is ambiguous until this ships**… Build first: chrome bar + `/me/capabilities` + acting-binding chip."* Retrofitting `org_id`, composite FKs and RLS policies across 189 tables and four tracks' worth of code written in weeks 2–5 is not a two-day task in week 5; it is a rewrite.

## 8 · Gap analysis — the plan against the 17 workstreams

Bands from the reconciliation layer: S ≤4 engineer-weeks · M 5–15 · L 16–40 · XL >40.

| # | Workstream | Band | Plan line item | Days funded |
|---|---|---|---|---|
| 1 | Platform foundation — schema, RLS tenancy, migrations, CI assertions | **XL** | `sheet4` row 20 only (partial) | **2** |
| 2 | Identity, bindings, `/me/capabilities` | L | `sheet4` row 16 "RBAC" | 5 |
| 3 | Approval Engine | L | `sheet4` row 17 | 5 |
| 4 | **Common login + product picker + entitlement** | M | **NONE** | **0** |
| 5 | Context Connect — SDK + 13 T1 connectors + on-prem runtime | **XL** | `sheet4` rows 4, 5, 8 | 15 |
| 6 | Context Pulse — six capture tiers, backbone, DLQ/replay | L | `sheet4` rows 6, 7 | 10 |
| 7 | Context Graph — bitemporal, pgvector, type registry, reconciliation | L | `sheet4` rows 10, 23, 24 | 15 |
| 8 | Context Atlas — 23 screens | **XL** | `sheet4` rows 25, 26 | 11 |
| 9 | Lifecycle / Promotion / Release — 24 screens, *"the single largest functional build"* | **XL** | `sheet4` row 18 | **5** |
| 10 | Consumption Gateway — OAuth2 issuer, PEP, masking, MCP hardening | L | `sheet4` row 19 | 3 |
| 11 | Catalogue Hub | M–L | `sheet4` row 12 | 3 |
| 12 | Autopilot | L | `sheet4` row 11 | 7 |
| 13 | Assurance — evals, Anti-Pattern Shield, OTel spine, six cost meters | L–XL | `sheet4` row 27 (partial) | 5 |
| 14 | **Learning Loop** | M | **NONE** (and `18_The_Context_Learning_Loop.md` has no W1 slot either) | **0** |
| 15 | Marketplace / Packs | M | `sheet4` row 13 | 5 |
| 16 | **PwC design system + AgentCore restyle** | M | **NONE** — zero occurrences of PwC/brand/theme/design system | **0** |
| 17 | **Infra / IaC / K8s / observability / DR** | L | W1 *document* only (`sheet2` #9, Basu); build side is `sheet5` "Deployment to production" | **0 in W2–6** |

### 8.1 Every workstream with **no line item at all**

1. **Common login, product picker and per-tenant entitlement** — the client's requirement #1 and #3. Zero words in the workbook.
2. **AgentCore / MiCore integration of any kind** — shared Postgres/Alembic, Redis, Blob, Model catalogue, MCP catalogue, RBAC alignment (Department Admin ≈ Workspace Admin), non-regression testing. Zero.
3. **Frontend framework, design system, component library, PwC theming, AgentCore restyle** — requirement #6. Zero. The only frontend statement in the workbook is the `D16` "vibe-coding" comment.
4. **Infrastructure / IaC / Kubernetes / networking / DR** as a *build* activity in W2–6. Basu's 25 days are 100% connectors and Pulse; infrastructure gets two days on 3–4 September.
5. **Data migration** — POC → product, or MVP → production (Doc 10's migration map appears only as a W1 documentation bullet).
6. **Independent security review / penetration-test procurement** — SAST/DAST/Pen appears as a W7 *activity* (`sheet2` #23, `sheet5` row 3) but with no vendor, no lead time and no remediation window before go-live the same week.
7. **Procurement and long-lead items** — Azure OpenAI Modified Abuse Monitoring approval (gates lawful serving), font licensing, Key Vault topology, SME authoring capacity. Zero.
8. **Root / Platform Operations console** — screen group O, 8 screens, explicitly *a separate application*. Zero.
9. **Decision Ledger, Audit & Compliance surfaces** — screen group L, 13 screens. Appears only as the hardening bullet *"audit-log completeness"*.
10. **Admin & Configuration surfaces** — named as `sheet2` #16 with a deliverable ("Admin Console / Configuration Portal") but carries **zero days** on `sheet4`.
11. **Data Engineering** — named as `sheet2` #14 (Basu) with a deliverable, **zero days** on `sheet4`.
12. **Technical Documentation** — named as `sheet2` #19, **zero days**.
13. **Accessibility / WCAG, internationalisation, browser support** — zero.
14. **Test automation harness, CI test gates, performance baseline** — W7 only.

**Internal inconsistency worth naming to the client:** `sheet2` declares **nine** development workstreams (#11–#19); `sheet4` funds **four tracks**. Five of the nine — Data Engineering, Admin & Configuration, Security Implementation (beyond RBAC/tenancy), Analytics & Observability (beyond one 5-day item) and Technical Documentation — have named owners and named deliverables on the summary sheet and **no effort allocation** on the costed sheet. A partner reading `sheet2` alone will believe those are funded.

### 8.2 The 223 screens against the plan

Screen groups and their coverage (counts verified programmatically against `16_Product_UIUX_Strategy_and_Platform_Design.md`, per-group detail tables; totals reconcile to line 211: **223 · 🟢8 / 🟡32 / 🔴183 · P0 39 · P1 90 · P2 67 · P3 27**):

| Group | Screens | Nearest plan line item |
|---|---|---|
| A · Shell & Dashboard | 11 (4 × P0) | **none** — "platform surfaces" in Track B means Catalogue/Marketplace, not the shell |
| B · Identity, Access & Approvals | 20 | Track C rows 16, 17 (10 d) |
| C · Tenancy & Super Administration | 9 | Track C row 20 (2 d) |
| D · Connect | 11 | Track A |
| E · Composer & Autopilot | 8 | Track B row 11 |
| F · Context Graph | 14 | Tracks B/D |
| G · Context Atlas | 23 | Track D rows 25, 26 (11 d) |
| H · Context Pulse | 11 | Track A |
| I · Release, Promotion & Rollback | 24 | Track C row 18 (5 d) |
| J · Gateway, Grants & Consumers | 11 | Track C row 19 (3 d) |
| K · Context Playground | 4 | **none** (W7 UAT mentions it) |
| L · Decision Ledger, Audit & Compliance | 13 | **none** |
| M · Catalogue Hub | 15 | Track B row 12 (3 d) |
| N · Assurance | 9 | Track D row 27 (5 d) |
| O · Platform Operations *(separate console, Root only)* | 8 | **none** |
| P · Marketplace & Ecosystem | 11 | Track B row 13 (5 d) |
| Q · Analytics & Executive View | 7 | one bullet in Track B row 13 |
| R · New Consumer Surfaces | 7 | **none** |
| S · Public, Cross-Cutting & State Screens | 7 | **none** |
| T · Interaction patterns | 0 | n/a |
| **Total** | **223** | |

**Fifty screens across six groups (A, K, L, O, R, S) have no line item of any kind.** Group A is the one Doc 16 §10 says must be built *first*, because *"every screen below is ambiguous until this ships"*. Group O is a second application.

Arithmetic for the partner slide: **106 engineer-days ÷ 183 net-new screens = 0.58 engineer-days per screen** — and that 0.58 must also pay for the semantic core, the connector SDK, the approval engine, the promotion pipeline, the Gateway, bitemporality and the evaluation harness. Against a P0-only band of 350–500 engineer-days and a full-product band of 2,000–3,000, the plan funds **21–30% of P0** and **3.5–5.3% of the whole**.

## 9 · Personas, deliverables and assumptions the design docs have since superseded

**Verified: the "Auditor" persona claim is correct.** `sheet3` cell `D3` still describes Doc 01 as covering *"Personas (Super/Org/Domain/Ws Admin, Creator, Reviewer, Consumer, **Auditor**)"*. The delivered document deletes it, three times:

- `01_RBAC_and_Approval_Workflows.md:208` — *"`ledger.read` is deliberately a free-standing capability, not a persona. **There is no "Auditor" role in the product.**"*
- `:504` — *"**Rule:** there is no Auditor persona. `ledger.read` is a **capability**, granted where needed and expiring by default."*
- `:541` — *"**Drop the `auditor` persona**, converting any existing auditor to a `ledger.read` capability grant."*

**A second, larger persona error in the same cell.** `D3` lists four admin personas — Super / Org / Domain / Ws Admin. Doc 01 `:163` defines **six human personas** (Super Admin · Domain Admin · Workspace Admin · Creator · Reviewer · Consumer) plus three non-persona identities (Service Account, Root, Autopilot), and `:118` states: *"We deliberately do not mint a persona per level (**no separate "Domain Admin" role**, no "Lake Admin")"*, with `:120` clarifying *"Workspace Admin bound at a Domain is what the UI labels 'Domain Admin' — **presentation, not a new role**."* There is **no "Org Admin"** anywhere in Doc 01. So the plan's persona list has one role that never existed (Org Admin), one that is a UI label rather than a role (Domain Admin), and one that was explicitly deleted (Auditor) — and Aditya's Week 2 "RBAC — Persona Models" task is scheduled against that list.

**Other superseded or now-doubtful assumptions:**

| Plan text | Superseded by |
|---|---|
| `sheet2` `D17`: *"Semantic core & OKF **enhacement**"* | Holds — the OKF engine is genuinely portable POC IP. Fix the typo. |
| `sheet4` `C27`: *"**anti-pattern shield tuning**"* | The Anti-Pattern Shield is greenfield — compiler output across eight rule classes with no prior implementation. "Tuning" implies an artefact that does not exist. |
| `sheet2` `E10` deliverable *"Data Architecture + Data Model"* (Aman, W1) | Delivered as `Context_Helix_Data_Architecture.docx`, **v2.0, 48 tables** — which contradicts the 189-table executable SQL pack and the 191-table SDD/PPTX figure. A W1 deliverable produced *by the plan* is now one of the three competing data models nobody has ruled on. |
| `sheet3` #17/#18/#19: SDD, BRD, ADD as W1 documents | SDD delivered as `.docx`; **BRD and ADD not located** at either evidence location. |
| `sheet3` #16 slot: *"16 · Observability, Evaluation & Guardrails"* | Shipped as file **17**; file **16** turned out to be the 115 KB UI/UX strategy carrying the entire 223-screen scope, written to no line item. |
| All 32 status cells: *"Not Started"* | W1 demonstrably delivered. The tracker has not been updated since `2026-07-17T07:06:14Z`. |
| `sheet4` `C2`: *"(Will be modified once Documents get finalized)"* | **Now triggered.** The documents are finalised and are 5–20× larger in scope than the task rows assume. |
| `sheet1` `A8`: *"Depolyment"*; `sheet2` `D17`: *"enhacement"*; trailing whitespace in `B5`, `B11`, `B12`, `B13`, `B14`, `C20`, `F9`, `G8`, `G2` | Cosmetic, but this file goes to a client. |

**One correction the plan deserves credit for:** its Week-1 documentation sequence, its four-track decomposition and its choice of owners map cleanly onto the product's actual shape. Tracks A, B, C and D are the right *shape*. The defect is depth and sequence, not structure — which means the plan can be extended rather than replaced.

## 10 · How to reconcile without competing

The plan is in execution and four colleagues are working to it today. The build strategy should therefore **absorb it, not shadow it**:

1. **Adopt the four tracks and their owners verbatim** as the Helix delivery spine, and add the four missing tracks the workbook has no room for: **Track E — Platform Foundation** (schema, RLS, migrations, CI assertions), **Track F — Experience** (design system, PwC tokens, shell/chrome, AgentCore restyle), **Track G — Seam** (common login, product picker, entitlement, shared services, non-regression), **Track H — Infrastructure** (IaC, environments, observability, DR).
2. **Re-label W7.** "Deployment to production" and "Go-live & cutover" against 4–6% of the specified product is a naming problem more than a schedule problem. If the intent is an internal pilot on a demo-grade slice, say *internal pilot* — the plan then becomes honest and defensible rather than 20–30× short.
3. **Invoke the plan's own escape clause.** `sheet4!C2` authorises re-planning once the documents are finalised. Use it; it costs no political capital.
4. **Move tenancy to W2 as a hard gate** and treat every track that persists tenant data as blocked behind it.
5. **Fix the Aman over-allocation before week 3**, when it becomes 160%.

---

## Decisions required

1. **Is Week 7 "Deployment to production" a real production go-live or an internal pilot?** Everything downstream — security review, procurement lead times, DR, hypercare, PwC brand sign-off — changes on this answer. *Owner: partner + delivery lead. Needed: this week.*
2. **Which data model is the build target — 189, 191 or 48 tables?** A W1 deliverable produced by this very plan (`Context_Helix_Data_Architecture.docx`, v2.0, 48 tables) contradicts the 189-table executable pack. No track can safely persist anything until this is ruled. *Owner: architect. Needed: before W3.*
3. **Approve re-sequencing tenancy/RLS/bindings into W2 as a gate**, and accept the resulting slip in Tracks A, B and D. *Owner: delivery lead.*
4. **Fund or descope the four absent tracks** (Foundation, Experience, Seam, Infrastructure). If they are not funded, requirements 1, 3 and 6 from the client cannot be met at any date.
5. **Rebalance Track D** — 31 days into 25, and 16 into 10 across W3–W4. Either move *HITL reconciliation surfaces* out of Aman's track or extend the window.
6. **Correct the persona vocabulary in `sheet3!D3`** to Doc 01's six personas, delete "Auditor" and "Org Admin", and note Domain Admin as a scope label. Aditya's W2 "Persona Models" task should not start from the old list.
7. **Ratify the "vibe-coding" full-stack assumption explicitly**, or replace it with a staffed frontend/design workstream. It is currently a cell comment carrying the entire 183-screen UI build.
8. **Assign an owner to the 223-screen inventory** (`16_Product_UIUX_Strategy_and_Platform_Design.md`). It is the largest scope document in the pack and it has no line item, no owner and no W1 slot.
9. **Update the status column.** Thirty-two rows reading "Not Started" eleven days after W1 delivered is a governance signal in itself.

## Open questions

1. **Do the BRD and ADD exist?** Not present at `C:\Users\durej\Downloads\helixdocx\helixdocx\` or `C:\Users\durej\Downloads\SemanticPlatform\`. Unknown — must be obtained from Pranjal / the delivery lead. Same for the Product Vision Document, Market Analysis Report, Product KPI Framework, OpenAPI specifications, Security Architecture + Access Control Matrix and CI/CD Design.
2. **Who authored `16_Product_UIUX_Strategy_and_Platform_Design.md`, `18_The_Context_Learning_Loop.md`, `00_Executive_Summary_and_Roadmap.md`, `Adoption.md` and `Adoption_Workflows.md`?** None has a plan line item. Unknown — must be obtained from the team.
3. **Who is Prachi, and what is her role?** She owns product vision, KPIs and GTM and co-signs the demo, but has zero development allocation and no surname in the workbook. Unknown.
4. **Are there public holidays, leave or partial allocations in the 25-day window?** The sheet assumes 5/5 availability for five consecutive weeks. Unknown — must be obtained from resourcing.
5. **Is this the current version of the plan?** Last modified `2026-07-17T07:06:14Z`. A newer copy may exist in SharePoint or Teams. Unknown.
6. **What is the intended relationship between `sheet2` (32 items, uncosted) and `sheet4` (22 tasks, 106 days)?** Five `sheet2` development workstreams carry deliverables but no days. Is `sheet2` aspirational, or is `sheet4` incomplete?
7. **Was Week 7's "Deployment to production" costed against a target environment that exists?** No Azure subscription, resource group, cluster or region is named anywhere in the workbook. Unknown — must be obtained from Basu / infrastructure.
8. **What happens to the plan's four tracks when AgentCore integration, the common login and PwC theming are added?** Those are the client's requirements 1, 2, 3 and 6 and they appear nowhere in the plan of record — so there is currently no engineer, no week and no day allocated to any of them.
