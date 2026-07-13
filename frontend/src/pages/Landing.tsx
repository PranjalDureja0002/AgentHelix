import { useState, type ReactNode } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import {
  ArrowRight,
  BadgeCheck,
  BarChart3,
  Bot,
  Boxes,
  Calendar,
  Cable,
  Check,
  CheckCircle2,
  ChevronDown,
  Database,
  GitBranch,
  Layers,
  Lock,
  MessageSquare,
  Radio,
  Share2,
  ShieldCheck,
  Sparkles,
  Upload,
} from 'lucide-react'
import { Logo } from '../components/Logo'
import { LoginModal } from '../components/LoginModal'
import heroImg from '../pwc-assets/helix_new.png'
import artConnect from '../pwc-assets/newUI_1.png'
import artCompile from '../pwc-assets/newUI_3.png'
import artServe from '../pwc-assets/newUI_9.png'
import brandLockup from '../pwc-assets/newlogo.png'
import pwcWordmark from '../pwc-assets/pwc-com-wordmark.png'

const GRAD = 'linear-gradient(115deg,#2f6dff 0%,#5a63e6 48%,#7c5cdb 100%)'

const NAV = [
  { label: 'Platform', href: '#platform' },
  { label: 'Capabilities', href: '#capabilities' },
  { label: 'How it works', href: '#how' },
  { label: 'Resources', href: '#capabilities', chevron: true },
  { label: 'About us', href: '#platform' },
]

const TRUST = [
  { icon: <ShieldCheck size={15} />, title: 'Context-native', sub: 'Built on open standards' },
  { icon: <Lock size={15} />, title: 'Enterprise-grade', sub: 'RBAC + Anti-Pattern Shield' },
  { icon: <Radio size={15} />, title: 'Real-time ready', sub: 'Live via CDC + voice' },
  { icon: <GitBranch size={15} />, title: 'Developer friendly', sub: 'Git-backed, API-first' },
]

// twinkling starfield scattered across the hero (weighted to the sides)
const SPK: Record<string, string> = { w: 'rgba(255,255,255,0.95)', v: 'rgba(167,139,250,0.92)', p: 'rgba(233,169,212,0.92)' }
const SPARKLES: { t: string; l: string; s: number; d: number; y: number; c: string }[] = [
  { t: '6%', l: '10%', s: 3, d: 4.2, y: 0, c: 'v' }, { t: '14%', l: '4%', s: 2, d: 3.6, y: 1.2, c: 'w' },
  { t: '22%', l: '16%', s: 3.5, d: 5, y: 0.4, c: 'p' }, { t: '31%', l: '7%', s: 2, d: 4, y: 2, c: 'w' },
  { t: '44%', l: '3%', s: 3, d: 4.6, y: 0.8, c: 'v' }, { t: '58%', l: '9%', s: 2.5, d: 3.8, y: 1.6, c: 'w' },
  { t: '70%', l: '5%', s: 3, d: 5.2, y: 0.2, c: 'v' }, { t: '82%', l: '14%', s: 2, d: 4, y: 2.4, c: 'w' },
  { t: '9%', l: '88%', s: 3, d: 4.4, y: 0.6, c: 'p' }, { t: '18%', l: '95%', s: 2.5, d: 3.6, y: 1.8, c: 'w' },
  { t: '27%', l: '84%', s: 3.5, d: 5, y: 0.3, c: 'v' }, { t: '38%', l: '93%', s: 2, d: 4.2, y: 1.2, c: 'w' },
  { t: '50%', l: '97%', s: 3, d: 4.8, y: 0.9, c: 'p' }, { t: '62%', l: '90%', s: 2.5, d: 3.8, y: 2, c: 'w' },
  { t: '74%', l: '95%', s: 3, d: 5.2, y: 0.5, c: 'v' }, { t: '86%', l: '86%', s: 2, d: 4, y: 1.5, c: 'w' },
  { t: '4%', l: '30%', s: 2, d: 4.4, y: 1, c: 'w' }, { t: '5%', l: '68%', s: 2.5, d: 3.6, y: 2.2, c: 'v' },
  { t: '49%', l: '46%', s: 2, d: 5, y: 0.7, c: 'w' }, { t: '56%', l: '61%', s: 2.5, d: 4.2, y: 1.4, c: 'w' },
  { t: '66%', l: '38%', s: 3, d: 4.6, y: 0.3, c: 'v' }, { t: '78%', l: '55%', s: 2, d: 3.8, y: 1.9, c: 'w' },
  { t: '90%', l: '30%', s: 2.5, d: 5, y: 0.6, c: 'w' }, { t: '88%', l: '66%', s: 3, d: 4.4, y: 1.1, c: 'p' },
  { t: '34%', l: '76%', s: 2, d: 4, y: 2, c: 'w' }, { t: '20%', l: '72%', s: 2.5, d: 4.8, y: 0.4, c: 'w' },
  { t: '12%', l: '22%', s: 2.5, d: 4.2, y: 1.7, c: 'w' }, { t: '40%', l: '25%', s: 2, d: 3.6, y: 0.9, c: 'v' },
]
function SparkleField() {
  return (
    <div className="pointer-events-none absolute inset-0 overflow-hidden">
      {SPARKLES.map((s, i) => (
        <span key={i} className="absolute animate-twinkle rounded-full"
          style={{ top: s.t, left: s.l, width: s.s, height: s.s, background: SPK[s.c],
            boxShadow: `0 0 ${s.s * 2.6}px ${s.s * 0.6}px ${SPK[s.c]}`,
            animationDuration: `${s.d}s`, animationDelay: `${s.y}s` }} />
      ))}
    </div>
  )
}

// flowing "silk" curves — a fan of soft bezier streamlines, edge-faded via a CSS mask
function FlowLines({ className, count = 16, gap = 15, tone = 'rgba(255,255,255,0.65)', width = 1.1, mask }:
  { className?: string; count?: number; gap?: number; tone?: string; width?: number; mask?: string }) {
  return (
    <svg className={className} viewBox="0 0 760 620" fill="none" preserveAspectRatio="xMidYMid slice" aria-hidden="true"
      style={{ WebkitMaskImage: mask, maskImage: mask }}>
      {Array.from({ length: count }, (_, i) => {
        const y = i * gap
        return (
          <path key={i} d={`M -100 ${300 + y} C 140 ${110 + y}, 380 ${40 + y}, 800 ${210 + y}`}
            stroke={tone} strokeWidth={width} strokeLinecap="round" style={{ opacity: 0.28 + (i % 6) * 0.11 }} />
        )
      })}
    </svg>
  )
}

// annotation callouts pinned to points along the helix (raw data → agent-ready)
const CALLOUTS: { top: string; left: string; place: 'l' | 'r' | 't' | 'b'; title: string }[] = [
  { top: '55%', left: '5%', place: 'l', title: 'Raw Enterprise Data' },
  { top: '37%', left: '31%', place: 't', title: 'Verified Context Product' },
  { top: '52%', left: '47%', place: 'b', title: 'Agent Access Point' },
  { top: '66%', left: '64%', place: 'b', title: 'Provenance & Lineage' },
  { top: '34%', left: '82%', place: 'r', title: 'Structured Ontology Layer' },
]

const STATS = [
  { icon: <Layers size={20} />, value: '1', label: 'Governed context fabric' },
  { icon: <Database size={20} />, value: 'Any', label: 'Source, read in place' },
  { icon: <Share2 size={20} />, value: '90+', label: 'Concepts per lake' },
  { icon: <CheckCircle2 size={20} />, value: '100%', label: 'Answers with evidence' },
]

const STEPS = [
  { n: '01', icon: <Cable size={18} />, title: 'Connect', body: 'Attach your sources — read in place.' },
  { n: '02', icon: <Boxes size={18} />, title: 'Compile', body: 'Distill into governed Context Products.' },
  { n: '03', icon: <ShieldCheck size={18} />, title: 'Govern', body: 'Test, version, publish through the gate.' },
  { n: '04', icon: <Upload size={18} />, title: 'Serve', body: 'Share to any agent — provably.' },
]

const FEATURES = [
  {
    art: artConnect, eyebrow: 'Connect', icon: <Cable size={15} />,
    title: 'Connect everything, where it lives.',
    body: 'Point Context Helix at any system that holds enterprise truth — databases, warehouses and lakes, SaaS apps and APIs, documents and file shares. It reads each source where it lives and weaves them into one connected, time-aware knowledge graph.',
    points: ['Any source — databases, warehouses, lakes, APIs, SaaS & files', 'Read-in-place — your data never leaves your systems', 'One connected graph across structured and unstructured'],
  },
  {
    art: artCompile, eyebrow: 'Compile', icon: <Boxes size={15} />,
    title: 'Compile governed Context Products.',
    body: 'The compiler distills raw schema and documents into versioned Context Products — approved through a golden-test + conformance gate before any agent is allowed to use them.',
    points: ['Ontology-grounded concepts, metrics & glossary', 'Semantic versioning + LLM-judged golden tests', 'Human-in-the-loop approval, by voice or text'],
  },
  {
    art: artServe, eyebrow: 'Serve', icon: <MessageSquare size={15} />,
    title: 'Serve any agent. Prove every answer.',
    body: 'Publish and share a lake through the governed Consumption API — REST + MCP. Any agent gets grounded context and live data, and every response is recorded with its evidence in the Decision Ledger.',
    points: ['Open consumption gateway — REST & MCP', 'Anti-Pattern Shield checks every query', 'Regulator-ready Decision Ledger'],
  },
]

function Reveal({ children, delay = 0, className }: { children: ReactNode; delay?: number; className?: string }) {
  return (
    <motion.div className={className} initial={{ opacity: 0, y: 24 }} whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: '-70px' }} transition={{ duration: 0.55, delay, ease: [0.16, 1, 0.3, 1] }}>
      {children}
    </motion.div>
  )
}

export function Landing() {
  const [login, setLogin] = useState<null | 'login' | 'signup'>(null)

  return (
    <div className="min-h-screen bg-white text-ink-700">
      {/* ── NAV ── */}
      <header className="sticky top-0 z-40 border-b border-ink-900/[0.06] bg-white/85 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-6xl items-center gap-6 px-5">
          <div className="flex items-center gap-2.5">
            <Logo size={26} />
            <span className="hidden h-6 w-px bg-ink-900/12 sm:block" />
            <img src={pwcWordmark} alt="PwC" className="hidden h-[20px] w-auto sm:block" />
          </div>
          <nav className="ml-4 hidden items-center gap-6 lg:flex">
            {NAV.map((n) => (
              <a key={n.label} href={n.href} className="inline-flex items-center gap-1 text-[13.5px] font-medium text-ink-500 transition-colors hover:text-ink-900">
                {n.label}{n.chevron && <ChevronDown size={13} className="text-ink-400" />}
              </a>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-2.5">
            <button onClick={() => setLogin('login')} className="rounded-lg px-3 py-2 text-[13.5px] font-semibold text-ink-700 transition-colors hover:text-ink-900">Log in</button>
            <button onClick={() => setLogin('signup')}
              className="group inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-[13.5px] font-semibold text-white shadow-glow transition-transform hover:-translate-y-0.5" style={{ background: GRAD }}>
              Get started <ArrowRight size={15} className="transition-transform group-hover:translate-x-0.5" />
            </button>
          </div>
        </div>
      </header>

      {/* ── HERO ── */}
      <section id="platform" className="relative overflow-hidden">
        {/* immersive aurora backdrop */}
        <div className="pointer-events-none absolute inset-0" style={{ background: 'linear-gradient(158deg,#efeafc 0%,#eceffe 38%,#f5f2fd 70%,#fcf2fa 100%)' }} />
        {/* aurora blooms — pink top-right, violet left, blue centre, rose bottom */}
        <div className="pointer-events-none absolute -right-40 -top-24 h-[680px] w-[680px] rounded-full opacity-80 blur-3xl" style={{ background: 'radial-gradient(circle,#f6cde8 0%,#e9d4f7 42%,transparent 68%)' }} />
        <div className="pointer-events-none absolute -left-44 top-16 h-[640px] w-[640px] rounded-full opacity-75 blur-3xl" style={{ background: 'radial-gradient(circle,#d6ccf8 0%,#dcd6fb 44%,transparent 68%)' }} />
        <div className="pointer-events-none absolute right-8 top-56 h-[520px] w-[520px] rounded-full opacity-60 blur-3xl" style={{ background: 'radial-gradient(circle,#cfe0ff,transparent 66%)' }} />
        <div className="pointer-events-none absolute -left-20 top-[560px] h-[600px] w-[600px] rounded-full opacity-55 blur-3xl" style={{ background: 'radial-gradient(circle,#ecd4f5,transparent 66%)' }} />
        <div className="pointer-events-none absolute left-1/2 top-[380px] h-[460px] w-[820px] -translate-x-1/2 rounded-full opacity-45 blur-3xl" style={{ background: 'radial-gradient(circle,#d3e6ff,transparent 62%)' }} />
        <div className="pointer-events-none absolute -bottom-24 right-1/4 h-[420px] w-[560px] rounded-full opacity-45 blur-3xl" style={{ background: 'radial-gradient(circle,#f0d3ef,transparent 66%)' }} />
        {/* flowing silk curves */}
        <FlowLines className="pointer-events-none absolute -left-[10%] -top-[12%] h-[860px] w-[940px]"
          tone="rgba(255,255,255,0.72)" mask="radial-gradient(128% 112% at 22% 26%, #000 32%, transparent 74%)" />
        <FlowLines className="pointer-events-none absolute right-[-12%] top-[300px] h-[820px] w-[900px] scale-x-[-1]"
          tone="rgba(176,156,236,0.5)" width={1} mask="radial-gradient(128% 112% at 22% 30%, #000 30%, transparent 72%)" />
        {/* dotted grid fade at top */}
        <div className="pointer-events-none absolute inset-x-0 top-0 h-[560px] bg-dots bg-grid-fade opacity-[0.22]" />
        {/* twinkling starfield */}
        <SparkleField />

        <div className="relative mx-auto max-w-[1440px] px-5 pt-8">
          {/* headline */}
          <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.55, ease: [0.16, 1, 0.3, 1] }} className="mx-auto max-w-4xl text-center">
            <h1 className="mx-auto max-w-4xl font-serif text-[33px] font-normal leading-[1.12] tracking-[-0.02em] text-ink-900 sm:text-[50px]">
              <span className="text-sheen">Context Helix</span> — The Enterprise Context Fabric Powering <span className="text-sheen">Intelligent Agents</span>.
            </h1>
            <p className="mx-auto mt-6 max-w-2xl text-[16.5px] leading-relaxed text-ink-500">
              It threads scattered enterprise data into one living strand — governed, grounded context that any AI agent can safely read, with every answer traceable to its source.
            </p>
          </motion.div>

          {/* ── animated helix stage — the centre of attraction ── */}
          <div className="relative mx-auto -mt-6 max-w-[1280px] sm:-mt-16">
            {/* breathing glow behind the strand */}
            <div className="pointer-events-none absolute inset-0 grid place-items-center">
              <div className="h-[240px] w-[72%] animate-pulse rounded-full blur-3xl" style={{ background: 'radial-gradient(closest-side,rgba(126,120,240,0.28),transparent)' }} />
            </div>
            <motion.img src={heroImg} alt="Raw enterprise data compiled into a governed ontology helix"
              className="relative block w-full drop-shadow-[0_28px_56px_rgba(90,80,200,0.16)]"
              initial={{ opacity: 0, scale: 0.97 }} animate={{ opacity: 1, scale: 1 }} transition={{ duration: 0.9, delay: 0.15, ease: [0.16, 1, 0.3, 1] }} />

            {/* agent "brain" node — top right */}
            <motion.div className="absolute right-[-3%] top-[8%] z-20 hidden items-center gap-2 lg:flex"
              initial={{ opacity: 0, scale: 0.85 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 0.95, duration: 0.5 }}>
              <span className="animate-float flex h-14 w-14 items-center justify-center rounded-2xl border border-white/70 bg-white/80 text-brand-600 shadow-glow backdrop-blur"><Bot size={26} /></span>
              <span className="flex items-center gap-1.5"><span className="h-px w-5 bg-ink-900/25" /><span className="whitespace-nowrap text-[12px] font-semibold text-ink-800">Any AI Agent</span></span>
            </motion.div>

            {/* analytics tile — mid strand */}
            <motion.div className="absolute left-[42%] top-[40%] z-10 hidden lg:block" initial={{ opacity: 0, scale: 0.85 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 1.05 }}>
              <span className="animate-float-slow flex h-11 w-11 items-center justify-center rounded-xl border border-white/70 bg-white/80 text-violet shadow-card-soft backdrop-blur"><BarChart3 size={20} /></span>
            </motion.div>

            {/* annotation callouts */}
            {CALLOUTS.map((c, i) => <Callout key={c.title} {...c} delay={0.7 + i * 0.12} />)}
          </div>

          {/* CTAs */}
          <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.4, duration: 0.5 }}
            className="relative z-20 mt-4 flex flex-wrap items-center justify-center gap-3">
            <button onClick={() => setLogin('signup')}
              className="group inline-flex items-center gap-2 rounded-xl px-6 py-3 text-[14.5px] font-semibold text-white shadow-glow transition-transform hover:-translate-y-0.5" style={{ background: GRAD }}>
              Get started <ArrowRight size={16} className="transition-transform group-hover:translate-x-0.5" />
            </button>
            <button onClick={() => setLogin('signup')}
              className="inline-flex items-center gap-2 rounded-xl border border-ink-900/[0.1] bg-white px-6 py-3 text-[14.5px] font-semibold text-ink-800 shadow-card-soft transition-colors hover:border-brand-500/40">
              <Calendar size={15} className="text-brand-500" /> Request a demo
            </button>
          </motion.div>

          {/* integrated step cards */}
          <div id="how" className="relative mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
            {STEPS.map((s, i) => (
              <motion.div key={s.n} initial={{ opacity: 0, y: 14 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} transition={{ delay: i * 0.08, duration: 0.45 }}
                className="group rounded-2xl border border-ink-900/[0.07] bg-white/80 p-4 shadow-card-soft backdrop-blur transition-all hover:-translate-y-0.5 hover:shadow-card-hover">
                <div className="flex items-center justify-between">
                  <span className="flex h-9 w-9 items-center justify-center rounded-lg text-white shadow-glow" style={{ background: GRAD }}>{s.icon}</span>
                  <span className="font-serif text-[22px] text-ink-200">{s.n}</span>
                </div>
                <div className="mt-3 text-[13.5px] font-semibold text-ink-900">{s.title}</div>
                <div className="mt-0.5 text-[11.5px] leading-snug text-ink-500">{s.body}</div>
              </motion.div>
            ))}
          </div>

          {/* trust row */}
          <div className="relative flex flex-wrap items-center justify-center gap-x-6 gap-y-2.5 pb-14 pt-7 text-[12.5px] font-medium text-ink-400">
            {TRUST.map((t) => (
              <span key={t.title} className="inline-flex items-center gap-1.5">
                <span className="text-brand-500/70">{t.icon}</span>{t.title}
              </span>
            ))}
          </div>
        </div>
      </section>

      {/* ── METRICS ── */}
      <section className="mx-auto max-w-6xl px-5 pb-4">
        <Reveal>
          <div className="grid grid-cols-2 gap-y-8 rounded-3xl border border-ink-900/[0.06] px-6 py-9 md:grid-cols-4 md:divide-x md:divide-ink-900/[0.06]"
            style={{ background: 'linear-gradient(120deg,rgba(47,109,255,0.05),rgba(124,92,219,0.07))' }}>
            {STATS.map((s) => (
              <div key={s.label} className="flex flex-col items-center px-3 text-center">
                <span className="text-brand-500" style={{ color: '#7c5cdb' }}>{s.icon}</span>
                <div className="mt-2.5 font-serif text-[38px] font-normal leading-none tracking-tight sm:text-[44px]"><span className="text-sheen">{s.value}</span></div>
                <div className="mt-2 text-[12.5px] font-medium text-ink-500">{s.label}</div>
              </div>
            ))}
          </div>
        </Reveal>
      </section>

      {/* ── STANDARDS ── */}
      <section className="mx-auto max-w-6xl px-5 py-10">
        <Reveal>
          <div className="flex flex-wrap items-center justify-center gap-x-3 gap-y-2.5">
            <span className="text-[11px] font-semibold uppercase tracking-[0.16em] text-ink-400">Built on open standards</span>
            {['Markdown + YAML', 'Model Context Protocol', 'Open REST API', 'Git-backed'].map((t) => (
              <span key={t} className="inline-flex items-center gap-1.5 rounded-full border border-ink-900/[0.08] bg-white px-3 py-1.5 text-[12.5px] font-semibold text-ink-600 shadow-card-soft">
                <span className="h-1.5 w-1.5 rounded-full" style={{ background: GRAD }} />{t}
              </span>
            ))}
          </div>
        </Reveal>
      </section>

      {/* ── FEATURES ── */}
      <section id="capabilities" className="mx-auto max-w-6xl px-5 py-12">
        <Reveal className="mx-auto max-w-2xl text-center">
          <div className="inline-flex items-center gap-1.5 text-[12px] font-bold uppercase tracking-[0.14em] text-brand-600"><Sparkles size={13} /> The platform</div>
          <h2 className="mt-3 font-serif text-[30px] font-normal leading-tight tracking-[-0.014em] text-ink-900 sm:text-[40px]">Fragmented data in.<br /><span className="text-sheen">One governed brain</span> out.</h2>
        </Reveal>

        <div className="mt-14 space-y-16">
          {FEATURES.map((f, i) => (
            <Reveal key={f.title}>
              <div className={`grid items-center gap-8 lg:grid-cols-2 lg:gap-14 ${i % 2 === 1 ? 'lg:[direction:rtl]' : ''}`}>
                <div className="lg:[direction:ltr]">
                  <div className="inline-flex items-center gap-1.5 rounded-full border border-ink-900/[0.07] bg-white px-3 py-1 text-[11.5px] font-semibold text-ink-700 shadow-[0_1px_2px_rgba(20,23,28,0.05)]">
                    <span className="text-brand-500">{f.icon}</span>{f.eyebrow}
                  </div>
                  <h3 className="mt-4 font-serif text-[26px] font-normal leading-tight tracking-[-0.012em] text-ink-900 sm:text-[32px]">{f.title}</h3>
                  <p className="mt-3.5 text-[15px] leading-relaxed text-ink-500">{f.body}</p>
                  <ul className="mt-5 space-y-2.5">
                    {f.points.map((p) => (
                      <li key={p} className="flex items-center gap-2.5 text-[13.5px] text-ink-700">
                        <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-brand-500/10 text-brand-600"><Check size={12} strokeWidth={3} /></span>{p}
                      </li>
                    ))}
                  </ul>
                </div>
                <div className="relative lg:[direction:ltr]">
                  <div className="pointer-events-none absolute inset-0 grid place-items-center">
                    <div className="h-64 w-64 rounded-full blur-3xl" style={{ background: 'radial-gradient(circle,rgba(47,109,255,0.14),transparent 65%)' }} />
                  </div>
                  <div className="relative overflow-hidden rounded-3xl border border-ink-900/[0.07] bg-gradient-to-br from-white to-paper-100 p-6 shadow-card-light">
                    <img src={f.art} alt={f.title} className="mx-auto w-full max-w-[380px]" />
                  </div>
                </div>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      {/* ── CTA ── */}
      <section className="mx-auto max-w-6xl px-5 pb-20 pt-4">
        <Reveal>
          <div className="relative overflow-hidden rounded-4xl px-8 py-14 text-center shadow-glow sm:px-16" style={{ background: GRAD }}>
            <div className="pointer-events-none absolute -right-20 -top-24 h-72 w-72 rounded-full bg-white/15 blur-3xl" />
            <div className="pointer-events-none absolute -bottom-24 -left-16 h-64 w-64 rounded-full bg-white/10 blur-3xl" />
            <h2 className="relative font-serif text-[30px] font-normal leading-tight text-white sm:text-[42px]">Ready to give your agents a brain?</h2>
            <p className="relative mx-auto mt-3 max-w-xl text-[15px] text-white/80">Connect your data, compile a governed lake, and serve it to any agent — with every answer provable.</p>
            <div className="relative mt-7 flex flex-wrap items-center justify-center gap-3">
              <button onClick={() => setLogin('signup')} className="group inline-flex items-center gap-2 rounded-xl bg-white px-6 py-3 text-[15px] font-semibold text-brand-700 shadow-lg transition-transform hover:-translate-y-0.5">
                Get started <ArrowRight size={16} className="transition-transform group-hover:translate-x-0.5" />
              </button>
              <button onClick={() => setLogin('login')} className="inline-flex items-center gap-2 rounded-xl border border-white/40 px-6 py-3 text-[15px] font-semibold text-white transition-colors hover:bg-white/10">
                <BadgeCheck size={16} /> Sign in
              </button>
            </div>
          </div>
        </Reveal>
      </section>

      {/* ── FOOTER ── */}
      <footer className="border-t border-ink-900/[0.06] bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-5 py-8">
          <div className="flex items-center gap-3">
            <img src={brandLockup} alt="Context Helix" className="h-11 w-auto" />
            <span className="h-6 w-px bg-ink-900/12" />
            <img src={pwcWordmark} alt="PwC" className="h-5 w-auto opacity-80" />
          </div>
          <div className="text-[12px] text-ink-400">© 2026 PwC. A PwC product · governed, git-backed context.</div>
        </div>
      </footer>

      <AnimatePresence>
        {login && <LoginModal initialTab={login} onClose={() => setLogin(null)} />}
      </AnimatePresence>
    </div>
  )
}

function Callout({ top, left, place, title, delay }: { top: string; left: string; place: 'l' | 'r' | 't' | 'b'; title: string; delay: number }) {
  const dot = <span className="h-1.5 w-1.5 shrink-0 rounded-full" style={{ background: GRAD }} />
  const hline = <span className="h-px w-7 bg-ink-900/25" />
  const vline = <span className="h-6 w-px bg-ink-900/25" />
  const text = <span className="whitespace-nowrap text-[11px] font-semibold text-ink-600">{title}</span>
  let content: ReactNode
  if (place === 'r') content = <div className="flex items-center gap-1.5">{dot}{hline}{text}</div>
  else if (place === 'l') content = <div className="flex items-center gap-1.5">{text}{hline}{dot}</div>
  else if (place === 't') content = <div className="flex flex-col items-center gap-1">{text}{vline}{dot}</div>
  else content = <div className="flex flex-col items-center gap-1">{dot}{vline}{text}</div>
  return (
    <motion.div className="absolute z-10 hidden lg:block" style={{ top, left }}
      initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay, duration: 0.5 }}>
      {content}
    </motion.div>
  )
}

