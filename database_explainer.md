# HR Database — Table-by-Table Explainer

A plain-language walkthrough of all **31 tables** seeded into the HR PostgreSQL
database (`backend/app/seed/seed_hr30.py`). For each table: **what it represents**,
then **every column in plain English** with real example values from the seeded data.

The data is a realistic mid-size Indian company: **250 employees**, ~7,300 rows
total, deterministic (fixed seed), all wired together with real foreign keys.

---

## How to read this

- Every table has an **ID column** (e.g. `employee_id`) that uniquely identifies each row.
- Any column ending in another table's name (e.g. `department_id` inside `hr_employee`)
  is a **link** — it points to a row in that other table. This web of links is what
  the platform turns into the **knowledge graph**.
- Some tables are **effective-dated** (`effective_from` / `effective_to`) — they record
  *when* a fact was true, so you can ask "what was this as of last March?"

---

## Group 1: The "org structure" tables (the skeleton of the company)

### 1. `hr_location` — the company's offices *(6 rows)*
Where people physically work.
- **location_id** — the office's ID number (1, 2, 3…)
- **name** — office name (e.g. "Bengaluru")
- **city** — the city (Bengaluru, Mumbai, Pune, Gurugram, Hyderabad, Chennai)
- **country** — always "India" here

### 2. `hr_org_unit` — the top of the company tree *(5 rows)*
The biggest business divisions.
- **org_unit_id** — the unit's ID
- **name** — Corporate, Technology, Commercial, Operations, People & Culture
- **parent_org_unit_id** — which bigger unit it sits under. "Corporate" is empty
  (it's the top); the other four point up to Corporate.

### 3. `hr_department` — departments *(13 rows)*
The real teams people belong to.
- **department_id** — department ID
- **name** — Executive, Human Resources, Finance, Platform Engineering, Field Sales,
  Payroll, IT Support, etc.
- **org_unit_id** — which big division (from table 2) it rolls up to
- **parent_department_id** — a parent department, if it's a sub-team of another

### 4. `hr_cost_center` — the money buckets *(13 rows)*
This is the bridge between HR and Finance — every department has a cost center that
its spending is charged to.
- **cost_center_id** — ID
- **code** — the finance code (e.g. "CC-1000", "CC-1010")
- **name** — e.g. "Finance CC"
- **department_id** — which department this budget belongs to

---

## Group 2: The "job architecture" tables (roles & pay structure)

### 5. `hr_job_family` — broad career tracks *(5 rows)*
- **job_family_id** — ID
- **name** — Engineering, Sales, Operations, G&A, Leadership

### 6. `hr_job` — actual job titles *(40 rows)*
Each family has 8 seniority levels, giving 5 × 8 = 40 jobs.
- **job_id** — ID
- **title** — e.g. "Engineering Manager", "Sales Director", "Operations Associate"
- **job_family_id** — which family (table 5) it belongs to
- **level** — seniority as a number 2–9 (2 = Associate, 6 = Manager, 8 = Director,
  9 = Vice President)

### 7. `hr_pay_grade` — salary bands *(9 rows, G1–G9)*
- **pay_grade_id** — ID
- **code** — "G1" through "G9"
- **min_salary** — bottom of that grade's pay range (e.g. G1 = ₹500,000)
- **max_salary** — top of the range (e.g. G1 = ₹900,000)

### 8. `hr_salary_band` — currency + midpoint for each grade *(9 rows)*
- **band_id** — ID
- **pay_grade_id** — which grade (table 7) this is for
- **currency** — "INR"
- **midpoint** — the middle of the pay range (used as the "target" salary)

### 9. `hr_position` — actual seats/chairs *(60 rows)*
A job is a *type* of role; a position is a *specific seat* in a specific department
(which may be filled or vacant).
- **position_id** — ID
- **title** — the seat's title
- **job_id** — which job (table 6) it maps to
- **department_id** — which department the seat lives in
- **is_open** — true/false: is this seat currently vacant? (~10% are open)

---

## Group 3: The "catalog" tables (lists HR reuses everywhere)

### 10. `hr_benefit_plan` — the benefit menu *(5 rows)*
- **benefit_plan_id** — ID
- **name** — Health Insurance, Dental, Life Insurance, Meal Card, Gym
- **category** — Health / Insurance / Wellness
- **monthly_cost** — what the plan costs per month

### 11. `hr_leave_type` — kinds of leave *(5 rows)*
- **leave_type_id** — ID
- **name** — Annual, Sick, Casual, Maternity, Unpaid
- **annual_quota** — days allowed per year (Annual = 22, Sick = 12, Casual = 8,
  Maternity = 180, Unpaid = 0)

### 12. `hr_skill` — the skills catalog *(8 rows)*
- **skill_id** — ID
- **name** — Python, SQL, Kubernetes, Negotiation, Forecasting, Recruiting, Payroll,
  Leadership
- **category** — Tech / Sales / HR / Soft

### 13. `hr_competency` — behavioural traits *(5 rows)*
- **competency_id** — ID
- **name** — Ownership, Collaboration, Customer Focus, Innovation, Execution

### 14. `hr_training_course` — the course catalog *(5 rows)*
- **course_id** — ID
- **title** — Data Privacy 101, Leadership Essentials, Advanced SQL, POSH Compliance,
  Cloud Foundations
- **provider** — Internal / Coursera / Udemy / AWS
- **hours** — course length in hours

---

## Group 4: The center of everything

### 15. `hr_employee` — the people *(250 rows)*
This is the **hub** — almost every table below points back to it. Employee #1 is the CEO.
- **employee_id** — the person's ID
- **full_name** — their name
- **email** — their work email
- **department_id** — which department (table 3) they're in
- **job_id** — their job (table 6)
- **position_id** — the specific seat (table 9) they fill
- **manager_id** — **their manager's employee_id** — this one column builds the entire
  org chart / reporting chain
- **location_id** — which office (table 1)
- **pay_grade_id** — their pay grade (table 7)
- **hire_date** — the day they joined
- **termination_date** — the day they left (empty if still employed)
- **status** — "active" or "terminated" (about 9% are terminated) — this is the column
  that answers "how many people work here right now?"

---

## Group 5: Facts *about* each employee (these repeat per person)

### 16. `hr_employment_history` — their role over time *(250 rows)*
Tracks which job/department a person held during which dates.
- **history_id** — ID
- **employee_id** — whose history this is
- **job_id** — the job held
- **department_id** — the department at that time
- **effective_from / effective_to** — the start and end dates that role was valid
  (empty end = current)

### 17. `hr_compensation` — salary over time *(250 rows, confidential)*
- **comp_id** — ID
- **employee_id** — whose pay
- **base_salary** — their base pay (scaled by seniority level)
- **currency** — "INR"
- **effective_from / effective_to** — the window this salary was valid (empty end =
  current salary). This lets you ask *"what was their salary as of last March?"*

### 18. `hr_bonus` — annual bonuses *(200 rows)*
- **bonus_id** — ID
- **employee_id** — who got it
- **fiscal_year** — 2024 or 2025
- **amount** — the bonus amount

### 19. `hr_benefit_enrollment` — who signed up for which benefit *(300 rows)*
- **enrollment_id** — ID
- **employee_id** — who enrolled
- **benefit_plan_id** — which plan (table 10)
- **enrolled_on** — the date they enrolled

### 20. `hr_leave_balance` — leave days remaining *(500 rows)*
- **balance_id** — ID
- **employee_id** — whose balance
- **leave_type_id** — which leave type (table 11)
- **balance_days** — how many days they have left

### 21. `hr_leave_request` — leave applications *(300 rows)*
- **request_id** — ID
- **employee_id** — who applied
- **leave_type_id** — type of leave
- **start_date / end_date** — the leave period
- **status** — approved / pending / rejected

### 22. `hr_attendance` — daily attendance *(2,000 rows)*
- **attendance_id** — ID
- **employee_id** — who
- **work_date** — the day worked
- **hours** — hours worked that day (roughly 6–9)

### 23. `hr_employee_skill` — who has which skills *(~700 rows)*
Links people ↔ skills (a person can have many skills; a skill is held by many people).
- **id** — ID
- **employee_id** — the person
- **skill_id** — the skill (table 12)
- **proficiency** — how good, on a 1–5 scale

### 24. `hr_training_enrollment` — courses people took *(400 rows)*
- **id** — ID
- **employee_id** — who
- **course_id** — which course (table 14)
- **status** — enrolled or completed
- **completed_on** — completion date

### 25. `hr_certification` — professional certificates held *(180 rows)*
- **certification_id** — ID
- **employee_id** — who holds it
- **name** — AWS SAA, PMP, SHRM-CP, or CFA L1
- **issued_on** — when earned
- **expires_on** — when it expires (3 years later)

### 26. `hr_performance_review` — appraisals *(400 rows)*
- **review_id** — ID
- **employee_id** — the person being reviewed
- **reviewer_id** — the employee doing the review (points back to `hr_employee` too)
- **period** — 2025-H1, 2025-H2, or 2026-H1
- **rating** — score from ~2.5 to 5.0

### 27. `hr_goal` — goals / OKRs *(500 rows)*
- **goal_id** — ID
- **employee_id** — whose goal
- **title** — the goal text
- **status** — on_track / at_risk / done

---

## Group 6: The recruitment funnel (hiring new people)

### 28. `hr_job_opening` — open positions being hired for *(40 rows)*
- **opening_id** — ID
- **job_id** — the job being hired (table 6)
- **department_id** — the department hiring
- **status** — open or closed
- **opened_on** — when the requisition opened

### 29. `hr_candidate` — external applicants *(300 rows)*
People who aren't employees — they applied from outside.
- **candidate_id** — ID
- **full_name** — candidate's name
- **email** — their email
- **source** — how they came in: LinkedIn / Referral / Careers Site / Agency

### 30. `hr_application` — an application to an opening *(350 rows)*
Connects a candidate to a specific job opening.
- **application_id** — ID
- **candidate_id** — who applied (table 29)
- **opening_id** — which opening (table 28)
- **stage** — where they are in the pipeline: applied → screen → interview → offer / rejected
- **applied_on** — application date

### 31. `hr_interview` — interviews conducted *(300 rows)*
- **interview_id** — ID
- **application_id** — which application (table 30) this interview is for
- **interviewer_id** — the *employee* (table 15) doing the interview
- **round** — interview round number (1, 2, or 3)
- **result** — pass / fail / pending

---

## The whole story in one line

Tables **1–14** set up the *structure* (offices, departments, jobs, pay, benefits,
skills) → Table **15** is the *people* → Tables **16–27** are *everything that happens
to those people* (pay, leave, attendance, training, performance) → Tables **28–31** are
*hiring new people*.

Every `_id` column ending in another table's name is a **link** — and that web of links
is exactly what the platform turns into your knowledge graph.
