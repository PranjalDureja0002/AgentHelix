# 10 · Workstream FE — The Three Frontends and the PwC Design System

**Owner: Pranjal (substrate), then every developer for their own screens · Sprints 0–3 · Prefix `FE`**

This workstream builds the floor that 223 screens stand on, and nothing else. It does not build the screens: each developer builds the screens for their own domain, on their own track, out of their own budget, which is the only shape that fits five people and 183 net-new surfaces into thirty-four working days. What `FE` owns is the substrate that makes those five parallel efforts add up to one product rather than to five — one token package expressed in **px and never `rem`**, because AgentCore sets `html { font-size: 14.5px }` at `src/style/index.css:9` and a `rem`-based scale therefore renders 9.4% smaller there than in Helix; one component library, `@pwc/ui`, extracted from AgentCore's thirty-nine `components/ui/*` primitives rather than copied, because the only argument that ever favoured copying was a constraint that has been lifted; one shell at `platform/shell` on port 3100 owning login, the product picker and every administration screen; one origin, `http://localhost` through a local nginx, because different ports are different origins, the session cookie is not sent across them, and product switching silently breaks in a way that looks like the system working as designed; and one set of universal behaviours — *the interface never enforces, it only reflects*; *Access Denied is a first-class screen*; *a valid-but-foreign identifier returns a 404 shaped identically to a genuine one* — built once as shared components instead of re-argued on each of 223 screens. This document also carries the **full screen register**: all 223 screens with capability group, navigation area, priority, owning developer, workstream and sprint. That register is the completeness backstop for the entire implementation plan, and it is the reason this document is long. Its arithmetic reconciles exactly to Doc 16's published totals — 39 P0, 90 P1, 67 P2, 27 P3 — which is the only available proof that no screen was quietly dropped between the specification and the plan. **The workstream does not fit its budget. The register funds `FE` at 4.0 engineer-days; the substrate specified below is 27.25. §1.3 states the overflow, prices three tiers, and publishes the cut ladder.**

> **Governing documents.** [07 · The Target Architecture](../07_Platform_Control_Plane.md) §7 governs the shell, the rendering strategy, the navigation ruling, the terminology and the restyle, and wins wherever this document disagrees with anything. [04 · The PwC Design System and the Two-Product Theming Strategy](../04_PwC_Design_System_and_Theming.md) governs every token value, the exclusion list and the five-step restyle order. [clarifications2.0.md](../clarifications2.0.md) Part 3 governs the folder tree, Part 4 the three-frontend ruling, Part 5 the ports and Part 6 the development URL. [Doc 16 · Product & UI/UX Strategy](../../../helixdocx/helixdocx/16_Product_UIUX_Strategy_and_Platform_Design.md) §4, §6, §8 and §T govern the navigation architecture, the screen inventory, the per-persona landing rules and the adopted interaction patterns. [00 · Plan Overview and Sequencing](00_Plan_Overview_and_Sequencing.md) governs prefixes, the calendar, the gates and the definition of done. [01 · Sprint 0 · Foundation](01_Sprint0_Foundation.md) governs what Sprint 0 actually funds.

---

## Summary — every task in this workstream

| Task | Title | Owner | Sprint | Days | Charged to | Depends on |
|---|---|---|---|---:|---|---|
| **FE-01** | `@pwc/design-tokens` — the package, its build, its provenance annotation and its exclusion gate | Pranjal | 0 | 2.5 | **FND-05.1** | FND-01 |
| **FE-02** | Three frontends, one origin — the scaffold and the same-origin proof | Pranjal · Basu | 0 | 1.0 | **FND-06** *(shell app: unfunded — see R1)* | FND-01, FE-01 |
| **FE-03** | Token consumption in all three apps · the purge-trap gate · the hard-coded-colour gate | Pranjal | 1 | **2.0** | FE | FE-01, FE-02, FND-07 |
| **FE-04** | Storybook and the per-component visual-regression baseline — 39 components × 2 themes | Pranjal | 1 | **3.0** | FE | FE-03 |
| **FE-05** | AgentCore navigation prerequisites — `NavItem[]`, `rootVisiblePermissions`, `/cost-limits`, the `LoginPage` `ReferenceError` | Pranjal *(Basu reviews)* | 1 | **3.0** | FE | FND-07, FE-04 |
| **FE-06** | `@pwc/shell` — login, product picker, entitlement gate, break-glass door | Pranjal | 1 | **3.0** | FE | FE-02, FE-03, PLAT identity |
| **FE-07** | The persistent 48px chrome as one shared component | Pranjal | 1–2 | **3.0** | FE | FE-06, PLAT `/me/capabilities` |
| **FE-08** | The universal-rule primitives and the state screens | Pranjal | 1–2 | **2.5** | FE | FE-03, FND-04 error envelope |
| **FE-09** | `@pwc/ui` — extract the 39 primitives out of AgentCore | Pranjal *(Basu reviews)* | 2 | **3.0** | FE | FE-04 green |
| **FE-10** | `@pwc/platform-screens` — the shared route subtree and the two sidebar groups | Pranjal | 2 | **1.5** | FE | FE-05, FE-09, PLAT screens |
| **FE-11** | The dense administration grid standard | Pranjal | 2 | **1.5** | FE | FE-09 |
| **FE-12** | The AgentCore restyle, steps 2–5 — authored by FE, landed by DECO | Pranjal authors · Basu lands | 3 | **2.5** | FE | FE-03, FE-04, D30 ruling |
| **FE-13** | The terminology rename, through i18n values only | Pranjal | 3 | **0.75** | FE | FE-04, D24 ruling |
| **FE-14** | Accessibility conformance and the screen-register close-out | Pranjal | 3 | **1.5** | FE | FE-07, FE-08, FE-11 |
| | **Charged to the `FE` budget** | | | **27.25** | | |
| | **Funded in Sprint 0 under `FND`** | | | *(3.5)* | | |
| | **Specified total** | | | **30.75** | | |

---

## 1 · The budget, and the overflow, stated before anything else

### 1.1 What the register funds

`00_Plan_Overview_and_Sequencing.md` §8 assigns `FE` **4.0 engineer-days**, Pranjal, Sprints 0–1, "then distributed in-track". Checked against the register's own arithmetic, those 4.0 days sit in Sprints 1–3, not in Sprint 0: PLAT 27.0 + 10.0, DECO 13.0, CONN 14.0 + 17.0, GRAPH 6.0, ATLAS 15.0, AUTO 6.0, LIFE 12.0, GATE 11.0, FE 4.0 = **135.0**, which is exactly the Sprints 1–3 capacity. The Sprint 0 token work is funded separately, inside `FND-05.1`, out of Pranjal's 4.0 Sprint 0 days.

### 1.2 The arithmetic

```
FE budget, from the register                              4.00 engineer-days
Substrate specified in this document (FE-03 … FE-14)     27.25 engineer-days
                                                        ──────
OVERFLOW                                                +23.25 engineer-days   (+581%)
```

That is 23.25 days that must come from somewhere, and there is nowhere in a plan that balances to 170.0 against a budget of 170.0. Taken from the other tracks it is 17.2% of Sprints 1–3. Taken from nowhere it is 23.25 days of work that happens anyway, unplanned, inside other people's estimates — which is the failure mode this document exists to prevent, because the substrate is the thing that everybody assumes somebody else built.

**This is not a padded estimate and the compression rules of the brief have already been applied.** UI scaffolding is compressed 3–5× throughout: thirty-nine Storybook stories are priced at 1.5 days, not the five a human would take. What is *not* compressed is the work that does not compress — a codemod against a live production frontend with no test suite, an extraction that rewrites hundreds of import paths inside files AgentCore ships from, and the authoring of the first visual-regression baseline the product has ever had. Those are priced honestly, per the brief's instruction.

**The honest reading of the 4.0-day figure is that it prices the token package and nothing else.** `FND-05.1` alone is 2.5 days. What the register calls `FE` is, at 4.0 days, roughly "tokens plus a week of goodwill".

### 1.3 Three tiers, and the cut ladder

Rather than compress silently, the substrate is priced in three tiers so the delivery lead can buy exactly as much of it as the programme can afford.

| Tier | What it buys | Tasks | Days | If it is not bought |
|---|---|---|---:|---|
| **Tier 0 · The demo cannot happen without it** | One login across both products; the chrome that stamps every action with its authorising binding; the disabled-with-reason control and the Access Denied screen that eleven of the 21 demo steps depend on; the token package actually applied; the two live auth defects closed | FE-03 (2.0) · FE-05.1+.2 (0.5) · FE-06 (3.0) · FE-07 core (2.0) · FE-08 core (1.5) | **9.00** | The 4 Sep demo has no login, no scope switcher, and every deny path is a blank page |
| **Tier 1 · Stops the two products drifting** | The per-component baseline, the nav registry, the `@pwc/ui` extraction, the shared route subtree, the grid standard, and the remainder of the chrome and state screens | FE-04 (3.0) · FE-05.3+.4 (2.5) · FE-07 rest (1.0) · FE-08 rest (1.0) · FE-09 (3.0) · FE-10 (1.5) · FE-11 (1.5) | **13.50** | Two shadcn forks by October; every subsequent shared screen costs twice |
| **Tier 2 · Brand, vocabulary and accessibility** | The AgentCore restyle steps 2–5, the terminology rename, the accessibility pass and the register close-out | FE-12 (2.5) · FE-13 (0.75) · FE-14 (1.5) | **4.75** | AgentCore stays Motherson red beside a PwC-orange Helix, on one origin, on one screen |
| | **Total** | | **27.25** | Equal to FE-03…FE-14, by construction |

**Even Tier 0 alone is 9.00 days against a budget of 4.00.** There is no version of this workstream that fits.

**The cut ladder, decided now rather than in the last week of August.** Cut in this order and no other:

| Order | Cut | Saves | Consequence, stated plainly |
|---:|---|---:|---|
| 1 | FE-13 terminology rename | 0.75 | AgentCore says "Department" while Helix says "Workspace", on one origin. Embarrassing in a demo, not dangerous |
| 2 | FE-12.4 the radius flip | 0.50 | AgentCore keeps 7.25px corners beside Helix's 2px. Visible; harmless |
| 3 | FE-11 the grid standard | 1.50 | Every administration table is re-invented per screen; five slightly different tables ship |
| 4 | FE-12.3 the font swap | 0.75 | AgentCore keeps Inter from `fonts.googleapis.com`. **Note this breaks air-gapped deployment**, which is a sales constraint rather than a demo one |
| 5 | FE-14 accessibility pass | 1.50 | The product ships without a keyboard, contrast and reduced-motion audit. Record it as accepted risk in writing, with a name against it |
| 6 | FE-10 `@pwc/platform-screens` | 1.50 | The shared administration screens exist only inside the shell at `/platform`; AgentCore's sidebar does not gain Administration. 07 §7.2's headline — *"the control plane is giving AgentCore a capability it has never had"* — is not demonstrable |
| 7 | FE-09 `@pwc/ui` extraction | 3.00 | Helix copies the 39 components. **This is a one-way door**: the copies diverge from the moment they are made, and the client is paying specifically to prevent that |
| 8 | **STOP** | | Everything below this line is not cuttable |
| — | FE-03, FE-04, FE-05.1, FE-05.2, FE-06, FE-07, FE-08 | | Each is a hard prerequisite of at least two other tracks, or of the demo, or of not breaking production |

**What may never be cut, restated so nobody negotiates it in a stand-up.** The `px`-not-`rem` rule. The functional-colour exclusion gate. The purge-trap CI job. The `LoginPage` `ReferenceError` fix. The `/cost-limits` route guard. The one-origin nginx. The disabled-with-reason control. Cutting any of those does not save time; it moves a defect into September or, in two cases, into production.

---

## 2 · The architecture, in one page

### 2.1 Three frontends, five packages, one origin

`clarifications2.0.md` Part 4 rules three frontends and gives the commercial reason as well as the technical one: one bundle would mean one release train, so no Helix fix could ship without redeploying AgentCore, and neither product could be sold without shipping the other's code. 07 §7.1 rules the rendering strategy — **shared build-time React packages**, five of them — and rejects module federation and iframes on named failure modes.

```
                       http://localhost          (dev, one origin, local nginx :80)
                https://coreplatform.pwc.com     (prod, one origin, nginx / Front Door :443)
                                │
        ┌───────────────┬───────┴────────┬──────────────────┬────────────────┐
        │               │                │                  │                │
   /  → shell      /app → agentcore  /helix → helix    /platform → subtree  /ops → separate app
   :3100                :3000            :3200          spliced into        Root only
                                                        whichever SPA
                                                        is mounted

   ┌──────────────────────────── shared build-time packages ────────────────────────────┐
   │  @pwc/design-tokens     MANDATORY   px palette · type · space · radius · elevation │
   │  @pwc/ui                RULED       the 39 components/ui/* lifted out of AgentCore │
   │  @pwc/platform-client   FND-05.3    typed client over /platform/v1 + CapabilityGate│
   │  @pwc/platform-screens  FE-10       the shared administration route subtree        │
   │  @pwc/shell             FE-06       login · product picker · My Work               │
   └────────────────────────────────────────────────────────────────────────────────────┘
```

**Why `/platform` is a route subtree and not a fourth SPA.** It is spliced into whichever product router is mounted, which is what preserves the persistent chrome and the global `⌘K` across it. A separate SPA would remount the shell on every navigation into Administration, and the command palette would stop working exactly where an administrator most needs it. **`/ops` is the one genuinely separate application**, because Root's Platform Operations console — eight screens including Schema Migration State — must stay usable when the tenant apps are down or mid-migration. A console that cannot be reached during the incident it exists to diagnose is not a console.

**Module federation is rejected on a demonstrable failure mode, not a preference.** On Vite 6 it requires singleton negotiation across React, TanStack Query, Zustand and **17 `@radix-ui/react-*` packages** whose composition is context-based. A `Trigger` from one React instance placed inside a `Root` from another **silently does nothing** — no error, no warning, no console message — and with **zero `*.stories.*` files in the repository** (verified: `find agentcore/src/frontend -name "*.stories.*"` returns 0) there is nothing that would catch it. **Iframes are rejected** because they kill the mandated global `⌘K`, clip Radix portals at the frame boundary, and turn every deep link into a two-level URL problem, which collides directly with Doc 16's IA rule that every detail view is a route.

### 2.2 The nginx path map, and why same-origin is the whole mechanism

```nginx
# deploy/nginx/dev.conf — FND-06.2, reproduced here because FE depends on every line of it
server {
  listen 80;
  server_name localhost;
  proxy_http_version 1.1;
  proxy_set_header Upgrade    $http_upgrade;      # Vite HMR needs websockets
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

**Different ports are different origins.** The browser's origin is the `(scheme, host, port)` triple, so `localhost:3100` and `localhost:3000` are two sites as far as cookie policy is concerned. AgentCore's session cookie `access_token_ag` is set with `path: "/"`, `sameSite: "lax"` and **no `domain` attribute** — a host-only cookie. Log in at `:3100`, click "AgentCore", land on `:3000`, and the cookie is simply not sent. The user is asked to sign in again, product switching is broken, and **the bug is the system working exactly as specified**, which is why nobody finds it by reading the code.

Three further properties fall out of the one origin for free, and each of them would otherwise be a task:

- **One `localStorage`.** AgentCore persists its theme under `isDark` and `themePreference`. Under one origin a user who sets dark mode in AgentCore and switches to Helix is not handed a white screen; they simply are not, without anyone writing a theme-synchronisation protocol.
- **CORS disappears.** AgentCore's `CORS_ALLOWED_ORIGINS` defaults to `http://localhost:3000`; same-origin requests never trigger a preflight at all, so that configuration never needs touching.
- **Relocating AgentCore under `/app` is one constant.** `BASENAME` in `src/customization/config-constants.ts` is `export const BASENAME = "";` — verified at line 1 — and it is already threaded through the router. This is the cheapest structural change in the entire front-end plan.

**And production needs no edit to a shipped file.** `agentcore/src/frontend/nginx.conf` already ends with `include /etc/nginx/extra-conf.d/*.conf;` inside its `server` block — verified at line 23 — so `/helix`, `/platform` and `/ops` are dropped-in files rather than a modification to a config AgentCore ships.

> **The standing instruction to every developer on every track: never open three Vite servers on their own ports and expect login to carry.** It will appear to work for anything that does not cross a product boundary, and it will fail precisely at the moment being demonstrated on 4 September. Run `docker compose --profile min up` and browse `http://localhost`. The one permitted alternative is FND-06.2.d — point the shell's Vite dev server at the other two through its built-in proxy and browse `http://localhost:3100`, which is the same single-origin effect with one less container.

---

## 3 · The universal rules — built once, obeyed on 223 screens

These are not guidelines. Each is a shared component with a name, a props contract and a test, and a screen that re-implements one locally fails review. They are collected here because they appear on nearly every screen in the register and because the cost of getting them wrong is paid 223 times.

### 3.1 The interface never enforces, it only reflects

> A control the acting subject may not use is rendered **disabled**, with the machine-readable reason beside it. It is **never hidden**, because a missing button reads as a broken product and generates a support ticket that ends with "it works for me".

The component is `<CapabilityGate>` from `@pwc/platform-client` (FND-05.3.c) wrapped by `<ActionButton>` in `@pwc/ui`. The reason string comes from `GET /platform/v1/me/capabilities`, never from a client-side inference, and never from a role name.

```tsx
// The only permitted shape. Anything else fails review.
<ActionButton
  action="helix.promotion.approve"
  scope={product.scope_path}
  onClick={approve}
>
  Approve promotion
</ActionButton>
// renders: <button disabled title="maker_is_checker — you requested this promotion">
```

**Two rules sit underneath it and they pull in opposite directions, which is why both must be stated.**

- **Actions are disabled, not hidden.** A Creator sees the Approve button on a promotion she raised, disabled, reading `maker_is_checker`. That is how she learns the rule exists.
- **Scopes a person holds no binding at are *omitted*, not greyed** (Doc 02 §3.9, Doc 16 §4.1). A workspace she has no binding at does not appear in the switcher at all. Greying it out would confirm that a workspace by that name exists, which is an existence leak.

The distinction is *capability* versus *existence*. Disabling a control tells you what you may do with a thing you already know about. Greying a scope tells you about a thing you were not entitled to know about. **A repository-wide grep of all three frontends must return zero `role ===`, `role ==` or `user.role` comparisons used for a routing or rendering decision** — this is Gate B criterion B1 and it is checked by a lint rule in `shared/` (FND-05.3.c), not by review.

### 3.2 Access Denied is a first-class screen

Screen **B19 · Access Denied / Insufficient Scope**, P0. It is a route, not a toast, not a redirect to the dashboard, and not a blank page.

It must show, every time, four things: the **action** that was attempted, in its namespaced form (`helix.lake.promote`); the **scope** it was attempted at, rendered through the `ScopePath` component of §3.4; the **exact binding that would grant it** — *"Creator at `org.pwc.ifs.human_capital`, or any Workspace Admin binding at an ancestor scope"* — read from the capability response and never composed in the frontend; and a **route to request it**, which deep-links into the Role Binding Editor pre-filled with the subject, the scope and the role, so the administrator receiving the request does not have to reconstruct it. It also carries the `correlation_id` in selectable text, because the first thing support will ask for is the one string the user cannot produce from a screenshot.

**What it must never do** is tell the user *why* in terms of the object. "You do not have access to lake `hr-core-v3`" is an existence leak dressed as helpfulness. The denial names the action and the scope, never the object's identity.

### 3.3 The 404 that does not leak

> A valid-but-foreign identifier returns a 404 **shaped identically** to a genuine one, and **within a bounded time delta**, so existence never leaks by content or by timing.

This is Gate B criterion B5. It is enforced in the backend, but the frontend can defeat it in three ways and all three are forbidden:

- Rendering a different empty state for `404 not_found` than for `404 not_visible` — there must be exactly **one** `NotFound` component and the API must return one shape.
- Pre-fetching the object title into the browser tab before the fetch resolves, so `<title>` differs between the two cases.
- Logging the distinction to the console, which is visible in a shared screen-share and in any error-reporting SDK.

`<NotFound>` in `@pwc/ui` takes no object-identifying props at all. That is not a stylistic choice; it is what makes the leak structurally impossible rather than merely discouraged.

### 3.4 The persistent chrome — one 48px top bar, on every authenticated screen

**Height is 48px, not Doc 16 §4.1's 56px.** `agentcore/src/frontend/src/components/core/appHeaderComponent/index.tsx:101` renders `h-[48px]`, under a live production layout with 424 `dark:` variant usages across 53 files. Doc 16's 56px is the only measurement in 115 KB of UX strategy and it is wrong. 07 §7.2 rules that **the document changes, not the product**, and `--chrome-height: 48px` is already correct in the token file. Under one origin this is not a detail: the top bar is shell chrome shared across `/app`, `/helix` and `/platform`, so an 8px error is an 8px seam on every screen in both products, visible at the exact moment a user switches product.

Six elements, in this order, left to right:

| # | Element | Contract | The rule that is easy to get wrong |
|---:|---|---|---|
| 1 | **Scope breadcrumb + switcher** | `PwC India ▸ Internal Firm Services ▸ Human Capital ▸ HR Operations`; each segment a dropdown, rendered from `ltree` | Scopes with no binding are **omitted, not greyed**. A user with one binding sees a static string, not a dropdown with one item |
| 2 | **Stage selector** | Three hard-edged chips `DEV · TEST · PROD`. Test amber, Prod deep blue with a rule tinting the page edge | **It appears only in Context Product context and is absent everywhere else.** Stages belong to the product version, not the Lake, so Composer, Atlas and Graph have no stage to select. When the selected stage has a production-classed source binding the chip carries a lock glyph and a persistent sub-bar reads *"TEST is reading a PRODUCTION source — read-only, masked"* |
| 3 | **Global search + `⌘K`** | Federated over concepts, lakes, products, connections, service accounts, ledger entries, approvals; scope-filtered through `visible_scopes()` | It must survive the `/platform` splice. This is the single reason `/platform` is a route subtree and not an SPA |
| 4 | **Acting-binding chip** | `Creator @ Human Capital` | A user may hold several bindings and every action is stamped with the one that authorised it. **Until the token carries `scope_path`, it ships labelled as a filter, not as an acting identity** — see §3.4.1 |
| 5 | **Dual-attribution stamp** | Any object last modified by the Autopilot renders its actor as **`Maya (via Autopilot)`** — never `Autopilot`, never `Maya` alone | Everywhere an actor appears: Ledger rows, Atlas history, approval requests, version headers, change proposals. Showing only the human hides that a machine acted; showing only the machine hides who is accountable |
| 6 | **Standing governance banners** | Fixed priority, never reordered: break-glass active (red, org-wide) → admin self-grant elevation with countdown → delegation attribution → regulated-mode indicator → deprecated-version-in-use | Screen **S5**, P0. The priority order is product law because two banners at once must resolve deterministically |

#### 3.4.1 The acting-scope switcher, and a copy constraint that is a control

07 §10 item C is unresolved and it lands squarely on this component. AgentCore's data-access filters evaluate against **all** of a user's memberships, not against an acting workspace. Until the platform token carries `scope_path` and AgentCore reads it, a switcher selection that the backend ignores *"is worse than no switcher — an admin may believe a destructive action is scoped when it is not."*

**The ruling is that it ships labelled as a filter, not as an acting identity.** The chip reads `Viewing: Human Capital`, not `Acting as: Creator @ Human Capital`, until DECO's `set_config` org-context task lands. That is a design-system obligation expressed in words rather than pixels, it must survive translation into 58 other locales, and it therefore belongs in the component's own documentation and in `en-US/translation.json` — not in a ticket that closes.

### 3.5 State screens as first-class objects

Six states, each a route or a named component, each with an owner. They are in the register as group **S** and as **K3**, and they are the screens that get cut first and missed most.

| Screen | Priority | What it must say | The failure it prevents |
|---|---|---|---|
| **Access Denied** (B19) | P0 | The action, the scope, the exact binding required, a route to request it | A dead end that generates a support ticket |
| **Standing Governance Banners** (S5) | P0 | Five banner classes in fixed priority | Two banners racing; a break-glass session that looks normal |
| **Empty States** (S2) — no workspace / no connection / no lake / no concept | P0 | What this surface is for, and the **single** next action | A zero-state that reads as a broken query |
| **Job Failure & Error Detail** (S4) | P0 | An actionable cause, the `reason_code`, the `correlation_id` — never a stack trace | A user who cannot tell a bad input from an outage |
| **Quota Exceeded / Throttled** (S3) | P1 | Which of the five quota dimensions was hit, **what degrades first**, and when it resets | A tenant who believes the product is broken |
| **Approval Staleness Notice** (S6) | P1 | That the approved artifact changed after approval, what changed, and that the approval must be re-taken | An approver who signs a diff that no longer exists |
| **Degraded / Live-Data-Unavailable** (K3) | P1 | That this is a platform condition, not a permission one; what is still trustworthy; what is not | **The worst outcome available: a user who cannot tell "you may not do this" from "we cannot do this right now"** |

#### 3.5.1 Degraded mode is genuinely new, and it is the one nobody will think of

07 §9 puts the control plane on the critical path for both products and specifies the degradation contract exactly: reads served from cache carry an `X-Platform-Staleness` header; **all mutations fail closed with a typed `503` and `reason_code: control_plane_unavailable`**; entitlement checks fail **open** for 24 hours; and a degraded refresh returns a read-only session marked `degraded=true`.

Every one of those is a visual state that exists in neither product today. Three components are needed and they are not interchangeable:

- **`<StalenessIndicator>`** — informative without being alarming. Renders the age from `X-Platform-Staleness`. Note that under the FND-05.2.e ruling an L2 read is *exact, not stale*, and carries **no** staleness header, so the indicator must render nothing rather than "unknown".
- **`<DisabledBecauseDegraded>`** — visually distinguishable from `<DisabledBecauseUnauthorised>`. Same disabled affordance, different reason class, different icon. If they look the same, a user in an outage will file an access request and an administrator will grant a binding that changes nothing.
- **`<TypedErrorEnvelope>`** — renders `reason_code` and `correlation_id` in a form a user can select, copy and quote to support, plus the human sentence. Never a bare "Something went wrong".

**None of this is covered by the `--status-*` family**, which is excluded from rebranding and means *run health*, not *platform health*. Conflating them is how a degraded control plane ends up rendering as a failed agent run.

### 3.6 Interaction standards

Nine rules, from Doc 16 §4.2 and §T. Each is testable and each has been violated by a real implementation that was reviewed.

1. **Object-first navigation.** A user never needs to know which plane owns a capability in order to find it. Navigation is by object — lake, product, connection, concept, run — never by internal subsystem.
2. **Every detail view is a route, not a modal.** A run, an approval, a ledger entry, a concept, a grant — each has a URL. Dialogs are for confirmations and nothing else. *In the implementation reviewed, nothing below a list was addressable, so no engineer could send a colleague a link to a failing run at 3 a.m.* **The moment a "dialog" needs its own tabs, or a slide-over on top of it, it was always a page.**
3. **Guard the route, not the link.** Because the UI only reflects, the route and the API must actually enforce. Hiding a menu item is a presentation choice; it is not access control. **AgentCore has a live instance of this defect** — see FE-05.2.
4. **Claim, do not assign.** Approval and review queues are **role queues with a claim action**, never pre-assigned inboxes. The claim is what makes the queue non-blocking when the assignee is on leave, and it is what makes "who is looking at this?" answerable.
5. **Evidence before decision.** No approve button renders above the evidence it approves. On Approval Request Detail the semantic diff, the eval certificate, the blast radius and the maker≠checker verification line all render *above* the decision control. A reason is mandatory on the decision.
6. **A reason on every state.** Every disabled control, every denial, every blocked promotion, every quarantined version carries a machine-readable reason code and a human sentence. Both, always.
7. **One name per thing** — across nav label, route, directory and permission key. *A single runtime page in the reviewed implementation was called five different things.* Renaming later is cheap; reconciling five names after they are all load-bearing is not.
8. **Rendered / Source toggle** on all markdown and structured content: business users read rendered, engineers flip to source. **Raw view one click away, never the default.** YAML is storage, never UI.
9. **Async work continues if you close the page.** Every long-running job — compile, derivation, eval, index build, OCR, promotion — renders a visible step checklist and states explicitly that it continues if the page is closed, with a route to the Job & Run Console.

Four further patterns adopted verbatim from Doc 16 §T: the **version chip + lifecycle state** in every object header (`v1.3 · Active`); **Evaluate and Consume as tabs on the product object**, never as separate pages; **Test Authentication as a wizard-blocking step** in the connection wizard; and the **summary sidebar with counts** on Product Detail and Lake Cockpit right rails.

### 3.7 The accessibility floor

**Committed floor: WCAG 2.1 AA, plus a non-colour-signal rule.** The second half is not optional in this palette and the reason is arithmetic: PwC's six accents are `#D04A02` orange, `#E0301E` red, `#EB8C00` orange, `#FFB600` yellow, `#DB536A` rose and `#7D7D7D` grey. **Five of the six are warm. There is no green and no blue.** An orange primary button beside an amber SLA warning beside a red quarantine chip is a comprehension regression before it is an aesthetic one.

Six obligations, all testable:

- **Keyboard navigable end to end.** Every interactive element reachable by `Tab`; no keyboard trap; `Escape` closes every overlay; the command palette opens on `⌘K` / `Ctrl+K` from every screen including inside the `/platform` subtree.
- **Visible focus, always.** `--color-focus-ring: var(--pwc-tangerine)` at 2px, never `outline: none` without a replacement. A CI grep forbids bare `outline-none` in `.tsx` unless the same class list contains a `focus-visible:` ring.
- **Contrast.** `#D04A02` on white is **4.5041:1** — it passes AA for normal text by four thousandths. That margin is real but not comfortable: **12px body text and links use `#B03E02` (5.94:1)**, not the primary. In dark mode `#D04A02` on `#18181B` is **3.93:1 and fails**, which is why the dark primary is `#F4712E` (6.11:1). The dark primary is a legibility requirement, not a preference.
- **Never colour alone.** Every status carries an icon and a text label as well as a colour (WCAG 1.4.1). Doc 16 already forces this: ERRORED must render visually distinct from REJECTED because *"the gate could not run"* is not a quality verdict, and that distinction cannot survive on hue alone here.
- **Reduced motion.** `@media (prefers-reduced-motion: reduce)` disables every non-essential transition. AgentCore ships `tailwindcss-animate` and several bespoke keyframe animations; the media query is added once in the token package's reset layer.
- **A colour-vision simulation pass** — deuteranopia and protanopia — over the flow canvas and the status chips before sign-off. This is the check that catches the §3.7 problem before a user does, and it is FE-14.3.

---

## 4 · `@pwc/design-tokens` — the package

The package is specified in full at **FND-05.1** and shipped in Sprint 0; this section states the parts that bear on the rest of the workstream and must not be re-litigated.

### 4.1 The palette decision, and the three-orange problem

Three different oranges are in live, official PwC use and they are not interchangeable.

| Hex | Where it is used officially | On white | Ruled role |
|---|---|---:|---|
| **`#D04A02`** | PwC Office theme `accent1`, in `CH_Architecture (1).pptx` at `ppt/theme/theme2.xml`; 83 uses across the deck's slide bodies | **4.50:1** — the only one that passes AA for normal text | **Semantic primary** — buttons, links, focus rings, active states |
| **`#FD5108`** | The logo swoosh itself, pixel-exact: 6,774 pixels of `(253, 81, 8)` in `pwc-com-wordmark.png` | 3.30:1 — **fails AA** | **Locked to the logo SVG.** Never a UI fill, never a text colour |
| **`#F05422`** | PwC Global CEO Survey: cover graphic, 106pt section numerals, all 66 primary chart fills | 3.50:1 — **fails AA** | **Data-visualisation series 1** — `--chart-seq-1` |

The asymmetry is the argument: `#D04A02` is the primary because it is simultaneously the named theme value **and** the only accessible one. Links and small text use the derived `#B03E02` (5.94:1). A CI test asserts `--color-primary` does not resolve to `#FD5108`; if a pull request makes it so, reject it.

### 4.2 px, never rem — the trap that silently defeats the whole package

```css
/* agentcore/src/frontend/src/style/index.css:7-10 — verified */
/* Slightly scale down the entire UI for better fit on smaller screens */
html {
  font-size: 14.5px;
}
```

Helix and the shell default to 16px. **Any shared token expressed in `rem` therefore renders at 0.906× in AgentCore relative to Helix.** 15px body text in Helix becomes 13.6px-equivalent in AgentCore. The two products do not look like one system at the same zoom, and the discovery moment is a client deck with two screenshots side by side.

Two options existed. The one taken is: **express the entire shared scale in `px`.** The print system it is derived from is absolute anyway. The rejected option was normalising AgentCore to 16px and reintroducing density through a `--density-compact` token — rejected because it changes the appearance of every screen of a live product for a cosmetic reason.

`grep -E "[0-9.]+rem" shared/design-tokens/dist/tokens.css` must return zero matches. It is an acceptance criterion of FND-05.1 and Gate A criterion A15.

### 4.3 The Tailwind preset, and the `calc()` trap

The preset exports a `theme.extend` object only — never a full config — so each app keeps its own `content`, plugins and animations. Two entries are not negotiable:

**`screens` and the container block are copied verbatim from AgentCore.** `tailwind.config.mjs` sets `container.screens { 2xl: 1400px, 3xl: 1500px }` and `extend.screens { xl: 1200px, 2xl: 1400px, 3xl: 1500px }` — verified at lines 33–42. Reproduce both identically or AgentCore layouts shift on every wide screen.

**`borderRadius` is replaced wholesale with explicit px values, never by overriding `--radius`.** AgentCore derives its scale (`tailwind.config.mjs:328-332`, verified):

```js
borderRadius: {
  lg: `var(--radius)`,
  md: `calc(var(--radius) - 2px)`,
  sm: "calc(var(--radius) - 4px)",
},
```

`--radius` is `0.5rem` at `index.css:143`. At AgentCore's 14.5px root that is 7.25px, so `md` = 5.25px and `sm` = 3.25px. **Set `--radius: 2px` and `sm` becomes `calc(2px - 4px)` = −2px, which is invalid.** Browsers clamp it to 0 silently — no console error, no build failure — and every component that relied on `sm` being smaller than `md` loses that relationship without anyone noticing. The preset therefore ships `{ none: 0, sm: 2px, md: 2px, lg: 4px, pill: 999px }` as literals.

### 4.4 The exclusion list — functional colour is not brand colour

**This is the single most likely way to break AgentCore, and it is not a code-level break — it is a comprehension break.** A user reads a flow graph by colour. Wash that colour into the orange family and the graph stops being legible while every test still passes.

| Token family | Verified count | What it does |
|---|---:|---|
| `--datatype-*` | **28 variable names** (14 hue pairs, each with a `-foreground`) — verified by `grep -o -- "--datatype-[a-z-]*" src/style/index.css \| sort -u \| wc -l` | Distinguishes node input/output **port types** on the flow canvas. Collapsing them makes incompatible connections indistinguishable and breaks the primary affordance of a node editor |
| `--jse-*` | **80 unique names** across 99 declarations — verified | The `vanilla-jsoneditor` theme. Syntax-highlighting colour is semantic, not decorative, and it is a third-party contract |
| `--status-red/-yellow/-green/-blue/-gray` | **5** — `#ef4444`, `#eab308`, `#4ade80`, `#2563eb`, `#6b7280` at `index.css:116-121` and again in `.dark` at `:401-405` | Run health. Red means failed. Note that `tailwind.config.mjs` safelists exactly four `bg-status-*` classes because they are constructed dynamically at runtime and cannot be found by static analysis |
| `--node-selected`, `--node-ring`, `--canvas`, `--canvas-dot`, `--connection` | 5 | Flow-canvas state and affordance colour |
| `--note-amber/-blue/-lime/-neutral/-rose` | 5 | User-chosen sticky-note colours — **user data**, not theme |
| The synthwave set | 7 | A cosmetic alternate theme. Leave it alone or delete it; do not brand it |
| `src/style/ag-theme-shadcn.css` | **194 lines, 17 `--ag-*` variables, zero hex literals** — verified | Excluded from *direct* rebranding **precisely because it must inherit.** It is a pure alias layer onto nine shadcn tokens and will restyle correctly and for free. **Never hand-edit it.** A hand-written orange here is a divergence that survives every future token change silently |

And the finding that settles the argument, at `ag-theme-shadcn.css:18` — verified verbatim:

```css
--ag-checkbox-checked-color: hsl(var(--primary)) !important;
```

The `!important` is the point. **Moving brand orange onto `--primary` turns every AG Grid checkbox in the product orange in one commit, and no downstream stylesheet can override it.** `--primary` is `0 0% 0%` (black) in light and `0 0% 100%` (white) in dark; 326 files consume `bg-primary` / `text-primary` as a **neutral**. Brand colour rides on the `--button-primary` family. `--primary` stays the neutral it is. This is a CI-gated invariant, not a convention — FE-03.3.

---

## 5 · The `@pwc/ui` decision, and the exit criteria for starting

### 5.1 The fork, and how it was ruled

Do we lift AgentCore's `src/components/ui/` into a shared package that both products import, or does Helix copy them and converge later?

| | Shared `@pwc/ui` | Copy into Helix |
|---|---|---|
| Visual consistency | Genuine and enforced | **Guaranteed to drift** |
| AgentCore risk | ~~High~~ — *the cell that decided it, and it was a function of the lifted constraint* | Low — AgentCore untouched |
| Release coupling | Managed by semver + an exact pin | Independent |
| Requirement 5 *(a Helix change must not restyle AgentCore without an AgentCore PR)* | Satisfied by pinning | Satisfied by construction |

**07 §7.4 rules extraction, and the reason is one sentence:** the sole argument for copy-and-converge was *"risk: High, touching files AgentCore ships from"*, which was purely a function of a constraint that no longer exists — and copying *guarantees the drift the client is paying to prevent*. Re-read the table with the constraint removed and every cell inverts.

The mechanics are unchanged and still real: there is **no npm workspace** and no `package.json` anywhere in the repository except the frontend one, so extraction means creating a workspace and rewriting hundreds of `@/components/ui/x` import paths inside files AgentCore ships from. But a mechanical codemod with a green pixel-diff suite is a Tuesday, not a risk — **provided the pixel-diff suite exists**, and today it does not.

### 5.2 The exit criteria for starting the extraction — all five, no exceptions

07 §11 places the extraction at Gate 2, *"mechanical refactors, zero behaviour change, each proven by zero screenshot diffs"*. Extraction does not begin until **all five** of the following are true:

1. **`@pwc/design-tokens` has shipped and been consumed by AgentCore for at least one release** as a pure no-op — FE-03.1, proven by zero screenshot diffs against FND-07's baselines. The token package must prove itself before anything expensive depends on it.
2. **Storybook exists with a story for every one of the 39 components** — FE-04. There are **zero `*.stories.*` files** in the repository today; this is the single largest gap between what the extraction needs and what exists. Screen-level snapshots cannot isolate *which component moved*.
3. **Per-component Playwright pixel baselines are green in both themes** — FE-04.3. `index.html:22` ships `<body id="body" class="dark">`, so the *default* rendering of the product is dark, which is also the theme with no ratified palette. A light-only suite captures the state most users never see first.
4. **The purge-trap CI job is green** — FE-03.2. A component living outside `./src/` has its Tailwind classes purged and renders **unstyled in production builds only**. It works perfectly in `vite dev`, which is where it will be reviewed.
5. **The `NavItem[]` registry has landed and `rootVisiblePermissions` is retired** — FE-05. Nothing shared can mount into a navigation expressed as 791 lines of hand-written JSX, and a shared navigation cannot be built on two disagreeing sources of truth about what a user may see.

**The order is the whole design.** Tokens prove the plumbing; Storybook makes per-component diffing possible at all; the baseline is captured while nothing has changed; the purge gate catches the failure that does not reproduce in dev; the nav registry gives the shared screens somewhere to attach. Skip any one and the extraction becomes the rewrite it was ruled not to be.

### 5.3 The purge trap, stated once so it is never re-discovered

AgentCore's `content` array has exactly four entries — verified at `tailwind.config.mjs:17-22`:

```js
content: [
  "app/**/*.{ts,tsx}",
  "components/**/*.{ts,tsx}",
  "./index.html",
  "./src/**/*.{js,ts,tsx,jsx}",
],
safelist: ["bg-status-blue", "bg-status-green", "bg-status-red", "bg-status-yellow"],
```

**None of them reaches a sibling package directory.** Three mitigations, all required, none sufficient alone: add every package path to `content` in **both** apps; carry the existing four-entry `safelist` forward verbatim, because those classes are constructed at runtime and cannot be found by static analysis; and add a CI job that greps the **emitted production CSS** for a class used only inside a package. 07 §7.1 calls this *"the likeliest silent failure"* of the whole front-end plan, and because shared screens compile into the host bundle rather than living behind a frame, it is a production outage class rather than an inconvenience.

---

## 6 · The shell — `platform/shell`, port 3100

The shell is the one genuinely shared application. It owns login, the product picker and every administration screen, and those are served **once** — when a Super Admin creates a workspace they are in the shell, not in AgentCore and not in Helix. That is what makes *"create the department once"* real rather than aspirational.

### 6.1 Routes

| Route | Screen(s) | Register id | Auth |
|---|---|---|---|
| `/login` | Sign-in / SSO & Step-up MFA | **B20** | public |
| `/` | Product Picker | *not in the 223 inventory — see R6* | authenticated |
| `/my-work` | My Work (unified inbox) | **A5** | authenticated |
| `/platform/*` | The shared administration subtree, exported by `@pwc/platform-screens` and **also** spliced into each product router | **B1–B18, C1–C9** | capability-gated |
| `/denied` | Access Denied / Insufficient Scope | **B19** | authenticated |
| `/support` | Support & Diagnostics Bundle | **S7** | authenticated |
| `/landing` | Marketing Landing | **S1** | public |

`/ops` is **not** a shell route. It is a separate application, Root only, deployed independently, for the reason in §2.1.

### 6.2 The auth flow, and the two doors

```
  browser  →  GET http://localhost/                     nginx → shell:3100
           →  no session cookie → 302 /login
  /login   →  Entra OIDC via MSAL loginPopup → idToken
           →  POST /platform/v1/auth/token   (same-origin, credentials: 'include')
           ←  RS256 access token + Set-Cookie (host-only, path=/, SameSite=Lax)
           →  GET /platform/v1/me            → identity, orgs, entitlements
           →  GET /platform/v1/me/capabilities?product=&scope_path=
  /        →  Product Picker, rendered FROM THE ENTITLEMENT CLAIM
           →  click AgentCore → window.location = "/app"     (same origin, cookie sent)
           →  click Helix     → window.location = "/helix"   (same origin, cookie sent)
```

Three rules govern this flow and each has a failure mode that is expensive to discover late.

**The product picker renders from an entitlement claim returned by the backend — never from a build-time feature flag and never from a frontend-only route guard.** Requirement 3 says each product must be independently disable-able per tenant, and AgentCore's frontend has no per-tenant product-entitlement concept today. A tenant with only AgentCore must not see a Helix card **at all** — Doc 16's rule that scopes with no binding are omitted rather than greyed applies here exactly: existence never leaks, and that includes the existence of a product they are not sold.

**In a Helix-only deployment the words "AgentCore" and "MiCore" appear nowhere in the UI *or in the bundle*, CI-enforced** (07 §8). That is a constraint on asset filenames, i18n keys and CSS class names, not only on rendered text. The check is `grep -ric "agentcore\|micore" dist/` against a Helix-only production build.

**`/app/login` is retained permanently, not deprecated.** 07 §9 requires a non-deprecated local break-glass authentication path in each product for the case where the control plane is unreachable. AgentCore's `LoginPage` is not refactored into the shared one; it stays reachable and it must be discoverable enough for an operator in an incident and obscure enough not to be used by habit. **How that is presented is an unresolved design decision with a security consequence and it currently has no owner** — see Open questions.

### 6.3 The product picker's mount point inside AgentCore, which is already built

`src/components/core/appHeaderComponent/index.tsx` lines 126–127 already render `<CustomOrgSelector />` and `<CustomProductSelector />`. Both are empty stubs — verified, `custom-product-selector.tsx` is exactly:

```tsx
export function CustomProductSelector() {
  return <></>;
}
```

They sit behind `ENABLE_AGENTCORE`, which is `false` in `src/customization/feature-flags.ts` — verified. **This is a purpose-built, zero-diff mounting point for the Helix/AgentCore switcher.** Implementing the stub and flipping one boolean adds the product selector to AgentCore's header without editing a single file AgentCore ships behaviour from. It is the cleanest seam in either codebase and FE-06.4 uses it.

The self-suppression rule follows for free: in a Helix-only deployment `whoami` reports one entitlement and the switcher returns `<></>`, omitted rather than greyed.

### 6.4 Visual design of the login and picker

These are the first surfaces built on the token package and the cheapest possible proof that it works, because they are the only screens where PwC branding is the entire content. Lean on the one device that unambiguously reads as PwC and costs nothing: the measured cover gradient `--gradient-cover` (`#FEDBE0 → #FEAA87 → #FFFFFF` at 115°), the wordmark lockup at its measured **2.05:1** aspect anchored flush to the page margin, two product cards on the 12-column grid with zero radius and a 1px `#D04A02` rule, and `#FFE8D4` as the only raised surface — because that peach tint is PwC's only raised surface in 45 pages of print. **Use the gradient sparingly; it is a cover device, not a UI background.**

**Two things the picker cannot ship without, and neither is engineering.** A **co-branding ruling** — whether the login carries the PwC lockup alone or a PwC + product-name lockup — which is precisely the part of the brand manual we do not have, on the first screen every user sees. And the **entitlement mechanism** of §6.2, which is a control-plane dependency, not a frontend one.

---

## 7 · The AgentCore restyle — what FE owns and what DECO owns

### 7.1 The ownership boundary, stated once

> **FE owns everything outside `agentcore/`. Every pull request that touches a file under `agentcore/` is landed by DECO's owner (Basu) or carries Basu as a mandatory reviewer**, because AgentCore is live and serving Motherson and there is exactly one person accountable for its non-regression.

In practice:

| Artefact | FE authors | DECO lands | Why |
|---|---|---|---|
| `shared/design-tokens/**` | ✅ | — | Outside AgentCore |
| `shared/ui/**`, `shared/platform-screens/**`, `platform/shell/**`, `helix/frontend/**` | ✅ | — | Outside AgentCore |
| The token import line in `agentcore/src/index.tsx` | ✅ authors | ✅ lands | Touches AgentCore |
| `agentcore/.../style/index.css` token flips (FE-12.1) | ✅ authors | ✅ lands | Touches AgentCore |
| The 48-literal codemod (FE-12.2) | ✅ authors | ✅ lands | Touches AgentCore |
| `sideBarFolderButtons` → `NavItem[]` (FE-05.3) | ✅ authors | ✅ lands | Touches AgentCore |
| `LoginPage` `ReferenceError`, `/cost-limits` guard | ✅ authors | ✅ lands | **Behaviour change on the auth and authorisation paths** |
| `alembic/`, `api/`, catalogue, token verifier | — | ✅ owns entirely | Backend surgery, DECO's 13.0 days |
| `agentcore/src/assets/*.svg` | **BLOCKED** | **BLOCKED** | 07 D30 — see §7.3 |

**Every AgentCore change in this workstream uses expand-contract**, per the plan's definition of done: add, dual-write where applicable, prove, cut over, contract. Never a big-bang rename. And every one of them is gated on `agentcore-golden` (FND-07) plus the FE-04 per-component suite.

### 7.2 The five-step order, and why the riskiest step ships last

07 §11 places the restyle at **Gate 10 — brand tokens, then fonts, then radius, last, because it is the most visible**. That order is unchanged. What the lifted constraint added is **step 0**, which now comes first.

| Step | What | Task | Visual risk | Revertible by |
|---:|---|---|---|---|
| **0** | The four prerequisite refactors: `LoginPage` bug, `/cost-limits` guard, `NavItem[]` registry, retire `rootVisiblePermissions` | FE-05 | none | Revert the PR |
| **1** | Ship the package under AgentCore's **existing** variable names with AgentCore's **existing** values. Changes nothing | FE-03.1 | **zero, by construction** | A one-line version pin |
| **2** | Flip `--button-primary` and `--login-sso-button-bg` | FE-12.1 | high visibility, low risk | Two-value revert |
| **3** | Codemod the 48 hard-coded literals | FE-12.2 | medium | Revert the PR |
| **4** | Swap the fonts, self-hosted | FE-12.3 | medium | Revert the PR |
| **5** | The radius flip, alone, behind its own flag | FE-12.4 | **highest churn** — every card, input, button, dialog, popover, dropdown and node | Flip the flag |

**One sequencing point that is not a preference.** Gate 10 comes after Gate 7 (shell and administration screens) and after Gate 2 (the mechanical refactors). Restyling before the shell exists means restyling AgentCore twice — once as a standalone product and again as a path-mounted surface under shared chrome — and the second pass is the one that finds the seams.

### 7.3 The four brand SVGs are carved out and blocked

`src/assets/micore.svg` (`#DA2128`), `mothersonLogo.svg` (`#DA2020`), `motherson_name.svg` and `sen_sei.svg`, plus `<title>MiCore</title>`, two `https://www.motherson.com/` links and the support address `MiCore.support@motherson.com`.

**07 decision D30 rules that no restyle pull request may touch `src/assets/` until the MiCore / Motherson brand and commercial position is answered.** The codemod of step 3 therefore runs over `.ts`, `.tsx` and `.css` only. This is not a technical dependency and no amount of engineering removes it: **who owns those marks, and whether removal is permitted, is a question for the client's commercial owner.** It gates requirement 6 and it is on the critical path of nothing except the demo's credibility.

---

## 8 · Task detail


### FE-01 · `@pwc/design-tokens` — the package, its build, its provenance and its exclusion gate

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 0 · Thu 30 Jul – Fri 7 Aug 2026 |
| **Effort** | 2.5 engineer-days — **charged to `FND-05.1`, not to the FE budget** |
| **Depends on** | FND-01 (the tree) |
| **Blocks** | FE-02, FE-03, FE-04, FE-06, FE-07, FE-08, FE-09, FE-12, and every screen in every track |
| **Screens** | backend only in Sprint 0; consumed by all 223 thereafter |
| **Tables** | none |

The one non-negotiable shared package. Without it the two products will not look like one product and the PwC theming requirement fails outright — not partially, outright. It is specified in full at `01_Sprint0_Foundation.md` FND-05.1 and is restated here only to fix the three things later FE tasks assert against: the build outputs, the provenance annotation and the exclusion gate. **This task ships the package; it does not apply it.** Application to AgentCore is FE-03, in Sprint 1, and its first step is a no-op.

**Subtasks**

- **FE-01.1** — One source, three outputs
  - FE-01.1.a — `shared/design-tokens/src/tokens.json` is the single source of truth. `pnpm build` emits `dist/tokens.css` (CSS custom properties), `dist/tailwind-preset.js` (a `theme.extend` object only — never a full config) and `dist/tokens.ts` (typed constants for chart libraries and canvas code that cannot read CSS variables). Outputs are git-ignored and rebuilt in CI; hand-editing any of the three is a review rejection.
  - FE-01.1.b — Every colour is emitted in **both** hex and a space-separated HSL triplet. AgentCore's shadcn layer consumes `hsl(var(--x))` and the variable must hold a bare `H S% L%`; Helix and the shell consume hex. A CI test asserts the two forms of each colour agree after conversion, so one input cannot drift into two palettes.
  - FE-01.1.c — Two layers, and only one of them is nameable by a component. Layer 1 is the raw PwC palette (`--pwc-*`), never referenced directly by a component. Layer 2 is the semantic layer (`--color-*`, `--stage-*`, `--fs-*`, `--space-*`, `--radius-*`, `--elev-*`), which is the only layer a component may name. A lint rule fails any `.tsx` or `.css` in `helix/frontend`, `platform/shell` or `shared/ui` that references a `--pwc-*` variable directly.
- **FE-01.2** — Provenance on every token
  - FE-01.2.a — Every entry in `tokens.json` carries `provenance: "M" | "D" | "P"` — **[M]** measured from a named source, **[D]** derived, **[P]** placeholder awaiting a PwC Brand ruling — and a `source` string naming the file it was measured from.
  - FE-01.2.b — Exactly six tokens are `P` and a designer must be able to see that at a glance: `--color-warning`, `--color-success`, `--color-info`, `--stage-test`, `--stage-prod`, and the entire dark layer. The generator emits a `/* [P] PLACEHOLDER — awaiting PwC Brand */` comment beside each in `tokens.css`.
  - FE-01.2.c — The dark layer's file header reads, verbatim: `[P] PLACEHOLDER — no PwC dark palette exists in any source examined. Derived, UNRATIFIED.` AgentCore ships `class="dark"` by default with 424 `dark:` usages across 53 files, so a dark layer must exist; it must not be presented as PwC-sanctioned.
- **FE-01.3** — The exclusion gate, as executable CI rather than advice
  - FE-01.3.a — `shared/design-tokens/test/no-functional-override.test.ts` greps the built `tokens.css` and fails if it **defines** any name matching `--datatype-*`, `--jse-*`, `--node-*`, `--status-*`, `--note-*`, or any `ag-theme-*` selector.
  - FE-01.3.b — `shared/design-tokens/test/no-rem.test.ts` fails on any match of `[0-9.]+rem` in `dist/tokens.css`. This is Gate A criterion A15 and it is the trap of §4.2.
  - FE-01.3.c — `shared/design-tokens/test/primary-is-accessible.test.ts` asserts `--color-primary` resolves to `#D04A02` and **not** to `#FD5108` or `#F05422`, and asserts the computed contrast of `--color-link` on `--color-bg` is at least 4.5:1.
  - FE-01.3.d — `README.md` states the exclusion list, the reason — *a user reads a flow graph by colour* — and the rule that an exception requires a named decision and not a pull-request comment.
- **FE-01.4** — Ownership and pinning
  - FE-01.4.a — Semver-versioned, published to the internal registry, **pinned to an exact version** in all three apps. An unpinned shared package means a Helix-driven brand tweak restyles AgentCore without an AgentCore pull request, which contradicts requirement 5 directly.
  - FE-01.4.b — `CODEOWNERS` assigns `/shared/design-tokens/` to Pranjal and Aman. A version bump in `agentcore/src/frontend/package.json` is a reviewed AgentCore commit like any other dependency change.

**Acceptance criteria**
- `pnpm --filter @pwc/design-tokens build` emits all three artefacts from one source.
- `grep -E "[0-9.]+rem" shared/design-tokens/dist/tokens.css` returns zero matches.
- `grep -E "\-\-(datatype|jse|node|status|note)-|ag-theme-" shared/design-tokens/dist/tokens.css` returns zero matches.
- Every token carries `provenance` of `M`, `D` or `P`; exactly six are `P` and each emits a placeholder comment.
- `--color-primary` resolves to `#D04A02`; `--pwc-logo-orange` is defined but referenced by nothing except the logo SVG.
- The package is pinned by exact version in all three `package.json` files.

**Smoke tests**

```bash
pnpm --filter @pwc/design-tokens build

grep -nE "[0-9.]+rem" shared/design-tokens/dist/tokens.css ; echo "exit=$?"
# PASS: no output, exit=1

grep -nE "\-\-(datatype|jse|node|status|note)-|ag-theme-" shared/design-tokens/dist/tokens.css ; echo "exit=$?"
# PASS: no output, exit=1

grep -n "color-primary:" shared/design-tokens/dist/tokens.css
# PASS: resolves to --pwc-tangerine (#D04A02, 4.50:1). If it names #FD5108, reject the PR.

jq '[.tokens[] | select(.provenance=="P")] | length' shared/design-tokens/src/tokens.json
# PASS: 6
```

**Done when** — all three frontends import one token package by exact version and render the same orange.

---

### FE-02 · Three frontends, one origin — the scaffold and the same-origin proof

| | |
|---|---|
| **Owner** | Pranjal (shell and Helix scaffolds) with Basu (nginx, compose) |
| **Sprint** | 0 · Thu 30 Jul – Fri 7 Aug 2026 |
| **Effort** | 1.0 engineer-day — nginx and compose charged to `FND-06`; **the shell application itself is unfunded, see R1** |
| **Depends on** | FND-01, FE-01 |
| **Blocks** | FE-03, FE-06, and Gate A criterion A16 |
| **Screens** | none built; the frames that all 223 render inside |
| **Tables** | none |

Gate A criterion A16 requires that on Friday 7 August `http://localhost` serves the shell, `/app` serves AgentCore, `/helix` serves Helix, and **one login carries across all three without a second sign-in**. FND-06 builds the nginx origin and the compose file, and its minimum profile names a container called `shell` on 3100. **No Sprint 0 task builds the application that container runs.** This task closes that gap with the smallest thing that satisfies A16 honestly: a real Vite app that performs a real login against the FND-04 mock and renders a real product picker from a real entitlement claim. A static placeholder would turn A16 green while proving nothing, which is worse than a red criterion.

**Subtasks**

- **FE-02.1** — Scaffold `platform/shell` on 3100
  - FE-02.1.a — Vite 6 + React 18.3 + TypeScript 5.4 + Tailwind 3.4 + shadcn-style components over Radix, matching AgentCore's stack. Consumes `@pwc/design-tokens` by exact version, with `presets: [pwcPreset]`.
  - FE-02.1.b — Router with the seven routes of §6.1. `/login` and `/landing` public; everything else behind an auth boundary that redirects to `/login` and preserves the intended path.
  - FE-02.1.c — `vite.config.ts` sets `base: "/"` and a dev proxy for the FND-06.2.d fallback path, so a developer who will not run nginx still gets one origin.
- **FE-02.2** — Scaffold `helix/frontend` on 3200
  - FE-02.2.a — Same stack, `base: "/helix/"`, consuming the same pinned token version.
  - FE-02.2.b — One route (`/helix/`) rendering a token-proof page: the type scale, the semantic colours, the three stage chips and the disabled-with-reason control, so a visual difference between the two apps is visible on day one rather than in September.
- **FE-02.3** — Relocate AgentCore under `/app`
  - FE-02.3.a — Set `BASENAME = "/app"` in `agentcore/src/frontend/src/customization/config-constants.ts` behind an environment variable so the standalone deployment is unaffected. It is `export const BASENAME = "";` today — verified at line 1 — and it is already threaded through the router.
  - FE-02.3.b — Run `agentcore-golden` (FND-07) with the basename set and record any route whose resolved path changed. **A route that becomes unreachable under a basename is a finding, not a rebaseline.**
- **FE-02.4** — The same-origin proof, as a test rather than a claim
  - FE-02.4.a — A Playwright test that logs in at `http://localhost/`, navigates to `/app`, asserts no redirect to a login page, navigates to `/helix`, asserts the same, and asserts the `access_token_ag` cookie was sent on all three navigations.
  - FE-02.4.b — The **negative** test: the same journey against `localhost:3100` then `localhost:3000` **must fail**, and the test asserts that it fails. A test that only proves the good path does not prove the mechanism.

**Acceptance criteria**
- `docker compose --profile min up` followed by `http://localhost` serves a login page from `platform/shell`.
- One sign-in reaches `/app` and `/helix` with no second sign-in, asserted by a Playwright test in CI.
- The cross-port negative test fails, and CI asserts that it fails.
- `agentcore-golden` is green with `BASENAME="/app"`.
- Both new apps render the same `#D04A02` from the same pinned token version.

**Smoke tests**

```bash
docker compose --profile min up -d
curl -sI http://localhost/       | head -1   # PASS: 200, served by shell:3100
curl -sI http://localhost/app/   | head -1   # PASS: 200, served by agentcore-fe:3000
curl -sI http://localhost/helix/ | head -1   # PASS: 200, served by helix-fe:3200

npx playwright test platform/shell/tests/same-origin.spec.ts
# PASS: test_one_login_reaches_all_three green
#       test_cross_port_login_does_not_carry green (it asserts the failure)
```

**Done when** — a developer runs one command, opens one URL, signs in once, and reaches both products.

---

### FE-03 · Token consumption · the purge-trap gate · the hard-coded-colour gate

| | |
|---|---|
| **Owner** | Pranjal *(the AgentCore portion landed by Basu)* |
| **Sprint** | 1 · Mon 10 Aug – Fri 21 Aug 2026 |
| **Effort** | **2.0 engineer-days** |
| **Depends on** | FE-01, FE-02, FND-07 (the baselines this proves against) |
| **Blocks** | FE-04, FE-09, FE-12 |
| **Screens** | backend only; changes the rendering of all 57 AgentCore routes by zero pixels |
| **Tables** | none |

This is step 1 of the five-step restyle and **its entire purpose is to change nothing.** The package is added as a dependency, `tokens.css` is imported *before* `src/style/index.css`, and the package's AgentCore-compatibility layer redefines AgentCore's existing variable names with AgentCore's existing values. Nothing moves a pixel. What it buys is the wiring, the CI, the version pin, the preset plumbing and — critically — the purge-trap gate, which is the failure that does not reproduce in `vite dev` and therefore cannot be caught by review. Merge it, deploy it, and let it sit for a release before FE-12 flips a single value.

**Subtasks**

- **FE-03.1** — The no-op release into AgentCore
  - FE-03.1.a — Add `@pwc/design-tokens` at an exact version to `agentcore/src/frontend/package.json`. Import `dist/tokens.css` in `src/index.tsx` **before** `src/style/index.css`, so AgentCore's own values still win.
  - FE-03.1.b — Merge the preset into `tailwind.config.mjs` via `presets: [pwcPreset]`, keeping AgentCore's own `content`, `safelist`, plugins, keyframes and animations untouched. Reproduce the `container.screens` block (`2xl: 1400px`, `3xl: 1500px`) and `extend.screens` (`xl: 1200px`, `2xl: 1400px`, `3xl: 1500px`) identically — verified at `tailwind.config.mjs:33-42` — or AgentCore layouts shift on every wide screen.
  - FE-03.1.c — Replace the whole `borderRadius` block with explicit px values. **Do not override `--radius`** — `calc(var(--radius) - 4px)` at `--radius: 2px` yields −2px, which browsers clamp to 0 silently, with no console error and no build failure (§4.3).
  - FE-03.1.d — Run `agentcore-golden` and the FE-04 suite. **Judging rule: zero DOM diff, zero screenshot diff beyond the 0.1% antialiasing tolerance, zero new console errors.** Any pixel movement at this step is a bug in the compatibility layer, never a rebaseline.
- **FE-03.2** — The purge-trap CI gate
  - FE-03.2.a — Add every package path to `content` in **both** new apps and in AgentCore: `../../shared/ui/src/**/*.{ts,tsx}`, `../../shared/platform-screens/src/**/*.{ts,tsx}` and `../../platform/shell/src/**/*.{ts,tsx}` as applicable. AgentCore's four `content` entries are `app/**/*.{ts,tsx}`, `components/**/*.{ts,tsx}`, `./index.html` and `./src/**/*.{js,ts,tsx,jsx}` — verified — and **none of them reaches a sibling package directory**.
  - FE-03.2.b — Carry AgentCore's four-entry `safelist` forward verbatim into every preset consumer. `bg-status-blue`, `bg-status-green`, `bg-status-red`, `bg-status-yellow` are constructed at runtime and cannot be found by static analysis — verified at `tailwind.config.mjs:23-28`.
  - FE-03.2.c — Add a CI job `css-purge-guard` that runs a **production** build of each app and greps the emitted CSS for a canary class used only inside a shared package (`pwc-purge-canary`). Zero matches fails the build. **This must run against `vite build`, never `vite dev`** — the whole failure mode is that dev is correct and production is not.
- **FE-03.3** — The functional-colour immutability gate
  - FE-03.3.a — `ci/token-immutability.test.ts` extracts the resolved values of `--datatype-*` (28 names), `--jse-*` (80 names), `--status-*` (5), `--node-selected` / `--node-ring` / `--canvas` / `--canvas-dot` / `--connection` (5) and `--note-*` (5) from a **rendered** page in **both** themes, and compares them byte-for-byte against a checked-in baseline. 123 values, twice.
  - FE-03.3.b — Hash `src/style/ag-theme-shadcn.css` and assert the hash is unchanged. The file is a pure alias layer — 194 lines, 17 `--ag-*` variables, zero hex literals, verified — and must inherit rather than be edited. A hand-written orange there is a divergence that survives every future token change silently.
  - FE-03.3.c — Assert `--primary` still resolves to `0 0% 0%` in light and `0 0% 100%` in dark. The test comment carries the reason verbatim: `ag-theme-shadcn.css:18` sets `--ag-checkbox-checked-color: hsl(var(--primary)) !important`, so brand-on-primary turns every AG Grid checkbox in the product orange, unoverridably.
  - FE-03.3.d — The job is **required** on the `agentcore-frontend` and `shared` path filters and is not skippable.
- **FE-03.4** — The hard-coded-colour gate, forward-looking
  - FE-03.4.a — Add a Biome (or stylelint) rule to all three frontends forbidding **new** six-digit hex literals in `.tsx`. Existing occurrences are recorded as a baseline count; the count may go down but never up.
  - FE-03.4.b — Record the baseline honestly: **61 occurrences of the six brand-red spellings across 13 files** — verified today by `grep -roiE "#(da2128|da2121|da2020|b81b20|b81c22|f0a3a6)" src --include=*.ts --include=*.tsx --include=*.css`, distributed as `index.css` 10, `EvaluationPage` 10, `ResetPasswordPage` 9, `ForgotPasswordPage` 9, `classes.css` 7, `LoginPage` 5, `index copy.css` 3, `ObservabilityPage/theme.ts` 3, and one each in `styleUtils.ts`, `NotebookLMPanel.tsx`, `loadingComponent`, `CustomEdges` and `App.css`. Ten are the legitimate token definitions in `index.css` and three are in the dead `src/style/index copy.css`, which nothing imports, so **48 real literals across 11 code files** remain for FE-12.2.

**Acceptance criteria**
- `agentcore-golden` and the FE-04 suite are green after the token import, with zero DOM diffs.
- `css-purge-guard` is a required check on all three apps and passes against production builds.
- `token-immutability` compares 123 values in both themes and passes; deliberately altering one `--datatype-*` value in a scratch branch makes it fail.
- The `ag-theme-shadcn.css` hash assertion is present and green.
- The no-new-hex-literal rule is active, with the baseline of 61 occurrences in 13 files recorded in `docs/`.

**Smoke tests**

```bash
# 1 · The no-op is genuinely a no-op
npx playwright test agentcore/src/frontend/tests/golden/ --reporter=line
# PASS: 0 DOM diffs, 0 screenshot diffs above 0.1%

# 2 · The purge guard catches a purged class
pnpm --filter agentcore-frontend build
grep -c "pwc-purge-canary" agentcore/src/frontend/dist/assets/*.css
# PASS: >= 1.  A 0 here means every shared component ships unstyled in production.

# 3 · The immutability gate can be made to fail
sed -i 's/--datatype-blue: [^;]*/--datatype-blue: #D04A02/' agentcore/src/frontend/src/style/index.css
npx vitest run ci/token-immutability.test.ts ; echo "exit=$?"
# PASS: fails, exit != 0, and names --datatype-blue
git checkout agentcore/src/frontend/src/style/index.css

# 4 · The brand-red baseline is what this document claims
cd agentcore/src/frontend && grep -roiE "#(da2128|da2121|da2020|b81b20|b81c22|f0a3a6)" \
  src --include=*.ts --include=*.tsx --include=*.css | wc -l
# PASS: 61
```

**Done when** — the token package is live in production AgentCore, nothing looks different, and three CI gates exist that did not exist before.

---

### FE-04 · Storybook and the per-component visual-regression baseline

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 1 · Mon 10 Aug – Fri 21 Aug 2026 |
| **Effort** | **3.0 engineer-days** |
| **Depends on** | FE-03 |
| **Blocks** | FE-09 *(hard gate — the extraction does not begin until this is green)*, FE-12 |
| **Screens** | none; covers the 39 shared primitives the other 223 are built from |
| **Tables** | none |

**There are zero `*.stories.*` files anywhere in the repository — verified.** That is the single largest gap between what the `@pwc/ui` extraction needs and what exists. FND-07's G-ROUTE artefact snapshots 57 whole pages across three personas, which is the right instrument for *did this page change* and the wrong one for *which component moved*. A codemod that rewrites hundreds of import paths can break a component without changing a single colour, and a screen-level diff will report that four pages changed while naming none of the causes. This task builds the instrument that names the cause.

**Subtasks**

- **FE-04.1** — Storybook 8 on the Vite builder
  - FE-04.1.a — Install at `agentcore/src/frontend/.storybook/`, Vite builder, sharing the app's `tailwind.config.mjs` and importing `@pwc/design-tokens` plus `src/style/index.css` in `preview.ts`, so a story renders in exactly the cascade the app renders in.
  - FE-04.1.b — A **theme decorator** toggling `class="dark"` on the preview root, with `globalTypes.theme`, so every story renders twice. `index.html:22` ships `<body id="body" class="dark">` — the default rendering of the product is dark, which is also the theme with no ratified palette, and a light-only baseline captures the state most users never see first.
  - FE-04.1.c — A **viewport decorator** at 1440×900 to match FND-07's capture width, so a difference between the two instruments is never a viewport artefact.
- **FE-04.2** — One story per component, all 39
  - FE-04.2.a — Enumerate mechanically from `src/components/ui/`, never by hand. The verified list is 39 files: `TextShimmer`, `accordion`, `alert`, `background-gradient`, `badge`, `button`, `calendar`, `card`, `checkbox`, `checkmark`, `command`, `date-time-picker`, `dialog-with-no-close`, `dialog`, `disclosure`, `dot-background`, `dropdown-menu`, `input`, `label`, `loading`, `popover`, `radio-group`, `refreshButton`, `select-custom`, `select`, `separator`, `sidebar`, `skeleton`, `skeletonGroup`, `sticky-scroll-container`, `switch`, `table`, `tabs-button`, `tabs`, `text-loop`, `textAnimation`, `textarea`, `tooltip`, `xmark`.
  - FE-04.2.b — Each story renders the component's **full variant matrix** read from its `cva` definition, not a single happy-path instance. `button.tsx` funnels the default variant through `bg-[var(--button-primary)] text-[var(--button-primary-foreground)] hover:bg-[var(--button-primary-hover)] disabled:bg-[var(--button-primary-disabled)]`, so its story must render default, hover, disabled and focus-visible or FE-12.1's flip is unverified.
  - FE-04.2.c — Every story includes the **disabled** and **focus-visible** states. Those are the two the restyle is most likely to disturb and the two nobody thinks to screenshot.
  - FE-04.2.d — A CI test asserts `count(*.stories.tsx) == count(components/ui/*.tsx)`. A component added without a story fails the build. **This is what stops the baseline decaying the week after it is built.**
- **FE-04.3** — Playwright pixel diffing over the story index
  - FE-04.3.a — `@storybook/test-runner`, or a direct Playwright runner iterating `index.json`, capturing each story in both themes at 1440×900.
  - FE-04.3.b — Judging rule, stated once: **at most 0.1% of pixels differing at `pixelmatch` threshold 0.2.** That absorbs font antialiasing across runner versions and nothing else.
  - FE-04.3.c — On failure, upload the baseline / current / diff triptych per story, so a reviewer opens three PNGs rather than reproducing anything.
  - FE-04.3.d — Re-baselining requires the `golden-baseline-update` label, a one-paragraph justification and an approval from someone who is not the author — deliberately the same rule as FND-07.4.c, so there is one re-baselining protocol and not two.
  - FE-04.3.e — `deploy/golden/stories/PROVENANCE.md` records commit, browser version, runner image, person and date. A baseline whose origin is unknown is not evidence.
- **FE-04.4** — Prove the net catches things
  - FE-04.4.a — Three deliberate breaks, run once and kept as a documented drill: change `button.tsx` padding by 4px; change `--button-primary` by one hex digit; remove a `cva` variant. Each must fail, and the failure must name the story.
  - FE-04.4.b — Record the results in the pull-request body. **A safety net that has never caught anything is not known to work**, and this is the only cheap moment to find out.
- **FE-04.5** — Extend to the screens that matter most
  - FE-04.5.a — Add screen-level stories for the six worst hard-coded-colour pages, which are also the six most likely to be disturbed: `OrchestratorChat` (154 colour literals, 5,351 lines), `DashboardPage` (145), `ConnectorsCatalogue` (76), `HITLApprovalsPage` (69), `ApprovalPage/AgentCard` (57), `EvaluationPage`.
  - FE-04.5.b — Add the three comprehension-break detectors: the flow canvas with one node of every `--datatype-*` colour at 100% and 50% zoom; the JSON editor exercising every `--jse-*` role (string, number, boolean, null, key, error, selected, search-highlight); and one AG Grid page with a selected row, a hovered row and a focused cell. **Only step 5 (radius) may legitimately move their pixels, and then only at corners.**
  - FE-04.5.c — Add the three auth pages — Login, Forgot Password, Reset Password — which carry 23 of the 48 hard-coded reds and the auth path.

**Acceptance criteria**
- `pnpm --filter agentcore-frontend storybook:build` succeeds and the story index contains at least 39 component stories.
- `count(*.stories.tsx) == count(components/ui/*.tsx) == 39`, asserted in CI.
- Every story renders in both themes; the light and dark baselines are separate files.
- The three deliberate breaks each fail the suite, evidenced in the PR body.
- `deploy/golden/stories/PROVENANCE.md` exists and is complete.
- Re-baselining without the label and a second approver is blocked, demonstrated by an attempted self-approval.

**Smoke tests**

```bash
# 1 · A story exists for every primitive
ls agentcore/src/frontend/src/components/ui/*.tsx | wc -l          # PASS: 39
find agentcore/src/frontend/src -name "*.stories.tsx" | wc -l      # PASS: 39

# 2 · Both themes captured
ls deploy/golden/stories/ | grep -c -- "-dark.png"                 # PASS: equals the light count

# 3 · The net catches a 4px padding change
sed -i 's/px-4 py-2/px-4 py-3/' agentcore/src/frontend/src/components/ui/button.tsx
npx playwright test --config=.storybook/playwright.config.ts ; echo "exit=$?"
# PASS: fails, exit != 0, and names ui-button--default
git checkout agentcore/src/frontend/src/components/ui/button.tsx
```

**Done when** — a pull request that changes one component produces a check that names that component, in that theme, with three PNGs attached.

---

### FE-05 · AgentCore navigation prerequisites — the four refactors that gate everything shared

| | |
|---|---|
| **Owner** | Pranjal authors · **Basu reviews and lands** |
| **Sprint** | 1 · Mon 10 Aug – Fri 21 Aug 2026 |
| **Effort** | **3.0 engineer-days** |
| **Depends on** | FND-07 (baselines), FE-04 (per-component baseline for the sidebar) |
| **Blocks** | FE-09, FE-10, and 07 §7.2's headline claim about Administration |
| **Screens** | AgentCore sidebar and three routes; consumes **B19 Access Denied** |
| **Tables** | none |

Four standalone, no-behaviour-change pull requests, each named in 07 §7.1 and each verified in the repository. **Two of them are live defects and two of them are what make the shared administration screens buildable at all.** All four ship before FE-12 touches a colour, because all four move files that the visual-regression baseline is meant to freeze. **Never refactor the auth path and the theme in one pull request.**

**Subtasks**

- **FE-05.1** — Fix the `LoginPage` `ReferenceError` *(live defect, ships alone, first)*
  - FE-05.1.a — `src/pages/LoginPage/index.tsx:48` destructures only `{ login }` from `useContext(AuthContext)`. The `useLoginUser()` `onSuccess` handler at lines 177–182 calls `setAuthContext({ role, permissions })` and `setIsAuthenticated(true)` — **neither is imported nor defined in that module** (verified: the only occurrences of either identifier in the file are those two call sites). A `ReferenceError` therefore fires after a *successful* password login.
  - FE-05.1.b — Determine whether the two calls are dead code left by a refactor or a genuine missing state update, by comparing against what `login()` already does in `contexts/authContext`. **Do not guess.** If `login()` already sets both, delete the calls; if it does not, destructure the setters. Record which it was in the PR body.
  - FE-05.1.c — Add a Playwright test covering the password login path end to end and asserting **zero console errors**. FND-07.1.c already captures the console-error list per route; this test makes the assertion explicit rather than incidental.
  - FE-05.1.d — Ship it alone, on its own branch, with no other change in the diff. This is the auth path of a live product serving a customer.
- **FE-05.2** — Guard `/cost-limits` *(live authorisation defect)*
  - FE-05.2.a — `routes.tsx:389` declares `path="cost-limits"` with **no guard element at all**, while `admin` and `access-control` are wrapped in `ProtectedAdminRoute` and `ProtectedAccessControlRoute`. Its *menu entry* is gated on `normalizedRole` being one of `root`, `super_admin`, `department_admin`; the route behind it is not gated. **Anyone who types the URL gets in.** This is Doc 16's *guard the route, not the link* rule, violated in production.
  - FE-05.2.b — Wrap it in the appropriate guard. The guard must check a **capability**, not a role string — `platform.quota.read` through `<CapabilityGate>` once PLAT's `/me/capabilities` is live, and the existing permission key in the interim; never `role === "root"`.
  - FE-05.2.c — FND-07.1.g records the current unguarded behaviour as a deliberate, commented baseline. Updating that baseline is the evidence this fix landed; do it in the same PR.
  - FE-05.2.d — Sweep all 57 routes for the same shape and record the result. `grep -c "path=" src/routes.tsx` returns 57 — verified. Any other route whose menu entry is gated and whose route element is not is a finding named in the same PR body and fixed in a follow-up.
- **FE-05.3** — `sideBarFolderButtons` becomes a declarative `NavItem[]` registry
  - FE-05.3.a — The file is **791 lines** of hand-written JSX — verified. Nothing shared can mount into a navigation of that shape, and §6's Catalogue and Administration groups have nowhere to attach until it is a data structure.
  - FE-05.3.b — Define the contract in `@pwc/ui`: `type NavItem = { id: string; label: string; icon: string; to: string; requires: string[]; group: NavGroup; order: number; children?: NavItem[] }`. `requires` holds **namespaced action strings**, never role names, and is evaluated through `<CapabilityGate>`.
  - FE-05.3.c — Convert the existing sidebar item for item with **zero visual change**, proven by the FE-04 suite. Every current item becomes a registry entry; the JSX becomes one renderer.
  - FE-05.3.d — Export `registerNavItems(items: NavItem[])` so `@pwc/platform-screens` can contribute the Catalogue and Administration groups (FE-10) without editing AgentCore.
  - FE-05.3.e — Preserve the `sidebar-state-change` `CustomEvent` dispatched at lines 375–380 — other code listens for it and a silent removal is a cross-file regression the type checker cannot see.
- **FE-05.4** — Retire `rootVisiblePermissions`
  - FE-05.4.a — Lines 361–368 define a hardcoded six-key `Set` — `view_dashboard`, `view_platform_configs`, `view_help_support_page`, `view_approval_page`, `view_packages_page`, `view_release_management_page` — consulted **only** when the subject is root, at lines 369–372: `const can = (k) => isRootAdmin ? rootVisiblePermissions.has(k) : permissions?.includes(k)`.
  - FE-05.4.b — **This is a second, divergent authorisation model.** Root sees six sidebar items while `ProtectedPermissionRoute` grants it every route. A shared navigation cannot be built on two disagreeing sources of truth about what a user may see, and a user told they may see six things who can reach fifty has been lied to by one of the two.
  - FE-05.4.c — Replace it with a single evaluation through `<CapabilityGate>` for every subject including root. Where root genuinely should see a reduced sidebar, that is a **capability decision expressed in the action catalogue**, not a frontend `Set`.
  - FE-05.4.d — Produce a before/after diff report: for each of the seven AgentCore roles, the sidebar items visible before and after. **Any role whose visible set changes is a finding requiring a named decision**, not a silent improvement. Attach it to the PR.

**Acceptance criteria**
- A successful password login produces zero console errors, asserted by a Playwright test.
- `/cost-limits` returns the Access Denied screen for a subject lacking the capability, asserted by test, and the FND-07 baseline is updated with a comment naming this fix.
- The 57-route sweep for guard/link mismatches is complete and its result is in the PR body.
- `sideBarFolderButtons/index.tsx` is under 200 lines and contains no hand-written per-item JSX.
- `grep -rn "rootVisiblePermissions" agentcore/src/frontend/src` returns zero matches.
- The per-role before/after visibility diff is attached and every change is named.
- The FE-04 suite shows zero pixel movement on the sidebar.

**Smoke tests**

```bash
cd agentcore/src/frontend
grep -c "path=" src/routes.tsx                                     # PASS: 57
grep -rn "rootVisiblePermissions" src | wc -l                      # PASS: 0
wc -l src/components/core/folderSidebarComponent/components/sideBarFolderButtons/index.tsx
# PASS: < 200 (it is 791 today)

npx playwright test tests/auth/password-login-no-console-errors.spec.ts
# PASS: green, zero console errors

npx playwright test tests/authz/cost-limits-guarded.spec.ts
# PASS: an unprivileged persona typing /app/cost-limits lands on Access Denied, not on the page
```

**Done when** — a shared navigation group can be contributed by a package with one function call, and two live defects on the auth and authorisation paths are closed.

---

### FE-06 · `@pwc/shell` — login, product picker, entitlement gate, break-glass door

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 1 · Mon 10 Aug – Fri 21 Aug 2026 |
| **Effort** | **3.0 engineer-days** |
| **Depends on** | FE-02, FE-03, PLAT identity and `/platform/v1/auth/token` (mock until X6 lands) |
| **Blocks** | FE-07, FE-10, and Gate B criterion B1; demo steps 1–3 |
| **Screens** | **B20** Sign-in / SSO & Step-up MFA · **Product Picker** *(not in the 223 inventory — R6)* · **A5** My Work *(frame only)* · **S1** Marketing Landing |
| **Tables** | none |

The client's requirement 1 is a common login followed by a product picker, and this is the first surface built on the token package rather than the last — because it is small, because it is the screen every user sees first, and because it is the only screen where PwC branding is the entire content, which makes it the cheapest possible proof that the token package works before anything expensive depends on it. **It is built as a new surface, never as a refactor of AgentCore's `LoginPage`**, which carries the MSAL flow, five hard-coded reds and a live `ReferenceError`, and which is retained permanently as the break-glass door.

**Subtasks**

- **FE-06.1** — Sign-in / SSO & Step-up MFA *(screen B20, P0)*
  - FE-06.1.a — Entra OIDC through MSAL `loginPopup`, posting the `idToken` to `POST /platform/v1/auth/token` **same-origin**, with `credentials: 'include'` and **no configurable base origin**. Making the origin configurable is how somebody later breaks one-login-two-products; say so in a comment beside the constant.
  - FE-06.1.b — Step-up MFA for high-risk actions: the shell exposes `requireStepUp(action)` returning a fresh assertion, consumed by Break-Glass, service-account secret reveal and Emergency Patch. It is a shell capability because the products must not each implement their own.
  - FE-06.1.c — Error states, each distinct and each named: IdP unreachable; token rejected; **org suspended**; **no entitlement to any product**; control plane degraded (read-only session, `degraded=true`); MFA stale. Six states, six copies, no shared "Sign-in failed".
  - FE-06.1.d — The visual treatment of §6.4: `--gradient-cover` used sparingly, the wordmark at 2.05:1 flush to the page margin, zero radius, the 1px `#D04A02` rule. **The logo asset is blocked pending the co-branding ruling** — build against a placeholder lockup with the correct geometry so the swap is one file.
- **FE-06.2** — The Product Picker
  - FE-06.2.a — Renders **from the entitlement claim** in `GET /platform/v1/me`, never from a build-time flag and never from a frontend route guard. A tenant entitled only to AgentCore sees one card and no evidence that a second product exists.
  - FE-06.2.b — Two cards on the 12-column grid, each showing the product, the acting org, and the user's highest binding in that product. Clicking navigates to `/app` or `/helix` — a same-origin `window.location`, so the cookie is sent.
  - FE-06.2.c — The **single-entitlement short-circuit**: a user entitled to one product skips the picker entirely and lands in that product. A picker with one card is a click that teaches nothing.
  - FE-06.2.d — The **zero-entitlement state**: a named screen explaining that the account is valid but has no product entitlement, with the administrator to contact. Not a blank picker and not a login loop.
- **FE-06.3** — Session, theme and degraded continuity
  - FE-06.3.a — One `localStorage` under one origin: read and write the theme under AgentCore's existing keys `isDark` and `themePreference` so a user who set dark mode in AgentCore is not handed a white shell.
  - FE-06.3.b — Silent refresh before expiry; on a degraded refresh, mark the session `degraded=true` and render the `<StalenessIndicator>` of FE-08 rather than signing the user out. **A control-plane outage must not read as a session expiry.**
  - FE-06.3.c — Sign-out clears the cookie at the origin and redirects to `/login`, and is reachable from the chrome in all three products.
- **FE-06.4** — Mount the picker inside AgentCore through the existing stub
  - FE-06.4.a — Implement `src/customization/components/custom-product-selector.tsx`, today exactly `export function CustomProductSelector() { return <></>; }` — verified — and `custom-org-selector.tsx` beside it. They are already rendered at `appHeaderComponent/index.tsx:126-127` behind `ENABLE_AGENTCORE`, which is `false` — verified.
  - FE-06.4.b — Flip `ENABLE_AGENTCORE` to `true` in the shell-hosted deployment only, via the customization layer, so the standalone AgentCore deployment is unchanged. **This adds the product selector to AgentCore's header without editing a single file AgentCore ships behaviour from.**
  - FE-06.4.c — Self-suppression: when `whoami` reports one entitlement the component returns `<></>` — omitted, not greyed. Existence never leaks, and that includes the existence of a product the tenant was not sold.
  - FE-06.4.d — CI check for the Helix-only build: `grep -ric "agentcore\|micore" helix/frontend/dist platform/shell/dist` returns zero. This is a constraint on asset filenames, i18n keys and CSS class names, not only on rendered text.
- **FE-06.5** — The break-glass door
  - FE-06.5.a — `/app/login` remains reachable and **is not deprecated**, per 07 §9's requirement for a local authentication path in each product when the control plane is unreachable.
  - FE-06.5.b — Present it as an incident affordance: reachable from the shell's degraded state and from the support page, not from the primary login. **The design decision — discoverable enough for an operator at 3 a.m., obscure enough not to become habit — is unresolved and has no owner.** Ship the route, raise the question, do not invent the answer.

**Acceptance criteria**
- One sign-in at `http://localhost/` reaches `/app` and `/helix` with no second sign-in.
- The picker renders exactly the entitled products; a single-entitlement user never sees it; a zero-entitlement user sees the named state.
- All six sign-in error states are implemented and reachable in a test harness.
- A Helix-only production build contains zero case-insensitive occurrences of `agentcore` or `micore`.
- `CustomProductSelector` renders the switcher inside AgentCore's header with no change to any file outside `src/customization/`.
- Dark mode set in AgentCore persists into the shell and into Helix without a flash of light theme.
- `/app/login` is reachable, tested, and marked non-deprecated in code comments and in the README.

**Smoke tests**

```bash
npx playwright test platform/shell/tests/login.spec.ts
# PASS: test_one_login_two_products · test_single_entitlement_skips_picker
#       test_zero_entitlement_named_state · test_six_error_states

ENTITLEMENTS=helix pnpm --filter helix-frontend build
grep -ric "agentcore\|micore" helix/frontend/dist | awk -F: '{s+=$2} END {print s}'
# PASS: 0

curl -sI http://localhost/app/login | head -1     # PASS: 200 — break-glass door is alive
```

**Done when** — a project manager signs in once at one URL, sees exactly the products their tenant bought, and reaches both without signing in again.

---

### FE-07 · The persistent 48px chrome as one shared component

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 1–2 · Mon 10 Aug – Fri 4 Sep 2026 |
| **Effort** | **3.0 engineer-days** |
| **Depends on** | FE-06, PLAT `/me/capabilities`, PLAT `ltree` scope tree |
| **Blocks** | every screen in the register; demo steps 2, 4, 5 and every step thereafter |
| **Screens** | **A8** Scope Switcher & Stage Header · **A7** Global Search & Command Palette · **S5** Standing Governance Banners · **A6** Notifications Center *(bell only)* |
| **Tables** | none |

Screen A8 is P0 and it is the control that prevents acting in the wrong place. It renders on every authenticated screen in both products, which is why it is one component in `@pwc/ui` and not two implementations that drift. **It renders identically in both products or the illusion collapses at the moment of switching — which is precisely the moment the client will be looking.**

**Subtasks**

- **FE-07.1** — `<ScopePath>` and the scope switcher
  - FE-07.1.a — `<ScopePath>` renders an `ltree` value — `org.pwc.ifs.human_capital.hr_operations` — as `PwC India ▸ Internal Firm Services ▸ Human Capital ▸ HR Operations`. **A path is not a string:** it truncates **from the middle, never the end**, because the leaf is the part that identifies the thing; the elided segments get a hover affordance; and there is exactly one canonical presentation across both products. No such component exists in either codebase today.
  - FE-07.1.b — Each segment is a dropdown listing sibling scopes **at which the subject holds a binding**. Scopes with no binding are **omitted, not greyed**. A subject with exactly one binding renders a static string, not a one-item dropdown.
  - FE-07.1.c — The chip is labelled **`Viewing:`, not `Acting as:`**, until DECO's `set_config` org-context task lands and the token carries `scope_path`. §3.4.1 explains why, and the reason belongs in the component's own documentation because it must survive translation into 58 locales.
  - FE-07.1.d — Deep-linkable: the selected scope is a URL search parameter, so a scope selection can be shared and restored.
- **FE-07.2** — The stage selector
  - FE-07.2.a — Three hard-edged chips, `DEV · TEST · PROD`, using `--stage-dev` / `--stage-test` / `--stage-prod`. **Both amber and deep blue are `[P]` placeholders**: PwC's palette contains no blue at all, and `--stage-prod: #1F3A5F` is the one place the token file knowingly invents a colour with no PwC provenance. Render the placeholder and carry the open question.
  - FE-07.2.b — **It appears only in Context Product context and is absent everywhere else.** Stages belong to the product version, not the Lake, so Composer, Atlas and Graph render no stage selector at all — not a disabled one. A persistent global switcher would correctly read DEV whenever the user is in the Lake, which is exactly the misleading affordance this rule exists to prevent.
  - FE-07.2.c — PROD tints the page edge with a solid rule. When the selected stage has a **production-classed source binding**, the chip carries a lock glyph and a persistent sub-bar reads *"TEST is reading a PRODUCTION source — read-only, masked"*.
- **FE-07.3** — Global search and the `⌘K` command palette *(screen A7)*
  - FE-07.3.a — Built on AgentCore's existing `components/ui/command.tsx` (cmdk), which is one of the 39 primitives, so the palette is the same component in both products by construction.
  - FE-07.3.b — Federated over concepts, lakes, products, connections, service accounts, ledger entries and approvals, **scope-filtered through `visible_scopes()`** server-side. The frontend never filters results it should not have received.
  - FE-07.3.c — It must keep working inside the `/platform` route subtree. This is the single reason `/platform` is a spliced subtree and not a separate SPA, and a test asserts `⌘K` opens on a `/platform/*` route.
  - FE-07.3.d — Keyboard-first: `⌘K` / `Ctrl+K` from anywhere, arrow navigation, `Enter` to open, `Escape` to close, focus returned to the invoking element.
- **FE-07.4** — Acting-binding chip and dual-attribution stamp
  - FE-07.4.a — `<ActingBindingChip>` reads the binding from `/me/capabilities`, never from a role string, and renders `Creator @ Human Capital`.
  - FE-07.4.b — `<ActorStamp>` renders any Autopilot-executed change as **`Maya (via Autopilot)`** — never `Autopilot`, never `Maya` alone — everywhere an actor appears: Ledger rows, Atlas history, approval requests, version headers, change proposals, bulk-operation batches. Showing only the human hides that a machine acted; showing only the machine hides who is accountable. **An AI-executed edit is never anonymous and never orphaned.**
  - FE-07.4.c — A CI grep asserts no screen renders `actor.name` directly; every actor renders through `<ActorStamp>`.
- **FE-07.5** — Standing governance banners *(screen S5, P0)*
  - FE-07.5.a — Five classes in **fixed priority, never reordered**: break-glass active (red, org-wide) → admin self-grant elevation with countdown → delegation attribution → regulated-mode indicator → deprecated-version-in-use.
  - FE-07.5.b — The priority order is product law because two banners at once must resolve deterministically. `<BannerStack>` takes the full set and renders in the fixed order; a screen may not pass a custom order.
  - FE-07.5.c — Each banner carries its own dismissal rule, and **break-glass is not dismissible**. A dismissible break-glass banner is a break-glass session that looks normal.
- **FE-07.6** — Assembly and the seam test
  - FE-07.6.a — `<PlatformChrome>` composes all of the above at exactly `--chrome-height: 48px`, matching `appHeaderComponent`'s `h-[48px]` — verified at line 101.
  - FE-07.6.b — **The seam test**: a Playwright test that screenshots the top 48px of `/app` and of `/helix` and asserts they are pixel-identical to within the 0.1% tolerance. An 8px error here is an 8px seam on every screen in both products.

**Acceptance criteria**
- `<ScopePath>` truncates from the middle and reveals elided segments on hover, asserted by test at three path depths.
- A subject with no binding at a scope cannot see that scope in the switcher — omitted, not disabled, not greyed. This is Gate B criterion B2.
- The stage selector renders on Context Product screens and is **absent** on Composer, Atlas and Graph.
- `⌘K` opens on every authenticated route including `/platform/*`.
- Every actor in every product renders through `<ActorStamp>`; a grep for direct `actor.name` rendering returns zero.
- The five banners render in fixed priority and break-glass is not dismissible.
- The top 48px of `/app` and `/helix` are pixel-identical.

**Smoke tests**

```bash
npx playwright test shared/ui/tests/chrome.spec.ts
# PASS: test_scope_omits_unbound · test_scope_truncates_from_middle
#       test_stage_absent_on_atlas · test_cmdk_opens_inside_platform_subtree
#       test_banner_priority_fixed · test_breakglass_not_dismissible

npx playwright test shared/ui/tests/chrome-seam.spec.ts
# PASS: top-48px of /app and /helix identical within 0.1%

grep -rn "actor\.name" helix/frontend/src platform/shell/src shared/platform-screens/src | wc -l
# PASS: 0
```

**Done when** — a user switches product and the top bar does not move, and every action in the audit trail names the binding that authorised it.

---

### FE-08 · The universal-rule primitives and the state screens

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 1–2 · Mon 10 Aug – Fri 4 Sep 2026 |
| **Effort** | **2.5 engineer-days** |
| **Depends on** | FE-03, FND-04 (the typed error envelope), FND-05.3 (`CapabilityGate`) |
| **Blocks** | every screen in the register; Gate B criterion B5 |
| **Screens** | **B19** Access Denied · **S2** Empty States ×4 · **S3** Quota Exceeded · **S4** Job Failure & Error Detail · **S6** Approval Staleness · **K3** Degraded / Live-Data-Unavailable · **B18** My Access / Capabilities |
| **Tables** | none |

Eight of the register's screens are states, six of them P0, and they are the ones cut first and missed most. They are grouped into one task because they share one mechanism — the typed error envelope carrying `reason_code` and `correlation_id` — and because a product whose denials are inconsistent is a product whose denials are not trusted. **Getting this wrong produces the worst outcome available: a user who cannot tell "you may not do this" from "we cannot do this right now".**

**Subtasks**

- **FE-08.1** — Disabled, never hidden
  - FE-08.1.a — `<ActionButton action scope>` in `@pwc/ui`, wrapping `<CapabilityGate>`. Renders enabled, or disabled with the machine-readable reason as a tooltip and as `aria-describedby` text. **It never renders nothing.**
  - FE-08.1.b — Two visually distinct disabled treatments, because they mean different things and a user must be able to act on the difference: `<DisabledBecauseUnauthorised>` (you may not) and `<DisabledBecauseDegraded>` (we cannot right now). Same affordance, different icon, different reason class.
  - FE-08.1.c — A lint rule forbidding conditional rendering of an action control on a capability check: `{can(x) && <Button/>}` fails review. The gate is a prop, not an `if`.
- **FE-08.2** — Access Denied *(screen B19, P0)*
  - FE-08.2.a — A route, not a toast and not a redirect. Shows the attempted action in namespaced form, the scope through `<ScopePath>`, the exact binding that would grant it — read from the capability response, never composed in the frontend — and a deep link into the Role Binding Editor pre-filled with subject, scope and role.
  - FE-08.2.b — Carries `correlation_id` in selectable text. It is the first thing support asks for and the one string a user cannot produce from a screenshot.
  - FE-08.2.c — **Names no object.** *"You do not have access to lake `hr-core-v3`"* is an existence leak dressed as helpfulness. The denial names the action and the scope only.
- **FE-08.3** — The 404 that does not leak
  - FE-08.3.a — Exactly one `<NotFound>` component, taking **no object-identifying props at all**, so the leak is structurally impossible rather than merely discouraged.
  - FE-08.3.b — The document `<title>` is identical for `not_found` and `not_visible`, and the object title is never pre-fetched into the tab before the fetch resolves.
  - FE-08.3.c — Nothing is logged to the console that distinguishes the two cases — it is visible in a screen-share and in any error-reporting SDK.
  - FE-08.3.d — A test asserts the rendered DOM for a nonexistent id and a valid-but-foreign id are byte-identical after normalisation, **and** that the render times are within a bounded delta. This is the frontend half of Gate B criterion B5.
- **FE-08.4** — Degraded and stale
  - FE-08.4.a — `<StalenessIndicator>` renders the age from `X-Platform-Staleness`. Under FND-05.2.e an L2 read is exact and carries no header, so the indicator renders **nothing** rather than "unknown".
  - FE-08.4.b — `<TypedErrorEnvelope>` renders `reason_code`, `correlation_id` and a human sentence, with a copy control. Never a bare "Something went wrong".
  - FE-08.4.c — Screen **K3 Degraded / Live-Data-Unavailable**: states that this is a platform condition and not a permission one; what is still trustworthy; what is not. **Honest degradation, never a silent fallback and never a hallucinated answer.**
  - FE-08.4.d — Mutations fail closed with the typed 503; entitlement checks fail open for 24 hours. The UI must reflect both without implying the other: an outage is not a licence revocation.
- **FE-08.5** — The remaining state screens
  - FE-08.5.a — **S2 Empty States**, four variants — no workspace, no connection, no lake, no concept. Each says what the surface is for and offers **one** next action. A zero-state that reads as a broken query is the most common way a new tenant abandons a product.
  - FE-08.5.b — **S3 Quota Exceeded / Throttled**: which of the five quota dimensions was hit, **what degrades first**, and when it resets. A tenant is never mystified.
  - FE-08.5.c — **S4 Job Failure & Error Detail**: an actionable cause, the `reason_code`, the `correlation_id`, a link to the run in the Job & Run Console — never a stack trace.
  - FE-08.5.d — **S6 Approval Staleness Notice**: the approved artifact changed after approval, what changed, and that the approval must be re-taken. Approvals go stale like a pull request needing a rebase, and an approver who signs a diff that no longer exists is the failure this screen exists to prevent.
  - FE-08.5.e — **B18 My Access / Capabilities**: what this user can do, where, and **why an action is unavailable**. It is the screen that makes *the interface never enforces, it only reflects* legible to the person it constrains.

**Acceptance criteria**
- No screen in any of the three frontends conditionally renders an action control on a capability check; the lint rule is green.
- Access Denied names action, scope, required binding and a request route, and names no object.
- The nonexistent-id and foreign-id renders are byte-identical after normalisation and within the timing delta.
- All four empty states, Quota Exceeded, Job Failure, Approval Staleness and Degraded are routable and reachable in a test harness.
- `<TypedErrorEnvelope>` is the only error presentation in any of the three apps; a grep for `"Something went wrong"` returns zero.
- My Access lists capabilities from `/me/capabilities` and renders a reason for each unavailable action.

**Smoke tests**

```bash
npx playwright test shared/ui/tests/universal-rules.spec.ts
# PASS: test_denied_names_binding_not_object
#       test_foreign_id_and_missing_id_render_identically
#       test_disabled_reason_visible_and_machine_readable
#       test_degraded_distinct_from_unauthorised

grep -rn "Something went wrong" agentcore/src/frontend/src helix/frontend/src platform/shell/src | wc -l
# PASS: 0
```

**Done when** — every denial in both products says the same thing in the same shape, and a user can tell a permission problem from an outage without asking.

---

### FE-09 · `@pwc/ui` — extract the 39 primitives out of AgentCore

| | |
|---|---|
| **Owner** | Pranjal authors · **Basu reviews and lands** |
| **Sprint** | 2 · Mon 24 Aug – Fri 4 Sep 2026 |
| **Effort** | **3.0 engineer-days** |
| **Depends on** | **FE-04 green** *(hard gate)*, FE-03, FE-05 |
| **Blocks** | FE-10, FE-11 |
| **Screens** | none directly; all 223 are built from these primitives |
| **Tables** | none |

07 §7.4 rules extraction over copy-and-converge because the sole argument for copying was a constraint that no longer exists, and copying *guarantees the drift the client is paying to prevent*. This task is mechanical by design: **zero behaviour change, proven by zero screenshot diffs**, which is only possible because FE-04 built the instrument that can prove it. **Do not start this task until all five exit criteria of §5.2 are true.**

**Subtasks**

- **FE-09.1** — Create the workspace and the package
  - FE-09.1.a — There is **no npm workspace and no `package.json` anywhere in the repository except the frontend one** — verified. Create the pnpm workspace at the repository root with `shared/*`, `platform/shell`, `helix/frontend` and `agentcore/src/frontend` as members.
  - FE-09.1.b — `shared/ui` builds with `tsup` or Vite library mode to ESM + types, `peerDependencies` on React, `@pwc/design-tokens` as a real dependency, and **the 17 `@radix-ui/react-*` packages as peer dependencies** so a consumer cannot end up with two copies of a context provider.
  - FE-09.1.c — Semver, exact pin in AgentCore, `CODEOWNERS` entry. A pinned shared package does not couple release trains; an unpinned one does. That distinction was already made for the token package and it generalises without modification.
- **FE-09.2** — Decouple the primitives from AgentCore's stores
  - FE-09.2.a — Audit all 39 for imports of `@/stores/*`, `@/contexts/*`, `@/controllers/*` and `@/customization/*`. Every such import is a coupling that must become a prop or a context the consumer provides.
  - FE-09.2.b — `sidebar.tsx` and `command.tsx` are the two most likely to be coupled and the two most load-bearing for FE-05 and FE-07 respectively. Do them first; if either cannot be decoupled without behaviour change, **stop and report** rather than refactoring behaviour inside an extraction PR.
  - FE-09.2.c — Anything that cannot be decoupled stays in AgentCore and is recorded, by name, in `shared/ui/NOT_EXTRACTED.md` with the reason. A partial extraction that is honest about its boundary is worth more than a complete one that smuggled a behaviour change through.
- **FE-09.3** — The import codemod
  - FE-09.3.a — `jscodeshift` transform rewriting `@/components/ui/x` to `@pwc/ui` across `agentcore/src/frontend/src`. Run it, commit the transform alongside the result so it is auditable and re-runnable.
  - FE-09.3.b — Leave a re-export shim at `src/components/ui/index.ts` for one release, so a missed import path is a deprecation warning rather than a build failure. **Expand-contract, applied to imports.**
  - FE-09.3.c — Remove the shim in a separate, later PR. Never in the same one.
- **FE-09.4** — Prove zero behaviour change
  - FE-09.4.a — FE-04 suite: **zero pixel diffs across 39 components × 2 themes.**
  - FE-09.4.b — `agentcore-golden`: zero DOM diffs across 57 routes × 3 personas, zero new console errors.
  - FE-09.4.c — `css-purge-guard` green on a **production** build of all three apps. This is the step at which the purge trap actually bites, because it is the first time components live outside `./src/`.
  - FE-09.4.d — Bundle-size delta recorded in the PR body. An extraction that doubles the bundle has broken something even if it renders identically.
- **FE-09.5** — Consume from the other two apps
  - FE-09.5.a — `platform/shell` and `helix/frontend` replace their scaffolded local primitives with `@pwc/ui`.
  - FE-09.5.b — A CI check asserts neither new app contains a file under `src/components/ui/`. That directory existing in a consumer is the first step of the drift this task exists to prevent.

**Acceptance criteria**
- `shared/ui` exports all extracted primitives and builds to ESM with types.
- `grep -rn "@/components/ui/" agentcore/src/frontend/src | wc -l` returns 0 after the shim is removed.
- FE-04: zero pixel diffs, 39 components, both themes.
- `agentcore-golden`: zero DOM diffs, 57 routes, 3 personas.
- `css-purge-guard` green on production builds of all three apps.
- `shared/ui/NOT_EXTRACTED.md` names every primitive that stayed behind and why.
- Neither new app has a `src/components/ui/` directory.
- Bundle-size delta is recorded and is within ±5%.

**Smoke tests**

```bash
pnpm --filter @pwc/ui build && pnpm -r build
npx playwright test --config=.storybook/playwright.config.ts     # PASS: 78 stories, 0 diffs
npx playwright test agentcore/src/frontend/tests/golden/          # PASS: 0 DOM diffs

grep -rn "@/components/ui/" agentcore/src/frontend/src | wc -l    # PASS: 0
ls helix/frontend/src/components/ui 2>/dev/null | wc -l           # PASS: 0
grep -c "pwc-purge-canary" agentcore/src/frontend/dist/assets/*.css  # PASS: >= 1
```

**Done when** — one button component exists in the estate, both products import it by exact version, and no pixel moved.

---

### FE-10 · `@pwc/platform-screens` — the shared route subtree and the two sidebar groups

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 2 · Mon 24 Aug – Fri 4 Sep 2026 |
| **Effort** | **1.5 engineer-days** |
| **Depends on** | FE-05 (`NavItem[]`), FE-09, PLAT administration screens |
| **Blocks** | 07 §7.2's headline claim; demo steps 4, 5 and 17 |
| **Screens** | the frame for **B1–B18** and **C1–C9**; the screens themselves are PLAT's |
| **Tables** | none |

07 §7.1 rules that `/platform` is **not** a separate SPA: it is a route subtree exported by a package and spliced into whichever product router is mounted, which is what preserves the persistent chrome and the global `⌘K` across it. This task builds the splice and the two shared sidebar groups. **It does not build the administration screens** — those are PLAT's ~36-screen surface — and the distinction matters for the budget.

**Subtasks**

- **FE-10.1** — The route subtree
  - FE-10.1.a — `shared/platform-screens` exports `platformRoutes: RouteObject[]` mounted at `/platform`, plus a `PlatformScreensProvider` taking the `@pwc/platform-client` instance so the package makes no assumption about how the host authenticates.
  - FE-10.1.b — Splice into `agentcore/src/frontend/src/routes.tsx`, into `helix/frontend`, and into `platform/shell`. **One splice point per app, one line each.**
  - FE-10.1.c — A test asserts `⌘K` opens and the chrome renders on a `/platform/*` route in **all three** hosts. This is the property that justifies the subtree over an SPA, and it must be asserted rather than assumed.
  - FE-10.1.d — Every screen in the subtree is capability-gated through `<CapabilityGate>` on the **route**, not on the link (Doc 16's rule, and the defect FE-05.2 fixes).
- **FE-10.2** — The two shared sidebar groups
  - FE-10.2.a — **Catalogue** — Models, MCP Servers, **Connections**, Guardrails. **Administration** — Users, Access, Workspaces, Approvals, Quotas, Secrets, Audit. Contributed as `NavItem[]` through `registerNavItems()` from FE-05.3.d.
  - FE-10.2.b — **Do not impose Helix's eight sections on AgentCore.** What is shared is the top bar and these two groups, and nothing else. 07 §7.2 is explicit and a well-meaning attempt to unify the navigation further will break AgentCore's mental model for its existing users.
  - FE-10.2.c — **Administration appears in AgentCore's sidebar for the first time.** Today `/admin`, `/access-control` and `/cost-limits` are reachable only from an avatar dropdown, which is the actual reason nobody finds them. Record this in the PR body: it is a discoverability fix delivered as a side effect and it is a good line for the client.
  - FE-10.2.d — Note for the demo script: **there is no Departments screen and no Organizations screen anywhere in `routes.tsx`** — they exist only as filter dropdowns inside `AdminPage`. The control plane is not taking a capability away from AgentCore; it is giving it one it has never had. The Workspaces screen therefore has **no incumbent visual language to preserve**, which is why it should be designed to the PwC grid from the first pixel and used as the demonstration screen.
- **FE-10.3** — `/ops` stays separate
  - FE-10.3.a — Scaffold `/ops` as its own deployable, Root only, with its own minimal chrome and **no** dependency on the tenant apps. It must remain usable when they are down or mid-migration — a console that cannot be reached during the incident it exists to diagnose is not a console.
  - FE-10.3.b — `/ops` renders **no** lake, product, concept, answer or ledger-content surface. **The shape of the console is itself the isolation control**: there is no screen to harden because there is no screen.
  - FE-10.3.c — No "view as tenant", no impersonation, anywhere in the `/ops` bundle. A CI grep for `impersonat` in `ops/` returns zero.

**Acceptance criteria**
- `/platform/users` renders inside AgentCore, inside Helix and inside the shell, with the same chrome and a working `⌘K` in all three.
- The Catalogue and Administration groups appear in AgentCore's sidebar, contributed by the package with no per-item JSX in AgentCore.
- Every `/platform/*` route is capability-gated on the route element.
- `/ops` builds and runs with the tenant apps stopped.
- `grep -ri "impersonat" ops/src` returns zero matches.

**Smoke tests**

```bash
npx playwright test shared/platform-screens/tests/splice.spec.ts
# PASS: test_platform_renders_in_all_three_hosts · test_cmdk_works_in_subtree
#       test_route_guarded_not_link

docker compose stop agentcore helix-core helix-fe agentcore-fe
curl -sI http://localhost/ops/ | head -1        # PASS: 200 — /ops survives the tenant apps
```

**Done when** — a Workspace Admin creates a workspace once, from inside whichever product they happened to be in, and it exists for both.

---

### FE-11 · The dense administration grid standard

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 2 · Mon 24 Aug – Fri 4 Sep 2026 |
| **Effort** | **1.5 engineer-days** |
| **Depends on** | FE-09 |
| **Blocks** | nothing hard; unblocks consistency on ~40 grid screens |
| **Screens** | consumed by **B3, B6, B10, B14, B17, C5, D1, I11, J1, J5, L3, M2, O3** and every other list surface |
| **Tables** | none |

Users, Access, Approvals, Audit, Quotas, Consumer Registry, Model Registry, Connections Health and roughly thirty more are grids. AgentCore's grid is AG Grid through a 194-line pure alias layer. **Row density, zebra policy, sticky-header behaviour, empty state, error state and bulk selection are defined once, expressed through the nine shadcn tokens that alias layer consumes — not re-invented per screen.** PwC print supplies the hairline inventory and the 1px white separator over tinted fill; it supplies nothing at all about interaction states, and that gap is now load-bearing.

**Subtasks**

- **FE-11.1** — `<DataGrid>` in `@pwc/ui`
  - FE-11.1.a — Wraps AG Grid with the `ag-theme-shadcn` alias layer, **never touching that file**. It consumes `--primary`, `--accent`, `--background`, `--border`, `--foreground`, `--muted`, `--muted-foreground`, `--placeholder-foreground` and `--secondary-foreground` — the nine, verified — and inherits the restyle for free.
  - FE-11.1.b — Two densities: `comfortable` (40px rows) and `compact` (32px). Administration screens default to compact; consumer-facing lists default to comfortable.
  - FE-11.1.c — Zebra **off** by default. PwC print separates with hairlines and tinted fills, not stripes, and zebra fights the 1px white separator over tinted fill that is the measured PwC pattern.
  - FE-11.1.d — Sticky header always; sticky first column when the first column is the object identifier.
- **FE-11.2** — The five states every grid must implement
  - FE-11.2.a — **Loading** — skeleton rows at the configured density, never a spinner over an empty grid.
  - FE-11.2.b — **Empty** — the S2 empty state inside the grid frame, with the single next action.
  - FE-11.2.c — **Filtered-to-empty** — visually distinct from empty, offering *clear filters*. Conflating them is how a user concludes the data is gone.
  - FE-11.2.d — **Error** — `<TypedErrorEnvelope>` inline, with retry.
  - FE-11.2.e — **Partially visible** — a scope-filtered result set says so: *"showing 12 of your scopes; some rows are outside your bindings"*, never a silently short list. A silently short list is how an administrator concludes a user has no bindings when in fact they have bindings elsewhere.
- **FE-11.3** — Bulk selection as an auditable action
  - FE-11.3.a — Selection affordance, select-all-on-page versus select-all-matching stated explicitly (they are different and users conflate them), and a persistent count.
  - FE-11.3.b — Every bulk action shows a **dry-run preview** before it commits and writes **one** ledger entry for the batch, not N. Doc 16 requires this for the Atlas Bulk Operations Console and it generalises to every grid.
  - FE-11.3.c — Undo where the underlying action supports it; where it does not, say so in the confirmation rather than offering a hopeful undo.

**Acceptance criteria**
- `<DataGrid>` exists in `@pwc/ui` and no screen instantiates AG Grid directly.
- All five states are implemented and reachable in Storybook.
- `src/style/ag-theme-shadcn.css` is unmodified — the FE-03.3.b hash assertion is still green.
- Bulk actions render a dry-run preview and produce exactly one ledger entry per batch.
- Filtered-to-empty is visually distinct from empty, asserted by a pixel test.

**Smoke tests**

```bash
grep -rn "AgGridReact" helix/frontend/src shared/platform-screens/src | grep -v "shared/ui" | wc -l
# PASS: 0 — every grid goes through <DataGrid>

npx playwright test --config=.storybook/playwright.config.ts --grep "data-grid"
# PASS: 10 stories (5 states × 2 themes), 0 diffs

git diff --stat HEAD -- agentcore/src/frontend/src/style/ag-theme-shadcn.css
# PASS: no output — the alias layer was never hand-edited
```

**Done when** — every administration table in both products looks like the same table, and a scope-filtered list says so.

---

### FE-12 · The AgentCore restyle, steps 2–5 — authored by FE, landed by DECO

| | |
|---|---|
| **Owner** | Pranjal authors · **Basu lands** |
| **Sprint** | 3 · Mon 7 Sep – Tue 15 Sep 2026 |
| **Effort** | **2.5 engineer-days** |
| **Depends on** | FE-03, FE-04 green, FE-06 (the shell must exist first), 07 D30 for the SVGs |
| **Blocks** | nothing; it is deliberately last because it is the most visible |
| **Screens** | all 57 AgentCore routes, visually |
| **Tables** | none |

Steps 2 to 5 of the five-step order. Each is independently revertible and the visually riskiest ships last. **It comes after the shell exists**, because restyling before that means restyling AgentCore twice — once standalone and once as a path-mounted surface under shared chrome — and the second pass is the one that finds the seams.

**Subtasks**

- **FE-12.1** — Step 2: flip `--button-primary` and `--login-sso-button-bg`
  - FE-12.1.a — **A correction to Doc 04 §6 step 2, found by reading the file rather than the document. It is not a two-line diff; it is a six-line diff, because the `.dark` block sets its own values.** Verified in `src/style/index.css`:

```css
/* light — lines 209, 212, 216 */
--button-primary:      #DA2128;   →  var(--pwc-tangerine)      /* #D04A02 */
--button-primary-hover:#b81b20;   →  var(--pwc-tangerine-700)  /* #B03E02 */
--login-sso-button-bg: #da2128;   →  var(--pwc-tangerine)

/* dark — lines 483, 486, 490.  NOTE: --button-primary is `white` in dark, not a red. */
--button-primary:      white;     →  #F4712E   /* 6.11:1 on #18181B; #D04A02 is 3.93:1 and FAILS */
--button-primary-hover:#ffffff;   →  #FF8A4C   /* 7.59:1 */
--login-sso-button-bg: #da2128;   →  #F4712E
```

  - FE-12.1.b — `components/ui/button.tsx` funnels the default variant through `bg-[var(--button-primary)] text-[var(--button-primary-foreground)] hover:bg-[var(--button-primary-hover)] disabled:bg-[var(--button-primary-disabled)]`, so these six lines restyle **every primary button in the application and the SSO login button** in one commit. This is the highest-visibility, lowest-risk change available and it is the one to demonstrate to the client.
  - FE-12.1.c — **Do not touch `--primary`.** It is `0 0% 0%` in light and `0 0% 100%` in dark; 326 files consume it as a neutral, and `ag-theme-shadcn.css:18` binds it to `--ag-checkbox-checked-color` with `!important`. FE-03.3.c asserts this and must stay green through this PR.
  - FE-12.1.d — Note that in dark mode `--button-primary-foreground` is `#0c0c0c` and `--button-primary-disabled` is `#f0a3a6` — a *pink* derived from the old red, which will look wrong against orange. Derive a tangerine-based disabled value in the same commit rather than leaving a pink ghost.
- **FE-12.2** — Step 3: codemod the 48 hard-coded literals
  - FE-12.2.a — Six spellings, not one: `#da2128`, `#da2121`, `#da2020`, `#b81b20`, `#b81c22`, `#f0a3a6`, case-insensitively. **A naïve find-and-replace on one string leaves a half-red UI.**
  - FE-12.2.b — Scope: `.ts`, `.tsx` and `.css` under `src/` only. Subtract the 10 legitimate token definitions in `index.css`. **Delete `src/style/index copy.css` outright** — 3 occurrences, nothing imports it, verified.
  - FE-12.2.c — Replace with `bg-primary` / `text-primary` / `border-primary` / `ring-primary` utilities where a Tailwind utility fits, and `var(--button-primary)` where it does not.
  - FE-12.2.d — `src/pages/ObservabilityPage/theme.ts` gets separate treatment: it is a parallel JavaScript theme object (`THEME.primary = "#da2128"` plus a six-entry `chartColors` array) feeding Recharts SVG fills, bypassing tokens entirely. Replace it with values read from `@pwc/design-tokens`' `tokens.ts` export.
  - FE-12.2.e — `src/App.css:242` sets `--info-foreground: #da2128`, overriding `index.css`'s `#141653` — verified. That is a live cascade collision, not a literal to swap. Resolve it explicitly and record which value won.
  - FE-12.2.f — **The four brand SVGs are carved out and blocked** by 07 D30: `assets/micore.svg`, `mothersonLogo.svg`, `motherson_name.svg`, `sen_sei.svg`. The codemod does not touch `src/assets/`. They stay red until a commercial owner rules.
  - FE-12.2.g — Ship as its own PR with before/after screenshots. Verify with `grep -ric "da2128\|da2121\|da2020" src` returning only the token file and the four SVGs.
- **FE-12.3** — Step 4: swap the fonts
  - FE-12.3.a — Self-host under `public/fonts/`. **Delete the `fonts.googleapis.com` `<link>` at `index.html:10` and `:13`** — verified — which fetches Chivo, Inter and JetBrains Mono at runtime. That CDN dependency fails in an air-gapped or restricted enterprise deployment and must go regardless of which family wins.
  - FE-12.3.b — Update `--font-sans`, `--font-mono` and `--font-chivo` at `index.css:14-16`. **The swap is three files, not one:** `font-family: Inter, system-ui, sans-serif` is hard-coded outside the token layer at `src/style/applies.css:15` — verified — and in roughly fifteen `.nbk_*` rules in `src/style/classes.css`.
  - FE-12.3.c — **Gated on the webfont licence.** Helvetica Neue LT Pro and ITC Charter are commercially licensed through Monotype/Linotype and self-hosting for a customer-facing multi-tenant SaaS needs a per-domain or per-pageview licence PwC may or may not hold. If it is unresolved, **ship the Arial tier** — Arial is not a degradation, it is brand-sanctioned, because PwC's own Office theme specifies Arial as both `majorFont` and `minorFont`.
  - FE-12.3.d — Validate every layout at **both** tiers. Charter and Georgia have materially different x-heights and the 1.0 display leading is tight enough that a substitution can collide ascenders and descenders.
- **FE-12.4** — Step 5: the radius flip, alone, behind a flag
  - FE-12.4.a — Highest churn in the workstream: every card, input, button, dialog, popover, dropdown and node. Ships alone, behind a flag, after everything above has settled.
  - FE-12.4.b — The preset already replaces the whole `borderRadius` block with explicit values (FE-03.1.c), so this step is a flag flip plus a baseline update, not a config change. **The `calc()` trap has already been defused; do not re-open it.**
  - FE-12.4.c — This is the only step permitted to move flow-canvas pixels, and only at node corners. Re-run FE-04.5.b and inspect the diff by eye, not only by threshold.

**Acceptance criteria**
- Every primary button and the SSO login button render `#D04A02` in light and `#F4712E` in dark.
- `--primary` is unchanged; the FE-03.3.c assertion is green.
- `grep -roiE "#(da2128|da2121|da2020|b81b20|b81c22|f0a3a6)" src --include=*.ts --include=*.tsx --include=*.css | wc -l` returns **10** — the token definitions only.
- `src/style/index copy.css` no longer exists.
- `index.html` contains no reference to `fonts.googleapis.com`.
- `src/assets/` is untouched by every PR in this task.
- The functional-colour immutability gate is green at every step.
- Each of the four steps is revertible by a single commit revert, demonstrated once on a scratch branch.

**Smoke tests**

```bash
cd agentcore/src/frontend
grep -roiE "#(da2128|da2121|da2020|b81b20|b81c22|f0a3a6)" src \
  --include=*.ts --include=*.tsx --include=*.css | wc -l        # PASS: 10 (index.css only)
ls "src/style/index copy.css" 2>/dev/null ; echo "exit=$?"      # PASS: exit=2, file gone
grep -c "googleapis" index.html                                  # PASS: 0
git diff --stat HEAD~4 -- src/assets/                            # PASS: no output

npx vitest run ci/token-immutability.test.ts                     # PASS: 123 values × 2 themes
npx playwright test --config=.storybook/playwright.config.ts     # PASS after baseline update
```

**Done when** — AgentCore and Helix sit side by side on one origin and a client cannot tell which orange belongs to which product.

---

### FE-13 · The terminology rename, through i18n values only

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 3 · Mon 7 Sep – Tue 15 Sep 2026 |
| **Effort** | **0.75 engineer-days** |
| **Depends on** | FE-04 (a translation change is a layout change), 07 D24 for the two blocked renames |
| **Blocks** | nothing |
| **Screens** | every AgentCore screen carrying a nav or menu label |
| **Tables** | **none — and that is the point** |

A design system that ships two vocabularies for one object is not a design system. 07 §7.3 rules the vocabulary, and because every one of these words is a user-visible string the ruling is executed here. **The rename is cheap, and the reason it is cheap is genuine good fortune:** AgentCore runs `react-i18next` with **natural-language keys** — the key *is* the English string — so this is an edit to JSON **values**, reversible by reverting one line.

| AgentCore today | Becomes | Status |
|---|---|---|
| Department | **Workspace** | Ruled |
| Department Admin | **Workspace Admin** | Ruled |
| Connectors | **Connections** | Ruled — the page is a data-source connection registry, not an agent-tool list |
| Agent Control Panel | **Agent Runtime** | Ruled |
| root | **Platform Operator** | Ruled, **UI only** — the role key stays `root` |
| Developer → Creator | — | **BLOCKED on D24** |
| Business User → Consumer | — | **BLOCKED on D24** |
| Agent · Context Product | *both kept* | Ruled, **permanently** |

**Subtasks**

- **FE-13.1** — Edit values, never keys, never schema
  - FE-13.1.a — Edit `src/i18n/locales/en-US/translation.json` values only. The file already contains, verified in the source dossier: `"Department": "Department"` at line 519, `"Business User"` at 950, `"Department Admin"` at 951, `"Developer"` at 977 and `"Creator"` at 1117.
  - FE-13.1.b — Regenerate the other **58 locale folders** through the existing script — there are 59 in total, verified by `ls src/i18n/locales | wc -l`.
  - FE-13.1.c — **Do not rename the schema.** `department_id`, `dept_id`, `parent_dept_id` and every `view_*` permission key stay exactly as they are. API responses keep `department_id` / `department_name` for one release with `workspace_id` / `workspace_name` added as aliases. A vocabulary change that reaches the database is not a vocabulary change, it is a migration, and it collides with every phase of 07 §6.
- **FE-13.2** — The two blocked renames, and why the block is a principle
  - FE-13.2.a — Developer → Creator and Business User → Consumer **cannot ship**, because the two AgentCore roles hold **byte-identical 29-key permission lists**. Renaming them to two Helix roles with materially different authority ships a distinction the backend does not enforce — a UI that lies about capability.
  - FE-13.2.b — The rename waits on 07 D24: collapse `business_user` into `creator` with a display-only persona label, or register it as a distinct role. Either way **a per-user diff report comes first**.
  - FE-13.2.c — Record this in the design system as a principle, not as an exception: **a label is a claim about what the system does, and shipping a label the system cannot honour is a defect whatever it looks like.**
- **FE-13.3** — What the rename costs in layout, which a token file cannot absorb
  - FE-13.3.a — "Workspace" is shorter than "Department" so nothing overflows in English — but **"Platform Operator" is materially longer than "root"**, and it lands in the avatar menu, in every audit row, in approval assignee chips and in table columns sized for a four-character string.
  - FE-13.3.b — Size nav and chip components for the **longest** term in the vocabulary, not the current one.
  - FE-13.3.c — Re-run the FE-04 suite after the JSON edit. **A translation change is a layout change.**
  - FE-13.3.d — Validate at the **widest** locale, not only `en-US`. German and Finnish compound forms break first, and 58 locales regenerate from these values.
- **FE-13.4** — The glossary as a versioned artefact
  - FE-13.4.a — Ships in `shared/design-tokens/GLOSSARY.md`, versioned with the token package, as the single source both products' copy is written against. **Not in a wiki, and not in whichever screen shipped first** — that is precisely how two products end up calling one object two names.

**Acceptance criteria**
- `grep -c '"Department"' src/i18n/locales/en-US/translation.json` shows the key present and the value changed to `Workspace`.
- No `.py`, `.sql` or migration file changes in the rename PR — asserted by a path filter on the diff.
- All 59 locale folders regenerate without error.
- The FE-04 suite is green after the rename, including at the widest locale.
- `GLOSSARY.md` ships with the token package and both blocked renames are recorded as blocked, with D24 named.

**Smoke tests**

```bash
cd agentcore/src/frontend
ls src/i18n/locales | wc -l                                   # PASS: 59
git diff --name-only HEAD~1 | grep -E "\.(py|sql)$" | wc -l   # PASS: 0
jq -r '."Department"' src/i18n/locales/en-US/translation.json # PASS: "Workspace"
npx playwright test --config=.storybook/playwright.config.ts  # PASS: no overflow at de-DE
```

**Done when** — the two products call one object by one name, and the database still calls it `department_id`.

---

### FE-14 · Accessibility conformance and the screen-register close-out

| | |
|---|---|
| **Owner** | Pranjal |
| **Sprint** | 3 · Mon 7 Sep – Tue 15 Sep 2026 |
| **Effort** | **1.5 engineer-days** |
| **Depends on** | FE-07, FE-08, FE-11 |
| **Blocks** | nothing; it is the evidence the programme shipped what it said it shipped |
| **Screens** | every screen built by every track |
| **Tables** | none |

Two jobs. Prove the accessibility floor of §3.7 with an automated gate plus one manual pass that automation cannot do, and reconcile the screen register in §9 against what actually shipped, so the client receives a truthful statement of coverage rather than a plan.

**Subtasks**

- **FE-14.1** — The automated gate
  - FE-14.1.a — `axe-core` through `@axe-core/playwright` across every Storybook story and every routable screen, in both themes. Fail on any *serious* or *critical* violation; report *moderate*.
  - FE-14.1.b — A keyboard-traversal test per screen: every interactive element reachable by `Tab`, no trap, `Escape` closes every overlay, `⌘K` opens from every screen.
  - FE-14.1.c — A focus-visibility grep: any `outline-none` in a `.tsx` whose class list lacks a `focus-visible:` ring fails the build.
  - FE-14.1.d — A contrast assertion over the token pairs: `--color-fg` on `--color-bg`, `--color-link` on `--color-bg`, `--color-primary-fg` on `--color-primary`, in both themes. Record the values: `#D04A02` on white is **4.5041:1** and passes AA by four thousandths; `#B03E02` is 5.94:1 and is what links and 12px text must use; `#D04A02` on `#18181B` is **3.93:1 and fails**, which is why the dark primary is `#F4712E` at 6.11:1.
  - FE-14.1.e — A reduced-motion assertion: with `prefers-reduced-motion: reduce`, no element has a non-zero `animation-duration` or `transition-duration` above 0.01s except explicitly allow-listed progress indicators.
- **FE-14.2** — Never colour alone
  - FE-14.2.a — Audit every status rendering across both products for an accompanying icon **and** text label. Five of PwC's six accents are warm and there is no green and no blue, so hue alone cannot carry status here.
  - FE-14.2.b — Assert specifically that **ERRORED renders visually distinct from REJECTED** by shape and words, not by hue. *"The gate could not run"* is not a quality verdict, and recording it as one is a false quality claim in a governed product.
- **FE-14.3** — The colour-vision simulation pass *(manual, and the one automation cannot do)*
  - FE-14.3.a — Deuteranopia and protanopia simulation over the flow canvas at 100% and 50% zoom, over the status chips, over the stage selector and over the gate-report verdicts.
  - FE-14.3.b — Record the findings with screenshots in `docs/accessibility/colour-vision-pass.md`. **This is the check that catches the warm-palette problem before a user does.**
- **FE-14.4** — Screen-register close-out
  - FE-14.4.a — Re-walk §9 row by row and mark each screen `shipped` / `partial` / `not built`. **A screen is `shipped` only if it is routable, capability-gated, has an empty state and has an error state.** Three of four is `partial`.
  - FE-14.4.b — Publish the honest coverage figure against the published totals — 39 P0, 90 P1, 67 P2, 27 P3 — and against the golden-thread subset of §9.1.
  - FE-14.4.c — Hand the delta to the delivery lead as the input to the option A / B / C decision of `00 §7`. **This is the artefact that makes "internal pilot" versus "production deployment" a decision made on evidence rather than on optimism.**

**Acceptance criteria**
- Zero serious or critical `axe-core` violations across all built screens in both themes.
- Keyboard traversal passes on every built screen; `⌘K` opens from every one.
- The focus-visibility grep returns zero offenders.
- All four contrast pairs pass in both themes, with the measured values recorded.
- The reduced-motion assertion passes.
- Every status rendering carries an icon and a label; ERRORED and REJECTED are distinguishable in greyscale.
- The colour-vision pass is documented with screenshots.
- The screen register is marked row by row and the coverage figure is published.

**Smoke tests**

```bash
npx playwright test tests/a11y/ --reporter=line
# PASS: 0 serious, 0 critical, both themes

grep -rnE "outline-none" agentcore/src/frontend/src helix/frontend/src platform/shell/src \
  | grep -v "focus-visible:" | wc -l                        # PASS: 0

npx vitest run tests/a11y/contrast.test.ts
# PASS: fg/bg, link/bg, primary-fg/primary — light and dark

grep -c "| shipped |" docs/screen-register-closeout.md      # PASS: the published coverage count
```

**Done when** — a client receives a screen-by-screen statement of what shipped, and an accessibility report with numbers in it.

---

## 9 · The full screen register — all 223

This is the completeness backstop for the entire implementation plan. Every screen in Doc 16 §6 appears exactly once, with its capability group, the navigation area it lands in, its published priority, its status today, whether it lies on the golden thread, its owning developer, its workstream and the sprint in which it is scheduled.

**How to read the columns.**

| Column | Meaning |
|---|---|
| **Nav** | The navigation area of Doc 16 §4.2. `1` Dashboard · `2` My Work · `3` Lakes · `4` Operations · `5` Observability & Governance · `6` Catalogue · `7` Administration · `8` Copilot · `chrome` the persistent top bar · `/ops` the separate Root console · `tab` a tab on an object page, never top-level |
| **Pri** | Doc 16's published priority. Not re-graded here |
| **Today** | 🟢 exists · 🟡 partial · 🔴 new, as published |
| **GT** | ● means the screen lies on the 21-step golden thread of `00 §4` and is therefore demonstrated on Friday 4 September |
| **Track** | The workstream that owns the screen. **Task numbers inside PLAT, DECO, CONN, GRAPH, ATLAS, AUTO, LIFE and GATE are assigned by those documents**, not here; where the task id is `FE-nn` the number is binding because this document assigns it |
| **Sprint** | `S1` = 10–21 Aug · `S2` = 24 Aug–4 Sep · `S3 · risk` = scheduled into Sprint 3 with no slack, and the first thing to go · **`—` = not funded in this programme** |

**Nobody may quietly change a `—` to a sprint.** A row moving from `—` to `S3 · risk` takes capacity from a row that is currently funded, and the trade is made at the Thursday checkpoint against the burn-down, in front of the register, or it is not made.

### A · Shell & Dashboard — cross-plane · 11 screens

| # | Screen | Nav | Pri | Today | GT | Owner | Track | Sprint |
|---|---|---|---|---|:-:|---|---|---|
| A1 | Context Command Center (Fleet View) | 1 | P0 | 🔴 | | Aman | LIFE | S3 · risk |
| A2 | Lake Cockpit (one Context Lake, end to end) | 3 | P1 | 🔴 | | Aman | ATLAS | — |
| A3 | Stage Matrix Board | 1 | P1 | 🔴 | | Aman | LIFE | — |
| A4 | Context Product Detail | 4 | P1 | 🟡 | ● | Aman | LIFE | S2 |
| A5 | My Work (unified inbox) | 2 | P1 | 🔴 | | Aditya | PLAT | — |
| A6 | Notifications & Announcements Center | 1 | P1 | 🔴 | | Aditya | PLAT | — |
| A7 | Global Search & Command Palette (`⌘K`) | chrome | P1 | 🔴 | ● | Pranjal | **FE-07.3** | S2 |
| A8 | Scope Switcher & Stage Header (persistent chrome) | chrome | P0 | 🔴 | ● | Pranjal | **FE-07.1/.2** | S1 |
| A9 | Job & Run Console | 4 | P0 | 🟡 | | Aman | LIFE | S3 · risk |
| A10 | Platform Status & Incident Board | 1 | P1 | 🔴 | | Aditya | PLAT | — |
| A11 | First-Run & Getting-Started Console | 1 | P0 | 🔴 | | Pranjal | AUTO | — |

### B · Identity, Access & Approvals — *the people* · 20 screens

| # | Screen | Nav | Pri | Today | GT | Owner | Track | Sprint |
|---|---|---|---|---|:-:|---|---|---|
| B1 | Admin Console Home | 7 | P0 | 🔴 | | Aditya | PLAT | S2 |
| B2 | Scope & Hierarchy Explorer | 7 | P0 | 🔴 | | Aditya | PLAT | S2 |
| B3 | Users & Identity Directory | 7 | P0 | 🔴 | | Aditya | PLAT | S2 |
| B4 | **Role Binding Editor** | 7 | P0 | 🔴 | ● | Aditya | PLAT | S1 |
| B5 | Capability Grant Editor (time-boxed `ledger.read`) | 7 | P0 | 🔴 | | Aditya | PLAT | S2 |
| B6 | Service Account Registry & Detail | 7 | P2 | 🔴 | | Ather | PLAT | S3 · risk |
| B7 | Persona & Action Catalogue Viewer | 7 | P1 | 🔴 | | Aditya | PLAT | — |
| B8 | IdP & SSO Configuration | 7 | P0 | 🔴 | | Aditya | PLAT | — |
| B9 | SCIM Provisioning & Group→Binding Mapping | 7 | P0 | 🔴 | | Aditya | PLAT | — |
| B10 | **Approvals Inbox** (role queue with claim) | 2 | P0 | 🟡 | ● | Aditya | PLAT | S2 |
| B11 | **Approval Request Detail** (evidence view) | 2 | P0 | 🔴 | ● | Aditya | PLAT | S2 |
| B12 | Approval Policy Editor | 5 | P1 | 🔴 | | Aditya | PLAT | — |
| B13 | Delegation & Temporary Cover Manager | 7 | P1 | 🔴 | | Aditya | PLAT | — |
| B14 | Access Recertification Campaign | 7 | P2 | 🔴 | | Aditya | PLAT | — |
| B15 | Break-Glass Console & Post-Hoc Review | 7 | P0 | 🔴 | | Aditya | PLAT | — |
| B16 | Admin Self-Grant (audited content access) | 7 | P1 | 🔴 | | Aditya | PLAT | — |
| B17 | Handover Queue (leaver & transfer assets) | 2 | P1 | 🔴 | | Aditya | PLAT | — |
| B18 | My Access / Capabilities | 7 | P0 | 🔴 | ● | Pranjal | **FE-08.5.e** | S1 |
| B19 | **Access Denied / Insufficient Scope** state | every | P0 | 🔴 | ● | Pranjal | **FE-08.2** | S1 |
| B20 | **Sign-in / SSO & Step-up MFA** | public | P0 | 🟡 | ● | Pranjal | **FE-06.1** | S1 |

### C · Tenancy & Super Administration — *the places* · 9 screens

| # | Screen | Nav | Pri | Today | GT | Owner | Track | Sprint |
|---|---|---|---|---|:-:|---|---|---|
| C1 | Organization Settings | 7 | P0 | 🔴 | | Aditya | PLAT | — |
| C2 | Org Onboarding / Provisioning Workflow | 7 | P0 | 🔴 | | Aditya | PLAT | — |
| C3 | **Domain & Workspace Management** | 7 | P0 | 🔴 | ● | Aditya | PLAT | S1 |
| C4 | Workspace Settings | 7 | P1 | 🔴 | | Aditya | PLAT | — |
| C5 | Quotas, Usage & Fair-Scheduling | 7 | P1 | 🔴 | | Aditya | PLAT | — |
| C6 | Data Residency & Placement View | 7 | P2 | 🔴 | | Aditya | PLAT | — |
| C7 | Tenant Offboarding, Export & Deletion Certificate | 7 | P1 | 🔴 | | Aditya | PLAT | — |
| C8 | Isolation & Tenant-Safety Monitor | 7 | P0 | 🔴 | | Aditya | PLAT | — |
| C9 | Cross-Org Share Administration | 7 | P2 | 🔴 | | Aditya | PLAT | — |

### D · Connect — sources, connections & credentials · 11 screens

| # | Screen | Nav | Pri | Today | GT | Owner | Track | Sprint |
|---|---|---|---|---|:-:|---|---|---|
| D1 | Connections Health Board | 6 | P1 | 🟡 | | Basu | CONN | — |
| D2 | **Guided Connection Creation Wizard** | 6 | P1 | 🟡 | ● | Ather | CONN | S2 |
| D3 | Connection Detail & Operations | 6 | P1 | 🟡 | | Ather | CONN | — |
| D4 | Connector Catalogue | 6 | P1 | 🔴 | | Basu | CONN | — |
| D5 | Document Source Configuration | 6 | P1 | 🟡 | | Basu | CONN | — |
| D6 | On-Prem Connector Runtime Fleet | 6 | P1 | 🔴 | | Basu | CONN | — |
| D7 | Schema Drift Review | 6 | P1 | 🔴 | | Basu | CONN | — |
| D8 | **Credentials & Secrets Panel** | 6 | P0 | 🔴 | ● | Aditya | PLAT | S2 |
| D9 | Credential Rotation & Panic-Rotate Console | 6 | P1 | 🔴 | | Aditya | PLAT | — |
| D10 | Cross-Workspace Usage Grant Editor | 6 | P1 | 🔴 | | Aditya | PLAT | — |
| D11 | Connection Test Failure / Diagnostic state | 6 | P1 | 🔴 | | Basu | CONN | — |

### E · Composer & Autopilot · 8 screens

| # | Screen | Nav | Pri | Today | GT | Owner | Track | Sprint |
|---|---|---|---|---|:-:|---|---|---|
| E1 | **Composer / Lake Portfolio** | 3 | P0 | 🟢 | ● | Pranjal | AUTO | S2 |
| E2 | **Autopilot Brief** (conversational intake) | 3 | P1 | 🟡 | ● | Pranjal | AUTO | S2 |
| E3 | **Composition Plan Review & Approval** | 3 | P1 | 🔴 | ● | Pranjal | AUTO | S2 |
| E4 | **Staged Compile Execution Stream** | 3 | P1 | 🟡 | ● | Pranjal | AUTO | S2 |
| E5 | Reconciliation Mediation Checkpoint | 3 | P1 | 🔴 | | Pranjal | AUTO | — |
| E6 | Autopilot Resident Thread | 3 | P2 | 🔴 | | Pranjal | AUTO | — |
| E7 | Autopilot Decision Log & Plan History | 3 | P2 | 🔴 | | Pranjal | AUTO | — |
| E8 | Autopilot Proactive Notices | 3 | P3 | 🔴 | | Pranjal | AUTO | — |

### F · Context Graph · 14 screens

| # | Screen | Nav | Pri | Today | GT | Owner | Track | Sprint |
|---|---|---|---|---|:-:|---|---|---|
| F1 | Graph Explorer (neighbourhood-first) | 3 | P1 | 🟡 | | Aman | ATLAS | — |
| F2 | Overlay Lenses | 3 | P2 | 🔴 | | Aman | ATLAS | — |
| F3 | Conflict Lens | 3 | P2 | 🔴 | | Aman | ATLAS | — |
| F4 | Version Diff Lens (semantic diff on the graph) | 3 | P2 | 🔴 | | Aman | LIFE | — |
| F5 | Time-Travel / As-Of Explorer | 3 | P2 | 🔴 | | Aman | ATLAS | — |
| F6 | Ontology Type Registry | 3 | P1 | 🔴 | | Pranjal | GRAPH | S1 |
| F7 | Edge Vocabulary & Constraint Editor | 3 | P1 | 🔴 | | Pranjal | GRAPH | S1 |
| F8 | Constraint Violation Report | 3 | P1 | 🔴 | | Pranjal | GRAPH | — |
| F9 | Inference Proposals Review | 3 | P2 | 🔴 | | Aman | ATLAS | — |
| F10 | Impact / Blast-Radius Explorer | 3 | P2 | 🔴 | | Aman | LIFE | — |
| F11 | Executable Decision Rule Editor | 3 | P2 | 🔴 | | Pranjal | GRAPH | — |
| F12 | Standards Import / Export (SKOS · CSV · RDF/JSON-LD) | 3 | P2 | 🔴 | | Pranjal | GRAPH | — |
| F13 | Saved Views & Story Mode | 3 | P3 | 🔴 | | Aman | ATLAS | — |
| F14 | Graph API Explorer | 3 | P2 | 🔴 | | Pranjal | GATE | — |

### G · Context Atlas · 23 screens

| # | Screen | Nav | Pri | Today | GT | Owner | Track | Sprint |
|---|---|---|---|---|:-:|---|---|---|
| G1 | **Atlas Workbench** (faceted browse) | 3 | P1 | 🟢 | ● | Aman | ATLAS | S2 |
| G2 | Business Glossary Face | 3 | P1 | 🔴 | | Aman | ATLAS | — |
| G3 | Structured Concept Editor — Glossary Term | 3 | P1 | 🟡 | | Aman | ATLAS | S2 |
| G4 | Structured Concept Editor — Metric (formula builder) | 3 | P2 | 🔴 | | Aman | ATLAS | — |
| G5 | **Structured Concept Editor — Business Rule** | 3 | P1 | 🟡 | ● | Aman | ATLAS | S2 |
| G6 | Structured Concept Editor — Entity / Mapping | 3 | P1 | 🔴 | | Aman | ATLAS | — |
| G7 | Document Concept Side-by-Side Viewer | 3 | P2 | 🟡 | | Aman | ATLAS | — |
| G8 | Provenance Panel | 3 | P1 | 🔴 | | Aman | ATLAS | — |
| G9 | Source Namespace Browser | 3 | P1 | 🔴 | | Pranjal | GRAPH | — |
| G10 | **Steward Review Queue** | 2 | P1 | 🔴 | ● | Aman | ATLAS | S2 |
| G11 | Reconciliation Conflict Card | 2 | P1 | 🔴 | | Aman | ATLAS | — |
| G12 | Drift & Data-Quality Queue | 2 | P2 | 🔴 | | Aman | ATLAS | — |
| G13 | Change Proposals List (context PRs) | 2 | P1 | 🔴 | | Aman | ATLAS | — |
| G14 | Change Proposal Detail | 2 | P1 | 🔴 | | Aman | ATLAS | — |
| G15 | Atlas Approval Map | 3 | P1 | 🔴 | | Aman | ATLAS | — |
| G16 | Bulk Operations Console | 3 | P1 | 🔴 | | Aman | ATLAS | — |
| G17 | CSV / Excel Round-Trip | 3 | P2 | 🔴 | | Aman | ATLAS | — |
| G18 | Ownership & Orphan Queue | 2 | P1 | 🔴 | | Aman | ATLAS | — |
| G19 | Certification Manager | 3 | P2 | 🔴 | | Aman | ATLAS | — |
| G20 | Quality Scorecards | 5 | P2 | 🔴 | | Aman | ATLAS | — |
| G21 | AI Curation Assist Panel | 3 | P2 | 🔴 | | Aman | ATLAS | — |
| G22 | Ask-the-Atlas | 3 | P3 | 🔴 | | Aman | ATLAS | — |
| G23 | External Expert Guest Review | 3 | P3 | 🔴 | | Aman | ATLAS | — |

### H · Context Pulse · 11 screens

| # | Screen | Nav | Pri | Today | GT | Owner | Track | Sprint |
|---|---|---|---|---|:-:|---|---|---|
| H1 | Pulse Freshness Board | 3 · 6 | P1 | 🟡 | | Basu | CONN | S3 · risk |
| H2 | Capture Tier Configuration | 3 | P1 | 🟡 | | Ather | CONN | — |
| H3 | Change Event Stream | 3 | P1 | 🟡 | | Ather | CONN | — |
| H4 | Derivation Jobs Console | 3 | P1 | 🔴 | | Basu | CONN | — |
| H5 | Meaning-Change Review Queue | 2 | P1 | 🟡 | | Aman | ATLAS | — |
| H6 | Document Merge Review | 3 | P1 | 🟢 | | Aman | ATLAS | — |
| H7 | Bulk Document Batch Review | 3 | P2 | 🔴 | | Aman | ATLAS | — |
| H8 | Sync Policy & Schedule Editor | 3 | P1 | 🟡 | | Ather | CONN | — |
| H9 | Pause / Resume & Incident Brake | 3 | P1 | 🔴 | | Basu | CONN | — |
| H10 | Dead-Letter Queue & Replay Console | 3 | P1 | 🔴 | | Basu | CONN | — |
| H11 | Reconciliation Sweep Report | 3 | P2 | 🔴 | | Basu | CONN | — |

### I · Release, Promotion & Rollback · 24 screens

| # | Screen | Nav | Pri | Today | GT | Owner | Track | Sprint |
|---|---|---|---|---|:-:|---|---|---|
| I1 | Release Console (Ops home) | 4 | P1 | 🟡 | | Aman | LIFE | — |
| I2 | **Promotion Request Wizard** | 4 | P1 | 🔴 | ● | Aman | LIFE | S2 |
| I3 | **Promotion Run Detail** | 4 | P1 | 🔴 | ● | Aman | LIFE | S2 |
| I4 | **Gate Report — Conformance** | 4 | P1 | 🔴 | ● | Aman | LIFE | S2 |
| I5 | **Gate Report — Evaluation / Eval Certificate** | 4 | P1 | 🔴 | ● | Aman | LIFE | S2 |
| I6 | **Gate Report — Coverage** | 4 | P1 | 🔴 | ● | Aman | LIFE | S2 |
| I7 | Semantic Diff Viewer (version to version) | 4 | P2 | 🔴 | | Aman | LIFE | — |
| I8 | Blast-Radius Preview | 4 | P2 | 🔴 | | Aman | LIFE | — |
| I9 | Release Dossier Viewer | 4 | P1 | 🔴 | | Aman | LIFE | — |
| I10 | Manifest Inspector | 4 | P1 | 🔴 | | Aman | LIFE | — |
| I11 | Version History & Timeline | 4 | P1 | 🟡 | | Aman | LIFE | — |
| I12 | Changelog Editor | 4 | P1 | 🔴 | | Aman | LIFE | — |
| I13 | Rollback Console | 4 | P1 | 🔴 | | Aman | LIFE | — |
| I14 | Emergency Patch (break-glass) Flow | 4 | P2 | 🔴 | | Aman | LIFE | — |
| I15 | Deprecation & Sunset Manager | 4 | P2 | 🔴 | | Pranjal | GATE | — |
| I16 | Version Source-Binding Editor | 4 | P1 | 🔴 | | Aman | LIFE | — |
| I17 | Golden Suite Manager | 4 | P1 | 🔴 | | Aman | LIFE | — |
| I18 | Eval Run Results | 4 | P1 | 🔴 | | Aman | LIFE | — |
| I19 | UAT Sign-Off | 4 | P2 | 🔴 | | Pranjal | GATE | — |
| I20 | **Publish Product Flow** | 4 | P1 | 🟢 | ● | Pranjal | GATE | S2 |
| I21 | **Share Grant Editor** | 4 | P2 | 🟡 | ● | Pranjal | GATE | S2 |
| I22 | Promotion Rejected / Errored state | 4 | P1 | 🔴 | | Aman | LIFE | S2 |
| I23 | Scheduled Promotions & Freeze Windows | 4 | P3 | 🔴 | | Aman | LIFE | — |
| I24 | Canary Serving Console | 4 | P3 | 🔴 | | Pranjal | GATE | — |

### J · Gateway, Grants & Consumers · 11 screens

| # | Screen | Nav | Pri | Today | GT | Owner | Track | Sprint |
|---|---|---|---|---|:-:|---|---|---|
| J1 | **Consumer Registry** | 4 | P2 | 🔴 | ● | Pranjal | GATE | S2 |
| J2 | Grant Detail & Policy View | 4 | P2 | 🔴 | | Pranjal | GATE | S3 · risk |
| J3 | Masking & Row-Filter Policy Editor | 4 | P2 | 🔴 | | Pranjal | GATE | — |
| J4 | Quota & Rate-Limit Configuration | 4 | P2 | 🔴 | | Pranjal | GATE | — |
| J5 | Consumption Analytics | 4 | P2 | 🔴 | | Pranjal | GATE | — |
| J6 | Gateway API Explorer & Developer Docs | 4 | P2 | 🟡 | | Pranjal | GATE | — |
| J7 | MCP Endpoint & Client Configuration | 4 | P2 | 🟡 | | Pranjal | GATE | — |
| J8 | Consumer Onboarding Journey | 4 | P2 | 🔴 | | Pranjal | GATE | — |
| J9 | Revocation & Kill-Switch | 4 | P2 | 🔴 | | Aditya | PLAT | — |
| J10 | Static-Token Legacy & Sunset | 4 | P2 | 🟡 | | Pranjal | GATE | — |
| J11 | Gateway Webhooks & Eventing | 4 | P3 | 🔴 | | Pranjal | GATE | — |

### K · Context Playground · 4 screens *(a tab, never top-level)*

| # | Screen | Nav | Pri | Today | GT | Owner | Track | Sprint |
|---|---|---|---|---|:-:|---|---|---|
| K1 | Context Playground (per stage, acting as a chosen consumer) | tab | P1 | 🟡 | | Pranjal | GATE | — |
| K2 | Answer Inspector / Reproduce a Wrong Answer | tab | P2 | 🔴 | | Aman | LIFE | — |
| K3 | **Degraded / Live-Data-Unavailable state** | every | P1 | 🔴 | ● | Pranjal | **FE-08.4** | S2 |
| K4 | **Copilot** (reference external consumer) | 8 | P0 | 🟢 | ● | Pranjal | GATE | S2 |

### L · Decision Ledger, Audit & Compliance · 13 screens

| # | Screen | Nav | Pri | Today | GT | Owner | Track | Sprint |
|---|---|---|---|---|:-:|---|---|---|
| L1 | **Decision Ledger** | 5 | P0 | 🟢 | ● | Aman | LIFE | S2 |
| L2 | **Ledger Entry Detail** | 5 | P0 | 🟡 | ● | Aman | LIFE | S2 |
| L3 | Unified Audit Explorer | 5 | P0 | 🟡 | | Aditya | PLAT | — |
| L4 | Audit Integrity / Tamper-Evidence Verification | 5 | P3 | 🔴 | | Aman | LIFE | — |
| L5 | Evidence & Dossier Export | 5 | P1 | 🔴 | | Aman | LIFE | — |
| L6 | SIEM Export Configuration | 5 | P1 | 🔴 | | Aditya | PLAT | — |
| L7 | Retention & Legal Hold | 5 | P3 | 🔴 | | Aditya | PLAT | — |
| L8 | Data Classification & DLP Console | 5 | P1 | 🔴 | | Aman | ATLAS | — |
| L9 | AI Safety Controls | 5 | P2 | 🔴 | | Aman | LIFE | — |
| L10 | Compliance Posture Dashboard | 5 | P2 | 🔴 | | Aditya | PLAT | — |
| L11 | DSR (Data Subject Request) Handling | 5 | P2 | 🔴 | | Aditya | PLAT | — |
| L12 | Security Incident Console | 5 | P1 | 🔴 | | Aditya | PLAT | — |
| L13 | Bitemporal Access-Graph Query | 5 | P3 | 🔴 | | Aditya | PLAT | — |

### M · Catalogue Hub — Models, Sources, MCP & Skills · 15 screens

| # | Screen | Nav | Pri | Today | GT | Owner | Track | Sprint |
|---|---|---|---|---|:-:|---|---|---|
| M1 | Catalogue Hub Home | 6 | P2 | 🟡 | | Pranjal | AUTO | S2 |
| M2 | **Model Registry** | 6 | P2 | 🔴 | ● | Aditya | PLAT | S2 |
| M3 | Model Registration Wizard | 6 | P2 | 🔴 | | Aditya | PLAT | — |
| M4 | Task-Slot Mapping Editor | 6 | P2 | 🔴 | | Pranjal | AUTO | S2 |
| M5 | Candidate Mapping Eval Comparison | 6 | P2 | 🔴 | | Pranjal | AUTO | — |
| M6 | Model Cost & Budget Console | 6 | P2 | 🔴 | | Pranjal | AUTO | — |
| M7 | Model Scorecards & Provenance | 6 | P3 | 🔴 | | Pranjal | AUTO | — |
| M8 | Sensitivity-Aware Routing Policy | 6 | P3 | 🔴 | | Aditya | PLAT | — |
| M9 | AI Plane Status & Failover | 6 | P3 | 🔴 | | Aditya | PLAT | — |
| M10 | FinOps Advisor | 6 | P3 | 🔴 | | Pranjal | AUTO | — |
| M11 | MCP Server Catalogue (inbound) | 6 | P3 | 🔴 | | Aditya | PLAT | — |
| M12 | MCP Manifest Re-Approval | 6 | P3 | 🔴 | | Aditya | PLAT | — |
| M13 | Governed Reference Tools Admin | 6 | P2 | 🔴 | | Pranjal | AUTO | — |
| M14 | Skills Shelf | 6 | P3 | 🔴 | | Pranjal | AUTO | — |
| M15 | Per-Model Governance Dossier | 6 | P3 | 🔴 | | Aditya | PLAT | — |

### N · Assurance — Guardrails, Evaluation & Observability · 9 screens

| # | Screen | Nav | Pri | Today | GT | Owner | Track | Sprint |
|---|---|---|---|---|:-:|---|---|---|
| N1 | Anti-Pattern Shield Console | 5 | P1 | 🔴 | | Aman | LIFE | — |
| N2 | Eval Suite Coverage & Health | 5 | P1 | 🔴 | | Aman | LIFE | — |
| N3 | Trace Explorer / Answer Timeline | 5 | P1 | 🔴 | | Aman | LIFE | — |
| N4 | Alert Catalogue & Runbooks | 5 | P1 | 🔴 | | Aman | LIFE | — |
| N5 | Judge Calibration Console | 5 | P2 | 🔴 | | Aman | LIFE | — |
| N6 | Guardrail Event Explorer | 5 | P2 | 🔴 | | Aman | LIFE | — |
| N7 | Drift & Production Quality Monitor | 5 | P2 | 🔴 | | Aman | LIFE | — |
| N8 | Cost & Token Meter Explorer | 5 | P2 | 🔴 | | Aman | LIFE | — |
| N9 | Learning Channel Activation & Schedule | 5 | P1 | 🔴 | | Aman | LIFE | — |

### O · Platform Operations · 8 screens *(a separate console at `/ops`, Root only)*

| # | Screen | Nav | Pri | Today | GT | Owner | Track | Sprint |
|---|---|---|---|---|:-:|---|---|---|
| O1 | Platform Console Home | /ops | P0 | 🔴 | | Aditya | PLAT | S3 · risk |
| O2 | Organization Provisioning (dual control) | /ops | P0 | 🔴 | | Aditya | PLAT | S3 · risk |
| O3 | Organization Registry & Lifecycle | /ops | P0 | 🔴 | | Aditya | PLAT | — |
| O4 | Platform Version & Release | /ops | P0 | 🔴 | | Aditya | PLAT | — |
| O5 | Schema Migration State | /ops | P0 | 🔴 | | Aditya | PLAT | — |
| O6 | Access Control — Action Catalogue Editor | /ops | P0 | 🔴 | | Aditya | PLAT | — |
| O7 | Catalogue Version Diff | /ops | P1 | 🔴 | | Aditya | PLAT | — |
| O8 | Platform Audit (`platform.*`) | /ops | P0 | 🔴 | | Aditya | PLAT | S3 · risk |

### P · Marketplace & Ecosystem · 11 screens

| # | Screen | Nav | Pri | Today | GT | Owner | Track | Sprint |
|---|---|---|---|---|:-:|---|---|---|
| P1 | Marketplace Home | 6 | P2 | 🔴 | | Pranjal | GATE | — |
| P2 | Context Pack Listing Detail | 6 | P2 | 🔴 | | Pranjal | GATE | — |
| P3 | Context Pack Install Wizard | 6 | P2 | 🔴 | | Pranjal | GATE | — |
| P4 | Pack Update / Divergence Merge | 6 | P3 | 🔴 | | Pranjal | GATE | — |
| P5 | Internal Context Exchange | 6 | P2 | 🔴 | | Pranjal | GATE | S3 · risk |
| P6 | Request Access Flow | 6 | P2 | 🔴 | | Pranjal | GATE | S3 · risk |
| P7 | Publish-as-Pack Authoring | 6 | P3 | 🔴 | | Pranjal | GATE | — |
| P8 | Certification & Publisher Console | 6 | P3 | 🔴 | | Pranjal | GATE | — |
| P9 | Install Governance Settings | 6 | P2 | 🔴 | | Aditya | PLAT | — |
| P10 | Security Advisory & Kill-Switch Notices | 6 | P3 | 🔴 | | Pranjal | GATE | — |
| P11 | Entitlements & Billing | 6 | P3 | 🔴 | | Aditya | PLAT | — |

### Q · Analytics & Executive View · 7 screens

| # | Screen | Nav | Pri | Today | GT | Owner | Track | Sprint |
|---|---|---|---|---|:-:|---|---|---|
| Q1 | Context Analytics Home | 5 | P0 | 🟢 | | Aman | LIFE | — |
| Q2 | Context Readiness Score | 5 | P2 | 🔴 | | Aman | LIFE | — |
| Q3 | Freshness SLO Report | 5 | P1 | 🔴 | | Basu | CONN | — |
| Q4 | Governance & Approval Throughput | 5 | P1 | 🔴 | | Aditya | PLAT | — |
| Q5 | Adoption & Consumption Analytics | 5 | P2 | 🟡 | | Pranjal | GATE | — |
| Q6 | FinOps & Cost Attribution | 5 | P2 | 🔴 | | Aman | LIFE | — |
| Q7 | SLO & Error-Budget Dashboard | 5 | P1 | 🔴 | | Aman | LIFE | — |

### R · New Consumer Surfaces (beyond chat) · 7 screens

| # | Screen | Nav | Pri | Today | GT | Owner | Track | Sprint |
|---|---|---|---|---|:-:|---|---|---|
| R1 | Metrics Catalogue & Serving Console | 4 · 6 | P2 | 🔴 | | Pranjal | GATE | — |
| R2 | Governed Decision Evaluation Console | 4 | P3 | 🔴 | | Pranjal | GATE | — |
| R3 | Embedded Context SDK & Widget Configurator | 6 | P2 | 🔴 | | Pranjal | GATE | — |
| R4 | Compliance Mapping Workbench | 5 | P3 | 🔴 | | Aman | ATLAS | — |
| R5 | Scenario & Impact Simulation | 4 | P3 | 🔴 | | Aman | LIFE | — |
| R6 | Process & Skill Authoring | 3 | P2 | 🔴 | | Pranjal | GRAPH | — |
| R7 | Time-Travel Answer Console | 4 | P3 | 🔴 | | Aman | ATLAS | — |

### S · Public, Cross-Cutting & State Screens · 7 screens

| # | Screen | Nav | Pri | Today | GT | Owner | Track | Sprint |
|---|---|---|---|---|:-:|---|---|---|
| S1 | Marketing Landing | public | P0 | 🟢 | | Pranjal | **FE-06** | S1 |
| S2 | **Empty States** — no workspace / connection / lake / concept | every | P0 | 🟡 | ● | Pranjal | **FE-08.5.a** | S2 |
| S3 | Quota Exceeded / Throttled state | every | P1 | 🔴 | | Pranjal | **FE-08.5.b** | S2 |
| S4 | Job Failure & Error Detail | every | P0 | 🟡 | | Pranjal | **FE-08.5.c** | S2 |
| S5 | **Standing Governance Banners** | chrome | P0 | 🔴 | ● | Pranjal | **FE-07.5** | S2 |
| S6 | Approval Staleness Notice | every | P1 | 🔴 | | Pranjal | **FE-08.5.d** | S2 |
| S7 | Support & Diagnostics Bundle | 7 | P1 | 🔴 | | Aditya | PLAT | — |

### 9.1 Reconciliation — the arithmetic that proves nothing was dropped

| Group | Screens | P0 | P1 | P2 | P3 |
|---|---:|---:|---:|---:|---:|
| A · Shell & Dashboard | 11 | 4 | 7 | 0 | 0 |
| B · Identity, Access & Approvals | 20 | 13 | 5 | 2 | 0 |
| C · Tenancy & Super Administration | 9 | 4 | 3 | 2 | 0 |
| D · Connect | 11 | 1 | 10 | 0 | 0 |
| E · Composer & Autopilot | 8 | 1 | 4 | 2 | 1 |
| F · Context Graph | 14 | 0 | 4 | 9 | 1 |
| G · Context Atlas | 23 | 0 | 14 | 7 | 2 |
| H · Context Pulse | 11 | 0 | 9 | 2 | 0 |
| I · Release, Promotion & Rollback | 24 | 0 | 16 | 6 | 2 |
| J · Gateway, Grants & Consumers | 11 | 0 | 0 | 10 | 1 |
| K · Context Playground | 4 | 1 | 2 | 1 | 0 |
| L · Decision Ledger, Audit & Compliance | 13 | 3 | 4 | 3 | 3 |
| M · Catalogue Hub | 15 | 0 | 0 | 7 | 8 |
| N · Assurance | 9 | 0 | 5 | 4 | 0 |
| O · Platform Operations | 8 | 7 | 1 | 0 | 0 |
| P · Marketplace & Ecosystem | 11 | 0 | 0 | 6 | 5 |
| Q · Analytics & Executive View | 7 | 1 | 3 | 3 | 0 |
| R · New Consumer Surfaces | 7 | 0 | 0 | 3 | 4 |
| S · Public & State Screens | 7 | 4 | 3 | 0 | 0 |
| **Total** | **223** | **39** | **90** | **67** | **27** |

**Those four totals are Doc 16 §6's published figures, reproduced exactly by summing this register row by row.** That is the completeness proof: if a screen had been dropped in transcription, at least one column would be short. `39 + 90 + 67 + 27 = 223`. Doc 16's status split is 🟢 8 · 🟡 32 · 🔴 183, and 183 is the net-new figure the programme is sized against.

### 9.2 What this register says is actually funded

| | Screens | Of the published total |
|---|---:|---:|
| **Golden thread** — demonstrated Friday 4 September | **34** | 15% |
| **P0 funded** (`S1`, `S2` or `S3 · risk`) | **26 of 39** | **67%** |
| **P1 funded** — only where the golden thread runs through it | **23 of 90** | **26%** |
| **P2 funded** — only where the golden thread runs through it | **9 of 67** | **13%** |
| **P3 funded** | **0 of 27** | 0% |
| **Total funded** | **58 of 223** | **26.0%** |
| **Not funded in this programme** | **165 of 223** | 74.0% |

Distributed by sprint: **9 rows in S1 · 39 rows in S2 · 10 rows marked `S3 · risk`.** The S2 concentration is the demo, and it is the single largest scheduling risk in the register.

**Read this beside `00 §7`.** That section's burn-down concludes that what fits is *"the ~35-screen golden thread with ~1 day slack, plus roughly 60–75% of the rest of P0, with P1 at zero"*. This register lands at 34 golden-thread screens and 67% of P0, which agrees. It is **more optimistic than that conclusion on P1 and P2**, and it is only reachable if **every one of the ten `S3 · risk` rows lands in a seven-day sprint that also carries integration and hardening**. Treat 58 as the ceiling, not the plan. The floor is 34.

**And the register makes one thing unarguable: 165 screens of a specified 223 are not being built.** That is not a criticism of the plan; it is the arithmetic of 170 engineer-days. It is written here so that the word used on 15 September — *internal pilot* or *production deployment* — is chosen against a number rather than against a feeling.

### 9.3 The screen the inventory does not contain

**The Product Picker is not in Doc 16's 223.** It cannot be, because Doc 16 specifies Context Helix and the picker is an artefact of *two* products sharing one origin. It is a real screen with real behaviour — entitlement-driven, self-suppressing at one entitlement, with a named zero-entitlement state — and it is the second screen every user sees. It is built in **FE-06.2**, it is demo step 2, and it is registered here as **the 224th screen** so that it is not the one nobody owned.

Three further surfaces in the demo belong to AgentCore and are therefore outside this inventory by construction: AgentCore's own `/app/login` break-glass door, the flow canvas running an unchanged agent, and the Registry Model dropdown now served from `platform_model_groups`. They are DECO's and GATE's, they are named in the demo script, and they have no register row here.

---

## 10 · Cross-track dependencies this workstream creates or consumes

Each row names the blocking artefact, both owners, a land-by date in calendar and working-day form, and the consequence of slippage. They extend the register at `00 §5.2` and should be folded into it at the first Thursday checkpoint.

| # | What must land | From → To | Land by | Consequence if late |
|---|---|---|---|---|
| **F1** | `@pwc/design-tokens` published in **px**, exclusion gate green | Pranjal → every track | **Wed 5 Aug · D5** | Every screen in every track is built on tokens that change under it. A `rem`-based scale silently rescales all of AgentCore by 9.4%. *(This is `00 §5.2` row X10.)* |
| **F2** | The **shell application** exists and performs a real login | Pranjal → Gate A criterion A16 | **Thu 6 Aug · D6** | A16 is either red or, worse, green against a static placeholder that proves nothing about session continuity |
| **F3** | `GET /platform/v1/me/capabilities` answering from the **real** namespace with a `reason` string per denied action | Aditya → Pranjal (FE-07, FE-08) | **Fri 21 Aug · D17** | The chrome, `<ActionButton>` and Access Denied fall back to the Prism mock. Gate B criterion B1 cannot be demonstrated |
| **F4** | The `ltree` scope tree with `visible_scopes()` returning only bound scopes | Aditya → Pranjal (FE-07.1) | **Fri 21 Aug · D17** | `<ScopePath>` cannot implement omit-not-grey and Gate B criterion B2 fails |
| **F5** | The typed error envelope frozen in `contract.lock.json` with `reason_code` and `correlation_id` on **every** error path | Aditya → Pranjal (FE-08) | **Thu 6 Aug · D6** | `<TypedErrorEnvelope>` is written against a shape that changes, and every screen's error path is rewritten in Sprint 2 |
| **F6** | `NavItem[]` registry merged into AgentCore | Pranjal → Aditya (PLAT admin screens), Pranjal (FE-10) | **Fri 21 Aug · D17** | The shared Catalogue and Administration groups have nowhere to attach; `@pwc/platform-screens` cannot mount and 07 §7.2's headline is undeliverable |
| **F7** | FE-04 Storybook baseline green, 39 components, both themes | Pranjal → Pranjal (FE-09), Basu (DECO frontend touches) | **Fri 21 Aug · D17** | The `@pwc/ui` extraction has no oracle and becomes the rewrite it was ruled not to be. **DECO must not touch a frontend file until this is green** |
| **F8** | `platform_entitlements` readable through `GET /platform/v1/me` | Aditya → Pranjal (FE-06.2) | **Fri 21 Aug · D17** | The product picker renders from a build-time flag, which is exactly what requirement 3 forbids, and the Helix-only bundle assertion cannot be made |
| **F9** | DECO's `set_config('app.org_id', …)` per-request org context in AgentCore | Basu → Pranjal (FE-07.1.c) | **Sprint 3** | The acting-binding chip stays labelled `Viewing:` permanently. *This is acceptable and is the ruled fallback; it is listed so the copy is not "fixed" by someone who did not read §3.4.1* |
| **F10** | 07 **D30** — the MiCore / Motherson brand and commercial ruling | Client commercial owner → Pranjal (FE-12.2.f) | **Fri 28 Aug · D22** | The codemod ships with four red SVGs, a `<title>MiCore</title>` and two `motherson.com` links inside a PwC-branded demo |
| **F11** | 07 **D24** — collapse or differentiate `business_user` | Architect → Pranjal (FE-13.2) | **Fri 28 Aug · D22** | Developer→Creator and Business User→Consumer stay blocked. **This is the correct outcome if the decision is not made**; shipping the rename without it ships a label the backend cannot honour |
| **F12** | The PwC Brand rulings — primary orange, status palette, stage colours, dark palette, co-branding lockup, webfont licence | PwC Brand → Pranjal (FE-01, FE-06, FE-07, FE-12) | **Fri 14 Aug · D12** | Six `[P]` tokens, the logo lockup and the font stack all ship unratified. Each is a value change rather than a re-architecture **by design** — but a reversal after FE-12.2's codemod has run is expensive |

---

## Risks specific to this workstream

**R1 · The shell application is funded by nobody, and Gate A depends on it.** `01_Sprint0_Foundation.md` FND-06.1.c names a container called `shell` on port 3100 in the ten-process minimum set, and Gate A criterion A16 requires that one login carries across all three surfaces on 7 August. **No Sprint 0 task builds the application inside that container.** `00_Plan_Overview_and_Sequencing.md` §10's own FND list does include "shell + product picker", so the two Sprint 0 specifications disagree. FE-02 closes the gap at 1.0 engineer-day, taken from nowhere. *Mitigation: raise it on 30 July as the first item, not on 6 August as a discovery. If it cannot be funded, A16 must be re-worded to assert only that nginx routes correctly — a smaller and honest claim — rather than left to turn green against a placeholder.*

**R2 · The 4.0-day `FE` allocation prices the token package and nothing else.** The substrate is 27.25 days. Every day of the 23.25-day overflow that is not funded explicitly will be spent anyway, inside another track's estimate, by whoever hits the missing component first — and it will be built five times, differently. *Mitigation: buy Tier 0 (8.5 days) at minimum and take it from the named cut list at `00 §7.5`, in the open, rather than from the tracks by attrition.*

**R3 · There is no dedicated frontend owner and 183 net-new screens are assigned to five backend engineers.** `05 §8.1` names a frontend and design-system lead as a role the plan does not staff. The only frontend statement in the client's plan of record is a spreadsheet cell comment: *"Frontend and backend are combined into one full-stack scope … per current AI-assisted (vibe-coding) development approach."* This document ratifies that assumption on one condition — that the substrate front-loads under one owner — and records that **if the assumption is wrong, the burn-down of `00 §7` is optimistic by the whole UI figure.**

**R4 · The purge trap fails only in production.** A shared component outside `./src/` has its Tailwind classes purged and renders unstyled in production builds only. It works perfectly in `vite dev`, which is where every reviewer will look. 07 §7.1 calls it *"the likeliest silent failure"* and because shared screens compile into the host bundle, it is an outage class rather than an inconvenience. *Mitigation: FE-03.2.c, and the discipline that `css-purge-guard` runs `vite build` and never `vite dev`.*

**R5 · The `@pwc/ui` extraction has five preconditions and every one of them will be under schedule pressure.** Tokens consumed for a release, 39 stories, green pixel baselines in both themes, the purge gate, and the nav registry. Starting the extraction with any of them missing converts a mechanical refactor into an unbounded one against a production frontend with no test suite. *Mitigation: §5.2's exit criteria are a gate, not a checklist. If they are not all true on 24 August, cut FE-09 from the cut ladder at position 7 and let Helix copy — knowingly, in writing, with the drift cost stated.*

**R6 · Brand is a single point of failure across four tasks and it is not an engineering dependency.** The primary orange, the status palette, the stage colours, the dark palette, the co-branding lockup and the webfont licence are six separate rulings from PwC Brand, and one of them — the webfont licence — is a legal question that can arrive late and force a type-scale rebuild. *Mitigation: every brand value resolves through a single indirection so a late ruling is a value change, and the Arial tier ships from day one because **Arial is brand-sanctioned**, being what PwC's own Office theme specifies as both `majorFont` and `minorFont`.*

**R7 · The warm palette is an accessibility problem that a token file cannot solve.** Five of PwC's six accents are warm; there is no green and no blue. Doc 16 nevertheless prescribes amber, red and deep blue as product law. `#D04A02` passes AA on white by four thousandths and **fails outright on the dark background the product ships by default**. *Mitigation: the never-colour-alone rule of §3.7, `#B03E02` for links and small text, `#F4712E` as the dark primary, and the FE-14.3 colour-vision pass. None of these is optional in this palette.*

**R8 · Dark mode is unresolved and now spans two products.** AgentCore ships `class="dark"` by default with 424 `dark:` usages across 53 files that users rely on today. No PwC dark palette exists in any source examined, and there is no knockout logo asset — `pwc-com-logo.png` and `pwc-com-logo-dark.png` are byte-identical. Under one origin the theme preference is shared, so a Helix that ships light-only beside an AgentCore that defaults to dark produces a visible flash and a broken switch at the product boundary. *Mitigation: ship the derived dark layer labelled `[P] UNRATIFIED`, keep AgentCore's `.dark` structure intact so a rejection is a value change, and build every Helix screen in both themes from the first pixel.*

**R9 · Two live defects sit on the auth and authorisation paths and neither has an owner outside this document.** `LoginPage` raises a `ReferenceError` after a *successful* password login; `/cost-limits` has no route guard at all while its menu link is role-gated. Both are in production today. *Mitigation: FE-05.1 and FE-05.2, each shipped alone, first, before any theme change. **Never refactor the auth path and the theme in one pull request.***

**R10 · A translation change is a layout change, and 58 locales regenerate from one JSON file.** "Platform Operator" is materially longer than "root" and lands in the avatar menu, in every audit row and in table columns sized for four characters. German and Finnish compound forms break first. *Mitigation: size for the longest term in the vocabulary, and re-run the FE-04 suite at the widest locale after the value edit, not only at `en-US`.*

**R11 · The register's `S3 · risk` rows are all scheduled into the same seven days, and thirty-nine rows land in Sprint 2.** Ten rows land in Sprint 3, which also carries integration, hardening and the FE-12 restyle; the thirty-nine in Sprint 2 are the demo, delivered by five people in ten working days. `00 §11` R10 already warns that the plan has no capacity for a single public holiday. *Mitigation: the register's floor is the 34-screen golden thread and its ceiling is 57. Report against the floor.*

**R12 · Nothing in this plan validates the design with a user.** There is no usability testing, no design review with a persona, and no Figma library — none exists on this machine and none is funded. The 223-screen inventory is a specification written by architects. *Mitigation: none available inside 34 days. Recorded so it is a known omission rather than a discovered one, and so that "the screens are wrong" in October is understood as a consequence of this, not of the build.*

---

## Open questions

Each states what is known, why it matters and who must answer.

1. **Which Sprint 0 numbering is authoritative — `00 §10`'s FND-01…FND-15 or `01_Sprint0_Foundation.md`'s FND-01…FND-10 plus FND-03A?** They disagree on both the count and the content: the design tokens are FND-09 in one and FND-05.1 in the other, and the shell is funded in one and absent from the other. This document references the dedicated Sprint 0 document because it is the fuller specification, and flags the divergence rather than inventing a third numbering. **Owner: the architect. Answer required before the first stand-up on 30 July**, because four cross-references in this document and an unknown number in the sibling workstream documents point at one of the two.
2. **What is this document's filename of record?** `00 §8`'s register names `09_FE_Design_System_and_Shell.md`; this document was commissioned as `10_WS_Frontend_and_Design_System.md`. Both cannot be right and cross-references will break. **Owner: the architect. Trivial, and cheaper to fix on 30 July than in September.**
3. **Can we obtain the PwC wordmark as SVG, and a knockout/white variant?** Only a 512×256 PNG exists on disk, and `pwc-com-logo-dark.png` is byte-identical to the light one. Vector is required for any hero use; a knockout lockup is required for the dark theme the product ships by default. **Unknown — must be obtained from PwC Brand.**
4. **Is there a PwC digital design system already inside the firm** — a Figma library, a web component set, a published token file? None is on this machine. If one exists, `FE-01` is a fallback rather than a proposal and should be re-scoped. **Unknown — PwC Brand.**
5. **Which orange is the primary?** `#D04A02` (theme file, 4.50:1, the only AA-compliant option) versus `#FD5108` (the logo swoosh) versus `#F05422` (the Global publications). The recommendation is `#D04A02` primary, `#FD5108` locked to the logo, `#F05422` as data-viz series 1, `#B03E02` for links. **Owner: PwC Brand. It propagates to every button, link, focus ring and chart in both products, and a reversal after FE-12.2 has run is expensive.**
6. **Does the Helvetica Neue LT Pro / ITC Charter webfont licence exist for a customer-facing multi-tenant SaaS?** If not, confirm Arial — which PwC's own Office theme specifies — is acceptable. **Owner: PwC procurement / Brand. It gates the entire type layer and it is a legal answer, not a technical one.**
7. **Do we ratify or replace the placeholder status palette?** Success `#1F7A6C` and info `#5B6472` sit outside the brand accents by design, because PwC's accents contain no green and no blue. Danger stays `#E0301E`. **Owner: PwC Brand, as an *addition* rather than a contradiction — which is a much easier conversation.**
8. **What are the stage colours, given that Doc 16 requires a deep blue and PwC has none?** `--stage-prod: #1F3A5F` is the one place the token file knowingly invents a colour with no PwC provenance. Either PwC Brand sanctions a functional navy or Doc 16's stage semantics change. **Owner: PwC Brand + Helix product owner.**
9. **Is the derived dark palette approved, and does Helix ship dark mode at all?** One origin means one `localStorage` and one `class="dark"` on one document, so the answer must hold for both products. A Helix that ships light-only beside an AgentCore that defaults to dark produces a visible flash at the product boundary. **Owner: PwC Brand + architect. This question did not exist before the shell ruling.**
10. **What is the co-branding lockup on the common login** — PwC alone, or PwC plus product name? It is the first screen every user sees and it is precisely the part of the brand manual we do not have. **Owner: PwC Brand.**
11. **Who owns the MiCore name and the Motherson marks, and is their removal permitted?** This is 07 D30. It gates `src/assets/`, `<title>MiCore</title>`, two `motherson.com` links and the support address. **Owner: the client's commercial owner. It is not an engineering decision and no amount of engineering removes it.**
12. **Which login does a user see by default, and how is the break-glass door presented?** `/app/login` is retained permanently per 07 §9, so there are two doors to one product. It must be discoverable enough for an operator in an incident and obscure enough not to become habit. **This is a design decision with a security consequence and it currently has no owner.**
13. **Are internationalisation and right-to-left in scope for Helix?** AgentCore ships 59 locale folders — verified — and 37 `en-US` keys mention AgentCore or MiCore. The Helix documents are silent and the plan of record has no line item. Under one shell, a translated AgentCore renders beside an untranslated Helix on one screen. **Unknown — product owner.**
14. **What is AgentCore's iconography set of record?** It ships `lucide-react` 0.503, `@tabler/icons-react` and `react-icons` simultaneously. PwC print iconography is monoline outline, orange, geometric, unfilled, roughly 48–56pt square. Matching that with three icon libraries in play is not possible without a ruling, and `@pwc/ui` must depend on exactly one. **Unresolved — design lead.**
15. **How literally do we apply zero radius and zero shadow?** PwC print has neither, across 45 pages. Applying them literally strips the depth cues that separate AgentCore's 17 Radix overlay components from the page. The proposal is 2px radius, border-based elevation, and real shadow reserved for overlays only, documented in the token file as an explicit exception so it does not read as a brand violation. **Needs sign-off from whoever owns visual QA.**
16. **Who authors the missing design documentation?** There is no `16b_Design_System.md` in the helixdocx pack and no plan line item for one. Without it the token package *is* the specification, which is workable but leaves grid, motion, iconography and component behaviour undocumented. **Unassigned.**
17. **Does `sidebar.tsx` or `command.tsx` couple to AgentCore's stores?** Both are load-bearing for FE-05 and FE-07 respectively and both are candidates for the `NOT_EXTRACTED` list. **Unknown — must be verified by reading the two files at the start of FE-09.2, and the answer changes FE-09's effort materially.**
18. **What exactly does `login()` in `contexts/authContext` already do?** FE-05.1.b turns on it: if `login()` already sets the auth context and the authenticated flag, the two undefined calls in `LoginPage` are dead code to delete; if it does not, they are a genuine missing state update and the setters must be destructured. **Unknown — must be verified, not guessed, and it is on the auth path of a live product.**
19. **Is `--button-primary-disabled: #f0a3a6` — a pink derived from the old red — used anywhere a tangerine-derived value would look wrong?** It survives into the dark block unchanged. **Unknown — must be verified across the FE-04 disabled-state stories before FE-12.1 lands.**
20. **What is the accessibility floor the product commits to contractually** — WCAG 2.1 AA, or AA plus the non-colour-signal rule this document recommends? The `#D04A02` margin on white is 0.004 above the AA threshold, which makes the answer load-bearing rather than academic. **Unknown — no source states a target. Product owner + client.**
21. **Does the client accept 57 of 223 screens, or 34?** §9.2 publishes both. The word chosen on 15 September — *internal pilot* or *production deployment* — should follow from this number and not the other way round. **Owner: delivery lead, against `00 §7`'s options A, B and C.**
