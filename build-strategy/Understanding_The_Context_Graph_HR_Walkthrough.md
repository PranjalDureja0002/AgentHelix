# Understanding the Context Graph — the HR Walkthrough

**The companion to [Understanding_The_Context_Graph.md](Understanding_The_Context_Graph.md). Same twelve parts, same plain words — but on HR data, with real sample rows at every step, and a full section on how the ontology itself gets created and reviewed.**

HR is the harder domain, and a better teacher. Customer support has opinions; HR has *statutes*. Get a definition wrong here and you are not off by a percentage point — you are in a labour tribunal.

---

## Part 1 · The problem, in one question

Priyanka Menon resigns on 10 June 2026. HR must tell her what she is owed.

> *"Priyanka joined on 3 August 2020 and resigned on 10 June 2026. What is her gratuity and leave encashment?"*

Everything needed exists. It is in Workday, in the payroll database, and in policy documents on SharePoint. And yet nobody can answer it without a two-hour meeting, because:

**Her notice period depends on her grade — and the two systems disagree about her grade.**

**Her gratuity depends on her "last drawn Basic" — and there are two different numbers called Basic.** One in Workday, one in payroll. They are not the same and they do not mean the same thing.

**Her leave encashment depends on which document you read.** The Leave Policy says compute it on *Basic*. The Full & Final SOP says compute it on *Gross*. Those two answers differ by ₹55,000 for this one person.

**And her gratuity eligibility is genuinely ambiguous in Indian law.** The Act says five years of continuous service. Several High Courts have held that four years plus 240 days qualifies. Which reading does this company use?

None of that is a data problem. Every one of those is a **meaning** problem.

---

## Part 2 · Meet the actual data

Before any of the theory, look at what is really there. These are the rows the platform will work from.

### Source 1 · Workday — the HR system of record

**`Worker`**

| Employee_ID | Legal_Name | DOB | Hire_Date | Position | Supervisory_Org | Comp_Grade | Worker_Status |
|---|---|---|---|---|---|---|---|
| 1042 | Priyanka Menon | 1994-02-11 | 2020-08-03 | Senior Analyst | Fin-Ops-India | **G6** | Active |
| 1187 | Karthik Nair | 1988-07-22 | 2018-01-15 | Manager | Fin-Ops-India | G7 | Active |
| 1533 | Ananya Rao | 1997-11-05 | 2023-06-12 | Analyst | Fin-Ops-India | **G5** | Leave |
| 1601 | Rahul Deshpande | 1991-03-30 | 2022-09-01 | Senior Analyst | Support-India | G6 | Active |

**`Compensation`**

| Employee_ID | Effective_Date | Base_Annual | Currency |
|---|---|---|---|
| 1042 | **2026-04-01** | 7,80,000 | INR |
| 1187 | 2026-04-01 | 11,40,000 | INR |

*That is ₹65,000 a month for Priyanka. Remember this number.*

### Source 2 · The payroll interface database (Azure SQL)

**`EMP_MASTER`**

| EMP_CODE | EMP_NAME | DOB | DOJ | GRADE_CD | STATUS | LOCATION |
|---|---|---|---|---|---|---|
| IN0001042 | PRIYANKA MENON | 1994-02-11 | 2020-08-03 | G6 | A | Bengaluru |
| IN0001187 | KARTHIK NAIR | 1988-07-22 | 2018-01-15 | G7 | A | Bengaluru |
| IN0001533 | ANANYA RAO | 1997-11-05 | 2023-06-12 | **G6** | L | Pune |
| IN0001601 | RAHUL DESHPANDE | 1991-03-30 | 2022-09-01 | G6 | **AB** | Pune |
| IN0002214 | SUNIL IYER | 1990-05-19 | 2021-02-08 | G5 | A | Chennai |

Three things to notice, and hold on to them:

- **Ananya's grade disagrees.** Workday says G5, payroll says G6.
- **Rahul's status is `AB`.** Workday has no such value. It means *absconding*.
- **Sunil (IN0002214) has no Workday record at all.**

**`SAL_REGISTER`** — what was actually paid

| EMP_CODE | PAY_MONTH | BASIC | DA | HRA | SPECIAL | GROSS | NET |
|---|---|---|---|---|---|---|---|
| IN0001042 | 2026-04 | **62,500** | 0 | 25,000 | 37,500 | 1,25,000 | 1,08,400 |
| IN0001042 | 2026-05 | **65,000** | 0 | 26,000 | 39,000 | 1,30,000 | 1,12,600 |
| IN0001187 | 2026-05 | 95,000 | 0 | 38,000 | 57,000 | 1,90,000 | 1,64,200 |

**Look carefully at Priyanka's April row.** Workday says her Basic became ₹65,000 effective 1 April. Payroll actually paid ₹62,500 in April, and only reached ₹65,000 in May — because the increment was processed a cycle late.

Both numbers are correct. They answer *different questions*. Workday holds what was **agreed**. Payroll holds what was **paid**. Any settlement calculation must use the second one.

**`PF_LEDGER`**

| EMP_CODE | PAY_MONTH | PF_WAGE | EMPLOYEE_PF | EMPLOYER_PF | UAN |
|---|---|---|---|---|---|
| IN0001042 | 2026-05 | **15,000** | 1,800 | 1,800 | 101234567890 |

*PF wage is capped at ₹15,000 by statute, even though Basic is ₹65,000. A model given raw rows would happily compute 12% of ₹65,000 and be wrong by ₹6,000 a month.*

**`ATT_DAILY`**

| EMP_CODE | ATT_DATE | STATUS | HOURS |
|---|---|---|---|
| IN0001042 | 2026-05-04 | P | 8.5 |
| IN0001533 | 2026-05-04 | **ML** | 0 |
| IN0001601 | 2026-05-04 | **A** | 0 |
| IN0002214 | 2026-05-04 | P | 8.0 |

### Source 3 · SharePoint HR site — the policies

**`Leave_Policy_FY2025.docx`, §5:**

> *Earned Leave accrues at 1.5 days per completed month of service. Carry-forward is capped at **30 days** with effect from 1 April 2025 (previously 45 days). On separation, encashment of the earned-leave balance shall be computed as **Basic ÷ 26 × balance days**.*

**`FnF_Settlement_SOP.docx`, §7** — written in 2023 by the payroll team:

> *Leave encashment shall be computed as **Gross ÷ 30 × leave balance**.*

**`Separation_Policy.docx`, §3:**

> *Notice period: 15 days during probation; 30 days for confirmed employees up to Grade G5; **60 days for Grade G6 and above**. Buyout recovery shall be computed on **Basic**.*

**`PF_and_Gratuity_Guidelines.docx`, §2:**

> *Gratuity is payable on completion of **5 years** continuous service, computed as **15/26 × last drawn (Basic + DA) × completed years**, per the Payment of Gratuity Act 1972.*

Those are the ingredients. Now watch what the platform does with them.

---

## Part 3 · Stage 1 · EXTRACT — every source keeps to itself

Each source becomes its own separate mini-ontology, with its own name prefix. **Nothing is compared across sources yet.**

```
workday.*     Worker · Position · SupervisoryOrg · CompensationGrade ·
              Compensation · Absence
              (plus the joins Workday itself declares — a Worker holds a Position)

payroll.*     EMP_MASTER · SAL_REGISTER · PF_LEDGER · ATT_DAILY · FNF_SETTLEMENT
              (plus payroll-local joins — all five tables key on EMP_CODE)

docs.*        LeavePolicy_FY2025 · LeavePolicy_FY2024 · SeparationPolicy ·
              PoSHPolicy · MaternityPolicy · PFGratuityGuidelines ·
              BonusNote · CodeOfConduct · FnFSettlementSOP
```

At this moment, `workday.Worker` and `payroll.EMP_MASTER` are **strangers**. The platform has not noticed that Priyanka appears in both.

**That restraint is the point.** A system that quietly assumes they match — and gets it wrong for 3% of people — produces numbers that are wrong by 3% forever, and nobody ever finds out why.

What *is* safe to extract are the joins each system declares about itself. Workday knows a Worker holds a Position. Payroll knows all five tables key on `EMP_CODE`. Those come from the systems, not from a guess.

---

## Part 4 · Stage 2 · RECONCILE — the agent proposes, with evidence

Now the Reconciliation Agent compares the mini-ontologies. It uses four kinds of evidence — name similarity, schema shape, actual value overlap from sampling, and any historical queries that joined these tables.

It produces **proposals with evidence and confidence**. It merges nothing.

### Proposal 1 · Identity

> **`workday.Worker` is the same real-world thing as `payroll.EMP_MASTER`**
>
> **Evidence:** `EMP_CODE` appears to be `"IN"` + the Workday `Employee_ID` zero-padded to seven digits. That rule holds on **97%** of rows. On the matched set, name and date of birth agree on **99.2%**.
>
> **Confidence:** high. **Type:** identity.

You can see it in the sample data: `1042` → `IN0001042`. The agent found that pattern by sampling, not by being told.

### Proposal 2 · Overlap — grade

> **Grade is held in both systems.**
>
> **Evidence:** `workday.Comp_Grade` and `payroll.GRADE_CD` cover the same population. They **disagree on 3.1% of employees** — including Ananya Rao (Workday G5, payroll G6).
>
> **Type:** overlap. **Someone must own this fact.**

### Proposal 3 · Overlap — Basic pay

> **Basic pay is held in both systems, and they systematically differ.**
>
> **Evidence:** `workday.Compensation.Base_Annual ÷ 12` and `payroll.SAL_REGISTER.BASIC` match on 91% of rows. Where they differ, the payroll figure **lags** the Workday figure by one or two cycles.
>
> **Interpretation:** these are not the same fact with an error. Workday holds *intended* compensation; the salary register holds *what was actually paid*.

This is the agent doing something genuinely useful — not just spotting a mismatch, but recognising that the mismatch has a *meaning*.

### Proposal 4 · Format and code conflict — status

> **Status code sets differ.**
>
> **Evidence:** Workday uses `Active / Terminated / Leave`. Payroll uses `A / T / L / AB`.
>
> **`AB` has no Workday equivalent at all.** It appears on 0.4% of rows and correlates with consecutive `A` (absent) records in `ATT_DAILY`.

### Proposal 5 · Drift

> **41 `EMP_CODE`s appear in `ATT_DAILY` with no matching Workday worker.**
>
> **Example:** `IN0002214` (Sunil Iyer) has attendance recorded but no Workday record.
>
> **Likely:** leavers who remain on the payroll interface, or contractors never onboarded into Workday.

---

## Part 5 · Stage 3 · MEDIATE — Maya decides

The proposals land in front of Maya, the HR operations lead, inside the Autopilot conversation. Nothing proceeds until she answers.

**Proposal 1 — identity. Approved.** One canonical `Employee` now bridges both systems. `workday.Worker` and `payroll.EMP_MASTER` survive underneath as grounding — *"which system said this?"* stays answerable forever.

**Proposal 2 — grade.** Maya thinks about who is actually in charge of this fact.

> Grade is set by HR when a person is hired or promoted. Payroll receives it downstream. **Workday is authoritative for grade and status.**

She records an `authoritative_for` arrow. Two things follow automatically:

- Every future answer about grade reads Workday.
- **Pulse now runs a drift check.** Ananya's disagreement becomes a data-quality queue item for a human to fix at source — not a silent coin flip.

**Proposal 3 — Basic pay.** This is the decision that matters most, and it goes the *other* way.

> Settlement maths must use what was actually paid, not what was agreed. **`SAL_REGISTER` is authoritative for amounts actually paid.**

That single decision is why Priyanka's gratuity will later be computed on ₹65,000 from the May payslip rather than a Workday figure — and why the answer will survive a tribunal.

**Proposal 4 — status codes. Mapped, with an addition.** `A→Active`, `T→Terminated`, `L→Leave`. And `AB` becomes a **governed `Absconding` state** — a real, formally defined status in Indian HR that the global system simply cannot express.

Maya writes its definition on the spot: *unauthorised absence exceeding three consecutive working days without response to written communication.*

**Proposal 5 — the 41 orphans. Parked.** Not guessed. They go to a data-quality queue for Payroll Ops to resolve, because whether they are contractors or unprocessed leavers changes headcount, and headcount changes attrition.

> **The discipline throughout: the agent proposes, the human disposes, and anything unresolved is parked rather than guessed.**

---

## Part 6 · Stage 4 · UNIFY — the canonical layer

The approved decisions become structure. Canonical entities appear **above** the source namespaces:

```
                         Employee                        ← canonical
                        /         \
          workday.Worker           payroll.EMP_MASTER    ← still there, as grounding
              │                          │
        (grade, status)            (amounts paid)
         authoritative              authoritative
```

The full canonical set:

`Employee` · `Position` · `Org Unit` · `Grade / Band` · `Leave Request` · `Compensation Record` · `Attendance Record` · `Separation Case` · `Statutory Contribution`

And Priyanka now looks like this to the platform:

| Canonical fact | Value | Which system said so |
|---|---|---|
| Employee | Priyanka Menon | both, bridged |
| Grade | **G6** | Workday (*authoritative*) |
| Status | Active → Resigned | Workday (*authoritative*) |
| Date of joining | 2020-08-03 | both agree |
| Last Basic paid | **₹65,000** | `SAL_REGISTER` 2026-05 (*authoritative*) |
| PF wage | ₹15,000 | `PF_LEDGER` (statutory cap) |

---

## Part 7 · The meaning that attaches

Structure exists. Now the real value gets built on top.

### Floor 1 · Glossary — the terms HR teams genuinely fight about

| Term | The definition, and the nuance that matters |
|---|---|
| **Active Employee** | Status = Active **or on approved leave**, including maternity and sabbatical. Active for **headcount**, excluded from **available capacity**. Absconding-pending-termination is **not** Active. |
| **Headcount vs FTE** | People versus capacity. A 50% part-timer is 1 headcount and 0.5 FTE. **Anti-pattern: never add them together.** |
| **Attrition vs Turnover** | Attrition counts **voluntary exits only**. Turnover counts all exits. Conflating them misstates the number by **20–30%**. |
| **Regretted attrition** | Voluntary exits the company would have preferred to keep. A judgement call recorded per case, not a computed field. |
| **CTC vs Gross vs Net** | CTC includes employer PF and the gratuity provision. **Never present CTC as take-home.** For Priyanka: CTC ≈ ₹17.4L, Gross ₹15.6L, Net ≈ ₹13.5L. |
| **Absconding** | Unauthorised absence exceeding three consecutive working days without response. A formal state in Indian HR. |
| **EL / CL / SL / LWP** | Earned, Casual, Sick, Leave Without Pay. Only **EL** is encashable. |
| **DOJ / LWD / F&F** | Date of joining · Last working day · Full and final settlement. |
| **Notice buyout** | The employee pays to shorten notice. Recovery computed on **Basic**, not Gross. |

### Floor 2 · Business rules — with statutory anchors, and honest ambiguities

| Rule | Content | Grounded in |
|---|---|---|
| **Notice period** | Probation 15 days · confirmed ≤G5 30 days · **G6 and above 60 days**. Buyout recovery on **Basic**. | Separation Policy §3 |
| **Gratuity** | ≥5 years continuous service. `15/26 × last (Basic + DA) × completed years`. **⚠ Flagged ambiguity:** several High Courts treat *4 years + 240 days* as qualifying. The rule records **both readings** and the company's adopted stance. | Payment of Gratuity Act 1972 |
| **Statutory bonus** | Eligible where Basic + DA ≤ ₹21,000/month. Between 8.33% and 20%. | Payment of Bonus Act 1965 |
| **Maternity** | 26 weeks for the first two children. Active for headcount throughout. | Maternity Benefit (Amendment) Act 2017 |
| **Provident Fund** | 12% employee + 12% employer on Basic + DA, **capped at a ₹15,000 wage ceiling**. | EPF Act · `PF_LEDGER` |
| **EL accrual and encashment** | 1.5 days per completed month. Carry-forward capped **45 days (FY2024) → 30 days (FY2025)**. Exit encashment `Basic ÷ 26 × balance`. | Leave Policy FY2025 §5 |
| **PoSH committee** | Every site with ≥10 employees requires an Internal Committee including an external member, presided over by a senior woman. | PoSH Act 2013 |

That gratuity row deserves attention. The platform does not pretend the law is settled. It **records the ambiguity, both readings, and which one this company has adopted** — so when it is challenged, the answer shows its reasoning rather than asserting a number.

### Floor 3 · Metrics — the actual formulas

**Annualised attrition %** = `(voluntary exits ÷ average Active headcount) × 12 × 100`
&nbsp;&nbsp;&nbsp;&nbsp;*constrained by:* exclude interns, contingent workers and internal transfers.

**Absence rate** = absent days ÷ **working** days — computed via the calendar tool, never by a model, because it must exclude regional public holidays.

**Leave liability (₹)** = `Σ (encashable EL balance × Basic ÷ 26)` — this is the number Finance books as a provision, and the auditor checks.

**Span of control** = direct reports per manager, from the supervisory org tree.

**Offer acceptance rate** — *pending source. No ATS is connected yet.* The platform says so rather than approximating.

---

## Part 8 · The two clocks, in HR

The Leave Policy carry-forward cap changed from **45 days to 30 days**, effective 1 April 2025. The FY2025 document was actually uploaded on 18 April.

So:

| | Valid from | Valid to | Recorded on |
|---|---|---|---|
| Leave Policy FY2024 | 2024-04-01 | **2025-03-31** | 2024-04-05 |
| Leave Policy FY2025 | **2025-04-01** | — | **2025-04-18** |

And `FY2025 supersedes FY2024` is an arrow between them.

Three genuinely different questions:

> **"How much EL can I carry forward?"** asked in March 2025 → **45 days**.
> Valid time selects FY2024.

> **"How much EL can I carry forward?"** asked in May 2025 → **30 days**.
> Valid time selects FY2025.

> **"What did the platform believe the cap was on 10 April 2025?"** → **45 days.**
> Because FY2025 was not recorded until the 18th. Record time answers this.

That third one is what protects you. If someone was told 45 days on 10 April and acted on it, you can prove that was the platform's honest state at the time — not reconstruct it defensively afterwards.

---

## Part 9 · The graph patrolling itself

The inference layer runs across the policy documents and proposes a `contradicts` arrow:

> **`Leave_Policy_FY2025` §5** — encashment = **Basic ÷ 26 × balance**
> **`FnF_Settlement_SOP` §7** — encashment = **Gross ÷ 30 × balance**

Two documents. Two teams. Written two years apart. Nobody noticed.

**What it costs, on one person.** Priyanka's EL balance is 22 days.

| Reading | Formula | Result |
|---|---|---|
| Leave Policy (Basic) | `65,000 ÷ 26 × 22` | **₹55,000** |
| F&F SOP (Gross) | `1,30,000 ÷ 30 × 22` | **₹95,333** |

A gap of **₹40,333 on one settlement.** Multiply by a few hundred exits a year.

In a normal company this surfaces exactly once — when a departing employee reads both documents and disputes the lower number. Here it lands in a reviewer's queue **before anyone exits**, as a proposal with both sources cited.

The proposal is not auto-resolved. A human decides which reading governs, records why, and marks the loser as superseded.

> **The graph does not just store meaning. It patrols it.**

---

## Part 10 · Three questions, end to end

### Question 1 · The settlement

> *"Priyanka Menon, DOJ 3 August 2020, resigned 10 June 2026 — what is her gratuity and leave encashment?"*

**Door.** Token, permission, masking checked. Salary figures are visible to HR Ops; they would be masked for a line manager.

**Seed.** Search lands on the *Gratuity rule*, the *EL encashment rule*, and the *Employee* entity.

**Walk.** Two hops out along the arrows collects: the Separation Policy (for notice), the Leave Policy, the F&F SOP, the resolved contradiction, and the calendar tool.

**Pick the version.** Today is June 2026, so the FY2025 leave policy applies. The F&F SOP's gross formula is excluded — it was superseded by the reviewer's decision.

**Fetch the live facts.** None of these are in the graph. The `grounded_in` arrows say where each lives:

- Grade **G6** → Workday (*authoritative for grade*) → notice is 60 days → LWD is **9 August 2026**
- Service: 3 Aug 2020 → 9 Aug 2026 = **6.02 years** → 6 completed years → **eligible**
- Last Basic paid → `SAL_REGISTER` 2026-05 (*authoritative for amounts paid*) → **₹65,000**
- EL balance → **22 days**

**Compute, with tools not the model.**

```
Gratuity     = 15/26 × 65,000 × 6      = ₹2,25,000
EL encashment = 65,000 ÷ 26 × 22       = ₹55,000
                                         ─────────
                                         ₹2,80,000
```

**Answer, cited, recorded.**

> **"Gratuity ₹2,25,000 and earned-leave encashment ₹55,000 — total ₹2,80,000.**
>
> Gratuity: 6 completed years of service (eligible under the 5-year rule), computed as 15/26 × last drawn Basic ₹65,000 × 6 years, per the Payment of Gratuity Act 1972 and PF & Gratuity Guidelines §2.
>
> Encashment computed on **Basic** per Leave Policy FY2025 §5. *Note: the F&F Settlement SOP §7 specifies Gross; this conflict was reviewed and resolved in favour of the Leave Policy on 14 May 2026.*
>
> Last working day 9 August 2026 (60 days' notice, Grade G6 per Separation Policy §3)."

Full-and-final disputes are the most litigated moment in Indian HR. **That answer is defensible** — every number traces to a statute, a policy section, or a payslip.

### Question 2 · The Finance consumer

Finance's workforce-cost agent pulls **Leave Liability** quarterly through the metrics interface. It does not re-implement the formula. It uses the same definition HR's copilot uses and the auditor checks.

> One definition. Three consumers. No reconciliation meeting.

### Question 3 · The compliance check

> *"Do all sites with 10 or more employees have compliant PoSH committees?"*

The walk goes: PoSH rule → site headcounts (a governed query against Workday) → the committee register.

> **"Pune has 34 employees and an Internal Committee, but the committee has no external member. Non-compliant under PoSH Act 2013 §4."**

A real statutory exposure, found by walking the graph — not by an audit six months later.

---

## Part 11 · How the ontology is created and reviewed

This is the part that keeps the whole thing from rotting. An ontology that anyone can extend freely becomes a junk drawer within a year — that is the failure mode of every data-catalogue product ever sold.

### What a "type" actually declares

A type is not just a label. Registering one means declaring four things:

```yaml
type: Separation Case
extends: Case

required_frontmatter:
  - employee_id
  - resignation_date
  - last_working_day
  - separation_reason      # voluntary | involuntary | absconding | retirement
  - owner

allowed_relationships:
  - governed_by  → Business Rule
  - grounded_in  → Source Table | Document
  - applies_to   → Employee
  - supersedes   → Separation Case

constraints:
  - must have exactly one owner
  - must be grounded_in ≥1 source
  - last_working_day must be ≥ resignation_date

review_policy:
  author:   Creator
  approver: Reviewer          # never the author
  certification_expiry: 12 months
```

That declaration is what lets the platform *check* a new concept makes sense before anything downstream depends on it.

### Who may do what

| Action | Who | Who approves |
|---|---|---|
| Create a concept of an existing type | Creator | Nobody — the Lake is a sandbox |
| Edit a concept no live product uses | Creator | Nobody |
| Edit a concept a **live product depends on** | Creator | Reviewer, over a semantic diff |
| **Register a new type** | Creator proposes | **Workspace Admin**, with the ontology owner consulted |
| Change an existing type's required fields | Creator proposes | **Workspace Admin** — this can invalidate existing concepts |
| Certify a concept | Steward | A second Reviewer — nobody certifies their own work |
| Retire a type | Workspace Admin | Super Admin, with an impact report |

Note the middle rows. **Registering a new type is a governed act, not a config edit.** That single rule is what prevents ontology sprawl.

### Where types come from

**Built-ins** ship with the platform — `Entity`, `Metric`, `Business Rule`, `Glossary Term`, `Document`, `Source Table`, `Anti-Pattern`, `Skill`, `Process`. These cover most of what any organisation needs.

**Industry packs** ship as ready-made registries. An HR pack would arrive with `Separation Case`, `Statutory Contribution`, `Leave Type`, `Grade Band` already defined, with their constraints and their statutory anchors. You install it as a **proposal**, review it, and adopt what fits.

**Custom types** are registered by the customer when their domain genuinely needs something the built-ins cannot express. `Absconding` in the walkthrough above is exactly that case — a real Indian-HR state that no global HCM models.

### The three review surfaces

**1 · Validation as you type.** The structured editors in Atlas know the type's constraints. Author a Metric without a `measures` relationship and the form tells you immediately, before you save. No YAML, no guessing.

**2 · The review queue.** Anything touching a live product becomes a **proposal with a semantic diff** — showing not just the text change but *what it affects*. The reviewer sees the blast radius before deciding: *"this changes 1 metric, 2 rules and 1 published product; owners are Priya and Karthik."*

**3 · The conformance gate.** Constraint violations behave differently by stage, and this is deliberate:

| Where | Behaviour | Why |
|---|---|---|
| In the Lake (Dev) | **Advisory** — flagged, not blocked | Authoring should be fast; half-built concepts are normal |
| At the Test → Prod gate | **Blocking** — the release fails | Nothing ungoverned reaches a consumer |

Same rule set, gentle while you build, strict when you ship.

### The certification ladder

A concept moves through three states, and the state is visible to anyone consuming it:

```
uncertified  →  steward_verified  →  certified
```

- **Uncertified** — it exists, it is usable in Dev, nobody has vouched for it.
- **Steward-verified** — a domain expert has read it and confirmed it is correct.
- **Certified** — formally signed off, with an **expiry date**. Certification lapses; it does not last forever.

That expiry matters. A definition certified in 2024 against a policy that changed in 2025 is worse than an uncertified one, because it carries false authority. The ladder makes staleness visible instead of silent.

### When the ontology itself changes

Types are versioned like everything else. Add a required field to `Separation Case` and every existing concept of that type is now non-conformant.

The platform handles this the same way it handles any other change:

1. The proposed type change shows **how many existing concepts it would invalidate**.
2. Existing concepts get a grace period — advisory in the Lake, so authors can fix them.
3. The gate only starts blocking on the **next** promotion.
4. If it would invalidate too much, the reviewer sees that before approving.

### And the one thing that is never allowed

**No type, no constraint and no review policy may be configured in a way that lets someone approve their own work.** That holds for concepts, for types, and for the registry itself. It is not a permission setting that could be widened in a hurry — the engine compares two identities and refuses.

---

## Part 12 · Where the Autopilot fits

### Building the first draft

Maya types her brief in plain English:

> *"This is HR operations for India. We run Workday for core HR and an Azure SQL payroll interface. Anything about pay, PF or personal details is confidential. Our statutory policies are on the HR SharePoint site — I've attached the nine that matter."*

The Autopilot reads the nine documents, inspects both systems, and returns **a plan with sharp questions** — not a finished lake:

> *Workday `Employee_ID` appears to map to payroll `EMP_CODE` as `"IN"` + seven-digit padding, holding on 97% of rows. Shall I treat these as the same person?*
>
> *Grade is in both systems and 3.1% disagree. Which one is in charge?*
>
> *Basic pay is in both and payroll systematically lags Workday by one to two cycles. I read this as intended-versus-paid rather than an error — confirm?*
>
> *Payroll has a status code `AB` with no Workday equivalent, on 0.4% of rows. I do not know what it means. Please define it.*
>
> *41 payroll records have no Workday match. I will park these rather than guess.*
>
> *I have found what looks like a contradiction between Leave Policy §5 and the F&F SOP §7 on leave encashment. I will raise it for review rather than pick one.*

**That last pair of lines is the plan doing its job.** It says what it will not do, and it surfaces a conflict rather than silently choosing.

The plan is a document Maya can read, edit, version and approve. Then execution runs *against the approved plan*, pausing at a mediation checkpoint for anything only visible once the data is actually read.

### Improving it afterwards

Six months on, signals accumulate:

- The *Regretted attrition* concept is retrieved constantly but never cited → **it is too vague to use**
- Nine managers thumbs-down answers about notice buyout → **the Basic-versus-Gross question is unclear in the rule text**
- Questions about ATS and offer acceptance keep failing → **a coverage gap; no recruitment source is connected**
- The gratuity ambiguity is cited in 40% of settlement answers → **it is load-bearing and should be certification priority**

The Autopilot bundles these into ranked, evidenced proposals. A human picks which to pursue. Each fix becomes an ordinary edit and rides the ordinary gates.

**Then it is measured.** Two weeks later, did the notice-buyout thumbs-down rate actually fall? If yes, keep. If no, **auto-revert**, and suppress that pattern so the loop stops re-proposing it.

### What it may never do

It proposed the identity match — Maya approved it. It flagged the contradiction — a reviewer resolved it. It asked what `AB` meant — Maya defined it. It parked the 41 orphans — Payroll Ops will decide.

Every action it took is signed **"Maya (via Autopilot)"** in the version history, the permanent record and the review queue. An AI-made edit is never anonymous, and never orphaned.

---

## The HR walkthrough in ten lines

1. **The question that started it** — *what do we owe Priyanka?* — failed for four reasons, none of them technical.
2. **Three sources**, none of which agree: Workday, a payroll database, nine policy documents.
3. **Extract kept them apart** — Workday and payroll were strangers, deliberately, until evidence said otherwise.
4. **Reconcile found five things**, each with evidence: an ID pattern holding on 97%, a 3.1% grade disagreement, a systematic pay lag, a status code with no counterpart, and 41 orphans.
5. **Maya decided all five.** Workday owns grade; payroll owns amounts paid; `AB` became a governed Absconding state; the orphans were parked, not guessed.
6. **Meaning attached to the canonical layer** — glossary terms people fight over, rules anchored to Acts, formulas Finance can book.
7. **Two clocks** made *"what was the carry-forward cap in March?"* and *"what did we believe on 10 April?"* both answerable.
8. **The graph caught a ₹40,333-per-person contradiction** between two documents nobody had read side by side.
9. **The ontology is governed** — registering a type needs approval, constraints are advisory in the Lake and blocking at the gate, and certification expires.
10. **The Autopilot proposed everything and decided nothing** — and every improvement it suggests is measured, then kept or automatically reverted.

---

*Companion to [Understanding_The_Context_Graph.md](Understanding_The_Context_Graph.md), which teaches the same concepts through a customer-support example.*
