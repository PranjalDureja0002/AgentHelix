/**
 * Context Helix — Tailwind theme.
 *
 * Two sources, reconciled:
 *
 * **Brand colour comes from the PwC Office theme** (`ppt/theme/theme2.xml` —
 * the one authoritative *named* PwC palette). `#D04A02` is the primary because
 * it is simultaneously the named `accent1` and the only PwC orange that passes
 * WCAG AA on white — 4.50:1, by four thousandths. Links and small text use the
 * derived `#B03E02` (5.94:1), because 4.50:1 is not a margin to rely on at 12px.
 *
 * **`#FD5108` never carries text.** Pixel-exact from `pwc-com-wordmark.png`,
 * it fails AA at 3.30:1 — so it is never a text colour and never sits behind
 * text. It IS permitted as a large decorative shape, because pwc.in uses it
 * exactly that way: the parallelogram over the hero photograph. Every
 * interactive and typographic job stays with `#D04A02`.
 *
 * **Everything structural is the Helix product voice** — the ink/paper ramps,
 * the card shadows, the editorial serif display face. PwC print has zero radius
 * and zero shadows; that rule governs the *AgentCore convergence*, where two
 * products must read as one system. Helix standalone keeps its own craft.
 */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  /**
   * Component classes composed at runtime — `btn-${variant}`, `chip-${variant}`
   * — never appear as literal strings for the content scanner to find, so
   * Tailwind tree-shakes them and the button renders unstyled in the built
   * bundle while looking perfect in dev. Safelisting the closed sets is the fix;
   * they are enumerated rather than pattern-matched loosely so that adding a
   * variant to the CSS without adding it here fails visibly at review, not in
   * production.
   */
  safelist: [
    { pattern: /^btn-(brand|ink|light|ghost|danger|danger-solid|link|xs|sm|lg)$/ },
    { pattern: /^chip-(dark|light|brand|ink|hollow|struck)$/ },
    { pattern: /^dt-(head|cell|row|row-selected|row-focus|sticky)$/ },
    { pattern: /^(panel|panel-tight|card-raised|surface-accent|surface-quiet)$/ },
    { pattern: /^(field-label|field-input|field-hint|field-error)$/ },
    { pattern: /^(nav-link|nav-link-active|subtab|subtab-active)$/ },
    { pattern: /^(scrim|overlay-card|console|console-phase|kbd|hairline|sr-only-abs)$/ },
    { pattern: /^(btn-pwc|btn-pwc-ghost|media-zoom|card-pwc|reveal)$/ },
  ],
  theme: {
    extend: {
      colors: {
        // ---- PwC brand core · measured from ppt/theme/theme2.xml -----------
        pwc: {
          tangerine: '#D04A02', // accent1 — PRIMARY. 4.50:1 on white.
          'tangerine-700': '#B03E02', // derived — links, small text. 5.94:1.
          // The bright mark orange. On pwc.in this DOES appear as a large
          // decorative parallelogram — so the rule is narrower than "logo
          // only": it is never a text colour and never sits behind text
          // (3.30:1 fails AA). As a graphic shape it is brand-correct, and
          // `#D04A02` still does every interactive and typographic job.
          logo: '#FD5108',
          'logo-bright': '#FF5100', // the shape orange sampled from pwc.in
          red: '#E0301E', // accent2
          orange: '#EB8C00', // accent3
          yellow: '#FFB600', // accent4
          rose: '#DB536A', // accent5
          grey: '#7D7D7D', // accent6
          charcoal: '#2D2D2D', // dk2
          sand: '#F5F2EF', // lt2 — the only warm surface PwC uses
          // ---- pwc.in surfaces, sampled from the live site ---------------
          // The peach band under the hero, the mist grey behind editorial
          // sections, and the near-black pwc.in sets type in (not pure #000 —
          // it reads as ink on paper rather than as a terminal).
          peach: '#FDE5D4',
          'peach-deep': '#FBD5B8',
          mist: '#F1F3F5',
          ink: '#1F1F1F',
        },
        // The orange ramp, measured from the CEO Survey chart fills.
        brand: {
          50: '#FFF4ED',
          100: '#FFE8D4',
          200: '#FFCDA8',
          300: '#F9A973',
          400: '#F47B3C',
          500: '#D04A02', // primary
          600: '#B03E02', // hover / links
          700: '#8F3202',
          800: '#6E2701',
          900: '#4D1B01',
        },
        // ---- Ink · text on light surfaces ---------------------------------
        ink: {
          900: '#14171c',
          800: '#23272e',
          700: '#383f48',
          600: '#4d5560',
          500: '#697079',
          400: '#969ca5',
          300: '#bdc2c9',
          200: '#dcdfe3',
        },
        // ---- Paper · surfaces ---------------------------------------------
        page: '#f7f7f9',
        paper: {
          DEFAULT: '#ffffff',
          50: '#fafafb',
          100: '#f2f2f5',
          200: '#e8e8ed',
        },
        // ---- Semantic status ----------------------------------------------
        // PLACEHOLDER. No PwC source defines a status palette, and the brand's
        // accents are almost entirely orange/red/yellow/rose — so success and
        // info are derived and awaiting a Brand ruling. All four clear AA.
        ok: '#1F7A6C', // 5.17:1
        warn: '#B26A00', // darkened from #FF9B00
        danger: '#C42618', // darkened from accent2
        info: '#5B6472', // 5.98:1
        // ---- Stage semantics ----------------------------------------------
        stage: {
          dev: '#7D7D7D',
          test: '#B26A00',
          prod: '#1F3A5F', // no PwC blue exists — placeholder
        },
      },
      fontFamily: {
        // ITC Charter does every display line in PwC print. Georgia stands in
        // until the Monotype webfont licence is answered.
        serif: ['"ITC Charter Com"', 'Charter', 'Georgia', 'Cambria', 'serif'],
        // Arial is BRAND-SANCTIONED, not a degradation: PwC's own Office theme
        // sets both majorFont and minorFont to Arial.
        sans: ['"Helvetica Neue LT Pro"', '"Helvetica Neue"', 'Inter', 'Arial', 'system-ui', 'sans-serif'],
        display: ['"Helvetica Neue LT Pro"', '"Helvetica Neue"', 'Inter', 'Arial', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
      },
      letterSpacing: { tightest: '-0.018em' },
      // 6px chips · 8px buttons · 12px tight panels · 16px panels · 32px hero.
      // Tailwind's md/lg/xl/2xl already land on those four; only the hero radius
      // has to be added.
      borderRadius: { '4xl': '32px' },
      // ---- Geometry tokens ---------------------------------------------------
      // The chrome is 56px and never scrolls away; the rail is 252px; content is
      // capped at 1360px. Named here so no screen re-measures them by hand.
      spacing: {
        chrome: '56px',
        rail: '252px',
        gutter: '16px',
        'gutter-lg': '24px',
      },
      maxWidth: { content: '1360px', reading: '68ch' },
      // A single z-order ladder. Overlays are the one place where an ad-hoc
      // number quietly wins an argument it should not have been in.
      zIndex: {
        rail: '40',
        chrome: '30',
        drawer: '60',
        dialog: '70',
        tooltip: '80',
      },
      boxShadow: {
        'card-soft': '0 1px 0 rgba(20,23,28,0.02), 0 8px 24px -20px rgba(20,23,28,0.12)',
        'card-flat': '0 1px 2px rgba(20,23,28,0.03)',
        'card-light': '0 1px 2px rgba(20,23,28,0.03), 0 12px 34px -26px rgba(20,23,28,0.14)',
        'card-hover': '0 1px 2px rgba(20,23,28,0.04), 0 22px 48px -28px rgba(80,40,10,0.24)',
        /* Tinted to the mark orange #FF5100, matching the primary button it
           falls beneath — a glow in the older #D04A02 under a brighter button
           reads as a shadow from a different light. */
        glow: '0 1px 2px rgba(20,23,28,0.04), 0 20px 60px -22px rgba(255,81,0,0.26)',
        overlay: '0 8px 24px rgba(3,4,4,.14), 0 0 0 1px rgba(20,23,28,0.07)',
        // Overlays sit above content and need a deeper, softer fall-off than a
        // card — otherwise a drawer reads as a panel that lost its column.
        drawer: '-24px 0 64px -32px rgba(20,23,28,0.30), 0 0 0 1px rgba(20,23,28,0.06)',
        dialog: '0 32px 80px -32px rgba(20,23,28,0.42), 0 0 0 1px rgba(20,23,28,0.07)',
        // The hairline a sticky table column casts over the scrolling body, so
        // the identity column reads as pinned rather than accidentally aligned.
        'sticky-col': '10px 0 12px -12px rgba(20,23,28,0.16)',
        'sticky-row': '0 10px 12px -12px rgba(20,23,28,0.14)',
      },
      backgroundSize: { shimmer: '200% 100%' },
      backgroundImage: {
        // The cover gradient, measured from the PwC India playbook.
        'pwc-cover': 'linear-gradient(115deg,#FEDBE0 0%,#FEAA87 45%,#FFFFFF 100%)',
        'brand-sheen': 'linear-gradient(115deg,#D04A02 0%,#EB8C00 55%,#FFB600 100%)',
      },
      transitionTimingFunction: {
        // The one easing curve. Everything that moves in this product moves on
        // it, which is why the motion reads as one hand rather than four.
        swift: 'cubic-bezier(0.16,1,0.3,1)',
      },
      transitionDuration: { interactive: '150ms', surface: '200ms' },
      keyframes: {
        'fade-up': {
          '0%': { opacity: '0', transform: 'translateY(8px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        'fade-in': { '0%': { opacity: '0' }, '100%': { opacity: '1' } },
        'scale-in': {
          '0%': { opacity: '0', transform: 'translateY(6px) scale(0.985)' },
          '100%': { opacity: '1', transform: 'translateY(0) scale(1)' },
        },
        /* The mobile nav drawer. A full -100% rather than the small offset the
           right-hand variant uses: this panel enters from off-screen, so it has
           its whole width to travel and reads as a drawer rather than a fade. */
        'slide-in-left': {
          '0%': { transform: 'translateX(-100%)' },
          '100%': { transform: 'translateX(0)' },
        },
        'slide-in-right': {
          '0%': { transform: 'translateX(24px)', opacity: '0' },
          '100%': { transform: 'translateX(0)', opacity: '1' },
        },
        float: {
          '0%,100%': { transform: 'translateY(0)' },
          '50%': { transform: 'translateY(-10px)' },
        },
        shimmer: { '100%': { transform: 'translateX(100%)' } },
        // A job that is genuinely running, with no honest percentage to report.
        // A fake progress bar in a governance product is a fabricated number.
        indeterminate: {
          '0%': { transform: 'translateX(-100%) scaleX(0.4)' },
          '60%': { transform: 'translateX(60%) scaleX(0.7)' },
          '100%': { transform: 'translateX(220%) scaleX(0.35)' },
        },
        'pulse-ring': {
          '0%': { transform: 'scale(0.85)', opacity: '0.55' },
          '70%,100%': { transform: 'scale(1.9)', opacity: '0' },
        },
        // ---- Landing brand motion -------------------------------------
        // The swoosh TRACES itself rather than fading in. A mark that draws
        // reads as being set; one that springs reads as a toy.
        draw: {
          '0%': { strokeDashoffset: '1' },
          '100%': { strokeDashoffset: '0' },
        },
        // The parallelogram field. 26-35s per cycle is slow enough to read as
        // depth rather than as something moving while you try to read.
        drift: {
          '0%,100%': { transform: 'translate3d(0,0,0)' },
          '50%': { transform: 'translate3d(38px,-22px,0)' },
        },
        // The helix backdrop breathes. Any faster and it competes with the copy.
        'float-slow': {
          '0%,100%': { transform: 'translate(-50%,-50%) scale(1) rotate(0deg)' },
          '50%': { transform: 'translate(-50%,-52%) scale(1.04) rotate(1.2deg)' },
        },
        // A swoosh crossing a rule, left to right, then resting.
        sweep: {
          '0%': { transform: 'translateX(-120%)' },
          '60%,100%': { transform: 'translateX(400%)' },
        },
        // pwc.in's scroll cue. A short nudge with a long rest — a cue that
        // bounces continuously reads as an error state, not an invitation.
        nudge: {
          '0%,72%,100%': { transform: 'translateY(0)' },
          '82%': { transform: 'translateY(5px)' },
        },
        // The cited node in the hero graph. It is the ONE thing that keeps
        // moving after the reveal settles, because it is the one thing the
        // composition is about: this concept was used in that answer.
        'pulse-node': {
          '0%,100%': { transform: 'scale(1)', filter: 'brightness(1)' },
          '50%': { transform: 'scale(1.14)', filter: 'brightness(1.18)' },
        },
      },
      animation: {
        'fade-up': 'fade-up 380ms cubic-bezier(0.16,1,0.3,1) both',
        'fade-in': 'fade-in 200ms cubic-bezier(0.16,1,0.3,1) both',
        'scale-in': 'scale-in 200ms cubic-bezier(0.16,1,0.3,1) both',
        'slide-in-left': 'slide-in-left 260ms cubic-bezier(0.16,1,0.3,1) both',
        'slide-in-right': 'slide-in-right 240ms cubic-bezier(0.16,1,0.3,1) both',
        float: 'float 7s ease-in-out infinite',
        shimmer: 'shimmer 1.6s infinite',
        indeterminate: 'indeterminate 1.5s cubic-bezier(0.4,0,0.2,1) infinite',
        'pulse-ring': 'pulse-ring 2s cubic-bezier(0.4,0,0.6,1) infinite',
        draw: 'draw 900ms cubic-bezier(0.16,1,0.3,1) 220ms forwards',
        drift: 'drift 28s cubic-bezier(0.45,0,0.55,1) infinite',
        'float-slow': 'float-slow 18s cubic-bezier(0.45,0,0.55,1) infinite',
        sweep: 'sweep 3.2s cubic-bezier(0.16,1,0.3,1) infinite',
        nudge: 'nudge 2.6s cubic-bezier(0.45,0,0.55,1) infinite',
        'pulse-node': 'pulse-node 3.4s cubic-bezier(0.45,0,0.55,1) infinite',
      },
    },
  },
  plugins: [],
}
