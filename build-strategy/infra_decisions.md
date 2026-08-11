# Infrastructure Decisions — Explained in Plain Words

**This note explains the infrastructure decisions behind Context Helix and the Platform Control Plane in language that assumes no PostgreSQL background. Its central recommendation has changed. The previous version argued at length for *three* databases on one server; the client has since ruled: *"Ok. Then I will proceed with 1 DB only."* That ruling now governs, and the three-database argument is **superseded** wherever it appears. There is **one** database holding all three products, with each product's tables carrying a name-tag. The old reasoning was sound and is not disowned — §4 is the honest bill for choosing differently, and §5 is the genuinely good news that came with it. Where this note and [07 · The Target Architecture](07_Platform_Control_Plane.md) disagree, 07 governs.**

---

## The decisions at a glance

| # | Decision | Where it landed | Extra cost |
|---|---|---|---|
| 1 | PostgreSQL | **One database**, `agentcore`, on the server that already exists | **Zero** |
| 2 | Naming | AgentCore keeps its existing table names. New platform tables start `platform_`, new Helix tables start `helix_` | Zero |
| 3 | The four conditions | Four safety measures, all mandatory, all checked automatically on every build | Small, and unavoidable |
| 4 | Redis | Shared is acceptable, with four conditions | Saves roughly $100–300/month |
| 5 | Alembic migrations | Same tool, **three** separate chains and three tracking tables | Zero |
| 6 | Backend processes | Three processes alongside the six microservices — two of which change folder | One more container |
| 7 | Changing AgentCore | Expand-contract, flag-gated, one step at a time | Not zero — this *is* the work |
| 8 | Repair AgentCore's start-up first | A standalone release before anything else begins | Small, and unavoidable |

Decisions 1, 2, 4, 5 and 6 are cheap and now settled. Decisions 3, 7 and 8 need a sponsor's explicit blessing, because they involve touching a live system and paying an ongoing cost to keep it safe.

---

## 1 · First, three words that sound the same but are not

Most of the disagreement about "separate database" came from here. Three different things get called the same thing in conversation, and they carry wildly different price tags.

| Term | Picture it as | Does it cost money? |
|---|---|---|
| **Server** | An apartment **building** | **Yes** — a new Azure resource, roughly $700–1,000/month for the tier we need (indicative; confirm against the actual tier) |
| **Database** | A **flat** inside that building | **No** — one SQL command against the building you already rent |
| **Schema** | A **room** inside that flat | **No** |

Nobody ever proposed a new building. The argument was only ever about whether the three products get three flats or share one. **The ruling is one flat** — the one AgentCore already occupies. It is called `agentcore`, it already exists, and we are not renaming it: that would mean changing every connection string, every stored password entry and every deployment setting in the estate, in exchange for a nicer noun.

Because everyone is now in one flat, a fourth word matters that did not before:

| Term | Picture it as | Cost |
|---|---|---|
| **Table prefix** | A **name-tag on the furniture** — "this shelf is Helix's" | No money. Some discipline, permanently |

We are not using rooms, even though they would be the natural mechanism. §2 explains why.

---

## 2 · The decision: one flat, three sets of name-tags

Every table in the shared database carries a name that says whose it is.

| Product | Name-tag | Tables | Examples |
|---|---|---|---|
| **AgentCore** | *no tag* — its existing names | 69 today | `user`, `organization`, `agent`, `department` |
| **Platform control plane** | starts `platform_` | ~54 (new) | `platform_orgs`, `platform_role_bindings`, `platform_secrets` |
| **Helix** | starts `helix_` | ~61 (new) | `helix_lakes`, `helix_concepts`, `helix_cdc_slots` |

About 182 in total. Recount when the platform tables are actually created rather than quoting that figure from memory.

### Why AgentCore's tables are not renamed

The tidy-minded instinct is to give AgentCore a tag too, so the scheme is symmetrical. **We are deliberately not doing that, and the asymmetry is a feature.**

Renaming AgentCore's 69 tables is not one job. It is 69 renames against a live production database; 188 existing change-orders that all mention the old names; roughly 66 columns pointing at the user table alone; a piece of AgentCore's deletion code that builds its table list by reading the program's own memory at run time; and six microservices holding their own copies of some of those names, all of which would have to ship in the same deployment or the system breaks in the gap. The benefit is that the naming looks neater on a diagram. **The cost is a high-risk migration on a system customers are using today.** We do not do it.

There is a second, quieter benefit. AgentCore's safety filter (§3) can then say *"ignore anything starting `helix_` or `platform_`"* rather than *"pay attention only to this list of 69 names"* — so every future AgentCore table is covered automatically. A rule phrased as "everything that is not somebody else's" never goes stale.

### Why name-tags rather than rooms

Rooms are unavailable for the same reason: AgentCore's tables all sit in the default room, all 188 of its change-orders assume that, and nothing in its codebase ever changes room. Moving it into its own room *is* the 69-table migration by another route. And mixing the two mechanisms produces a safety filter that must reason about both at once, which is likelier to be got wrong.

**A consequence for the Helix team:** the Helix schema as written creates its own room and switches into it, and that instruction does not survive. Every Helix table, function and custom data type gains the `helix_` tag instead. Because Helix has no production data this is a rewrite of a script that has never run in anger — a day of find-and-replace plus an automatic check that no Helix table can be created without its tag.

---

## 3 · The four conditions — four short stories

Sharing one flat is safe **only** if four things are true. All four are mandatory, all four are checked automatically on every build, and any one of them missing is a production incident rather than a code-review comment.

### Condition 1 — the shared notebook

Every application keeps a small notebook recording which database upgrades it has already applied. AgentCore's is a table called `alembic_version`, and **every time AgentCore starts up it reads that notebook and rubs out any line it does not recognise as its own handwriting.** It was written for a world in which it is the only application in the building.

> **Monday.** Helix applies its fifth upgrade. The notebook now holds two entries: AgentCore's, and Helix's `h0005`.
>
> **Tuesday.** AgentCore restarts — a routine deploy, nothing unusual. On boot it reads the notebook, does not recognise `h0005`, and deletes it. It logs a warning. Nobody sees it.
>
> **Wednesday.** Helix applies its sixth upgrade. Its tooling reads the notebook, finds no Helix entry, and concludes *"this must be a brand-new database."* So it starts again from upgrade one, which says *create the concepts table*. That table already exists. Crash.
>
> **Thursday.** Someone tries to fix it. The error contains the phrase `Can't locate revision identified by`. That exact phrase is one of two strings AgentCore's own recovery code watches for — and its response is to throw the notebook away entirely, wiping the upgrade history of **all three** products at once.

Every step of that is verified in AgentCore's source. None of it is anyone's fault.

**The fix: three notebooks with three different names.** AgentCore keeps `alembic_version` and needs **no code change at all** — that is the point of leaving its default alone. The control plane writes in `alembic_version_platform`, Helix in `alembic_version_helix`. AgentCore looks its notebook up by name, so it can only ever find, and only ever throw away, its own.

### Condition 2 — the over-helpful housekeeper

On start-up AgentCore also checks a list of *"tables I ought to have"* and creates any that are missing. That list is built from whatever code is loaded into **that running program**.

So each product runs as its own program with its own list, and nobody's list can contain another product's tables. This is a rule with teeth: the two new products are **forbidden from using the shared list AgentCore uses**, and the tool that produces it is banned outright from their dependency lists so a developer cannot reintroduce it by accident. A build check imports all three products at once and asserts the three lists have nothing in common.

### Condition 3 — the fussy inspector, and the tidy-up robot

This is the critical one, and it has two failure modes with very different personalities.

**The fussy inspector.** When AgentCore starts it compares the database against its own expectations and refuses to start if it sees anything it does not recognise. Today it has no filter at all — verified, the setting is simply absent from the file.

> The morning after Helix's first tables are created, someone restarts an AgentCore pod. AgentCore sees 115 tables it has never heard of, decides the database is wrong, and **stops**. Not degraded — stopped. Every AgentCore customer is down, and the cause is a product they do not use.

**The tidy-up robot.** The same missing filter has a second effect. When a developer asks the tool to write the next upgrade script, it proposes deleting anything it does not recognise — *"delete the Helix concepts table"*, and 114 more. Whether that ever runs depends on whether a human read the generated file before approving it.

**The first failure is loud and stops everything. The second is quiet and destroys data.** Both are fixed by a filter in each product's configuration. **AgentCore's is a refusal list** — ignore anything tagged `helix_` or `platform_`, everything else is mine. **Helix's and the control plane's are permission lists** — pay attention only to my own tag. The polarity differs on purpose: AgentCore's table set is open-ended so it must be described by exclusion, while the other two are closed by construction.

**One thing that must always be said in the same breath:** this filter does **not** cover the housekeeper of Condition 2. They defend different doors — the filter guards the upgrade tool, the separate lists guard the start-up table creation, and AgentCore runs the start-up creation *before* the upgrade tool. A reader who implements one and believes they are covered is wrong.

### Condition 4 — the keyring

Each product connects using its own account, and each account gets keys **only to its own tables**. Everything else is revoked.

The mechanism is deliberately not "somebody remembers to write the permission when they add a table". It is a small routine that runs automatically as the last step of every upgrade in every product, walks that product's tables, and grants exactly the right keys. **That converts "somebody must remember" into "the upgrade does it, and the build fails if it did not."** An honest improvement over discipline — but **not** a wall (§4), and carrying one caveat large enough to have its own section at the end of this note.

---

## 4 · What we gave up, said plainly

These are trades accepted with open eyes. None is a mistake, and none may be presented as having been solved.

**The boundary is now a discipline, not a wall.** Under three flats, a connection to AgentCore's flat simply *could not name* a Helix table; the separation was a property of the building. It is now a property of a permissions list plus three small configuration files — both correct today, both editable by anyone with commit access or a database prompt.

**Every new table needs its permission set correctly.** The automatic routine covers tables created the normal way. A table created outside that path — by an emergency fix, by an operator at a console — gets whatever the defaults happen to give it, and nobody reviews that.

**Three small configuration files must never break.** Delete AgentCore's filter and production refuses to start on the next restart: loud, immediate, obvious. Delete Helix's or the control plane's and the next generated upgrade script quietly proposes deleting the other products' tables: silent, and catastrophic if approved. A specific automated test exists for the quiet one, because the quiet one is the one that kills you.

**One bad migration now reaches all three products.** A mistake in Helix's upgrade used to be contained to Helix. One accidental mass-delete, one disk-full, one exhaustion of the connection limit now takes down AgentCore, the control plane and Helix together.

**And the single most severe consequence: restoring to a point in time is now all-or-nothing.** You cannot restore Helix to Tuesday without restoring AgentCore to Tuesday. If Helix corrupts something on Wednesday and the answer is "roll back to Tuesday night", that costs AgentCore two days of production work. This deserves its own line in every conversation about backups, and there is no clever way around it while the products share a database.

**Six PostgreSQL add-ons now live inside AgentCore's database** — hierarchy handling, vector search, text search and three others that Helix needs and AgentCore does not use. That is precisely the exposure the three-database argument cited. Accepted. **The connection budget is shared too:** AgentCore's workers, the control plane and five Helix services all draw on one pool of simultaneous connections. That arithmetic must be done against the real server tier before the first platform table is created; it is not done here because the tier is unconfirmed, and inventing a number would be worse than leaving the gap visible.

**Moving Helix onto its own server later is now harder.** It was a clean copy of one flat. It is now a filtered export — pull out everything tagged `helix_`, strip the tags, recreate the accounts — plus, because of §5, the deliberate severing of three links that today work natively. **Unifying the catalogues buys simplicity now and costs separability later.** Both halves of that sentence belong together every time it is mentioned.

---

## 5 · What got genuinely simpler

This is real good news, not consolation.

### The model catalogue can now be one physical table

Under the previous design, when a model such as Claude Opus 4.7 was approved the approval was recorded centrally but **each product still kept its own physical copy of the row**. That was not a preference. Helix's schema has fourteen enforced links onto its connections, model and MCP tables — the kind that says *"if the parent goes, delete these children too"* — and PostgreSQL cannot enforce a link crossing from one flat to another, so moving the parent out would have silently severed all fourteen.

**Every one of those links was severed by a flat boundary. Not one is severed by a name-tag.** PostgreSQL enforces links freely within a database and does not care what the parent is called. The whole argument for duplicate copies was cross-flat reach, and there is no longer any.

**So the ruling reverses. One catalogue, one physical table, and the single-database decision is exactly what unlocked it.** One `platform_model_registry`, one `platform_mcp_servers`, one `platform_connections`. Helix's links point at them directly; so does AgentCore's link from its guardrail catalogue. All fourteen survive as real, database-enforced rules. **No bridge, no copying job, no reconciliation, no "eventually the two copies agree".** What disappears is the second copy.

**The work that is left is real.** Merging two tables designed separately means settling three known disagreements. AgentCore allows a model row with no owning organisation and the unified table cannot, so that backfill comes first. AgentCore's main application thinks the valid environments are *uat* and *prod* and defaults to *uat*, while its own model microservice thinks they are *test*, *uat* and *prod* and defaults to *test* — **two definitions of one table, disagreeing in production today**; the unified column takes the wider set. And AgentCore's connection catalogue and Helix's are the same object under two names, Helix's being the richer.

### Cross-product questions now just work

*"Show me every Helix context product that depends on a model that has been retired."* Under three flats that needed a service call, a copy of the data, and a story about how stale the copy might be. In one database it is one ordinary query. And one address per service instead of three: one secret-store entry, one set of credentials to rotate, one place to look when something cannot connect.

### The caching layer gets simpler, and availability improves

The plan had a four-level cache, one level of which existed purely to hold **copies** of control-plane data inside each product's own flat, because reading across flats was impossible. That level is deleted; a product now reads the real control-plane tables directly.

Previously, if the control-plane service went down, products served answers from copies of unknown age flagged as possibly stale. **Now, if that service goes down, products read the real rows: exact, not stale. There is no lag, because there is no copy.** What still fails is narrower: nothing can be *changed* centrally, no login token issued or refreshed (which is why a permanent emergency local login is required regardless), approvals do not move, and **secrets cannot be decrypted** — the key that unlocks them is held by the service, not the database, so a secret row read directly is unreadable ciphertext. Correct behaviour, and a feature rather than a gap.

One caveat with a date on it: **AgentCore cannot read those tables directly on day one.** They require the reading application to declare which customer it is acting for on every request, and AgentCore has never done that anywhere in its code — verified, zero occurrences. Until it adopts that (§9) it reads the catalogue over a service call, as it does today.

---

## 6 · Redis: sharing is acceptable, with conditions

Unchanged by the database decision, and the pushback here is reasonable: a second Azure Managed Redis instance is a **real monthly bill**, roughly $100–300 depending on tier.

**The risk, stated plainly.** AgentCore exposes an endpoint that erases the entire cache instantly with **no authentication check of any kind** — one of six routes on that page, and **none of the six has any authentication at all**. On a shared instance, anyone who can reach AgentCore's API can wipe Helix's cache and the control plane's too. **Why it is survivable:** a flush costs a rebuild, reset counters and dropped sessions — an **availability blip, not data loss and not a breach**, *provided no product keeps anything authoritative in Redis*.

**Share Redis if you take all four conditions:**

1. **Fix the cache endpoints properly** — authentication on all six routes, and replace "erase everything" with a targeted delete over an explicit key-prefix list that **can never include the authentication keys, for any caller**. **Until this lands, no Redis may be shared.**
2. **Every key carries a hard product prefix**, built in one function with a test guarding it.
3. **Treat Redis as pure cache.** Nothing authoritative; everything rebuildable from PostgreSQL. This is what turns condition 1's failure mode from a disaster into a blip.
4. **Check the eviction policy and the cluster mode before committing.** Neither has been asked yet. "Evict anything" means the products evict each other's data; "never evict" means a full instance fails *writes* for all products at once.

**And an argument *for* sharing.** Both products call the same Azure OpenAI endpoint. Two rate limiters that cannot see each other produce rejected requests neither product can explain, in the middle of a demo. A shared Redis is the natural home for a single shared limit against a single provider ceiling.

---

## 7 · Alembic: same tool, three separate chains, one database

Alembic applies database changes in order. All three backends use it — same tool, same commands, same conventions. What must be separate is **where each product's change files live** and **which notebook records them**: three folders, three notebooks, three filters.

**Why the files cannot share a folder.** Each change file says *my ID is X* and *I come after Y*, forming a chain the tool walks in order. AgentCore's start-up command means *find the end of every chain in my folder and run all of them* — so another product's files in that folder would be executed by AgentCore on its own start-up. A naming convention is not an execution boundary. Sharper still: adding, renaming or deleting any file there is exactly what produces the error phrase that triggers AgentCore's throw-away-the-notebook recovery from §3. Treat that folder as immutable — not "avoid changing", immutable.

**One setting the single-database decision has made genuinely important.** Before running, each change takes a numbered queue ticket so two changes cannot run at once. Under three flats those tickets sat in three unrelated queues and a clash would have been harmless. **Under one flat they share one queue, so the numbers must now genuinely differ** — otherwise a slow Helix migration silently blocks an AgentCore deployment and then fails it. AgentCore's is `112233`, verified in its source and unchanged; the control plane takes `770311`, Helix `880412`. Beyond the tickets, running all three at once is safe: they touch entirely separate tables. The one real ordering rule — shared catalogue tables before Helix's links to them — is handled by doing the steps in the right order.

**One thing to budget for.** Helix's schema is **not in Alembic at all**: it is hand-written SQL, 5,383 lines across eight files by direct count, with its own tracking mechanism and no way back. Adopting Alembic is a **port**, not a reuse, and it cannot start until five confirmed defects in that SQL are fixed, because the pack does not currently run top to bottom. The control plane's schema is new and starts in Alembic from its first line at no extra cost.

---

## 8 · How the backends start up

**Three application processes, not one:** AgentCore, the control plane and Helix, each with its own entry point, container and dependencies, following the pattern the six existing microservices already use.

| What | Port | Note |
|---|---|---|
| AgentCore backend | 7860 | Existing |
| model-service | 8001 | **Moves folder to the platform side. Port unchanged** |
| mcp-service | 8002 | **Moves folder to the platform side. Port unchanged** |
| pinecone-service | 8003 | Stays with AgentCore |
| graph-rag-service | 8004 | Stays with AgentCore |
| guardrails-service | 8005 | Stays with AgentCore |
| region-gateway | 8006 | Stays with AgentCore |
| **Platform Control Plane** | **8007** | New |
| **Helix services** | **8100–8104** | New |

All six microservice ports were re-verified three ways each — the container's declared port, the start-up command and the code default — and all three agree in every case. **Earlier drafts and one line of `clarifications2.0.md` transpose guardrails and pinecone; the table above is correct and that line is a defect to be fixed.**

**Two services move folder and neither changes port**, because the model and MCP catalogues become shared platform concerns and the services that serve them should sit beside them. The rule is firm: **a service that moves folder keeps its port, its image name, its address and its API key.** Moving a folder is a change to how code is filed; renumbering a live service is a change to how it is deployed, and carries real risk for no benefit.

**Why the new backends cannot live inside AgentCore's process.** On boot AgentCore creates every table on a single global list built from whatever code got loaded into that process. Import another product's models and AgentCore silently creates that product's tables outside its migrations; moments later its self-check finds the database no longer matches expectations and **halts start-up**. One import statement is enough. Commercially, too: **separate processes are what make "sell Helix alone, or AgentCore alone" physically true.** The single-database decision changes where the data sits, not what is deployable.

**How it fits together for the user.** Three backends, one front door. The web server routes by URL: `/platform/` to the control plane, `/helix/api/` to Helix, `/api/` to AgentCore, everything else to the shared login and product picker. The user visits one address, signs in once, picks a product, and lands in whichever backend serves it. Because it is all one address, AgentCore's existing cookie and cross-origin settings need no change.

---

## 9 · What changes in AgentCore, and why it is safe

Everything above describes boundaries. This section describes the work, and it is the most important one in the note.

It lands on a sponsor's desk as a sentence that sounds alarming: *"we are going to modify the production system."* **The reassurance is not "we will be careful". It is a method** — expand-contract, whose defining property is that **the system is fully working at every step, and you can stop at any step and stay there indefinitely.**

### The method, in plain words

You want to replace something. You never replace it. You do this instead:

1. **Expand.** Add the new thing *alongside* the old one. Nothing reads it; the system behaves exactly as before.
2. **Write to both.** When the old thing is updated, update the new one too. The old one still counts.
3. **Backfill.** Copy the history across in a one-off job, rehearsed against a copy of production first.
4. **Read from both, serve the old answer.** Compute the answer both ways on every request, serve the old one, and count every disagreement on a dashboard.
5. **Cut over.** Once that count has read zero for a sustained period against real traffic, flip a switch. The old machinery stays in place and stays maintained; the switch flips back in seconds.
6. **Contract.** Only now, and only after the counter has read zero for a full release, delete the old thing.

Step 6 is the only one that cannot be cleanly undone — which is why it is always last, and why it is gated on **a number rather than a date**.

### A worked example: how a person's role is stored

Today AgentCore stores each person's role as a single word on their user record — `developer`, `super_admin` — with no workspace attached. The target is a list of *grants*: "Priya is a workspace admin **of PwC-HC1-Ext**", each with a start date, an expiry and a record of who granted it.

| Step | What we do | What a user notices |
|---|---|---|
| 1 | Create the grants table. Nothing reads it. | Nothing |
| 2 | When an administrator changes someone's role, write the old word **and** a grant row. | Nothing |
| 3 | Copy every existing user's word into a grant row, in a rehearsed one-off job. | Nothing |
| 4 | On every request, compute permissions **both** ways. Serve the old answer. Log every disagreement. | Nothing |
| 5 | Flip the switch. The grants are now the answer. The old word is still written and still correct. | Nothing — that is the test |
| 6 | Delete the old column, after the disagreement counter has read zero for a full release. | Nothing |

The correct outcome is that **nobody notices anything**. Step 4 also buys something for free: AgentCore lets an administrator change the role word without touching the membership records, so the two already disagree in production today, and the dual-read counter finds those people by name before anything is switched. Where they disagree **we keep the word**, because the word is what AgentCore actually enforces — taking the "more correct" record would quietly change what someone can do, which is the regression this method exists to prevent.

**The catalogue merge of §5 rides the same ladder.** Create the unified tables with AgentCore still the sole writer; then flip the writer so the control plane writes and AgentCore's tables become automatically-maintained shadows fed in reverse, leaving every existing AgentCore screen untouched and the step reversible because both copies stay populated; then drop the old tables only after a counter the database actually keeps shows nothing has read them for a full retention window. **Drop on evidence, not on a schedule.**

### What makes it safe, beyond the method

**We record what "working" means before changing anything**, against a restored copy of production: the permissions **every single user** resolves to today — every user, not seven sample roles, because a role-level check cannot detect one person whose grants differ from their role word — and the reachability of every route for a sample of real users, recording **the records actually returned** and not just the status code, because a screen returning an empty list due to collapsed permissions passes a status-code check perfectly.

**Every change also has a named switch and a named way back** — not "we could revert the deploy", but a flag defaulting to today's behaviour that an operator can flip without a release. **And, funded first, AgentCore's start-up sequence has to be repaired before any of this is safe.**

### The hazard that must be fixed first

This is the one genuinely alarming finding, and it is a defect AgentCore has **today**, entirely independent of Helix.

On start-up AgentCore first creates any table it thinks is missing, and only then runs its list of pending change orders. So a release that adds a table has it created *before* the change order meant to create it ever runs. That change order then finds the table already there and fails — and AgentCore's response, in two separate places in the code, is to **mark every pending change order as "done" without running any of them.**

The analogy: a builder arrives, sees the wall already up, and ticks off every remaining item on the works schedule — the wiring, the plumbing, the inspection — without doing any of it. The paperwork says the job is complete. Nothing in the logs says otherwise.

The migration plan carries roughly twenty change orders that move or copy **data**, and it adds new tables to AgentCore — precisely the trigger condition. Left unfixed, the plan is one pod restart away from having its data-copying steps silently marked complete without ever running.

The fix amounts to *stop being clever*: put the automatic table creation behind a switch and turn it off in production; run change orders from a separate one-off job rather than the process serving web traffic; and **delete both "mark everything as done" fallbacks**, replacing them with a loud, hard failure. A failed deployment is a good outcome; one that silently reports success while skipping the work is the worst available.

**One new item sits at the very front of that list:** AgentCore's §3 filter should ship **on its own**, as an isolated release, and soak in production before anything else begins. While no Helix or platform table exists it does literally nothing, which makes it the lowest-risk, highest-value change in the programme.

It joins the other repairs — the unauthenticated cache endpoints, the three deletion sweeps, an administrator-only permission-change path that skips its own safety check when no password is supplied, and a cache-clearing routine that has been silently clearing nothing because it looks for the wrong key name — in what 07 calls **Gate 0**. Every item is a live AgentCore defect the team would need to fix anyway; three of them make every later step unsafe. **Fund Gate 0 as its own production release, ship it, and let it soak before any control-plane work begins.** It is the cheapest insurance in the programme, and a health fix for the system the client already owns.

### What "nothing may break" means now

The oldest version of this note answered *"nothing may break AgentCore"* with *"we will not touch it"*. That answer is gone: the client has asked for one login, one workspace tree, one approval inbox and one model catalogue, none of which can be built without touching it. **The new answer is better. "Nothing may break" means no regressions, and no regressions is proved by measurement rather than promised by avoidance.**

---

## Decisions required

1. **Confirm the single database** — one PostgreSQL database named `agentcore`, three table name-tags, AgentCore's existing names untouched, zero extra Azure cost. Recording it here means the §4 trade-offs are accepted in writing rather than discovered later.
2. **Accept the four conditions as non-negotiable, funded scope.** Any one missing is a production incident. They must be built and tested **before** the tables they protect exist — a test written after the thing it guards is a test written to pass.
3. **Approve the catalogue merge** — one physical model catalogue, one MCP catalogue, one connection catalogue on the platform side, delivered by the §9 ladder, with the final deletion gated on a measured counter rather than a date. Accepted price: a future move of Helix onto its own server becomes harder.
4. **Approve shared Redis with the four conditions**, condition 1 as a hard prerequisite. Or fund a separate instance.
5. **Confirm the two folder moves** — model-service and mcp-service move to the platform side keeping ports 8001 and 8002, and no port is renumbered anywhere.
6. **Budget the Helix Alembic port** — 5,383 lines of hand-written SQL into a proper baseline, after the five known defects are fixed. A task, not a configuration step.
7. **Approve Gate 0 as a mandatory standalone release before any control-plane work begins**, with AgentCore's start-up filter shipped first and alone within it. The single most important decision here.
8. **Accept that the control plane becomes a dependency of both products**, with the degradation contract in 07 §9 — permanent emergency local login, a survivable token-refresh path, at least two control-plane instances, and a stated availability target in the SLA.

---

## Open questions

Six of the seven below are ordinary information-gathering. The first is not: it is **blocking**, and until it is answered no document in this set — this one included — may claim that the separation between the three products is enforced rather than intended.

### The one question that must be put to the AgentCore team

Everything in Condition 4 — the keyring, the promise that each product can only reach its own tables — rests on a single fact nobody has yet established:

> **"What database account does AgentCore connect as in production, and does that account hold administrator rights?"**

**Why this one answer decides whether the customer-separation promise can honestly be made.**

Helix's promise is that customer data is kept apart **by the database itself**, not by application code remembering to add "and only this customer's rows" to every query. Suppose Helix stores concepts for two customers in one table:

| id | customer | concept | salary_band |
|---|---|---|---|
| 1 | **Customer A** | Senior Engineer | ₹28–35L |
| 2 | **Customer B** | Senior Engineer | ₹22–30L |

Customer A's connection asks for everything in that table and gets back **only row 1**. Row 2 is invisible to it — not filtered by the application, invisible at the database level. But PostgreSQL has a built-in exception: **administrator-level accounts walk straight through those rules** and see every row regardless. That is why both designs insist every application connects as a plain, unprivileged account with the bypass switched off.

**Under three flats this was survivable.** An administrator on AgentCore's flat was still outside Helix's flat, because PostgreSQL permissions do not cross between flats.

**Under one flat it is not.** If AgentCore connects as the Azure server administrator, that one connection can read every Helix and control-plane table — customer data, approval history, the audit trail — regardless of every grant, revoke and policy we install. Anyone using it (a support engineer debugging a ticket, a scheduled job, a script someone wrote in a hurry) gets **both rows** above, including Customer B's salary bands. The security would still *look* perfectly configured. It simply would not be true.

**The only evidence in the repository points the wrong way.** A checked-in configuration file gives AgentCore's database connection with the username `postgres` — the superuser. It is a local-development value and may not be what production uses, but it is the only artefact that exists, and it names the most privileged account there is. **The question is settled by one query against the production server, not by inference.**

**If the answer is "a plain, ordinary account"**, Condition 4 holds and the programme proceeds. **If the answer is "the server administrator"**, the remediation is known and not large: create a plain application account for AgentCore, transfer ownership of its 69 tables to it, and change the connection string. AgentCore still needs the right to create tables, since it creates them from inside the process serving web requests — but that is contained, because it can only exempt itself from rules on tables *it* owns, and every Helix and platform table is owned by someone else. One safeguard closes the last gap: a rule inside the database that rejects any attempt by the wrong account to create a table wearing another product's name-tag. **That is the one place in this whole design where the boundary regains a real wall rather than a discipline.**

**Until this question is answered, no document may claim the tenancy boundary is enforced.** The permission tests will pass and prove nothing — an administrator passes every permission test by reading everything it was never granted.

### Other questions, in priority order

1. **What tier is the PostgreSQL server, and what is its connection limit?** The §4 budget cannot be sized without it, and the smallest tier disables the connection pooler Helix cannot work without.
2. **Will the DBA policy permit the required PostgreSQL add-ons here?** They now land inside AgentCore's own database, which changes the change-advisory conversation already filed.
3. **What is the Redis eviction policy, and is cluster mode on in production?** Never-evict means a full instance fails writes for all products at once.
4. **Is the API internet-facing, or behind a private network?** Determines how urgent the unauthenticated cache endpoints are.
5. **How many model catalogue rows have no owning organisation?** Decides whether the merge precondition is a formality or a data clean-up with a business question attached.
6. **How does AgentCore actually reach production?** The six microservices each have a container definition, but there is **none for the main backend or frontend, no infrastructure-as-code and no compose file**, and the 31 CI workflows are dormant — not one mentions a microservice by name. That is also an argument for moving the two folders **now**, while the move has zero pipeline impact.

---

## Still urgent, and separate from all of the above

`agentcore/scripts/keyvault_master.env` is **tracked in version control and not excluded from it**. It contains 27 real secret values across 18 commits since 14 March 2026, including the signing key that also derives the key protecting stored credentials. **Rotation must precede deletion** — deleting the file does not remove it from history and does not invalidate anything it exposed.

A lower-severity companion: `region-gateway/regions.json` is also tracked and contains a literal API key for all three regions. It belongs on the same rotation list, at lower priority, and must not be allowed to dilute the primary item.

**Neither is affected by the single-database decision, and neither becomes less urgent because of it.**
