# 04 · The PwC Design System and the Two-Product Theming Strategy

> **Status note — what document 07 changes here, and what it leaves alone.** This document was written while the client's constraint that AgentCore could not be modified was still in force. That constraint has been lifted: *"I never said we cannot modify or change anything in AgentCore. If needed we will change its schema, add / delete / modify tables, change the UI for common reusability."* Everything in §1 through §5 and §7 through §9 — the source correction, the PwC Office theme palette, the three-orange problem, the measured print system, the token package, the functional-colour exclusion list, the semantic-status problem and the dark-mode position — is unaffected and stands as written. What changes is **scope**, in five places, all of them governed by **07 · The Target Architecture, §7 (The unified experience)**: the AgentCore restyle becomes a genuine convergence rather than a careful avoidance (§6); the shared-component fork in §10 is **ruled, not left open** — `@pwc/ui` is extracted, and the rendering strategy for shared screens is decided; the design system acquires five surfaces it did not previously cover — the shell, the shared administration screens, dense admin grids, rendered `ltree` scope paths and a degraded-mode visual language (§11.3); a terminology rename lands in user-visible strings (§12); and `--chrome-height` is corrected from Doc 16's 56px to the measured 48px. Where 07 and this document disagree on any of those, **07 wins**. Nothing in the functional-colour exclusion list is relaxed — it is tightened, into a CI gate.

**Neither PDF supplied to this engagement is a PwC brand manual. `playbook-pwc.pdf` is a twenty-page PwC India thought-leadership report on agentic AI for CMOs; `pwc-template-design.pdf` is the twenty-five-page PwC 29th Global CEO Survey. Both are official PwC publications and both are useful — I have measured their grid, leading, type scale, hairline inventory and component geometry — but neither states a colour name, a clear-space rule, a minimum size, a permitted lockup, a co-branding rule, a forbidden usage, a breakpoint or a single UI component specification. The one authoritative, *named* PwC palette on this machine is the PwC Office theme inside `CH_Architecture (1).pptx` at `ppt/theme/theme2.xml`, which I have re-extracted and verified byte-for-byte. Everything else in this document is measured, derived or explicitly flagged as a placeholder awaiting a ruling from PwC Brand. The strategy that follows is nonetheless buildable today: a single `@pwc/design-tokens` package emitting every colour in both hex and space-separated HSL, consumed by AgentCore through its existing shadcn variable layer and by Helix through a Tailwind preset; a five-step AgentCore migration whose first step changes nothing visually and whose riskiest step ships last behind its own flag; a hard exclusion list of functional colour (the fourteen `--datatype-*` pairs, eighty `--jse-*` JSON-editor tokens and the flow-canvas tokens) that must never be brand-themed; and a common login and product picker built as the first surface on the token package rather than the last. Three genuine blockers remain and none is technical: the three-orange ruling, the Helvetica Neue / ITC Charter webfont licence, and the absence of any sanctioned semantic-status or dark palette in a brand whose accents are almost entirely orange, red, yellow and rose.**

---

## 1 · The correction, stated plainly

The engagement was supplied with two files understood to be brand collateral. They are not.

| File | What it actually is | Evidence |
|---|---|---|
| `C:\Users\durej\Downloads\playbook-pwc.pdf` | 20-page PwC India thought-leadership report, *"From creative heads to growth architects: the agentic AI playbook for modern CMOs"*, March 2026, reference `M&C 51661`, data classification DC0 (Public) | pages 1 and 20 |
| `C:\Users\durej\Downloads\pwc-template-design.pdf` | 25-page *"PwC's 29th Global CEO Survey"* — 4,454 CEOs across 95 countries, fielded 30 Sep – 10 Nov 2025 | pages 1 and 23 |

Both are genuine PwC output produced under the real brand system, so measuring them is legitimate archaeology. But archaeology is what it is. Full text extraction across all 45 pages returns **no named colour palette, no hex swatch chart, no logo clear-space rule, no minimum-size rule, no forbidden-usage list, no breakpoint set and no button, form or navigation specification.**

**The real PwC Brand manual is not on this machine and must be obtained before any of this is signed off.** Until it arrives, the following are unknown and are being inferred from print collateral: **clear space** around the lockup; **minimum reproduction size** on screen and in print; **permitted lockups** (wordmark alone, wordmark plus swoosh, stacked, horizontal, knockout); **co-branding rules** — whether "PwC" may sit beside a product name such as "Context Helix", and in what relationship; **forbidden usages** (recolouring, rotation, placement on photography or on the accent oranges); **official colour names** — the Office theme gives hex values against Office role names (`accent1`…`accent6`), so calling `#D04A02` "Tangerine" is a convenience of this document and not a PwC-sanctioned name; **any sanctioned dark palette**, of which none exists in any source examined; and **any web or UI component guidance whatsoever** — buttons, inputs, focus states, tables, modals, motion, iconography grids, accessibility floors.

Two consequences follow immediately. First, the token package below must be built so that a late brand ruling is a *value change*, not a re-architecture — which is why every brand value resolves through a single indirection. Second, **the logo is blocked, not merely undecided.** Shipping a PwC-branded product with an incorrect lockup is a brand-compliance issue with real internal consequences. The interim rule is to reproduce exactly what the official publications do and nothing more, and to leave generous whitespace rather than invent a clear-space formula.

---

## 2 · What the sources do establish, with provenance

### 2.1 The palette — the only authoritative named source

I extracted `ppt/theme/theme2.xml` from `C:\Users\durej\Downloads\helixdocx\helixdocx\CH_Architecture (1).pptx` and read the `<a:clrScheme name="Office">` block directly. Verbatim:

| Role | Hex | HSL (space-separated) | Contrast on white | Contrast on `#18181B` |
|---|---|---|---|---|
| `dk1` | `#000000` | `0 0% 0%` | 21.00:1 | — |
| `lt1` | `#FFFFFF` | `0 0% 100%` | — | 18.30:1 |
| `dk2` | `#2D2D2D` | `0 0% 18%` | 13.08:1 | — |
| `lt2` | `#F5F2EF` | `30 23% 95%` | 1.11:1 | — |
| `accent1` | `#D04A02` | `21 98% 41%` | **4.50:1** | 3.93:1 |
| `accent2` | `#E0301E` | `6 76% 50%` | 4.55:1 | 3.90:1 |
| `accent3` | `#EB8C00` | `36 100% 46%` | 2.54:1 | — |
| `accent4` | `#FFB600` | `43 100% 50%` | 1.76:1 | — |
| `accent5` | `#DB536A` | `350 65% 59%` | 3.85:1 | — |
| `accent6` | `#7D7D7D` | `0 0% 49%` | 4.74:1 | — |
| `hlink` | `#0000FF` | — | — | — |
| `folHlink` | `#800080` | — | — | — |

The same theme's `<a:fontScheme name="Office">` sets **both** `majorFont` and `minorFont` Latin typefaces to **`Arial`**. That is load-bearing and I will return to it in §5: PwC's own Office template ships Arial as the licence-free substitute, which makes Arial a *brand-sanctioned* fallback rather than a compromise we invented.

**A correction to the discovery dossier.** Dossier 14 records `#D04A02` on white as "4.6:1". My own computation, using the WCAG 2.x relative-luminance formula, gives **4.5041:1**. It passes AA for normal text by four thousandths. That margin is real but it is not comfortable — it should not be relied upon for 12px body text, and small text or links should use the derived `#B03E02` (5.94:1 on white) instead. White text *on* a `#D04A02` fill is the same 4.50:1 and is acceptable for buttons.

**Cross-check on the same deck's slide bodies:** `#D04A02` is used 83 times and `#FD5108` 8 times across `ppt/slide*.xml`, alongside neutrals `#1A1A1A`, `#C4BEB7`, `#DCDCDC`, `#F5F2EF`, `#8A8A8A` and warm tints `#FCE9DF`, `#F7C3A8`, `#F9D9C6`, `#E8B79C`. The slide *font* is Segoe UI, not a PwC face — so the deck is theme-authoritative for colour and not for type.

**Counter-evidence worth stating:** the other PwC-named decks in `C:\Users\durej\Downloads` (`PwC_Four_Fronts_Sovereign_AI.pptx`, the `PwC_Token_Economy_to_Sovereign_AI*` files, `AI_Execution_Playbook.pptx`) all carry the *default* Microsoft Office theme with `accent1 #4472C4` blue. They are not brand-authoritative and must not be cited as such.

### 2.2 The measured print system

From the two publications' drawing rects and line baselines:

- **Page geometry.** A4, 595.276 × 841.890 pt, margins 35.43 pt (12.5 mm) on all four sides, content width 524.4 pt.
- **A 12-column grid at a 12 pt gutter, proven exactly.** Three-up cards measure 166.8 pt wide at x = 35, 214, 393 with a 12.2 pt gap. `(524.4 − 11×12) / 12 = 32.7 pt` per column; `4 × 32.7 + 3 × 12 = 166.8`. That is an exact fit, not a coincidence, and it is the single most load-bearing layout fact available. Five-up cards at 94.6 pt on a 107 pt pitch confirm the same gutter at a different column count.
- **Body leading is exactly 1.5.** CEO Survey: 11 pt ITC Charter Regular on a 16.5 pt baseline pitch. Playbook: 9.5 pt Helvetica Neue on 14.25 pt. Paragraph gap = 33 pt = exactly two line-heights.
- **Display leading is exactly 1.0.** Cover 60 pt on a 60 pt pitch (y 214 → 274 → 334); section titles 36 pt on a 36 pt pitch.
- **Zero border radius.** Every card, table cell, quote panel, chart bar, callout and photo across 45 pages is a hard rectangle. `get_drawings()` returns only rect and line paths — no arc or round-join corner paths anywhere.
- **Zero drop shadows.** No transparency-group soft masks, no blur objects. Separation is achieved entirely by flat tint fills and hairlines.
- **Hairline inventory.** 0.5 pt `#EEEFF0` chart gridlines; 1.0 pt white separators over tinted table fills; 0.55 pt `#030404` hyperlink underline; 0.5 pt `#000000` footnote rule at full content width; 3.1 pt `#A1A7B3` chart axis arrows.
- **The signature heading treatment** is a 1 pt solid `#FD5108` rule directly beneath a 12 pt Helvetica Neue heading, 148.3 pt or 196.6 pt long — never full width.
- **Body text colour is near-black, never grey**: `#030404` in the CEO Survey (33,783 characters), `#000000` in the playbook (27,291).

### 2.3 Logo lockup geometry and the pixel-exact logo orange

Measured on the playbook cover (page 1 path rects): black wordmark 87.58 × 32.78 pt at x 35.43 → 123.01, y 55.14 → 87.92; `#FD5108` swoosh 55.96 × 13.51 pt at x 87.19 → 143.15, y 35.43 → 48.94. Full lockup 107.72 × 52.49 pt, **aspect 2.05:1**, anchored flush to the 35.43 pt top-left page margin.

On interior pages PwC **does not use the logo at all** — it sets the word "PwC" in Helvetica Neue Bold 8 pt in the running header at x ≈ 497–515, right-aligned before the folio.

I re-measured `C:\Users\durej\Downloads\SemanticPlatform\frontend\src\pwc-assets\pwc-com-wordmark.png` directly: 512 × 256 RGBA (2:1), with **6,774 pixels of exactly `(253, 81, 8)` = `#FD5108`** and 26,087 fully-opaque black pixels. The swoosh orange is `#FD5108` and there is no ambiguity about it.

**Two asset defects to record.** `pwc-com-logo.png` and `pwc-com-logo-dark.png` are byte-identical — the "-dark" variant is a misnomer and **there is no knockout or dark-background logo asset anywhere on this machine**, which is a blocker for AgentCore's dark theme. And the folder `src/pwc-assets/` (28 files, 45.6 MB) also contains Helix *product* marks — `newlogo.png` samples as deep blue `#063271` — so the folder name is actively misleading. Split it into `pwc-brand/` and `helix-brand/` with a README stating that only the former is brand-controlled.

---

## 3 · The three-orange problem

Three different oranges are in live, official PwC use, and they are not interchangeable.

| Hex | Where it is used officially | Contrast on white | Recommended role |
|---|---|---|---|
| **`#D04A02`** | PwC Office theme `accent1`; 83 uses in `CH_Architecture (1).pptx` slide bodies | **4.50:1** — the only one that passes WCAG AA for normal text | **Semantic primary** — buttons, links, focus rings, active states |
| **`#FD5108`** | The logo swoosh itself (pixel-exact); the cover step-graphic and every section rule in the PwC India playbook | 3.30:1 — fails AA for normal text | **Locked to the logo swoosh.** Never a UI fill, never a text colour |
| **`#F05422`** | PwC Global CEO Survey: logo swoosh, cover graphic, the 106 pt section numerals, and all primary chart bars (66 vector fills) | 3.50:1 — fails AA for normal text | **Data-visualisation series 1** |

Both publication oranges fail AA for normal text on white. Only the theme-file orange passes, and only barely. That asymmetry is the argument: **`#D04A02` is the primary because it is simultaneously the named theme value and the only accessible one.**

The recommendation is therefore:

> `--pwc-tangerine: #D04A02` is the semantic primary. `--pwc-logo-orange: #FD5108` exists solely so the logo SVG can reference it and is forbidden as a UI fill. `--chart-seq-1: #F05422` opens the data-visualisation ramp. Links and small text use the derived `#B03E02` (5.94:1).

**PwC Brand must rule on this.** It propagates to every button, link, focus ring, chart and chip across two products, and a reversal after the codemod in §6 step 3 has run is expensive. Encode the decision as one token so a reversal is a one-line change, and get the ruling in writing before the token file is frozen. The risk of *not* asking is that the two products end up on different oranges — which is exactly the outcome the whole exercise exists to prevent.

---

## 4 · The `@pwc/design-tokens` package

One package, three build outputs: `tokens.css` (CSS custom properties — the source of truth), `tailwind.preset.js` (a Tailwind **preset**, not a config, so both apps do `presets: [pwcPreset]`), and `tokens.json` for Figma/Style Dictionary.

**Why every colour is emitted in both hex and a space-separated HSL triplet.** AgentCore's `tailwind.config.mjs` maps roughly 150 colour names onto CSS variables using the shadcn convention `hsl(var(--x))` — the variable must therefore hold a bare `H S% L%` triplet with no `hsl()` wrapper, and there are over 3,700 utility call sites across 326 files depending on that form. Helix, being greenfield, will use hex in its Tailwind preset because hex is what designers and the brand manual will speak. Emitting both from one source is the only way to avoid two drifting palettes. The `-hsl` suffixed variables are the ones AgentCore consumes; the plain ones are the ones Helix consumes; they are generated from the same input and a CI check asserts they agree.

Values are labelled: **[M] measured** from a named source, **[D] derived** by me from measured values, **[P] placeholder** awaiting a brand ruling.

```css
/* @pwc/design-tokens — tokens.css
   [M] measured from a cited source · [D] derived · [P] placeholder, awaiting PwC Brand */

:root {
  /* ---- 1 · BRAND CORE — [M] CH_Architecture (1).pptx > ppt/theme/theme2.xml ---- */
  --pwc-tangerine:    #D04A02;  --pwc-tangerine-hsl:   21 98% 41%;   /* accent1 — PRIMARY */
  --pwc-red:          #E0301E;  --pwc-red-hsl:          6 76% 50%;   /* accent2 */
  --pwc-orange:       #EB8C00;  --pwc-orange-hsl:      36 100% 46%;  /* accent3 */
  --pwc-yellow:       #FFB600;  --pwc-yellow-hsl:      43 100% 50%;  /* accent4 */
  --pwc-rose:         #DB536A;  --pwc-rose-hsl:       350 65% 59%;   /* accent5 */
  --pwc-grey:         #7D7D7D;  --pwc-grey-hsl:         0 0% 49%;    /* accent6 */
  --pwc-black:        #000000;  --pwc-black-hsl:        0 0% 0%;     /* dk1 */
  --pwc-charcoal:     #2D2D2D;  --pwc-charcoal-hsl:     0 0% 18%;    /* dk2 */
  --pwc-white:        #FFFFFF;  --pwc-white-hsl:        0 0% 100%;   /* lt1 */
  --pwc-sand:         #F5F2EF;  --pwc-sand-hsl:        30 23% 95%;   /* lt2 */

  /* [M] pixel-exact from pwc-com-wordmark.png — LOGO SWOOSH ONLY, never a UI fill */
  --pwc-logo-orange:  #FD5108;  --pwc-logo-orange-hsl: 18 98% 51%;

  /* ---- 2 · ORANGE RAMP — [M] PwC Global CEO Survey chart fills ---- */
  --pwc-o-700: #F05422;  --pwc-o-700-hsl: 15 87% 54%;
  --pwc-o-500: #F47B3C;  --pwc-o-500-hsl: 21 89% 60%;
  --pwc-o-300: #F9A973;  --pwc-o-300-hsl: 24 92% 71%;
  --pwc-o-100: #FDCDA9;  --pwc-o-100-hsl: 26 95% 83%;
  /* [M] warm-tint surfaces, PwC India playbook */
  --pwc-o-050: #FFE8D4;  --pwc-o-050-hsl: 28 100% 92%;
  --pwc-o-150: #FFCDA8;  --pwc-o-150-hsl: 26 100% 83%;
  --pwc-o-200: #FFAA72;  --pwc-o-200-hsl: 24 100% 72%;
  --pwc-amber-500: #FF9B00; --pwc-amber-500-hsl: 36 100% 50%;
  --pwc-deep-red:  #CF000B; --pwc-deep-red-hsl: 357 100% 41%;
  /* [D] darkened primary for links, small text and hover — 5.94:1 on white */
  --pwc-tangerine-700: #B03E02; --pwc-tangerine-700-hsl: 21 98% 35%;

  /* ---- 3 · NEUTRAL RAMP — [M] both publications ---- */
  --pwc-n-000: #FFFFFF;  --pwc-n-000-hsl:   0 0% 100%;
  --pwc-n-050: #EFF1F3;  --pwc-n-050-hsl: 210 14% 95%;
  --pwc-n-100: #EEEFF0;  --pwc-n-100-hsl: 210 6% 94%;
  --pwc-n-150: #DFE3E6;  --pwc-n-150-hsl: 206 12% 89%;
  --pwc-n-200: #CCD1D6;  --pwc-n-200-hsl: 210 11% 82%;
  --pwc-n-300: #BCBEC0;  --pwc-n-300-hsl: 210 3% 75%;
  --pwc-n-400: #B5BCC4;  --pwc-n-400-hsl: 212 11% 74%;
  --pwc-n-600: #A1A8B3;  --pwc-n-600-hsl: 217 11% 67%;
  --pwc-n-800: #464747;  --pwc-n-800-hsl: 180 1% 28%;   /* 9.32:1 on white */
  --pwc-n-900: #2D2D2D;  --pwc-n-900-hsl:   0 0% 18%;
  --pwc-ink:   #030404;  --pwc-ink-hsl:   180 14% 1%;   /* 20.53:1 on white */

  /* ---- 4 · SEMANTIC ROLES — [D] the mapping is mine; these roles exist in NO PwC source -- */
  --color-bg:             var(--pwc-n-000);
  --color-bg-subtle:      var(--pwc-sand);
  --color-surface:        var(--pwc-n-000);
  --color-surface-accent: var(--pwc-o-050);       /* the peach card — PwC's only "raised" surface */
  --color-fg:             var(--pwc-ink);
  --color-fg-muted:       var(--pwc-n-800);
  --color-border:         var(--pwc-n-100);
  --color-border-strong:  var(--pwc-n-200);
  --color-primary:        var(--pwc-tangerine);
  --color-primary-hover:  var(--pwc-tangerine-700);
  --color-primary-fg:     var(--pwc-n-000);
  --color-link:           var(--pwc-tangerine-700);   /* [D] AA-safe at body size */
  --color-focus-ring:     var(--pwc-tangerine);

  /* ---- 5 · STATUS — [P] PLACEHOLDER. No PwC source defines these. See §8. ---- */
  --color-danger:  var(--pwc-red);       --color-danger-hsl:  6 76% 50%;    /* [M] in palette */
  --color-warning: var(--pwc-amber-500); --color-warning-hsl: 36 100% 50%;  /* [P] see §8 */
  --color-success: #1F7A6C;              --color-success-hsl: 171 59% 30%;  /* [P] 5.17:1 */
  --color-info:    #5B6472;              --color-info-hsl:    217 11% 40%;  /* [P] 5.98:1 */
  /* Stage semantics required by Doc 16 line 43 — Test amber, Prod deep blue. [P] */
  --stage-dev:  var(--pwc-n-600);
  --stage-test: var(--pwc-amber-500);
  --stage-prod: #1F3A5F;                 --stage-prod-hsl: 213 49% 24%;     /* [P] no PwC blue exists */

  /* ---- 6 · TYPE ---- */
  --font-display: "ITC Charter Com", Charter, "Bitstream Charter", Georgia, Cambria, serif;
  --font-sans:    "Helvetica Neue LT Pro", "Helvetica Neue", Arial, Helvetica, system-ui, sans-serif;
  --font-mono:    "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
  /* [D] pt measured in PwC print, converted at 1pt ≈ 1.333px, rounded to a 4px rhythm */
  --fs-numeral: 133px; --lh-numeral: 1.0;   /* the 100pt section numeral */
  --fs-display:  80px; --lh-display: 1.0;
  --fs-h1:       48px; --lh-h1:      1.0;
  --fs-h2:       37px; --lh-h2:      1.0;
  --fs-h3:       21px; --lh-h3:      1.19;
  --fs-h4:       19px; --lh-h4:      1.02;
  --fs-lead:     17px; --lh-lead:    1.5;
  --fs-body:     15px; --lh-body:    1.5;   /* [M] leading is EXACTLY 1.5 in both PDFs */
  --fs-sm:       13px; --lh-sm:      1.5;
  --fs-caption:  11px; --lh-caption: 1.4;
  --para-gap: 2em;                          /* [M] paragraph gap = 2 line-heights */

  /* ---- 7 · SPACE — [M] 12pt gutter ≈ 16px; [D] 4px base ---- */
  --space-1: 4px;  --space-2: 8px;  --space-3: 12px; --space-4: 16px;  /* 16px = the PwC gutter */
  --space-5: 24px; --space-6: 32px; --space-8: 48px; --space-10: 64px; --space-12: 96px;
  --grid-cols: 12;                     /* [M] proven exactly, playbook p10 */
  --grid-gutter: var(--space-4);
  --page-margin: 48px;                 /* [M] 35.43pt */
  --content-max: 1200px;               /* [D] 12 × 84px + 11 × 16px */
  --chrome-height: 48px;               /* [M] CORRECTED — see the note below this block */

  /* ---- 8 · RADIUS — [M] PwC print radius is 0. [D] digital interpretation: 2px. ---- */
  --radius-none: 0;   --radius-sm: 2px;  --radius-md: 2px;
  --radius-lg:   4px; --radius-pill: 999px;

  /* ---- 9 · ELEVATION — [M] PwC print has NO shadows. Borders + tint instead. ---- */
  --shadow-none: none;
  --elev-1: 0 0 0 1px var(--color-border);
  --elev-2: 0 1px 2px rgba(3,4,4,.06), 0 0 0 1px var(--color-border);
  /* [D] DOCUMENTED EXCEPTION: real shadow for overlays only — see §7 */
  --elev-overlay: 0 8px 24px rgba(3,4,4,.14), 0 0 0 1px var(--color-border);
  --hairline: 1px;  --hairline-hair: 0.5px;
  --rule-accent: 1px solid var(--pwc-tangerine);   /* [M] the signature heading underline */

  /* ---- 10 · MOTIF — [M] cover gradient and chart ramp ---- */
  --gradient-cover: linear-gradient(115deg,#FEDBE0 0%,#FEAA87 45%,#FFFFFF 100%);
  --chart-seq-1: #F05422; --chart-seq-2: #F47B3C;
  --chart-seq-3: #F9A973; --chart-seq-4: #FDCDA9;
  --chart-neutral-1: #A1A8B3; --chart-neutral-2: #B5BCC4; --chart-grid: #EEEFF0;
}

/* ---- 11 · DARK — [P] NO PwC dark palette exists in any source. Derived, UNRATIFIED. ---- */
:root[data-theme="dark"], .dark {
  --color-bg:             #18181B;                  /* AgentCore's existing 240 6% 10% */
  --color-bg-subtle:      #2D2D2D;                  /* PwC dk2 earns its place here */
  --color-surface:        #2D2D2D;
  --color-surface-accent: #3A2A20;                  /* [D] tangerine at 8% over charcoal */
  --color-fg:             #FFFFFF;
  --color-fg-muted:       #B5BCC4;
  --color-border:         #3F3F42;                  /* [D] 240 2% 25% */
  --color-border-strong:  #52525B;
  --color-primary:        #F4712E;  --color-primary-hsl: 20 90% 57%;  /* [D] 6.11:1 on #18181B */
  --color-primary-hover:  #FF8A4C;  /* [D] 7.59:1 */
  --color-primary-fg:     #18181B;
  --color-link:           #FF8A4C;
  --color-success: #4FB3A0;  /* [D] 6.99:1 */
  --color-info:    #8AA0C0;  /* [D] 6.64:1 */
  --color-danger:  #F4635A;  --color-warning: #FFB600;
}
```

**One value in that block is corrected, and it is the only change 07 makes to the token file.** `--chrome-height` was `56px`, cited to Doc 16 line 40 on the strength of its being the single measurement in 115 KB of UX strategy. It is wrong. `src/frontend/src/components/core/appHeaderComponent/index.tsx:101` renders the header as `h-[48px]`, under a live production layout, and that is a measurement of shipped code rather than of a prose document. **07 §7.2 rules 48px and instructs that Doc 16 be changed, not the product.** This matters more now than it did when the chrome belonged to one product: under 07 §7.1 the top bar is shell chrome shared across `/agentcore`, `/helix` and `/platform`, so an 8px error is an 8px seam on every screen in both products, visible the moment a user switches product without a page reload. Everything else in the block stands.

### 4.1 The Tailwind preset key list

`tailwind.preset.js` exports a `theme.extend` object only — never a full config — so each app keeps its own `content`, plugins and animations.

- `colors.pwc.{tangerine,red,orange,yellow,rose,grey,charcoal,sand,ink,white,black,logo}`
- `colors.pwc.o.{50,100,150,200,300,500,700}` and `colors.pwc.n.{0,50,100,150,200,300,400,600,800,900}`
- Role aliases `colors.{primary,surface,surface-accent,border,fg,fg-muted,link,success,warning,danger,info}`, each written as `hsl(var(--x-hsl) / <alpha-value>)` so AgentCore's existing opacity modifiers (`bg-primary/30`, `ring-primary/20`) keep working unchanged
- `colors.stage.{dev,test,prod}`
- `fontFamily.{display,sans,mono}` → the three CSS vars
- `fontSize.{numeral,display,h1,h2,h3,h4,lead,body,sm,caption}`, each as `[size, { lineHeight }]`
- `borderRadius.{none,sm,md,lg,pill}` → **explicit px values, not `calc()` on `--radius`** (see §6, step 5)
- `boxShadow.{none,elev-1,elev-2,elev-overlay}`
- `spacing` extended with `page: 48px`, `gutter: 16px`, `chrome: 48px`; `maxWidth.content: 1200px`
- `screens { sm:640px, md:768px, lg:1024px, xl:1200px, 2xl:1400px, 3xl:1500px }` — **`xl`/`2xl`/`3xl` copied verbatim from AgentCore's `tailwind.config.mjs` (lines 38–42), and the container `screens` block (2xl:1400px, 3xl:1500px, lines 33–36) reproduced identically**, or AgentCore layouts shift on every wide screen
- `backgroundImage['pwc-cover']` → `var(--gradient-cover)`

**Ownership and pinning.** An unpinned shared package means a Helix-driven brand tweak can restyle AgentCore without an AgentCore pull request — which contradicts requirement 5 directly. The package must be semver-versioned, AgentCore must pin an exact version, and a version bump must be a reviewed AgentCore commit like any other dependency change.

---

## 5 · Typography, and the licence that gates it

Embedded font subsets across the two publications: `HelveticaNeueLTPro-Roman`, `-Md`, `-Bd`; `HelveticaNeue`, `-Medium`, `-Bold`; `ITCCharterCom-Regular`, `-Bold`; plus base Helvetica.

The division of labour is consistent across both documents. **ITC Charter Bold does every display line** — 60 pt covers, 36–38 pt section titles, 28 pt page heads, and the 13 pt chart titles in Charter Regular. **Helvetica Neue does everything that behaves like UI** — 16 pt sub-heads, 14 pt decks, 11 pt labels, 9.5 pt body, 8 pt headers, footnotes and axis labels — and, counter-intuitively, the giant 100–106 pt section numerals.

Measured scale in points: 106/100 · 60 · 44 · 38/36/34 · 28 · 22 · 16 · 14 · 13 · 12 · 11 · 9.5 · 8. Converted at 1 pt ≈ 1.333 px and rounded to a 4 px rhythm, that becomes the `--fs-*` block above.

**The licence is a legal blocker, not a preference.** Helvetica Neue LT Pro and ITC Charter are commercially licensed through Monotype/Linotype. Self-hosting webfonts for a customer-facing multi-tenant SaaS requires a per-domain or per-pageview webfont licence that PwC may or may not hold, and that answer can arrive late and force a rebuild of the type scale. Resolve it before building type tokens, not after.

**The mitigation is a two-tier stack shipped from day one**, exactly as written into `--font-sans` and `--font-display` above. The important point is that **Arial is not a degradation — it is brand-sanctioned**, because PwC's own Office theme specifies Arial as both major and minor font. If the webfont licence does not exist, Arial plus Georgia is a defensible fallback that PwC's own templates already use.

Two validation obligations follow. Validate every layout at **both** tiers, because Charter and Georgia have materially different x-heights and the 1.0 display leading is tight enough that a substitution can collide ascenders and descenders. And decide whether a serif display face belongs in a dense SaaS product at all: PwC print uses Charter for every headline, but there is no PwC *digital product* precedent in any source examined. My recommendation is to reserve Charter for marketing, landing, login and empty-state surfaces, and let Helvetica Neue (or Arial) do all in-app typography — the 223-screen inventory in Doc 16 is dense operational tooling, not editorial.

**AgentCore's current position:** `--font-sans: "Inter"`, `--font-mono: "JetBrains Mono"`, `--font-chivo: "Chivo"`, all fetched at runtime from `fonts.googleapis.com` via a `<link>` in `index.html` (lines 10–15). That CDN dependency will fail in an air-gapped or restricted enterprise deployment and must be replaced by self-hosted files regardless of which family wins. Note also that `font-family: Inter` is hard-coded *outside* the token layer in `src/style/applies.css:15` and in roughly fifteen `.nbk_*` rules in `src/style/classes.css` — the font swap is therefore three files, not one.

---

## 6 · The AgentCore restyle: a five-step order that guarantees nothing breaks

AgentCore is unusually well-suited to this. `src/style/index.css` is a 496-line shadcn variable layer with a complete `.dark` block, and `tailwind.config.mjs` maps roughly 150 colour names onto it. Roughly 3,789 semantic utility occurrences across 326 files rebrand for free by editing that one file. The brand red is already isolated: it is **not** `--primary` (which is black in light mode and white in dark), but a small dedicated group at `src/style/index.css:209–219`.

The order below is designed so that each step is independently revertible and the visually riskiest step ships last.

**What the lifted constraint changes about this section — and what it does not.** The five steps were written as a *token migration designed to avoid touching AgentCore*: everything rides on two variable values, nothing is refactored, and the whole sequence is defensible as a dependency bump. That framing is now obsolete, but the sequence is not. 07 §11 places the restyle at **Gate 10 — brand tokens, then fonts, then radius, last, because it is the most visible** — which is the order below, unchanged. What the lifted constraint changes is three things, and each of them *adds* work rather than replacing any of it.

First, the restyle is no longer the whole of the AgentCore front-end change; it is the last and most visible slice of a convergence that also includes the `@pwc/ui` extraction (§10), the shell (§11) and the terminology rename (§12). Second, the argument for `--button-primary` over `--primary` in step 2 was never a constraint workaround and does not relax — 07 §7.4 restates it as a rule and adds the specific finding that clinches it, quoted verbatim in §7 below. Third, three refactors that this document previously could not propose are now prerequisites, and they come before step 1 rather than after step 5. They are step 0.

**One sequencing point that is not a preference.** 07 §11 puts Gate 10 after Gate 7 (shell and administration screens) and after Gate 2 (the mechanical no-behaviour-change refactors). Restyling before the shell exists means restyling AgentCore twice — once as a standalone product and again as a path-mounted surface under shared chrome — and the second pass is the one that finds the seams. The client has set the timeline aside; there is no reason left to run these in parallel.

### Step 0 — the prerequisite refactors that now come first

Each is a standalone, no-behaviour-change pull request. None was proposable under the old constraint. All four are named in 07 §7.1 and all four are verified in the repository.

- **Fix the `LoginPage` `ReferenceError`.** The `useLoginUser()` `onSuccess` handler calls `setAuthContext(...)` and `setIsAuthenticated(...)`, neither of which is imported or defined in that module. This is a live defect on the password path, it is described again in §11, and it must be fixed **before** and **separately from** anything touching the login's appearance. Never refactor the auth path and the theme in one pull request.
- **Guard `/cost-limits`.** It has no guard element at all while its menu link is role-gated — a route that is invisible in the sidebar and reachable by URL.
- **Convert `sideBarFolderButtons` to a declarative `NavItem[]` registry.** The file is **791 lines** (`src/frontend/src/components/core/folderSidebarComponent/components/sideBarFolderButtons/index.tsx`). Nothing shared can mount into a navigation that is expressed as hand-written JSX at that length, and §11's shared Catalogue and Administration groups have nowhere to attach until it is a data structure.
- **Retire `rootVisiblePermissions`.** Lines 361–373 of the same file define a hardcoded six-key `Set` — `view_dashboard`, `view_platform_configs`, `view_help_support_page`, `view_approval_page`, `view_packages_page`, `view_release_management_page` — consulted only when `role === "root"`. It is a **second, divergent authorisation model**: root sees six sidebar items while `ProtectedPermissionRoute` grants it every route. A shared navigation cannot be built on two disagreeing sources of truth about what a user may see.

The first two are defects. The second two are what make §11 buildable. All four ship before the token package, because all four move files the visual-regression baseline in step 1 is meant to freeze.

### Step 1 — Ship the package emitting HSL triplets under AgentCore's *existing* variable names. Changes nothing.

Publish `@pwc/design-tokens`, add it as a dependency, and import `tokens.css` **before** `src/style/index.css` in `src/index.tsx`. In this first release the package's AgentCore-compatibility layer redefines AgentCore's existing variable names with AgentCore's *existing* values. Nothing moves a pixel. What this buys is the wiring, the CI, the version pin, the Tailwind preset plumbing, and the visual-regression baseline captured against a known-good build. Merge it, deploy it, and let it sit for a release.

### Step 2 — Flip `--button-primary` and `--login-sso-button-bg`. A two-line diff.

```css
/* src/style/index.css:209 and :216 */
--button-primary:      var(--pwc-tangerine);   /* was #DA2128 */
--login-sso-button-bg: var(--pwc-tangerine);   /* was #da2128 */
```

Because `components/ui/button.tsx` funnels the default variant through `bg-[var(--button-primary)] text-[var(--button-primary-foreground)] hover:bg-[var(--button-primary-hover)] disabled:bg-[var(--button-primary-disabled)]`, this single change restyles **every primary button in the application and the SSO login button** in one commit. Set `--button-primary-hover` to `var(--pwc-tangerine-700)` (`#B03E02`) at the same time. This is the highest-visibility, lowest-risk change available and it is the one to demonstrate to the client.

**Do not touch `--primary`.** It is currently `0 0% 0%` (black) in light and `0 0% 100%` (white) in dark, and it is consumed by hundreds of currently-neutral surfaces across 326 files — including, as I verified, `src/style/ag-theme-shadcn.css`, which uses `var(--primary)` for grid selection and focus states. Moving brand orange onto `--primary` would silently repaint AG Grid selection, every neutral chip and every focus ring. Brand colour rides on the `--button-primary` family; `--primary` stays the neutral it is.

### Step 3 — Codemod the hard-coded literals.

**A correction to the dossier here, re-derived for the final consistency audit.** Dossier 14 records "53 hard-coded `#da2128` literals across 11 `.tsx`/`.css` files". The file count is right; the occurrence count is not, and an earlier edition of this table under-counted in the other direction because it recorded matching *lines* rather than *occurrences*. Counting occurrences of all six brand-red spellings — `#da2128`, `#da2121`, `#da2020`, `#b81b20`, `#b81c22`, `#f0a3a6` — case-insensitively across `.ts`, `.tsx` and `.css` under `src/`:

| File | Occurrences | Note |
|---|---|---|
| `src/style/index.css` | 10 | These are the **token definitions** — legitimate, not literals to remove |
| `src/pages/EvaluationPage/index.tsx` | 10 | incl. `style={{ borderTopColor: "#da2128" }}` at :2448 and :3190 |
| `src/pages/ForgotPasswordPage/index.tsx` | 9 | incl. `!bg-[#da2128] hover:!bg-[#b81c22]` at :96, :149, :173 |
| `src/pages/ResetPasswordPage/index.tsx` | 9 | |
| `src/style/classes.css` | 7 | `#DA2121` in the `.nbk_*` NotebookLM block — a *third* spelling |
| `src/pages/LoginPage/index.tsx` | 5 | incl. `via-[#da2128]` gradients at :236, :239 |
| `src/pages/ObservabilityPage/theme.ts` | 3 | a second, independent theme object bypassing tokens entirely |
| `src/style/index copy.css` | 3 | a dead duplicate — nothing imports it; delete the file |
| `src/utils/styleUtils.ts` | 1 | `nodeColors.inputs = "#da2128"` |
| `src/pages/OrchestratorChat/NotebookLMPanel.tsx` | 1 | |
| `src/components/common/loadingComponent/index.tsx` | 1 | `#DA2020` |
| `src/CustomEdges/index.tsx` | 1 | |
| `src/App.css` | 1 | `--info-foreground: #da2128`, overriding `index.css`'s `#141653` |
| | **61 across 13 code files** | |

Subtract the 10 legitimate token definitions in `index.css` and the 3 in the dead `index copy.css` and **48 hard-coded literals across 11 code files** remain. That is the canonical figure for this document set. Two adjacent counts, stated so nobody has to re-derive them: `#da2128` **alone** across `src/frontend` is **39 occurrences in 13 files**, and all four `#da2128`/`#b81b20`/`#b81c22`/`#f0a3a6` spellings across `src/` plus `index.html` are **55 in 13 files**, the two extra files being SVG assets. Outside the code files sit four brand SVGs (`assets/micore.svg` `#DA2128`, `assets/mothersonLogo.svg` `#DA2020`, `assets/motherson_name.svg`, `assets/sen_sei.svg`).

**The four brand SVGs are carved out of this step and blocked.** 07 D30 rules that **no restyle pull request may touch `src/assets/` until the MiCore / Motherson brand and commercial position is answered.** The codemod therefore runs over `.ts`, `.tsx` and `.css` only, and the SVG literals stay red until a commercial owner rules. This is not a technical dependency and no amount of engineering removes it; see §11 and decision 12.

**Three spellings and two hover reds exist** — `#DA2128`, `#DA2121`, `#DA2020`, `#b81b20`, `#b81c22` — so a naïve find-and-replace on one string will leave a half-red UI. Run the codemod against all five, replace with `bg-primary` / `text-primary` / `border-primary` / `ring-primary` utilities or `var(--button-primary)` where a Tailwind utility will not fit, ship it as its own pull request with before/after screenshots, and then add a Biome or stylelint rule to AgentCore CI forbidding new six-digit hex literals in `.tsx`. Verify with `grep -ric "da2128\|da2121\|da2020" src` returning only the token file.

`src/pages/ObservabilityPage/theme.ts` deserves separate treatment: it is a parallel JavaScript theme object (`THEME.primary = "#da2128"`, plus a six-entry `chartColors` array) feeding Recharts SVG fills. Replace it with values read from CSS variables at runtime via `getComputedStyle`, or with a shared chart-palette module exported from the token package.

### Step 4 — Swap the fonts.

Self-host the chosen families under `public/fonts/`, delete the `fonts.googleapis.com` `<link>` from `index.html:10–15`, update `--font-sans` / `--font-mono` / `--font-chivo` in `index.css:14–16`, and fix the two hard-coded stacks in `applies.css:15` and `classes.css` (body plus the `.nbk_*` rules). Gate on the webfont licence answer from §5; if it is unresolved, ship the Arial tier and revisit.

### Step 5 — The radius flip, last, on its own flag.

This is the highest-churn step: it touches every card, input, button, dialog, popover, dropdown and node in the application. It ships alone, behind a flag, after everything above has settled.

**The `calc()` trap, and why the preset must not simply override `--radius`.** `tailwind.config.mjs:328–332` derives the radius scale:

```js
borderRadius: {
  lg: `var(--radius)`,
  md: `calc(var(--radius) - 2px)`,
  sm: "calc(var(--radius) - 4px)",
},
```

`--radius` is currently `0.5rem` at `index.css:143`. At AgentCore's 14.5 px root that is 7.25 px, so `md` = 5.25 px and `sm` = 3.25 px. If the PwC package sets `--radius: 2px`, then `md` = 0 and **`sm` = `calc(2px - 4px)` = −2px**, which is invalid. Browsers clamp it to 0 silently — no console error, no build failure — and every component that relied on `sm` being *smaller than* `md` loses that relationship without anyone noticing.

**The fix is to replace the whole `borderRadius` block in the shared preset with explicit values** (`none: 0, sm: 2px, md: 2px, lg: 4px, pill: 999px`) rather than overriding `--radius` alone. That is why the preset key list in §4.1 specifies explicit px.

**The `html { font-size: 14.5px }` trap.** `src/style/index.css:8–10` sets a non-standard root font size to scale the whole UI down. Helix will default to 16 px. **Any shared token expressed in `rem` therefore renders at 0.906× in AgentCore relative to Helix**, so the two products will not look like one system at the same zoom — 15px body in Helix becomes 13.6px-equivalent in AgentCore. Two options: express the entire shared scale in `px` (the print system is absolute anyway, which is why the block in §4 uses px throughout), or normalise AgentCore to 16 px and reintroduce its density deliberately through a `--density-compact` token. **Do not leave the 14.5 px root implicit.** It is precisely the kind of thing that silently defeats a shared design system and is only discovered when someone puts screenshots of the two products side by side in a client deck.

---

## 7 · What must be excluded from the restyle — functional colour is not brand colour

**This is the single most likely way to break AgentCore, and it is not a code-level break — it is a comprehension break.** A user reading a flow graph reads it by colour. Wash that colour into the orange family and the graph stops being legible while every test still passes.

**Nothing in this section is relaxed by the lifted constraint. It is tightened.** Permission to modify AgentCore's UI makes this list *more* dangerous, not less, because the reason not to rebrand these tokens was never "we are not allowed to" — it was "the graph stops being readable". 07 §7.4 converts the list from a policy into a **CI gate: a job asserting that these token values are unchanged from baseline, in both themes, on every restyle pull request.** A list in a README is advice; a red build is a control. Build the gate in step 1, alongside the baseline it compares against.

The following are **functional colour** and are out of scope for the shared package. Declare this in the token package README, enforce it in CI, and do not accept a pull request that adds an exception without a named decision.

| Token family | Verified count | What it does |
|---|---|---|
| `--datatype-*` | **14 pairs / 28 variable names** — blue, cyan, emerald, fuchsia, gray, indigo, lime, orange, pink, purple, red, rose, violet, yellow, each with a `-foreground` | Distinguishes node input/output data types on the flow canvas. This is a deliberate rainbow; its whole job is maximal mutual distinguishability |
| `--jse-*` | **80 unique variable names** (99 declarations) | The `vanilla-jsoneditor` theme. Syntax-highlighting colour — semantic, not decorative |
| `--node-selected`, `--node-ring`, `--canvas`, `--canvas-dot`, `--connection` | 5 | Flow-canvas state and affordance colour |
| `--status-red/-yellow/-green/-blue/-gray` | 5 (`#ef4444`, `#eab308`, `#4ade80`, `#2563eb`, `#6b7280`) | Run/health status. Note `tailwind.config.mjs:23–29` safelists exactly four `bg-status-*` classes, so they are constructed dynamically at runtime and cannot be found by static analysis |
| `--note-amber/-blue/-lime/-neutral/-rose` | 5 | User-chosen sticky-note colours on the canvas — user data, not theme |
| The synthwave set | 7 (`--neon-fuschia`, `--digital-orchid`, `--plasma-purple`, `--electric-blue`, `--holo-frost`, `--terminal-green`, `--cosmic-void`) | A cosmetic alternate theme; leave it alone or delete it, but do not brand it |

**A correction to the dossier on AG Grid, and its reconciliation with 07.** Dossier 14 lists `src/style/ag-theme-shadcn.css` alongside the functional-colour exclusions. I read the file: it is 194 lines, declares **17** distinct `--ag-*` variables, contains **zero hex literals**, and consumes exactly nine shadcn tokens — `--primary`, `--accent`, `--background`, `--border`, `--foreground`, `--muted`, `--muted-foreground`, `--placeholder-foreground`, `--secondary-foreground`. It is therefore *not* an exclusion in the sense the other rows of the table are: it will restyle correctly and for free the moment the semantic tokens change.

07 §7.4 lists the same file as "excluded from rebranding … in its entirety, which is a pure alias layer onto the shadcn tokens and therefore inherits the restyle automatically and correctly". **These are the same fact stated from opposite ends, and the operative rule is identical in both: never hand-edit this file.** It is excluded from *direct* rebranding precisely because it must inherit. A hand-written orange in the AG Grid theme is a divergence that survives every future token change silently.

And 07 supplies the specific finding that settles the argument this document has been making from the general case. `src/style/ag-theme-shadcn.css:18` reads:

```css
--ag-checkbox-checked-color: hsl(var(--primary)) !important;
```

The `!important` is the point. Moving brand orange onto `--primary` turns **every AG Grid checkbox in the product** orange in one commit, and no downstream stylesheet can override it. That is a stronger statement of the §6 step 2 rule than "it will repaint selection states": it makes the repaint *unoverridable*. Brand colour rides on the `--button-primary` family. `--primary` stays the neutral it is. This is a CI-gated invariant, not a convention.

### 7.1 The visual-regression suite that gates the restyle

This is production code and it is a prerequisite, not a follow-up. Capture the baseline during step 1, when nothing has changed yet.

**07 §7.1 raises the bar, and the reason is the `@pwc/ui` extraction ruled in §10.** *"Build the visual-regression suite first. Storybook plus Playwright baselines for all 39 components and the top ~25 screens, in both themes. Nothing visual ships before it is green."* The seven scenarios below were sized for a restyle that changed only variable values. They are necessary and no longer sufficient, because a codemod that rewrites hundreds of `@/components/ui/x` import paths can break a component without changing a single colour. Two additions are therefore mandatory:

- **Storybook, and a story per component.** There are **zero `*.stories.*` files anywhere in the repository** — verified. That is the single largest gap between what the extraction needs and what exists. All 39 components under `src/components/ui/` need one, and the stories are what make per-component pixel diffing possible at all; screen-level snapshots cannot isolate which component moved.
- **Both themes, on every baseline.** `index.html` ships `class="dark"` by default, so the *default* rendering of the product is the dark theme, which is also the one with no ratified palette (§9). A suite that captures light only is capturing the state most users never see first.

1. **Flow canvas** — one saved flow containing at least one node of every `--datatype-*` colour, at 100% and 50% zoom, light and dark. Assert pixel equality across steps 2, 3 and 4; only step 5 (radius) may legitimately move these pixels, and only at node corners.
2. **JSON editor** — one document exercising every `--jse-*` role (string, number, boolean, null, key, error, selected, search-highlight), light and dark.
3. **One AG Grid page** — Model Catalogue or Connectors Catalogue — with a selected row, a hovered row and a focused cell. This one is *expected* to change at step 2 only if `--primary` was touched; if it changes and `--primary` was not touched, that is a bug.
4. **The six worst hard-coded-colour pages** — `OrchestratorChat` (154 colour literals, 5,351 lines), `DashboardPage` (145), `ConnectorsCatalogue` (76), `HITLApprovalsPage` (69), `ApprovalPage/AgentCard` (57), `EvaluationPage`.
5. **Login, Forgot Password, Reset Password** — the three pages carrying 23 of the 48 hard-coded reds and the auth path.
6. **All 424 `dark:` variant usages across 57 files** cannot be snapshotted individually; snapshot the twelve highest-traffic pages in dark mode instead and treat that as coverage.
7. **A colour-vision simulation pass** — deuteranopia and protanopia — over the flow canvas and the status chips, before sign-off. This is the check that catches the §8 problem before a user does.
8. **A production-build CSS grep** — added because of the extraction, not the restyle. Assert that a known class used **only** inside a shared package appears in the emitted production CSS. This is the Tailwind purge trap of §10, and it is the likeliest silent failure of the whole front-end plan because it does not reproduce in `vite dev`.
9. **A token-immutability assertion** — the CI gate of §7 above: the `--datatype-*`, `--jse-*`, `--node-*`/canvas, `--status-*` and `--note-*` families compared byte-for-byte against baseline, in both themes, on every restyle pull request.

Gate every restyle pull request on this suite in AgentCore CI. A restyle that cannot be reverted by a one-line version pin is not a restyle, it is a rewrite.

---

## 8 · The semantic-status problem

**PwC's accent palette is `#D04A02` orange, `#E0301E` red, `#EB8C00` orange, `#FFB600` yellow, `#DB536A` rose and `#7D7D7D` grey. Five of the six accents are warm. There is no green and no blue.** Meanwhile Doc 16 — which contains no palette at all — nevertheless prescribes five colour-coded semantics as product law: the stage selector is *"Test amber, Prod deep blue"* (line 43); the KPI strip shows *"2 past SLA, amber"* and *"amber at 80%"* for LLM budget (lines 174–175); the state vocabulary is `building · warm · cold · sunset · quarantined (red, struck) · not bound (hollow)` (line 207); and consumer counts go *"amber if any grant expires < 14d"* (line 199).

So the documentation asks for amber, red and deep blue, and the brand supplies neither a blue nor a green, and its primary is an orange that sits between amber and red on the hue wheel. **An orange primary button beside an amber SLA warning beside a red quarantine chip is not merely ugly — it is an accessibility and comprehension regression**, and AgentCore's flow-node UI already depends on status colour being readable at a glance.

The recommendation has three parts.

**First, keep danger inside the brand.** `--color-danger: #E0301E` is PwC `accent2`, is legitimately in the palette, and at 4.55:1 on white is the most accessible accent available. It stays.

**Second, source success and info from outside the brand accents.** No PwC source defines them, so there is nothing to violate. The proposal is a desaturated teal (`#1F7A6C`, 5.17:1 on white) for success and a slate-blue (`#5B6472`, 5.98:1) for info, with dark-mode counterparts `#4FB3A0` and `#8AA0C0`. Both are far enough from the warm accents in hue to survive a deuteranopia simulation. Both are marked `[P]` in the token file and both need a brand ruling — but they need a ruling as *additions*, which is a much easier conversation than a ruling on a contradiction.

**Third, never let colour be the sole signal.** Every status must carry an icon and a text label as well as a colour. This is standard WCAG 1.4.1 practice, it is cheap, and in this palette it is not optional. Doc 16 already helps here: it insists ERRORED renders visually distinct from REJECTED because *"the gate could not run"* is not a quality verdict — that distinction cannot survive on hue alone in an orange-dominant palette, so it must be carried by shape and words.

The `--stage-prod` deep blue is the one place where the token file knowingly invents a colour with no PwC provenance at all. It is marked `[P]` and flagged here explicitly rather than buried: **PwC's palette contains no blue, and Doc 16 requires one.** Either PwC Brand sanctions a neutral navy for functional use, or Doc 16's stage semantics change. Someone must choose.

---

## 9 · Dark mode

**No PwC dark palette exists in any source examined** — print has no dark mode, the Office theme has no dark variant, and the two publications are white-background throughout. There is also no dark-background logo asset: `pwc-com-logo.png` and `pwc-com-logo-dark.png` are byte-identical.

Against that, **AgentCore ships a complete, working `.dark` theme that users rely on today.** `index.html:22` hardcodes `<body id="body" class="dark">`, `App.tsx` toggles the class from `useDarkStore`, preference persists in `localStorage` under `isDark` and `themePreference`, `ENABLE_DARK_MODE` is `true` in `customization/feature-flags.ts`, and there are 424 `dark:` variant usages across 57 files. Removing dark mode would be a user-facing regression; inventing a dark PwC palette risks producing something PwC rejects after it has shipped.

The proposal in the token file is therefore **explicitly labelled unratified**, and is deliberately conservative: it keeps AgentCore's existing dark background (`#18181B`, its current `240 6% 10%`) rather than replacing it, promotes PwC `dk2 #2D2D2D` to the surface role where it genuinely belongs, and lightens the primary from `#D04A02` to `#F4712E` purely for contrast. The numbers matter: `#D04A02` on `#18181B` is **3.93:1 and fails AA for normal text**, whereas `#F4712E` is **6.11:1** and `#FF8A4C` is **7.59:1**. The dark primary is not an aesthetic choice; it is a legibility requirement.

Because the proposal overrides only the brand tokens and leaves AgentCore's `.dark` block structurally intact, a rejection by PwC Brand is a value change and not a re-architecture. That is the whole point of shipping it this way.

Two dark-mode obligations remain unfunded and should be named: a **knockout / white PwC lockup** must be obtained (no such asset exists), and the four brand SVGs in `src/assets/` need dark variants or a `currentColor` refactor.

---

## 10 · The Helix frontend decision, and the one real architectural fork

**The Helix documentation names no frontend framework and contains no design statements at all.** I verified this directly rather than trusting the dossier: a regex grep for `#[0-9A-Fa-f]{6}` across all **24** markdown files in `C:\Users\durej\Downloads\helixdocx\helixdocx\` returns **zero matches** (re-run for the final consistency audit; the "21" that circulated counted the nineteen numbered notes plus `Adoption.md` and `Adoption_Workflows.md`, omitting `README.md`, `TECH_STACK.md` and `Atlan_Detailed.md`), and a grep across `16_Product_UIUX_Strategy_and_Platform_Design.md` for *design system, design token, typograph, typeface, Helvetica, Charter, tailwind, shadcn, border radius, breakpoint, colour palette* returns **nothing**. `TECH_STACK.md` specifies the entire Azure backend and names no frontend framework, UI library or design system. The only measurement in 115 KB of UI/UX strategy is *"a single 56px top bar"* — **and it is wrong**: the shipped header is `h-[48px]`, and 07 §7.2 rules that Doc 16 changes rather than the product (§4). One measurement, and it did not survive contact with the code.

That is not a gap to apologise for — it is a free hand. But it means the design system will otherwise be defined by whoever writes the first component, which is exactly how two products end up looking like two products.

**The recommendation: build Helix on AgentCore's stack.** React 18.3 + TypeScript 5.4 + Vite 6 + shadcn-style components over Radix primitives + Tailwind 3.4 + `class-variance-authority` + `tailwind-merge`. The reasoning is not that this stack is the best available in 2026; it is that:

1. It is the stack the shared token package must serve anyway. A Tailwind preset plus CSS custom properties is exactly the seam AgentCore already exposes, and building Helix on anything else means maintaining two token consumers.
2. Helix's own POC frontend is unusable as a starting point. `C:\Users\durej\Downloads\SemanticPlatform\frontend\package.json` is literally named `foreman-ui` and described as a UiPath AgentHack 2026 demo; its `tailwind.config.js` defines a blue `brand` scale at `#2f6dff` under the comment `// FOREMAN brand blue`, with fonts Fraunces / General Sans / Inter / JetBrains Mono — none PwC. Roughly 40% of the tree is dead hackathon code, including nine third-party vendor logos (UiPath, Neo4j, Gemini, Twilio) that must not travel into a PwC-branded product. Treat it as a specification, never as a codebase.
3. AgentCore has 39 hand-rolled `ui/` components over ~17 Radix packages already working against the exact token layer we are standardising. Helix needs a table, a dialog, a dropdown, a tabs set, a command palette (`⌘K` is mandated by Doc 16 line 44) and a sidebar. Those exist.
4. The common login and product picker must render identically in both products. That is very hard across two component libraries and trivial across one.

**The fork, stated as the biggest open architectural question in the UI plan:** do we lift AgentCore's `src/components/ui/` into a shared `@pwc/ui` package that both products import, or does Helix copy them and converge later?

| | Shared `@pwc/ui` package | Copy into Helix, converge later |
|---|---|---|
| Visual consistency | Genuine and enforced | Guaranteed to drift |
| AgentCore risk | ~~**High.**~~ *(this cell is superseded — see below)* There is no npm workspace and no `package.json` anywhere in the repo except the frontend one; extraction means creating a workspace and rewriting hundreds of `@/components/ui/x` import paths inside AgentCore — mechanical, but touching files AgentCore ships from. There is no Storybook and no `*.stories.*` file anywhere to catch regressions | **Low.** AgentCore is not touched at all |
| Release coupling | The two products' release trains become coupled; a Helix-driven component change can break AgentCore | Independent |
| Requirement 5 | Puts it directly at risk | Satisfied by construction |

### 10.1 The fork is ruled: extract `@pwc/ui`

**Superseded.** The recommendation that previously stood here — share tokens from day one, copy the component source into Helix, defer the extraction until after Helix v1 — is withdrawn. 07 §7.4 rules the opposite, and gives the reason in one sentence: *"Extract `@pwc/ui` rather than copy-and-converge — that recommendation was justified by 'risk: High, touching files AgentCore ships from', which was purely a function of the lifted constraint, and it guarantees the drift the client is paying to prevent."*

That is correct and this document should have seen it. Re-read the table above with the constraint removed and every cell inverts. The **only** argument for copy-and-converge was the "AgentCore risk: High" cell, and every word of that cell's justification is about *being allowed to touch AgentCore*, not about the change being hard. The mechanics are unchanged — it is still an npm workspace that does not exist and still hundreds of import-path rewrites — but a mechanical codemod with a green pixel-diff suite is a Tuesday, not a risk. Meanwhile the "guaranteed to drift" cell was always the real cost, and drift is the precise thing the client is paying to prevent: *one platform, two products* is not achievable across two independently-evolving copies of a button.

The two things that made "High" defensible are now line items rather than blockers. There is **no Storybook and no `*.stories.*` file anywhere** — so §7.1 funds one, with a story for each of the 39 components, and the extraction does not begin until it is green. And requirement 5 — that a Helix-driven change must not restyle AgentCore without an AgentCore pull request — is satisfied by the **same** mechanism the token package already uses: semver, an exact version pin in AgentCore, and a version bump reviewed like any other dependency change (§4, "Ownership and pinning"). A pinned shared package does not couple release trains; an *unpinned* one does. That distinction was already made for `@pwc/design-tokens` and it generalises without modification.

**Sequencing is unchanged and still matters.** 07 §11 places the extraction at Gate 2 — "mechanical refactors, zero behaviour change … each proven by zero screenshot diffs" — which is exactly this document's own instruction to do it as a standalone no-behaviour-change pull request. What has changed is only that Gate 2 now comes *before* Helix v1 rather than after it.

### 10.2 How shared screens render — the question this document never asked

There is a second fork underneath the first, and this document did not surface it: the shared administration screens of §11 have to be *rendered* by something. Four strategies were available, and 07 §7.1 rules on all four.

| Strategy | Ruling | Why |
|---|---|---|
| **Shared build-time React packages** | **Adopted** | Five packages: `@pwc/design-tokens`, `@pwc/ui` (the 39 extracted `components/ui/*`), `@pwc/platform-client`, `@pwc/platform-screens`, `@pwc/shell`. Ordinary npm dependencies, ordinary pinning, ordinary review |
| **A separate SPA per shared area** | Rejected for `/platform`, **adopted for `/ops` alone** | `/platform` is *not* a separate SPA: it is a route subtree exported by `@pwc/platform-screens` and spliced into whichever product router is mounted, which is what preserves the persistent chrome and the global `⌘K`. `/ops` — Root-only Platform Operations, 8 screens including Schema Migration State — **is** a separate app, because it must stay usable when the tenant apps are down or mid-migration |
| **Module federation / micro-frontend** | **Rejected**, on a demonstrable failure mode | On Vite 6 it requires singleton negotiation across React, TanStack Query, Zustand and **17 `@radix-ui/react-*` packages** (verified: 17 in `package.json`) whose composition is context-based. A `Trigger` from one React instance inside a `Root` from another **silently does nothing** — no error, no warning — and with zero `*.stories.*` files there is nothing in the repository that would catch it |
| **Iframes** | **Rejected** | They kill the mandated global `⌘K`, clip Radix portals at the frame boundary, and turn every deep link into a two-level URL problem |

The design-system consequence is direct: because shared screens are compiled into the host bundle rather than isolated behind a frame or a federated boundary, **there is exactly one cascade, one Tailwind build and one token layer per page.** That is what makes a single design system enforceable at all — and it is also why the purge trap below is now a production outage class rather than an inconvenience.

**The Tailwind purge trap — 07 calls it "the likeliest silent failure", and it applies to all five packages.** AgentCore's `content` array has four entries: `app/**/*.{ts,tsx}`, `components/**/*.{ts,tsx}`, `./index.html` and `./src/**/*.{js,ts,tsx,jsx}`. None of them reaches a sibling package directory. A component living outside `./src/` therefore has its classes purged and **renders unstyled in production builds only** — it works perfectly in `vite dev`, which is where it will be reviewed. Three mitigations, all required: add every package path to `content` in **both** apps; carry the existing `safelist` (verified: exactly four entries — `bg-status-blue`, `bg-status-green`, `bg-status-red`, `bg-status-yellow` — which are constructed dynamically at runtime and cannot be found by static analysis); and add the CI job of §7.1 item 8 that greps the emitted production CSS for a class used only inside a package.

---

## 11 · The common login and the product picker — the first thing built on the token package

The client's requirement 1 is a common login page followed by a product picker. This should be the **first** surface built on `@pwc/design-tokens`, not the last, for three reasons: it is small, it is the screen every user sees first, and it is the only screen where PwC branding is the entire content — so it is the cheapest possible proof that the token package works before anything expensive depends on it.

**Build it as a new surface, not a refactor of AgentCore's login.** AgentCore's `src/pages/LoginPage/index.tsx` carries the MSAL `loginPopup` flow posting `idToken` to `POST /api/azure/sso`, five hard-coded `#da2128` literals, and a genuine latent bug — the `useLoginUser()` `onSuccess` handler at lines 170–183 calls `setAuthContext(...)` and `setIsAuthenticated(...)`, neither of which is imported or defined in that module, so a `ReferenceError` fires after a successful password login. **Never refactor the auth path and the theme in the same pull request.** Leave AgentCore's LoginPage in place behind a feature flag until the shared login is proven, and fix that bug separately and first.

**Where the product picker mounts is already solved, and nobody noticed.** `src/components/core/appHeaderComponent/index.tsx` lines 126–127 already render `<CustomOrgSelector />` and `<CustomProductSelector />`, both of which are empty stubs returning `<></>` in `src/customization/components/`. They sit behind `ENABLE_AGENTCORE`, which is currently `false` in `src/customization/feature-flags.ts`. That is a purpose-built, zero-diff mounting point for the Helix/AgentCore switcher: implementing the stub and flipping one boolean adds the product selector to AgentCore's header **without editing a single file AgentCore ships behaviour from**. It is the cleanest seam in either codebase and it should be used.

The design of the picker itself should lean on the one visual device that unambiguously reads as PwC and costs nothing: the measured cover gradient (`--gradient-cover`, `#FEDBE0 → #FEAA87 → #FFFFFF` at 115°) with the wordmark lockup at its measured 2.05:1 aspect anchored flush to the page margin, two product cards on the 12-column grid with zero radius and a 1 px `#D04A02` rule, and the `#FFE8D4` peach tint as the only "raised" surface — because that is PwC's only raised surface in 45 pages of print. Use the gradient sparingly; it is a cover device, not a UI background.

**Two things the picker cannot be built without.** First, a **co-branding ruling**: whether the login carries the PwC lockup alone or a PwC + product-name lockup. Co-branding is precisely the part of the brand manual we do not have, and this is the first screen every user sees. Second, a **per-tenant entitlement mechanism**: requirement 3 says each product must be independently disable-able, and AgentCore's frontend has no per-tenant product-entitlement concept today. The picker must render from an entitlement claim returned by the backend (the natural home is `GET /api/users/whoami`, which `AuthProvider` already polls every 20 seconds), never from a build-time feature flag, and never from a frontend-only route guard. A tenant with only AgentCore should not see a Helix card at all — Doc 16's rule that scopes with no binding are *omitted, not greyed* applies here exactly: existence never leaks.

Finally, one brand-hygiene item that gates requirement 6 and is not an engineering decision: AgentCore's shipped UI carries `<title>MiCore</title>`, `micore.svg`, `mothersonLogo.svg`, `motherson_name.svg`, two `https://www.motherson.com/` links and the support address `MiCore.support@motherson.com`. PwC theming means replacing all of them. **Whether that is permitted, and who owns the MiCore name and the Motherson marks, is unknown and must be obtained from the client's commercial owner before any restyle pull request touches `src/assets/`.** This is 07's decision D30 and it is the same decision, not a parallel one.

### 11.1 The shell — one origin, and what that settles

The last open question in this document used to be *"does the common login live in a third standalone application, or does AgentCore's `LoginPage` become the shared one?"*, with a note that the latter cuts against requirement 5. **07 §7.1 answers it: neither.** There is a shell, `@pwc/shell`, and it owns one origin with everything path-mounted beneath it:

```
/            shell — login · product picker · My Work
/agentcore   AgentCore SPA        (canvas, runtime)
/helix       Helix SPA            (lakes, products)
/platform    route subtree, spliced INTO whichever SPA is loaded
/ops         Root-only Platform Operations — the one genuinely separate app
```

Three consequences land directly on the design system, and all three are the good kind.

**One origin makes the session and the theme free.** `access_token_ag` is set with `path: "/"`, `sameSite: "lax"` and **no `domain` attribute** — a host-only cookie — so a single origin gives cross-product session continuity with no work, and the same origin means one `localStorage`, which is where AgentCore already persists the theme under `isDark` and `themePreference`. A user who sets dark mode in AgentCore and switches to Helix must not be handed a white screen; under one origin they simply are not.

**Relocating AgentCore under `/agentcore` is one constant.** `BASENAME` in `src/customization/config-constants.ts` is `export const BASENAME = "";` — verified. It is already threaded through the router. This is the cheapest structural change in the entire front-end plan.

**Nginx needs no edit to a shipped file.** `src/frontend/nginx.conf` already ends with `include /etc/nginx/extra-conf.d/*.conf;` inside its `server` block, so `/helix`, `/platform` and `/ops` are dropped-in files.

The product picker's mount point, described above, is unchanged and still the cleanest seam in either codebase: `CustomOrgSelector` and `CustomProductSelector` are empty stubs behind `ENABLE_AGENTCORE`. 07 §8 confirms the behavioural rule this document proposed — in a Helix-only deployment the switcher **self-suppresses to `<></>` because `whoami` reports one entitlement, omitted rather than greyed; existence never leaks** — and adds a hard requirement the design system must respect: in that deployment the words "AgentCore" and "MiCore" appear nowhere in the UI **or in the bundle**, CI-enforced. That is a constraint on asset names, i18n keys and CSS class names, not only on rendered text.

### 11.2 The shared administration screens — a new surface, and a smaller one than it looks

07 §7.2 rules that Helix's eight sections are **not** imposed on AgentCore. What is shared is the top bar and two sidebar groups:

- **Catalogue** — Models, MCP Servers, **Connections**, Guardrails
- **Administration** — Users, Access, Workspaces, Approvals, Quotas, Secrets, Audit

Two facts about this are worth stating to the client in exactly these words, because both invert the expected story.

**Administration appears in AgentCore's sidebar for the first time.** Today `/admin`, `/access-control` and `/cost-limits` are reachable only from an avatar dropdown — which is the actual reason nobody finds them. This is a discoverability fix delivered as a side effect.

**And two of the four screens everyone assumes are being "replaced" do not exist.** There is **no Departments screen and no Organizations screen anywhere in `routes.tsx`** — they appear only as filter dropdowns inside `AdminPage`. The platform control plane is not taking a capability away from AgentCore; it is giving it one it has never had. For the design system that means the Workspaces screen has **no incumbent visual language to preserve and no migration path to honour**: it is greenfield, it can be designed to the PwC grid from the first pixel, and it should be, because it will be the demonstration screen.

**My Work** is the highest-value shared screen and the literal realisation of "the Department Admin owns approvals in both products": one inbox aggregating AgentCore publish approvals, Helix approvals, recertification tasks and expiring delegations. It carries one design obligation that is a safety requirement rather than an aesthetic one — **HITL runtime pauses render in a separate, clearly-labelled band.** A paused LangGraph run is not a governance decision, and a layout that interleaves them trains people to rubber-stamp. Band separation, distinct heading, distinct affordance; not a filter chip, not a tab that remembers its last state.

### 11.3 What the design system must now cover that it previously did not

The token package in §4 was scoped to a restyle. Five surfaces are now in scope that were not, and none of them is served by a colour ramp alone.

**Shell chrome.** The 48px top bar as a shared component: product switcher, org/scope selector, global `⌘K`, avatar. It renders identically in both products or the illusion collapses at the moment of switching — which is precisely the moment the client will be looking.

**Dense administration tables.** Users, Access, Approvals, Audit and Quotas are grids, and AgentCore's grid is AG Grid via a 194-line pure alias layer (§7). The design system needs row density, zebra policy, sticky-header behaviour, empty state, error state and a bulk-selection affordance defined *once*, expressed through the nine tokens that alias layer consumes — not re-invented per screen. PwC print supplies the hairline inventory and the 1 px white separator over tinted fill (§2.2); it supplies nothing about interaction states, and that gap is now load-bearing.

**Scope paths, rendered.** The control plane's scope tree is `ltree` — `org.pwc.hc1_ext` — and it appears in breadcrumbs, in binding rows, in approval requests and in catalogue visibility. A path is not a string: it truncates from the middle, not the end; it needs a hover affordance for the elided segments; and it needs one canonical presentation across both products. There is no such component today in either codebase.

**Degraded and stale state — genuinely new, and the one nobody will think of.** 07 §9 puts the control plane on the critical path for both products and specifies the degradation contract: reads served from cache carry an `X-Platform-Staleness` header; **all mutations fail closed with a typed `503` and `reason_code: control_plane_unavailable`**; entitlement checks fail *open* for 24 hours; and a degraded refresh returns a read-only session marked `degraded=true`. Every one of those is a visual state that does not exist in either product today. The design system needs a staleness indicator that is informative without being alarming, a disabled-because-degraded treatment distinguishable from disabled-because-unauthorised, and a typed-error presentation carrying `reason_code` and `correlation_id` in a form a user can quote to support. Getting this wrong produces the worst outcome available: a user who cannot tell "you may not do this" from "we cannot do this right now". Note that this is not covered by the `--status-*` family, which is excluded from rebranding and means run health, not platform health.

**The acting-scope switcher, and a copy constraint that is a control.** 07 §10 item C is unresolved and it lands on the UI: AgentCore's data-access filters evaluate against **all** of a user's memberships, not an acting workspace, so until the token carries `scope_path` a switcher selection the backend ignores *"is worse than no switcher — an admin may believe a destructive action is scoped when it is not."* The ruling is that it ships **labelled as a filter, not as an acting identity**. That is a design-system obligation expressed in words rather than pixels, and it must survive translation into 58 other locales. Write it into the component's documentation, not into a ticket.

---

## 12 · Terminology — the rename, and what it costs in user-visible strings

A design system that ships two vocabularies for one object is not a design system. 07 §7.3 rules the vocabulary, and because every one of these words is a **user-visible string**, the ruling belongs here as much as it belongs in the architecture.

| AgentCore today | Becomes | Status |
|---|---|---|
| Department | **Workspace** | Ruled |
| Department Admin | **Workspace Admin** | Ruled |
| Connectors | **Connections** | Ruled — the page is a data-source connection registry, not an agent-tool list |
| Agent Control Panel | **Agent Runtime** | Ruled |
| root | **Platform Operator** | Ruled, **UI only** — the role key stays `root` |
| Developer → Creator | — | **BLOCKED** |
| Business User → Consumer | — | **BLOCKED** |
| Agent · Context Product | *both kept* | Ruled — **permanently**. Unifying these two nouns would be the single worst terminology decision available |

**The rename is cheap, and the reason it is cheap is a genuine piece of good fortune.** AgentCore runs `react-i18next` with **natural-language keys** — the key *is* the English string. `src/frontend/src/i18n/locales/en-US/translation.json` already contains, verified: `"Department": "Department"` at line 519, `"Business User": "Business User"` at 950, `"Department Admin": "Department Admin"` at 951, `"Developer": "Developer"` at 977 and `"Creator": "Creator"` at 1117. Every nav and menu label routes through `t()`. So the rename is an edit to JSON **values**, reversible by reverting one line, and the other 58 locale folders (59 in total, verified) regenerate through the existing script.

**Do not rename the schema.** `department_id`, `dept_id`, `parent_dept_id` and every `view_*` permission key stay exactly as they are. API responses keep `department_id` / `department_name` for one release with `workspace_id` / `workspace_name` added as aliases. A vocabulary change that reaches the database is not a vocabulary change, it is a migration, and it would collide with every phase in 07 §6.

**Two renames are blocked, and the reason is not linguistic.** Developer → Creator and Business User → Consumer cannot ship because the two AgentCore roles hold **byte-identical 29-key permission lists**. Renaming them to two Helix roles with materially different authority would ship a distinction the backend does not enforce — a UI that lies about capability. The rename waits on 07's decision D24: collapse `business_user` into `creator` with a display-only persona label, or register it as a distinct role. Either way a per-user diff report comes first. **This is worth understanding as a design-system principle rather than an exception: a label is a claim about what the system does, and shipping a label the system cannot honour is a defect whatever it looks like.**

**What the rename costs in layout, which is the part a token file cannot absorb.** "Workspace" is shorter than "Department" and "Workspace Admin" is shorter than "Department Admin", so nothing overflows in English — but "Platform Operator" is materially longer than "root", and it lands in the avatar menu, in every audit row, in approval assignee chips and in table columns sized for a four-character string. Three obligations follow: size nav and chip components for the *longest* term in the vocabulary rather than the current one; re-run the visual-regression suite of §7.1 after the JSON value edit, because a translation change is a layout change; and validate at the widest locale, not only at `en-US`, since 58 other locales regenerate from these values and German and Finnish compound forms are the ones that break first.

**Where the glossary lives.** In the design system, versioned with the token package, as the single source both products' copy is written against. Not in a wiki, and not in whichever screen shipped first — that is precisely how two products end up calling one object two names, which is the problem this whole document exists to prevent.

---

## Decisions required

1. **Obtain the real PwC Brand manual, or accept that we ship on inference.** Clear space, minimum sizes, permitted lockups, co-branding, forbidden usages, official colour names, any dark palette and any web/UI component guidance are all currently unknown. *Owner: PwC Brand liaison. Needed before the token file is frozen.*
2. **Rule on the primary orange.** `#D04A02` (theme file, 4.50:1 on white — the only AA-compliant option) versus `#FD5108` (logo swoosh) versus `#F05422` (Global publications). Recommendation: `#D04A02` primary, `#FD5108` locked to the logo, `#F05422` as data-viz series 1, `#B03E02` for links and small text. *Owner: PwC Brand. This propagates to every button, link, focus ring and chart in both products.*
3. **Resolve the Helvetica Neue LT Pro / ITC Charter webfont licence.** If it does not exist, confirm that Arial — which PwC's own Office theme specifies — is acceptable for a customer-facing product. *Owner: PwC procurement / Brand. Gates the entire type layer.*
4. **Rule on the serif display face in-product.** Charter everywhere as in print, or Charter for marketing and login only with Helvetica Neue doing all in-app typography? Recommendation: the latter. *Owner: design lead.*
5. **Ratify or replace the placeholder status palette.** Success `#1F7A6C` and info `#5B6472` are outside the brand accents by design, because PwC's accents contain no green and no blue. Danger stays `#E0301E`. *Owner: PwC Brand, as an addition rather than a contradiction.*
6. **Rule on the stage colours Doc 16 requires.** Doc 16 line 43 mandates "Test amber, Prod deep blue" and PwC has no blue. Either sanction a functional navy or change Doc 16. *Owner: PwC Brand + Helix product.*
7. **Approve or reject the derived dark palette.** No PwC dark palette exists; AgentCore ships a working one with 424 `dark:` usages that users rely on. Recommendation: ship the derived palette clearly labelled unratified, keeping AgentCore's `.dark` structure intact so a rejection is a value change. *Owner: PwC Brand.*
8. **Rule on `html { font-size: 14.5px }`.** Either the shared scale is px-only (recommended, and what the token file does), or AgentCore normalises to 16px and absorbs a global density change. Leaving it implicit silently defeats the shared design system. *Owner: engineering lead.*
9. **~~Decide the shared-component fork.~~ RULED — ratify it.** 07 §7.4 rules **extraction**: `@pwc/ui` is lifted out of AgentCore and both products import it, because the sole argument for copy-and-converge was a constraint that no longer exists and the drift it guarantees is the exact thing the client is paying to prevent. The former recommendation in §10 is withdrawn. What remains to be ratified is the funding of its two preconditions: a Storybook with a story for each of the 39 components (there are **zero** today), and the npm workspace that does not yet exist. *Owner: architect. Sequenced at 07's Gate 2 — mechanical, zero behaviour change, proven by zero screenshot diffs.*
10. **Confirm the Helix frontend stack.** React 18 + Vite + shadcn/Radix + Tailwind, matching AgentCore. The docs name nothing, so this is a free decision that should be recorded rather than defaulted into. *Owner: architect.*
11. **Approve the exclusion list as policy.** The 14 `--datatype-*` pairs, 80 `--jse-*` tokens, 5 `--node-*`/canvas tokens, 5 `--status-*` and 5 `--note-*` are functional colour and out of scope, and the visual-regression suite gates every restyle PR. *Owner: whoever owns AgentCore visual QA.*
12. **Rule on the MiCore / Motherson brand position.** PwC theming requires replacing `<title>MiCore</title>`, two logo SVGs, two `motherson.com` links and the support address. Who owns those marks, and is removal permitted? *Owner: the client's commercial owner. This gates requirement 6 and is not an engineering decision.*
13. **Decide the co-branding lockup for the common login** — PwC alone, or PwC plus product name. *Owner: PwC Brand.*
14. **Own and pin the token package.** Semver, an owner, and an exact version pin in AgentCore, so a Helix brand tweak cannot restyle AgentCore without an AgentCore pull request. *Owner: architect. Directly serves requirement 5.*
15. **Fund the workstream.** `Overall_Project_Dev_Plan.xlsx` contains zero occurrences of PwC, brand, theme, design system or frontend; the only frontend statement in the entire workbook is a cell comment on `D16` reading *"Frontend and backend are combined into one full-stack scope … per current AI-assisted (vibe-coding) development approach."* The design system, the AgentCore restyle, the common login and the product picker have **no line item, no owner and no engineer-day** in the plan of record — and the surfaces added by 07 (the shell, the shared administration screens, `@pwc/ui`, Storybook, the degraded-state visual language) are not in it either. The client has set the timeline aside and asked for the best product, so this should be presented as **dependency order and effort, not as a date**: step 0 and the visual-regression baseline gate everything; the extraction gates the shared screens; the restyle is deliberately last. *Owner: delivery lead.*
16. **Ratify the rendering strategy for shared screens.** Shared build-time React packages — five of them — with `/platform` as a route subtree spliced into the host router, `/ops` as the one genuinely separate app, and module federation and iframes both rejected on named failure modes (§10.2). This is 07's ruling; it needs ratifying here because it determines whether one design system is enforceable at all. *Owner: architect.*
17. **Correct `--chrome-height` to 48px, and change Doc 16.** The shipped header is `h-[48px]`; Doc 16 line 40's 56px is the only measurement in 115 KB of UX strategy and it is wrong. The token file is already corrected (§4). *Owner: Helix product owner, who owns Doc 16.*
18. **Commission the degraded-state visual language.** Staleness indicator, disabled-because-degraded distinguished from disabled-because-unauthorised, and a typed-error presentation carrying `reason_code` and `correlation_id`. Neither product has any of this today and 07 §9 makes all three reachable in normal operation. This is new design work, not a restyle. *Owner: design lead + architect.*
19. **Own the glossary.** The §12 vocabulary — Workspace, Workspace Admin, Connections, Agent Runtime, Platform Operator — ships as a versioned artefact alongside the token package, and Creator/Consumer stays blocked until 07's D24 rules on `business_user`. *Owner: product owner, jointly across both products.*

## Open questions

- **Can we obtain the PwC wordmark as SVG, and a knockout/white variant?** Only a 512 × 256 PNG exists on disk, and the file named `pwc-com-logo-dark.png` is byte-identical to the light one. Vector is required for any hero or print use; a knockout lockup is required for AgentCore's dark theme. **Unknown — must be obtained from PwC Brand.**
- **Is there a PwC digital design system already in existence inside the firm** — Figma library, web component set, published token file? None is on this machine. If one exists, everything in §4 is a fallback rather than a proposal. **Unknown — must be obtained from PwC Brand.**
- **How literally do we apply zero radius and zero shadow?** PwC print has neither. Applying them literally strips the depth cues that separate AgentCore's 17 Radix overlay components from the page. The proposal is 2px radius, border-based elevation, and real shadow reserved for overlays only — documented in the token file as an explicit exception so it does not read as a brand violation. **Needs sign-off from whoever owns visual QA.**
- **Should Helix's own product mark be redrawn in the PwC palette,** and does a PwC sub-product get its own mark at all under PwC brand architecture rules? `newlogo.png` currently samples as deep blue `#063271`. **Unknown — brand-architecture question.**
- **Does AgentCore keep dark mode after the restyle?** PwC guidance is typically light-first and no dark palette exists, but `index.html` currently ships `class="dark"` by default. Dropping it is a user-facing regression; keeping it means shipping an unratified palette. **Unresolved** — and now larger than it was, because under one origin (§11.1) the theme preference is shared, so the answer must hold for Helix too. 07 carries the same question in its own open list.
- **Does Helix need dark mode at all, and does the answer have to match AgentCore's?** One origin means one `localStorage` and one `class="dark"` on one document. A Helix that ships light-only while AgentCore defaults to dark produces a visible flash and a broken switch at the product boundary. Either both products support both themes, or the shell owns the theme and forces one. **Unresolved — this is a consequence of the shell ruling and did not exist before it.**
- **What is the accessibility floor the product commits to** — WCAG 2.1 AA, or AA plus a non-colour-signal rule? The `#D04A02` margin on white is 0.004 above the AA threshold, which makes the answer to this question load-bearing rather than academic. **Unknown — no source states a target.**
- **Are internationalisation and right-to-left in scope?** AgentCore ships 59 locale folders under `src/i18n/locales/` (verified) and 37 en-US keys mention AgentCore or MiCore. The Helix docs are silent, and the plan of record has no line item. **Unknown** — and now load-bearing rather than academic, because §12's rename is executed *through* that i18n layer and the shared screens of §11.2 render inside both products. If Helix ships without i18n, the shell renders a translated AgentCore beside an untranslated Helix on one screen.
- **Who authors the missing design documentation?** There is no `16b_Design_System.md` in the helixdocx pack and no plan line item for one. Without it the token package *is* the specification, which is workable but leaves the grid, motion, iconography and component behaviour undocumented. **Unassigned.**
- ~~**Does the common login live in a third standalone application,** or does AgentCore's `LoginPage` become the shared one?~~ **ANSWERED by 07 §7.1: neither.** There is a shell, `@pwc/shell`, mounted at `/` on one origin, with `/agentcore`, `/helix`, `/platform` and `/ops` beneath it. AgentCore's `LoginPage` is not refactored into the shared one; it stays reachable at `/agentcore/login` and is retained **permanently**, because 07 §9 requires a non-deprecated local break-glass authentication path in each product for the case where the control plane is unreachable. See §11.1.
- **Which login does a user see by default, and how is the break-glass path presented?** Answering the question above opens a smaller one this document cannot close: the shell login and the retained `/agentcore/login` are two doors to one product, and the second must be discoverable enough for an operator in an incident and obscure enough not to be used by habit. That is a design decision with a security consequence and it has no owner yet. **Unresolved.**
- **What is AgentCore's iconography set of record?** It ships `lucide-react` 0.503, `@tabler/icons-react` and `react-icons` simultaneously. PwC print iconography is monoline outline, orange, geometric, unfilled, roughly 48–56 pt square. Matching that with three icon libraries in play is not possible without a ruling. **Unresolved.**
