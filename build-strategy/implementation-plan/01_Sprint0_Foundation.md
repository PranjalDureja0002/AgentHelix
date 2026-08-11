# Sprint 0 · Foundation — Thu 30 Jul to Fri 7 Aug 2026

**Seven working days. All five developers. Nothing else starts until this lands.**

Sprint 0 is not a warm-up. It is the sprint that makes every other sprint possible, and each of its ten tasks unblocks work that four other people will start on Monday 10 August. The monorepo has to be reshaped before anyone commits into `platform/` or `helix/`; CI has to be running before a single pull request can be gated; the three Alembic lineages and their four isolation conditions have to be installed *before the tables they guard exist*, because a test written after the thing it guards is a test written to pass; the `/platform/v1` contract has to be frozen and mocked before four people can code against it in parallel; and AgentCore has to have a regression net under it before anybody touches a live production system serving Motherson.

There is one further, colder reason Sprint 0 must be right. **AgentCore is in production.** Every task below that touches `agentcore/` has a rollback in its acceptance criteria, and the two that touch its database — FND-03A and FND-03 — are written so that the change is a provable no-op on the day it ships.

> **Governing documents.** [07 · The Target Architecture](../07_Platform_Control_Plane.md) governs wherever this plan and any other document disagree. [03 · Data Architecture and Migration](../03_Data_Architecture_and_Migration.md) governs the tenancy contract and the conformance suite. [clarifications2.0.md](../clarifications2.0.md) Part 3 governs the folder tree, Part 5 the ports and process count, Part 6 the development URL. [05 · Build Roadmap](../05_Build_Roadmap_and_Workstreams.md) governs workstream shape. [04 · PwC Design System](../04_PwC_Design_System_and_Theming.md) governs the token values.

---

## 1 · The budget, stated before the work

| | |
|---|---|
| Working days | 7 (Thu 30 Jul, Fri 31 Jul, Mon 3 – Fri 7 Aug) |
| Developers | 5 |
| **Gross capacity** | **35.0 engineer-days** |
| Specified work below | **34.5 engineer-days** |
| **Slack** | **0.5 engineer-days — 1.4%** |

**This fits, and it fits by nothing.** Half an engineer-day of contingency across seven days and five people is not contingency; it is a rounding error. Two things make that worse rather than better. Ather is a new joiner and 3.0 of his 7.0 days are ramp-up, so the sprint is really four experienced developers plus one who becomes productive on day four. And FND-03A — the `pg_roles` query against the production server — has an effort of 0.5 days and a **lead time that is not ours to control**, because it depends on a DBA or an infrastructure owner granting a read against a production Azure Flexible Server.

**The descope ladder, decided now rather than on 6 August.** If the sprint is running late on Wednesday 5 August, cut in this order and no other:

| Order | Cut | Effect | Why it is cuttable |
|---:|---|---|---|
| 1 | FND-05.3 `pcp-client-ts` | Helix and shell frontends call `/platform/v1` through a hand-written `fetch` wrapper in Sprint 1 | The TypeScript client is a convenience over an HTTP contract that already exists in FND-04. The Python client is not — the backends need the four-level cache semantics from day one |
| 2 | FND-02.4 the `agentcore-frontend-build` required check | AgentCore frontend PRs merge on review alone until Sprint 1 day 3 | The build is not currently running at all, so its absence is the status quo rather than a regression |
| 3 | FND-07.4 the seeded-database golden fixture | Route and API snapshots still run; database-state diffing waits | The first two artefacts catch the majority of what Sprint 1's AgentCore work can break |
| 4 | **STOP.** Everything below this line is not cuttable | | |
| — | FND-01, FND-03A, FND-03, FND-04, FND-06, FND-10 | | Each is a hard prerequisite of at least two Sprint 1 tracks |

**What may never be cut, restated so nobody negotiates it in a stand-up.** The four conditions of FND-03 and their CI tests. The `pg_roles` answer of FND-03A. The frozen `/platform/v1` contract of FND-04. Cutting any of these does not save time; it moves a production incident into September.

### 1.1 Allocation by person

| Task | Aditya | Aman | Basu | Pranjal | Ather | Total |
|---|---:|---:|---:|---:|---:|---:|
| FND-01 Monorepo restructure | | | 2.0 | | | 2.0 |
| FND-02 CI reactivation | | | 3.0 | | | 3.0 |
| FND-03A `pg_roles` pre-flight | 0.5 | | | | | 0.5 |
| FND-03 Database foundation | 4.5 | | | | 1.5 | 6.0 |
| FND-04 Platform API contract | 1.5 | | | 2.5 | | 4.0 |
| FND-05 Shared packages | | 2.0 | | 4.0 | | 6.0 |
| FND-06 Local dev environment | | | 2.0 | | 1.0 | 3.0 |
| FND-07 AgentCore regression net | | 4.0 | | | 1.0 | 5.0 |
| FND-08 Ather onboarding | 0.5 | | | 0.5 | 3.0 | 4.0 |
| FND-09 Secrets rotation | — | — | — | — | — | **0 · AgentCore team** |
| FND-10 Branching and review standard | | 1.0 | | | | 1.0 |
| **Total** | **7.0** | **7.0** | **7.0** | **7.0** | **6.5** | **34.5** |

FND-09 is tracked here and funded from nowhere in the 170 engineer-days. It is owned by the AgentCore team as a security incident. It appears in this document because Sprint 0 is the sprint in which a filtered export of the repository first becomes conceivable, and because leadership must not be able to say it was not told.

### 1.2 Task index and dependency spine

| Task | Title | Owner | Effort | Depends on | Blocks |
|---|---|---|---:|---|---|
| FND-01 | Monorepo restructure | Basu | 2.0 | none | FND-02, FND-05, FND-06, all Sprint 1 |
| FND-02 | CI reactivation | Basu | 3.0 | FND-01 | FND-10, all Sprint 1 PRs |
| FND-03A | Production database-role pre-flight | Aditya | 0.5 | none | FND-03.4, every tenancy claim |
| FND-03 | Database foundation | Aditya, Ather | 6.0 | FND-01, FND-03A | Sprint 1 PLT/HLX/GOV tracks |
| FND-04 | The `/platform/v1` contract, first | Pranjal, Aditya | 4.0 | none | **all four Sprint 1 parallel tracks** |
| FND-05 | Shared packages | Pranjal, Aman | 6.0 | FND-01, FND-04 | Sprint 1 UI and client work |
| FND-06 | Local development environment | Basu, Ather | 3.0 | FND-01, FND-03 | every developer, every day |
| FND-07 | AgentCore non-regression safety net | Aman, Ather | 5.0 | FND-01, FND-02 | every AgentCore change, forever |
| FND-08 | Ather onboarding | Ather + pairs | 4.0 | none | Ather's Sprint 1 capacity |
| FND-09 | Secrets rotation | AgentCore team | 0 | none | any filtered export |
| FND-10 | Branching, PR and review standard | Aman | 1.0 | FND-02 | every PR from 10 Aug |

**The critical path through Sprint 0 is FND-01 → FND-02 → FND-07**, five working days end to end with no float. FND-04 runs entirely in parallel and has no upstream dependency at all, which is deliberate: it is the single largest unlock in the sprint and nothing may be allowed to gate it.

---

## 2 · The tasks

### FND-01 · Monorepo restructure to the CorePlatform tree

| | |
|---|---|
| **Owner** | Basu |
| **Sprint** | 0 · Thu 30 Jul – Fri 7 Aug 2026 |
| **Effort** | 2.0 engineer-days |
| **Depends on** | none |
| **Blocks** | FND-02, FND-05, FND-06, FND-07, and every Sprint 1 task that commits a file |
| **Screens** | backend only |
| **Tables** | none |

The repository today is a git root containing `.gitattributes`, `.gitignore` and one directory, `agentcore/`. Every new product — the Platform Control Plane, Helix, the shared packages, the deployment assets — needs a home before anybody writes into it, and `model-service` needs to move to `platform/services/` while the move is still free. It is free precisely today: a grep across all 31 workflow files in `agentcore/.github/workflows/` for `src/services`, `model-service` or `mcp-service` returns **zero matches** (verified), and `.github` sits below the repository root so none of those workflows runs at all. Move the folder before the pipelines are hoisted in FND-02 and the cost is one `git mv`; move it afterwards and the cost is a pipeline rewrite plus a coordinated cutover. This task therefore runs first, on day one, inside a declared freeze window.

**Subtasks**

- **FND-01.1** — Declare and enforce the freeze window
  - FND-01.1.a — Freeze window is **Thu 30 Jul 09:00 – 13:00 IST**. During it, **nobody pushes to any branch of `dev-agentops/aimldevteam`.** Post the window in the delivery channel on Wed 29 Jul and again at 08:45 on the day.
  - FND-01.1.b — Named exception list: **none**. A hotfix during the window is queued and applied after the restructure lands, on the restructured tree. Note this to the AgentCore on-call explicitly, because AgentCore is serving Motherson and a four-hour queue on a hotfix is a decision, not an accident.
  - FND-01.1.c — Before the window opens, run `git fetch --all && git branch -r | wc -l` and record the branch count and every branch's tip SHA to `deploy/restructure-baseline.txt`. Twenty-plus remote branches exist; each will need rebasing onto the restructured tree and the record is what proves none was lost.
  - FND-01.1.d — Cut the working branch from **`main-new`**, never from `main`: `git checkout main-new && git pull && git checkout -b fnd-01-monorepo-restructure`.

- **FND-01.2** — Create the target tree
  - FND-01.2.a — Create every directory below with a `.gitkeep`, in one commit titled `chore(repo): scaffold CorePlatform tree`. Nothing else is in this commit.
  - FND-01.2.b — The tree, exactly:

```
CorePlatform/                             ← repo root (dev-agentops/aimldevteam)
│
├── .github/                              ← FND-02 moves this here from agentcore/.github
│   ├── workflows/
│   ├── changes-filter.yaml
│   └── CODEOWNERS                        ← FND-10 authors this
│
├── platform/                             🆕 the shared spine — ships in every scenario
│   ├── backend/                          Control Plane API                    :8007
│   │   ├── app/
│   │   │   ├── api/v1/                   identity · tenancy · rbac · approvals
│   │   │   ├── domain/                   secrets · entitlement · catalogue governance
│   │   │   ├── db/base.py                platform_metadata · PlatformBase
│   │   │   └── main.py
│   │   ├── alembic/
│   │   │   ├── env.py                    version_table=alembic_version_platform
│   │   │   │                             include_object=platform_include_object
│   │   │   │                             pg_advisory_xact_lock(770311)
│   │   │   └── versions/
│   │   ├── alembic.ini
│   │   ├── tests/
│   │   ├── pyproject.toml                ⚠ sqlmodel FORBIDDEN as a dependency
│   │   ├── uv.lock
│   │   └── Dockerfile
│   ├── services/                         🆕 moved out of agentcore/src/services
│   │   ├── model-service/                LLM inference · embeddings           :8001
│   │   └── mcp-service/                  external MCP client · probe          :8002
│   │                                     ⏳ MOVES IN SPRINT 2 — see FND-01.4
│   └── shell/                            login · product picker · admin       :3100
│       ├── src/
│       ├── package.json
│       ├── vite.config.ts
│       └── Dockerfile
│
├── agentcore/                            ✅ EXISTS — product A, unchanged in this task
│   ├── MiBuddy-Backend/
│   ├── dashboards/
│   ├── langfuse/
│   ├── scripts/
│   └── src/
│       ├── backend/base/agentcore/       FastAPI monolith                     :7860
│       │   └── alembic/                  188 revisions · alembic_version
│       │                                 lock 112233 · include_object DENIES
│       ├── frontend/                     React 18 · Vite · 57 routes          :3000
│       └── services/                     4 microservices                 :8003–8006
│           ├── pinecone-service/                                              :8003
│           ├── graph-rag-service/                                             :8004
│           ├── guardrails-service/                                            :8005
│           └── region-gateway/                                                :8006
│
├── helix/                                🆕 product B
│   ├── core/                             modular core                         :8100
│   │   ├── app/
│   │   ├── db/base.py                    helix_metadata · HelixBase
│   │   ├── alembic/                      version_table=alembic_version_helix
│   │   │                                 include_object=helix_include_object
│   │   │                                 pg_advisory_xact_lock(880412)
│   │   ├── alembic.ini
│   │   ├── tests/
│   │   ├── pyproject.toml                ⚠ sqlmodel FORBIDDEN as a dependency
│   │   └── Dockerfile
│   ├── gateway/                          public door · MCP + REST             :8101
│   ├── workers/                          heavy jobs · KEDA        :8102 health only
│   ├── sandbox/                          untrusted code · isolated :8103 health only
│   ├── copilot/                          separate origin                      :8104
│   └── frontend/                         lakes · products · atlas · composer  :3200
│
├── shared/                               🆕 consumed by both products
│   ├── design-tokens/                    PwC palette · type in px · spacing
│   ├── pcp-client/                       Python — 4-level cache
│   ├── pcp-client-ts/                    TypeScript — same, for the frontends
│   └── db-conventions/                   RLS helpers · tenancy contract · CI asserts
│
├── deploy/                               🆕
│   ├── compose/                          docker-compose.yml + profiles
│   ├── nginx/                            local dev nginx conf
│   ├── helm/
│   ├── terraform/
│   └── ports.yaml                        single source of truth, CI-gated
│
├── docs/                                 🆕 the strategy set 00–07 + this plan
│
├── .gitattributes                        ✅ exists
└── .gitignore                            ✅ exists — FND-09 amends it
```

  - FND-01.2.c — Scaffold, in the same commit, the files a coding agent will otherwise invent inconsistently: `platform/backend/pyproject.toml` and `helix/core/pyproject.toml` (each declaring `sqlalchemy>=2.0`, `alembic`, `fastapi`, `psycopg[binary]` and **no `sqlmodel`**), `platform/backend/app/db/base.py` and `helix/core/db/base.py` (the `MetaData()` declarations of FND-03.3), `shared/*/README.md`, `deploy/ports.yaml` (FND-06.3), and one `docs/README.md` linking the strategy set.
  - FND-01.2.d — Copy the seven strategy documents plus `clarifications2.0.md`, `new_clarifications.md`, `infra_decisions.md` and `User-Journey.md` into `docs/`, and copy this implementation plan into `docs/implementation-plan/`. They are currently outside the repository and every developer needs them checked in.

- **FND-01.3** — Move `model-service`, alone and first
  - FND-01.3.a — `git mv agentcore/src/services/model-service platform/services/model-service`. One commit, containing nothing else, titled `chore(platform): move model-service to platform/services (port 8001 unchanged)`.
  - FND-01.3.b — Prove history survived: `git log --follow --oneline platform/services/model-service/app/main.py | wc -l` returns the same count as `git log --oneline agentcore/src/services/model-service/app/main.py | wc -l` did before the move. Record both numbers in the PR body.
  - FND-01.3.c — Prove no code change is needed. Verified facts to re-assert in the PR body: `grep -rn "agentcore\." platform/services/model-service --include=*.py` returns **zero** matches; the Dockerfile sets `WORKDIR /app` and copies `app ./app`; the entrypoint is `app.main:app`. The package does not know what its parent directory is called.
  - FND-01.3.d — Prove the port is unchanged three ways, in the PR body: `EXPOSE 8001` at `Dockerfile:16`, `CMD [... "--port", "8001"]` at `Dockerfile:18`, `port: int = 8001` at `app/config.py:67`. **A service that moves folder keeps its port, its image name, its URL and its `x-api-key`.**
  - FND-01.3.e — Delete `platform/services/model-service/modelll.zip` in a separate commit. It is a 1-file binary artefact checked into a source tree and it must not travel into `platform/` where a provenance audit will later have to explain it. Record its SHA-256 in the PR body before deleting.
  - FND-01.3.f — Search outside the repository for a build path reference before merging: ask the AgentCore platform owner in writing whether any Azure DevOps pipeline, runbook or `docker build` script names `src/services/model-service`. **The in-repository search finds nothing, and an external pipeline would not appear there.** Record the answer, named and dated, in the PR body. If unanswered by Fri 31 Jul 12:00, merge anyway and file it as a Sprint 1 day-1 verification — the move is a one-line revert.

- **FND-01.4** — Defer `mcp-service`, deliberately and visibly
  - FND-01.4.a — Create `platform/services/mcp-service/README.md` containing exactly one paragraph: this directory is reserved; the service currently lives at `agentcore/src/services/mcp-service`; it moves on **Mon 24 Aug 2026 (Sprint 2 day 1)**; the ruling is 07 §11 Gate 0.9 and clarifications2.0 C8, *"Move model-service first and alone; mcp-service follows after a full stable release cycle."*
  - FND-01.4.b — Raise the sequencing item in the Sprint 2 plan with owner Basu and the same three-way port proof (`EXPOSE 8002`, `--port 8002`, `port: int = 8002`, all verified today).

- **FND-01.5** — Verify and record
  - FND-01.5.a — `git status --porcelain` is empty; `find . -type d -empty -not -path "./.git/*"` returns only directories carrying a `.gitkeep`.
  - FND-01.5.b — Boot `model-service` from its new path and hit its health endpoint. This is the only runtime proof that matters.
  - FND-01.5.c — Rebase every live feature branch recorded in FND-01.1.c onto the restructured `main-new` and push. Announce completion and lift the freeze in the delivery channel with the list of rebased branches.

**Acceptance criteria**
- Every directory in the FND-01.2.b tree exists in `main-new` and is tracked by git.
- `platform/services/model-service/` exists; `agentcore/src/services/model-service/` does not.
- `git log --follow` on any file under `platform/services/model-service/` returns the pre-move commit count for that file.
- `grep -rn "agentcore\." platform/services/model-service --include=*.py` returns zero matches.
- `agentcore/src/services/` contains exactly four directories: `pinecone-service`, `graph-rag-service`, `guardrails-service`, `region-gateway`.
- `platform/services/mcp-service/` contains a `README.md` and nothing else.
- No file under `agentcore/src/backend/` or `agentcore/src/frontend/` was modified by this task — `git diff --stat main-new@{before} -- agentcore/src/backend agentcore/src/frontend` is empty.
- `modelll.zip` is absent from the working tree.
- The freeze window opened and closed inside the announced four hours and every recorded remote branch is rebased or explicitly abandoned with a named owner.

**Smoke tests**

```bash
# 1 · The tree exists and is tracked
git ls-files --directory --others --exclude-standard | head -0   # no untracked leftovers
for d in platform/backend/app platform/backend/alembic/versions platform/services/model-service \
         platform/shell/src helix/core/app helix/core/alembic/versions helix/gateway helix/workers \
         helix/sandbox helix/copilot helix/frontend shared/design-tokens shared/pcp-client \
         shared/pcp-client-ts shared/db-conventions deploy/compose deploy/nginx deploy/helm \
         deploy/terraform docs; do
  test -d "$d" || { echo "MISSING: $d"; exit 1; }
done
echo "tree OK"
# PASS: prints "tree OK" and exits 0

# 2 · History survived the move
git log --follow --oneline platform/services/model-service/app/main.py | wc -l
# PASS: a number > 1. A result of exactly 1 means --follow lost the rename; stop and fix.

# 3 · The moved service imports nothing from AgentCore
grep -rn "agentcore\." platform/services/model-service --include=*.py ; echo "exit=$?"
# PASS: no output, exit=1

# 4 · Port unchanged, three ways
grep -n "EXPOSE\|--port" platform/services/model-service/Dockerfile
grep -n "port: int" platform/services/model-service/app/config.py
# PASS: 8001 in all three places

# 5 · AgentCore's own tree was not touched
git diff --stat "$(cat deploy/restructure-baseline.txt | head -1)" -- agentcore/src/backend agentcore/src/frontend
# PASS: empty output

# 6 · The service still boots from its new home
cd platform/services/model-service && uv run uvicorn app.main:app --port 8001 &
sleep 5 && curl -sf http://localhost:8001/health && echo " model-service OK"
# PASS: a 2xx body followed by "model-service OK"
```

**Done when** — the repository on `main-new` matches the CorePlatform tree, `model-service` answers on port 8001 from `platform/services/`, no file under `agentcore/src/backend` or `agentcore/src/frontend` has changed, and the freeze is lifted with every live branch rebased.

---

### FND-02 · CI reactivation and per-product path filters

| | |
|---|---|
| **Owner** | Basu |
| **Sprint** | 0 · Thu 30 Jul – Fri 7 Aug 2026 |
| **Effort** | 3.0 engineer-days |
| **Depends on** | FND-01 |
| **Blocks** | FND-07, FND-10, and every pull request raised from 10 Aug onward |
| **Screens** | backend only |
| **Tables** | none |

`agentcore/.github` sits **one level below the repository root**, and GitHub Actions reads workflows only from the root. That single fact is why all 31 workflow YAML files are dormant: they have never run, on any commit, since the fork. Moving the directory up turns CI on — and turning it on naively would be a disaster, because these 31 files are un-pruned Langflow OSS CI. They publish to PyPI, push Docker images referencing **Dockerfiles that do not exist**, restart a HuggingFace Space using a script that is not in `scripts/`, and run Playwright suites against `src/frontend/tests/**` — a directory that **does not exist in this repository at all** (verified: `find src/frontend -type d -name tests` returns nothing, and there is no `playwright.config.*`). Hoisting them unmodified would produce 31 red checks on every pull request and the team would learn within two days to ignore CI entirely, which is worse than having none. This task therefore hoists, triages and rewrites in one sequence, and ends with a small set of checks that are green on today's code and meaningful tomorrow.

**Subtasks**

- **FND-02.1** — Hoist `.github` to the repository root
  - FND-02.1.a — `git mv agentcore/.github .github`, one commit, nothing else in it. Confirm `agentcore/.github` no longer exists and `.github/workflows` contains 31 `.yml` files plus `cross-platform-test.md` and `matchers/`.
  - FND-02.1.b — **Immediately disable everything, in the same commit**, before any of it can fire. Move all 31 files to `.github/workflows-archive/` (a directory GitHub does not read) and leave `.github/workflows/` empty. Reactivation is then additive and deliberate, one workflow at a time, rather than a subtraction under fire.
  - FND-02.1.c — Record the archive decision in `.github/workflows-archive/README.md`: these are inherited Langflow workflows, they have never run, and each is either resurrected by name in FND-02.2 or deleted in Sprint 3. Nothing is silently kept.

- **FND-02.2** — Triage the 31 archived workflows
  - FND-02.2.a — **Resurrect exactly one as-is:** `release-management-bump.yml`. It is the only genuinely AgentCore-specific workflow — on push to `main` it POSTs to `${RELEASE_API_URL}/api/releases/bump`. Restore it to `.github/workflows/`, change its trigger branch from `main` to `main-new`, and confirm the `release-management` GitHub Environment still holds its secret. If `RELEASE_API_URL` is unset, the workflow must fail loudly rather than skip.
  - FND-02.2.b — **Harvest and rewrite four:** `lint-py.yml`, `lint-js.yml`, `python_test.yml`, `typescript_test.yml`. Keep their runner/cache/setup blocks; replace their job bodies with the per-product jobs of FND-02.3. AgentCore uses **Biome 2.1.1**, not ESLint/Prettier — the JS lint job runs `biome ci`.
  - FND-02.2.c — **Delete twenty-six**, listed by name in the archive README so the deletion is reviewable: `add-labels`, `auto-update`, `ci`, `codeflash`, `codeql`, `conventional-labels`, `create-release`, `cross-platform-test`, `deploy-docs-draft`, `deploy_gh-pages`, `docker-build`, `docker_test`, `docs-update-openapi`, `docs_test`, `fetch_docs_notion`, `integration_tests`, `jest_test`, `js_autofix`, `nightly_build`, `py_autofix`, `release`, `release_nightly`, `smoke-tests`, `store_pytest_durations`, `style-check-py`, `template-tests`. Deletion happens in **Sprint 3**, not now — they cost nothing archived, and a name in that list may turn out to hold a useful setup block.
  - FND-02.2.d — Record, as a finding in the PR body and in this plan's Open questions, that `docker-build.yml` references Dockerfiles that do not exist and that **there is no Dockerfile for the AgentCore monolith anywhere in the repository** (verified: `find . -name "Dockerfile*"` returns six files, all under `src/services/`). How port 7860 is actually served in production is unknown and must come from the deployment pipeline.

- **FND-02.3** — Write the per-product path filters
  - FND-02.3.a — Replace `.github/changes-filter.yaml` wholesale. The existing file scopes to `src/backend/**` and `src/frontend/**` — correct when the repository held one product, wrong now. The new file:

```yaml
# .github/changes-filter.yaml — https://github.com/dorny/paths-filter
# One key per product. A PR touching only helix/ must not run a single AgentCore job.

agentcore-backend:
  - "agentcore/src/backend/**"
  - "agentcore/src/services/**"
  - "!agentcore/src/backend/base/agentcore/alembic/**"
agentcore-frontend:
  - "agentcore/src/frontend/**"
agentcore-migrations:
  - "agentcore/src/backend/base/agentcore/alembic/**"

platform-backend:
  - "platform/backend/**"
  - "!platform/backend/alembic/**"
platform-migrations:
  - "platform/backend/alembic/**"
platform-services:
  - "platform/services/**"
platform-shell:
  - "platform/shell/**"

helix-backend:
  - "helix/core/**"
  - "helix/gateway/**"
  - "helix/workers/**"
  - "helix/sandbox/**"
  - "helix/copilot/**"
  - "!helix/core/alembic/**"
helix-migrations:
  - "helix/core/alembic/**"
helix-frontend:
  - "helix/frontend/**"

shared:
  - "shared/**"
deploy:
  - "deploy/**"
contract:
  - "platform/backend/contract.lock.json"
docs:
  - "docs/**"
```

  - FND-02.3.b — **Fan-out rule, stated once and enforced everywhere:** a change under `shared/**` triggers *every* product's job set, because `shared/` is imported by all three. A change under `docs/**` triggers nothing but the markdown-link check. A change under `contract` triggers the contract-diff job of FND-04.5 and every product's build.
  - FND-02.3.c — Every workflow gains `paths-ignore: ['docs/**', '**/*.md']` on top of the filter, so a documentation-only PR is green in under thirty seconds. Given how much of this programme is documentation, that is not a nicety.

- **FND-02.4** — The required-check set that gates every PR from Sprint 1
  - FND-02.4.a — Author `.github/workflows/pr-checks.yml` with one `changes` job (dorny/paths-filter) and the conditional matrix below. **These names are the exact strings entered into branch protection in FND-10**, so they may not be renamed casually afterwards.

| Required check | Runs when | Command | Green on today's code? |
|---|---|---|---|
| `lint-py-agentcore` | `agentcore-backend` | `ruff check agentcore/src/backend` | Verify on day 1; if not, scope to changed files only |
| `lint-py-platform` | `platform-backend` ∨ `platform-services` | `ruff check platform/` | Yes — tree is new |
| `lint-py-helix` | `helix-backend` | `ruff check helix/` | Yes — tree is new |
| `lint-js` | any frontend ∨ `shared` | `biome ci` in the changed app | Verify on day 1 |
| `typecheck-agentcore-fe` | `agentcore-frontend` | `tsc --noEmit` | **Probably not** — `tsc-projects-check.txt` is 70 KB of existing errors. Land as non-blocking, promote in Sprint 1 |
| `typecheck-helix-fe` / `typecheck-shell` | respective filter | `tsc --noEmit` | Yes — trees are new |
| `test-platform` | `platform-backend` ∨ `shared` | `pytest platform/backend/tests` | Yes |
| `test-helix` | `helix-backend` ∨ `shared` | `pytest helix/core/tests` | Yes |
| **`db-conditions`** | any `*-migrations` ∨ `shared` | the four tests of FND-03.5 | **Mandatory. Never conditional. Never skippable.** |
| **`alembic-single-head`** | any `*-migrations` | `alembic heads` per lineage, exactly one each | Mandatory |
| `contract-lock` | `contract` ∨ `platform-backend` | FND-04.5 OpenAPI diff | Mandatory once FND-04 lands |
| `ports-collision` | `deploy` ∨ any Dockerfile | FND-06.3 `ports.yaml` check | Mandatory |
| **`agentcore-golden`** | `agentcore-backend` ∨ `agentcore-frontend` ∨ `shared` | FND-07 snapshot diff | **Mandatory from Sprint 1 day 1** |
| `secret-scan` | always | `gitleaks detect --no-git` on the working tree | Mandatory — see FND-09 |

  - FND-02.4.b — **`db-conditions` runs on `shared` as well as on migrations.** `shared/db-conventions` holds the RLS helpers and the assertion SQL; a change there that quietly weakens an assertion must fail the same gate it defines.
  - FND-02.4.c — Two checks are declared **non-blocking for Sprint 0 and Sprint 1** and promoted to blocking at the Sprint 2 gate: `typecheck-agentcore-fe` and `lint-py-agentcore`. Both run against inherited code with a known error backlog, and a required check that is red on `main-new` teaches people to use `--no-verify`. Record the promotion date, 24 Aug 2026, in the workflow file as a comment.
  - FND-02.4.d — Every job pins `runs-on: ubuntu-22.04` and `timeout-minutes: 20`. An unpinned runner is a Sprint 3 outage waiting to be scheduled by GitHub.

- **FND-02.5** — Prove the filters actually isolate the products
  - FND-02.5.a — Open four throwaway PRs, one touching only `helix/core/README.md`, one only `agentcore/src/frontend/README.md`, one only `shared/design-tokens/README.md`, one only `docs/README.md`.
  - FND-02.5.b — Assert the check sets: the Helix PR runs zero AgentCore jobs; the AgentCore PR runs zero Helix jobs; the `shared` PR runs both plus `db-conditions`; the docs PR runs only `secret-scan`. Screenshot each check list into the PR body of FND-02 and close the four.

**Acceptance criteria**
- `.github/` is at the repository root; `agentcore/.github` does not exist.
- `.github/workflows/` contains only workflows that pass on `main-new`; the other 26 are in `.github/workflows-archive/` with a README naming each.
- A pull request touching only `helix/**` triggers **zero** jobs whose name begins `agentcore-` or `lint-py-agentcore`.
- A pull request touching only `agentcore/**` triggers zero jobs whose name contains `helix` or `platform`.
- A pull request touching `shared/**` triggers both products' job sets and `db-conditions`.
- Every check in the FND-02.4.a table exists by that exact name and has run at least once, green, on `main-new`.
- `release-management-bump.yml` triggers on `main-new` and its `RELEASE_API_URL` secret resolves.
- No workflow references `src/frontend/tests`, a non-existent Dockerfile, PyPI publishing, or a HuggingFace Space.

**Smoke tests**

```bash
# 1 · Workflows are at the root and only intended ones are live
test -d .github/workflows && test ! -d agentcore/.github && echo "hoisted OK"
ls .github/workflows/*.yml | wc -l          # PASS: small single digit, not 31
ls .github/workflows-archive/*.yml | wc -l  # PASS: 26

# 2 · No live workflow references things that do not exist
grep -rn "src/frontend/tests\|factory_restart_space\|pypi\|huggingface" .github/workflows/ ; echo "exit=$?"
# PASS: no output, exit=1

# 3 · The path filter is valid YAML and every key is reachable
python -c "import yaml,sys; d=yaml.safe_load(open('.github/changes-filter.yaml')); print(len(d),'filters'); sys.exit(0 if len(d)>=14 else 1)"
# PASS: prints "16 filters" (or more) and exits 0

# 4 · Isolation, proved live (requires gh CLI, run once during FND-02.5)
gh pr checks <helix-only-pr>     --json name --jq '.[].name' | grep -c agentcore   # PASS: 0
gh pr checks <agentcore-only-pr> --json name --jq '.[].name' | grep -cE 'helix|platform'  # PASS: 0
gh pr checks <shared-only-pr>    --json name --jq '.[].name' | grep -c db-conditions       # PASS: 1

# 5 · Every required check exists by the exact protected name
gh api repos/dev-agentops/aimldevteam/branches/main-new/protection/required_status_checks \
  --jq '.contexts[]' | sort > /tmp/protected.txt
grep -c "db-conditions\|alembic-single-head\|agentcore-golden\|ports-collision" /tmp/protected.txt
# PASS: 4
```

**Done when** — a pull request that changes only Helix files shows no AgentCore check, a pull request that changes only AgentCore files shows no Helix check, and both show `db-conditions` and `secret-scan` green.

---

### FND-03A · Production database-role pre-flight — BLOCKING

| | |
|---|---|
| **Owner** | Aditya |
| **Sprint** | 0 · **raised Thu 30 Jul, answer required by Mon 3 Aug 17:00 IST** |
| **Effort** | 0.5 engineer-days |
| **Depends on** | none |
| **Blocks** | FND-03.4, and **every claim anywhere in this programme that the tenancy boundary between products is enforced** |
| **Screens** | backend only |
| **Tables** | none |

One query decides whether Condition 4 of the single-database design is true or merely intended. If AgentCore connects to production as the Azure Flexible Server administrator, it is a member of `azure_pg_admin`; an administrative account with `CREATEROLE` can grant itself membership of `helix_owner` and read everything in the database, and a `BYPASSRLS` or superuser account voids `FORCE ROW LEVEL SECURITY` on every `helix_` and `platform_` table **while every policy still appears to exist**. Under three databases this was survivable — an administrator on `agentcore` was still outside `helix`. Under one database it is not. The only checked-in evidence points the wrong way: `agentcore/scripts/keyvault_master.env:6` gives `postgresql+psycopg://postgres:***@localhost:5432/agentcore`, username **`postgres`**, which is a localhost value but is all the repository contains. This task is half a day of work and an unknown number of days of lead time, which is exactly why it is raised on day one.

**Subtasks**

- **FND-03A.1** — Obtain the answer
  - FND-03A.1.a — Raise the access request on **Thu 30 Jul, before 11:00 IST**, to the named AgentCore infrastructure owner. Ask for one read-only `psql` session against the production `agentcore` database, using the same credential the running application uses — not a DBA's own login, which would answer a different question.
  - FND-03A.1.b — Run exactly this, and paste the unedited output into the ticket:

```sql
SELECT r.rolname, r.rolsuper, r.rolbypassrls, r.rolcreaterole, r.rolcreatedb,
       pg_has_role(r.rolname, 'azure_pg_admin', 'member') AS is_azure_pg_admin
FROM pg_roles r WHERE r.rolname = current_user;
```

  - FND-03A.1.c — Run the ownership question in the same session, because it decides how large any remediation is:

```sql
SELECT tableowner, count(*) FROM pg_tables
WHERE schemaname = 'public' GROUP BY tableowner ORDER BY 2 DESC;

SELECT current_database(), version();
```

  - FND-03A.1.d — Run the two sizing questions in the same session while the door is open, because a second access request costs another day:

```sql
SHOW max_connections;
SELECT name, setting FROM pg_settings WHERE name IN ('max_connections','shared_buffers');
SELECT extname, extversion FROM pg_extension ORDER BY 1;
SELECT count(*) FROM pg_tables WHERE schemaname='public';   -- expect 69
```

- **FND-03A.2** — Rule on the result
  - FND-03A.2.a — **If `rolsuper = false` AND `rolbypassrls = false` AND `rolcreaterole = false` AND `is_azure_pg_admin = false`:** Condition 4 holds. Record the evidence, dated and named, at `docs/evidence/FND-03A-pg-roles.md`. FND-03.4 proceeds unmodified.
  - FND-03A.2.b — **If any of those four is true:** Condition 4 does **not** hold. Remediation is a named Sprint 1 task, not a Sprint 0 one, and it is specified here so nobody re-derives it: create `agentcore_app` as `LOGIN NOSUPERUSER NOBYPASSRLS NOCREATEROLE NOCREATEDB`; transfer ownership of the 69 existing tables to it; repoint the connection string in Key Vault (`agentcore-shared-postgres-url`); install the `ddl_command_end` event trigger of FND-03.4.5. Rollback is restoring the previous Key Vault secret value.
  - FND-03A.2.c — **Until FND-03A.2.a is recorded as true, no document, deck or status report produced by this programme may state that the tenancy boundary between products is enforced.** The permitted wording is: *"org-to-org isolation within a namespace is enforced and CI-tested; product-to-product isolation is a grant boundary whose precondition is unverified."* Circulate that sentence to whoever writes the client status report, on 30 July.

- **FND-03A.3** — Register the consequence in CI
  - FND-03A.3.a — Add `docs/evidence/FND-03A-pg-roles.md` as a file whose presence is asserted by the `db-conditions` job. Its absence prints a loud warning — not a failure, because the tests remain valid proof of intra-namespace isolation — reading: *"FND-03A unanswered. Tests 6, 7 and 8 pass while proving nothing about the boundary between products."*
  - FND-03A.3.b — That warning text is the one from 03 §8.1 and must be copied verbatim. A green suite must never be quotable as evidence of something it does not test.

**Acceptance criteria**
- The unedited output of the `pg_roles` query, from the production server, using the application's own credential, exists at `docs/evidence/FND-03A-pg-roles.md` with the date and the name of the person who ran it.
- The table-owner distribution, `max_connections`, the installed extension list and the `public` table count are recorded in the same file.
- A written ruling — Condition 4 holds, or Condition 4 does not hold and remediation R is a Sprint 1 task with owner O — is appended to that file.
- If Condition 4 does not hold, a Sprint 1 task exists with an owner and the four remediation steps of FND-03A.2.b.
- The `db-conditions` job prints the caveat warning when the evidence file is absent.

**Smoke tests**

```bash
# The evidence exists and contains a ruling
test -f docs/evidence/FND-03A-pg-roles.md && \
grep -qE "rolsuper|rolbypassrls" docs/evidence/FND-03A-pg-roles.md && \
grep -qE "RULING:" docs/evidence/FND-03A-pg-roles.md && echo "FND-03A recorded"
# PASS: prints "FND-03A recorded"

# The CI caveat fires when it should
mv docs/evidence/FND-03A-pg-roles.md /tmp/ && \
  pytest platform/backend/tests/test_db_conditions.py -k caveat -s 2>&1 | grep -q "proving nothing" \
  && echo "caveat OK" ; mv /tmp/FND-03A-pg-roles.md docs/evidence/
# PASS: prints "caveat OK"
```

**Done when** — a project manager can open one file, read the name of the role AgentCore connects as in production, and read a one-line ruling on whether the product-to-product tenancy boundary is enforced or merely intended.

---

### FND-03 · Database foundation — one database, three lineages, four conditions

| | |
|---|---|
| **Owner** | Aditya (4.5 d) with Ather (1.5 d, CI test authoring) |
| **Sprint** | 0 · Thu 30 Jul – Fri 7 Aug 2026 |
| **Effort** | 6.0 engineer-days |
| **Depends on** | FND-01 (the tree), FND-03A (the ruling) |
| **Blocks** | every Sprint 1 task in the platform, Helix and governance tracks |
| **Screens** | backend only |
| **Tables** | creates `alembic_version_platform`, `alembic_version_helix`, and the test fixtures `platform_probe` / `helix_probe`; creates roles `platform_owner`, `platform_app_rw`, `platform_secrets`, `platform_app_ro`, `helix_owner`, `helix_app_rw`, `helix_app_secrets`, `helix_app_ro`, `agentcore_app`; creates functions `platform_current_org()`, `helix_current_org()`, `platform_apply_tenancy()`, `helix_apply_tenancy()`, `platform_reconcile_grants()`, `helix_reconcile_grants()`, `agentcore_reconcile_grants()`, `guard_namespace_ownership()`. **Creates no business table.** |

There is **one** PostgreSQL database: the existing production database named `agentcore` on the existing Azure Flexible Server. Namespacing is by table-name prefix inside `public`. AgentCore keeps its 69 existing unprefixed names and is not renamed; the control plane takes `platform_`; Helix takes `helix_`. Four conditions make that safe, all four are mandatory, all four are CI-tested, and **any one of them missing is a production incident rather than a code-review comment**. They land in Sprint 0 because they must exist *before the tables they guard exist* — a test written after the thing it guards is a test written to pass. This task creates no business table at all. It creates the machinery, the roles, the filters and the tests, and it proves the whole thing by restarting AgentCore against a database that now contains foreign tables and watching it boot.

The order inside this task is not negotiable. **FND-03.1 ships alone, first, and soaks**, because it is a pure no-op today and the single lowest-risk highest-value change in the programme — and because without it, the first `helix_` table to exist halts AgentCore's production startup with `RuntimeError("There's a mismatch between the models and the database.")`.

**Subtasks**

- **FND-03.1** — AgentCore's `include_object` deny-list, shipped alone and soaked
  - FND-03.1.a — Edit `agentcore/src/backend/base/agentcore/alembic/env.py`. Verified today: it sets no `include_object` and no `include_schemas`, so autogenerate is symmetric and `command.check()` — called at `services/database/service.py:284`, `:301` and `:360` — raises on any table present in the database and absent from `SQLModel.metadata`. Add:

```python
# agentcore/src/backend/base/agentcore/alembic/env.py
# A DENY-list, deliberately: AgentCore's table set is open and unprefixed, so every
# future AgentCore table is covered with no filter edit, ever.
_FOREIGN_PREFIXES = ("helix_", "platform_")
_FOREIGN_VERSION_TABLES = {"alembic_version_platform", "alembic_version_helix"}


def agentcore_include_object(obj, name, type_, reflected, compare_to):
    # Tables, and anything hanging off a table, belonging to another product.
    target = name if type_ == "table" else getattr(getattr(obj, "table", None), "name", "")
    if target in _FOREIGN_VERSION_TABLES:
        return False
    if target.startswith(_FOREIGN_PREFIXES):
        return False
    return name not in LEGACY_RETAINED_OBJECTS or type_ != "table"
```

  - FND-03.1.b — Pass it in **both** places the file configures a context: `run_migrations_offline()` (~line 62) and `_do_run_migrations()` (~line 87). **A filter installed in only one of them is a filter that works until somebody runs offline mode.** Add an inline comment saying so, at both sites.
  - FND-03.1.c — Do **not** change `pg_advisory_xact_lock(112233)` at `env.py:95` or `SET LOCAL lock_timeout = '60s'` at `env.py:94`. Both are verified and both are load-bearing. Add a comment above line 95: `# lock id 112233 is AgentCore's; platform=770311, helix=880412. Under one database these share one keyspace. Do not change.`
  - FND-03.1.d — Ship this as **its own pull request, containing nothing else**, merged and deployed before FND-03.2 begins. It is a pure no-op while no foreign table exists — nothing in the database starts with either prefix today — so it carries no behavioural risk at all.
  - FND-03.1.e — **State the pairing every time, because a reader who implements this and believes they are covered is wrong.** `include_object` is an Alembic hook and has **no effect on `create_all`**, which `services/database/utils.py:23-25` calls *before* migrations run. The only defence on that path is Condition 3. Put that sentence in the PR description, not only in this plan.
  - FND-03.1.f — Soak: a minimum of **two working days** in production with no schema-related error in the AgentCore logs, before FND-03.4 creates any prefixed object the production database can see. In Sprint 0 the soak runs on local and pre-production; the production soak begins the day the PR deploys and is tracked into Sprint 1.

- **FND-03.2** — The three version tables (Condition 1)
  - FND-03.2.a — Configure the lineages exactly as follows. AgentCore's is the Alembic default and **that is the point — AgentCore needs no code change for this condition at all.**

| Lineage | Script location | Version table | `version_table_schema` | `target_metadata` | `include_object` | Advisory lock | `lock_timeout` | Migration role |
|---|---|---|---|---|---|---|---|---|
| AgentCore | `agentcore/src/backend/base/agentcore/alembic` | `alembic_version` | `public` | `sqlmodel.SQLModel.metadata` | **deny** `helix_`, `platform_`, foreign version tables | `112233` *(verified `env.py:95`)* | `60s` *(verified `env.py:94`)* | `agentcore_app` |
| Platform | `platform/backend/alembic` | `alembic_version_platform` | `public` | `platform_metadata` | **allow** `platform_` only | `770311` | `60s` | `platform_owner` |
| Helix | `helix/core/alembic` | `alembic_version_helix` | `public` | `helix_metadata` | **allow** `helix_` only | `880412` *(proposed — see Open questions)* | `60s` | `helix_owner` |

  - FND-03.2.b — Write `platform/backend/alembic/env.py`. The configure call, in full:

```python
# platform/backend/alembic/env.py
from platform_backend.app.db.base import platform_metadata


def platform_include_object(obj, name, type_, reflected, compare_to):
    target = name if type_ == "table" else getattr(getattr(obj, "table", None), "name", "")
    return target.startswith("platform_")


def _do_run_migrations(connection):
    connection.execute(text("SET LOCAL lock_timeout = '60s';"))
    connection.execute(text("SELECT pg_advisory_xact_lock(770311);"))
    context.configure(
        connection=connection,
        target_metadata=platform_metadata,
        version_table="alembic_version_platform",
        version_table_schema="public",
        include_object=platform_include_object,
        include_schemas=False,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()
```

  - FND-03.2.c — Write `helix/core/alembic/env.py` identically, substituting `helix_metadata`, `alembic_version_helix`, `helix_include_object` and `pg_advisory_xact_lock(880412)`:

```python
# helix/core/alembic/env.py
def helix_include_object(obj, name, type_, reflected, compare_to):
    target = name if type_ == "table" else getattr(getattr(obj, "table", None), "name", "")
    return target.startswith("helix_")
```

  - FND-03.2.d — Set `version_table_schema="public"` **explicitly** in all three, so a future `search_path` change cannot silently relocate a version table.
  - FND-03.2.e — Record why Condition 1 is non-negotiable, as a comment at the top of each `env.py`. `services/database/service.py` (~lines 326–350) opens a raw synchronous connection on every boot, reads every row of `alembic_version`, and **`DELETE`s any `version_num` not present in AgentCore's own `ScriptDirectory`**, committing immediately (verified). `services/database/utils.py:53` executes **`DROP TABLE alembic_version`** outright as an error-recovery path when the exception text contains `overlaps with other requested revisions` or `Can't locate revision identified by` (verified). Both statements name `alembic_version` as a literal; with separate version tables both remain correct, untouched.
  - FND-03.2.f — Author the baseline revision in each new lineage. Both are **empty of business tables** in Sprint 0: `platform/backend/alembic/versions/0001_platform_baseline.py` creates the six extensions and calls `platform_reconcile_grants()`; `helix/core/alembic/versions/0001_helix_baseline.py` does the same for Helix. Their purpose is to establish the version table, the lock id, the filter and the grant-reconciliation footer as the shape every later revision copies.
  - FND-03.2.g — **Programme rule, written into both baseline files as a comment and enforced at review:** *every migration in every lineage calls its own `<product>_reconcile_grants()` as its final step.* Grants are part of the migration, never a runbook step.

- **FND-03.3** — Separate `MetaData()` in separate processes (Condition 3)
  - FND-03.3.a — Write `helix/core/db/base.py`:

```python
# helix/core/db/base.py
from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

helix_metadata = MetaData(naming_convention={
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
})


class HelixBase(DeclarativeBase):
    metadata = helix_metadata
```

  - FND-03.3.b — Write `platform/backend/app/db/base.py` identically, declaring `platform_metadata` and `PlatformBase`.
  - FND-03.3.c — **`sqlmodel` is forbidden as a dependency of both packages — absent from `pyproject.toml`, not merely unimported.** `SQLModel.metadata` is a process-global registry and `_create_db_and_tables` (`services/database/service.py:418`) iterates all of it via `SQLModel.metadata.create_all`. A Helix model that touched it would be created by an AgentCore boot.
  - FND-03.3.d — Add a `pyproject.toml` comment in both packages: `# sqlmodel is FORBIDDEN here. Condition 3, 07 §6.2a. CI: test_no_sqlmodel_in_helix_or_platform.`
  - FND-03.3.e — Separate processes are already the shape of the plan and must stay so: AgentCore 7860, platform 8007, Helix 8100–8104, distinct containers, distinct database logins.

- **FND-03.4** — Roles, revokes, reconcilers and the namespace event trigger (Condition 4)
  - FND-03.4.a — Create the nine roles. The two owners are `NOLOGIN NOBYPASSRLS` and run migrations only; the application roles are non-owning and `NOBYPASSRLS`; nothing is `SUPERUSER` and nothing is `CREATEROLE`.

```sql
-- shared/db-conventions/sql/010_roles.sql  — idempotent, safe to re-run
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='platform_owner')    THEN CREATE ROLE platform_owner    NOLOGIN NOBYPASSRLS; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='platform_app_rw')   THEN CREATE ROLE platform_app_rw   LOGIN   NOBYPASSRLS; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='platform_secrets')  THEN CREATE ROLE platform_secrets  LOGIN   NOBYPASSRLS; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='platform_app_ro')   THEN CREATE ROLE platform_app_ro   LOGIN   NOBYPASSRLS; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='helix_owner')       THEN CREATE ROLE helix_owner       NOLOGIN NOBYPASSRLS; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='helix_app_rw')      THEN CREATE ROLE helix_app_rw      LOGIN   NOBYPASSRLS; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='helix_app_secrets') THEN CREATE ROLE helix_app_secrets LOGIN   NOBYPASSRLS; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='helix_app_ro')      THEN CREATE ROLE helix_app_ro      LOGIN   NOBYPASSRLS; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='agentcore_app')     THEN CREATE ROLE agentcore_app     LOGIN   NOBYPASSRLS; END IF;
END $$;
```

  - FND-03.4.b — Run the revokes. `REVOKE CREATE ON SCHEMA public FROM PUBLIC` is **mandatory and easily forgotten** on clusters upgraded in place from pre-15.

```sql
-- shared/db-conventions/sql/020_revokes.sql
REVOKE CREATE ON SCHEMA public FROM PUBLIC;

REVOKE ALL ON ALL TABLES IN SCHEMA public
  FROM helix_app_rw, helix_app_ro, helix_app_secrets,
       platform_app_rw, platform_app_ro, platform_secrets,
       agentcore_app;
```

  - FND-03.4.c — Install the two prefix reconcilers.

```sql
-- shared/db-conventions/sql/030_reconcilers.sql
CREATE OR REPLACE FUNCTION platform_reconcile_grants() RETURNS void
LANGUAGE plpgsql AS $$
DECLARE t text;
BEGIN
  FOR t IN SELECT tablename FROM pg_tables
           WHERE schemaname='public' AND tablename LIKE 'platform\_%'
  LOOP
    EXECUTE format('GRANT SELECT, INSERT, UPDATE, DELETE ON public.%I TO platform_app_rw', t);
    EXECUTE format('GRANT SELECT ON public.%I TO platform_app_ro', t);
  END LOOP;
END $$;

CREATE OR REPLACE FUNCTION helix_reconcile_grants() RETURNS void
LANGUAGE plpgsql AS $$
DECLARE t text;
BEGIN
  FOR t IN SELECT tablename FROM pg_tables
           WHERE schemaname='public' AND tablename LIKE 'helix\_%'
  LOOP
    EXECUTE format('GRANT SELECT, INSERT, UPDATE, DELETE ON public.%I TO helix_app_rw', t);
    EXECUTE format('GRANT SELECT ON public.%I TO helix_app_ro', t);
  END LOOP;
END $$;
```

  - FND-03.4.d — `agentcore_reconcile_grants()` iterates a **checked-in explicit table list** at `shared/db-conventions/agentcore_tables.txt`, **not** `pg_tables`, because "everything unprefixed" would sweep in anything an operator left behind. Generate that list once, from a production restore: `SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename NOT LIKE 'platform\_%' AND tablename NOT LIKE 'helix\_%' AND tablename NOT LIKE 'alembic\_version%' ORDER BY 1` — expect **69 rows** (verified count today). This is the same list that later replaces `hard_delete.py`'s runtime metadata scan.
  - FND-03.4.e — Add default privileges, which are per-grantor and therefore exact, and state in the same file why the reconciler still exists beside them: `ALTER DEFAULT PRIVILEGES` does **not** apply retroactively.

```sql
ALTER DEFAULT PRIVILEGES FOR ROLE helix_owner IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO helix_app_rw;
ALTER DEFAULT PRIVILEGES FOR ROLE helix_owner IN SCHEMA public
  GRANT SELECT ON TABLES TO helix_app_ro;
ALTER DEFAULT PRIVILEGES FOR ROLE platform_owner IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO platform_app_rw;
ALTER DEFAULT PRIVILEGES FOR ROLE platform_owner IN SCHEMA public
  GRANT SELECT ON TABLES TO platform_app_ro;
```

  - FND-03.4.f — Install the namespace-ownership event trigger. **Be precise about what it enforces: namespace *ownership*, not *reads*.** It stops the wrong role creating a prefixed table. It does not stop a privileged account reading one.

```sql
-- shared/db-conventions/sql/040_namespace_guard.sql
CREATE OR REPLACE FUNCTION guard_namespace_ownership() RETURNS event_trigger
LANGUAGE plpgsql AS $$
DECLARE o record;
BEGIN
  FOR o IN SELECT * FROM pg_event_trigger_ddl_commands() WHERE object_type='table' LOOP
    IF (o.object_identity LIKE 'public.helix\_%'    AND current_user <> 'helix_owner')
    OR (o.object_identity LIKE 'public.platform\_%' AND current_user <> 'platform_owner') THEN
      RAISE EXCEPTION 'role % may not create %', current_user, o.object_identity
        USING ERRCODE = '42501';
    END IF;
  END LOOP;
END $$;

CREATE EVENT TRIGGER trg_guard_namespace ON ddl_command_end
  WHEN TAG IN ('CREATE TABLE') EXECUTE FUNCTION guard_namespace_ownership();
```

  - FND-03.4.g — Write the fail-closed accessors and the tenancy appliers into `shared/db-conventions/sql/050_tenancy.sql`, one pair per namespace. `platform_current_org()` **raises rather than returning NULL**, because a custom GUC that has ever been set in a backend retains an **empty-string** reset value, and on a pooled backend that is the steady state rather than the edge case:

```sql
CREATE OR REPLACE FUNCTION platform_current_org() RETURNS uuid
LANGUAGE plpgsql STABLE PARALLEL SAFE AS $$
DECLARE v text := current_setting('app.org_id', true);
BEGIN
  IF v IS NULL OR v = '' THEN
    RAISE EXCEPTION 'tenant context not set' USING ERRCODE = '28000';
  END IF;
  RETURN v::uuid;
END $$;

CREATE OR REPLACE FUNCTION platform_apply_tenancy(p_table regclass) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
  EXECUTE format('ALTER TABLE %s ENABLE ROW LEVEL SECURITY', p_table);
  -- FORCE is mandatory: without it PostgreSQL exempts the table OWNER from its own
  -- policies, so an application connecting as owner has no isolation at all while
  -- appearing fully configured.
  EXECUTE format('ALTER TABLE %s FORCE  ROW LEVEL SECURITY', p_table);
  EXECUTE format($f$
    CREATE POLICY tenant_isolation ON %s TO platform_app_rw, platform_secrets, platform_app_ro
      USING      (org_id = platform_current_org())
      WITH CHECK (org_id = platform_current_org())
  $f$, p_table);
  EXECUTE format('GRANT SELECT, INSERT, UPDATE, DELETE ON %s TO platform_app_rw', p_table);
  EXECUTE format('GRANT SELECT ON %s TO platform_app_ro', p_table);
END $$;
```

  `helix_current_org()` and `helix_apply_tenancy()` are identical with the `helix_` role set. The prefix rule reaches functions, types, domains and enums as well as tables, because `public` is one namespace for all of them.
  - FND-03.4.h — **Say what the reconciler is and is not, in the file header and in the PR body.** It converts *"somebody must remember to write the GRANT"* into *"the migration writes it, and CI fails if it did not"*. That is an honest improvement on discipline. **It does not stop a privileged account reading across the boundary, and it does not make the boundary structural.**

- **FND-03.5** — The four CI tests that prove each condition holds *(Ather, paired with Aditya)*
  - FND-03.5.a — All four live at `platform/backend/tests/test_db_conditions.py`, run by the `db-conditions` required check of FND-02.4 against a scratch PostgreSQL 16 container. **They land before the things they guard exist.**
  - FND-03.5.b — **Condition 1 — separate version tables:**

```python
# platform/backend/tests/test_db_conditions.py
import ast, pathlib, re, subprocess
import pytest
from sqlalchemy import create_engine, text

REPO = pathlib.Path(__file__).resolve().parents[3]
ENVS = {
    "agentcore": REPO / "agentcore/src/backend/base/agentcore/alembic/env.py",
    "platform":  REPO / "platform/backend/alembic/env.py",
    "helix":     REPO / "helix/core/alembic/env.py",
}
EXPECTED_VERSION_TABLES = {
    "agentcore": None,                       # Alembic default, deliberately unset
    "platform":  "alembic_version_platform",
    "helix":     "alembic_version_helix",
}


def _version_table_kwarg(path):
    """Parse env.py and return the literal passed as version_table=, or None."""
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call):
            for kw in node.keywords or []:
                if kw.arg == "version_table" and isinstance(kw.value, ast.Constant):
                    found.add(kw.value.value)
    assert len(found) <= 1, f"{path} sets version_table more than one way: {found}"
    return found.pop() if found else None


def test_version_tables_are_distinct():
    actual = {k: _version_table_kwarg(p) for k, p in ENVS.items()}
    assert actual == EXPECTED_VERSION_TABLES, actual
    named = [v for v in actual.values() if v]
    assert len(set(named)) == len(named), "two lineages share a version table"


def test_exactly_three_version_tables_after_upgrade(scratch_db_url):
    for lineage in ("agentcore", "platform", "helix"):
        subprocess.run(["alembic", "-c", str(_ini(lineage)), "upgrade", "head"],
                       check=True, env={**_env(), "DATABASE_URL": scratch_db_url})
    with create_engine(scratch_db_url).connect() as c:
        rows = {r[0] for r in c.execute(text(
            "SELECT tablename FROM pg_tables "
            "WHERE schemaname='public' AND tablename LIKE 'alembic\\_version%'"))}
    assert rows == {"alembic_version", "alembic_version_platform", "alembic_version_helix"}, rows


def test_advisory_lock_ids_are_distinct():
    """Under ONE database the three lock ids share one keyspace and must differ."""
    ids = {}
    for name, path in ENVS.items():
        found = {int(m) for m in re.findall(r"pg_advisory_xact_lock\((\d+)\)",
                                            path.read_text(encoding="utf-8"))}
        assert len(found) == 1, f"{name}: expected exactly one lock id, got {found}"
        ids[name] = found.pop()
    assert ids["agentcore"] == 112233, "verified at env.py:95 — do not change it"
    assert ids["platform"] == 770311
    assert ids["helix"] == 880412
    assert len(set(ids.values())) == 3, ids
```

  - FND-03.5.c — **Condition 2 — `include_object` in all three files, and both of its failure modes.** The loud one is AgentCore refusing to boot. The quiet one is an autogenerated `drop_table`, and the second test below is the most valuable assertion in the file, because the quiet failure reaches production only if a human does not read a generated script.

```python
def test_agentcore_boots_with_foreign_tables(scratch_db_url):
    """THE LOUD FAILURE. With foreign tables present, command.check() must not raise."""
    from alembic import command
    from alembic.config import Config
    cfg = Config(str(_ini("agentcore")))
    cfg.set_main_option("sqlalchemy.url", scratch_db_url)
    command.upgrade(cfg, "heads")
    with create_engine(scratch_db_url).begin() as c:
        c.execute(text("CREATE TABLE helix_probe (id uuid PRIMARY KEY, org_id uuid NOT NULL)"))
        c.execute(text("CREATE TABLE platform_probe (id uuid PRIMARY KEY, org_id uuid NOT NULL)"))
        c.execute(text("CREATE TABLE alembic_version_helix (version_num varchar(32) NOT NULL)"))
        c.execute(text("CREATE TABLE alembic_version_platform (version_num varchar(32) NOT NULL)"))
    command.check(cfg)          # must NOT raise. If it does, production will not start.


def test_include_object_installed_at_both_configure_sites():
    """A filter installed at only one site works until somebody runs offline mode."""
    src = ENVS["agentcore"].read_text(encoding="utf-8")
    assert src.count("include_object=agentcore_include_object") == 2, (
        "AgentCore's env.py configures run_migrations_offline() and _do_run_migrations() "
        "separately; the filter must be passed in BOTH.")
    for name in ("platform", "helix"):
        assert f"include_object={name}_include_object" in ENVS[name].read_text(encoding="utf-8")


@pytest.mark.parametrize("lineage,own_prefix", [
    ("agentcore", None), ("platform", "platform_"), ("helix", "helix_")])
def test_autogenerate_emits_no_foreign_drop(scratch_db_url, tmp_path, lineage, own_prefix):
    """THE QUIET FAILURE. The most valuable assertion in this file."""
    from alembic import command
    from alembic.config import Config
    cfg = Config(str(_ini(lineage)))
    cfg.set_main_option("sqlalchemy.url", scratch_db_url)
    cfg.set_main_option("version_locations", str(tmp_path))
    command.revision(cfg, message="probe", autogenerate=True)
    for script in tmp_path.glob("*.py"):
        for line in script.read_text(encoding="utf-8").splitlines():
            if "drop_table" not in line:
                continue
            named = line.split("drop_table(")[1].split(")")[0].strip("\"' ")
            if own_prefix is None:                       # AgentCore: deny-list polarity
                assert not named.startswith(("helix_", "platform_", "alembic_version_")), line
            else:                                        # allow-list polarity
                assert named.startswith(own_prefix), line
```

  - FND-03.5.d — **Condition 3 — separate `MetaData()`, `sqlmodel` forbidden:**

```python
def test_metadata_registries_are_disjoint():
    """Import all three model packages in ONE interpreter and prove they never mix."""
    import sqlmodel
    from platform_backend.app.db import base as pbase
    from helix_core.db import base as hbase
    import agentcore.services.database.models  # noqa: F401  populates SQLModel.metadata

    ac = set(sqlmodel.SQLModel.metadata.tables)
    pl = set(pbase.platform_metadata.tables)
    hx = set(hbase.helix_metadata.tables)

    assert ac.isdisjoint(pl) and ac.isdisjoint(hx) and pl.isdisjoint(hx)
    assert all(t.startswith("platform_") for t in pl), sorted(t for t in pl if not t.startswith("platform_"))
    assert all(t.startswith("helix_") for t in hx), sorted(t for t in hx if not t.startswith("helix_"))
    assert not any(t.startswith(("platform_", "helix_")) for t in ac), \
        "an AgentCore model has claimed a foreign prefix"


def test_no_sqlmodel_in_helix_or_platform():
    """sqlmodel must be ABSENT from the dependency tree, not merely unimported."""
    import tomllib
    for pkg in ("platform/backend", "helix/core"):
        meta = tomllib.loads((REPO / pkg / "pyproject.toml").read_text(encoding="utf-8"))
        deps = " ".join(meta["project"].get("dependencies", []))
        assert "sqlmodel" not in deps, f"{pkg}/pyproject.toml declares sqlmodel"
        out = subprocess.run(["uv", "pip", "list", "--format=freeze"], cwd=REPO / pkg,
                             capture_output=True, text=True).stdout
        assert "sqlmodel" not in out.lower(), f"{pkg} resolves sqlmodel transitively"
    hits = subprocess.run(
        ["grep", "-rInE", r"from sqlmodel|import sqlmodel|SQLModel\.metadata",
         str(REPO / "platform"), str(REPO / "helix")],
        capture_output=True, text=True).stdout
    assert hits == "", f"sqlmodel referenced in platform/ or helix/:\n{hits}"
```

  - FND-03.5.e — **Condition 4 — per-product grants, with the FND-03A caveat printed rather than swallowed:**

```python
NAMESPACE_OF = {
    "platform_app_rw": "platform_", "platform_app_ro": "platform_", "platform_secrets": "platform_",
    "helix_app_rw": "helix_", "helix_app_ro": "helix_", "helix_app_secrets": "helix_",
}
READ_ALLOWLIST = set(          # the per-product L2 SELECT allow-list, checked in
    (REPO / "shared/db-conventions/l2_read_allowlist.txt").read_text().split())


def test_grants_are_namespace_exclusive(seeded_db_url):
    with create_engine(seeded_db_url).connect() as c:
        rows = c.execute(text("""
            SELECT grantee, table_name, privilege_type
            FROM information_schema.role_table_grants
            WHERE table_schema = 'public' AND grantee = ANY(:roles)
        """), {"roles": list(NAMESPACE_OF)}).fetchall()
    offenders = [r for r in rows
                 if not r.table_name.startswith(NAMESPACE_OF[r.grantee])
                 and f"{r.grantee}:{r.table_name}" not in READ_ALLOWLIST]
    assert offenders == [], offenders
    for r in rows:                        # nothing on the read allow-list may hold a write
        if f"{r.grantee}:{r.table_name}" in READ_ALLOWLIST:
            assert r.privilege_type == "SELECT", (r.grantee, r.table_name, r.privilege_type)


def test_no_role_is_privileged(seeded_db_url):
    with create_engine(seeded_db_url).connect() as c:
        rows = c.execute(text("""
            SELECT rolname FROM pg_roles
            WHERE (rolsuper OR rolbypassrls OR rolcreaterole)
              AND rolname IN ('platform_owner','platform_app_rw','platform_secrets',
                              'platform_app_ro','helix_owner','helix_app_rw',
                              'helix_app_secrets','helix_app_ro','agentcore_app')
        """)).fetchall()
    assert rows == [], rows


def test_force_rls_on_every_tenant_table(seeded_db_url):
    with create_engine(seeded_db_url).connect() as c:
        rows = c.execute(text(r"""
            SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity,
                   EXISTS (SELECT 1 FROM pg_policy p
                           WHERE p.polrelid = c.oid AND p.polname = 'tenant_isolation') AS has_policy
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            JOIN pg_attribute a ON a.attrelid = c.oid AND a.attname='org_id' AND NOT a.attisdropped
            WHERE n.nspname='public' AND c.relkind IN ('r','p')
              AND (c.relname LIKE 'helix\_%' OR c.relname LIKE 'platform\_%')
        """)).fetchall()
    bad = [r for r in rows if not (r.relrowsecurity and r.relforcerowsecurity and r.has_policy)]
    assert bad == [], bad


def test_fnd_03a_caveat_is_visible(capsys):
    """A green suite must never be quotable as evidence of something it does not test."""
    if not (REPO / "docs/evidence/FND-03A-pg-roles.md").exists():
        print("WARNING: FND-03A unanswered. Tests 6, 7 and 8 pass while proving nothing "
              "about the boundary between products.")
    assert True   # informational by design; never fails the build
```

  - FND-03.5.f — Register the remaining five tests of 03 §8.1 — `test_no_foreign_data_wrapper`, the prefix-conformance check, the CI-view liveness check, the two-org fixture and the pooled-connection GUC check — as **named Sprint 1 GOV-track tasks**, so they are not lost. Four of the five need business tables to assert against and cannot be written honestly in Sprint 0.

- **FND-03.6** — Prove it against a live AgentCore
  - FND-03.6.a — Stand up a scratch PostgreSQL 16 with `pgcrypto`, `citext`, `ltree`, `vector`, `btree_gin`, `pg_trgm`. Migrate AgentCore's 188 revisions into it.
  - FND-03.6.b — Run the platform and Helix baselines into the same database. Confirm three `alembic_version%` tables.
  - FND-03.6.c — **Restart AgentCore against that database and confirm it boots.** That restart is the first live evidence Condition 2 holds and is a mandatory step of this task, not an afterthought.
  - FND-03.6.d — Confirm the revert path: `DROP TABLE platform_probe, helix_probe; DROP TABLE alembic_version_platform, alembic_version_helix;` leaves AgentCore unaffected in either direction. That symmetry is the point.

**Acceptance criteria**
- `agentcore/.../alembic/env.py` defines `agentcore_include_object` and passes it at **both** configure sites; the change shipped as its own pull request with no other content.
- `pg_advisory_xact_lock(112233)` and `lock_timeout = '60s'` in AgentCore's `env.py` are byte-identical to their pre-task values.
- Three `env.py` files declare three distinct `version_table` values, with AgentCore's left at the Alembic default; all three set `version_table_schema="public"` explicitly.
- Three distinct advisory lock ids: 112233 / 770311 / 880412.
- `platform_metadata` and `helix_metadata` exist on `DeclarativeBase` subclasses; neither package declares or resolves `sqlmodel`; `grep -rE "from sqlmodel|SQLModel\.metadata" platform/ helix/` returns nothing.
- Nine roles exist; none is `SUPERUSER`, `BYPASSRLS` or `CREATEROLE`.
- `REVOKE CREATE ON SCHEMA public FROM PUBLIC` has been executed.
- Three reconciler functions exist; `agentcore_reconcile_grants()` reads a checked-in 69-row list and never `pg_tables`.
- Both baseline revisions call their own reconciler as their final step.
- `trg_guard_namespace` exists and refuses `CREATE TABLE helix_x` from any role other than `helix_owner`.
- All four condition tests are green in the `db-conditions` required check.
- **AgentCore boots against a database containing `helix_probe`, `platform_probe`, `alembic_version_helix` and `alembic_version_platform`.**

**Smoke tests**

```bash
# 1 · The four conditions
pytest platform/backend/tests/test_db_conditions.py -v
# PASS: every test green. A failure in test_agentcore_boots_with_foreign_tables means
#       production will refuse to start the moment a helix_ table exists. Stop everything.

# 2 · Three version tables, three lock ids
psql "$SCRATCH_DB" -c "SELECT tablename FROM pg_tables WHERE schemaname='public' AND tablename LIKE 'alembic\_version%' ORDER BY 1;"
# PASS: exactly alembic_version | alembic_version_helix | alembic_version_platform
grep -rn "pg_advisory_xact_lock" agentcore/src/backend/base/agentcore/alembic/env.py \
  platform/backend/alembic/env.py helix/core/alembic/env.py
# PASS: 112233, 770311, 880412 — one each, three distinct

# 3 · No privileged application role
psql "$SCRATCH_DB" -c "SELECT rolname FROM pg_roles WHERE (rolsuper OR rolbypassrls OR rolcreaterole) AND (rolname LIKE 'platform\_%' OR rolname LIKE 'helix\_%' OR rolname = 'agentcore_app');"
# PASS: 0 rows

# 4 · The namespace guard actually refuses
psql "$SCRATCH_DB" -U agentcore_app -c "CREATE TABLE helix_sneaky(id int);"
# PASS: ERROR: role agentcore_app may not create public.helix_sneaky  (SQLSTATE 42501)

# 5 · Exactly one head per lineage
for L in agentcore platform helix; do echo -n "$L: "; alembic -c "$(./scripts/alembic_ini.sh $L)" heads | wc -l; done
# PASS: 1, 1, 1

# 6 · AgentCore boots with foreign tables present — THE criterion
psql "$SCRATCH_DB" -c "CREATE TABLE helix_probe(id uuid PRIMARY KEY, org_id uuid NOT NULL);
                       CREATE TABLE platform_probe(id uuid PRIMARY KEY, org_id uuid NOT NULL);
                       CREATE TABLE alembic_version_helix(version_num varchar(32));"
cd agentcore/src/backend/base/agentcore && DATABASE_URL="$SCRATCH_DB" python -c \
  "import asyncio; from agentcore.services.database.utils import initialize_database; asyncio.run(initialize_database())"
# PASS: exits 0.
# FAIL looks like: RuntimeError: There's a mismatch between the models and the database.
```

**Done when** — AgentCore starts successfully against a database that contains Helix and platform tables and both foreign version tables, all four condition tests are green in CI, and `SELECT rolname FROM pg_roles WHERE rolsuper OR rolbypassrls` names no application role.

---

### FND-04 · The `/platform/v1` contract, first — with a mock server

| | |
|---|---|
| **Owner** | Pranjal (2.5 d) with Aditya (1.5 d, auth and approvals shapes) |
| **Sprint** | 0 · Thu 30 Jul – Fri 7 Aug 2026 |
| **Effort** | 4.0 engineer-days |
| **Depends on** | none — deliberately. Nothing may gate this. |
| **Blocks** | **every parallel track in Sprint 1.** Aditya's platform build, Aman's graph and Atlas, Basu's Connect, Pranjal's ontology and Catalogue Hub, and both new frontends |
| **Screens** | backend only (but every screen in groups A, B, C, J and M reads it) |
| **Tables** | none |

**This is the unlock for all parallelism and it is the single most valuable four days in Sprint 0.** From Monday 10 August, four developers write code that calls the Platform Control Plane. The control plane will not exist until the end of Sprint 1. Without a frozen contract and a running mock, those four either wait, or invent four incompatible client shapes that have to be reconciled in Sprint 2 at a cost far exceeding the four days spent here. With the contract frozen and Prism answering on port 8007, they code against a real HTTP surface with real response shapes and real error codes from day one, and the integration in Sprint 2 is a configuration change rather than a rewrite.

The contract is **additive-only within a major version**. Every response carries `X-Platform-Contract: 1`. The frozen OpenAPI document is committed as `platform/backend/contract.lock.json` and diffed in CI, so a breaking change cannot merge silently.

**Subtasks**

- **FND-04.1** — Cross-cutting conventions, settled before any path is written
  - FND-04.1.a — Base path `/platform/v1`. Colon-suffixed paths are **actions, not resources** — `POST /connections/{id}:broker`, `POST /model-endpoints/{id}:decommission`.
  - FND-04.1.b — The error envelope is the same object on every non-2xx, always. **Never a bare 500, never a silent empty list.**

```jsonc
{ "error": {
    "code":           "forbidden",              // machine-stable, from the enum below
    "reason_code":    "binding_scope_mismatch", // narrower, per-endpoint, documented
    "message":        "Human-readable. Never contains a secret, a token or SQL.",
    "retry_after_s":  null,                     // integer on 429 and 503, else null
    "correlation_id": "01J8…"                   // echoes X-Correlation-Id, always present
} }
```

  - FND-04.1.c — The `code` enum, closed: `bad_request`, `unauthenticated`, `forbidden`, `not_found`, `conflict`, `precondition_failed`, `unprocessable`, `rate_limited`, `control_plane_unavailable`, `internal`. **A valid-but-foreign id returns `not_found`, never `forbidden`** — existence never leaks — and it must return within a bounded time delta of a genuinely nonexistent id.
  - FND-04.1.d — Collection GETs take `?limit=&cursor=&updated_since=`, return an `ETag`, and honour `If-None-Match` with `304`. Cursors are opaque base64 and are never a row offset.
  - FND-04.1.e — Every mutation requires an `Idempotency-Key` header. A replay within 24 hours returns the original response with `Idempotency-Replayed: true`. A replay with a *different* body returns `409 conflict` with `reason_code: idempotency_key_reused`.
  - FND-04.1.f — Every request accepts and every response returns `X-Correlation-Id`; if absent on the request, the server mints one. `traceparent` (W3C) is accepted and propagated.
  - FND-04.1.g — Standard status codes per method: `GET` 200/304/401/403/404; `POST` creating 201 + `Location`; `POST` acting 200 or 202 + `Location` to a job; `PATCH` 200; `DELETE` 204. **`503` with `reason_code: control_plane_unavailable` is the mandated response for every mutation when the control plane is down. Never a local write.**

- **FND-04.2** — The token, its claims, and the two entitlement claims that do not exist yet
  - FND-04.2.a — Access tokens are **RS256**, signed by the control plane, which is the **sole issuer**. Public keys at `GET /.well-known/jwks.json`, two active keys with a 30-day rotation overlap.
  - FND-04.2.b — The full claim set. Every claim below appears in the mock's seeded tokens so a client written in Sprint 1 parses a realistic token, not a stub.

| Claim | Type | Meaning | Notes |
|---|---|---|---|
| `iss` | string | `https://<host>/platform/v1` | |
| `aud` | string | `platform`, `agentcore` or `helix` | |
| `sub` | uuid | `platform_org_identities.id` | the acting person **within an org**, not a global person id |
| `org` | uuid | `platform_orgs.id` | |
| `scope_path` | string | `org.pwc.hc1_ext` | `ltree` path of the **acting** binding, one only |
| `scope` | string | space-separated OAuth scopes | workload scopes on a service token |
| **`cap_epoch`** | integer | capability-set generation counter | **the hot-path invalidator.** A capability change bumps it; the L0/L1 cache is keyed `(sub, cap_epoch)`, so invalidation is by construction and the authorisation hot path performs **zero network I/O** |
| **`apps`** | string[] | entitlement: `["agentcore"]`, `["helix"]` or both | **this is how a department becomes Helix-only.** Two rules make it safe: a workspace cannot hold what the org did not buy, and a user cannot hold what their workspace does not have |
| `catalogue_epoch` | integer | catalogue generation counter | invalidates the catalogue caches independently of capabilities |
| `act` | object | `{"sub":"svc:agentcore@uat"}` | RFC 8693 on-behalf-of. Present only on exchanged tokens |
| `exp` / `iat` / `jti` | | 3600 s for user tokens, **≤600 s for service tokens** | `jti` is required and is the revocation key |
| `degraded` | boolean | `true` on a survivable-refresh token | such a token is restricted to **read actions only** |

  - FND-04.2.c — Service-to-service authentication is **private-key JWT, and emphatically not a shared secret and not `backend_service_api_key`**. Each product deployment holds an EC P-256 private key; the control plane holds only the public key.

```http
POST /platform/v1/oauth/token
  grant_type=client_credentials
  client_assertion_type=urn:ietf:params:oauth:client-assertion-type:jwt-bearer
  client_assertion=<JWT signed by the product key, aud=platform, jti, exp<=60s>
  scope=platform.catalogue.read platform.grants.check
→ 200 {access_token (RS256, 600 s), token_type, expires_in, scope}
```

  - FND-04.2.d — On-behalf-of (RFC 8693) for anything user-scoped, because a catalogue read must reflect *the user's* visibility, not the workload's. The control plane authorises the **intersection** of workload scopes and the actor's capability set at the requested scope path, and records both `actor_id` and `act.sub`.

```http
POST /platform/v1/oauth/token
  grant_type=urn:ietf:params:oauth:grant-type:token-exchange
  subject_token=<end-user access token>
  requested_token_type=…:access_token   audience=platform
→ access token with sub=<org_identity_id>, act={sub:"svc:agentcore@uat"}, org, cap_epoch, apps
```

- **FND-04.3** — Every endpoint, written out
  - FND-04.3.a — **Discovery, identity and capabilities.**

| Method + path | Request | Response | Errors |
|---|---|---|---|
| `GET /.well-known/jwks.json` | — | `{keys:[JWK]}` — two keys during rotation | — |
| `POST /platform/v1/introspect` | `{token}` | `{active, sub, org, scope, cap_epoch, apps, act}` | 401 |
| `GET /platform/v1/healthz` | — | `200 {"status":"ok"}` — liveness, no dependencies | — |
| `GET /platform/v1/readyz` | — | `200`/`503` — database reachable, JWKS loaded | 503 |
| `GET /platform/v1/health/degraded` | — | `{degraded, since, failing:[…]}` | — |
| `GET /platform/v1/me` | — | `{subject, orgs[], workspaces[], bindings[{…, managed_here}]}` | 401 |
| `GET /platform/v1/me/capabilities` | `?product=&scope_path=` | `{cap_epoch, scope_path, actions:[…], expires_at, degraded}` | 401, 403 |
| `GET /platform/v1/me/entitlements` | — | `[{product, state, valid_to}]` | 401 |
| `POST /platform/v1/access:check` | `{checks:[{action, resource_type, resource_id, scope_path}]}` | `{results:[{allowed, reason_code}]}` | 401 |

  `GET /me` returns `managed_here` per binding so an admin screen knows what it may edit without knowing anything about provenance mechanics. `access:check` is **batch — one call per screen, never one per control.**

  - FND-04.3.b — **Tenancy and identity administration.**

```http
POST   /platform/v1/orgs                              (platform operator only)
GET    /platform/v1/orgs/{org_id}
GET    /platform/v1/orgs/{org_id}/domains
POST   /platform/v1/orgs/{org_id}/domains
GET    /platform/v1/orgs/{org_id}/workspaces?scope_path_prefix=
POST   /platform/v1/orgs/{org_id}/workspaces          ← NET-NEW CAPABILITY
PATCH  /platform/v1/orgs/{org_id}/workspaces/{id}
GET    /platform/v1/orgs/{org_id}/identities?email=&status=
POST   /platform/v1/orgs/{org_id}/identities
PATCH  /platform/v1/orgs/{org_id}/identities/{id}
POST   /platform/v1/orgs/{org_id}/identities/{id}/invitations
GET    /platform/v1/orgs/{org_id}/bindings?subject_id=&scope_path=&role=
POST   /platform/v1/orgs/{org_id}/bindings
DELETE /platform/v1/bindings/{id}
GET    /platform/v1/orgs/{org_id}/binding-templates
POST   /platform/v1/orgs/{org_id}/binding-templates
GET    /platform/v1/roles?product=
GET    /platform/v1/action-catalogue?product=
```

  `POST /orgs/{id}/workspaces` deserves its flag. **AgentCore has never had a create-department API** — verified: `api/organizations.py` and `api/departments.py` expose one `@router.delete` each and nothing else, and neither `departments` nor `organizations` appears among the 57 `path=` declarations in `routes.tsx`. This is not a replacement of an AgentCore capability; it is the first time the capability exists, and it is the most demonstrable win of the whole programme. Document three error paths on it explicitly: `409 conflict / workspace_slug_taken`, `422 unprocessable / parent_scope_not_found`, `403 forbidden / entitlement_not_held` when the org never bought the product the workspace requests.

  - FND-04.3.c — **Catalogue.**

```http
GET    /platform/v1/provider-catalogue
POST   /platform/v1/provider-catalogue                (platform operator)

GET    /platform/v1/orgs/{org}/model-groups
         ?kind=&lifecycle_state=&provider=&product_view=agentcore|helix
POST   /platform/v1/orgs/{org}/model-groups
GET    /platform/v1/orgs/{org}/model-groups/{id}
PATCH  /platform/v1/orgs/{org}/model-groups/{id}
POST   /platform/v1/orgs/{org}/model-groups/{id}/endpoints
GET    /platform/v1/orgs/{org}/model-endpoints:resolve?group_id=&region=&purpose=
POST   /platform/v1/orgs/{org}/model-endpoints/{id}:test-connection
POST   /platform/v1/orgs/{org}/model-endpoints/{id}:decommission
GET    /platform/v1/orgs/{org}/model-endpoints/{id}/limits
POST   /platform/v1/orgs/{org}/model-invocations:batch      (metering)

GET/POST  /platform/v1/orgs/{org}/mcp-servers
GET       /platform/v1/orgs/{org}/mcp-servers:resolve?name=       ← org-scoped
GET/PATCH /platform/v1/orgs/{org}/mcp-servers/{id}/tools
POST      /platform/v1/orgs/{org}/mcp-servers/{id}:probe
POST      /platform/v1/orgs/{org}/mcp-servers/{id}:reapprove  {manifest_hash}
GET       /platform/v1/orgs/{org}/mcp-servers/{id}/manifest-events

GET       /platform/v1/connector-definitions
GET/POST  /platform/v1/orgs/{org}/connector-installs
GET/POST  /platform/v1/orgs/{org}/connections
POST      /platform/v1/orgs/{org}/connections/{id}:test
POST      /platform/v1/orgs/{org}/connections/{id}:broker
            → {handle_id, expires_at (<=300 s), dsn_template,
               permitted_operations, politeness}          ← NEVER a secret
GET/POST  /platform/v1/orgs/{org}/guardrail-definitions
GET/POST  /platform/v1/orgs/{org}/guardrail-definitions/{id}/versions

GET/POST  /platform/v1/orgs/{org}/resource-grants
GET       /platform/v1/orgs/{org}/resource-grants:check
            ?resource_type=&resource_id=&subject_id=&scope_path=
GET       /platform/v1/orgs/{org}/catalogue-epoch
```

  Two notes that must appear in the OpenAPI `description` of the paths concerned, not only here. **`:broker` never returns a credential** — `DatabaseConnectorComponent.provide_connection()` today returns the plaintext password in its `Data` payload, which flows to downstream canvas nodes and, because Langfuse serialises node inputs and outputs, into the content-classed trace store. `:broker` returns a short-lived handle; the credential is injected by a sidecar. And **`resource-grants:check` carries `subject_id`** — a signature without a subject dimension would make AgentCore's per-user `shared_user_ids` sharing unrepresentable and would leak credential-bearing rows across departments.

  - FND-04.3.d — **Approvals, secrets, ledger, events.**

```http
POST /platform/v1/orgs/{org}/approval-requests
       {action_key, subject_ref, bound_to, bound_to_kind, justification}
GET  /platform/v1/orgs/{org}/approval-requests?state=&assignee=me
POST /platform/v1/orgs/{org}/approval-requests/{id}/decisions
POST /platform/v1/orgs/{org}/approval-requests/{id}:withdraw
GET  /platform/v1/orgs/{org}/approval-policies

POST /platform/v1/orgs/{org}/secrets
POST /platform/v1/orgs/{org}/secrets/{id}:use   → ephemeral handle, never material
GET  /platform/v1/orgs/{org}/external-secret-backends

POST /platform/v1/orgs/{org}/ledger-entries
GET  /platform/v1/orgs/{org}/ledger-entries?since_seq=

GET  /platform/v1/events?after_seq=&types=      ← the products' inbox
```

  Event types a product subscribes to: `org.created`, `workspace.created`, `workspace.archived`, `identity.created`, `identity.suspended`, `binding.granted`, `binding.revoked`, `approval.resolved`, `entitlement.changed`, `catalogue.updated`, `secret.rotated`, `session.revoked`. Consumers are idempotent through a per-product dedupe namespace, so replay is safe.

  There is **no `withdraw`-equivalent for a resolved decision, deliberately.** AgentCore's `POST /approvals/{agent_id}/reset-status` — docstring *"Reset status back to pending (kept for testing/demo utility)"* — mutates a resolved approval record in production. It is deleted, not migrated, and the OpenAPI must not contain a path that could be mistaken for it.

  - FND-04.3.e — Document the four **maker ≠ checker** error paths on `POST /approval-requests/{id}/decisions`, because Helix's floors are enforced here and every Sprint 1 client needs to render them: `403 / self_approval_prohibited`; `403 / delegate_of_requester`; `409 / already_resolved`; `412 / bound_to_digest_changed` (the approval went stale on drift and must be re-requested).

- **FND-04.4** — The mock server, and how it is seeded
  - FND-04.4.a — **Prism** (`@stoplight/prism-cli`), run in **`--dynamic=false` mode against explicit examples**, not randomly generated payloads. A randomly generated payload teaches a client nothing about real data and produces tests that pass on nonsense.
  - FND-04.4.b — Every path in FND-04.3 carries at least **three named examples** in the OpenAPI document: the happy path, one populated collection, and **one empty collection** — because empty states are 20% of the 223 screens and are the state most often forgotten.
  - FND-04.4.c — Every error `code` in FND-04.1.c appears as a named example on at least one path, so a client can request it by name: `Prefer: code=422, example=parent_scope_not_found`.
  - FND-04.4.d — The seed fixture at `platform/backend/mock/seed.json` describes one coherent world, and **the same fixture seeds the real control plane's test database in Sprint 1**, so nothing changes shape at cutover:

| Entity | Seeded |
|---|---|
| Orgs | 2 — `pwc-india` (`apps: ["agentcore","helix"]`) and `acme-helix-only` (`apps: ["helix"]`) |
| Domains | 2 under `pwc-india` |
| Workspaces | 4 — including one holding **only** `helix`, to exercise the entitlement rules |
| Persons / org identities | 9 — one per persona plus three extra |
| Personas represented | Super Admin, Domain Admin, Workspace Admin, Creator, Reviewer, Consumer |
| Non-persona identities | Service Account, Root (a `platform_operators` row, holding **no binding**), Autopilot |
| Bindings | 11, including one person with bindings at two scopes and one with **zero** bindings |
| Model groups / endpoints | 3 groups, 5 endpoints, one with `region: 'unverified'` |
| MCP servers | 3 — one `stdio`, one `sse`, one `streamable_http` |
| Connections | 4 — one `read_only_verified`, one **not** |
| Approval requests | 5 — pending, approved, rejected, withdrawn, and one **stale on digest drift** |
| `cap_epoch` values | two distinct, so cache-invalidation code is exercised |

  - FND-04.4.e — The **zero-binding user** and the **Helix-only workspace** are the two fixtures that matter most, and neither is decoration. A zero-membership SSO user is a real production case that was found to be unrepresentable in an earlier design and would have lost its tokens at cutover. A Helix-only workspace is client requirement 1 — *can a department be Helix-only?* — and the only way a client discovers on 4 September that the answer is yes.
  - FND-04.4.f — Mock listens on **8007**, the same port the real control plane will take, so switching from mock to real is one environment variable and no code change. Add it to `deploy/compose/docker-compose.yml` as service `platform-api-mock` under profile `mock`, mutually exclusive with `platform-api`.
  - FND-04.4.g — Publish `shared/pcp-client/README.md` with a five-line worked example against the mock, so a developer's first contact with the contract is a command that works.

- **FND-04.5** — Freeze it, and make breaking it loud
  - FND-04.5.a — Commit the bundled document as `platform/backend/contract.lock.json`. Copy it — never symlink, never submodule — to `helix/core/contract.lock.json` and `platform/shell/src/contract.lock.json`, and CI-assert the three are byte-identical.
  - FND-04.5.b — Add the `contract-lock` required check: `oasdiff breaking contract.lock.json <(bundle current)` must report **zero breaking changes**. Additive changes pass; a removed path, a removed field, a narrowed enum or a newly-required request field fails.
  - FND-04.5.c — A deliberate breaking change is permitted only via a `contract-breaking-change` PR label plus a named approval from the architect, and it bumps `X-Platform-Contract`.
  - FND-04.5.d — Publish rendered documentation to `docs/platform-api/index.html` (Redoc, self-contained) and link it from the repository README. Four people will read this more often than any other artefact in Sprint 1.

**Acceptance criteria**
- `platform/backend/contract.lock.json` validates against the OpenAPI 3.1 schema with zero warnings.
- Every path in FND-04.3.a–d is present, with request schema, response schema, and at least one documented error per `code` that endpoint can emit.
- Every path defines at least three examples, one of which is an empty-collection or empty-state response.
- The token claim table of FND-04.2.b is realised as a `components.schemas.AccessTokenClaims` object, and `cap_epoch` and `apps` are **required** properties, not optional ones.
- Prism serves the document on port 8007 and returns the seeded fixture for every `GET`.
- `curl` against every `GET` in the document returns 200 with a body matching its declared schema — verified by a script, not by hand.
- A request for a named error example returns that error envelope with all five fields populated.
- The three `contract.lock.json` copies are byte-identical, asserted in CI.
- The `contract-lock` check fails on a deliberately introduced breaking change and passes on a deliberately introduced additive one — both demonstrated on throwaway PRs.
- The seed fixture contains a Helix-only workspace and a zero-binding identity.

**Smoke tests**

```bash
# 1 · The document is valid and complete
npx @redocly/cli lint platform/backend/contract.lock.json
# PASS: "Woohoo! Your API description is valid." — zero errors AND zero warnings

# 2 · Every path has an empty-state example
python deploy/scripts/check_examples.py platform/backend/contract.lock.json
# PASS: "N paths, N with >=3 examples, N with an empty-state example" — the three counts equal

# 3 · The mock is up on the real port
npx @stoplight/prism-cli mock -p 8007 --host 0.0.0.0 platform/backend/contract.lock.json &
sleep 3
curl -s localhost:8007/platform/v1/me | jq -e '.subject and .bindings' && echo "me OK"
curl -s "localhost:8007/platform/v1/me/capabilities?product=helix&scope_path=org.pwc.hc1_ext" \
  | jq -e '.cap_epoch and (.actions | length > 0)' && echo "capabilities OK"
curl -s localhost:8007/platform/v1/me/entitlements | jq -e '.[0].product' && echo "entitlements OK"
# PASS: three "OK" lines

# 4 · The entitlement fixture actually distinguishes the two orgs
curl -s localhost:8007/platform/v1/orgs/acme-helix-only | jq -r '.apps | @csv'
# PASS: "helix"   — NOT "agentcore","helix"

# 5 · Errors are the envelope, always — never a bare 500
curl -s -H 'Prefer: code=403, example=self_approval_prohibited' \
  -X POST localhost:8007/platform/v1/orgs/pwc-india/approval-requests/1/decisions \
  | jq -e '.error.code and .error.reason_code and .error.message and .error.correlation_id'
# PASS: exits 0

# 6 · The contract is frozen and the freeze bites
cmp platform/backend/contract.lock.json helix/core/contract.lock.json && echo "copies identical"
oasdiff breaking platform/backend/contract.lock.json /tmp/contract-with-a-removed-path.json
# PASS: reports the removed path as breaking and exits non-zero
```

**Done when** — a developer who has never seen the control plane runs one command, gets a mock answering on `http://localhost:8007/platform/v1`, and can write and test a client against `/me/capabilities`, `/orgs/{org}/model-groups` and `POST /approval-requests` without another human being involved.

---

### FND-05 · Shared packages — tokens, clients, database conventions

| | |
|---|---|
| **Owner** | Pranjal (4.0 d) with Aman (2.0 d, `db-conventions`) |
| **Sprint** | 0 · Thu 30 Jul – Fri 7 Aug 2026 |
| **Effort** | 6.0 engineer-days |
| **Depends on** | FND-01 (the tree), FND-04 (the contract the clients implement) |
| **Blocks** | every Sprint 1 UI task, every Sprint 1 backend task that calls the control plane, and every Helix or platform migration |
| **Screens** | backend only in Sprint 0; consumed by all 223 screens thereafter |
| **Tables** | none — but `db-conventions` supplies the DDL that creates all of them |

Four packages, consumed by both products, extracted now because extracting them later means reconciling four divergent implementations. **`shared/design-tokens` is non-negotiable** — without one token package the two products will not look like one product and the PwC theming requirement fails outright. `shared/pcp-client` is what stops four developers writing four caching strategies against the control plane. `shared/db-conventions` is where the tenancy contract lives as executable SQL rather than as prose in a document nobody opens.

Two traps sit inside this task and both are one-line mistakes with programme-wide consequences. **AgentCore sets `html { font-size: 14.5px }`** — verified at `agentcore/src/frontend/src/style/index.css:9` — so any shared token expressed in `rem` renders **9.4% smaller** in AgentCore than in Helix. **The shared scale is expressed in `px`, everywhere, with no exceptions.** And AgentCore's `--datatype-*`, `--jse-*`, `--node-*` and `--status-*` tokens and its AG Grid theme are **functional colour** — they are how a user reads a flow graph — and overriding them is the single most likely way to visually break AgentCore.

**Subtasks**

- **FND-05.1** — `shared/design-tokens`
  - FND-05.1.a — Emit three artefacts from one source of truth (`tokens.json`): `dist/tokens.css` (CSS custom properties), `dist/tailwind-preset.js` (for the two new frontends), `dist/tokens.ts` (typed constants). One generator, `pnpm build`, no hand-editing of the outputs.
  - FND-05.1.b — Layer 1, the raw PwC palette, from the PwC Office theme in `CH_Architecture (1).pptx` at `ppt/theme/theme2.xml`, in **both hex and space-separated HSL** because AgentCore's shadcn layer consumes HSL triples:

```css
/* shared/design-tokens/src/palette.css — layer 1, raw, never used directly by a component */
:root {
  --pwc-tangerine:  #D04A02;  --pwc-tangerine-hsl:  21 98% 41%;  /* accent1 — PRIMARY */
  --pwc-red:        #E0301E;  --pwc-red-hsl:         6 76% 50%;  /* accent2 */
  --pwc-orange:     #EB8C00;  --pwc-orange-hsl:     36 100% 46%; /* accent3 */
  --pwc-yellow:     #FFB600;  --pwc-yellow-hsl:     43 100% 50%; /* accent4 */
  --pwc-rose:       #DB536A;  --pwc-rose-hsl:      350 65% 59%;  /* accent5 */
  --pwc-grey:       #7D7D7D;  --pwc-grey-hsl:        0 0% 49%;   /* accent6 */
  --pwc-black:      #000000;  --pwc-charcoal:   #2D2D2D;         /* dk1 · dk2 */
  --pwc-white:      #FFFFFF;  --pwc-sand:       #F5F2EF;         /* lt1 · lt2 */

  /* Logo-only. FORBIDDEN as a UI fill or a text colour. 3.30:1 — fails AA. */
  --pwc-logo-orange: #FD5108;
  /* Data-visualisation series 1 only. 3.50:1 — fails AA for normal text. */
  --pwc-o-700: #F05422;
  /* Links and small text. 5.94:1 on white. */
  --pwc-tangerine-700: #B03E02;
}
```

  - FND-05.1.c — Layer 2, the semantic layer, which is the only layer a component may name:

```css
--color-bg: var(--pwc-n-000);            --color-bg-subtle: var(--pwc-sand);
--color-surface: var(--pwc-n-000);       --color-surface-accent: var(--pwc-o-050);
--color-fg: var(--pwc-ink);              --color-fg-muted: var(--pwc-n-800);
--color-border: var(--pwc-n-100);        --color-border-strong: var(--pwc-n-200);
--color-primary: var(--pwc-tangerine);   --color-primary-hover: var(--pwc-tangerine-700);
--color-primary-fg: var(--pwc-n-000);    --color-link: var(--pwc-tangerine-700);
--color-focus-ring: var(--pwc-tangerine);
--stage-dev: var(--pwc-n-600); --stage-test: #FF9B00; --stage-prod: #1F3A5F;
```

  - FND-05.1.d — Type scale, **in px, never rem**, one comment per token stating why:

```css
--font-display: "ITC Charter Com", Charter, Georgia, Cambria, serif;
--font-sans:    "Helvetica Neue LT Pro", "Helvetica Neue", Arial, Helvetica, system-ui, sans-serif;
--font-mono:    "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
/* px, NOT rem: AgentCore sets html{font-size:14.5px} at style/index.css:9, so any rem
   token renders 9.4% smaller there than in Helix. This is not a preference. */
--fs-numeral: 133px; --lh-numeral: 1.0;
--fs-display:  80px; --lh-display: 1.0;
--fs-h1: 48px; --lh-h1: 1.0;    --fs-h2: 37px; --lh-h2: 1.0;
--fs-h3: 21px; --lh-h3: 1.19;   --fs-h4: 19px; --lh-h4: 1.02;
--fs-lead: 17px; --lh-lead: 1.5;
--fs-body: 15px; --lh-body: 1.5;   /* leading is EXACTLY 1.5 in both PwC PDFs */
--fs-sm: 13px; --lh-sm: 1.5;    --fs-caption: 11px; --lh-caption: 1.4;
--para-gap: 2em;
```

  - FND-05.1.e — Spacing, grid, radius and elevation. PwC print radius is **0**; the digital interpretation is 2px. PwC print has **no shadows** — borders and tint instead — and the single documented exception is overlays.

```css
--space-1: 4px; --space-2: 8px; --space-3: 12px; --space-4: 16px;  /* 16px = the PwC gutter */
--space-5: 24px; --space-6: 32px; --space-8: 48px; --space-10: 64px; --space-12: 96px;
--grid-cols: 12; --grid-gutter: var(--space-4); --page-margin: 48px; --content-max: 1200px;
--chrome-height: 48px;   /* measured from AgentCore's shipped appHeaderComponent */
--radius-none: 0; --radius-sm: 2px; --radius-md: 2px; --radius-lg: 4px; --radius-pill: 999px;
--elev-1: 0 0 0 1px var(--color-border);
--elev-2: 0 1px 2px rgba(3,4,4,.06), 0 0 0 1px var(--color-border);
--elev-overlay: 0 8px 24px rgba(3,4,4,.14), 0 0 0 1px var(--color-border);  /* the exception */
--hairline: 1px; --rule-accent: 1px solid var(--pwc-tangerine);
```

  - FND-05.1.f — Ship the dark layer marked **`[P] PLACEHOLDER — no PwC dark palette exists in any source. Derived, UNRATIFIED.`** in the file header. AgentCore ships `class="dark"` by default with 424 `dark:` usages, so a dark layer must exist; it must not be presented as PwC-sanctioned.
  - FND-05.1.g — Annotate **every** token `[M]` measured, `[D]` derived or `[P]` placeholder. Six tokens are placeholders awaiting a brand ruling — `--color-warning`, `--color-success`, `--color-info`, `--stage-test`, `--stage-prod` and the whole dark layer — and a designer must be able to see that at a glance.
  - FND-05.1.h — **Ship the exclusion list as executable CI, not as advice.** `shared/design-tokens/test/no-functional-override.test.ts` greps the built `tokens.css` and fails if it defines any name matching `--datatype-*`, `--jse-*`, `--node-*`, `--status-*`, or any `ag-theme-*` selector.
  - FND-05.1.i — **The AgentCore adoption of this package is a Sprint 1 task, not a Sprint 0 one**, and its first step is a no-op release proven by zero screenshot diffs against FND-07's baselines. Sprint 0 ships the package; it does not apply it.

- **FND-05.2** — `shared/pcp-client` (Python)
  - FND-05.2.a — One API, two transports: `http` in every scenario, and **no in-process transport ever**, because an in-process control plane runs as the host product's database role and voids the `NOBYPASSRLS` separation that is the entire tenancy argument. Write that sentence in the module docstring.
  - FND-05.2.b — Implement the four-level cache exactly: **L0** process-local LRU (60 s) keyed `(sub, cap_epoch)` and `(org, catalogue_epoch)`; **L1** product-namespaced Redis (15 min); **L2** a direct SQL read of the `platform_` tables in the same database; **L3** HTTP to the control plane, used for writes and for anything requiring control-plane business logic. **L2 sits above HTTP, not below it.**
  - FND-05.2.c — **On the hot path there is zero network I/O.** `cap_epoch` is a token claim, so a capability change invalidates by construction rather than by a cache-busting protocol. A test asserts that `client.can(action, scope)` performs zero socket operations when the L0 entry is warm.
  - FND-05.2.d — **L2 is a constructor flag, default `False`, and AgentCore may not set it.** A repository-wide grep across the AgentCore backend for `set_config`, `current_setting`, `ROW LEVEL SECURITY` and `CREATE POLICY` returns nothing — AgentCore never establishes a transaction-local tenant context, so a read of an RLS-protected `platform_` table raises `tenant context not set` (SQLSTATE 28000). Helix and the platform enable L2 from the outset; AgentCore reads over L3 HTTP until it adopts `SELECT set_config('app.org_id', $1, true)` per request transaction. Raise `ConfigurationError` at construction if `enable_l2=True` and `product == "agentcore"`.
  - FND-05.2.e — Degraded behaviour, implemented and tested rather than documented: **reads** served from L2 are exact, not stale, and carry **no** `X-Platform-Staleness` header, because there is nothing for it to report. **All mutations fail closed** with `503` and `reason_code: control_plane_unavailable` — never a local write, because a local write is exactly the reconciliation loop the client rejected. **Entitlement checks fail *open* for 24 hours** against last-known state, then closed; a control-plane outage must not read as a licence revocation.
  - FND-05.2.f — Surface area: `authenticate()`, `exchange_token()`, `me()`, `capabilities()`, `can()`, `access_check_batch()`, `entitlements()`, `catalogue.*`, `approvals.*`, `secrets.use()`, `ledger.append()`, `events.poll()`. Every method raises a typed exception carrying the `reason_code` from the error envelope.
  - FND-05.2.g — Ship it as a **pinned, versioned wheel** built in CI, `pcp-client==0.1.0`, consumed by pinned version from both products. Not a path dependency — a path dependency means an unreviewed change to `shared/` silently redeploys with the next product build.

- **FND-05.3** — `shared/pcp-client-ts` *(first item on the descope ladder — see §1)*
  - FND-05.3.a — Same surface, TypeScript, generated types from `contract.lock.json` via `openapi-typescript` so the types cannot drift from the contract.
  - FND-05.3.b — Two levels only — L0 in-memory keyed `(sub, cap_epoch)`, L3 `fetch` — because a browser has no Redis and no database. Say so in the README; a reader who expects four levels and finds two must be told why.
  - FND-05.3.c — Export a `<CapabilityGate action="…" scope={…}>` React component and a `useCapabilities()` hook. **Doc 16's rule is law: a page renders iff the subject is allowed one of its required actions — never `if (role === 'x')`.** A lint rule in `shared/` fails any `role ===` comparison in either new frontend.
  - FND-05.3.d — `credentials: 'include'` on every request and **no configurable base origin** — the client always calls same-origin `/platform/v1`. That is what makes one login work across both products, and making it configurable is how somebody later breaks it.

- **FND-05.4** — `shared/db-conventions` *(Aman)*
  - FND-05.4.a — House the SQL of FND-03.4 — `010_roles.sql`, `020_revokes.sql`, `030_reconcilers.sql`, `040_namespace_guard.sql`, `050_tenancy.sql` — as the single source both lineages apply. Two copies of an isolation control drift, and the copy that drifts is the one nobody is watching.
  - FND-05.4.b — Provide `apply_tenancy(op, table_name, namespace)`, an Alembic helper that emits `SELECT <ns>_apply_tenancy('<table>')` so no migration author writes RLS DDL by hand.
  - FND-05.4.c — Write the tenancy contract as a one-page `CONTRACT.md` naming the four things that carry the guarantee — `FORCE ROW LEVEL SECURITY` not merely `ENABLE`; `WITH CHECK` as well as `USING`; a non-owning application role with `NOBYPASSRLS`; a fail-closed accessor — and, beside each, the way it is commonly broken.
  - FND-05.4.d — State the composite-key rule and why it exists: every tenant table carries both `PRIMARY KEY (id)` and `UNIQUE (org_id, id)`, and every foreign key between two tenant-owned tables is composite. **Foreign-key checks execute in a context that bypasses row-level security**, so a single-column FK turns a referential-integrity error message into an existence oracle for another tenant's rows.
  - FND-05.4.e — Port the five `ci_*` assertion views, **re-scoped from `nspname = 'helix'` to `nspname = 'public' AND relname LIKE 'helix\_%'`, with the underscore escaped.** Unescaped, `LIKE 'helix_%'` matches `helixNfoo` for any single character — harmless today and a latent false negative forever. Under the old schema-qualified scoping these views would match nothing and return zero rows on every input, which is the worst failure mode a CI assertion has.
  - FND-05.4.f — Ship the **CI-view liveness check** with them: seed a scratch database with one deliberately non-conforming `helix_` table and assert each of the five views returns exactly one row. **A CI view that cannot be made to fail is not a CI view.**
  - FND-05.4.g — Record the pooling ruling in `CONTRACT.md`: transaction mode on 6432, session mode **prohibited** because it leaks `app.org_id` across recycled backends. Helix and platform connect through the built-in pooler; **AgentCore connects direct on 5432** until it sets `prepare_threshold=None` in `_get_connect_args()` — it sets it only in `alembic/env.py:68,89` today, so psycopg3 defaults to server-side prepared statements at runtime and those do not survive transaction pooling. File that one-line AgentCore change as a Sprint 1 task; it is the cheapest item in the programme.

**Acceptance criteria**
- `pnpm --filter @pwc/design-tokens build` emits `tokens.css`, `tailwind-preset.js` and `tokens.ts` from one source; the outputs are git-ignored and rebuilt in CI.
- **`grep -E "[0-9.]+rem" shared/design-tokens/dist/tokens.css` returns zero matches.**
- `grep -E "\-\-(datatype|jse|node|status)-|ag-theme-" shared/design-tokens/dist/tokens.css` returns zero matches, asserted by a test.
- Every token in `tokens.json` carries a `provenance` field of `M`, `D` or `P`; the six placeholder tokens are `P`.
- `pcp-client` builds as a wheel, is pinned by version in both products, and declares no dependency on `agentcore.*` or `helix.*`.
- `PcpClient(product="agentcore", enable_l2=True)` raises `ConfigurationError`.
- A warm-cache `can()` performs zero socket operations, asserted with a socket-level spy.
- Every `pcp-client` mutation returns `503 / control_plane_unavailable` when the transport is severed, and no code path writes locally — asserted by a test that fails if any `INSERT` or `UPDATE` is issued while the transport is down.
- `entitlements()` returns last-known state for 24 hours after the transport is severed, then raises.
- `shared/db-conventions/CONTRACT.md` exists and names the four guarantee-carrying properties.
- The five `ci_*` views are prefix-scoped with an escaped underscore, and the liveness check makes each of them return exactly one row against a deliberately non-conforming fixture.
- `pcp-client-ts` types are generated from `contract.lock.json`, not hand-written.

**Smoke tests**

```bash
# 1 · No rem anywhere in the token output — the 14.5px trap
pnpm --filter @pwc/design-tokens build
grep -nE "[0-9.]+rem" shared/design-tokens/dist/tokens.css ; echo "exit=$?"
# PASS: no output, exit=1

# 2 · Functional colour is not overridden
grep -nE "\-\-(datatype|jse|node|status)-|ag-theme-" shared/design-tokens/dist/tokens.css ; echo "exit=$?"
# PASS: no output, exit=1

# 3 · Primary is the accessible orange, not the logo orange
grep -n "color-primary:" shared/design-tokens/dist/tokens.css
# PASS: resolves to --pwc-tangerine (#D04A02, 4.50:1). If it names #FD5108, reject the PR.

# 4 · The Python client refuses L2 for AgentCore
python -c "
from pcp_client import PcpClient, ConfigurationError
try:
    PcpClient(product='agentcore', enable_l2=True); print('FAIL: accepted')
except ConfigurationError: print('PASS: refused')"
# PASS: prints "PASS: refused"

# 5 · Warm hot path does zero network I/O
pytest shared/pcp-client/tests/test_hot_path.py::test_can_performs_no_socket_io -v
# PASS: green

# 6 · Mutations fail closed; entitlements fail open for 24 h
pytest shared/pcp-client/tests/test_degraded.py -v
# PASS: test_mutation_returns_503_never_writes_locally green
#       test_entitlement_fails_open_24h_then_closed green

# 7 · The CI views can be made to fail
psql "$SCRATCH_DB" -f shared/db-conventions/test/seed_nonconforming.sql
psql "$SCRATCH_DB" -tAc "SELECT count(*) FROM helix_ci_tenant_tables_without_policy;"
# PASS: 1  — a 0 here means the view is scoped wrong and is asserting nothing
```

**Done when** — both new frontends import one token package and render the same orange, the Python client is a pinned wheel that four Sprint 1 developers install rather than write, and `shared/db-conventions/CONTRACT.md` is the only place the tenancy contract is stated.

---

### FND-06 · Local development environment — one URL, one login

| | |
|---|---|
| **Owner** | Basu (2.0 d) with Ather (1.0 d, `ports.yaml` and its CI check) |
| **Sprint** | 0 · Thu 30 Jul – Fri 7 Aug 2026 |
| **Effort** | 3.0 engineer-days |
| **Depends on** | FND-01, FND-03, FND-04 (the mock) |
| **Blocks** | every developer, every day, for the rest of the programme |
| **Screens** | backend only |
| **Tables** | none |

Five developers on three products cannot each invent a way to run the estate. Worse, the naïve way of running it — three Vite servers on three ports — **breaks the single most important property of the whole design.** Log in at `localhost:3100`, click "AgentCore", land on `localhost:3000`, and the browser treats that as a different site: the session cookie is not sent and the user is asked to log in again. Product switching breaks, and the resulting bug is the system working as designed. **Same origin is the entire mechanism**, and a local nginx on port 80 is what provides it. It also makes CORS disappear: AgentCore's `CORS_ALLOWED_ORIGINS` defaults to `http://localhost:3000`, and same-origin requests never trigger CORS at all, so that config never needs touching.

> **A correction to the brief, recorded rather than silently applied.** The brief asks for "all 17 processes and the 9-process minimum set". The governing document recounts both figures and gives the arithmetic: the total is **19**, because Helix Workers and Sandbox are containers that do bind health and metrics sockets on 8102 and 8103 — Container Apps needs a liveness probe, and a portless worker cannot be distinguished from one wedged on a poisoned message — and the minimum is **10**, because the earlier "nine" listed nginx without counting it. **This task builds 19 and 10.**

**Subtasks**

- **FND-06.1** — `deploy/compose/docker-compose.yml`, all nineteen processes
  - FND-06.1.a — The full inventory, with the arithmetic written out so it cannot drift again:

| Group | Processes | Count |
|---|---|---:|
| Infrastructure | postgres 5432 (one database, `agentcore`) · redis 6379 | 2 |
| Platform | control-plane 8007 · shell 3100 · model-service 8001 · mcp-service 8002 | 4 |
| AgentCore | monolith 7860 · pinecone 8003 · graph-rag 8004 · guardrails 8005 · region-gateway 8006 · frontend 3000 | 6 |
| Helix | core 8100 · gateway 8101 · workers 8102 · sandbox 8103 · copilot 8104 · frontend 3200 | 6 |
| Edge | nginx 80 | 1 |
| | | **19** |

  - FND-06.1.b — Compose profiles, so nobody runs nineteen containers to fix a button: `infra` (2), `min` (the 10 below), `agentcore` (+5), `helix` (+5), `full` (19), and `mock` which swaps `platform-api` for `platform-api-mock` on the same port 8007.
  - FND-06.1.c — The **minimum to see something working is ten**, and the composition is not arbitrary:

```
postgres · redis                    infrastructure                    2
platform-api  :8007                 auth — nothing works without it   1
shell         :3100                 login + product picker            1
model-service :8001                 AgentCore has NO LLM fallback     1
agentcore     :7860  + frontend :3000                                 2
helix-core    :8100  + frontend :3200                                 2
nginx         :80                                                     1
                                                                   ── 10
```

  - FND-06.1.d — **`model-service` is not optional and the reason is stronger than it looks.** `components/models/registry_model.py:4` states plainly that *"No provider SDKs are imported here"* — the component builds a proxy and delegates, with no fallback path anywhere, and thirteen modules import its client. Without model-service on 8001, **no agent in AgentCore can call an LLM at all.** Treat an inference smoke test as a release blocker, not a smoke test. Put that comment in the compose file beside the service.
  - FND-06.1.e — **Startup order is enforced, not hoped for.** The control plane must be up before either product, because both call it to validate a token; if AgentCore starts first, a fresh login fails until 8007 answers. Use `depends_on: {condition: service_healthy}` with a real `healthcheck` on postgres, redis and `platform-api`.
  - FND-06.1.f — One `postgres` service, one database named `agentcore`, and an init script that runs `CREATE EXTENSION IF NOT EXISTS` for all six — `pgcrypto`, `citext`, `ltree`, `vector`, `btree_gin`, `pg_trgm` — in one pass. Pin `pgvector` **≥ 0.8**; it is a hard floor.
  - FND-06.1.g — Three connection strings, differing in their login role, not in their host or database: `agentcore_app`, `platform_app_rw`, `helix_app_rw`. This is what makes PgBouncer give each product a separate server-side pool against the same database, since pools are keyed on the `(user, database)` pair.

- **FND-06.2** — `deploy/nginx/dev.conf`
  - FND-06.2.a — The config, complete:

```nginx
server {
  listen 80;
  server_name localhost;

  # Vite hot reload needs websockets — these must be at server scope, not inside a location
  proxy_http_version 1.1;
  proxy_set_header Upgrade    $http_upgrade;
  proxy_set_header Connection "upgrade";
  proxy_set_header Host       $host;
  proxy_set_header X-Forwarded-Proto $scheme;
  proxy_set_header X-Correlation-Id  $request_id;

  location /              { proxy_pass http://shell:3100;        }  # login · picker · admin
  location /app/          { proxy_pass http://agentcore-fe:3000; }  # canvas · agents
  location /helix/        { proxy_pass http://helix-fe:3200;     }  # lakes · atlas · products
  location /platform/v1/  { proxy_pass http://platform-api:8007; }
  location /api/          { proxy_pass http://agentcore:7860;    }
  location /helix/api/    { proxy_pass http://helix-core:8100;   }
  location /gw/           { proxy_pass http://helix-gateway:8101;}
  location /mcp           { proxy_pass http://helix-gateway:8101;}
}
```

  - FND-06.2.b — Mirror the production path map in the same file as a comment, so a developer can see the two are the same shape: `/` → shell 3100, `/app/*` → 3000, `/helix/*` → 3200, `/platform/v1/*` → 8007, `/api/*` → 7860, `/helix/api/*` → 8100, `/gw/*` and `/mcp` → 8101.
  - FND-06.2.c — Note in the README that AgentCore's shipped `src/frontend/nginx.conf` already ends with `include /etc/nginx/extra-conf.d/*.conf;` inside its `server` block, so `/helix`, `/platform` and `/ops` are **dropped-in files in production rather than an edit to a shipped config**. That is why this shape is cheap.
  - FND-06.2.d — Document the fallback for a developer who will not run nginx: point the shell's Vite dev server at the other two using its built-in proxy and browse `http://localhost:3100`. Same single-origin effect, one less container. **What must not be done is opening three Vite servers on their own ports and expecting login to carry across.**

- **FND-06.3** — `deploy/ports.yaml` and its CI collision check *(Ather's first real merged PR — see FND-08)*
  - FND-06.3.a — The single source of truth, with reserved bands: `78xx` AgentCore first-party, `8001–8006` services **frozen at six members and now spanning two folders**, `80xx` platform, `81xx` Helix, `3xxx` frontends.

```yaml
# deploy/ports.yaml — the single source of truth. CI-gated. Do not edit casually.
services:
  agentcore-backend:  {port: 7860, folder: agentcore/src/backend,                 verified: dockerfile_absent}
  model-service:      {port: 8001, folder: platform/services/model-service,       verified: three_ways}
  mcp-service:        {port: 8002, folder: agentcore/src/services/mcp-service,    verified: three_ways, moves: "2026-08-24"}
  pinecone-service:   {port: 8003, folder: agentcore/src/services/pinecone-service,   verified: three_ways}
  graph-rag-service:  {port: 8004, folder: agentcore/src/services/graph-rag-service,  verified: three_ways}
  guardrails-service: {port: 8005, folder: agentcore/src/services/guardrails-service, verified: three_ways}
  region-gateway:     {port: 8006, folder: agentcore/src/services/region-gateway,     verified: three_ways}
  platform-api:       {port: 8007, folder: platform/backend,   verified: proposed}
  helix-core:         {port: 8100, folder: helix/core,         verified: proposed}
  helix-gateway:      {port: 8101, folder: helix/gateway,      verified: proposed}
  helix-workers:      {port: 8102, folder: helix/workers,      verified: proposed, note: "health + metrics only"}
  helix-sandbox:      {port: 8103, folder: helix/sandbox,      verified: proposed, note: "health + metrics only"}
  helix-copilot:      {port: 8104, folder: helix/copilot,      verified: proposed}
frontends:
  agentcore-frontend: {port: 3000}
  shell:              {port: 3100}
  helix-frontend:     {port: 3200}
edge:
  nginx: {ports: [80, 443]}
```

  - FND-06.3.b — The CI check asserts four equalities per service and one extra condition: Dockerfile `EXPOSE` == Dockerfile `CMD --port` == `app/config.py` `port: int` default == `ports.yaml`, **and** that every `*_service_url` in `agentcore/src/backend/base/agentcore/services/settings/base.py` has a row here. It passes on today's code — the drift was entirely in prose — which is exactly what makes it worth having.
  - FND-06.3.c — **Fix the two live docstring bugs it exposes**, in `settings/base.py`: `guardrails_service_url` is documented as `http://localhost:8003` when the service listens on **8005**, and `rag_service_url` is documented as `http://localhost:8005`, which is guardrails' actual port, for a service that has no folder, no Dockerfile and no port at all. These are a live bug, not a typo.
  - FND-06.3.d — Assert no duplicate port across the whole file, and that the `8001–8006` band contains exactly six members. The band is frozen at six specifically so that 8007 can never be squeezed.

- **FND-06.4** — One-command bootstrap
  - FND-06.4.a — `make dev` (and `deploy/scripts/dev.ps1` for Windows, which is what this team runs) does, in order: copy `.env.example` to `.env` if absent; `docker compose --profile min up -d`; wait for `platform-api` health; run all three Alembic lineages to head **in the order platform → helix → agentcore**; seed the FND-04.4.d fixture; print the URL table.
  - FND-06.4.b — Migration order matters and the reason is not locks: the three lineages touch disjoint table sets and `CREATE TABLE` takes only a `RowExclusiveLock` on `pg_class`, so they do not serialise. The one genuine ordering constraint is the catalogue phase in a later sprint, where Helix's foreign keys require `platform_` parents to exist. Fix the order now so the habit is right later.
  - FND-06.4.c — Print, on success, exactly this and nothing else:

```
  http://localhost         → login → product picker
  http://localhost/app     → AgentCore — canvas, agents
  http://localhost/helix   → Helix — Lakes, Atlas, Products
  Seeded logins: super.admin@pwc.example / creator@pwc.example / consumer@acme.example  (pw: dev)
```

  - FND-06.4.d — `make dev-full`, `make dev-down`, `make dev-reset` (drops volumes) and `make dev-logs`. Four verbs, documented in the repository README, no tribal knowledge.

- **FND-06.5** — The same-origin verification, run as a test rather than described
  - FND-06.5.a — Playwright test `deploy/tests/same_origin.spec.ts`: navigate to `http://localhost`, log in once as `super.admin@pwc.example`, capture `document.cookie`, navigate to `http://localhost/app`, assert the session is intact and no login form rendered; navigate to `http://localhost/helix`, assert the same; assert the cookie value is unchanged throughout.
  - FND-06.5.b — Assert the cookie's own attributes, because they are what make this work: `access_token_ag` is set with `path: "/"`, `sameSite: "lax"` and **no `domain` attribute** — a host-only cookie, so two hostnames cannot share a session and one origin makes cross-product continuity free.
  - FND-06.5.c — Assert the negative case in the same file, so the failure mode is documented in code: navigate directly to `http://localhost:3000`, assert a login form **is** rendered. That is not a bug and the test comment must say so.
  - FND-06.5.d — Assert zero CORS preflights on the same-origin path: capture network events and assert no `OPTIONS` request was issued to `/platform/v1/*`.
  - FND-06.5.e — Wire this test into the `deploy` path filter so a change to nginx or compose cannot silently break login for five people.

**Acceptance criteria**
- `deploy/compose/docker-compose.yml` defines exactly 19 services and 5 profiles.
- `docker compose --profile min up -d` brings up exactly 10 containers, all healthy.
- One `postgres`, one database named `agentcore`, six extensions installed, `pgvector >= 0.8`.
- Three distinct database logins in use: `agentcore_app`, `platform_app_rw`, `helix_app_rw`.
- `deploy/ports.yaml` lists all 19 processes with no duplicate port; the `8001–8006` band has exactly six members.
- The ports CI check passes and asserts all four equalities per service; it fails when a port is deliberately changed in any one of the four places.
- The two `settings/base.py` docstring port bugs are fixed.
- `make dev` succeeds from a clean clone on a machine with only Docker installed, in under ten minutes, and prints the URL table.
- The same-origin Playwright test is green: one login at `http://localhost` carries into `/app` and `/helix` with an unchanged cookie and zero CORS preflights.
- The negative test is green: `http://localhost:3000` directly does render a login form.

**Smoke tests**

```bash
# 1 · Nineteen and ten
python -c "import yaml; d=yaml.safe_load(open('deploy/compose/docker-compose.yml')); print(len(d['services']))"
# PASS: 19
docker compose -f deploy/compose/docker-compose.yml --profile min up -d
docker compose -f deploy/compose/docker-compose.yml --profile min ps --status running | tail -n +2 | wc -l
# PASS: 10

# 2 · One database, six extensions, pgvector >= 0.8
psql "$DEV_DB" -tAc "SELECT current_database();"                      # PASS: agentcore
psql "$DEV_DB" -tAc "SELECT extname||' '||extversion FROM pg_extension ORDER BY 1;"
# PASS: btree_gin, citext, ltree, pg_trgm, pgcrypto, vector — and vector >= 0.8

# 3 · Ports agree in all four places, with no collisions
python deploy/scripts/check_ports.py
# PASS: "19 processes, 0 collisions, 13 services verified four ways, 0 mismatches"
# Prove the check bites:
sed -i 's/EXPOSE 8001/EXPOSE 8009/' platform/services/model-service/Dockerfile
python deploy/scripts/check_ports.py ; echo "exit=$?"   # PASS: reports mismatch, exit != 0
git checkout platform/services/model-service/Dockerfile

# 4 · The docstring bugs are gone
grep -n "localhost:800" agentcore/src/backend/base/agentcore/services/settings/base.py
# PASS: guardrails_service_url says 8005; no docstring says 8003 for guardrails

# 5 · One login, two products — THE criterion
npx playwright test deploy/tests/same_origin.spec.ts
# PASS: 3 passed — carries into /app, carries into /helix, and :3000 direct DOES prompt

# 6 · AgentCore can actually reach an LLM
curl -sf localhost:8001/health && echo "model-service OK — agents can call an LLM"
# PASS: without this, no agent in AgentCore can call an LLM at all
```

**Done when** — a developer clones the repository, runs one command, opens `http://localhost`, logs in once, and clicks between AgentCore and Helix without being asked to log in again.

---

### FND-07 · AgentCore non-regression safety net

| | |
|---|---|
| **Owner** | Aman (4.0 d) with Ather (1.0 d, route enumeration and fixtures) |
| **Sprint** | 0 · Thu 30 Jul – Fri 7 Aug 2026 |
| **Effort** | 5.0 engineer-days |
| **Depends on** | FND-01, FND-02 |
| **Blocks** | every AgentCore change for the rest of the programme |
| **Screens** | all 57 AgentCore routes (captured, not built) |
| **Tables** | none created; reads all 69 |

**"Nothing breaks" is currently a hope. This task is the only thing that makes it a measurement.** AgentCore is live and serving Motherson, and this programme will change its `env.py`, its identity model, its catalogues, its token verifier and eventually its styling. Every one of those changes is defended by expand-contract discipline, and expand-contract discipline is worthless without an oracle that says what "unchanged" means.

**The starting position is worse than it sounds and must be stated plainly: there is no test suite.** `find agentcore/src -type d -name tests` returns nothing; there is no `playwright.config.*`; the frontend `package.json` declares Jest and Testing Library and there is no test directory for them to run. The 31 dormant workflows run Playwright suites against `src/frontend/tests/**`, a path that does not exist in this repository. So this task is not "add snapshot tests to the existing suite". It is building the first test infrastructure AgentCore has ever had, in five days, and that is why it does not compress.

Three artefacts, and the judging rule for each is defined here rather than argued about in a pull request in September.

**Subtasks**

- **FND-07.1** — G-ROUTE · the 57 frontend routes
  - FND-07.1.a — Enumerate them mechanically, never by hand: parse `agentcore/src/frontend/src/routes.tsx` (458 lines, one `createBrowserRouter` tree) and emit `deploy/golden/routes.json`. **57 `path=` declarations** (verified), many of them layout wrappers with `path=""`. Resolve the tree to full addressable paths and record both counts — declarations and addressable routes — so a later divergence is visible.
  - FND-07.1.b — Install Playwright at `agentcore/src/frontend/tests/golden/` — the directory the dormant workflows already expect, so resurrecting one of them later costs nothing.
  - FND-07.1.c — For each addressable route, capture five things: HTTP status; the rendered `<title>`; the full DOM after `networkidle` **normalised** (see FND-07.1.e); a full-page PNG at 1440×900; and the browser console error list.
  - FND-07.1.d — Capture each route **three times, once per persona** — `root`, `super_admin`, `department_admin` — because the routes are permission-gated and a single-persona baseline would miss exactly the regressions this programme is most likely to cause. Record for each persona whether the route rendered, redirected, or rendered an empty state.
  - FND-07.1.e — **The normaliser is the whole game and it is written once, in `deploy/golden/normalise.ts`.** Strip: every `id`/`uuid`-shaped attribute value, every ISO-8601 timestamp, `data-testid` suffixes containing digits, React hydration markers, CSS-in-JS generated class hashes, and any element matching `[data-golden-ignore]`. **A normaliser that strips too much passes everything; a normaliser that strips too little produces a red suite everyone learns to ignore. Both failure modes end in the same place.** Every normalisation rule carries a one-line comment saying which observed instability it removes.
  - FND-07.1.f — **The judging rule.** DOM diff: **zero tolerance** — any difference fails and requires either a fix or an explicitly reviewed baseline update. Screenshot diff: **≤ 0.1% of pixels** (`pixelmatch` threshold 0.2), which absorbs font antialiasing across runner versions and nothing else. Console errors: **zero new** error-level messages; the existing set is recorded as an accepted baseline with a count, and the count may go down but never up. Status codes: **exact**.
  - FND-07.1.g — Record the **`CostLimitsPage` finding** as a deliberate, commented baseline: its route has **no guard element at all** (`<Route path="cost-limits" element={<CostLimitsPage />} />`) while `admin` and `access-control` are wrapped in `ProtectedAdminRoute` and `ProtectedAccessControlRoute`. Its *menu entry* is gated on `normalizedRole ∈ {root, super_admin, department_admin}`; the route behind it is not gated at all. The baseline therefore records that an unprivileged persona **can** reach it today. When that is fixed, the baseline update is the evidence the fix landed.

- **FND-07.2** — G-API · the backend surface
  - FND-07.2.a — Enumerate from `agentcore/src/backend/base/agentcore/api/router.py` (**51 `include_router` calls**, verified) across the 60 router modules. Emit `deploy/golden/api-surface.json`: every route's method, path, path parameters, declared response model and its `Depends` chain.
  - FND-07.2.b — **The `Depends` chain is captured because it is the security-relevant part.** A route that silently loses `Depends(get_current_user)` is exactly the regression class this programme could introduce and no status-code test would catch it. `api/cache.py` is the standing example: six routes, **zero `Depends` on any of them** (verified `grep -c "@router\." api/cache.py` → 6, `grep -c "Depends" api/cache.py` → 0). Record that as the baseline, and any *new* route joining that set fails the check.
  - FND-07.2.c — Replay a recorded request set against a seeded instance for each of three real subjects, and record status class **and the returned id set for every collection endpoint**. **Status-code parity alone is not acceptable: a handler returning `200 []` because its permission list collapsed passes a status assertion perfectly.**
  - FND-07.2.d — Snapshot response shapes for the branches most likely to be disturbed, named explicitly rather than sampled: all branches of `POST /api/v1/users/` — including the create-or-**reactivate** org branch with its owner reassignment, and the three reuse branches — plus `GET /api/v1/users/`, `/whoami`, `/export-csv`, `/departments`, `/organizations`, and `GET /api/registry`.
  - FND-07.2.e — **The judging rule.** Added route: **allowed**, reported. Removed route: **fails**, always. Changed method, path or path parameter: **fails**. Changed `Depends` chain: **fails**, and requires a security reviewer's approval to re-baseline, not just any approver. Changed response model: **fails**. Different id set on a collection endpoint for the same subject: **fails**.

- **FND-07.3** — G-DB · schema and seeded state
  - FND-07.3.a — Capture the schema of all 69 tables from a migrated database: table name, every column with type, nullability and default, every index, every constraint, every foreign key with its `ON DELETE` action. Emit `deploy/golden/schema.json` sorted deterministically.
  - FND-07.3.b — Record `alembic heads` for AgentCore's lineage. **Verified today: 188 revisions, 1 head, 4 bases, 39 merge revisions, 0 dangling parents.** All five numbers go in the baseline; a change to any of them is a finding.
  - FND-07.3.c — Build a deterministic seed — 2 orgs, 3 departments, 9 users spanning all seven AgentCore roles, 4 projects, 6 agents, 3 model registry rows, 2 MCP registry rows, 2 connector catalogue rows — as `deploy/golden/seed.sql`, with fixed UUIDs and fixed timestamps. **It shares its identity fixtures with FND-04.4.d's mock seed**, so the same people exist in both worlds and a cross-product test does not need a translation table.
  - FND-07.3.d — After seeding, capture per-table row counts and a stable content digest per table (ordered `md5` over the row set with volatile columns excluded). This is what detects a migration that quietly deletes rows.
  - FND-07.3.e — **The judging rule.** Added table or column: **allowed**, reported. Dropped table or column: **fails**. Changed type, nullability, default, index, constraint or FK action: **fails**. Row-count decrease on any table: **fails**. Digest change without a row-count change: **fails** — that is data mutating in place, which is what a bad backfill looks like.

- **FND-07.4** — Wire it into CI as `agentcore-golden`
  - FND-07.4.a — The check runs on the `agentcore-backend`, `agentcore-frontend`, `agentcore-migrations` and `shared` path filters. It is **required from Sprint 1 day 1** and never skippable.
  - FND-07.4.b — On failure the job uploads three artefacts a reviewer can open without reproducing anything: the DOM diff as HTML, the screenshot triptych (baseline / current / diff), and the JSON diff of the API and schema surfaces.
  - FND-07.4.c — Re-baselining requires a `golden-baseline-update` PR label, a one-paragraph justification in the PR body, and an approval from someone **not** the author. A `Depends`-chain change additionally requires the security reviewer named in FND-10.
  - FND-07.4.d — Run the full capture nightly against `main-new` as well as per-PR, so environmental drift is caught on its own rather than blamed on whichever PR ran next.
  - FND-07.4.e — Record the baselines' provenance in `deploy/golden/PROVENANCE.md`: which commit, which seed, which browser version, which runner image, captured by whom and when. A baseline whose origin is unknown is not evidence.

- **FND-07.5** — Prove the net actually catches things
  - FND-07.5.a — Author three deliberate-break tests, run once during Sprint 0 and kept as a documented drill: remove a `Depends` from one route and assert `agentcore-golden` fails; change one button's padding by 4px and assert the screenshot check fails; drop one nullable column in a scratch migration and assert the schema check fails.
  - FND-07.5.b — Record the results in the PR body. **A safety net that has never caught anything is not known to work**, and this is the only cheap moment to find out.

**Acceptance criteria**
- `deploy/golden/routes.json` lists all 57 `path=` declarations and their resolved addressable routes; the enumeration is generated from `routes.tsx`, never hand-maintained.
- Every addressable route has a DOM snapshot, a PNG and a console-error list, captured for three personas.
- `deploy/golden/api-surface.json` covers every route reachable from the 51 `include_router` calls, including each route's `Depends` chain.
- The `api/cache.py` finding — six routes, zero `Depends` — is recorded in the baseline with a comment.
- The `CostLimitsPage` unguarded-route finding is recorded in the baseline with a comment.
- `deploy/golden/schema.json` covers 69 tables and records `188 revisions / 1 head / 4 bases / 39 merges / 0 dangling`.
- Row counts and content digests exist for every seeded table.
- `agentcore-golden` is a required check on all four relevant path filters.
- The three deliberate breaks each fail the check, evidenced in the FND-07 PR body.
- `deploy/golden/PROVENANCE.md` records commit, seed, browser version, runner image, person and date.
- Re-baselining is impossible without the label and a second approver, demonstrated by an attempted self-approval being blocked.

**Smoke tests**

```bash
# 1 · The route enumeration matches the source of truth
grep -c "path=" agentcore/src/frontend/src/routes.tsx                 # PASS: 57
jq '.declarations | length' deploy/golden/routes.json                 # PASS: 57

# 2 · Three personas captured for every addressable route
jq '[.routes[].personas | keys] | flatten | unique | sort | @csv' deploy/golden/routes.json
# PASS: "department_admin","root","super_admin"

# 3 · The API surface is complete and carries the Depends chain
grep -c "include_router" agentcore/src/backend/base/agentcore/api/router.py   # PASS: 51
jq '[.routes[] | select(.depends == null)] | length' deploy/golden/api-surface.json
# PASS: 0 — every route records a chain, even if that chain is the empty list

# 4 · The known unauthenticated routes are baselined, not hidden
jq -r '.routes[] | select(.module=="cache") | "\(.method) \(.path) depends=\(.depends|length)"' \
  deploy/golden/api-surface.json
# PASS: six lines, each depends=0, each carrying the baseline comment

# 5 · Schema and migration graph
jq '.tables | length' deploy/golden/schema.json                       # PASS: 69
jq '.alembic' deploy/golden/schema.json
# PASS: {"revisions":188,"heads":1,"bases":4,"merges":39,"dangling":0}

# 6 · The net catches a real break — run once, keep the evidence
git stash && sed -i '0,/Depends(get_current_user)/s///' \
  agentcore/src/backend/base/agentcore/api/users.py
pytest deploy/golden/test_api_surface.py ; echo "exit=$?"
# PASS: fails, exit != 0, and the failure names the route that lost its dependency
git checkout agentcore/src/backend/base/agentcore/api/users.py && git stash pop

# 7 · Full suite green on an unmodified tree
pytest deploy/golden/ && npx playwright test agentcore/src/frontend/tests/golden/
# PASS: all green against main-new with no changes
```

**Done when** — a pull request that changes one line of AgentCore produces a check that either says "57 routes, 51 routers, 69 tables, no change" or names exactly which route, endpoint or column moved.

---

### FND-08 · Ather onboarding

| | |
|---|---|
| **Owner** | Ather (3.0 d of his own time) with Aditya (0.5 d) and Pranjal (0.5 d) pairing |
| **Sprint** | 0 · Thu 30 Jul – Fri 7 Aug 2026 |
| **Effort** | 4.0 engineer-days |
| **Depends on** | FND-06 for the environment; FND-01 for the tree |
| **Blocks** | Ather's Sprint 1 capacity on the platform extraction track |
| **Screens** | backend only |
| **Tables** | none |

Ather joins on 30 July into a programme with 182 tables, three products, two live rulings and a production customer. Three days of ramp-up is not generosity, it is the minimum that produces a fifth productive developer rather than a fifth person asking questions. The design of these three days is deliberate: environment first, because nothing else is learnable without a running system; then reading in a fixed order, because these documents supersede one another and reading them in the wrong order teaches the wrong architecture; then a real merged pull request on a task that is small, well-specified and provable, so his first contribution is trusted code rather than a sandbox exercise.

He pairs with **Aditya on platform extraction in Sprint 1** — structured, well-specified work, which is the correct onboarding — and joins **Basu on Connect and Pulse from Sprint 2**.

**Subtasks**

- **FND-08.1** — Day 1 (Thu 30 Jul) · Access and a running estate
  - FND-08.1.a — Accounts, requested by the delivery lead on **Wed 29 Jul** so they exist before he does: GitHub access to `dev-agentops/aimldevteam`, the delivery channel, the Azure subscription reader role, the Jira or equivalent board, and the shared credential vault. Not one of these should be requested on his first morning.
  - FND-08.1.b — `git clone`, `git checkout main-new`, `make dev`. The success criterion for day 1 morning is the FND-06.4.c URL table printing on his machine.
  - FND-08.1.c — Log in at `http://localhost` as `super.admin@pwc.example`, click into AgentCore, click into Helix, and confirm no second login. **That single click is the architecture** and it is the right first thing to see.
  - FND-08.1.d — Run `pytest platform/backend/tests/test_db_conditions.py -v` and read the four tests. Not to change them — to understand what "four conditions" means in code before reading about it in prose.
  - FND-08.1.e — Fifteen minutes with Basu on the tree: what lives in `platform/`, what lives in `helix/`, what may never be edited in `agentcore/` without a golden-baseline update.

- **FND-08.2** — Days 2–3 (Fri 31 Jul, Mon 3 Aug) · The reading list, in this order
  - FND-08.2.a — **The order is load-bearing.** Several of these documents supersede one another, and reading `03` before `07` teaches a three-database architecture that was reversed.

| # | Document | Read | Why here |
|---:|---|---|---|
| 1 | `docs/clarifications2.0.md` Parts 3, 5, 6 | in full | The tree, the ports, the one dev URL. The shortest path to orientation |
| 2 | `docs/07_Platform_Control_Plane.md` §1, §2, §3, §6.2a, §9.4, §9.5 | **in full, and first among the deep reads** | **This governs.** §6.2a is the four conditions; §9.4 is the honest cost ledger; §9.5 is the unresolved blocker |
| 3 | `docs/implementation-plan/01_Sprint0_Foundation.md` | in full | The sprint he is in |
| 4 | `docs/03_Data_Architecture_and_Migration.md` §4, §7.4, §8 | in full | The tenancy contract at SQL-statement level, and the conformance suite |
| 5 | `docs/01_As_Is_Baseline.md` §"Boot-time hazards", the routing section, the CI section | skim, then re-read the hazards | What AgentCore actually is today, and the six ways its boot sequence can eat a migration |
| 6 | `helixdocx/01_RBAC_and_Approval_Workflows.md` | in full | His Sprint 1 track. Six personas, three non-persona identities, **no "Org Admin", no "Auditor"** |
| 7 | `helixdocx/02_Tenancy_Isolation_and_Visibility.md` | in full | The nine isolation surfaces; *"these land together or not at all"* |
| 8 | `docs/06_Decisions_Risks_and_Open_Questions.md` | skim the decisions table | So he does not re-litigate a settled ruling in his first week |

  - FND-08.2.b — Written output, half a page, at the end of day 3, to the delivery lead: three things he believes are wrong or unclear in the documents above. **This is the deliverable, not a courtesy.** A new joiner is the only person on the team who has not stopped seeing the gaps, and that value expires in about a week.
  - FND-08.2.c — One hour with Aditya on the four conditions and why each exists, keyed to the four tests he ran on day 1. One hour with Pranjal on `/platform/v1` and the mock, ending with Ather issuing a `curl` against `localhost:8007/platform/v1/me/capabilities` and reading the `cap_epoch` and `apps` claims out loud.
  - FND-08.2.d — Do **not** ask him to read the 24 Helix design documents or the 223-screen inventory. That is a fortnight and it is not what makes him useful in Sprint 1.

- **FND-08.3** — Days 4–7 · Real work, merged
  - FND-08.3.a — **The first task is FND-06.3, `deploy/ports.yaml` and its CI collision check.** It is chosen deliberately: fully specified, touches no product code, has an objective pass condition, requires reading a Dockerfile and a `config.py` in every service (so he learns the estate by walking it), and ends with a green required check that five other people depend on. It is also genuinely useful — it catches the two live docstring bugs in `settings/base.py`.
  - FND-08.3.b — **The first PR must merge before Fri 7 Aug 17:00.** A first week that ends with an unmerged branch teaches the wrong thing about the team's cadence.
  - FND-08.3.c — Second task, days 5–6: FND-03.5's four condition tests, **paired with Aditya**, Ather driving. He has already read the tests and the section that specifies them, which is why this is now productive rather than instructional.
  - FND-08.3.d — Third task, day 7: FND-07.1.a route enumeration and FND-07.3.c seed fixtures, **paired with Aman**. Mechanical, high-value and a direct handover into the golden suite he will be living with all programme.

- **FND-08.4** — Pairing schedule, named and diarised
  - FND-08.4.a — Fixed slots, in the calendar before 30 July, not arranged ad hoc:

| When | With | Topic | Duration |
|---|---|---|---|
| Thu 30 Jul PM | Basu | The tree, the estate, what may never be edited | 0.5 h |
| Fri 31 Jul AM | Aditya | The four conditions, keyed to the four tests | 1.0 h |
| Fri 31 Jul PM | Pranjal | `/platform/v1`, the mock, `cap_epoch` and `apps` | 1.0 h |
| Mon 3 Aug PM | Delivery lead | The three-things-wrong write-up | 0.5 h |
| Tue 4 Aug | Basu | `ports.yaml` review — the first PR | 0.5 h |
| Wed 5 – Thu 6 Aug | Aditya | Condition tests, Ather driving | 2 × 2 h |
| Fri 7 Aug | Aman | Golden-suite enumeration and fixtures | 2 h |

  - FND-08.4.b — Daily 15-minute check-in with Aditya for the first five working days, then the normal stand-up only.
  - FND-08.4.c — Ather's Sprint 1 assignment is confirmed in writing on Fri 7 Aug: pairing with Aditya on the platform extraction track, with named tasks, so his Monday does not start with a question.

**Acceptance criteria**
- Every account exists and works before 30 Jul 10:00 IST.
- `make dev` succeeds on Ather's machine on day 1, and he has logged in once and reached both products.
- The eight reading-list items are read in the stated order, evidenced by the written output.
- A half-page write-up naming three unclear or wrong things exists and has been reviewed by the delivery lead.
- **`deploy/ports.yaml` and `deploy/scripts/check_ports.py`, authored by Ather, are merged to `main-new` before Fri 7 Aug 17:00, with the check green and required.**
- The two `settings/base.py` docstring port bugs are fixed in that PR.
- Ather has co-authored the four condition tests, with commits under his name.
- Every pairing slot in FND-08.4.a happened, or has a recorded reason why not.
- Ather's Sprint 1 tasks are named and agreed in writing on 7 Aug.

**Smoke tests**

```bash
# 1 · The first real PR merged, authored by Ather
git log --format='%an %s' --since=2026-07-30 -- deploy/ports.yaml deploy/scripts/check_ports.py
# PASS: at least one commit authored by Ather

# 2 · The check he wrote is green and required
python deploy/scripts/check_ports.py && echo "ports check green"
gh api repos/dev-agentops/aimldevteam/branches/main-new/protection/required_status_checks \
  --jq '.contexts[]' | grep -c ports-collision      # PASS: 1

# 3 · The bugs it was written to catch are fixed
grep -n "guardrails_service_url" -A2 agentcore/src/backend/base/agentcore/services/settings/base.py
# PASS: the docstring says 8005, not 8003

# 4 · The environment works on his machine (run by Ather, day 1)
make dev && curl -sf http://localhost/platform/v1/healthz && echo "estate up"
# PASS: prints "estate up"
```

**Done when** — Ather has merged a required CI check that four other developers depend on, has co-authored the four condition tests, and starts Monday 10 August with named tasks and no open questions about the architecture.

---

### FND-09 · Secrets rotation — `keyvault_master.env`

| | |
|---|---|
| **Owner** | **AgentCore team — NOT the Helix programme.** Tracked here; funded from nowhere in the 170 engineer-days |
| **Sprint** | 0 · raised Thu 30 Jul; rotation complete by Fri 7 Aug |
| **Effort** | 0 engineer-days charged to this programme |
| **Depends on** | none |
| **Blocks** | any filtered export of the repository; any IP conversation |
| **Screens** | backend only |
| **Tables** | none |

`agentcore/scripts/keyvault_master.env` is git-tracked and **not gitignored** — verified: `git ls-files` returns it and `git check-ignore` exits 1. It contains **27 real secret values** across **18 commits** dating to **14 March 2026** (verified: `git log` returns 18 commits, earliest `b68dd64b`, 2026-03-14). Among them are `agentcore-backend-secret-key` — the HS256 signing key, which also derives the credential-encryption key — and `agentcore-backend-service-api-key`, which resolves through `services/auth/utils.py:76-100` to a **non-persisted `User(id=00000000-…, username="__region_gateway_service__", is_superuser=True, role="root")`** with no `org_id` and no `dept_id`. That check sits at step 3 of the **generic** `get_current_user` dependency, not a dashboard-only one, **so the key authenticates as a root superuser on every endpoint that depends on `get_current_user`.**

**Deleting the file does not help.** The values live in history and in every existing clone, on every laptop and every CI cache. **Rotation must precede deletion**, and this is a security incident, not a hygiene ticket. It appears in this plan because Sprint 0 is the sprint in which a filtered export first becomes conceivable, and because nobody may later say the programme did not raise it.

**Subtasks**

- **FND-09.1** — Rotate, then delete, in that order
  - FND-09.1.a — Inventory all 27 values against their consumers. The categories: one HS256 signing key; six service API keys (model, mcp, guardrails, pinecone, graph-rag, backend); one shared PostgreSQL URL; one Azure client secret; the region registry; two RAG credentials (Pinecone, Neo4j); six Langfuse secrets including its encryption key; two AI Search values; a RabbitMQ URL; Grafana, Prometheus, GitHub and ADO tokens; an LTM embedding key; and one internal secret.
  - FND-09.1.b — **Rotate every one of them at its source**, then update Key Vault, then restart consumers. `agentcore-backend-secret-key` is the highest severity and needs a session-invalidation plan, because rotating it invalidates every live token — schedule it in a maintenance window with Motherson notified.
  - FND-09.1.c — Only after every value is confirmed rotated: `git rm --cached agentcore/scripts/keyvault_master.env`, add `scripts/keyvault_master.env` and `*.env` (with an explicit `!*.env.example`) to the root `.gitignore`, and commit `scripts/keyvault_master.env.example` with the 27 keys and empty values so the seeding pattern survives without the secrets.
  - FND-09.1.d — Decide and record whether history is rewritten. Rewriting invalidates every clone and every open branch — there are 20-plus — and does not recover values already copied. **The recommendation is: rotate, gitignore, do not rewrite, and treat the history as permanently compromised.** Record the decision with a named owner either way.

- **FND-09.2** — The lower-severity companion, filed beside it and not allowed to dilute it
  - FND-09.2.a — `agentcore/src/services/region-gateway/regions.json` is git-tracked and carries a literal `"api_key": "agentcore-backend-svc-key-001"` on all three region entries. `config.py` prefers Key Vault (`agentcore-region-registry`) and *raises* if `REGION_GATEWAY_KEY_VAULT_URL` is unset, so this is a development fixture rather than the production source. It is nonetheless a plaintext key literal in the repository and belongs on the same rotation list at lower severity.
  - FND-09.2.b — **It must not be allowed to dilute the primary item.** Two separate tickets, two severities, one rotation list.

- **FND-09.3** — Stop it recurring
  - FND-09.3.a — Add `gitleaks` as the `secret-scan` required check of FND-02.4, running on **every** PR regardless of path filter.
  - FND-09.3.b — Add a `pre-commit` hook running the same rules, so the feedback is local and not a red check twenty minutes later.
  - FND-09.3.c — Run `gitleaks detect` over the **full history** once, record the findings count, and attach it to the FND-09 ticket. That number is what a filtered export must later be checked against — and note the boundary just moved: `platform/` now contains a service lifted out of `agentcore/src/services`, so **the secret scan must run over the moved history, not only over the current tree.**

- **FND-09.4** — The remediation this exposes, named but not scheduled here
  - FND-09.4.a — Replacing `_validate_service_api_key` is a Sprint 2+ AgentCore task, specified in 07 §6.5 and not restated here: shadow-log every action for a full traffic cycle, derive the minimal scope set, replace the key with a platform-issued service-account token carrying an explicit scope set, and delete `_validate_service_api_key` with it.
  - FND-09.4.b — **Moving the region-gateway folder would achieve none of this, which is precisely why the folder stays and only the credential moves.**

**Acceptance criteria**
- A written inventory of all 27 values with their consumers exists, owned and dated by the AgentCore team.
- Every value is rotated at source, with the rotation date recorded per value.
- `git ls-files agentcore/scripts/keyvault_master.env` returns nothing, and `git check-ignore -v` on that path exits 0.
- `scripts/keyvault_master.env.example` exists with 27 keys and no values.
- The history-rewrite decision is recorded with a named owner.
- `regions.json` is on the rotation list as a separate, lower-severity ticket.
- `secret-scan` is a required check running on every PR.
- A full-history `gitleaks` scan has run and its findings count is recorded.

**Smoke tests**

```bash
# 1 · The file is gone from the index and is ignored
git ls-files agentcore/scripts/keyvault_master.env ; echo "exit=$? (1 = gone)"
git check-ignore -v agentcore/scripts/keyvault_master.env ; echo "exit=$? (0 = ignored)"

# 2 · The example survives, the secrets do not
test -f agentcore/scripts/keyvault_master.env.example && \
  grep -c "=$" agentcore/scripts/keyvault_master.env.example
# PASS: 27 keys, every one with an empty value

# 3 · The scanner is live and catches a plant
printf 'AWS_SECRET_ACCESS_KEY=AKIAIOSFODNN7EXAMPLE\n' > /tmp/plant.env && cp /tmp/plant.env ./plant.env
gitleaks detect --no-git --source . ; echo "exit=$? (non-zero = caught)"
rm ./plant.env

# 4 · The history is measured, not assumed
gitleaks detect --source . --report-path /tmp/history.json ; jq '. | length' /tmp/history.json
# PASS: a recorded number. It will not be zero. Record it and move on.
```

**Done when** — the AgentCore team confirms in writing that all 27 values are rotated, the file is untracked and ignored, and `secret-scan` blocks the next attempt.

---

### FND-10 · Branching, pull-request and review standard

| | |
|---|---|
| **Owner** | Aman |
| **Sprint** | 0 · Thu 30 Jul – Fri 7 Aug 2026 |
| **Effort** | 1.0 engineer-day |
| **Depends on** | FND-02 (the check names) |
| **Blocks** | every pull request from 10 Aug |
| **Screens** | backend only |
| **Tables** | none |

Five developers across three products with one shared database and a live production customer need one written rule set, agreed before the first parallel pull request rather than after the first conflict. This task writes `CONTRIBUTING.md` and `.github/CODEOWNERS` and configures branch protection. It is one day and it prevents a category of argument that otherwise recurs weekly.

**Subtasks**

- **FND-10.1** — Branching
  - FND-10.1.a — **Branch from `main-new`. Never from `main`.** `main-new` is the integration branch for this programme; `origin/HEAD` points at `main`, which makes the mistake easy and the wording necessary.
  - FND-10.1.b — Trunk-based with short-lived branches: `<track>/<task-id>-<slug>`, for example `fnd/fnd-03-database-foundation`, `plt/plt-04-role-bindings`. **Maximum life three working days.** A branch older than that is rebased or split, and the stand-up asks about it.
  - FND-10.1.c — Rebase onto `main-new`, never merge `main-new` into a feature branch. Merge to `main-new` by squash, with the task id first in the subject line so the log reads as the plan.
  - FND-10.1.d — Commit trailer on every commit, per the repository convention: `Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>` where an agent contributed.

- **FND-10.2** — Pull requests
  - FND-10.2.a — `.github/pull_request_template.md` with five required sections: **Task id**; **What changed**; **How it was proved** (the smoke test output, pasted); **Rollback** (one sentence — every PR has one); **Blast radius** (which products can this affect — AgentCore, Platform, Helix, or shared).
  - FND-10.2.b — Maximum **400 changed lines** excluding lockfiles, generated files and fixtures. Larger needs a stated reason in the PR body. This is a norm enforced by a bot comment, not a hard block — a schema baseline legitimately exceeds it.
  - FND-10.2.c — A PR that touches two products needs an approver from each. A PR that touches `shared/` needs an approver from **both** products, because a `shared/` change deploys into three release trains.
  - FND-10.2.d — **Any PR touching `agentcore/` states in its body whether the golden suite baseline changed, and if so why.** A silent baseline update is the way this programme's safety net gets disabled.

- **FND-10.3** — Who reviews what, across tracks
  - FND-10.3.a — `.github/CODEOWNERS`, which is also the answer to "who do I ask":

```
# .github/CODEOWNERS — a review is required from the named owner, always
/agentcore/                          @agentcore-platform-owner @aman
/agentcore/src/backend/base/agentcore/alembic/   @aditya @agentcore-platform-owner
/platform/                           @aditya
/platform/backend/alembic/           @aditya @aman
/platform/services/                  @basu @aditya
/platform/shell/                     @pranjal
/helix/core/                         @aman
/helix/core/alembic/                 @aman @aditya
/helix/gateway/ /helix/workers/ /helix/sandbox/  @basu
/helix/frontend/                     @pranjal
/shared/design-tokens/               @pranjal @aman
/shared/pcp-client/ /shared/pcp-client-ts/       @aditya @pranjal
/shared/db-conventions/              @aditya @aman     # two approvers, always
/deploy/                             @basu
/.github/                            @basu @aman
/docs/                               @delivery-lead
```

  - FND-10.3.b — **Cross-track rule, stated positively:** every developer reviews outside their own track at least twice a week. Four people who only review their own code produce four products.
  - FND-10.3.c — Name the **security reviewer** — external to the build team — who is the only approver able to re-baseline a `Depends`-chain change in the golden suite (FND-07.4.c). If that person is not yet appointed, record it as an open question with a named owner and a date; do not leave the role implicitly filled by whoever is available.
  - FND-10.3.d — Ather's PRs require a second approver for his first two weeks, from Aditya or Basu. Say this to him openly on day one; an unexplained extra reviewer reads as distrust and an explained one reads as onboarding.

- **FND-10.4** — Migration review rules — the ones that are not negotiable
  - FND-10.4.a — **`alembic heads` must return exactly one revision per lineage. Always. Three lineages, three heads, one each.** The `alembic-single-head` check enforces it and cannot be bypassed. AgentCore is verified today at 188 revisions, 1 head, 4 bases, 39 merge revisions, 0 dangling parents.
  - FND-10.4.b — **Every AgentCore schema change ships the SQLModel change and the Alembic migration in the same commit.** `command.check()` raises on any diff and `service.py:305` converts that to `RuntimeError`, halting production startup. **It bites in both directions** — a migration without a model change halts startup exactly as hard as a model change without a migration. Put this sentence in `CONTRIBUTING.md` verbatim.
  - FND-10.4.c — **No migration in this programme may carry a data backfill.** Backfills run as separate idempotent one-shot Jobs keyed on a watermark table. The reason is `_create_db_and_tables`, which fires on the first boot of every release that adds a table, causes the migration to hit `DuplicateTable`, and makes both `init_alembic` and `_run_migrations` call `command.stamp(alembic_cfg, "heads")` — marking every intervening revision applied **without executing it**. A backfill inside a migration is therefore a backfill that can be silently skipped.
  - FND-10.4.d — Every migration in the platform and Helix lineages calls its own `<product>_reconcile_grants()` as its final step. A migration without that footer is rejected at review, and CI fails it.
  - FND-10.4.e — Two approvers on any migration, one of whom is the lineage owner from CODEOWNERS. Self-merge is impossible on any branch.
  - FND-10.4.f — **Every migration touching `role`, `permission` or `role_permission` bumps `PERMISSION_VERSION` in the same commit**, CI-enforced. `clear_permission_cache` currently deletes `f"role:{role.lower()}"` while the real key is `f"role:{PERMISSION_VERSION}:{role}"`, and iterates a hardcoded `["admin","manager","developer","viewer"]`, three of which are not roles in this product — so it clears nothing today.
  - FND-10.4.g — A migration PR body pastes the output of `alembic upgrade head` **and** `alembic downgrade -1` **and** `alembic upgrade head` again, against a production restore where one exists. A migration that has never been reversed is not known to be reversible.

- **FND-10.5** — Branch protection on `main-new`
  - FND-10.5.a — Require pull requests; require one approval, two for migrations and `shared/`; dismiss stale approvals on push; require branches to be up to date; require conversation resolution; **disallow force push and deletion**; apply to administrators.
  - FND-10.5.b — Required checks, by the exact names from FND-02.4.a: `db-conditions`, `alembic-single-head`, `contract-lock`, `ports-collision`, `agentcore-golden`, `secret-scan`, plus the per-product lint and test jobs. `typecheck-agentcore-fe` and `lint-py-agentcore` are **explicitly excluded until 24 Aug** and the exclusion carries an expiry comment.
  - FND-10.5.c — Export the protection configuration to `deploy/branch-protection.json` and add a weekly CI job asserting the live configuration still matches. Protection rules get relaxed under deadline pressure and then never restored; this makes that visible.

**Acceptance criteria**
- `CONTRIBUTING.md` exists at the repository root and states: branch from `main-new`; three-day maximum branch life; the five PR sections; the four migration rules; the two-approver rule.
- `.github/CODEOWNERS` exists and every top-level directory in the CorePlatform tree has an owner.
- `.github/pull_request_template.md` exists with the five required sections.
- Branch protection on `main-new` is active, applies to administrators, and lists the six mandatory checks by exact name.
- `alembic-single-head` fails on a deliberately created second head and passes when it is merged away — both demonstrated.
- A PR attempting to merge without an approval is blocked; a self-approval is blocked.
- The security reviewer is named, or is recorded as an open question with an owner and a date.
- `deploy/branch-protection.json` exists and the weekly drift job is scheduled.

**Smoke tests**

```bash
# 1 · Protection is on and applies to everyone
gh api repos/dev-agentops/aimldevteam/branches/main-new/protection \
  --jq '{admins: .enforce_admins.enabled, approvals: .required_pull_request_reviews.required_approving_review_count, force: .allow_force_pushes.enabled}'
# PASS: {"admins": true, "approvals": 1, "force": false}

# 2 · The six mandatory checks are required by name
gh api repos/dev-agentops/aimldevteam/branches/main-new/protection/required_status_checks \
  --jq '.contexts | sort | .[]' | grep -cE "db-conditions|alembic-single-head|contract-lock|ports-collision|agentcore-golden|secret-scan"
# PASS: 6

# 3 · Single head per lineage, and the check bites
for L in agentcore platform helix; do echo -n "$L heads: "; alembic -c "$(./scripts/alembic_ini.sh $L)" heads | wc -l; done
# PASS: 1 1 1
alembic -c platform/backend/alembic.ini revision -m "deliberate second head" --head base
python deploy/scripts/check_single_head.py ; echo "exit=$? (non-zero = caught)"
git checkout platform/backend/alembic/versions

# 4 · The standard is written down where people look
grep -q "main-new" CONTRIBUTING.md && grep -q "same commit" CONTRIBUTING.md && \
  grep -q "may carry a data backfill" CONTRIBUTING.md && echo "CONTRIBUTING OK"

# 5 · Every top-level directory has an owner
for d in agentcore platform helix shared deploy docs .github; do
  grep -q "^/$d/" .github/CODEOWNERS || echo "UNOWNED: $d"; done
# PASS: no output
```

**Done when** — no commit can reach `main-new` without a review and six green checks, and `CONTRIBUTING.md` answers "which branch, how big, who reviews, what do migrations need" in one page.

---

## 3 · Sprint 0 day by day

Seven working days, five people. Each cell is what that person is doing that day; the bold items are the ones the rest of the sprint depends on.

### Day 1 — Thursday 30 July

| Who | Work |
|---|---|
| **Basu** | **09:00–13:00 the freeze window.** FND-01.1 baseline capture, FND-01.2 scaffold the CorePlatform tree, FND-01.3 `git mv model-service`. PM: FND-01.5 verification, boot model-service from its new path, lift the freeze, rebase live branches |
| **Aditya** | **Before 11:00: raise FND-03A**, the production `psql` access request. Then FND-03.1 — AgentCore's `include_object` deny-list as an isolated PR, both configure sites, no other content. PM: pair with Ather on the estate |
| **Pranjal** | FND-04.1 conventions: error envelope, the closed `code` enum, pagination, idempotency, correlation. FND-04.2 the token claim set including `cap_epoch` and `apps` |
| **Aman** | FND-07.1.a enumerate the 57 routes from `routes.tsx`; FND-07.2.a enumerate the API surface from the 51 `include_router` calls. Install Playwright — there is none today |
| **Ather** | FND-08.1 accounts, clone, `make dev` (against the pre-restructure tree until Basu lifts the freeze), log in once, click both products. 15 min with Basu on the tree |

*Gate at end of day 1: the tree exists on `main-new`, model-service answers on 8001 from its new home, and the FND-03A ticket is open with a named recipient.*

### Day 2 — Friday 31 July

| Who | Work |
|---|---|
| **Basu** | FND-02.1 hoist `.github` and archive all 31 workflows immediately in the same commit. FND-02.2 triage: resurrect `release-management-bump`, harvest four, list twenty-six for Sprint 3 deletion |
| **Aditya** | FND-03.2 — the three version tables, both new `env.py` files, three advisory lock ids, the two baseline revisions. Chase FND-03A |
| **Pranjal** | FND-04.3.a–b — discovery, identity, capabilities, tenancy and identity administration paths, with error paths on `POST /workspaces` |
| **Aman** | FND-07.1.b–e — the Playwright harness and **the normaliser**, which is the artefact the whole suite lives or dies on |
| **Ather** | FND-08.2 reading list items 1–4, in order. 1 h with Aditya on the four conditions; 1 h with Pranjal on `/platform/v1` and the mock |

### Day 3 — Monday 3 August

| Who | Work |
|---|---|
| **Basu** | FND-02.3 the per-product path filters; FND-02.4 author `pr-checks.yml` with the fourteen named checks |
| **Aditya** | FND-03.3 the two `MetaData()` declarations and the `sqlmodel` prohibition. **FND-03A answer due 17:00** — escalate to the delivery lead at 14:00 if not in hand |
| **Pranjal** | FND-04.3.c–e — the catalogue, approvals, secrets, ledger and events paths; the four maker≠checker error paths. Aditya joins for the approvals shapes |
| **Aman** | FND-07.1.f–g the judging rules and the two baselined findings; begin the three-persona capture run |
| **Ather** | FND-08.2 reading items 5–8; **the half-page write-up**, three things wrong or unclear, to the delivery lead |

*Gate at end of day 3: FND-03A is answered or formally escalated. If it is neither, it becomes a standing item in every remaining stand-up.*

### Day 4 — Tuesday 4 August

| Who | Work |
|---|---|
| **Basu** | FND-02.5 prove isolation with four throwaway PRs. Begin FND-06.1 — the 19-service compose file with its five profiles |
| **Aditya** | FND-03.4 — nine roles, the revokes, three reconcilers, default privileges, the namespace event trigger, both `*_current_org()` accessors and both `*_apply_tenancy()` functions |
| **Pranjal** | FND-04.4 the Prism mock and the seed fixture — two orgs, the Helix-only workspace, the zero-binding identity, six personas, three non-persona identities |
| **Aman** | FND-07.2 the API surface capture, including the `Depends` chain and the collection id sets; baseline the `api/cache.py` finding |
| **Ather** | **FND-06.3 — `ports.yaml` and `check_ports.py`, his first real PR.** Walk all six service Dockerfiles and `config.py` files; fix the two `settings/base.py` docstring bugs. Review with Basu PM |

### Day 5 — Wednesday 5 August

| Who | Work |
|---|---|
| **Basu** | FND-06.2 the nginx config; FND-06.4 the one-command bootstrap and the four `make` verbs |
| **Aditya** | FND-03.5 the four condition tests, **Ather driving**; FND-03.6.a–b the scratch database with all three lineages |
| **Pranjal** | FND-04.5 freeze the contract, the three byte-identical copies, the `contract-lock` check, the Redoc render. Begin FND-05.1 design tokens |
| **Aman** | FND-07.3 the schema and seed capture — 69 tables, the five alembic-graph numbers, row counts and digests. FND-05.4 `db-conventions` begins |
| **Ather** | Pairing with Aditya on the condition tests. **First PR merges today or tomorrow** |

*Gate at end of day 5 — the descope decision point. If FND-04 is not frozen or FND-03.5 is not green, apply the ladder in §1 now, not on Friday.*

### Day 6 — Thursday 6 August

| Who | Work |
|---|---|
| **Basu** | FND-06.5 the same-origin Playwright test, including the negative case and the zero-CORS-preflight assertion |
| **Aditya** | **FND-03.6.c — restart AgentCore against a database containing `helix_probe`, `platform_probe` and both foreign version tables, and watch it boot.** This is the single most important five minutes of the sprint |
| **Pranjal** | FND-05.1 finish the tokens — px not rem, the exclusion-list test, the `[M]/[D]/[P]` provenance annotations. FND-05.2 `pcp-client` begins |
| **Aman** | FND-07.4 wire `agentcore-golden` into CI; FND-07.5 the three deliberate breaks. FND-10.1–10.3 `CONTRIBUTING.md` and `CODEOWNERS` |
| **Ather** | Condition tests with Aditya, second day |

### Day 7 — Friday 7 August

| Who | Work |
|---|---|
| **Basu** | Fix whatever the exit-gate dry run finds. Confirm `make dev` from a clean clone on a machine that has only Docker |
| **Aditya** | FND-03 acceptance walk-through; record the FND-03A ruling and its consequence; confirm Ather's Sprint 1 tasks in writing |
| **Pranjal** | FND-05.2 finish `pcp-client`; FND-05.3 `pcp-client-ts` **if the ladder has not cut it** |
| **Aman** | FND-10.5 branch protection on `main-new`; export `branch-protection.json`; schedule the drift job. **Run the exit gate** |
| **Ather** | FND-07.1.a and FND-07.3.c with Aman — route enumeration and seed fixtures |

**14:00 Friday 7 August — the exit gate is run, in front of all five, as a single scripted pass. 16:00 — the go/no-go call.**

---

## 4 · The Sprint 0 exit gate

Every criterion is a command with a binary answer. **No criterion here requires judgement**, and that is deliberate: an exit gate a delivery lead can argue their way through is not a gate.

Run `make sprint0-gate`, which executes the following in order and prints one line per criterion.

| # | Criterion | Command | Pass |
|---:|---|---|---|
| 1 | The CorePlatform tree exists on `main-new` | `deploy/scripts/check_tree.sh` | all 20 directories tracked |
| 2 | `model-service` is at `platform/services/` on 8001, history intact | `git log --follow …` + `curl :8001/health` | count > 1 and a 2xx |
| 3 | No file under `agentcore/src/backend` or `agentcore/src/frontend` changed except `alembic/env.py` | `git diff --stat` vs the day-1 baseline | one file only |
| 4 | `.github` is at the root; only intended workflows are live | `ls .github/workflows/*.yml` | ≤ 6 files, 26 archived |
| 5 | Product CI isolation holds | the three `gh pr checks` greps of FND-02 | 0, 0, 1 |
| 6 | **FND-03A is answered, with the ruling recorded** | `grep RULING: docs/evidence/FND-03A-pg-roles.md` | one line, dated and named |
| 7 | **Condition 1** — three distinct version tables, three distinct lock ids | `pytest -k version_tables or advisory_lock` | green |
| 8 | **Condition 2** — the filter is in all three `env.py`, at both AgentCore sites | `pytest -k include_object` | green |
| 9 | **Condition 2** — **AgentCore boots with foreign tables present** | `pytest -k boots_with_foreign_tables` | green |
| 10 | **Condition 2** — no lineage autogenerates a foreign `drop_table` | `pytest -k no_foreign_drop` | green, all three |
| 11 | **Condition 3** — the three metadata registries are disjoint | `pytest -k registries_are_disjoint` | green |
| 12 | **Condition 3** — `sqlmodel` absent from both packages' dependency trees | `pytest -k no_sqlmodel` | green |
| 13 | **Condition 4** — grants are namespace-exclusive | `pytest -k namespace_exclusive` | green |
| 14 | **Condition 4** — no application role is privileged | `pytest -k no_role_is_privileged` | green |
| 15 | The namespace event trigger refuses the wrong creator | `psql -U agentcore_app -c "CREATE TABLE helix_x…"` | SQLSTATE 42501 |
| 16 | Exactly one Alembic head per lineage | `alembic heads` × 3 | 1, 1, 1 |
| 17 | `contract.lock.json` is valid and complete | `redocly lint` + `check_examples.py` | 0 errors, 0 warnings |
| 18 | The mock answers on 8007 with the seeded world | the three `curl … jq -e` of FND-04 | three OK |
| 19 | The seed contains a Helix-only workspace and a zero-binding identity | `jq` on `seed.json` | both present |
| 20 | The contract freeze bites | `oasdiff breaking` on a doctored copy | non-zero exit |
| 21 | Design tokens contain **no `rem`** | `grep -E "[0-9.]+rem" dist/tokens.css` | no output |
| 22 | Design tokens override **no functional colour** | `grep -E "datatype|jse|node|status|ag-theme"` | no output |
| 23 | `pcp-client` refuses L2 for AgentCore; mutations fail closed | `pytest shared/pcp-client/tests` | green |
| 24 | 19 compose services; `--profile min` brings up exactly 10 | `docker compose ps` | 19 and 10 |
| 25 | One database named `agentcore`, six extensions, pgvector ≥ 0.8 | `psql` × 2 | as stated |
| 26 | Ports agree four ways, no collisions, and the check bites | `check_ports.py` twice | clean, then non-zero |
| 27 | **One login carries into both products; `:3000` direct still prompts** | `playwright test same_origin.spec.ts` | 3 passed |
| 28 | Golden baselines exist: 57 routes × 3 personas, 51 routers, 69 tables | `jq` × 3 | 57, complete, 69 |
| 29 | The golden net catches a removed `Depends` | the FND-07.5 drill | fails as designed |
| 30 | Branch protection is on, applies to admins, lists six checks by name | `gh api` × 2 | true and 6 |
| 31 | `CONTRIBUTING.md` and `CODEOWNERS` exist; every top directory is owned | `grep` loop | no unowned |
| 32 | `keyvault_master.env` is untracked and ignored; `secret-scan` is required | `git ls-files` + `gh api` | gone and required |
| 33 | Ather's first PR is merged and his check is green and required | `git log` + `gh api` | both true |

### 4.1 What happens if the gate is not green on 7 August

**Sprint 1 does not start on Monday 10 August in its planned shape.** That is the rule, agreed in advance, and it exists because the alternative — starting four parallel tracks on a foundation that does not hold — converts a two-day slip into a three-week rework in September. The response is graded by *which* criterion is red.

**Red on 6, 7, 8, 9, 10, 11, 12, 13 or 14 — the four conditions, or the `pg_roles` answer.** **Full stop.** Sprint 1 does not begin. All five developers work criterion 9 and 10 first — those two are the ones whose failure mode is production refusing to start — then the rest, until green. The cost is 1–2 days of Sprint 1, absorbed by descoping the lowest-priority Sprint 1 item, and it is the cheapest 2 days this programme will ever spend. **There is no version of this where the sprint proceeds with a red condition and fixes it later**, because every table created in the meantime is a table created outside the guarantee, and retrofitting `org_id`, composite keys and `FORCE` RLS across a fortnight's output is a rewrite, not a fix.

*One narrow exception, stated so it is not invented under pressure:* if criterion 6 is red only because **access has not been granted** — the query has not been run because nobody could run it — and every other condition is green, Sprint 1 **may** begin on the platform and Helix tracks, because those tables are new and their isolation is unaffected by AgentCore's role. It may **not** begin on anything that asserts a product-to-product boundary, and the permitted wording of §FND-03A.2.c governs every status report until the answer arrives. FND-03A becomes a daily escalation to the partner.

**Red on 17, 18, 19 or 20 — the contract.** Sprint 1 begins one day late, on Tuesday 11 August, with all five on FND-04. A contract that is 90% frozen is worse than none: four people will code against the 90% and discover the 10% in Sprint 2, which is precisely the parallelism failure this task exists to prevent.

**Red on 27 — same-origin login.** Sprint 1 begins on time. This is a nginx configuration problem, not an architecture problem, and it blocks demonstration rather than development. Fix it in Sprint 1 week 1 with a named owner and a Friday deadline.

**Red on 28 or 29 — the golden net.** Sprint 1 begins on time **for the platform and Helix tracks only.** **No AgentCore file may be modified until the net is green.** That is the whole point of the net: without it, "nothing breaks" is unverifiable, and this programme has a live customer. Basu's Sprint 1 AgentCore decoupling work is the first thing gated by this, so he joins Aman on FND-07 until it passes.

**Red on 21, 22, 23, 24, 25, 26 or 31 — packages, environment, standard.** Sprint 1 begins on time; the item carries into Sprint 1 week 1 with a named owner and a Wednesday deadline. None of these blocks correctness; all of them cost velocity, and velocity lost in week 1 is recoverable in a way correctness is not.

**Red on 32 — secrets.** Sprint 1 begins on time. FND-09 is not on this programme's critical path and is not funded from its budget. It **is** escalated to the partner on 10 August as an open security incident, and it stays in every weekly status until closed.

**The one thing that may not happen** is the gate being run, found amber, and declared green by a person under schedule pressure. That is why every criterion is a command whose output is pasted into the sprint record rather than a statement someone makes in a meeting.

---

## Risks specific to this workstream

**The sprint has 0.5 days of slack and one dependency it does not control.** 34.5 days of specified work against 35.0 of capacity is a 98.6% load factor, and FND-03A's *effort* is half a day while its *lead time* belongs to whoever administers a production Azure Flexible Server. If that access takes four days, criterion 6 is red on Friday through nobody's fault. **Mitigation:** raise it before 11:00 on day one, escalate at 14:00 on day three, and pre-agree the narrow exception in §4.1 so the decision is not taken under pressure.

**Ather is 20% of the headcount and 3 of his 7 days are ramp-up.** The sprint is really four experienced developers plus a fifth who becomes productive on day four. If his environment does not come up on day one — a plausible failure on Windows with 19 containers — the 3-day ramp becomes 4 and his `ports.yaml` PR slips out of the sprint. **Mitigation:** accounts requested 29 July; `make dev` on day one is his only day-one deliverable; his first task is deliberately one that touches no product code.

**The golden suite normaliser is a two-sided trap and there is no third option.** Strip too much and every AgentCore change passes; strip too little and the suite is red on unrelated commits and the team routes around it within a fortnight. There is no test for "is this normaliser calibrated correctly" — only judgement, on a suite built in four days against a codebase with zero prior test infrastructure. **Mitigation:** every normalisation rule carries a comment naming the observed instability it removes; the three deliberate breaks of FND-07.5 are run and evidenced; nightly runs against unchanged `main-new` catch over-sensitivity in the first week.

**AgentCore has no tests at all, and this sprint assumes we can build the first ones in five days.** `find agentcore/src -type d -name tests` returns nothing. There is no Playwright config, no pytest suite, no fixtures, no seeded database, and the dormant workflows reference test directories that do not exist. Five days to a working three-artefact regression net over 57 routes, 51 routers and 69 tables is an honest estimate and not a comfortable one. **Mitigation:** FND-07.4 is item 3 on the descope ladder, and the two artefacts kept — routes and API surface — are the two that catch what Sprint 1 is most likely to break.

**Hoisting `.github` turns on 31 workflows that have never run against a repository they no longer describe.** They publish to PyPI, build Dockerfiles that do not exist, restart a HuggingFace Space with a missing script, and test directories that are absent. Turning them on naively produces 31 red checks on day one and teaches five people to ignore CI permanently. **Mitigation:** FND-02.1.b archives all 31 in the same commit that hoists them, so reactivation is additive and deliberate.

**The four conditions can be implemented and still not hold.** Condition 4 rests entirely on FND-03A. If AgentCore connects as an administrator, `test_grants_are_namespace_exclusive`, `test_no_role_is_privileged` and `test_force_rls_on_every_tenant_table` **all pass while proving nothing about the boundary between products** — an admin reads every table regardless of grants, and `BYPASSRLS` voids `FORCE RLS` while every policy still appears to exist. **Mitigation:** `test_fnd_03a_caveat_is_visible` prints the caveat verbatim; the permitted wording is circulated to whoever writes the client status report on 30 July. **A green suite must never be quotable as evidence of something it does not test.**

**A production hotfix during the four-hour freeze window has nowhere to go.** AgentCore serves Motherson. The freeze queues any hotfix until the restructure lands and then requires it to be re-cut against a moved tree. **Mitigation:** the window is four hours, on a Thursday morning, announced twice, with the on-call informed explicitly rather than by broadcast.

**An external build pipeline could turn `git mv model-service` into a deployment incident.** The in-repository search finds nothing — no workflow references `src/services` — but an Azure DevOps pipeline or a runbook outside this repository would not appear there, and **no Dockerfile exists for the monolith at all**, which proves that at least some of the production build lives somewhere we cannot see. **Mitigation:** FND-01.3.f asks the question in writing before merge; the move is a one-line revert if the answer arrives late and badly.

**Advisory lock id 880412 is proposed and verified against nothing.** Under three databases a collision would have been harmless. Under one database the three ids share one keyspace, and a collision lets a Helix migration silently block an AgentCore deploy for the full 60-second `lock_timeout` and then fail it. **Mitigation:** `test_advisory_lock_ids_are_distinct` proves the three differ from each other; it cannot prove 880412 is free of some other tenant of the same database. That is an open question below.

**Design tokens ship in Sprint 0 and the brand ruling has not arrived.** Six tokens are placeholders, no PwC brand manual is on this machine, and the three-orange question is unresolved. If the ruling lands late and differs from `#D04A02`, every component built on the token package changes colour — which is cheap — but any component that hardcoded a hex instead of a token does not. **Mitigation:** the `[M]/[D]/[P]` provenance annotation on every token; a lint rule in Sprint 1 forbidding raw hex in either new frontend.

**Everything in Sprint 0 is foundation, and foundation is invisible.** On 7 August there is no screen a client can look at. If leadership measures Sprint 0 by demonstrable product, it will read as a lost week. **Mitigation:** the exit gate is 33 binary criteria and the demonstration on 7 August is criterion 27 — one login, two products, no second prompt — which takes eleven seconds and is the entire thesis of the platform.

---

## Open questions

**BLOCKING, and it sits above everything else on this page.** **What database role does AgentCore connect to PostgreSQL as in production?** FND-03A raises it on 30 July and needs it by 3 August. Until it is answered, Condition 4 is unverified, the grant tests pass while proving nothing about the product boundary, and **no document in this set may claim the tenancy boundary between products is enforced**. Related and nearly as urgent: does that role *own* the 69 existing tables, or is ownership held elsewhere — which decides whether a Gate 0.5 ownership transfer is needed and how large it is. *Owner: Aditya. Due: Mon 3 Aug 17:00.*

**Is advisory lock id `880412` genuinely free?** It is proposed for Helix and verified against nothing. Under one database the three ids share one keyspace. Confirm no other tenant of this database uses it and check the answer in. AgentCore's `112233` is verified at `alembic/env.py:95` and must not change. *Owner: Aditya, with the FND-03A session. Due: 3 Aug.*

**Does any production runbook, Azure DevOps pipeline or `docker build` script outside this repository reference `src/services/model-service`?** The in-repository search returns zero matches across all 31 workflow files, but an external pipeline would not appear there — and it is the only thing that could turn a `git mv` into a deployment incident. *Owner: Basu, asked in writing on 30 Jul. Due: 31 Jul 12:00.*

**What actually runs the AgentCore monolith on 7860 in production?** There is no Dockerfile for it anywhere in the repository — `find . -name "Dockerfile*"` returns six files, all under `src/services/` — and the only `uvicorn.run` (`main.py:516`) binds `127.0.0.1` with `reload=True`. This must come from the deployment pipeline. It matters to Sprint 0 because FND-06 builds a local compose file that has to approximate it. *Owner: AgentCore platform owner. Due: Sprint 1 week 1.*

**What is the Flexible Server tier and its configured `max_connections`?** The connection budget is now shared across one server by AgentCore's pool — 20 plus 30 overflow per worker across `(cpu_count() * 2) + 1` workers — plus the control plane plus five Helix services. It cannot be sized without this, and a Burstable tier would additionally disable the built-in PgBouncer, which the tenancy contract depends on. **Do not invent a number.** FND-03A.1.d collects it while the production session is open. *Owner: Aditya. Due: with FND-03A.*

**Is `ltree` permitted via the Azure `azure.extensions` allowlist, and is the deployed `pgvector` ≥ 0.8?** Both now land in AgentCore's own database rather than a separate one, which makes this a materially different change-advisory conversation from any already filed. `pgvector 0.8` is a hard floor. If DBA policy refuses `ltree`, `scope_path` degrades to `text` with `text_pattern_ops` and prefix `LIKE` — identical client API, different index characteristics — and that fallback must be ruled before the platform lineage lands. **File the allowlist change on the first day of Sprint 0**; it has weeks of lead time. *Owner: infrastructure owner. Filed: 30 Jul.*

**Does "a full stable release cycle" — the precondition for moving `mcp-service` — have a defined meaning inside a 34-day programme?** The governing ruling says model-service moves first and alone, with mcp-service following after a full stable release cycle. This plan schedules the mcp-service move for Mon 24 Aug, eleven working days later, on the reading that a soak period is what was meant. If it means a production release of AgentCore that has not yet been scheduled, the date moves. *Owner: architect. Due: Sprint 1 week 1.*

**Who is the security reviewer, external to the build team?** FND-07.4.c makes them the only approver able to re-baseline a `Depends`-chain change, and FND-10.3.c names the role. Nobody is appointed. Procurement for penetration testing has weeks of lead time and appears in no plan. **Unknown — must be obtained.** *Owner: delivery lead. Due: Sprint 1 week 1.*

**Is `#D04A02` the ratified PwC primary?** Three PwC oranges are in live official use and neither supplied PDF is a brand manual, so clear-space rules, minimum sizes, forbidden usages and any dark palette are unknown. `#D04A02` is the Office theme `accent1` and the only one of the three passing WCAG AA for normal text on white, at 4.50:1 — by four thousandths. The token package ships on that recommendation with six tokens marked as placeholders. **The manual, an SVG wordmark with a knockout variant, and a dark-palette ruling must be obtained from PwC Brand.** *Owner: partner. Requested: week 1 of Sprint 0.*

**Are the three frontend dev ports 3000 / 3100 / 3200 acceptable**, given AgentCore's `CORS_ALLOWED_ORIGINS` already names `http://localhost:3000`? Same-origin through nginx makes the question mostly moot in development, but it is worth a ruling before three teams hardcode them. *Owner: Basu. Due: with FND-06.*

**Is the history of `keyvault_master.env` rewritten, or accepted as permanently compromised?** Rewriting invalidates every clone and all twenty-plus open branches and does not recover values already copied. The recommendation is rotate, gitignore, do not rewrite. The decision needs a named owner either way, and it gates any filtered export — noting that the export boundary just moved, because `platform/` now contains a service lifted out of `agentcore/src/services` and **the secret scan must run over the moved history, not only over the current tree**. *Owner: AgentCore team. Due: 7 Aug.*

**Do `package` and `product_release` stay AgentCore-owned, or become `platform_package` / `platform_product_release`?** All five database-backed services call `sync_packages_to_db()` at startup, wrapped in `try/except`, so under per-product grants a moved service loses that write and **fails silently** — the service still boots and simply stops updating its inventory, which is the worst kind of stop. Sprint 0 does not create these tables and does not need the answer, but FND-03.4.d's checked-in AgentCore table list is where the answer lands. Decide explicitly: a documented, test-asserted single-line grant exception now, or the table move at P1. *Owner: architect. Due: Sprint 1.*

**Is the per-product `platform_` SELECT allow-list one shared list or per-product?** FND-03.5.e's `test_grants_are_namespace_exclusive` reads `shared/db-conventions/l2_read_allowlist.txt` and CI asserts the granted set equals it exactly. **Per-product is tighter and is the recommendation**, and CI must assert whichever is chosen. Sprint 0 ships the file with the mechanism and an empty list, because no `platform_` table exists yet to read. *Owner: architect. Due: Sprint 1, before the first `platform_` table lands.*

