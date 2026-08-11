# Gap-Fill 2 · The Adoption Pack — the AgentCore-to-Helix Seam Nobody Opened

**The Adoption pack is the single most useful integration document in the whole Helix corpus, and no discovery analyst read it. Its section 6.1 defines six standard invocation points — ENRICH, VALIDATE, DECIDE, ROUTE, HITL, OBSERVE — that turn the vague slogan "AgentCore agents become ordinary Helix Gateway consumers" into a six-clause, testable contract, and its section 6.2 supplies a ready-made end-to-end integration test (P2P invoice processing) with real numbers, real tolerances and a real authority chain. Three findings dominate. First, AgentCore already ships components that map one-to-one onto five of the six points — `OCR/ocr_extractor.py`, `mcp/mcp_node.py`, `logic/conditional_router.py`, `HumanInTheLoop/human_approval.py`, the Langfuse binding — so the seam is far shorter than anyone has assumed; the work is mostly *moving rules out of AgentCore components and into Helix*. Second, the seam has two hard blockers that are not opinions: AgentCore's MCP client implements only SSE and STDIO transports with a *static* Key Vault headers dict and no OAuth refresh, which collides head-on with Doc 07's 1-hour client-credentials token model; and the OBSERVE point requires a Ledger-to-trace join on `span_id`, an identifier that appears zero times in the 5,383 lines of Helix SQL. Third, and commercially: **Motherson is a named Helix target client (Adoption.md §5 and workflows 29 and 30) and is simultaneously hard-coded into AgentCore** — `<title>MiCore</title>`, `mothersonLogo.svg`, `MiCore.support@motherson.com`, and a literal `if company_name.lower() == "motherson"` branch carrying verified corporate facts in the MiBuddy system prompt. The "each product independently sellable" requirement therefore has an unstated commercial dimension: the two products already share an account, and one of them is branded after it.**

---

## 1 · The six invocation points, precisely

Adoption.md §6.1 (lines 126–137) is a six-row table. Each row is a *place in running code* where a workflow stops and asks the governed context layer a question. Adoption_Workflows.md line 20 states the rule that makes this an engineering contract rather than marketing: *"There is no chatbot anywhere in these forty. 'Asking Helix' means an API call inside a workflow, not a person typing."*

Below, each point is restated precisely, mapped to the Helix surface that must serve it (Doc 07 §3.3/§3.8, Doc 14 §4.1/§4.3), to the Gateway scope it needs, and to the AgentCore component that would host it today.

| Tag | Precise definition (Adoption.md §6.1) | Helix surface | Gateway scope | AgentCore host component |
|---|---|---|---|---|
| **ENRICH** | Extracted fields are scored against governed vocabulary and specs (valid vendor names, GL codes, ICD codes, part numbers). Every field gets a confidence score; fields below a **governed floor** route to a human verify queue — the rest never see a human. | Mode-2 primitives: `search(query)`, `get_concept(path)`, `index` (Doc 07 §3.8, line 105) | `search:read` + `concept:read` — **both named on disk** (Doc 07 §3.1, line 19) | `components/OCR/ocr_extractor.py` (`OCRExtractorNode`, "Document OCR Extractor") + `components/mcp/mcp_node.py` |
| **VALIDATE** | Deterministic rule checks — 3-way match, eligibility, spec compliance, duplicate detection — executed against **governed rules with tolerances** ("qty ±2%, price ±1%" is a versioned rule, not a hard-coded constant). | Mode-1 `ask(question)` for narrative validation; the executable **Decision Rule** artefact (Doc 11 §3.1) for deterministic tiers | `answer:read` (named). A deterministic rule-evaluation scope is **unnamed — must be obtained from a scope registry that does not exist**; recommend `rule:evaluate` | `components/mcp/mcp_node.py` or `components/tools/api_request.py` |
| **DECIDE** | **Governed Decision Evaluation** (Doc 14 §4.3): structured facts in → **policy-determined action + authority chain + full evaluation trace** out. The agent stops recommending and starts executing policy. | Doc 14 §4.3 states it is "exposed as a Gateway operation" but gives **no endpoint path and no scope name** | **Unnamed on disk.** Recommend `decision:evaluate`. This is the highest-value and least-specified surface in the pack | `components/mcp/mcp_node.py` |
| **ROUTE** | **STP vs HITL routing**: confidence × amount × risk, per governed routing rules → straight-through, verify queue, approval queue, or reject. "The STP % *is* the business case." | No dedicated surface exists. Routing rules are ordinary governed rules; the routing *verdict* should be an output field of DECIDE, not a seventh endpoint | **No new scope recommended** — fold into `decision:evaluate`. (Doc 07 §3.2 "quotas & rate limits" is the Gateway routing *its own* traffic; a different concern) | `components/logic/conditional_router.py` (operators `equals`/`not equals`/`contains`/`starts with`/`ends with`/`regex`/`less than`…`greater than or equal`, lines 99–124) |
| **HITL** | Where rules demand a human (DoA thresholds, low confidence, exceptions) the workflow pauses and a task lands with an **evidence pack** — extracted fields, rule results, citations — "so the human decides in 30 seconds, not 30 minutes." | Doc 01 approval engine; Doc 13 §3.3 internal exchange for access requests; Doc 07 §3.9 **request-scoped MCP tools, "proposal-only, never direct writes"** | **Unnamed.** Recommend `request:write` — and note it would be the *only* write scope contemplated anywhere in Doc 07 | `components/HumanInTheLoop/human_approval.py` — genuine LangGraph `interrupt()`, three trigger modes at lines 63–66 |
| **OBSERVE** | Every decision is ledgered, so dashboards (STP rate, touch rate, exception aging), compliance reports (who approved what, under which rule version) and the **Metrics API** for BI come free — "no separate reporting build." | Decision Ledger; **Metrics Serving API** — the only concrete path in the pack: `GET /metrics/attrition?dim=dept&asof=2026-06-30` (Doc 14 §4.1); answer feedback `POST /v2/consume/answers/{ledger_id}/feedback` (Doc 07 §3.3) | **Unnamed.** Recommend `metrics:read`, `ledger:read`, `feedback:write` | `services/observability` Langfuse binding; `api/metrics_dashboard.py` (Prometheus/Grafana proxy) |

**The scope arithmetic is the headline finding.** Doc 07 names exactly four scopes anywhere in the pack — `answer:read`, `search:read`, `concept:read`, `data:query` (line 19), with the worked example at line 91 issuing only `answer:read, search:read`. The six invocation points need roughly nine. **Five of the nine do not exist as named scopes.** Every commercial claim in Adoption §6 rests on Gateway operations the consumption document has not yet enumerated. This is not a blocker — it is a half-day of specification — but it must be done before any AgentCore-side contract test can be written, because a test asserts against scope names.

**Why this needs Helix at all** (Adoption.md line 137, and the argument to put in front of the partner): *"every one of those rules — tolerances, thresholds, authority matrices, specs — changes. Hard-coded, each change is an engineering ticket and an untested deploy. In Helix, it's a governed edit that rides Dev→Test→Prod with evals, and every workflow consuming it updates at once."*

That sentence is precisely an indictment of `HumanInTheLoop/human_approval.py` as it stands. Its "Business Rules" trigger mode stores conditions in a `TableInput` named `business_rules` (line 76–77) evaluated by `_evaluate_business_rules` (line 328) — a rule store inside a flow, versioned only by whoever last saved the flow. Same for `conditional_router.py`. **The single clearest, most demonstrable Helix value proposition inside AgentCore is: empty those tables and call the Gateway instead.**

---

## 2 · The P2P invoice walkthrough as a concrete AgentCore↔Helix integration test

Adoption.md §6.2 (lines 139–152) is already written as a test script; it simply has not been read as one. Reproduced with its numbers intact, then turned into assertions.

**The scenario.** An invoice PDF arrives by email/SFTP at 02:00. "The workflow engine (LangGraph / UiPath / Airflow — Helix doesn't care) runs" the six points. AgentCore *is* a LangGraph engine, so the fit is exact.

1. **[ENRICH]** OCR extracts 14 fields. Vendor name matches master → **0.99**; PO number format valid → **0.94**; line-3 GST code unusual for this category → **0.61**. Floor is **0.85, a governed rule**. Twelve fields pass, **two route to a 30-second human verify screen** with suspect fields highlighted and the governing spec cited.
2. **[VALIDATE]** Vendor active; contract valid; bank details unchanged since last payment (a change would trigger fraud rules). Duplicate check against invoice fingerprints. Then the **3-way match**: PO ₹9,00,000 / GRN 98 units of 100 / invoice ₹9,00,000 — quantity variance 2% against governed tolerance **±2% → pass, at the boundary, flagged in the trace**.
3. **[DECIDE]** `evaluate(invoice, vendor, amount)` → *"₹9,00,000 exceeds requester's G6 auto-approval band (₹5,00,000 for this category, **DoA v2 §3**). Required approver: Workspace cost-centre owner. Payment terms: net-45 per **contract C-2281**, early-pay discount **1.2%** if paid ≤ day 10."*
4. **[ROUTE]** All validations green + one boundary flag + amount above band → **not STP; approval queue**. Counterfactual stated in the source: had it been ₹4L clean it would have posted untouched. Target STP band for this client: **75–85%**.
5. **[HITL]** Meera's queue at 09:00 shows **one card**: invoice image, 14 fields with scores, 3-way match with the boundary flag, the DoA citation, the discount deadline. **One click.**
6. **[OBSERVE]** Posting, boundary flag, approval and rule versions all land in the Ledger. AP dashboard shows STP %, first-pass yield, exception aging, discount capture. Month-end report shows every approval with its authority chain.

**Claimed movement:** touch rate 100% → ~20%; cycle time days → hours; discounts captured; "*provably* zero" out-of-authority approvals, because the Ledger is the evidence.

### The eleven assertions

| # | Assertion | Verdict today |
|---|---|---|
| 1 | Helix Gateway registers in `mcp_registry` with `mode='sse'`, `url=<gateway>`, `headers_secret_ref` → Key Vault; `POST /api/mcp/registry/analyze-risk` returns `looks_ok`; `POST /api/mcp/registry/{id}/probe` writes `tools_count ≥ 4` and a `tools_snapshot` containing `ask`, `search`, `get_concept` | **Testable now.** Note the hard constraint: `mcp-service/app/mcp_clients/session_manager.py` implements SSE and STDIO only and raises "Unknown transport type" for anything else. **Helix's MCP surface must be SSE, or AgentCore code must change — which requirement 5 forbids.** |
| 2 | An AgentCore **Department Admin** maps to a Helix **Workspace Admin**, and the Helix grant approval (Doc 07 §3.1: "the first grant to a new consumer always requires approval") gates the first tool call | Testable once the RBAC mapping is fixed; this is requirement 4's acceptance test |
| 3 | The 0.85 confidence floor is read from Helix, not from a component field, and 12 of 14 fields pass | **Blocked.** `OCR/ocr_extractor.py` exposes `min_native_text_length=50`, `ocr_dpi=300`, `extract_tables` — and **no per-field confidence output at all**. ENRICH cannot be end-to-end tested without new extraction work. |
| 4 | **Changing the ±2% tolerance in Helix Dev→Test→Prod changes flow behaviour with zero AgentCore redeploy** | **This is *the* test.** It is the entire Helix thesis in one assertion, and it is cheap to run. Make it the demo. |
| 5 | 98/100 units = exactly 2% → pass **and** boundary-flagged in the trace | Testable; requires DECIDE to return a `flags[]` array — not specified anywhere |
| 6 | DECIDE returns action + authority chain + citations `DoA v2 §3`, `C-2281`, net-45, 1.2% ≤ day 10 | **Blocked on specification**: Doc 14 §4.3 names no endpoint and no scope |
| 7 | ROUTE: ₹9,00,000 → approval queue; ₹4,00,000 clean → STP; measured STP lands in 75–85% | Testable via `logic/conditional_router.py` once DECIDE returns a routing verdict |
| 8 | The `human_approval.py` interrupt card carries the full evidence pack, and its `business_rules` TableInput is **empty** — the pause decision came from Helix | Testable now; this is the cleanest single demonstration of the seam |
| 9 | One Helix Ledger row (`ledger_id`) joins to one Langfuse trace | **Expected fail.** `span_id` appears **zero times in 5,383 lines** of the Helix SQL pack, yet Doc 17's ledger-to-trace join requires it. AgentCore has no trace table of its own — Langfuse is the store, reached per `langfuse_binding`. OBSERVE is presently unimplementable as designed. |
| 10 | Revoking the grant in Helix fails the AgentCore flow closed within one token lifetime | **Unknown — must be obtained by test.** Doc 07 decision 1 recommends 1-hour access tokens; AgentCore's MCP auth is a **static** encrypted headers dict resolved from Key Vault at connect time (`mcp-service/app/services/registry_service.py`), with **no OAuth flow anywhere**. Revocation latency is undefined. |
| 11 | With Helix disabled for the tenant (requirement 3), the same flow fails with an explicit "Helix not enabled", not a 500 | Not yet designed. Add to the Gateway error contract. |

Assertions 3, 6, 9 and 10 are the honest bad news. None is fatal; all four are specification-and-build items that no current plan line funds.

---

## 3 · The forty workflows, grouped by section

Adoption.md §6.3 groups them by industry; Adoption_Workflows.md uses slightly different section titles for the same five groups (noted below). Twenty clients × two workflows each.

**Consumer & agri** — Adoption.md; *"Consumer, Retail & Agri"* in Adoption_Workflows.md. (LT Foods · Unilever · PepsiCo · Tesco · Blinkit)

1. LT Foods — Export documentation STP · 2. LT Foods — Mandi procurement settlement · 3. Unilever — Trade-scheme claim validation · 4. Unilever — New-SKU master-data onboarding · 5. PepsiCo — Retailer chargeback defence · 6. PepsiCo — S&OP override governance · 7. Tesco — Supplier invoice + promo-deduction match · 8. Tesco — Markdown compliance agent (scheduled, nightly) · 9. Blinkit — Refund-abuse triage · 10. Blinkit — Vendor fill-rate chargebacks (scheduled, weekly)

**Telecom & infrastructure** — *"Telecom & Infrastructure"*. (Indus Towers · Ericsson · Nokia · Airtel)

11. Indus Towers — Landlord rent invoice validation · 12. Indus Towers — Diesel & energy pass-through billing · 13. Ericsson — Alarm-to-resolution triage · 14. Ericsson — Monthly SLA penalty exposure report (scheduled) · 15. Nokia — Site acceptance package validation · 16. Nokia — RMA warranty classification · 17. Airtel — Enterprise SLA credit automation · 18. Airtel — Interconnect settlement reconciliation

**Banking, insurance & health** — *"Banking, Insurance & Healthcare"*. (HDFC-class bank · Bajaj Allianz-class insurer · Apollo-class hospital chain — archetypes, not named accounts)

19. Bank — Corporate KYC refresh · 20. Bank — Trade-finance LC document checking · 21. Insurer — Motor FNOL triage · 22. Insurer — Health-claim adjudication assist · 23. Hospital chain — Pre-authorisation assembly · 24. Hospital chain — Discharge bill audit

**Manufacturing, auto & energy** — *"Manufacturing, Auto & Energy"*. (Tata Steel-class · Maruti-class OEM · Motherson · Shell · Glenmark)

25. Steel major — Raw-material contract settlement · 26. Steel major — Shutdown permit & job-plan validation · 27. Auto OEM — Dealer warranty claim validation · 28. Auto OEM — Supplier ASN & incoming quality gate · 29. **Motherson — Customer-spec cascade validation** · 30. **Motherson — Multi-entity payroll-input validation** · 31. Shell — Permit-to-work validation · 32. Shell — Contractor field-ticket validation · 33. Glenmark — Deviation triage & CAPA routing · 34. Glenmark — Batch-record review assist

**Services, EPC, aviation & software** — *"Services, EPC, Aviation & Software"*. (L&T-class EPC · IndiGo-class airline · Adobe)

35. EPC major — Subcontractor RA-bill certification · 36. EPC major — Tender T&C risk triage · 37. Airline — IROPS compensation automation · 38. Airline — Engineering AOG parts decisioning · 39. Adobe — Deal-desk quote validation · 40. Adobe — Renewal true-up automation

**Two document defects to report before this pack goes anywhere near a client.** (a) Adoption_Workflows.md lines 676–682, sitting between the "Manufacturing, Auto & Energy" heading and workflow 25, contain leaked LLM authoring scratchpad: *"The user wants me to write use case 25 only (the task says '1 use cases')… Let me write all 10."* (b) Line 313 contains a corrupted site identifier, `Site UP-14португ2207`, with Cyrillic characters spliced into the middle. Minor formatting drift also exists — workflows 35–40 carry trailing full stops in their headings; 1–34 do not.

---

## 4 · The named target clients — and the Motherson problem

**Adoption.md §5 ("the vertical walk", lines 69–118) names nine client accounts:** LT Foods, Indus Towers, Ericsson/Nokia, Tesco, Unilever/PepsiCo, Adobe, Glenmark, **Motherson**, Shell. The §10 cheat sheet (lines 295–305) carries the same nine with a first lake, sources, first consumer and "the number to move" for each. §6.3 adds Blinkit and Airtel as named accounts and six archetypes ("HDFC-class bank", "Bajaj Allianz-class insurer", "Apollo-class hospital chain", "Tata Steel-class", "Maruti-class OEM", "L&T-class EPC", "IndiGo-class airline") — described as *"the clients named earlier plus representative enterprises of the kind PwC India's Agentic Automation practice serves every day."*

### Motherson: yes, and it matters

Motherson appears on **both sides of the seam**, and the evidence is unambiguous.

**On the Helix side.** Adoption.md lines 108–111 name Motherson as an account (*"auto components — hundreds of plants, dozens of countries"*) with three use cases: customer-spec intelligence (*"What are the Daimler requirements for this part family at plant Y?"*, naming Maruti, VW and Daimler as OEMs), multi-entity HR (*"hundreds of legal entities, countries, policies"*), and engineering-change propagation. Line 304 gives its first lake as OEM customer specs, first consumer a plant-quality copilot, numbers to move spec-lookup time and rejection PPM. Workflows **29** and **30** expand these — 29 cites "14 plants, 9 part numbers" affected by one Daimler revision and a status board "across 300 plants"; 30 cites "150 entities, 40 countries".

**On the AgentCore side.** The product is branded **MiCore** and the branding is not a theme variable:

- `agentcore/src/frontend/index.html:20` — `<title>MiCore</title>`
- `agentcore/src/frontend/src/components/core/appHeaderComponent/index.tsx:22-23` — `FullLogo` from `@/assets/micore.svg`, `IconLogo` from `@/assets/mothersonLogo.svg`
- Asset files on disk: `micore.svg`, `mothersonLogo.svg`, `motherson_name.svg`
- `src/frontend/src/i18n/locales/en-US/translation.json:65` — `"Motherson Logo": "Motherson Logo"`
- `src/frontend/src/customization/utils/urls.ts:2` and `config-constants.ts:11` — both return `https://www.motherson.com/`
- `src/frontend/src/pages/SettingsPage/pages/HelpSupportPage/index.tsx:307-318` — support contacts `MiCore.support@motherson.com` and `Saurav.Mehta@motherson.com`
- `src/frontend/src/pages/ResetPasswordPage/index.tsx:10,80` — imports `micore.svg` under the variable name `MothersonLogo`
- `src/backend/base/agentcore/services/mibuddy/system_prompts.py:38` — *"You are MiBuddy, an AI assistant developed by Motherson (MTC)"*; line 102 opens a literal `if company_name and company_name.lower() == "motherson":` branch carrying hard-coded corporate facts (line 115 Vaman Sehgal as Vice Chairman; line 118 the founders; line 119 *"425+ facilities in 44 countries"*)
- `src/backend/base/agentcore/services/settings/base.py:377-380` — `company_kb_keywords` documented as *"e.g. 'motherson,samvardhana,sumi,wiring'"*, `company_kb_name` as *"e.g. 'Motherson'"*
- Operational residue in comments: `api/teams.py:697` (*"Motherson admin chose not to grant"* an AppCatalog permission), `api/orchestrator.py:2039` (*"Language API 403 on Motherson's GCP project"*), `api/build.py:559` (an example user `ather.irfan@motherson.com`), `pages/OrchestratorChat/sharepointMsalConfig.ts:5,8` (a second MSAL instance specifically because *"Motherson users try to consent to the agentcore tenant app"*)

**What this means, stated without going beyond the evidence.** AgentCore is not a white-label platform that happens to have a Motherson deployment; Motherson is baked into its title, its logo, its support address, its documentation links and a hard-coded prompt branch. Helix's adoption pack simultaneously lists Motherson as a target account with a named first lake. Requirement 3 says each product must be independently sellable and disable-able per tenant — but the two products are, on this evidence, already pointed at the same account, and one of them carries that account's name and marks in its shipped UI.

Three consequences follow, all of which need a client ruling rather than an engineering decision:

1. **Requirement 6 (PwC theme) and the MiCore brand are in direct tension.** Restyling AgentCore to PwC colours, fonts and layout means replacing `mothersonLogo.svg`/`micore.svg`, the `<title>`, the two `motherson.com` links and the support addresses. Whether that is permitted — and whether MiCore is Motherson-owned IP, PwC-owned IP, or jointly held — is **unknown and must be obtained from the client's commercial owner.**
2. **The "independently sellable" test is not purely technical.** A tenant flag can disable Helix; it cannot resolve whether Helix may be sold *into Motherson* alongside a platform Motherson already runs, or whether Motherson-specific content in AgentCore (MiBuddy's hard-coded facts, `company_kb_keywords`) may lawfully be seen by a Helix-only tenant on shared infrastructure.
3. **One competitive datum, factually.** Atlan_Detailed.md line 3 lists Unilever among Atlan's named enterprise customers; Unilever is also a named Helix target (Adoption.md §5, workflows 3 and 4). At least one target account is already a customer of the closest comparable vendor.

---

## 5 · How the six points become a testable integration contract

The slogan is "AgentCore agents become ordinary Helix Gateway consumers." Left there it is untestable. The six invocation points make it a contract with six clauses, each with an owner, a scope, an artefact and a pass condition.

**Clause 1 — one door, one identity.** Every AgentCore flow that touches Helix does so through a Helix **service account** with OAuth client-credentials (Doc 07 §3.1) — created in the Helix console, not in Entra, so nothing in AgentCore's identity stack is disturbed (requirement 5 satisfied by construction). AgentCore registers the Gateway once in `mcp_registry`; the grant, not the URL, confers access. *Pass condition: an unregistered flow receives a grant error, never an empty answer.*

**Clause 2 — the transport is SSE and the credential is the problem.** `mcp_registry.mode` accepts only `sse` or `stdio`; there is no streamable-HTTP client. Helix must therefore expose SSE. More seriously, AgentCore stores MCP auth as an encrypted **static** headers dict (`headers_secret_ref`) merged in at connect time — there is no OAuth flow and no refresh. Doc 07's 1-hour access token cannot be carried by that mechanism without either (a) a Helix-side long-lived token issued specifically for AgentCore, which weakens the Gateway's own model, or (b) a small refresher sidecar that rotates the Key Vault secret, which touches nothing inside AgentCore. **(b) is the recommendation.** *Pass condition: token rotation is invisible to the flow; grant revocation fails the flow closed within one rotation period.*

**Clause 3 — rules leave the flow.** For every workflow, `human_approval.py`'s `business_rules` table and `conditional_router.py`'s literal `match_text` values must be **empty**, with the same logic served by DECIDE/ROUTE. This is the mechanically checkable definition of "AgentCore consumes Helix", and it is auditable by static inspection of a saved flow. *Pass condition: zero business thresholds resident in flow JSON.*

**Clause 4 — the answer contract is the wire format.** Doc 07 §3.3 already fixes it: `answer`, `citations` (concept paths + versions), `confidence`, policy actions applied, product version served, `lifecycle`, `ledger_id` — plus the three Mode-1 outcomes `answer` / `no_grounded_answer` / `clarification_needed`. AgentCore's `mcp_node.py` must surface all seven fields into flow state; today an MCP tool result is flattened into text. *Pass condition: `ledger_id` and `citations` are addressable downstream, not lost in a string.*

**Clause 5 — HITL is a proposal, never a write.** Doc 07 §3.9 is explicit: request-scoped MCP tools are "proposal-only, never direct writes"; the Helix approval engine is the HITL. AgentCore's `human_approval.py` uses a real LangGraph `interrupt()`, so the two pause semantics compose. *Pass condition: no AgentCore flow can mutate Helix state; the only write is a filed request.*

**Clause 6 — two ledgers must join.** Helix ledgers the answer; AgentCore/Langfuse traces the flow. Adoption §6.4's fourth observation — *"dashboards and reports come free"* — is only true if those two records share a key. They do not: `span_id` appears zero times in the Helix SQL, and AgentCore keeps no trace table of its own. **Adding `span_id` (and `workload_class`, which Doc 02's quota rule needs and which is equally absent) to the Ledger schema is a prerequisite for OBSERVE, not a nice-to-have.**

Adoption §6.4 supplies the leadership framing for all six: *"The same six tags cover forty different businesses… build the invocation machinery once, and every new use case is context authoring, not engineering."* That is the correct argument for funding the seam once rather than per workflow — provided we are honest that the machinery is currently four named scopes and two missing columns short of existing.

**One further seam from Atlan_Detailed.md Part B.** B1 (line 207 onward, marked *"Status: adopted (July 2026)"*) describes the flagship flow: a developer in Claude Code with Helix MCP mounted says *"build me an HR-operations agent"*, and the coding agent runs discover → **HITL scope confirmation** → file an access request through the exchange → generate the bundle (`skill_index.md`, per-capability `SKILL.md`, per-entity semantic YAML, `soul.md` scaffold, LangGraph wiring) → run the golden suite through a Test-pinned grant → register the consumer. B2 makes the bundle a deterministic export of a Context Product. **For this engagement the implication is direct: AgentCore is exactly the "LangGraph wiring" target, so the bundle generator should emit an AgentCore flow, and the `mcp_registry` row, as one of its outputs.** B7 additionally lists nine UI patterns for Doc 16 (rendered/source toggle, version chip + lifecycle state on object headers, Simulate/Portability as object tabs, async AI-job modal with a step checklist, Test Authentication before proceeding, marketplace type-filter chips, repository summary sidebar, "View in <source>" deep-links, an ambient "Ask Helix" button) — several of which AgentCore's catalogue screens already need too, which argues for building them once in the shared design system.

---

## Decisions required

1. **Name the missing Gateway scopes.** `rule:evaluate`, `decision:evaluate`, `request:write`, `metrics:read`, `ledger:read`, `feedback:write` — or a client-preferred alternative. Nothing downstream can be contract-tested until the scope registry is closed. Owner: Helix architecture. Recommendation: adopt the six above and fold ROUTE into `decision:evaluate`.
2. **Specify the Governed Decision Evaluation endpoint.** Doc 14 §4.3 promises "a Gateway operation" with no path, request shape or response shape. DECIDE is the highest-value invocation point in all forty workflows and the least specified artefact in the pack. Recommendation: specify it in Doc 07 §3.3 alongside `ask`, with `action`, `authority_chain[]`, `flags[]`, `citations[]`, `rule_versions[]`.
3. **Rule on the MCP credential mechanism.** Helix SSE + a Key Vault secret-rotation sidecar (touches no AgentCore code), versus a long-lived AgentCore-specific token (weakens Doc 07), versus modifying `mcp-service` (violates requirement 5). Recommendation: the sidecar.
4. **Add `span_id` and `workload_class` to the Helix schema.** Without them, OBSERVE and Doc 02's quota rule are undeliverable. Recommendation: fold into the same schema-fix work that resolves the five verified SQL defects.
5. **Rule on the MiCore/Motherson brand position.** Who owns the MiCore name and the Motherson marks in the AgentCore UI; whether PwC re-theming may remove them; and whether Helix may be sold into Motherson while Motherson runs AgentCore. This is a commercial decision, not an engineering one, and it gates requirement 6.
6. **Choose the flagship integration test.** Recommendation: assertion 4 — change the ±2% tolerance in Helix, watch an unchanged AgentCore flow behave differently. It is cheap, visual, and is the entire product thesis in one screen.
7. **Fix the Adoption_Workflows.md defects before external circulation** — the leaked authoring scratchpad at lines 676–682 and the corrupted site ID at line 313.

## Open questions

- **What is the Helix Gateway's MCP transport?** Unknown — must be obtained from the Gateway implementation team. If it is streamable-HTTP, AgentCore cannot mount it without code changes, and requirement 5 is at risk.
- **What is the revocation propagation latency across the seam?** Unknown — must be measured. Doc 07 promises "instant per-grant revoke"; AgentCore's static header dict makes "instant" unverifiable today.
- **Does any AgentCore extraction path emit per-field confidence?** None found in `OCR/ocr_extractor.py`. Whether ENRICH scoring is a Helix responsibility (score fields we are handed) or a joint one (extract *and* score) is unresolved and changes the build estimate materially.
- **Which of the forty workflows is the pilot?** The pack ranks none. §8's six-question checklist exists to choose one but has not been applied to any account. The P2P invoice case is the only one written to test depth.
- **Is Motherson a live AgentCore customer, a former one, or the origin organisation of the codebase?** The comments at `teams.py:697`, `orchestrator.py:2039` and `sharepointMsalConfig.ts:5-8` read as operational history from a live deployment, but that is inference. Must be confirmed by the client.
- **How many of the twenty §6.3 "clients" are real pipeline?** Six are explicitly archetypes ("HDFC-class", "Maruti-class", "L&T-class"…). The pack does not distinguish signed accounts from illustrative ones, and any plan that treats forty workflows as forty opportunities will over-promise.
- **Where does the AgentCore↔Helix seam appear in the plan of record?** It does not. `Overall_Project_Dev_Plan.xlsx` (W1–W7, ~106 engineer-days across Tracks A–D) carries no line item for AgentCore integration, the Gateway consumer contract, or the six invocation points. Every clause in section 5 above is currently unfunded work.
