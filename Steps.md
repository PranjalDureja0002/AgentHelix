Act 1 · Two raw worlds — Context Connect (1.5 min)
Click Context Connect. Point at your HRMS Context (Neon, PostgreSQL) source → click Tables → "31 real HR tables, ~7,300 rows, read in place — never copied."
Now add the documents: on the Directory connector card, open the drawer → Upload files → Choose files → select the 10 files in sample_docs\hr_policies_q1_2026\ → Upload & connect. → "And 10 HR policy documents."
Say: "Structured and unstructured — the two halves of every enterprise. Most tools make you pick one. We take both."

Act 2 · Compile to a governed lake — Context Composer (2 min — the first wow)
Click Context Composer → Build Context Lake.
Pick HRMS Context (Neon) as the structured source, tick the HR Policies (Directory) source, name it HR Production Lake, click Transform to Context Lake.
Let it stream and narrate: Connect → Discover → Model → Entities → AI author → Documents → Link graph → Ready.
Say: "Raw tables are becoming business meaning — the AI is authoring governed metrics, glossary, and rules from the schema; foreign keys become join concepts; the policy PDFs are summarized and linked to the tables they govern. About 110 governed concepts — every one draft, awaiting human sign-off."

Act 3 · The brain — Context Graph + Context Atlas (1.5 min)
Context Graph → zoom/pan. "Your enterprise as a brain, not a scatter plot." Point out the layers: tables (grounding), green Entities, the Join references, Metrics, and the Document nodes linked in.
Context Atlas → type notice in search; click the Reference and Document filter pills.
Say: "We didn't make a node per column. Meaning lives in the entities, joins, and metrics that reference the tables — exactly how Google's own OKF bundles are structured. We're standard-conformant and portable."

Act 4 · Governed & queryable — Context Copilot (1.5 min — capture the baseline)
Switch to localhost:5174. Confirm the product selector shows HR Production Lake. Ask, one at a time:

"How many employees are active?" → ~229, with the governed SQL shown. → "An external agent answering live data through the governed gateway — the SQL was generated from the context and shield-checked."
"What is the notice period?" → "60 days for grade G6+, 30 below." → Remember 60 — it's about to change.
Say: "It shows its work — the SQL, the rows, the policy it cited. No black box."

Act 5 · Structured change — Context Pulse (CDC) (2 min)
Back on :5173 → Context Connect → HRMS Context card → CDC button → Enable capture (if not already).
Under Simulate a source change, click Add a new table → "I just created a brand-new table in the production database."
Click Sync now → watch it detect + re-model → "The lake grew a new concept, automatically."
(Optional numeric flip) click Log a training → Sync now, then re-ask the copilot "How many training enrollments are completed?" → the count ticks up.
Say: "This is the leadership question — what happens when data changes? Most 'AI knowledge bases' rot the moment they're built. Ours captures the change and re-derives only what's affected, with a timestamped trail in log.md."

Act 6 · Unstructured change, by voice — ContextOps (3 min — the headline)
Click ContextOps. Target = HR Production Lake. Mode = upload → drop the 3 files from sample_docs\hr_amendments_q2_2026\ (or use the pre-filled directory).
Analyze changes → open the Notice Period Q2 card → show the semantic diff: notice period 60 → 90 days, red-to-green. Point at the recommended strategy (Version & link).
Click the microphone, allow mic, say clearly:
"Keep both versions and link them, and make the new one current from April first."

Interpret → resolves to Version & link, effective 2026-04-01 → Approve & apply.
Say: "That's the moat. Keeping a semantic layer current as policies change normally means a data team re-modeling by hand every quarter. Here an HR owner did it by voice, in thirty seconds — versioned, cross-linked, and logged."

Switch to the Copilot and ask:
"What is the notice period now, and what changed from the previous version?"
→ "90 days for G6+, up from 60 in the Q1 version, effective April 1, 2026" — citing both versions.

Say: "Same question, minutes apart, different answer — and it explains why, with the source. A living context layer."

Act 7 · Trust & agent-ready — Context Trust + Context MCP Hub (1 min close)
Context Trust → the scorecard. "Governance-grade: verification, coverage, link health. It's low now — because every concept is still draft, awaiting human approval. That's the point: nothing reaches an agent ungoverned." (Optionally verify one concept in Context Studio and show the score rise.)
Context MCP Hub → "And here's how any agent consumes it — a standard MCP endpoint, copy-paste config, read-only and cited. The platform never runs the agent; it serves the trusted context."
Close:

"Fragmented data in — one governed, living context layer out. Structured and unstructured, kept current by capture and by voice, served to any agent on an open standard. That's Context Cortex."

Quick reference card
Need	Value
Upload docs	Context Connect → Directory → Upload files → sample_docs\hr_policies_q1_2026\ (10 files)
Baseline Qs	"How many employees are active?" · "What is the notice period?"
Q2 files (Act 6)	sample_docs\hr_amendments_q2_2026\ (3 files)
Voice phrase	"Keep both versions and link them, make the new one current from April first."
After-merge Q	"What is the notice period now, and what changed?"
If mic fails	just type the phrase → Interpret
If Neon is slow	narrate over the pre-built lake instead of rebuilding
Want me to turn this into a clean printable one-page Artifact you can keep beside you during the demo?