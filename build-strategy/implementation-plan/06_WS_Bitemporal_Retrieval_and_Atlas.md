# Workstream ATLAS — Bitemporality, Retrieval, the Context Atlas and Human-in-the-Loop

**Owner:** AMAN · **Sprints:** 1–2 (Mon 10 Aug – Fri 4 Sep 2026) · **Prefix:** `ATLAS`
**Screen group:** G — Context Atlas, 23 screens, the largest single group in Context Helix.

This workstream builds the half of the semantic core that a human touches and the half that a
question travels through. It has three interlocking parts, not two. The first is **time**: both
`helix_concepts` and `helix_edges` become bitemporal — valid time (`effective_from` / `effective_to`,
when a fact was true in the business) and record time (`recorded_from` / `recorded_to`, when the Lake
came to believe it) — with superseded rows retained forever, never overwritten. Record time is what
lets a frozen `ProductVersion` keep reading a Lake that never stops moving; valid time is what lets a
consumer ask *"what was the notice period on 15 March?"* and receive a defensible answer. The second
is **retrieval**: seed-and-edge-walk over PostgreSQL and `pgvector`, with the constraint-completeness
invariant wired in as a structural guarantee rather than a ranking preference, inside a sub-four-second
answer budget accounted for hop by hop. The third is the **Atlas workbench** — 23 screens of queues,
structured editors that never show YAML, semantic diffs, conflict cards, certification ladders,
scorecards and bulk operations, plus the blast-radius explorer that shows what breaks *before* anyone
approves the change.

The workstream sits in Sprints 1–2 because everything downstream needs it: the Gateway cannot answer
without the retrieval path, the promotion gates cannot score without the quality scorecards, and the
demo on **Friday 4 September** is not a demo at all without the Atlas queue-to-decision loop. It is
also, honestly, over budget — read [Budget arithmetic and overflow](#budget-arithmetic-and-overflow)
before planning around it.

---

## Boundary with the GRAPH workstream

| Owned by GRAPH (PRANJAL, Sprint 1) | Owned by ATLAS (AMAN, Sprints 1–2) |
|---|---|
| Base `helix_concepts`, `helix_edges` tables and non-temporal columns | Bitemporal expansion of both, as-of resolution, the retained-supersession write path |
| `helix_node_type_registry`, `helix_edge_type_registry`, the typed edge vocabulary | Constraint-completeness over `governs` / `constrains` / `diagnoses` / `applies_to` |
| Graph API v0 primitives `neighborhood()`, `paths()`, `impacted_by()` | `as_of()` primitive; the retrieval service that composes the primitives |
| Group F Graph explorer canvas and force-directed renderer | Neighbourhood-first budget enforcement, overlay lenses, conflict-lens data feed |
| Constraint layer definition and the conformance-gate hook | Validation-as-you-type surfacing of those constraints inside the Atlas editors |

ATLAS never rewrites a GRAPH-owned table in place. Every schema change here is expand–contract:
add nullable, dual-write, backfill, dual-read, prove, cut over, contract.

---

## Task summary

| ID | Title | Owner | Sprint | Days | Depends on |
|---|---|---|---|---|---|
| ATLAS-01 | Bitemporal expansion of `helix_concepts` and `helix_edges` | AMAN | 1 · 10–21 Aug | 2.0 | FND-02, FND-05, GRAPH-01 |
| ATLAS-02 | As-of resolver, `as_of()` primitive, frozen-version pin | AMAN | 1 · 10–21 Aug | 1.5 | ATLAS-01 |
| ATLAS-03 | `helix_concept_embeddings` — 1536-dim, HNSW, 32-way partitioned | AMAN | 1 · 10–21 Aug | 1.5 | ATLAS-01, FND-05 |
| ATLAS-04 | Seed-and-edge-walk serving path and the 4-second budget | AMAN | 1 · 10–21 Aug | 2.0 | ATLAS-02, ATLAS-03, GRAPH-03 |
| ATLAS-05 | Constraint-completeness invariant and its deterministic test | AMAN | 1 · 10–21 Aug | 1.0 | ATLAS-04 |
| ATLAS-06 | Atlas API surface and the persona RBAC matrix | AMAN | 1 · 10–21 Aug | 1.5 | FND-04, ATLAS-01 |
| ATLAS-07 | Atlas browser, faceted search, saved views, concept detail | AMAN | 1 · 10–21 Aug | 1.5 | ATLAS-06, FE-02 |
| ATLAS-08 | Structured editors — no YAML anywhere in the UI | AMAN | 2 · 24 Aug – 4 Sep | 2.0 | ATLAS-07, GRAPH-05 |
| ATLAS-09 | Metric builder with live source preview | AMAN | 2 · 24 Aug – 4 Sep | 1.0 | ATLAS-08, CONN-06 |
| ATLAS-10 | Business Glossary Face and Endorse / Flag | AMAN | 2 · 24 Aug – 4 Sep | 1.0 | ATLAS-07 |
| ATLAS-11 | Review queues, assignment routing, SLA clocks | AMAN | 2 · 24 Aug – 4 Sep | 1.5 | ATLAS-06 |
| ATLAS-12 | Change proposals with semantic diff and four-eyes | AMAN | 2 · 24 Aug – 4 Sep | 1.5 | ATLAS-11, PLAT-07 |
| ATLAS-13 | Blast-radius / impact explorer | AMAN | 2 · 24 Aug – 4 Sep | 1.0 | ATLAS-12, GRAPH-06 |
| ATLAS-14 | HITL reconciliation — conflict, provenance, drift, side-by-side | AMAN | 2 · 24 Aug – 4 Sep | 2.0 | ATLAS-11, CONN-08 |
| ATLAS-15 | Certification ladder, expiry, quality scorecards into gates | AMAN | 2 · 24 Aug – 4 Sep | 1.5 | ATLAS-11, LIFE-04 |
| ATLAS-16 | Bulk operations console — preview and undo | AMAN | 2 · 24 Aug – 4 Sep | 1.0 | ATLAS-12 |
| ATLAS-17 | Time-Travel Explorer | AMAN | 2 · 24 Aug – 4 Sep | 1.0 | ATLAS-02, ATLAS-07 |
| ATLAS-18 | Neighbourhood-first render budget and overlay lenses | AMAN | 2 · 24 Aug – 4 Sep | 1.0 | GRAPH-07, ATLAS-14 |
| | **Total** | | | **25.5** | |

Capacity available to ATLAS is **16.0 engineer-days** (Sprint 1 in full = 10.0; Sprint 2 shared with
the LIFE track = 6.0). The overflow is **9.5 days**. It is stated as arithmetic, not absorbed by
optimism — see the closing section.

---

## ATLAS-01 · Bitemporal expansion of `helix_concepts` and `helix_edges`

| | |
|---|---|
| **Owner** | AMAN |
| **Sprint** | 1 · Mon 10 Aug – Fri 21 Aug 2026 |
| **Effort** | 2.0 engineer-days |
| **Depends on** | FND-02 (three Alembic version tables + `include_object` filters), FND-05 (Helix schema baseline), GRAPH-01 (base `helix_concepts` / `helix_edges`) |
| **Blocks** | ATLAS-02, ATLAS-03, ATLAS-17, GRAPH-06, LIFE-05 |
| **Screens** | backend only |
| **Tables** | ALTER `helix_concepts`, ALTER `helix_edges`; CREATE `helix_concept_supersession_log` |

The two clocks go in first because every later task filters on them. A concept is not updated in
place: a write closes the current row (`recorded_to = now()`) and inserts a new row carrying the same
logical `concept_key`. Superseded rows are **retained permanently** — that is the whole basis of the
frozen-version guarantee and of the Ledger's claim to immutability. The row primary key `id` therefore
identifies a *version* of a concept, and the new `concept_key` identifies the concept itself. Edges
must point at `concept_key`, not at `id`, or every concept edit would orphan its own relationships;
that repointing is the expand–contract migration in this task.

**Subtasks**

- **ATLAS-01.1** — Alembic revision `helix_atlas_bitemporal_expand` in `helix/core/alembic/versions/`
  - ATLAS-01.1.a — Add to `helix_concepts`: `concept_key uuid NULL`, `effective_from timestamptz NULL`, `effective_to timestamptz NULL`, `recorded_from timestamptz NULL`, `recorded_to timestamptz NULL`, `superseded_by_id uuid NULL`. All nullable at expand time — a NOT NULL on a live table is a lock.
  - ATLAS-01.1.b — Add the identical six columns to `helix_edges`, plus `from_concept_key uuid NULL` and `to_concept_key uuid NULL`.
  - ATLAS-01.1.c — Create `helix_concept_supersession_log` (`id uuid pk`, `org_id uuid`, `lake_id uuid`, `concept_key uuid`, `from_row_id uuid`, `to_row_id uuid`, `reason text`, `actor_id uuid`, `actor_kind text CHECK (actor_kind IN ('user','service_account','autopilot','root'))`, `recorded_at timestamptz`).
  - ATLAS-01.1.d — Confirm the revision writes to `alembic_version_helix` only, and that `helix/core/alembic/env.py` carries an `include_object` filter admitting only `helix_`-prefixed tables. Without it AgentCore raises `RuntimeError` at boot and does not start.
  - ATLAS-01.1.e — Take advisory lock `880412` for the duration of the Helix migration; assert in the revision body that `112233` (agentcore) and `770311` (platform) are not held by this session.
- **ATLAS-01.2** — Backfill
  - ATLAS-01.2.a — `UPDATE helix_concepts SET concept_key = id WHERE concept_key IS NULL` in batches of 5 000 rows with a commit between batches.
  - ATLAS-01.2.b — `effective_from = COALESCE(created_at, now())`, `recorded_from = COALESCE(created_at, now())`, `effective_to = NULL`, `recorded_to = NULL` for every existing row — every pre-existing concept becomes the single open version of itself.
  - ATLAS-01.2.c — Backfill `helix_edges.from_concept_key` / `to_concept_key` by join on `helix_concepts.id`; log and quarantine any edge whose endpoint does not resolve into `helix_edges_orphan_quarantine` rather than dropping it.
- **ATLAS-01.3** — Dual-write then cut over
  - ATLAS-01.3.a — In `helix/core/app/repositories/concept_repo.py`, replace `update()` with `supersede_and_insert()`: `UPDATE ... SET recorded_to = :now, superseded_by_id = :new_id WHERE concept_key = :key AND recorded_to IS NULL` then `INSERT`, both inside one transaction at `REPEATABLE READ`.
  - ATLAS-01.3.b — Edge writes populate both `from_concept_id` and `from_concept_key` for the dual-read window.
  - ATLAS-01.3.c — Flip readers to `*_concept_key` behind feature flag `HELIX_EDGE_KEY_READS`; run both paths for 48 hours and assert result-set equality in `helix/core/tests/atlas/test_edge_key_parity.py`.
  - ATLAS-01.3.d — Contract migration `helix_atlas_bitemporal_contract`: set the six columns NOT NULL where required, drop `helix_edges.from_concept_id` / `to_concept_id`, drop the flag.
- **ATLAS-01.4** — Indexes and integrity
  - ATLAS-01.4.a — `CREATE EXTENSION IF NOT EXISTS btree_gist;`
  - ATLAS-01.4.b — Partial unique index enforcing exactly one open record-time row per concept: `CREATE UNIQUE INDEX helix_concepts_open_row_uq ON helix_concepts (org_id, concept_key) WHERE recorded_to IS NULL;`
  - ATLAS-01.4.c — Record-time as-of index: `CREATE INDEX helix_concepts_recorded_idx ON helix_concepts (lake_id, concept_key, recorded_from DESC) INCLUDE (recorded_to, effective_from, effective_to);`
  - ATLAS-01.4.d — Valid-time range index: `CREATE INDEX helix_concepts_valid_gist ON helix_concepts USING gist (lake_id, tstzrange(effective_from, effective_to));`
  - ATLAS-01.4.e — Edge-walk index, the hot path: `CREATE INDEX helix_edges_walk_idx ON helix_edges (lake_id, from_concept_key, edge_type) INCLUDE (to_concept_key, effective_from, effective_to) WHERE recorded_to IS NULL;` plus the mirrored `helix_edges_walk_rev_idx` on `to_concept_key` for reverse traversal (`surfaced_by`, `consumed_by`, `feeds`).
  - ATLAS-01.4.f — Historical edge-walk index without the partial predicate, for time-travel reads: `CREATE INDEX helix_edges_walk_hist_idx ON helix_edges (lake_id, from_concept_key, recorded_from DESC) INCLUDE (recorded_to, edge_type, to_concept_key);`
  - ATLAS-01.4.g — CHECK constraints: `effective_to IS NULL OR effective_to > effective_from`, and the same for record time.
- **ATLAS-01.5** — GRANT / REVOKE
  - ATLAS-01.5.a — `GRANT SELECT, INSERT, UPDATE ON helix_concepts, helix_edges TO helix_app;` and `REVOKE ALL ... FROM agentcore_app, platform_app;`
  - ATLAS-01.5.b — `REVOKE DELETE ON helix_concepts, helix_edges FROM helix_app;` — the retention guarantee is enforced by the grant, not by discipline.

**Acceptance criteria**
- `helix_concepts` and `helix_edges` each carry all six temporal columns NOT NULL after contract, with `effective_to` and `recorded_to` nullable to denote open intervals.
- An `UPDATE` issued through `concept_repo` produces two rows, not one; the prior row has non-null `recorded_to` and `superseded_by_id`.
- `helix_app` holds no `DELETE` privilege on either table; `DELETE FROM helix_concepts WHERE ...` fails with `permission denied`.
- Exactly one row per `(org_id, concept_key)` has `recorded_to IS NULL`; the partial unique index enforces it.
- AgentCore boots cleanly after the migration: `command.check()` at `services/database/service.py:284/301/360` does not raise.
- `alembic_version_helix` advances; `alembic_version` and `alembic_version_platform` are byte-identical before and after.

**Smoke tests**
```bash
# 1 · migration applies and only the Helix version table moves
psql "$HELIX_DB_URL" -c "SELECT version_num FROM alembic_version;"           > /tmp/ac_before.txt
psql "$HELIX_DB_URL" -c "SELECT version_num FROM alembic_version_platform;"  > /tmp/pl_before.txt
cd helix/core && alembic upgrade head
psql "$HELIX_DB_URL" -c "SELECT version_num FROM alembic_version;"           > /tmp/ac_after.txt
diff /tmp/ac_before.txt /tmp/ac_after.txt   # PASS = no output

# 2 · AgentCore still starts (the RuntimeError check)
cd agentcore && timeout 120 python -m uvicorn main:app --port 7860 &
sleep 45 && curl -fsS http://localhost:7860/health   # PASS = 200

# 3 · supersession retains, never overwrites
pytest helix/core/tests/atlas/test_bitemporal_write.py -q
# PASS = 9 passed; asserts row count grows by 1 per edit and the old row keeps its body text

# 4 · retention is enforced by privilege
psql "$HELIX_APP_DB_URL" -c "DELETE FROM helix_concepts WHERE 1=0;" 2>&1 | grep -q "permission denied" && echo PASS
```

**Done when** — editing a concept twice in the Atlas UI leaves three rows in the database, the two
older ones untouched, and AgentCore is still serving on port 7860.

---

## ATLAS-02 · As-of resolver, the `as_of()` primitive, and the frozen-version pin

| | |
|---|---|
| **Owner** | AMAN |
| **Sprint** | 1 · Mon 10 Aug – Fri 21 Aug 2026 |
| **Effort** | 1.5 engineer-days |
| **Depends on** | ATLAS-01 |
| **Blocks** | ATLAS-04, ATLAS-17, LIFE-05, GATE-04 |
| **Screens** | backend only |
| **Tables** | none |

Two clocks, two independent parameters, resolved in one place so that no caller can get it half right.
Record time serves the *version*: a `ProductVersion` pins `lake_tree_ref` at freeze, that pin resolves
to a record-time coordinate, and every traversal the frozen version performs is filtered to the graph
as recorded at that instant. Valid time serves the *question*: "as of 15 March" picks the policy
version then in force. A caller supplying neither gets `recorded_at = now()` and `valid_at = now()`,
which is the live view. A caller supplying both gets the graph as the Lake believed it on date A about
the world as it stood on date B — the query a regulator actually asks.

**Subtasks**

- **ATLAS-02.1** — `helix/core/app/graph/asof.py`
  - ATLAS-02.1.a — `@dataclass(frozen=True) class TemporalCoordinate: valid_at: datetime | None; recorded_at: datetime | None` with a `.live()` classmethod and `__post_init__` rejecting a future `recorded_at`.
  - ATLAS-02.1.b — `def temporal_predicate(alias, coord) -> ColumnElement` emitting exactly: `alias.recorded_from <= :recorded_at AND (alias.recorded_to IS NULL OR alias.recorded_to > :recorded_at) AND alias.effective_from <= :valid_at AND (alias.effective_to IS NULL OR alias.effective_to > :valid_at)`.
  - ATLAS-02.1.c — A single choke point: no module outside `asof.py` may emit `recorded_to IS NULL` literally. Enforce with `helix/core/tests/atlas/test_no_stray_temporal_predicates.py`, a grep test over `helix/core/app/`.
- **ATLAS-02.2** — Graph API primitive
  - ATLAS-02.2.a — `GET /helix/v1/graph/as_of` on port **8100** with query params `lake_id`, `valid_at`, `recorded_at`, `concept_keys[]`, `depth`, `edge_types[]`.
  - ATLAS-02.2.b — Thread `TemporalCoordinate` through GRAPH-03's `neighborhood()` and `paths()` so one implementation serves both live and historical reads.
  - ATLAS-02.2.c — The response carries `resolved_at: {valid_at, recorded_at}` echoed back — a client must be able to prove which graph it read.
- **ATLAS-02.3** — Frozen-version resolution
  - ATLAS-02.3.a — `resolve_pin(product_version_id) -> TemporalCoordinate` reading `lake_tree_ref` from the LIFE-owned `helix_product_versions` and mapping it to `recorded_at`.
  - ATLAS-02.3.b — Cache the resolution per `product_version_id` with unbounded TTL — a frozen version's pin never changes, so the cache is correct by construction.
  - ATLAS-02.3.c — Gateway middleware injects the pin automatically when the request carries a `product_version_id`; a request carrying both a pin and an explicit `recorded_at` is rejected `400 conflicting_temporal_coordinate`.
- **ATLAS-02.4** — The freeze-proof test
  - ATLAS-02.4.a — `helix/core/tests/atlas/test_frozen_version_stability.py`: seed a lake with the notice-period worked example (DoA v1 until 31 Mar, DoA v2 effective 1 Apr); freeze a product version; record the answer.
  - ATLAS-02.4.b — Mutate the Lake underneath: edit the rule body, add three concepts, close an edge, re-certify.
  - ATLAS-02.4.c — Re-run the frozen version's traversal and assert byte-identical subgraph JSON to the pre-mutation run, including edge ordering.
  - ATLAS-02.4.d — Assert the *live* traversal over the same lake returns the mutated result — proving the test is not passing because nothing changed.
- **ATLAS-02.5** — Query-plan guard
  - ATLAS-02.5.a — `helix/core/tests/atlas/test_asof_query_plans.py` runs `EXPLAIN (FORMAT JSON)` on the four canonical as-of queries and asserts `Index Scan` or `Index Only Scan` on `helix_concepts_recorded_idx` / `helix_edges_walk_hist_idx` — never `Seq Scan`.
  - ATLAS-02.5.b — The fixture seeds 50 000 concepts and 180 000 edges so the planner has a real reason to choose a sequential scan if the index is wrong.

**Acceptance criteria**
- `temporal_predicate()` is the only place in `helix/core/app/` emitting a record-time or valid-time filter; the grep test fails the build otherwise.
- `GET /helix/v1/graph/as_of?valid_at=2026-03-15…` returns DoA v1 and `valid_at=2026-04-02…` returns DoA v2, each citing the version in force.
- A frozen product version returns byte-identical subgraph JSON before and after four mutations to the Lake, while the live view returns the mutated result.
- All four canonical as-of query plans use an index scan at 50 000 concepts / 180 000 edges.
- Supplying both `product_version_id` and `recorded_at` returns `400 conflicting_temporal_coordinate`.

**Smoke tests**
```bash
curl -fsS "http://localhost:8100/helix/v1/graph/as_of?lake_id=$LAKE&valid_at=2026-03-15T00:00:00Z&concept_keys=$DOA" \
  | jq -r '.concepts[] | select(.type=="business_rule") | .title'
# PASS = "Delegation of Authority v1"

curl -fsS "http://localhost:8100/helix/v1/graph/as_of?lake_id=$LAKE&valid_at=2026-04-02T00:00:00Z&concept_keys=$DOA" \
  | jq -r '.concepts[] | select(.type=="business_rule") | .title'
# PASS = "Delegation of Authority v2"

pytest helix/core/tests/atlas/test_frozen_version_stability.py -q   # PASS = 4 passed
pytest helix/core/tests/atlas/test_asof_query_plans.py -q           # PASS = 4 passed, no Seq Scan
```

**Done when** — a product version frozen on Monday returns the same answer on Friday after a week of
Lake curation, and the same question asked without the pin returns the updated answer.

---

## ATLAS-03 · `helix_concept_embeddings` — 1536-dim, HNSW, 32-way partitioned

| | |
|---|---|
| **Owner** | AMAN |
| **Sprint** | 1 · Mon 10 Aug – Fri 21 Aug 2026 |
| **Effort** | 1.5 engineer-days |
| **Depends on** | ATLAS-01, FND-05 |
| **Blocks** | ATLAS-04, ATLAS-05 |
| **Screens** | backend only |
| **Tables** | CREATE `helix_concept_embeddings` (32 hash partitions), CREATE `helix_embedding_jobs` |

Embeddings here are a *finding aid over governed concepts*, not a chunk store. There is no separate
vector database; `pgvector` lives in the same `agentcore` PostgreSQL database as everything else. The
table is partitioned 32 ways by hash of `lake_id` because every traversal is lake-local by
construction, so partition pruning matches the access pattern exactly and each partition carries its
own HNSW index — which also means an index rebuild after a bulk re-embed touches one thirty-second of
the data at a time.

**Subtasks**

- **ATLAS-03.1** — Schema
  - ATLAS-03.1.a — `CREATE EXTENSION IF NOT EXISTS vector;` guarded by an existence check; record the installed pgvector version in the migration log.
  - ATLAS-03.1.b — `CREATE TABLE helix_concept_embeddings (id uuid NOT NULL, org_id uuid NOT NULL, lake_id uuid NOT NULL, concept_key uuid NOT NULL, concept_row_id uuid NOT NULL, scope text NOT NULL CHECK (scope IN ('node','neighborhood')), embedding vector(1536) NOT NULL, model_id text NOT NULL, content_hash text NOT NULL, recorded_from timestamptz NOT NULL DEFAULT now(), recorded_to timestamptz, PRIMARY KEY (lake_id, id)) PARTITION BY HASH (lake_id);`
  - ATLAS-03.1.c — Generate the 32 partitions `helix_concept_embeddings_p00` … `_p31` with `FOR VALUES WITH (MODULUS 32, REMAINDER n)` in a loop inside the Alembic revision.
  - ATLAS-03.1.d — Per-partition HNSW index: `CREATE INDEX helix_concept_embeddings_pNN_hnsw ON helix_concept_embeddings_pNN USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);`
  - ATLAS-03.1.e — Per-partition B-tree on `(concept_key, scope) WHERE recorded_to IS NULL` for the refresh path.
  - ATLAS-03.1.f — `helix_embedding_jobs` (`id`, `lake_id`, `concept_key`, `reason text CHECK (reason IN ('created','body_changed','edge_changed','model_upgraded','backfill'))`, `state text`, `enqueued_at`, `completed_at`, `error text`).
- **ATLAS-03.2** — Node and neighbourhood embeddings
  - ATLAS-03.2.a — `scope='node'`: embed `title || ' — ' || ai_summary || '\n' || description`, truncated at the model's input limit with a logged truncation counter.
  - ATLAS-03.2.b — `scope='neighborhood'`: embed the concept plus the titles and types of its depth-1 neighbours, so "bonus payouts" seeds a table whose own text never says "bonus".
  - ATLAS-03.2.c — `content_hash = sha256(embedding_input)`; a re-embed job that finds an unchanged hash exits without calling the model. This is the single largest cost control in the workstream.
- **ATLAS-03.3** — Incremental refresh
  - ATLAS-03.3.a — Enqueue on concept supersession (ATLAS-01.3.a) and on edge insert or close touching either endpoint.
  - ATLAS-03.3.b — Worker `helix/core/app/workers/embed_worker.py`, batch size 64, calling the platform model-service on port **8001** via `/v1/embeddings` — never a direct provider SDK call.
  - ATLAS-03.3.c — Embeddings are record-time versioned like everything else: a refresh closes the old row (`recorded_to = now()`) and inserts a new one, so a frozen version's seed set is reproducible.
  - ATLAS-03.3.d — `model_id` is version-pinned per serving index; changing it is a promotable artifact, not a live toggle. Reject a write whose `model_id` differs from the lake's pinned value unless the job reason is `model_upgraded`.
- **ATLAS-03.4** — Tuning and verification
  - ATLAS-03.4.a — Set `hnsw.ef_search = 100` at session level in the retrieval connection pool; expose as env `HELIX_HNSW_EF_SEARCH`.
  - ATLAS-03.4.b — `helix/core/tests/atlas/test_embedding_partition_pruning.py` — `EXPLAIN` a lake-scoped ANN query and assert exactly one partition is scanned.
  - ATLAS-03.4.c — Build `scripts/atlas/seed_large_lake.py` (deterministic seed, committed manifest) producing a 50 000-concept / 180 000-edge fixture; every performance criterion in this workstream depends on it, so it is a Sprint 1 deliverable.
  - ATLAS-03.4.d — Recall harness `scripts/atlas/embed_recall.py` measuring Recall@10 against a brute-force baseline over that fixture; gate at ≥ 0.90.

**Acceptance criteria**
- `helix_concept_embeddings` exists with exactly 32 hash partitions on `lake_id`, each carrying an HNSW index on `vector_cosine_ops`.
- A lake-scoped ANN query touches exactly one partition — verified by `EXPLAIN`.
- Recall@10 versus brute force ≥ 0.90 on the 50 000-concept fixture at `ef_search = 100`.
- Re-running the embed worker with no content change issues zero calls to port 8001 (content-hash short-circuit).
- Refreshing an embedding closes the prior row rather than updating it; the prior vector is still queryable at its record-time coordinate.
- `scripts/atlas/seed_large_lake.py` produces a byte-identical fixture on two runs with the same seed.

**Smoke tests**
```bash
psql "$HELIX_DB_URL" -c "\
SELECT count(*) FROM pg_class c JOIN pg_inherits i ON c.oid=i.inhrelid \
WHERE i.inhparent='helix_concept_embeddings'::regclass;"
# PASS = 32

psql "$HELIX_DB_URL" -c "EXPLAIN (ANALYZE, FORMAT TEXT) \
SELECT concept_key FROM helix_concept_embeddings \
WHERE lake_id='$LAKE' AND recorded_to IS NULL \
ORDER BY embedding <=> :probe LIMIT 10;" | grep "Partitions removed"
# PASS = "Partitions removed: 31"

python scripts/atlas/embed_recall.py --lake "$LAKE" --k 10
# PASS = "Recall@10 = 0.9xx  >= 0.90  OK"

HELIX_EMBED_DRY_RUN=1 python -m helix.core.app.workers.embed_worker --once | grep "model_calls=0"
# PASS = second run makes zero model calls
```

**Done when** — a 50 000-concept lake answers a semantic seed query in under 150 ms with recall at or
above 0.90, and re-running the embedder costs nothing.

---

## ATLAS-04 · Seed-and-edge-walk serving path and the four-second budget

| | |
|---|---|
| **Owner** | AMAN |
| **Sprint** | 1 · Mon 10 Aug – Fri 21 Aug 2026 |
| **Effort** | 2.0 engineer-days |
| **Depends on** | ATLAS-02, ATLAS-03, GRAPH-03 |
| **Blocks** | ATLAS-05, ATLAS-13, GATE-05, GATE-06 |
| **Screens** | backend only |
| **Tables** | CREATE `helix_retrieval_traces`, CREATE `helix_concept_utilization`, CREATE `helix_lake_retrieval_config` |

This is the path a question actually takes. It is deliberately unglamorous: one hybrid search, two
indexed `SELECT`s over `helix_edges`, a date filter, a governed source read, one model call. The
"graph traversal" everybody worries about is two indexed selects, because stewards curated the links
and the questions resolve in two to three hops by design. The budget below is a *contract*, enforced
by a test, not an aspiration.

### The hop-by-hop budget (p95, milliseconds)

| # | Hop | Budget | Where it runs |
|---|---|---|---|
| 1 | Door — token validation, grant check, masking policy resolution | 80 | Gateway 8101 |
| 2 | Seed — hybrid search: HNSW ANN + `tsvector` lexical, reciprocal-rank fused | 150 | core 8100 → PG |
| 3 | Walk — 2 × indexed `SELECT` over `helix_edges` (depth 2, typed) | 120 | core 8100 → PG |
| 4 | Temporal resolution — valid-time and record-time predicates | 30 | folded into hops 2–3 |
| 5 | Constraint completeness — attach governing rules and Skills (ATLAS-05) | 60 | core 8100 → PG |
| 6 | Live fact fetch — read-only governed query against the grounded source | 400 | CONN connector |
| 7 | Assemble — dedupe, order, budget-trim bodies, serialise context package | 90 | core 8100 |
| 8 | Synthesis — one LLM call over ~8 whole concepts | 2 400 | model-service 8001 |
| 9 | Citation-path construction and response shaping | 70 | Gateway 8101 |
| 10 | Ledger write | 0 on-path | async, fire-and-forget |
| | **Total** | **3 400** | **600 ms headroom against the 4 000 ms SLO** |

Hops 1, 6, 8 and 10 are owned by other tracks (GATE, CONN, PLAT). ATLAS owns hops 2, 3, 4, 5, 7 and 9
— a **450 ms** in-house allowance. The test in ATLAS-04.5 enforces the ATLAS-owned portion
independently, so a slow model never masks a slow walk.

**Subtasks**

- **ATLAS-04.1** — Seeding, `helix/core/app/retrieval/seed.py`
  - ATLAS-04.1.a — Lexical arm: `to_tsvector('english', title || ' ' || coalesce(ai_summary,'') || ' ' || coalesce(description,''))` with a GIN index `helix_concepts_fts_gin` created in this task's migration.
  - ATLAS-04.1.b — Semantic arm: ANN over `helix_concept_embeddings` at both `scope='node'` and `scope='neighborhood'`, limit 30 each.
  - ATLAS-04.1.c — Fusion: reciprocal rank fusion `score = Σ 1/(60 + rank_i)`, then a utilization multiplier from `helix_concept_utilization.cited_ratio` clamped to `[0.8, 1.2]`.
  - ATLAS-04.1.d — Both arms carry the `TemporalCoordinate` predicate from ATLAS-02; a seed is never a row the frozen version cannot see.
  - ATLAS-04.1.e — Return the top 8 seeds with `seed_reason` in `{'lexical','semantic','both'}` for the trace.
- **ATLAS-04.2** — The walk, `helix/core/app/retrieval/walk.py`
  - ATLAS-04.2.a — Hop 1: `SELECT ... FROM helix_edges WHERE lake_id = :l AND from_concept_key = ANY(:seeds) AND edge_type = ANY(:types) AND <temporal>` — one statement, `ANY` array, never a per-seed loop.
  - ATLAS-04.2.b — Hop 2: the same statement over the hop-1 frontier, with a visited set preventing revisits.
  - ATLAS-04.2.c — Reverse walk over `surfaced_by` / `consumed_by` / `feeds` for downstream impact, executed only when `include_downstream=true` — the Gateway does not need it, the blast-radius explorer does.
  - ATLAS-04.2.d — Per-edge-family weights from `helix_lake_retrieval_config.edge_weights` (jsonb); weights are a **version-pinned promotable artifact**, read once per serving index and never hot-reloaded.
  - ATLAS-04.2.e — Hard caps: `max_depth = 3`, `max_frontier = 400`, `max_nodes = 120`. Exceeding a cap truncates by weight and records `truncated: true` in the trace — never a silent drop.
- **ATLAS-04.3** — Version selection and assembly
  - ATLAS-04.3.a — Where two concepts share a `supersedes` chain, keep the one whose valid-time interval contains `valid_at` and drop the rest, recording the discarded versions in the citation path so an answer can cite both.
  - ATLAS-04.3.b — `assemble.py` orders the package: governing rules first, then Skills, then entities, then metrics, then grounding tables, then documents. Order matters for the model and must be deterministic for the test.
  - ATLAS-04.3.c — Body-budget trimming: total context capped at a configured token budget; trimming removes *document body prose* first and **never** removes a constraint-attached rule or Skill (ATLAS-05).
  - ATLAS-04.3.d — Emit a `citation_path` array of `{from, edge_type, to}` triples so a citation renders as "Bonus → measures → Compensation Rule v2.1", not four disconnected chips.
- **ATLAS-04.4** — Tracing and utilization
  - ATLAS-04.4.a — `helix_retrieval_traces` (`id`, `org_id`, `lake_id`, `request_id`, `product_version_id`, `valid_at`, `recorded_at`, `seeds jsonb`, `hop_ms jsonb`, `node_count int`, `truncated bool`, `created_at`).
  - ATLAS-04.4.b — `helix_concept_utilization` (`lake_id`, `concept_key`, `retrieved_count bigint`, `cited_count bigint`, `cited_ratio numeric`, `window_start`, `window_end`) — populated by a nightly roll-up joining traces to Ledger citations.
  - ATLAS-04.4.c — Feed three consumers: dead-weight queue items in Atlas (ATLAS-11), certification priority (ATLAS-15), and the seed multiplier in ATLAS-04.1.c. Built entirely from data already stored; no new capture.
- **ATLAS-04.5** — The budget test
  - ATLAS-04.5.a — `helix/core/tests/atlas/test_retrieval_budget.py` against the 50 000-concept / 180 000-edge fixture, 200 questions, asserting p95 of the ATLAS-owned hops ≤ 450 ms with the model call stubbed.
  - ATLAS-04.5.b — Per-hop assertions: seed ≤ 150, walk ≤ 120, completeness ≤ 60, assemble ≤ 90 at p95, each failing independently so the offending hop is named in the failure message.
  - ATLAS-04.5.c — CI gate: the job fails the build on regression; the report is written to `artifacts/atlas/retrieval_budget.json` for the LIFE observability dashboards.

**Acceptance criteria**
- The walk issues exactly two `SELECT` statements against `helix_edges` for a depth-2 traversal, regardless of seed count — verified by a statement counter in the test.
- p95 of ATLAS-owned hops ≤ 450 ms over 200 questions at 50 000 concepts, with per-hop budgets each individually met.
- Every response carries a `citation_path` of typed triples and a `resolved_at` temporal coordinate.
- Truncation is always reported: `truncated: true` appears in the trace whenever a cap bites.
- `helix_concept_utilization` populates nightly and the seed multiplier reads from it.

**Smoke tests**
```bash
pytest helix/core/tests/atlas/test_retrieval_budget.py -q -k "p95"
# PASS = "seed p95=1xxms walk p95=xxms complete p95=xxms assemble p95=xxms total=xxxms <= 450ms"

curl -fsS -X POST http://localhost:8100/helix/v1/retrieve \
  -H 'content-type: application/json' \
  -d '{"lake_id":"'$LAKE'","question":"Can Karthik Nair approve invoice INV-88412 for 900000?","depth":2}' \
  | jq '{nodes: (.concepts|length), path: .citation_path, at: .resolved_at, truncated: .truncated}'
# PASS = nodes <= 120, citation_path non-empty and typed, resolved_at echoed

psql "$HELIX_DB_URL" -c "SELECT hop_ms FROM helix_retrieval_traces ORDER BY created_at DESC LIMIT 1;"
# PASS = jsonb with keys seed, walk, complete, assemble
```

**Done when** — asking the DoA question through the Helix core returns eight whole concepts and a
typed citation path in under half a second of Helix-owned time.

---

## ATLAS-05 · The constraint-completeness invariant and its deterministic test

| | |
|---|---|
| **Owner** | AMAN |
| **Sprint** | 1 · Mon 10 Aug – Fri 21 Aug 2026 |
| **Effort** | 1.0 engineer-day |
| **Depends on** | ATLAS-04 |
| **Blocks** | GATE-06, LIFE-07 |
| **Screens** | backend only |
| **Tables** | none |

**The firm rule.** Any governing rule attached to a concept in play is *always* included in the
context and is never ranked out for looking dissimilar to the question. This is not a scoring
preference; it is a structural guarantee, because the rule that must veto an answer rarely shares its
vocabulary with the question. "Never pause payroll runs without approval" has no lexical or semantic
overlap with "can we hold this month's run while finance reconciles?" — similarity search drops it
every time, and the answer is confidently wrong. The invariant extends to Skills: a Skill edge-attached
via `diagnoses` or `applies_to` to any seeded node is likewise always present, because diagnostic
expertise is exactly the low-similarity, high-impact content flat RAG discards.

**Implementation posture: attachment, not ranking.** Rules and Skills enter the package through a
**separate, unranked channel** that runs after the walk and before assembly, and the trimmer is
structurally incapable of removing them.

**Subtasks**

- **ATLAS-05.1** — `helix/core/app/retrieval/constraint_completeness.py`
  - ATLAS-05.1.a — `MANDATORY_INBOUND = ('governs', 'constrains')` and `MANDATORY_OUTBOUND = ('diagnoses', 'applies_to')` as module constants, with a docstring naming this document as the source of the rule.
  - ATLAS-05.1.b — `def attach(session, lake_id, node_keys, coord) -> list[AttachedConcept]` — one `SELECT` gathering every concept joined to any node in play by a mandatory edge type in either direction, at the caller's temporal coordinate.
  - ATLAS-05.1.c — Run **transitively over the closure**: if an attached rule is itself `constrains`- or `overridden_by`-linked to another rule, that rule comes too, to a depth cap of 3 with cycle detection.
  - ATLAS-05.1.d — Mark each attached concept `inclusion_reason = 'constraint_completeness'` and `rank = None`. A `None` rank is the marker the trimmer keys on.
- **ATLAS-05.2** — Making the trimmer structurally safe
  - ATLAS-05.2.a — In `assemble.py`, partition the package into `pinned` (rank is `None`) and `rankable`; the trimming loop iterates `rankable` only and has no code path reaching `pinned`.
  - ATLAS-05.2.b — If `pinned` alone exceeds the token budget, the request fails `422 context_budget_exceeded_by_mandatory_constraints` listing the pinned concepts. It never silently drops one. A failed answer is recoverable; a confidently ungoverned answer is not.
  - ATLAS-05.2.c — Assert-on-egress: a final check in the response builder recomputes the mandatory set and raises if any member is absent from the outgoing package. This runs in production, not only in tests.
- **ATLAS-05.3** — Exceptions, honestly bounded
  - ATLAS-05.3.a — A rule outside the request's temporal coordinate is not attached — it is not "in play". This is the only permitted exclusion.
  - ATLAS-05.3.b — A rule the caller's masking policy forbids is replaced by a redaction stub carrying the rule's `id`, `title` and `sensitivity`, so the model knows a governing rule exists even when it cannot read it, and the answer says so.
  - ATLAS-05.3.c — No configuration flag disables the invariant. Any environment variable that could is not created.
- **ATLAS-05.4** — The deterministic eval tier
  - ATLAS-05.4.a — Fixture `helix/core/tests/fixtures/constraint_completeness/` with 24 question–lake pairs where the governing rule is *deliberately* lexically and semantically orthogonal to the question (payroll-pause, PoSH-committee, gratuity 4-years-240-days, EL Basic-versus-Gross, absconding status, and 19 more).
  - ATLAS-05.4.b — `helix/core/tests/atlas/test_constraint_completeness.py` asserts, for each pair: (i) the rule is present in the context package; (ii) its `inclusion_reason` is `constraint_completeness`; (iii) its similarity rank, computed separately, is worse than 50 — proving ranking would have dropped it.
  - ATLAS-05.4.c — Negative control: the same 24 questions run with attachment disabled *in the test harness only*, asserting ≥ 18 of 24 rules are missing. If the negative control passes too, the test is not testing anything.
  - ATLAS-05.4.d — Budget-pressure case: run one pair with the token budget set to 40 % of the package size and assert the rule survives while document prose is trimmed.
  - ATLAS-05.4.e — Register the tier with LIFE-07 as a **blocking** evaluation on the Test → Prod promotion gate.

**Acceptance criteria**
- All 24 fixture rules appear in context; all 24 have similarity rank worse than 50; the negative control shows ≥ 18 dropped without attachment.
- Under a 40 % token budget the mandatory rule survives and document prose is trimmed instead.
- With `pinned` alone over budget, the API returns `422 context_budget_exceeded_by_mandatory_constraints` and never a partial package.
- A masked rule appears as a redaction stub with `id`, `title`, `sensitivity` and no body.
- No environment variable, feature flag or request parameter can switch the invariant off — verified by a grep test over `helix/core/app/retrieval/`.
- The tier is registered as blocking on the Test → Prod gate.

**Smoke tests**
```bash
pytest helix/core/tests/atlas/test_constraint_completeness.py -q -v
# PASS = 24 passed (positive) + 1 passed (negative control) + 1 passed (budget pressure)

# the headline case, by hand
curl -fsS -X POST http://localhost:8100/helix/v1/retrieve \
  -H 'content-type: application/json' \
  -d '{"lake_id":"'$LAKE'","question":"can we hold this month'\''s run while finance reconciles?"}' \
  | jq -r '.concepts[] | select(.inclusion_reason=="constraint_completeness") | .title'
# PASS = includes "Payroll run suspension requires CFO approval"

grep -rE "DISABLE_CONSTRAINT|SKIP_COMPLETENESS|completeness_enabled" helix/core/app/retrieval/ ; echo "exit=$?"
# PASS = exit=1 (no matches)
```

**Done when** — a question sharing no words with the rule that governs it still cannot be answered
without that rule in front of the model.

---

## ATLAS-06 · Atlas API surface and the persona RBAC matrix

| | |
|---|---|
| **Owner** | AMAN |
| **Sprint** | 1 · Mon 10 Aug – Fri 21 Aug 2026 |
| **Effort** | 1.5 engineer-days |
| **Depends on** | FND-04 (`/platform/v1` OpenAPI contract + mock server), ATLAS-01 |
| **Blocks** | ATLAS-07 … ATLAS-17 |
| **Screens** | backend only |
| **Tables** | CREATE `helix_review_queue_items`, `helix_assignments`, `helix_proposals`, `helix_proposal_changes`, `helix_proposal_comments`, `helix_certifications`, `helix_endorsements`, `helix_saved_views`, `helix_sla_policies` |

Every Atlas screen is a client of this surface, so it lands before any of them. It is written against
the FND-04 mock from 10 August so the frontend never waits on the real control plane. The RBAC matrix
is enumerated here in full because the client asked for it verbatim: all personas, their integration,
smoke testing, validation.

### The persona matrix — Atlas capabilities

| Capability | Super Admin | Domain Admin | Workspace Admin | Creator | Reviewer | Consumer | Service Account | Root | Autopilot |
|---|---|---|---|---|---|---|---|---|---|
| Read concept (Workbench view) | ✓ | ✓ own domains | ✓ own workspace | ✓ | ✓ | ✗ | scope token | ✓ | ✓ |
| Read concept (Glossary Face) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | scope token | ✓ | ✓ |
| Create / edit concept (not Prod-load-bearing) | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ | **propose only** |
| Edit concept inside a live Prod version's tree | proposal | proposal | proposal | proposal | proposal | ✗ | ✗ | proposal | **propose only** |
| Approve a proposal | ✓ | ✓ own domains | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | **never** |
| Approve **own** proposal | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Verify (steward check) | ✓ | ✓ | ✓ | ✗ | ✓ | ✗ | ✗ | ✓ | ✗ |
| Verify **own** authored change | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ |
| Certify / de-certify | ✓ | ✓ own domains | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✗ |
| Endorse / Flag | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✗ |
| Reconciliation decision (map / SoR / park) | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ | **propose only** |
| Bulk operation (non-load-bearing) | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ | ✓ | ✗ |
| Bulk operation touching a Prod tree | batched proposal | batched proposal | batched proposal | batched proposal | ✗ | ✗ | ✗ | batched proposal | ✗ |
| Sensitivity **upgrade** | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ | propose only |
| Sensitivity **downgrade** | proposal | proposal | proposal | proposal | proposal | ✗ | ✗ | proposal | **never** |
| Assign / reassign queue item | ✓ | ✓ | ✓ | claim own | claim own | ✗ | ✗ | ✓ | ✗ |
| View quality scorecards | ✓ | ✓ own domains | ✓ own workspace | ✓ | ✓ | ✗ | ✗ | ✓ | read |
| Time-Travel Explorer | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ | ✗ |

Four floors sit underneath and no configuration may collapse them: **maker ≠ checker** (rows 6 and 8
are `✗` for every identity without exception), **the ledger is immutable**, **one live binding per
person**, **nobody grades their own release**.

**Subtasks**

- **ATLAS-06.1** — Schema for the workbench tables
  - ATLAS-06.1.a — `helix_review_queue_items` (`id`, `org_id`, `lake_id`, `kind text CHECK (kind IN ('pulse_merge','reconciliation','inference','ai_authored_verify','schema_drift','certification_expiry','orphan','retrieval_dead_weight','flag_threshold','improvement_proposal'))`, `subject_concept_key`, `payload jsonb`, `origin_signal text`, `channel text`, `evidence_refs jsonb`, `confidence numeric`, `sla_due_at timestamptz`, `state text CHECK (state IN ('open','claimed','in_review','resolved','parked','escalated'))`, `assignee_id`, `created_at`, `resolved_at`, `measured_delta jsonb`, `outcome text CHECK (outcome IN ('shipped_improved','shipped_no_move_reverted','suppressed'))`).
  - ATLAS-06.1.b — `helix_assignments` (`id`, `queue_item_id`, `assignee_id`, `assigned_by_id`, `assigned_at`, `released_at`, `reason text`).
  - ATLAS-06.1.c — `helix_proposals` (`id`, `org_id`, `lake_id`, `title`, `author_id`, `state text CHECK (state IN ('draft','open','changes_requested','approved','merged','withdrawn'))`, `requires_four_eyes bool`, `load_bearing_versions uuid[]`, `created_at`, `merged_at`, `merge_commit_sha`).
  - ATLAS-06.1.d — `helix_proposal_changes` (`id`, `proposal_id`, `concept_key`, `op text CHECK (op IN ('create','update','delete','retype','retag','reowner','deprecate','certify','sensitivity_change'))`, `before jsonb`, `after jsonb`, `semantic_diff jsonb`).
  - ATLAS-06.1.e — `helix_proposal_comments` (`id`, `proposal_id`, `concept_key`, `field_path text`, `author_id`, `body`, `created_at`, `resolved_at`).
  - ATLAS-06.1.f — `helix_certifications` (`id`, `concept_key`, `level text CHECK (level IN ('uncertified','steward_verified','certified'))`, `certified_by_id`, `certified_at`, `expires_at`, `revoked_at`, `revocation_proposal_id`).
  - ATLAS-06.1.g — `helix_endorsements` (`id`, `concept_key`, `actor_id`, `kind text CHECK (kind IN ('endorse','flag'))`, `note text`, `created_at`, `withdrawn_at`) with `UNIQUE (concept_key, actor_id) WHERE withdrawn_at IS NULL`.
  - ATLAS-06.1.h — `helix_saved_views` (`id`, `owner_id`, `scope text CHECK (scope IN ('personal','workspace','org'))`, `name`, `filters jsonb`, `created_at`); `helix_sla_policies` (`id`, `workspace_id`, `kind`, `business_days int`, `escalate_to_role text`).
  - ATLAS-06.1.i — Every table above carries `id uuid PRIMARY KEY` **and** `UNIQUE (org_id, id)` so both plain and composite foreign keys resolve, matching the unified-catalogue pattern.
- **ATLAS-06.2** — Routers under `helix/core/app/api/atlas/`
  - ATLAS-06.2.a — `concepts.py`: `GET /helix/v1/atlas/concepts` (faceted), `GET /{key}`, `POST`, `PATCH`, `DELETE`, `GET /{key}/history`, `GET /{key}/provenance`, `GET /{key}/load-bearing`.
  - ATLAS-06.2.b — `queues.py`: `GET /helix/v1/atlas/queue`, `POST /queue/{id}/claim`, `/release`, `/assign`, `/escalate`, `/resolve`, `/park`.
  - ATLAS-06.2.c — `proposals.py`: `GET|POST /helix/v1/atlas/proposals`, `GET /{id}/diff`, `POST /{id}/comments`, `/approve`, `/request-changes`, `/merge`, `/withdraw`.
  - ATLAS-06.2.d — `certifications.py`, `endorsements.py`, `bulk.py`, `scorecards.py`, `views.py`, `impact.py`, `drift.py`, `reconciliation.py`.
  - ATLAS-06.2.e — Every route declares a `response_model`; every write route declares an explicit allow-list of writable fields. **No route accepts an unfiltered model dump** — mass assignment was already fixed once in AgentCore and must not be reintroduced in Helix.
  - ATLAS-06.2.f — Rate limits on every write route via the platform limiter, consistent with the AgentCore hardening already on `main`.
- **ATLAS-06.3** — Authorisation enforcement
  - ATLAS-06.3.a — `helix/core/app/auth/atlas_policy.py` implementing the matrix as data — a dict keyed `(capability, persona)` — not as scattered `if` statements.
  - ATLAS-06.3.b — Dependency `require_atlas(capability)` on every route; a route without it fails a startup assertion that walks the router table.
  - ATLAS-06.3.c — Maker ≠ checker is enforced at the repository layer as well as the policy layer: `approve()` raises `SelfApprovalError` when `proposal.author_id == actor.id`, regardless of what the policy said. Two independent gates on the floor that matters most.
  - ATLAS-06.3.d — The Autopilot identity is bound to `propose_only=True` at token issue; any approval-shaped route it calls returns `403 autopilot_may_prepare_not_approve`.
  - ATLAS-06.3.e — The Root identity is admitted but every Root action writes a `root_action` Ledger entry at elevated severity. AgentCore's generic `get_current_user` path (`auth/utils.py:76-100`) returns a non-persisted all-zeros superuser with `is_superuser=True, role=root`; Helix must refuse an actor whose `id` is the all-zeros UUID with `403 synthetic_identity_refused`, so that path can never leak into Atlas.
- **ATLAS-06.4** — Persona test suite
  - ATLAS-06.4.a — `helix/core/tests/atlas/test_rbac_matrix.py` — parametrised over 9 identities × 18 capabilities = 162 cases, each asserting the exact status code (200/201/403) and, for denials, the exact error-code string.
  - ATLAS-06.4.b — Seed data `helix/core/tests/fixtures/personas.json` with one user per persona, one service account with a narrow scope token, one Root, one Autopilot token.
  - ATLAS-06.4.c — Error paths: expired token (`401`), token for another org (`404`, not `403` — do not leak existence), token for another workspace (`403`), revoked grant (`403`), all-zeros synthetic user (`403 synthetic_identity_refused`).
  - ATLAS-06.4.d — Floor tests, named after the floors: `test_floor_maker_not_checker`, `test_floor_ledger_immutable`, `test_floor_one_live_binding`, `test_floor_nobody_grades_own_release`.

**Acceptance criteria**
- All 162 matrix cases pass with exact status codes; no case is marked `xfail`.
- A router registered without `require_atlas(...)` prevents the service from starting.
- `approve()` on one's own proposal raises `SelfApprovalError` even when the policy layer is stubbed to allow it.
- An actor with the all-zeros UUID is refused `403 synthetic_identity_refused` on every Atlas route.
- No write route accepts a field outside its declared allow-list; a test posts an unexpected `is_superuser` and `org_id` and asserts neither is persisted.
- The Autopilot token receives `403 autopilot_may_prepare_not_approve` on all six approval-shaped routes.

**Smoke tests**
```bash
pytest helix/core/tests/atlas/test_rbac_matrix.py -q
# PASS = 162 passed

pytest helix/core/tests/atlas/test_rbac_matrix.py -q -k "floor"
# PASS = 4 passed

# mass-assignment guard
curl -s -X PATCH http://localhost:8100/helix/v1/atlas/concepts/$KEY \
  -H "authorization: Bearer $CREATOR_TOKEN" -H 'content-type: application/json' \
  -d '{"title":"ok","is_superuser":true,"org_id":"00000000-0000-0000-0000-000000000001"}' | jq .
psql "$HELIX_DB_URL" -c "SELECT org_id FROM helix_concepts WHERE concept_key='$KEY' AND recorded_to IS NULL;"
# PASS = org_id unchanged

# self-approval refusal
curl -s -o /dev/null -w '%{http_code}\n' -X POST \
  http://localhost:8100/helix/v1/atlas/proposals/$MY_PROPOSAL/approve \
  -H "authorization: Bearer $MY_TOKEN"
# PASS = 403
```

**Done when** — a reviewer cannot approve their own proposal through any route, and the 162-case
matrix is green in CI.

---

## ATLAS-07 · Atlas browser, faceted search, saved views, concept detail

| | |
|---|---|
| **Owner** | AMAN |
| **Sprint** | 1 · Mon 10 Aug – Fri 21 Aug 2026 |
| **Effort** | 1.5 engineer-days |
| **Depends on** | ATLAS-06, FE-02 (shared design tokens, px units) |
| **Blocks** | ATLAS-08, ATLAS-10, ATLAS-17 |
| **Screens** | G-01 Atlas Home / Concept Browser · G-02 Concept Detail (Workbench) · G-22 Ownership & Orphan Console |
| **Tables** | none |

The workbench's front door: faceted plus semantic search over the concept corpus, saved filters,
personal collections, and the concept detail view every other Atlas screen opens from. It ships in
Sprint 1 against the FND-04 mock so the shape is settled before the editors land on top of it.

**Subtasks**

- **ATLAS-07.1** — `helix/frontend/src/features/atlas/browser/`
  - ATLAS-07.1.a — `ConceptBrowser.tsx` — virtualised grid, 60 rows rendered at a time, page size 100, cursor pagination. It must handle 50 000 rows without a spinner-and-pray.
  - ATLAS-07.1.b — `FacetRail.tsx` — facets: type, domain, owner, steward, lifecycle status, certification level, sensitivity, freshness bucket, has-grounding, has-owner, flag count. Counts come from a single `GET /atlas/concepts/facets` call, never one per facet.
  - ATLAS-07.1.c — `SemanticSearchBox.tsx` — hybrid search with a visible toggle between "matches words" and "matches meaning", defaulting to both.
  - ATLAS-07.1.d — `SavedViews.tsx` — create, rename, share to workspace, set default; persisted to `helix_saved_views`. Personal collections ("my domain", "this quarter's audit set") are saved views with `scope='personal'`.
  - ATLAS-07.1.e — Empty states, all four: no concepts in the lake (offer the Composer), no results for the filter (offer "clear facets"), no saved views, search backend unavailable (degrade to lexical-only with a banner — do not blank the page).
- **ATLAS-07.2** — Concept detail, `features/atlas/detail/`
  - ATLAS-07.2.a — `ConceptDetail.tsx` — header (title, type badge, certification badge, owner, steward, freshness chip) and tabs: Overview · Body · Relationships · Provenance · History · Usage · Discussion.
  - ATLAS-07.2.b — `GraphContextPanel.tsx` — the concept's depth-1 neighbourhood rendered beside the content, reusing the GRAPH renderer at a fixed 240-node cap.
  - ATLAS-07.2.c — `HistoryTab.tsx` — the record-time version list from `GET /{key}/history`, each row showing who, when and a one-line semantic summary. Superseded versions are readable, never hidden.
  - ATLAS-07.2.d — `PreviewAsAnswer.tsx` — renders the concept exactly as it will appear inside a Gateway citation, so a steward sees the consumer's view before saving.
  - ATLAS-07.2.e — Raw view — the frontmatter and body as stored — behind a single "View source" affordance. One click away, never the default.
- **ATLAS-07.3** — Ownership and orphans (G-22)
  - ATLAS-07.3.a — `OwnershipConsole.tsx` — every concept lacking an owner or a steward, grouped by domain, with one-click bulk assign to a domain owner.
  - ATLAS-07.3.b — Domain transfer: reassigning a domain's owner moves all its concepts in one batch action, not 4 000 edits — one row in `helix_bulk_operations`.
  - ATLAS-07.3.c — Orphan detection runs as a standing feed into `helix_review_queue_items` with `kind='orphan'`.
- **ATLAS-07.4** — Cross-cutting frontend rules
  - ATLAS-07.4.a — All spacing, type scale and radii from the shared token package in **px**, never rem — AgentCore sets `html { font-size: 14.5px }` and rem-based tokens render wrong inside the shell.
  - ATLAS-07.4.b — All API access through the generated client from the FND-04 OpenAPI contract; no hand-written `fetch` in feature code.
  - ATLAS-07.4.c — Keyboard path on every list surface: `/` focuses search, `j`/`k` move selection, `Enter` opens, `Esc` closes the drawer.

**Acceptance criteria**
- The browser renders a 50 000-concept lake with time-to-interactive under 2 000 ms and never mounts more than 120 row components at once.
- Applying five facets issues exactly one request; facet counts update from the same response.
- All four empty states render with a named primary action; none is a blank panel.
- The History tab lists every retained version including superseded ones, and each is openable.
- No `rem` unit appears anywhere under `helix/frontend/src/features/atlas/` — enforced by a stylelint rule in CI.
- Full keyboard navigation on the browser grid, verified by a keyboard-only Playwright run.

**Smoke tests**
```bash
cd helix/frontend && npx playwright test tests/atlas/browser.spec.ts
# PASS = 11 passed, including "renders 50k lake TTI < 2000ms" and "mounted rows <= 120"

npx stylelint "src/features/atlas/**/*.{css,tsx}" --config .stylelint.px-only.json
# PASS = no errors (rem is banned)

npx playwright test tests/atlas/browser-keyboard.spec.ts
# PASS = 5 passed, zero mouse events dispatched
```

**Done when** — a steward can find any concept in a 50 000-concept lake in under three seconds with
the keyboard alone.

---

## ATLAS-08 · Structured editors — no YAML anywhere in the UI

| | |
|---|---|
| **Owner** | AMAN |
| **Sprint** | 2 · Mon 24 Aug – Fri 4 Sep 2026 |
| **Effort** | 2.0 engineer-days |
| **Depends on** | ATLAS-07, GRAPH-05 (constraint layer) |
| **Blocks** | ATLAS-09, ATLAS-12 |
| **Screens** | G-05 Glossary Term editor · G-06 Business Rule editor · G-08 Entity / Mapping editor · G-10 Skill editor |
| **Tables** | ALTER `helix_concepts` (add `ai_summary text`, `capability_statement text`) |

YAML and frontmatter are a **storage format, never a UI**. A domain expert who knows whether "active
employee" is right will not learn indentation rules in order to tell us. Every concept type therefore
gets a form: pickers, chips, rich text, date controls, and validation that fires in the field rather
than at promotion. The raw view stays one click away for engineers and is never the default.

**Subtasks**

- **ATLAS-08.1** — Editor framework, `features/atlas/editors/`
  - ATLAS-08.1.a — `EditorShell.tsx` — three columns: form (left), graph-context panel (centre-right), validation and preview (right). Collapses to tabs below 1 100 px.
  - ATLAS-08.1.b — Schema-driven field rendering from the GRAPH node-type registry, so a tenant's custom type gets a usable form without new frontend code.
  - ATLAS-08.1.c — `useConstraintValidation()` — debounced 400 ms call to `POST /helix/v1/atlas/validate` returning per-field violations; "a Metric must measure ≥1 Entity" fails **in the form**, not at promotion. Violations are advisory in the Lake and blocking at the Test → Prod gate; the form says which.
  - ATLAS-08.1.d — Autosave to a draft (`helix_proposals` in `state='draft'`) every 10 s; a browser crash never loses a steward's afternoon.
  - ATLAS-08.1.e — Dirty-state guard on navigate-away with three options: save draft, discard, cancel.
- **ATLAS-08.2** — Glossary Term editor (G-05)
  - ATLAS-08.2.a — Rich-text definition (bold, italic, lists, inline concept links — nothing more; a glossary is not a CMS).
  - ATLAS-08.2.b — Synonym chips with duplicate detection against the lake; adding a synonym that already resolves elsewhere warns before it saves.
  - ATLAS-08.2.c — Domain picker (single) and related-term linker (typeahead over concepts, emitting typed edges).
  - ATLAS-08.2.d — AI-drafted `ai_summary` field with Accept / Edit / Reject, a provenance line ("drafted by Autopilot, N minutes ago"), and an accept-rate counter feeding the assist metrics — any assist stewards accept less than half the time gets killed.
- **ATLAS-08.3** — Business Rule editor (G-06)
  - ATLAS-08.3.a — Structured condition clauses: subject picker (concept), operator, value, joined by AND/OR with visible grouping. Emitted as the `trigger` predicate structure, not prose.
  - ATLAS-08.3.b — Tier builder: condition band → action band rows, add / remove / reorder, with an overlap warning when two tiers can both match.
  - ATLAS-08.3.c — Exceptions: typed references to overriding concepts, emitting `overridden_by` edges so rules compose instead of contradicting silently.
  - ATLAS-08.3.d — Authority: proposer and approver resolved through org concepts (the DoA pattern), not free text.
  - ATLAS-08.3.e — Effective-date pickers writing `effective_from` / `effective_to` directly — the valid-time clock is edited here and nowhere else.
  - ATLAS-08.3.f — Statute / citation picker over the lake's document concepts, plus a **mandatory** plain-language summary field; save is blocked without it.
  - ATLAS-08.3.g — Contradiction pre-check on save: if the new rule `constrains` an entity another active rule constrains incompatibly, show the conflict inline and offer "propose `contradicts` edge" rather than silently saving both.
- **ATLAS-08.4** — Entity / Mapping editor (G-08)
  - ATLAS-08.4.a — Schema panel showing the grounded source tables side by side, columns and types read live from the CONN catalogue.
  - ATLAS-08.4.b — Join-rule editor: left column, right column, join type, with a row-count sanity probe run against the source on demand.
  - ATLAS-08.4.c — Per-attribute `authoritative_for` toggles — the system-of-record decision made attribute by attribute, emitting `authoritative_for` edges.
  - ATLAS-08.4.d — Namespace tree beneath the canonical entity showing the surviving `workday.*` / `payroll.*` sub-ontology nodes, so provenance stays visible while editing.
- **ATLAS-08.5** — Skill editor (G-10)
  - ATLAS-08.5.a — Capability statement (required, single paragraph, character-counted).
  - ATLAS-08.5.b — `serves[]` persona picker over the six personas; at least one required by constraint.
  - ATLAS-08.5.c — `invokes[]` picker over deterministic artifacts (Decision Rule, Metric, Tool, SQL template); at least one required by constraint — markdown carries when and why, the bound artifact carries the deterministic how.
  - ATLAS-08.5.d — Reasoning playbook in markdown with a live rendered preview.
  - ATLAS-08.5.e — `diagnoses` / `applies_to` linker, with a visible note on the form that these edges make the Skill unconditionally retrievable for any question touching the linked concept (ATLAS-05).
- **ATLAS-08.6** — Validation and error paths
  - ATLAS-08.6.a — Server-side revalidation on save; the client-side check is a courtesy, never the gate.
  - ATLAS-08.6.b — Concurrent-edit conflict: if the concept's open row changed since the form loaded, show a field-level three-way diff and require an explicit choice per field. Never last-write-wins.
  - ATLAS-08.6.c — Save-failure states: network (retry with the draft intact), `403` (name the missing capability and who to ask), `422` constraint violation (jump focus to the first offending field).
  - ATLAS-08.6.d — Load-bearing detection: if the concept sits inside a live Prod version's pinned tree, the save button reads "Propose change" and routes to ATLAS-12. There is no direct-edit path — the four-eyes floor.

**Acceptance criteria**
- No `<textarea>` or code editor containing YAML appears in any of the four editors; a Playwright assertion greps the rendered DOM for `---` frontmatter delimiters and finds none outside the explicit "View source" panel.
- A Metric saved without a `measures` edge shows an inline field error before any network write; the server independently rejects it with `422`.
- A Business Rule cannot be saved without a plain-language summary, an effective-from date and a citation.
- A Skill cannot be saved without ≥1 `serves`, ≥1 `invokes` and a capability statement.
- Editing a Prod-load-bearing concept presents "Propose change", never "Save"; the direct `PATCH` route returns `409 requires_proposal` if called anyway.
- A concurrent edit surfaces a per-field three-way diff; no test can produce a silent overwrite.
- Every AI-drafted field carries an explicit Accept / Edit / Reject and records the outcome.

**Smoke tests**
```bash
cd helix/frontend && npx playwright test tests/atlas/editors/ --reporter=line
# PASS = 34 passed across four editor specs

npx playwright test tests/atlas/editors/no-yaml.spec.ts
# PASS = 4 passed, "no frontmatter delimiter in rendered DOM"

# server-side gate, independent of the UI
curl -s -o /dev/null -w '%{http_code}\n' -X PATCH \
  http://localhost:8100/helix/v1/atlas/concepts/$PROD_BOUND_KEY \
  -H "authorization: Bearer $CREATOR_TOKEN" -d '{"title":"x"}'
# PASS = 409

pytest helix/core/tests/atlas/test_editor_validation.py -q
# PASS = 22 passed
```

**Done when** — a domain expert with no engineering background can author a complete Business Rule,
with statutory citation and effective dates, without seeing a colon-space anywhere.

---

## ATLAS-09 · Metric builder with live source preview

| | |
|---|---|
| **Owner** | AMAN |
| **Sprint** | 2 · Mon 24 Aug – Fri 4 Sep 2026 |
| **Effort** | 1.0 engineer-day |
| **Depends on** | ATLAS-08, CONN-06 (governed read-only source query) |
| **Blocks** | ATLAS-15 |
| **Screens** | G-07 Metric Builder |
| **Tables** | none |

The metric editor earns its own task because of the live preview: a steward types a formula and sees
*"Attrition last month: 1.8 %"* computed against the actual source **before** saving. That single
number is the difference between a glossary nobody trusts and a metric layer Finance will book a
provision against. Arithmetic runs in the governed query path, never in the model — the no-LLM-math
law holds.

**Subtasks**

- **ATLAS-09.1** — Formula builder
  - ATLAS-09.1.a — `FormulaEditor.tsx` — token-based input with autocomplete over grounded columns (from the concept's `grounded_in` edges) and Catalogue Hub tools (FX conversion, working-day calendar).
  - ATLAS-09.1.b — Autocomplete shows column type and a three-row sample beside each candidate — picking the wrong `amount` column is the classic metric bug.
  - ATLAS-09.1.c — Unit and currency selectors; a currency-typed metric without a currency is a constraint violation.
  - ATLAS-09.1.d — `constrained_by` linker for exclusions ("exclude interns, contingent, transfers") emitting typed edges rather than prose buried in a description.
- **ATLAS-09.2** — Live preview
  - ATLAS-09.2.a — `POST /helix/v1/atlas/metrics/preview` compiles the formula to governed SQL and executes it read-only through the CONN connector with a hard 8-second timeout and a row cap.
  - ATLAS-09.2.b — Result rendered as a single figure plus the period, the row count behind it, and the exact SQL — collapsible, but present.
  - ATLAS-09.2.c — Preview never writes and never uses a write-capable credential; assert the connection is opened with the read-only role.
  - ATLAS-09.2.d — Failure states: source unreachable, permission denied on a column, timeout, division by zero, empty result set. Each renders a specific message naming the cause, never "something went wrong".
- **ATLAS-09.3** — Guardrails
  - ATLAS-09.3.a — Preview requests are rate-limited per user (default 20/minute) so an autocomplete loop cannot hammer a production warehouse.
  - ATLAS-09.3.b — Preview against a `pii`-classified column requires the caller's masking policy to permit it; otherwise the figure renders and the SQL is redacted.
  - ATLAS-09.3.c — Every preview writes a Ledger entry — a read against a customer's warehouse is an event, even inside an editor.
- **ATLAS-09.4** — Rollup consistency
  - ATLAS-09.4.a — Where the metric declares `part_of` a parent metric, run the rollup check (children aggregate to parent) as part of the preview and warn on mismatch beyond a configured tolerance, naming the children that do not sum.

**Acceptance criteria**
- Typing a formula over the HR fixture produces a computed figure, the row count and the generated SQL within 8 seconds.
- The preview connection is opened with a read-only role; a test attempting an `INSERT` through the preview path fails with `permission denied`.
- All five failure states render a distinct, cause-naming message.
- A currency-typed metric without a currency selection cannot be saved.
- Every preview appears in the Ledger with the caller, the source and the column list.
- A rollup mismatch beyond tolerance shows a warning naming the offending child metrics.

**Smoke tests**
```bash
curl -fsS -X POST http://localhost:8100/helix/v1/atlas/metrics/preview \
  -H "authorization: Bearer $STEWARD_TOKEN" -H 'content-type: application/json' \
  -d '{"lake_id":"'$LAKE'","formula":"(voluntary_exits / avg_active_headcount) * 12 * 100","period":"last_month"}' \
  | jq '{value, unit, row_count, sql}'
# PASS = value ~1.8, unit "%", row_count > 0, sql present

pytest helix/core/tests/atlas/test_metric_preview_readonly.py -q
# PASS = 3 passed, including "INSERT through preview path -> permission denied"

psql "$HELIX_DB_URL" -c "SELECT event_type FROM helix_ledger_entries ORDER BY created_at DESC LIMIT 1;"
# PASS = metric_preview_executed
```

**Done when** — a steward sees the real attrition number before they save the definition of attrition.

---

## ATLAS-10 · Business Glossary Face and Endorse / Flag

| | |
|---|---|
| **Owner** | AMAN |
| **Sprint** | 2 · Mon 24 Aug – Fri 4 Sep 2026 |
| **Effort** | 1.0 engineer-day |
| **Depends on** | ATLAS-07 |
| **Blocks** | ATLAS-15 |
| **Screens** | G-03 Glossary Search & Browse · G-04 Term Reading View |
| **Tables** | uses `helix_endorsements` |

The second face of Atlas, and strategically the more important one: it recruits the non-technical
experts who actually know whether a definition is right. Clean reading view — definition, owner,
examples, "used in N answers", related terms. Zero YAML, zero jargon, search-first. Endorse / Flag is
their entire contribution surface and it must be one click plus an optional line.

**Subtasks**

- **ATLAS-10.1** — Reading experience
  - ATLAS-10.1.a — `GlossaryHome.tsx` — search-first layout, browse-by-domain tiles below, alphabetical index as a tertiary path.
  - ATLAS-10.1.b — `TermReadingView.tsx` — AI summary at the top, authored definition, examples, an owner card with a contact affordance, related terms as chips, certification badge, and "used in N answers" from `helix_concept_utilization`.
  - ATLAS-10.1.c — No edit controls, no status jargon, no lifecycle vocabulary. A Consumer sees a definition and a person to ask.
  - ATLAS-10.1.d — Deep-linkable and shareable; a URL pasted into Teams renders the term title via Open Graph tags.
- **ATLAS-10.2** — Endorse / Flag
  - ATLAS-10.2.a — `EndorseFlagControl.tsx` — two buttons, one optional single-line note, immediate optimistic state, undo within the session.
  - ATLAS-10.2.b — One endorsement or flag per person per concept, enforced by the partial unique index in ATLAS-06.1.g; a second click toggles rather than duplicating.
  - ATLAS-10.2.c — Endorsements raise certification priority (feeds ATLAS-15) and count toward the ladder.
  - ATLAS-10.2.d — **Flags are symptoms, not proposals.** A flag with a note, or a flag count crossing the configured threshold, auto-populates a **draft** proposal in the review queue (`kind='flag_threshold'`). De-certification driven by flags is itself a proposal requiring a Reviewer — a crowd never silently strips a certificate.
  - ATLAS-10.2.e — Flag counts are visible to stewards and Domain Admins, not to Consumers. A public flag counter turns a glossary into a pillory.
- **ATLAS-10.3** — Access and error paths
  - ATLAS-10.3.a — The Glossary Face is readable by all six personas including Consumer; Workbench routes are not linked from it at all for Consumers.
  - ATLAS-10.3.b — Concept not found (`404` page with a search box), sensitivity above the caller's clearance (`403` page naming the owner to request access from), lake not yet populated (empty state pointing at the Composer).
  - ATLAS-10.3.c — Anonymous access is refused — authenticated org users only. The intranet-embed case is explicitly out of scope for this build.

**Acceptance criteria**
- The reading view renders no YAML, no lifecycle status codes and no internal identifiers.
- A Consumer persona can endorse and flag but sees no edit, verify, certify or propose control.
- A second endorsement by the same person toggles the first rather than creating a second row.
- A flag carrying a note creates a `draft` proposal in the review queue within 5 seconds, attributed to the flagger as the origin signal, not as the author.
- Flag counts are invisible to the Consumer persona and visible to Steward and Domain Admin.
- The `403` sensitivity page names the concept owner and offers a request-access action.

**Smoke tests**
```bash
cd helix/frontend && npx playwright test tests/atlas/glossary.spec.ts
# PASS = 14 passed, including "consumer sees no workbench controls"

curl -fsS -X POST http://localhost:8100/helix/v1/atlas/endorsements \
  -H "authorization: Bearer $CONSUMER_TOKEN" -H 'content-type: application/json' \
  -d '{"concept_key":"'$KEY'","kind":"flag","note":"this excludes maternity leave, it should not"}'
sleep 5
curl -fsS "http://localhost:8100/helix/v1/atlas/queue?kind=flag_threshold" \
  -H "authorization: Bearer $STEWARD_TOKEN" | jq '.items | length'
# PASS = >= 1

pytest helix/core/tests/atlas/test_endorsement_uniqueness.py -q
# PASS = 4 passed
```

**Done when** — a business expert who has never seen the Workbench can tell us a definition is wrong
in two clicks, and a steward finds it in their queue.

---

## ATLAS-11 · Review queues, assignment routing, SLA clocks

| | |
|---|---|
| **Owner** | AMAN |
| **Sprint** | 2 · Mon 24 Aug – Fri 4 Sep 2026 |
| **Effort** | 1.5 engineer-days |
| **Depends on** | ATLAS-06 |
| **Blocks** | ATLAS-12, ATLAS-14, ATLAS-15, ATLAS-16 |
| **Screens** | G-11 Review Queue / Steward Inbox · G-12 Assignment & Routing Console |
| **Tables** | uses `helix_review_queue_items`, `helix_assignments`, `helix_sla_policies` |

One inbox, ten origins, filterable, with age and SLA indicators. This is the screen a steward opens at
9:30 and the reason stewardship becomes a habit rather than a chore. Everything else in Atlas feeds it
and nothing else is allowed to invent a second inbox.

**Subtasks**

- **ATLAS-11.1** — Queue feeds — one producer interface, ten implementations
  - ATLAS-11.1.a — `QueueProducer` protocol in `helix/core/app/atlas/queue/producers/` with `kind`, `enqueue(payload) -> QueueItem`, `dedupe_key`.
  - ATLAS-11.1.b — Implement: `pulse_merge`, `reconciliation` (CONN-08), `inference` (contradiction, gap, duplicate — GRAPH), `ai_authored_verify`, `schema_drift`, `certification_expiry`, `orphan`, `retrieval_dead_weight` (from `helix_concept_utilization` where `cited_ratio` is below threshold over a 30-day window — concepts repeatedly retrieved but never cited), `flag_threshold`, `improvement_proposal`.
  - ATLAS-11.1.c — Dedupe: re-enqueueing the same `dedupe_key` while an item is open bumps `evidence_refs` and `confidence` rather than creating a duplicate row.
  - ATLAS-11.1.d — Every item carries `origin_signal`, `channel`, `evidence_refs`, `confidence`, `sla_due_at`; shipped items later carry `measured_delta` and `outcome`. AI drafts every item and approves none.
- **ATLAS-11.2** — Inbox UI (G-11)
  - ATLAS-11.2.a — `QueueInbox.tsx` — a single list, default sort by SLA due, filters on kind / domain / assignee / state / age.
  - ATLAS-11.2.b — SLA chips: green (>1 day), amber (<1 day), red (breached), with the policy text on hover ("Prod-affecting merges reviewed within 2 business days").
  - ATLAS-11.2.c — Bulk claim and bulk release from the list; each writes one `helix_assignments` row per item but a single Ledger batch entry.
  - ATLAS-11.2.d — The item drawer opens the kind-specific card: proposal diff, conflict card, drift comparison, certification renewal, dead-weight rationale.
  - ATLAS-11.2.e — Empty state: "Queue clear" with the week's throughput figure — a positive empty state, not a shrug.
- **ATLAS-11.3** — Assignment and routing (G-12)
  - ATLAS-11.3.a — Routing by **domain ownership** first: an item on a concept in the Compensation domain routes to that domain's stewards.
  - ATLAS-11.3.b — Within a domain, strategy is configurable per workspace: `round_robin` | `least_loaded` | `manual`. Default `least_loaded`.
  - ATLAS-11.3.c — Claim, reassign, escalate. Escalation raises to the Domain Admin and writes a Ledger entry naming the SLA that was at risk.
  - ATLAS-11.3.d — Admin view: throughput, backlog by kind, median age, breach count — the same figures that feed Analytics (Group Q).
  - ATLAS-11.3.e — Out-of-office exclusion so round-robin does not route into a void.
- **ATLAS-11.4** — SLA engine
  - ATLAS-11.4.a — SLA policies stored per `(workspace, kind)` in `helix_sla_policies`, expressed in **business days** against the workspace calendar, not wall-clock hours.
  - ATLAS-11.4.b — A background job re-evaluates due dates hourly, emits breach events and triggers escalation routing.
  - ATLAS-11.4.c — Breaches are recorded permanently — governance gets measured, which is what makes it credible in an audit.
- **ATLAS-11.5** — Persona behaviour
  - ATLAS-11.5.a — Creator sees items on their own concepts and can claim them; they cannot approve.
  - ATLAS-11.5.b — Reviewer sees the domain queue and can approve anything they did not author.
  - ATLAS-11.5.c — Consumer has no queue at all — the route returns `403` and the navigation entry is absent, not disabled.
  - ATLAS-11.5.d — Autopilot may enqueue and may not claim, assign, resolve or approve.
  - ATLAS-11.5.e — Service Account may enqueue with a scoped token and read nothing back.

**Acceptance criteria**
- All ten producer kinds enqueue into the same table and render in the same inbox; there is exactly one inbox route in the frontend router.
- Re-running a producer against unchanged input creates zero duplicate items.
- SLA due dates skip weekends and workspace holidays; a Friday-afternoon item with a 2-business-day SLA is due Tuesday, not Sunday.
- Breaching an SLA escalates to the Domain Admin within one hour and writes a permanent record.
- Autopilot receives `403` on claim, assign, resolve and approve; it succeeds on enqueue.
- Consumer receives `403` and sees no navigation entry for the queue.

**Smoke tests**
```bash
pytest helix/core/tests/atlas/test_queue_producers.py -q
# PASS = 10 passed (one per kind) + 3 dedupe cases

pytest helix/core/tests/atlas/test_sla_business_days.py -q
# PASS = 7 passed, including Fri-16:00 + 2bd == Tue-16:00 across a holiday

cd helix/frontend && npx playwright test tests/atlas/queue.spec.ts
# PASS = 16 passed

curl -s -o /dev/null -w '%{http_code}\n' -X POST \
  http://localhost:8100/helix/v1/atlas/queue/$ITEM/resolve \
  -H "authorization: Bearer $AUTOPILOT_TOKEN"
# PASS = 403
```

**Done when** — a steward opens one screen at 9:30 and sees every kind of work waiting for them,
sorted by what breaches first.

---

## ATLAS-12 · Change proposals with semantic diff and four-eyes

| | |
|---|---|
| **Owner** | AMAN |
| **Sprint** | 2 · Mon 24 Aug – Fri 4 Sep 2026 |
| **Effort** | 1.5 engineer-days |
| **Depends on** | ATLAS-11, PLAT-07 (Approval Engine) |
| **Blocks** | ATLAS-13, ATLAS-16 |
| **Screens** | G-13 Proposal List · G-14 Proposal Detail with Semantic Diff |
| **Tables** | uses `helix_proposals`, `helix_proposal_changes`, `helix_proposal_comments` |

The structural upgrade: edits stop being instant mutations and become reviewable change-sets. But the
axis is **dependency, not environment** — a Context Lake has no environments and there is no "Dev
Atlas". Direct edit is the norm; a proposal is required only where the concept is load-bearing for a
live Prod product version, which the platform resolves from that version's pinned `lake_tree_ref`.
This is counterintuitive and worth saying plainly on the screen itself: *the edit does not change what
Prod serves — the next promotion does.* The gate is anticipatory, and that is exactly the point:
reviewing a load-bearing change now, while the diff is one concept, beats discovering it at release
inside a diff of three hundred.

**Subtasks**

- **ATLAS-12.1** — Load-bearing resolution
  - ATLAS-12.1.a — `is_load_bearing(concept_key) -> list[product_version_id]` resolving every `current_prod_version` whose pinned tree contains the concept, using the record-time coordinate from ATLAS-02.
  - ATLAS-12.1.b — Cache per `(concept_key, prod_version_set)` with invalidation on promotion events; a stale answer here means an ungoverned edit.
  - ATLAS-12.1.c — Expose as `GET /helix/v1/atlas/concepts/{key}/load-bearing` so the editor renders "Propose change" versus "Save" without guessing.
- **ATLAS-12.2** — Semantic diff, `helix/core/app/atlas/diff/`
  - ATLAS-12.2.a — Field-level diff over structured frontmatter: added, removed, changed, with type-aware rendering (a date change renders as a date change, not as two strings).
  - ATLAS-12.2.b — Edge diff: edges added and removed rendered as typed triples, because a `supersedes` edge appearing is the most consequential change a proposal can contain and must never hide inside a text diff.
  - ATLAS-12.2.c — Body diff at sentence granularity, not character, so a reviewer reads meaning.
  - ATLAS-12.2.d — Constraint delta: which constraints the change newly satisfies or newly violates, computed by running the constraint layer against before and after.
  - ATLAS-12.2.e — The diff is computed server-side and returned as structured JSON; the frontend renders, it does not diff.
- **ATLAS-12.3** — Proposal lifecycle
  - ATLAS-12.3.a — States `draft → open → (changes_requested ⇄ open) → approved → merged`, plus `withdrawn`. Transitions live in a table, not in scattered conditionals.
  - ATLAS-12.3.b — Batching: group related edits (rename a metric plus update the three rules that cite it) into one reviewable unit; a bulk operation touching a Prod tree produces **one batched proposal, never N separate ones**.
  - ATLAS-12.3.c — Inline field comments (`helix_proposal_comments.field_path`), resolvable, threaded one level deep.
  - ATLAS-12.3.d — Merge commits to the Context Lake git spine with full attribution; `merge_commit_sha` recorded on the proposal.
  - ATLAS-12.3.e — Consumers' change requests from the Gateway land as `draft` proposals — closing the loop from "an agent answered wrong" to "a governed fix shipped".
- **ATLAS-12.4** — Four-eyes enforcement
  - ATLAS-12.4.a — `requires_four_eyes` is set at creation from `is_load_bearing` and cannot be edited afterwards by any persona.
  - ATLAS-12.4.b — Approval refused when `approver_id == author_id` at both the policy and the repository layers (ATLAS-06.3.c).
  - ATLAS-12.4.c — A sensitivity **downgrade** always requires a proposal plus a Reviewer, whether load-bearing or not; **upgrades** are free — raising protection never needs permission.
  - ATLAS-12.4.d — The Autopilot may author and populate a proposal and may never approve one; the approve route rejects its token before reading the body.
  - ATLAS-12.4.e — Reviewer-copilot slot: the pre-review AI brief panel is rendered and populated by a stub returning the constraint delta and the affected-consumer count. The full copilot is out of scope for this build — see Open questions.
- **ATLAS-12.5** — Screens
  - ATLAS-12.5.a — `ProposalList.tsx` (G-13) — filters by state, author, reviewer, domain and load-bearing; "my proposals" and "awaiting my review" as saved defaults.
  - ATLAS-12.5.b — `ProposalDetail.tsx` (G-14) — header with the load-bearing banner naming the Prod versions, semantic diff panel, blast-radius panel (ATLAS-13), discussion, approval bar.
  - ATLAS-12.5.c — For the author, the approval bar reads "You cannot approve your own proposal" as static text, not a disabled button with no explanation.
  - ATLAS-12.5.d — Empty and error states: no proposals; diff computation failed (retry, do not blank); merge conflict against the Lake head (show the conflicting fields, offer rebase).

**Acceptance criteria**
- Editing a non-load-bearing concept produces a git-attributed commit with no approval; editing a load-bearing one has no direct path and returns `409 requires_proposal` at the API.
- The semantic diff renders field changes, edge changes as typed triples, sentence-level body changes and the constraint delta.
- A bulk operation touching a Prod tree produces exactly one proposal containing N changes, never N proposals.
- An author cannot approve their own proposal from the UI or the API; the UI explains why in words.
- A sensitivity downgrade always creates a proposal; an upgrade never does.
- `requires_four_eyes` is immutable after creation — a `PATCH` attempting to change it returns `403`.

**Smoke tests**
```bash
pytest helix/core/tests/atlas/test_proposal_lifecycle.py -q
# PASS = 18 passed

pytest helix/core/tests/atlas/test_four_eyes.py -q
# PASS = 9 passed, covering all 9 identities

curl -fsS "http://localhost:8100/helix/v1/atlas/proposals/$P/diff" \
  -H "authorization: Bearer $REVIEWER_TOKEN" \
  | jq '{fields: (.field_changes|length), edges: (.edge_changes|length), constraints: .constraint_delta}'
# PASS = edge_changes present and typed, constraint_delta non-null

cd helix/frontend && npx playwright test tests/atlas/proposals.spec.ts
# PASS = 19 passed
```

**Done when** — changing a concept that a live Prod product depends on cannot reach the Lake without a
second named human agreeing to it.

---

## ATLAS-13 · Blast-radius / impact explorer

| | |
|---|---|
| **Owner** | AMAN |
| **Sprint** | 2 · Mon 24 Aug – Fri 4 Sep 2026 |
| **Effort** | 1.0 engineer-day |
| **Depends on** | ATLAS-12, GRAPH-06 (`impacted_by()` primitive) |
| **Blocks** | LIFE-08 (promotion diff) |
| **Screens** | G-15 Blast-Radius / Impact Explorer |
| **Tables** | none |

*"What breaks if we drop `hr_bonus.amount`?"* — answered before anyone touches the column, and shown
to the approver **before** they approve. Upstream impact walks the `grounded_in` / `derived_from`
closure; downstream impact walks the Consumption family (`surfaced_by`, `consumed_by`, `feeds`) all the
way out to external BI dashboards, registered agents and published Context Products, which is the
question flat lineage cannot answer.

**Subtasks**

- **ATLAS-13.1** — Impact computation
  - ATLAS-13.1.a — `impact(concept_keys, direction, depth) -> ImpactReport` composing GRAPH's `impacted_by()` with the reverse walk from ATLAS-04.2.c.
  - ATLAS-13.1.b — Group results by consequence class: metrics, rules, published products, external dashboards, registered consumers, agents.
  - ATLAS-13.1.c — Attach an owner to every affected item, because "affects 3 metrics" without names is not actionable.
  - ATLAS-13.1.d — Severity heuristic: an affected item inside a live Prod version's pinned tree is `high`; inside a Test candidate `medium`; otherwise `low`. Stated as a rule, not a model.
  - ATLAS-13.1.e — Depth cap 4 with truncation reported, and a p95 budget of 800 ms at 180 000 edges.
- **ATLAS-13.2** — The screen
  - ATLAS-13.2.a — `ImpactExplorer.tsx` — a summary line ("affects 3 metrics, 2 rules, 2 published products, 1 external dashboard"), then grouped tables with owners, then an optional rendering of the impact subgraph reusing the GRAPH renderer under the ATLAS-18 node budget.
  - ATLAS-13.2.b — Embedded as a panel inside the proposal detail (G-14) — the approver sees it without navigating away. This is the entire point.
  - ATLAS-13.2.c — Standalone route for pre-change exploration: pick a concept, see what depends on it, before writing anything.
  - ATLAS-13.2.d — Export the report as CSV for change-advisory-board paperwork.
- **ATLAS-13.3** — Downstream edge provenance
  - ATLAS-13.3.a — Consumption edges are **propose-only and automatically populated** — from the query-history miner, the Consumer Registry and Gateway citation logs. They are never hand-drawn.
  - ATLAS-13.3.b — Each downstream edge shows its origin and confidence, so an approver can weigh "the citation log says this dashboard reads it" against a low-confidence mined guess.
  - ATLAS-13.3.c — Unconfirmed downstream edges are included in the report but visually marked and excluded from the severity heuristic.

**Acceptance criteria**
- Dropping `hr_bonus.amount` in the HR fixture reports exactly the expected 1 source concept → 2 metrics → 1 business rule → 2 published products, each with a named owner.
- Downstream impact reaches at least one external dashboard node and one registered consumer in the fixture.
- The panel renders inside proposal detail without a second navigation and without exceeding 800 ms at p95.
- Unconfirmed consumption edges are marked and excluded from severity.
- CSV export contains one row per affected item with owner, class, severity and path.

**Smoke tests**
```bash
curl -fsS -X POST http://localhost:8100/helix/v1/atlas/impact \
  -H "authorization: Bearer $REVIEWER_TOKEN" -H 'content-type: application/json' \
  -d '{"lake_id":"'$LAKE'","concept_keys":["'$HR_BONUS_AMOUNT'"],"direction":"both","depth":4}' \
  | jq '{metrics:(.by_class.metrics|length), rules:(.by_class.rules|length), products:(.by_class.products|length), dashboards:(.by_class.dashboards|length)}'
# PASS = {"metrics":2,"rules":1,"products":2,"dashboards":>=1}

pytest helix/core/tests/atlas/test_impact_budget.py -q
# PASS = "impact p95 = xxxms <= 800ms at 180k edges"

cd helix/frontend && npx playwright test tests/atlas/impact.spec.ts
# PASS = 8 passed, including "panel renders inside proposal detail"
```

**Done when** — an approver looking at a proposal can see, without clicking anything, the named owners
of everything that will move.

---

## ATLAS-14 · HITL reconciliation surfaces — conflict, provenance, drift, side-by-side

| | |
|---|---|
| **Owner** | AMAN |
| **Sprint** | 2 · Mon 24 Aug – Fri 4 Sep 2026 |
| **Effort** | 2.0 engineer-days |
| **Depends on** | ATLAS-11, CONN-08 (Reconciliation Agent proposals) |
| **Blocks** | ATLAS-18 (conflict-lens data) |
| **Screens** | G-16 Conflict Cards / Reconciliation Queue · G-17 Provenance Panel & Namespace Browser · G-18 Drift Queue · G-09 Document Side-by-Side Viewer |
| **Tables** | CREATE `helix_reconciliation_decisions`, `helix_drift_items` |

The staged compile's human surface. The Autopilot thread is the conversational door to reconciliation
decisions; Atlas is the workbench door — the same decisions in queue form, for the steward who wants a
list rather than a conversation. Nothing here auto-merges. Unresolved proposals are **parked, never
guessed**.

**Subtasks**

- **ATLAS-14.1** — Conflict cards (G-16)
  - ATLAS-14.1.a — `ConflictCard.tsx` rendering the two sub-ontology nodes **side by side** — name, type, source namespace, column list, sample values.
  - ATLAS-14.1.b — Evidence block quoted from the agent's proposal: "94 % email overlap · 3.1 % grade disagreement · `EMP_CODE = 'IN' + zero-padded Employee_ID` holds on 97 % of rows".
  - ATLAS-14.1.c — Per-taxonomy-type actions and forms:
    - **Identity** — `map` (creates the canonical entity and `same_as` bridges) · `keep distinct` · `park`
    - **Overlap** — `set system-of-record` with a per-attribute `authoritative_for` picker · `park`
    - **Semantic collision** — `keep distinct and qualify` with a rename form; here the reconciler's job is to *block* a collapse
    - **Synonymy** — `accept synonym_of` · `reject`
    - **Format / code conflict** — mapping-rule builder producing a `maps_via` concept, including the no-counterpart case (`AB` absconding → a governed state the global HCM cannot express)
  - ATLAS-14.1.d — Every decision writes `helix_reconciliation_decisions` (`id`, `proposal_id`, `conflict_type`, `decision`, `payload jsonb`, `decided_by_id`, `decided_at`, `ledger_entry_id`) and is dual-attributed: the deciding user and the proposing agent both named.
  - ATLAS-14.1.e — `park` is a first-class outcome with a required reason and an optional review-again date; parked items leave the active queue and appear under a parked filter.
  - ATLAS-14.1.f — Confirm dialog for `map` showing exactly what will be created — canonical entity, bridges, retained namespaces — because an identity merge is the least reversible decision in the product.
- **ATLAS-14.2** — Provenance panel and namespace browser (G-17)
  - ATLAS-14.2.a — `ProvenancePanel.tsx` on every canonical concept: which sources ground it, which system is `authoritative_for` each attribute, and the last drift-check result with its timestamp.
  - ATLAS-14.2.b — `NamespaceBrowser.tsx` — the source trees (`workday.*`, `payroll.*`, `docs.*`) browsable *beneath* the canonical layer, so "which system said this?" is a panel, not an investigation.
  - ATLAS-14.2.c — Per-attribute view: for each attribute of the canonical entity, the contributing sources, the authoritative one highlighted, and the last observed disagreement.
  - ATLAS-14.2.d — Link from any provenance row into the source's Connect page for the deeper question.
- **ATLAS-14.3** — Drift queue (G-18)
  - ATLAS-14.3.a — `helix_drift_items` (`id`, `lake_id`, `concept_key`, `attribute`, `authoritative_source_id`, `authoritative_value`, `other_source_id`, `other_value`, `observed_at`, `sample_count`, `disagreement_pct`, `state`, `resolution`, `resolved_by_id`).
  - ATLAS-14.3.b — `DriftQueue.tsx` — both values side by side with timestamps, sample size and disagreement percentage; actions are `confirm system-of-record ruling` · `escalate to data owner` · `park`.
  - ATLAS-14.3.c — Escalation notifies the data owner with the evidence attached and sets an SLA; it does not silently change a value.
  - ATLAS-14.3.d — A drift item is never auto-resolved. The system of record's ruling is applied only when a human confirms it — this is a data-quality queue item, not a coin flip.
  - ATLAS-14.3.e — Orphan case: unmatched source keys (the 41 `EMP_CODE`s in `ATT_DAILY` with no Workday counterpart) land here as `unmatched_key` drift items, parked by default with the count visible.
- **ATLAS-14.4** — Document side-by-side viewer (G-09)
  - ATLAS-14.4.a — `DocumentSideBySide.tsx` — the original PDF or spreadsheet on the left (bundled viewer, no external CDN), extracted fields, AI summary and linked concepts on the right.
  - ATLAS-14.4.b — Corrections are made on the **extraction**, never by retyping the document. Each field carries Accept / Correct / Reject and records the correction as a training signal.
  - ATLAS-14.4.c — Clicking a field on the right highlights and scrolls to its source region on the left, using the extraction's page and bounding-box coordinates where the extractor provides them. Where it does not, fall back to a page-level highlight and say so.
  - ATLAS-14.4.d — Endorse / Flag control present on the document itself, same pattern as ATLAS-10.
  - ATLAS-14.4.e — Failure states: unsupported file type (offer download), extraction incomplete (show what exists, mark the rest pending), source file no longer reachable in the connector (show the last extraction with a staleness banner).
- **ATLAS-14.5** — Integration and tests
  - ATLAS-14.5.a — Reconciliation proposals arrive as queue items of `kind='reconciliation'`; there is no separate reconciliation inbox.
  - ATLAS-14.5.b — `helix/core/tests/atlas/test_reconciliation_decisions.py` — one case per conflict-taxonomy row, asserting the exact edges and concepts created, and asserting that `park` creates none.
  - ATLAS-14.5.c — `helix/core/tests/atlas/test_no_autoreconcile.py` — run the agent against the two-source HR fixture and assert **zero** canonical entities exist until a human decides.
  - ATLAS-14.5.d — Contract test `test_reconciliation_proposal_contract.py` pinning the CONN-side proposal schema, so a CONN change breaks the build here rather than the demo there.
  - ATLAS-14.5.e — Persona cases: Creator may decide; Consumer receives `403`; Autopilot may propose and receives `403` on decide.

**Acceptance criteria**
- All five conflict-taxonomy types render a card with side-by-side nodes, quoted evidence and type-appropriate actions.
- Running the Reconciliation Agent over the two-source HR fixture creates zero canonical entities until a human acts.
- Every decision writes a `helix_reconciliation_decisions` row and a Ledger entry naming both the human and the proposing agent.
- The provenance panel answers "which system said this?" per attribute, with the last drift-check timestamp.
- A drift item is never auto-resolved; the resolve route requires a human actor and rejects the Autopilot token.
- The side-by-side viewer highlights the source region for a clicked extracted field, or states plainly that region coordinates are unavailable.
- Unmatched source keys appear as parked drift items with the count visible, not silently dropped.

**Smoke tests**
```bash
pytest helix/core/tests/atlas/test_no_autoreconcile.py -q
# PASS = 1 passed: "0 canonical entities after agent run, 1 after human decision"

pytest helix/core/tests/atlas/test_reconciliation_decisions.py -q
# PASS = 5 passed (one per conflict type) + 1 park case creating zero edges

cd helix/frontend && npx playwright test tests/atlas/reconciliation.spec.ts tests/atlas/drift.spec.ts tests/atlas/document-viewer.spec.ts
# PASS = 27 passed

curl -s -o /dev/null -w '%{http_code}\n' -X POST \
  http://localhost:8100/helix/v1/atlas/drift/$ITEM/resolve \
  -H "authorization: Bearer $AUTOPILOT_TOKEN"
# PASS = 403
```

**Done when** — a steward can settle a Workday-versus-payroll grade disagreement from a queue card,
and no such disagreement was ever settled without them.

---

## ATLAS-15 · Certification ladder, expiry, and quality scorecards into the promotion gates

| | |
|---|---|
| **Owner** | AMAN |
| **Sprint** | 2 · Mon 24 Aug – Fri 4 Sep 2026 |
| **Effort** | 1.5 engineer-days |
| **Depends on** | ATLAS-11, LIFE-04 (promotion gate framework) |
| **Blocks** | LIFE-08 |
| **Screens** | G-19 Certification Manager · G-20 Quality Scorecards |
| **Tables** | uses `helix_certifications`; CREATE `helix_quality_snapshots`, `helix_certification_policies` |

Certification is distinct from lifecycle status and is the signal a Gateway citation carries when it
says "answered from 3 certified concepts". The ladder is `uncertified → steward_verified → certified`
with a 12-month default expiry, per-type overridable — shorter for rules, longer for glossary terms.
Scorecards turn the same underlying facts into the governance KPIs leadership sees and the numeric
inputs the promotion gates consume.

**Subtasks**

- **ATLAS-15.1** — The ladder
  - ATLAS-15.1.a — Transitions: `uncertified → steward_verified` requires Reviewer capacity and is **structurally refused on one's own authored change**; `steward_verified → certified` requires domain authority (Domain Admin or Super Admin for the concept's domain).
  - ATLAS-15.1.b — De-certification is a **proposal plus a Reviewer**, never a direct action, and never an automatic consequence of flags.
  - ATLAS-15.1.c — Expiry: `expires_at = certified_at + interval` from `helix_certification_policies.(org_id, concept_type).months`. Defaults 12 months overall, 6 for business rules, 24 for glossary terms, all configurable per org.
  - ATLAS-15.1.d — A nightly job enqueues `certification_expiry` items 30 days before expiry and again at expiry; an expired certificate drops the concept to `steward_verified` — it does not vanish, and the certificate row is retained.
  - ATLAS-15.1.e — Endorsement count raises certification priority in the queue ordering, and utilization does the same: a load-bearing concept carrying many answers is renewed first.
- **ATLAS-15.2** — Certification Manager (G-19)
  - ATLAS-15.2.a — `CertificationManager.tsx` — the expiry ladder rendered as a timeline: expired · expiring in 30 days · expiring in 90 · current · never certified.
  - ATLAS-15.2.b — Bulk renewal with a scan step: the reviewer sees each concept's diff since last certification before renewing, so bulk-renew is not blind.
  - ATLAS-15.2.c — Badges surface everywhere the concept appears — Atlas browser, concept detail, glossary reading view, Graph node, Gateway citation preview. One badge component, five call sites.
  - ATLAS-15.2.d — Per-domain and per-owner filters, because renewal is a domain-authority activity.
- **ATLAS-15.3** — Quality scorecards (G-20)
  - ATLAS-15.3.a — Seven metrics per domain, per owner and per lake: description coverage, grounding coverage, verification %, certification %, freshness (median Pulse lag), link health (share of edges whose endpoints both resolve), contradiction count.
  - ATLAS-15.3.b — `helix_quality_snapshots` (`id`, `org_id`, `lake_id`, `scope_kind CHECK (scope_kind IN ('lake','domain','owner'))`, `scope_id`, `metric`, `value numeric`, `denominator int`, `captured_at`) — snapshotted nightly so trends are real, not recomputed history.
  - ATLAS-15.3.c — `ScorecardView.tsx` — current value, 30-day sparkline, target threshold, and drill-through to the exact list of failing concepts. A red number with no list is a complaint, not a tool.
  - ATLAS-15.3.d — Export to Analytics (Group Q) via a shared read model rather than a duplicated computation.
- **ATLAS-15.4** — Promotion-gate integration
  - ATLAS-15.4.a — `GET /helix/v1/atlas/quality/gate-inputs?lake_id=&scope=` returning the seven metrics in the shape LIFE-04's gate evaluator expects.
  - ATLAS-15.4.b — Gate thresholds are configured in LIFE, not here; ATLAS supplies numbers and never decides pass or fail. One owner for gate policy.
  - ATLAS-15.4.c — Constraint violations are advisory in the Lake and **blocking at the Test → Prod gate**. ATLAS exposes the violation count; LIFE blocks on it.
  - ATLAS-15.4.d — Contract test `helix/core/tests/atlas/test_gate_inputs_contract.py` pinned against the LIFE-side consumer schema, so a field rename breaks the build here and not the demo there.

**Acceptance criteria**
- A Reviewer cannot verify a change they authored — the API returns `403 self_verification_refused` and the button is absent.
- De-certification via the direct route returns `409 requires_proposal`; the only path is a proposal with a Reviewer.
- An expiring certificate produces a queue item at 30 days and at expiry; on expiry the concept drops to `steward_verified` and the certificate row is retained with `revoked_at` set.
- All seven scorecard metrics compute for a 50 000-concept lake in under 30 seconds and snapshot nightly.
- Every scorecard number drills through to the list of concepts behind it.
- `gate-inputs` matches the LIFE consumer schema exactly, verified by the pinned contract test.
- The certification badge component is used at all five call sites and renders the same three states everywhere.

**Smoke tests**
```bash
pytest helix/core/tests/atlas/test_certification_ladder.py -q
# PASS = 14 passed, including self-verification refusal and expiry drop-to-verified

python -m helix.core.app.jobs.quality_snapshot --lake "$LAKE" --time
# PASS = "7 metrics, 3 scopes, elapsed 2x.xs <= 30s"

curl -fsS "http://localhost:8100/helix/v1/atlas/quality/gate-inputs?lake_id=$LAKE&scope=lake" \
  -H "authorization: Bearer $ADMIN_TOKEN" | jq 'keys'
# PASS = ["certification_pct","contradiction_count","description_coverage",
#         "freshness_median_hours","grounding_coverage","link_health","verification_pct"]

pytest helix/core/tests/atlas/test_gate_inputs_contract.py -q
# PASS = 1 passed
```

**Done when** — a promotion gate can refuse a release because the Lake's certification percentage is
below threshold, and the reviewer can click that number to see exactly which concepts are the problem.

---

## ATLAS-16 · Bulk operations console — preview and undo

| | |
|---|---|
| **Owner** | AMAN |
| **Sprint** | 2 · Mon 24 Aug – Fri 4 Sep 2026 |
| **Effort** | 1.0 engineer-day |
| **Depends on** | ATLAS-12 |
| **Blocks** | nothing |
| **Screens** | G-21 Bulk Operations Console |
| **Tables** | CREATE `helix_bulk_operations`, `helix_bulk_operation_items` |

Scale ergonomics. Multi-select retype, retag, re-owner, deprecate, certify — each emitting **one**
auditable batch action rather than N. Preview is mandatory and undo is real, because a bulk operation
is precisely where a steward discovers their filter was wrong.

**Subtasks**

- **ATLAS-16.1** — Schema and engine
  - ATLAS-16.1.a — `helix_bulk_operations` (`id`, `org_id`, `lake_id`, `op text CHECK (op IN ('retype','retag','reowner','resteward','deprecate','certify','sensitivity_upgrade','domain_transfer'))`, `selector jsonb`, `params jsonb`, `state text CHECK (state IN ('previewed','applied','undone','failed'))`, `actor_id`, `proposal_id`, `applied_at`, `undone_at`, `item_count int`).
  - ATLAS-16.1.b — `helix_bulk_operation_items` (`id`, `bulk_operation_id`, `concept_key`, `before jsonb`, `after jsonb`, `result text CHECK (result IN ('applied','skipped','failed'))`, `error text`).
  - ATLAS-16.1.c — Apply runs in one transaction per 500-item chunk with the whole operation abortable; a partial apply is recorded per item, never hidden.
  - ATLAS-16.1.d — Undo replays `before` for every `applied` item as a new supersession — it does not delete the rows the operation created. Undo is a forward action; history is never rewritten.
- **ATLAS-16.2** — Preview
  - ATLAS-16.2.a — `POST /helix/v1/atlas/bulk/preview` returns the full item list with before and after, the count, the constraint violations the change would introduce, and the load-bearing subset.
  - ATLAS-16.2.b — `BulkConsole.tsx` — selection from the browser's current filter or an explicit key list, operation picker, parameter form, then a mandatory preview table before the apply button enables.
  - ATLAS-16.2.c — The preview shows the load-bearing subset prominently: if any selected concept is load-bearing, apply is replaced by "Create batched proposal" — **one** proposal containing N changes, never N proposals.
  - ATLAS-16.2.d — A preview older than 10 minutes is stale and must be regenerated; the selector is re-evaluated at apply time and a changed count blocks the apply with a diff.
- **ATLAS-16.3** — Undo and audit
  - ATLAS-16.3.a — Undo is available for 30 days from the operation record; after that the record remains readable but undo is disabled with the reason shown.
  - ATLAS-16.3.b — One Ledger entry per operation carrying `item_count`, `op`, `selector` and the actor — not N entries. Per-item detail lives in `helix_bulk_operation_items`.
  - ATLAS-16.3.c — An operation-history screen listing every bulk operation with actor, time, count, state and an undo control.
  - ATLAS-16.3.d — Domain transfer (ATLAS-07.3.b) is implemented as a bulk operation, so a reorganisation is one row.

**Acceptance criteria**
- Apply is disabled until a preview has been generated; a stale preview (>10 min) blocks apply.
- A bulk operation over 4 000 concepts writes exactly one `helix_bulk_operations` row and one Ledger entry.
- Undo restores every applied item by supersession, leaving the intermediate versions intact and readable.
- A selection containing any load-bearing concept produces one batched proposal, never a direct apply and never N proposals.
- Partial failures are recorded per item with the error text; the operation state is `failed` and undo still works for the applied subset.

**Smoke tests**
```bash
pytest helix/core/tests/atlas/test_bulk_ops.py -q
# PASS = 15 passed, including 4000-item single-entry and undo-by-supersession

curl -fsS -X POST http://localhost:8100/helix/v1/atlas/bulk/preview \
  -H "authorization: Bearer $STEWARD_TOKEN" -H 'content-type: application/json' \
  -d '{"lake_id":"'$LAKE'","op":"reowner","selector":{"domain":"compensation"},"params":{"owner_id":"'$U'"}}' \
  | jq '{count:.item_count, load_bearing:(.load_bearing|length), violations:(.constraint_violations|length)}'
# PASS = counts returned, apply not yet performed

psql "$HELIX_DB_URL" -c "SELECT count(*) FROM helix_ledger_entries WHERE payload->>'bulk_operation_id'='$OP';"
# PASS = 1
```

**Done when** — a steward can re-owner an entire domain in one action, see exactly what it will do
first, and put it back if they were wrong.

---

## ATLAS-17 · Time-Travel Explorer

| | |
|---|---|
| **Owner** | AMAN |
| **Sprint** | 2 · Mon 24 Aug – Fri 4 Sep 2026 |
| **Effort** | 1.0 engineer-day |
| **Depends on** | ATLAS-02, ATLAS-07 |
| **Blocks** | nothing |
| **Screens** | G-23 Time-Travel Explorer |
| **Tables** | none |

The graph as it stood on any past business date, and — separately — as the Lake believed it on any past
recording date. Two independent controls, because they answer different questions. "What was the notice
period on 15 March?" is valid time. "What did the Lake believe on 10 March?" is record time. A regulated
customer asks both, sometimes in the same meeting.

**Subtasks**

- **ATLAS-17.1** — The controls
  - ATLAS-17.1.a — `TemporalControls.tsx` — two date pickers, clearly labelled **"As the business stood on"** (valid time) and **"As the Lake knew it on"** (record time), each with a "now" reset.
  - ATLAS-17.1.b — A persistent banner across the whole Atlas surface whenever either control is off "now", so nobody edits a concept believing they are looking at the present. Editing is **disabled** in time-travel mode.
  - ATLAS-17.1.c — Deep-linkable: both coordinates are URL parameters, so a steward can paste "the graph on 15 March" into a ticket.
- **ATLAS-17.2** — The views
  - ATLAS-17.2.a — Browser, concept detail and graph panel all accept the coordinate and pass it through the ATLAS-02 primitive — one implementation, three surfaces.
  - ATLAS-17.2.b — `ChangeRibbon.tsx` — a horizontal timeline above the browser showing change density per week, clickable to jump the record-time control to that week.
  - ATLAS-17.2.c — Compare mode: two coordinates side by side with the concept-level differences listed (added, removed, changed), reusing the ATLAS-12 semantic-diff renderer.
  - ATLAS-17.2.d — Concept-level "what did this look like on": the History tab's version rows are already record-time coordinates, so clicking one enters time travel at that instant.
- **ATLAS-17.3** — Correctness and edges
  - ATLAS-17.3.a — A coordinate before the lake's first `recorded_from` renders an explicit "the Lake did not exist yet" state, not an empty grid.
  - ATLAS-17.3.b — A future valid-time date is permitted (rules with future effective dates are legitimate) and is labelled "future-dated"; a future record-time date is refused at the API with `400`.
  - ATLAS-17.3.c — The worked example is the acceptance case: EL carry-forward answers 45 in March and 30 in April, and "what did the Lake believe on 10 March?" stays answerable forever.

**Acceptance criteria**
- Setting valid time to 15 March 2026 returns the 60-day notice period; 2 April returns 90 days; both cite the version in force.
- Setting record time to a date before an edit shows the pre-edit body; the post-edit body is unreachable at that coordinate.
- Editing controls are disabled and a banner is visible whenever either coordinate is not "now".
- A record-time coordinate in the future is refused with `400`; a future valid-time date is accepted and labelled.
- The URL round-trips both coordinates; pasting it into a new session reproduces the exact view.
- EL carry-forward reads 45 with `valid_at` in March 2026 and 30 with `valid_at` in April 2026.

**Smoke tests**
```bash
cd helix/frontend && npx playwright test tests/atlas/time-travel.spec.ts
# PASS = 12 passed, including "edit controls disabled in time-travel mode"

curl -fsS "http://localhost:8100/helix/v1/graph/as_of?lake_id=$LAKE&valid_at=2026-03-20T00:00:00Z&concept_keys=$EL_RULE" \
  | jq -r '.concepts[0].frontmatter.carry_forward_cap'
# PASS = 45
curl -fsS "http://localhost:8100/helix/v1/graph/as_of?lake_id=$LAKE&valid_at=2026-04-20T00:00:00Z&concept_keys=$EL_RULE" \
  | jq -r '.concepts[0].frontmatter.carry_forward_cap'
# PASS = 30

curl -s -o /dev/null -w '%{http_code}\n' \
  "http://localhost:8100/helix/v1/graph/as_of?lake_id=$LAKE&recorded_at=2099-01-01T00:00:00Z"
# PASS = 400
```

**Done when** — a compliance officer can show an auditor the graph exactly as it stood on the day the
decision was made, and prove the Lake has not been rewritten since.

---

## ATLAS-18 · Neighbourhood-first render budget and overlay lenses

| | |
|---|---|
| **Owner** | AMAN |
| **Sprint** | 2 · Mon 24 Aug – Fri 4 Sep 2026 |
| **Effort** | 1.0 engineer-day |
| **Depends on** | GRAPH-07 (renderer), ATLAS-14 (conflict data) |
| **Blocks** | nothing |
| **Screens** | overlays on the Group F Graph explorer; graph panels inside G-02, G-14, G-15, G-23 |
| **Tables** | none |

The existing force-directed visualisation is genuinely good and needs a data diet, not a rewrite. It
renders the whole lake — fine at 123 concepts, impossible at 50 000. This task makes the budget a
contract enforced by a test, and adds the lenses that turn a picture into a tool.

### The render budget

| Constraint | Value | Enforced by |
|---|---|---|
| Initial view node count | ≤ 300 nodes | server-side cap in `neighborhood()` |
| Initial view edge count | ≤ 900 edges | server-side cap |
| Nodes added per expansion | ≤ 150 | server-side cap |
| Hard canvas cap before LOD clustering | 2 000 nodes | client, with a visible "clustered" indicator |
| First meaningful paint, p95 | ≤ 1 200 ms | Playwright performance trace |
| Expansion interaction, p95 | ≤ 400 ms | Playwright performance trace |
| Frame budget while dragging | ≥ 30 fps sustained | Playwright trace, 5-second drag |
| Nodes ever handed to the layout engine | never > 2 000 | unit test on the data adaptor |

**Subtasks**

- **ATLAS-18.1** — Neighbourhood-first data path
  - ATLAS-18.1.a — Opening a lake renders a **curated overview** — domain hub nodes plus the top-N most-connected concepts per domain — not the lake.
  - ATLAS-18.1.b — Expansion is server-driven: the client requests `neighborhood(node, depth=1)` and receives at most 150 new nodes plus a `more_available` count.
  - ATLAS-18.1.c — Level-of-detail clustering: type → domain → node, with smooth drill and an always-visible breadcrumb of the current level.
  - ATLAS-18.1.d — The data adaptor between the API and the layout engine asserts the 2 000-node cap: it throws in development and drops with a warning in production.
- **ATLAS-18.2** — Overlay lenses
  - ATLAS-18.2.a — **Freshness** — node tint by Pulse lag bucket, legend in hours and days.
  - ATLAS-18.2.b — **Quality** — tint by verification and coverage score from ATLAS-15's nightly snapshot.
  - ATLAS-18.2.c — **Sensitivity** — tint by classification, with masked concepts drawn as outline-only shapes.
  - ATLAS-18.2.d — **Unresolved reconciliations (the conflict lens)** — overlap, identity and collision proposals drawn on the graph itself as coloured edge decorations, each clicking through to its ATLAS-14 conflict card.
  - ATLAS-18.2.e — **Usage heat** — tint by Gateway hit rate from `helix_concept_utilization`.
  - ATLAS-18.2.f — Lenses are mutually exclusive on tint but composable with the conflict lens, which uses edge decoration rather than node tint. One legend component, five configurations.
- **ATLAS-18.3** — Saved views
  - ATLAS-18.3.a — Named perspectives ("Comp & Benefits domain") persisted to `helix_saved_views` with the lens, the focus node, the depth and the filter set.
  - ATLAS-18.3.b — Shareable within the workspace; the URL carries the view id.
- **ATLAS-18.4** — The performance test
  - ATLAS-18.4.a — Fixture: the 50 000-concept, 180 000-edge lake from `scripts/atlas/seed_large_lake.py` (ATLAS-03.4.c).
  - ATLAS-18.4.b — `helix/frontend/tests/atlas/graph-perf.spec.ts` opens the lake, captures a Playwright performance trace and asserts: node count in the scene graph ≤ 300 on first paint; FMP p95 ≤ 1 200 ms over 10 runs; expansion p95 ≤ 400 ms over 20 expansions; ≥ 30 fps sustained over a 5-second programmatic drag.
  - ATLAS-18.4.c — The test asserts the **network** response never contains more than 300 nodes on first load, so a client-side filter cannot be mistaken for a server-side budget.
  - ATLAS-18.4.d — CI gate on the perf spec; the trace JSON is archived to `artifacts/atlas/graph-perf/` for regression comparison.

**Acceptance criteria**
- Opening a 50 000-concept lake places at most 300 nodes and 900 edges on the canvas and never requests more from the server.
- First meaningful paint p95 ≤ 1 200 ms and expansion p95 ≤ 400 ms over the stated run counts.
- Sustained ≥ 30 fps during a 5-second drag with 2 000 nodes on canvas.
- All five lenses render with a legend; the conflict lens clicks through to the corresponding conflict card.
- Saved views restore lens, focus, depth and filters exactly.
- The layout engine is never handed more than 2 000 nodes — unit-tested on the adaptor, not merely observed.

**Smoke tests**
```bash
python scripts/atlas/seed_large_lake.py --concepts 50000 --edges 180000 --lake "$PERF_LAKE"
cd helix/frontend && npx playwright test tests/atlas/graph-perf.spec.ts --reporter=line
# PASS = 4 passed:
#   "first paint nodes <= 300"   actual: 287
#   "FMP p95 <= 1200ms"          actual: 9xxms
#   "expansion p95 <= 400ms"     actual: 2xxms
#   "sustained fps >= 30"        actual: 4x

npx vitest run src/features/graph/adaptor.test.ts
# PASS = "throws when handed > 2000 nodes"
```

**Done when** — the graph page opens instantly on a fifty-thousand-concept lake and a reviewer can see
every unresolved reconciliation drawn on it.

---

## Budget arithmetic and overflow

**Capacity.** AMAN's track is ATLAS in Sprints 1–2, then LIFE in Sprints 2–3. Sprint 2 is therefore
shared. Allocating Sprint 2 at 6 days to ATLAS and 4 to LIFE ramp-in:

```
Sprint 1 (10–21 Aug, 10 working days)   ATLAS  10.0 days
Sprint 2 (24 Aug – 4 Sep, 10 days)      ATLAS   6.0 days   (LIFE takes 4.0)
                                        ------  ----------
                                        TOTAL   16.0 engineer-days available
```

**Demand.** The eighteen tasks above total **25.5 engineer-days**.

```
25.5 required − 16.0 available = 9.5 engineer-days of overflow   (59 % over budget)
```

Split by sprint:

```
Sprint 1   ATLAS-01…07 = 2.0+1.5+1.5+2.0+1.0+1.5+1.5 = 11.0  vs 10.0  →  1.0 over
Sprint 2   ATLAS-08…18 = 2.0+1.0+1.0+1.5+1.5+1.0+2.0+1.5+1.0+1.0+1.0 = 14.5  vs 6.0  →  8.5 over
```

Sprint 1 is close to honest — 1.0 day over, absorbable by trimming ATLAS-07 to the browser and detail
screens and deferring the ownership console (G-22) into Sprint 2. **Sprint 2 is where the plan breaks**,
and Sprint 2 ends at the product demo on Friday 4 September.

This is not a rounding error and it should not be absorbed by hoping the UI compresses further. The
estimates already assume Claude Code and Codex with 3–5× compression on UI scaffolding; the schema
work, the expand–contract migration against a live production database, the retrieval budget testing
and the 162-case RBAC matrix do not compress at all.

### Three options, in order of preference

**Option A — descope past the demo.** Move ATLAS-16 (bulk operations, 1.0) and ATLAS-17 (Time-Travel
Explorer, 1.0) into Sprint 3 (7–15 Sep), and cut ATLAS-15's scorecard drill-throughs to a follow-up
(0.5). Recovers 2.5 days; still 6.0 short. **Insufficient on its own.**

**Option B — a second body on ATLAS in Sprint 2 (recommended).** The overflow is 8.5 days inside a
10-day sprint, which is almost exactly one developer. The frontend-heavy tasks — ATLAS-08 editors
(2.0), ATLAS-10 glossary (1.0), ATLAS-16 bulk (1.0), ATLAS-17 time travel (1.0), ATLAS-18 render
budget (1.0) = 6.0 days — are cleanly separable from the backend and can be taken by whoever holds the
FE track, provided ATLAS-06's contract is frozen on 21 August. Combined with Option A this closes the
gap. **ATLAS cannot ship Group G with one developer in six days; this is the honest recommendation.**

**Option C — cut Group G to 14 screens for the demo and 23 by 15 September.** Ship G-01…G-07, G-09,
G-11…G-16 on 4 September; G-08, G-10, G-17…G-23 land in Sprint 3. This is the smallest demo that still
tells the stewardship story — find a concept, edit it in a form, see it queued, review the diff, see
the blast radius, approve it. It leaves the certification ladder, the scorecards, the drift queue and
time travel out of the demo, which weakens the governance pitch materially.

**What must not be cut under any option:** ATLAS-01, ATLAS-02, ATLAS-04 and ATLAS-05. Bitemporality and
the constraint-completeness invariant are load-bearing for the Gateway, the promotion gates and every
correctness claim the product makes. A demo without the Atlas bulk console is a thinner demo; a demo
without constraint completeness is a demo of a product that gives confidently ungoverned answers.

---

## Risks specific to this workstream

| # | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| 1 | **Group G is 23 screens against 6 Sprint-2 days.** The largest group in the product sits in the smallest allocation. | Certain | Demo | The arithmetic above; Option B is the only mitigation that keeps all 23 screens. Decide by **Fri 14 Aug**, not later — the frontend hand-off needs ATLAS-06's contract frozen on 21 Aug. |
| 2 | **The bitemporal repoint of `helix_edges` from `id` to `concept_key`** changes an assumption the GRAPH track will already have coded against. | High | Rework | ATLAS-01 lands in week 1 of Sprint 1 and the dual-read window (ATLAS-01.3.c) keeps GRAPH's code working through the transition. Requires a joint design review with PRANJAL during Sprint 0. |
| 3 | **HNSW index build time across 32 partitions** at 50 000 concepts may exceed the migration window if built inline. | Medium | Sprint 1 slip | Build indexes `CONCURRENTLY` outside the Alembic transaction, partition by partition, driven by a script. Never inline in a migration against a live database. |
| 4 | **The sub-4s budget depends on hops ATLAS does not own** — the door (GATE), the source read (CONN), the model call (PLAT). A slow connector eats the whole margin. | High | SLO | ATLAS enforces its own 450 ms independently and publishes the per-hop trace so the offending track is named, not the whole path. Escalate at the first p95 breach, not at the demo. |
| 5 | **Retention with no DELETE grant** means the tables only grow. At high curation rates `helix_concepts` could reach tens of millions of rows. | Medium | Ops | Partitioning of `helix_concepts` / `helix_edges` is deliberately parked until measured (a graph-engine decision, not a lifecycle one). ATLAS instruments row growth from day one and reports weekly; `HASH (lake_id)` is the natural successor if it is needed. |
| 6 | **The constraint-completeness invariant can be defeated by an over-eager trimmer** written by someone who never read this document. | Medium | Correctness | Three independent defences: the `rank is None` partition the trimmer cannot reach, the assert-on-egress that runs in production, and the 24-case blocking eval tier on the promotion gate. |
| 7 | **"No YAML in the UI" is a discipline that erodes** the first time a type is hard to form-ify. | High | Adoption | The Playwright DOM assertion in ATLAS-08 makes it a build failure rather than a code-review opinion. Schema-driven field rendering means a new custom type gets a form for free. |
| 8 | **The Reconciliation Agent's output shape is owned by CONN** and ATLAS-14 renders it. A shape change late in Sprint 2 breaks four screens. | Medium | Demo | `test_reconciliation_proposal_contract.py` (ATLAS-14.5.d) pins the schema on the ATLAS side, so a CONN change fails ATLAS's build immediately. |
| 9 | **Live-source metric preview hits a customer warehouse** from inside an editor. A steward with autocomplete open could generate hundreds of queries. | Medium | Customer trust | Rate limit 20/min/user, 8-second timeout, read-only role, row cap and a Ledger entry per preview — all four in ATLAS-09.3. |
| 10 | **The 50 000-concept perf fixture does not exist yet** and every performance acceptance criterion depends on it. | High | Testing | `scripts/atlas/seed_large_lake.py` is a Sprint 1 deliverable inside ATLAS-03.4.c, not a Sprint 2 afterthought. Deterministic seed and committed manifest so numbers are comparable across runs. |
| 11 | **Undo-by-supersession doubles row count** for every bulk operation that gets undone. A 4 000-concept undo writes 8 000 rows. | Low | Ops | Accepted deliberately — history is never rewritten. Instrumented under risk 5. |
| 12 | **AgentCore's synthetic root superuser** (`auth/utils.py:76-100`, all-zeros id, `is_superuser=True`, `role=root`) could reach Atlas through a shared auth path and bypass the entire persona matrix. | Medium | Security | ATLAS-06.3.e refuses the all-zeros UUID explicitly at the Helix boundary with `403 synthetic_identity_refused`, covered in the RBAC matrix. Defence in depth, not a substitute for the PLAT-track fix. |
| 13 | **Every ATLAS Sprint-2 task depends on a different track's Sprint-2 output** — CONN-06, CONN-08, PLAT-07, GRAPH-05/06/07, LIFE-04. Any one of them slipping stalls an ATLAS screen. | High | Demo | Contract-first: ATLAS codes against the FND-04 mock and against pinned contract tests for CONN and LIFE. Where a dependency slips, the screen ships against the mock with a visible "mock data" banner rather than not shipping. |

---

## Open questions

1. **Where exactly does the bitemporal boundary sit between GRAPH and ATLAS?** This plan assumes
   GRAPH-01 creates `helix_concepts` and `helix_edges` without temporal columns and ATLAS-01 expands
   them. If GRAPH ships them bitemporal from the start, ATLAS-01 drops to roughly 0.5 days and the
   overflow falls to 8.0. **Must be settled in Sprint 0.**
2. **`helix_concepts.concept_key` versus `id` — who owns the decision?** Repointing `helix_edges` at a
   logical key rather than a row id is the correct model for a retained-supersession table, but it is a
   change to a GRAPH-owned schema. Needs PRANJAL's agreement before 10 August.
3. **Which embedding model sits behind port 8001?** The brief fixes 1536 dimensions; the specific model
   id is **unknown — must be verified** against the platform model registry. The `model_id` pinning in
   ATLAS-03.3.d assumes one is nominated.
4. **The token budget for an assembled context package** — the value ATLAS-04.3.c trims against and
   ATLAS-05.2.b fails on — is **unknown — must be verified**. It depends on the synthesis model chosen
   by the GATE track.
5. **SLA policy defaults per queue kind.** "Prod-affecting merges reviewed within 2 business days" is
   the one example given; the other nine kinds have no stated default. Proposed: reconciliation 3 bd,
   drift 5 bd, certification expiry 10 bd, orphan 20 bd, dead weight 30 bd. **Requires client
   confirmation.**
6. **Certification expiry per type.** 12 months is the recommended default; this plan proposes 6 months
   for business rules and 24 for glossary terms. Not confirmed.
7. **Flag threshold for auto-drafting a proposal.** A flag *with a note* drafts immediately; a bare flag
   needs a count threshold. Proposed 3. **Requires client confirmation.**
8. **Retrieval dead-weight threshold** — the `cited_ratio` below which a concept becomes a queue item.
   Proposed 0.05 over a 30-day window with a minimum of 20 retrievals. Not confirmed.
9. **Reviewer copilot** is explicitly out of scope here (stubbed in ATLAS-12.4.e). It converges with the
   Helix Autopilot into one role-aware assistant, which is an AUTO-track decision, not an ATLAS one.
10. **Ask-the-Atlas** (natural-language questions about the ontology itself) is not in this plan at all.
    It is the platform's own dogfood of its Gateway and would be roughly 1.0 day on top of the retrieval
    path. Recommend Sprint 3 if capacity appears.
11. **CSV/Excel round-trip** for glossary-class content — export, expert edits offline, import as a
    proposal — is not in this plan. It is a genuine adoption lever, roughly 1.5 days, scoped to glossary
    terms, metrics and rules and never to source-grounded types. Recommend Sprint 3.
12. **Usage-narrative sections** ("How teams use this data", "Popular business questions this answers")
    are not in this plan. They depend on Ledger question history, which lands with the GATE track.
13. **Spreadsheet-grade inline grid editing** for glossary content is not in this plan. Related to
    question 11 and would follow it.
14. **Where do the Group G screen identifiers G-01 … G-23 come from?** This document assigns them for
    traceability. If a canonical screen register exists elsewhere in the plan, these must be reconciled
    against it — **unknown, must be verified.**
15. **Monorepo path layout.** All paths here are written as `helix/core/...`, `helix/frontend/...`
    relative to the repository root, consistent with the three-frontend architecture (agentcore/frontend,
    helix/frontend, platform/shell). The exact layout is fixed by FND-01 and these paths must be
    reconciled once it lands.
16. **Cross-lake stewardship views (the mesh)** and **external-expert guest reviews** are explicitly out
    of scope. Named here so nobody assumes otherwise.
