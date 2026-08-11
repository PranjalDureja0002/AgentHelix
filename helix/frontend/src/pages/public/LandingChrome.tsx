import { Link } from 'react-router-dom'
import { ArrowDown, ChevronDown, MapPin, Search } from 'lucide-react'
import { ASSETS } from '../../assets'
import { cx } from '../../components/ui'

/**
 * The landing chrome, in the pwc.in idiom.
 *
 * pwc.in is a **light** property, and that is the whole character of it: white
 * paper, near-black serif display type set very large, one warm peach band, and
 * the orange used almost exclusively as *geometry* rather than as colour on
 * text. The previous dark treatment read as a generic enterprise SaaS page with
 * an orange accent; this reads as PwC because the surface itself is the brand.
 *
 * Three rules carried from the live site:
 *
 * · **The masthead is white and quiet.** Logo left, links centred, territory
 *   and search right. No dark bar, no heavy shadow — a hairline and nothing more.
 * · **Display type is serif and enormous.** 56–76px, near-black, tight leading.
 *   pwc.in never sets a headline in the sans face.
 * · **The orange is geometry, never type.** `#FF5100` draws the swoosh, the
 *   nav underline and the drifting blades — it carries no text anywhere,
 *   because at 3.30:1 it cannot. Every button and link uses `#D04A02`
 *   (4.50:1), which reads as the same orange and is legible.
 */

// ---------------------------------------------------------------------------
/**
 * The publishing strip above the masthead.
 *
 * A light GREY strip, not white and not black. White made it disappear into
 * the masthead below, so the two read as one over-tall header; black is the
 * single fastest way to stop looking like pwc.in, which has no dark chrome
 * above the fold at all. Grey separates the publishing line from the
 * navigation without introducing a second surface colour to the page.
 */
export function UtilityBar() {
  return (
    <div className="border-b border-ink-900/[0.07] bg-pwc-mist">
      <div className="mx-auto flex h-9 max-w-[1440px] items-center gap-3 px-6 text-[11px] text-ink-600 lg:px-10">
        <span className="font-medium text-pwc-ink">PwC India Products &amp; Technology</span>
        <span className="hidden h-3 w-px bg-ink-900/10 sm:block" />
        <span className="hidden sm:block">AgentHelix Enterprise AI Suite</span>
        <a
          href="#trust"
          className="ml-auto hidden transition-colors hover:text-brand-600 sm:block"
        >
          Trust &amp; Governance
        </a>
      </div>
    </div>
  )
}

// ---------------------------------------------------------------------------
/**
 * The masthead lockup.
 *
 * The wordmark is the supplied asset, used whole. Nothing is drawn over it and
 * no part of it is reconstructed — the swoosh is already in the file, and the
 * only thing a hand-drawn copy can do is disagree with the original.
 */
export function BrandLockup() {
  return (
    <Link to="/" className="group flex shrink-0 items-center gap-3.5">
      {/* The wordmark asset, and nothing drawn over it.
          A second swoosh used to be redrawn here as an animated SVG. The
          official wordmark ALREADY CARRIES the swoosh, so that painted a
          duplicate on top of the real one — and because the redraw was a
          straight polyline where the mark is a curve, the two never aligned.
          It read as a stray line struck through the top of the logo.
          A brand mark is not a thing to re-draw parts of by hand. */}
      <img
        src={ASSETS.pwcWordmark.src}
        alt="PwC"
        className="h-[26px] w-auto shrink-0 object-contain transition-transform duration-500 ease-swift group-hover:scale-[1.04]"
      />

      <span className="flex flex-col border-l border-ink-900/[0.12] pl-3.5 leading-none">
        <span className="font-serif text-[17px] font-bold tracking-tight text-pwc-ink">
          AgentHelix
        </span>
        <span className="mt-[3px] text-[9px] font-semibold uppercase tracking-[0.16em] text-brand-600">
          Context &amp; Agent Fabric
        </span>
      </span>
    </Link>
  )
}

// ---------------------------------------------------------------------------
export function LandingNav({ links }: { links: { label: string; href: string }[] }) {
  return (
    <header className="sticky top-0 z-50 border-b border-ink-900/[0.07] bg-white/95 backdrop-blur-xl">
      <div className="mx-auto flex h-[68px] max-w-[1400px] items-center gap-8 px-6 lg:px-10">
        <BrandLockup />

        {/* Centred, exactly as pwc.in sets it. */}
        <nav className="hidden flex-1 items-center justify-center gap-9 text-[14px] text-pwc-ink lg:flex">
          {links.map((n) => (
            <a
              key={n.label}
              href={n.href}
              className="group relative py-1 transition-colors hover:text-brand-600"
            >
              {n.label}
              <span
                aria-hidden
                className="absolute -bottom-0.5 left-0 h-[2.5px] w-0 bg-pwc-logo-bright transition-[width] duration-300 ease-swift group-hover:w-full"
                style={{ clipPath: 'polygon(14% 0%, 100% 0%, 86% 100%, 0% 100%)' }}
              />
            </a>
          ))}
        </nav>

        <div className="ml-auto flex items-center gap-5 lg:ml-0">
          <span className="hidden items-center gap-1.5 text-[13.5px] text-pwc-ink sm:flex">
            <MapPin size={14} className="text-ink-500" />
            India
            <ChevronDown size={13} className="text-ink-400" />
          </span>
          <button className="hidden items-center gap-1.5 text-[13.5px] text-pwc-ink transition-colors hover:text-brand-600 sm:flex">
            <Search size={15} />
            Search
          </button>
          <Link
            to="/signin"
            className="bg-pwc-logo-bright px-5 py-2.5 text-[12px] font-semibold text-white transition-colors duration-200 ease-swift hover:bg-brand-500"
          >
            Launch Studio
          </Link>
        </div>
      </div>
    </header>
  )
}

// ---------------------------------------------------------------------------
/** pwc.in's scroll cue: the word, then a thin orange arrow that nudges. */
export function ScrollCue({ href }: { href: string }) {
  return (
    <a href={href} className="group inline-flex flex-col gap-2 text-[13px] text-ink-500">
      Scroll
      <ArrowDown
        size={18}
        className="animate-nudge text-pwc-logo-bright transition-transform duration-300 group-hover:translate-y-1"
      />
    </a>
  )
}

// ---------------------------------------------------------------------------
/**
 * The helix backdrop — the "filling down screen" band, on a light surface.
 *
 * On light, the artwork cannot simply be dropped to low opacity: it greys out
 * and reads as a smudge. So it is tinted to the brand orange with a CSS filter
 * and kept faint, which keeps it reading as brand geometry rather than as a
 * washed-out photograph.
 *
 * It drifts on an 18-second cycle — a transform animation, not a scroll
 * listener, so it costs nothing on the main thread and cannot jank.
 * `prefers-reduced-motion` neutralises it along with everything else.
 */
export function HelixBackdrop({
  className,
  opacity = 0.2,
}: {
  className?: string
  opacity?: number
}) {
  return (
    <div
      aria-hidden
      className={cx('pointer-events-none absolute inset-0 overflow-hidden', className)}
    >
      <img
        src={ASSETS.helixArt.src}
        alt=""
        className="absolute left-1/2 top-1/2 w-[min(1400px,145%)] max-w-none -translate-x-1/2 -translate-y-1/2 animate-float-slow object-contain"
        style={{
          opacity,
          // Sepia first gives the tint something warm to rotate. Without it a
          // near-greyscale source stays grey whatever the hue-rotate does.
          filter: 'sepia(1) saturate(3.2) hue-rotate(-14deg)',
        }}
      />
    </div>
  )
}

// ---------------------------------------------------------------------------
/**
 * The parallelogram field — a slow-drifting backdrop of blades.
 *
 * Very faint on light surfaces. At 26–35 seconds per cycle it reads as depth
 * rather than as motion, which is the only way a moving background is
 * acceptable behind copy somebody is trying to read.
 */
export function ParallelogramField({ className }: { className?: string }) {
  const blades = [
    { top: '10%', left: '3%', w: 240, o: 0.1, d: '0s', dur: '26s' },
    { top: '58%', left: '16%', w: 170, o: 0.07, d: '-6s', dur: '32s' },
    { top: '26%', left: '66%', w: 300, o: 0.08, d: '-12s', dur: '28s' },
    { top: '74%', left: '78%', w: 200, o: 0.06, d: '-3s', dur: '35s' },
  ]
  return (
    <div
      aria-hidden
      className={cx('pointer-events-none absolute inset-0 overflow-hidden', className)}
    >
      {blades.map((b, i) => (
        <span
          key={i}
          className="absolute block animate-drift bg-pwc-logo-bright"
          style={{
            top: b.top,
            left: b.left,
            width: b.w,
            height: 9,
            opacity: b.o,
            animationDelay: b.d,
            animationDuration: b.dur,
            clipPath: 'polygon(20% 0%, 100% 0%, 80% 100%, 0% 100%)',
          }}
        />
      ))}
    </div>
  )
}

// ---------------------------------------------------------------------------
/** A thin animated rule that reads as the swoosh crossing the page. */
export function SwooshRule({ className }: { className?: string }) {
  return (
    <div aria-hidden className={cx('relative h-[3px] w-full overflow-hidden', className)}>
      <div
        className="absolute inset-y-0 left-0 w-1/3 animate-sweep bg-gradient-to-r from-transparent via-pwc-logo-bright to-transparent"
        style={{ clipPath: 'polygon(12% 0%, 100% 0%, 88% 100%, 0% 100%)' }}
      />
    </div>
  )
}
