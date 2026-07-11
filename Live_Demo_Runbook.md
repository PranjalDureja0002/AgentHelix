# Cortex — Live Demo Runbook

A start-to-finish script for the leadership call: exact clicks, the SQL to paste, and the questions to ask. The platform is already reset to a **clean slate** (no lakes, no connectors).

---

## 0 · Pre-flight (2 min, before the call)

- **Services running:** backend `localhost:8000`, platform `localhost:5173`, copilot `localhost:5174`.
  To relaunch: `uvicorn app.main:app --port 8000` (in `backend/`) · `npm run dev` (in `frontend/`) · `uvicorn server:app --app-dir copilot --port 5174` (repo root).
- **Browser:** open **Chrome** (the voice step needs it) — two tabs: `localhost:5173` (platform) and `localhost:5174` (copilot).
- **Persona:** top-right switcher → **Maya Sethi · Creator** (or Alex · Admin).
- **Neon:** create a **fresh empty database** named `context_db`, and copy its connection string.
- **Files ready on disk:**
  - `sample_data/context_db.sql` — creates 31 tables + 7,297 rows.
  - `sample_docs/hr_policies_q1_2026/` — the 10 Q1 documents.
  - `sample_docs/hr_amendments_q2_2026/` — the 3 Q2 documents (used later).

**Opener (say this):** *"Every AI initiative hits the same wall — the models don't understand the business. Our HR data lives in 31 database tables and a pile of policy PDFs. I'll turn all of it into one governed, ontology-grounded context layer that any agent can safely use, and keep it alive as the business changes. We're starting from a completely blank platform."*

---

## Step 1 · Show the blank platform
Open `localhost:5173`. Walk **Context Connect** (no sources) and **Context Composer** (no projects). *"Nothing connected, nothing compiled — a blank slate."*

## Step 2 · Create the source database in Neon (run SQL)
In Neon's **SQL Editor** (connected to `context_db`), paste and run **`sample_data/context_db.sql`**.
> If the web editor balks at the ~930 KB file, run it with psql instead:
> `psql "<your context_db connection string>" -f sample_data/context_db.sql`

It creates **31 HR tables + 7,297 rows**. Refresh Neon's table browser. *"This is our enterprise HR database — employees, compensation, leave, training, recruitment."*

## Step 3 · Connect the database to Cortex
**Context Connect → PostgreSQL** → paste your **context_db connection string** → **Test & Connect**. It shows **31 tables detected**. Click **Tables** to show the raw schema.

## Step 4 · Add the documents (folder upload)
**Context Connect → Directory** connector → **Upload** → **Choose folder** → select `sample_docs/hr_policies_q1_2026` → **Upload & connect**. **10 documents** attached. *"Structured and unstructured — both halves of the enterprise."*

## Step 5 · Create a project and compile the lake
**Context Composer → New project** → name it e.g. **HR Production Lake** → Create.
On its card, **Build Context Lake** → pick the **PostgreSQL** source, **tick** the **Directory** source, keep the lake name (it defaults to the project name), **Transform**. Narrate the live stream: *Connect → Model → Entities → AI author → Documents → Link graph → Ready.* → ~**85–90 governed concepts**.

## Step 5b · Publish & share the lake (so agents can use it)
**Context Ops** → **Run golden tests** → **Publish release** — the single governed gate (OKF conformance + golden tests), no per-artifact sign-off. Then flip **Share with external agents** ON. The panel reveals the **REST base, MCP config, and share token** an agent developer pastes into their environment. *"Nothing is exposed until it's published and shared — the copilot is just one external consumer of this governed gateway."* **Until this step the copilot shows "No lake shared yet."**

## Step 6 · The graph — tables, then Bonus and its links
**Context Graph.** *"Your enterprise as a brain."*
1. Click the **Source Table** legend chip → the 31 tables isolate.
2. In the **search box**, type `bonus` → pick **hr_bonus** → it centers (ego view) with **Employee** ringed around it. Open the concept panel → point at the **FK → Employee**, the **# Examples** SQL, and the **Join** it belongs to. → *"Meaning derived automatically from the schema."*

## Step 7 · A document node
Click **Exit focused view**, then the **Document** legend chip (10 docs). Search `notice` → pick **Notice Period & Separation Policy** → its node shows the AI summary and the **tables it governs**. → *"The policy PDF is now connected, queryable knowledge — not a dead file."*

## Step 8 · Copilot — chat across both sources (baseline)
Switch to `localhost:5174`. Product = **HR Production Lake**. Ask, one at a time:
- **"How many employees are active?"** → ~**229** (shows the governed SQL) — *the structured side.*
- **"What is the notice period?"** → **60 days for G6+, 30 below** (cites the Q1 policy) — *the document side.* **Remember 60.**
- (optional) **"How many training enrollments are completed?"** → note the number (~**261**).

---

## ⚠ Before Step 9 — arm Context Pulse
**Context Pulse → Live data → your Postgres source → Manage capture → Enable capture.** This installs the change-triggers so the row changes you make next are captured. (Leave the panel open, or flip **Live auto-sync** on for a hands-off finish.)

## Step 9 · Change the source database (run SQL in Neon)
In Neon's SQL editor, run:

```sql
-- (a) A brand-new table, with a real foreign key to employees
CREATE TABLE hr_recognition_award (
  award_id     INTEGER PRIMARY KEY,
  employee_id  INTEGER REFERENCES hr_employee(employee_id),
  title        VARCHAR(200),
  awarded_on   DATE
);
INSERT INTO hr_recognition_award (award_id, employee_id, title, awarded_on) VALUES
  (1, 1, 'Spot Award Q3 2026', DATE '2026-07-10'),
  (2, 2, 'Spot Award Q3 2026', DATE '2026-07-10'),
  (3, 3, 'Spot Award Q3 2026', DATE '2026-07-10');

-- (b) Add 20 new rows to an existing table (completed trainings)
INSERT INTO hr_training_enrollment (id, employee_id, course_id, status, completed_on)
SELECT (SELECT MAX(id) FROM hr_training_enrollment) + g,
       ((g * 7) % 250) + 1, (g % 5) + 1, 'completed', DATE '2026-07-10'
FROM generate_series(1, 20) AS g;

-- (c) Modify 10 existing rows
UPDATE hr_training_enrollment SET completed_on = DATE '2026-07-11'
WHERE id IN (SELECT id FROM hr_training_enrollment ORDER BY id LIMIT 10);
```

*"I'm changing the production database directly — adding a table, inserting rows, editing rows. The platform didn't do this; it's about to notice it."*

## Step 10 · Context Pulse — detect & sync
Back in the **Context Pulse** panel → **Pending changes** shows **31** (30 row changes + 1 new table). Click **Sync now** (or it auto-applies). Then:
- **Context Graph** → search `recognition` → the new **hr_recognition_award** node is there, connected to **Employee**.
- **Context Trust** → concept count went up; **log.md** (Graph panel) has a timestamped entry.

## Step 11 · Context Pulse — incorporate 3 new documents
**Context Pulse → Documents** → target lake = **HR Production Lake** → **Upload** → **Choose folder** → `sample_docs/hr_amendments_q2_2026` (3 files) → **Analyze changes**.
- In the **"One decision for all 3 documents"** bar, click the **mic** and say: *"For all of these, keep both versions and link them, effective April first."* → **Interpret** → **Approve & apply to all 3.**
- → *"An HR owner incorporated three policy updates by voice — versioned, cross-linked, logged."*

## Step 12 · Copilot — old + new data
Back to `localhost:5174`. Ask:
- **"What is the notice period now, and what changed from the previous version?"** → **90 days for G6+, up from 60**, effective 2026-04-01 — **citing both versions** (the *document* change from Step 11).
- **"How many training enrollments are completed?"** → the number is now **~20 higher** than Step 8 (the *row* change from Step 9, via live query).
- (optional) **"How many recognition awards have been given?"** → **3** (the *new table* from Step 9).

**Close:** *"Fragmented data in — one governed, living context layer out. Structured and unstructured, kept current by database triggers and by voice, served to any agent on an open standard. That's Cortex."*

---

## Quick reference
| Need | Value |
|---|---|
| Create DB | run `sample_data/context_db.sql` in Neon `context_db` |
| Docs (Step 4) | `sample_docs/hr_policies_q1_2026/` (10 files) |
| Q2 docs (Step 11) | `sample_docs/hr_amendments_q2_2026/` (3 files) |
| Baseline Qs | "How many employees are active?" · "What is the notice period?" |
| Voice phrase | *"For all of these, keep both versions and link them, effective April first."* |
| Final Qs | "What is the notice period now, and what changed?" · "How many training enrollments are completed?" · "How many recognition awards have been given?" |
| Publish gate | **Publish + Share the lake in Context Ops** (Step 5b) before opening the copilot — else it shows "No lake shared yet" |
| Golden rule | **Enable Context Pulse capture BEFORE running the Step 9 change SQL** (so row changes are caught) |
