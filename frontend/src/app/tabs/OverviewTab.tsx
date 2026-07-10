import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  Boxes,
  GitBranch,
  Lock,
  MessageSquare,
  Network,
  Radio,
  ScrollText,
  ShieldCheck,
  Sparkles,
  Workflow,
} from 'lucide-react'
import { BRAND } from '../../brand'
import { BiTemporalTimeline } from '../../components/BiTemporalTimeline'
import { apiGet } from '../../lib/api'
import { useSession } from '../../lib/session'
import { useAsync } from '../../lib/useAsync'
import heroArt from '../../pwc-assets/newUI_2.png'
import pwcWordmark from '../../pwc-assets/pwc-com-wordmark.png'

const PILLARS = [
  { icon: <Network size={17} />, grad: 'linear-gradient(135deg,#2f6dff,#4f8dff)', title: 'Enterprise Knowledge Graph', body: 'One connected, time-aware map — served from git-backed OKF files. No Neo4j.' },
  { icon: <Boxes size={17} />, grad: 'linear-gradient(135deg,#7c5cdb,#2f6dff)', title: 'Context Products & Compiler', body: 'Versioned, golden-tested briefing packs — approved before any agent uses them.' },
  { icon: <ShieldCheck size={17} />, grad: 'linear-gradient(135deg,#e0913a,#e26fb0)', title: 'Anti-Pattern Shield', body: 'Negative knowledge enforced at query time — a mistake is made only once.' },
  { icon: <ScrollText size={17} />, grad: 'linear-gradient(135deg,#1aa251,#3cc57a)', title: 'Decision Ledger', body: 'Every answer recorded with its evidence — regulator-ready by design.' },
] as const

const TRUST = [
  { icon: <GitBranch size={13} />, label: 'OKF-native · git-backed' },
  { icon: <Lock size={13} />, label: 'RBAC + Anti-Pattern Shield' },
  { icon: <Radio size={13} />, label: 'Live via CDC + voice' },
]

export function OverviewTab() {
  const persona = useSession((s) => s.persona)
  const ws = useAsync<any[]>(() => apiGet('/workspaces'), [persona.email])
  const products = useAsync<any[]>(() => apiGet('/products'), [persona.email])
  const ledger = useAsync<any[]>(() => apiGet<any[]>('/ledger?limit=500').catch(() => []), [persona.email])

  const concepts = (ws.data ?? []).reduce((a, w) => a + (w.concepts || 0), 0)
  const published = (products.data ?? []).filter((p) => p.status === 'published').length

  const stats = [
    { icon: <Workflow size={18} />, label: 'Workspaces', value: ws.data?.length ?? '—' },
    { icon: <Network size={18} />, label: 'Concepts governed', value: concepts || '—' },
    { icon: <Boxes size={18} />, label: 'Context Products', value: products.data?.length ?? '—', hint: `${published} published` },
    { icon: <ScrollText size={18} />, label: 'Governed answers', value: ledger.data?.length ?? 0 },
  ]

  return (
    <div className="space-y-7">
      {/* ─────────────────────── HERO ─────────────────────── */}
      <section className="relative overflow-hidden rounded-4xl border border-ink-900/[0.07] bg-white shadow-card-light">
        {/* ambient background */}
        <div className="pointer-events-none absolute inset-0 bg-dots opacity-60" />
        <div className="pointer-events-none absolute -right-28 -top-40 h-[560px] w-[560px] rounded-full blur-3xl" style={{ background: 'radial-gradient(circle,#bcd4ff 0%,transparent 62%)' }} />
        <div className="pointer-events-none absolute -bottom-40 left-[-120px] h-[440px] w-[440px] rounded-full opacity-70 blur-3xl" style={{ background: 'radial-gradient(circle,#e6d3f2 0%,transparent 62%)' }} />

        <div className="relative grid items-center gap-8 p-7 sm:p-10 lg:grid-cols-[1.12fr_0.88fr] lg:p-12">
          {/* left column */}
          <div className="animate-fade-up">
            <div className="inline-flex items-center gap-2 rounded-full border border-ink-900/[0.07] bg-white px-3 py-1 shadow-[0_1px_2px_rgba(20,23,28,0.05)]">
              <span className="h-1.5 w-1.5 shrink-0 rounded-full" style={{ background: 'linear-gradient(115deg,#2f6dff,#7c5cdb,#e26fb0)' }} />
              <span className="text-[11.5px] font-semibold tracking-tight text-ink-700">{BRAND.full}</span>
            </div>

            <h1 className="mt-5 font-serif text-[38px] font-normal leading-[1.03] tracking-[-0.014em] text-ink-900 sm:text-[52px]">
              The layer where the<br className="hidden sm:block" /> <span className="text-sheen">enterprise learns</span>.
            </h1>

            <p className="mt-5 max-w-xl text-[15px] leading-relaxed text-ink-500">
              {BRAND.tagline} — connect your data, compile governed OKF Context Products, and serve them to any agent with every answer provable.
            </p>

            <div className="mt-7 flex flex-wrap items-center gap-3">
              <Link to="/app/graph"
                className="group inline-flex items-center gap-2 rounded-xl px-5 py-3 text-[14px] font-semibold text-white shadow-glow transition-transform hover:-translate-y-0.5"
                style={{ background: 'linear-gradient(115deg,#2f6dff 0%,#4f6ff0 45%,#7c5cdb 100%)' }}>
                Explore the knowledge graph
                <ArrowRight size={16} className="transition-transform group-hover:translate-x-0.5" />
              </Link>
              <Link to="/app/talk"
                className="inline-flex items-center gap-2 rounded-xl border border-ink-900/[0.1] bg-white px-5 py-3 text-[14px] font-semibold text-ink-800 shadow-card-soft transition-colors hover:border-brand-500/40">
                <MessageSquare size={16} className="text-brand-500" /> Talk to your data
              </Link>
            </div>

            <div className="mt-8 flex flex-wrap items-center gap-x-5 gap-y-2.5">
              {TRUST.map((t) => (
                <span key={t.label} className="inline-flex items-center gap-1.5 text-[12px] font-medium text-ink-400">
                  <span className="text-brand-500/70">{t.icon}</span>{t.label}
                </span>
              ))}
            </div>
          </div>

          {/* right column — 3D art on orbit field */}
          <div className="relative hidden min-h-[300px] items-center justify-center lg:flex">
            <div className="pointer-events-none absolute inset-0 grid place-items-center">
              <div className="h-[300px] w-[300px] rounded-full border border-brand-500/10" />
              <div className="absolute h-[380px] w-[380px] rounded-full border border-brand-500/[0.07]" />
              <div className="absolute h-[460px] w-[460px] rounded-full border border-brand-500/[0.05]" />
            </div>
            <div className="pointer-events-none absolute h-56 w-56 rounded-full blur-3xl" style={{ background: 'radial-gradient(circle,rgba(47,109,255,0.28),transparent 65%)' }} />
            <img src={heroArt} alt="Context Cortex" className="animate-float-slow relative w-full max-w-[400px] drop-shadow-2xl" />
          </div>
        </div>

        {/* co-brand strip */}
        <div className="relative flex items-center justify-between gap-4 border-t border-ink-900/[0.06] bg-paper-50/70 px-7 py-3.5 sm:px-10 lg:px-12">
          <span className="text-[11px] font-medium uppercase tracking-[0.14em] text-ink-400">A PwC product · built on the Open Knowledge Format</span>
          <img src={pwcWordmark} alt="PwC" className="h-[20px] w-auto opacity-90" />
        </div>
      </section>

      {/* ─────────────────────── LIVE METRICS ─────────────────────── */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {stats.map((s) => (
          <div key={s.label} className="group relative overflow-hidden rounded-2xl border border-ink-900/[0.07] bg-white p-5 shadow-card-soft transition-all hover:-translate-y-0.5 hover:shadow-card-hover">
            <div className="pointer-events-none absolute -right-8 -top-8 h-24 w-24 rounded-full bg-brand-500/[0.05] blur-2xl transition-opacity group-hover:opacity-0" />
            <span className="flex h-11 w-11 items-center justify-center rounded-xl text-white shadow-glow" style={{ background: 'linear-gradient(135deg,#2f6dff,#7c5cdb)' }}>{s.icon}</span>
            <div className="mt-3.5 font-display text-[30px] font-semibold leading-none tracking-tight tabular-nums text-ink-900">{s.value}</div>
            <div className="mt-1.5 flex items-center gap-2 text-[12.5px] text-ink-500">
              {s.label}
              {s.hint && <span className="rounded-full bg-ok/10 px-2 py-0.5 text-[10.5px] font-semibold text-ok">{s.hint}</span>}
            </div>
          </div>
        ))}
      </div>

      {/* ─────────────────────── PILLARS ─────────────────────── */}
      <div>
        <div className="mb-3.5 flex items-center gap-2">
          <Sparkles size={15} className="text-brand-500" />
          <h2 className="font-serif text-[21px] font-semibold tracking-tight text-ink-900">Four pillars, one governed fabric</h2>
        </div>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
          {PILLARS.map((p) => (
            <div key={p.title} className="group relative overflow-hidden rounded-2xl border border-ink-900/[0.07] bg-white p-5 shadow-card-soft transition-all hover:-translate-y-1 hover:border-ink-900/[0.12] hover:shadow-card-hover">
              <span className="flex h-11 w-11 items-center justify-center rounded-xl text-white shadow-glow" style={{ background: p.grad }}>{p.icon}</span>
              <h3 className="mt-3.5 text-[14.5px] font-semibold text-ink-900">{p.title}</h3>
              <p className="mt-1.5 text-[12.5px] leading-relaxed text-ink-500">{p.body}</p>
            </div>
          ))}
        </div>
      </div>

      <BiTemporalTimeline />

      {/* ─────────────────────── GET STARTED ─────────────────────── */}
      <div className="overflow-hidden rounded-2xl border border-ink-900/[0.07] bg-white shadow-card-soft">
        <div className="flex items-center gap-2 border-b border-ink-900/[0.06] px-5 py-4">
          <ArrowRight size={15} className="text-brand-500" />
          <h3 className="text-[13.5px] font-semibold text-ink-900">Get started</h3>
        </div>
        <div className="grid grid-cols-1 divide-y divide-ink-900/[0.06] md:grid-cols-3 md:divide-x md:divide-y-0">
          <StartCard to="/app/graph" icon={<Network size={18} />} title="Explore the graph" body="See the HR & Finance knowledge graph — click a node to open its concept." />
          <StartCard to="/app/atlas" icon={<Boxes size={18} />} title="Curate in Atlas" body="Open the OKF repo — view, edit, and add concepts, or drop a raw file and let the lake re-sync." />
          <StartCard to="/app/talk" icon={<MessageSquare size={18} />} title="Talk to your data" body="Ask a governed question — watch the shield, masking, and ledger in action." />
        </div>
      </div>
    </div>
  )
}

function StartCard({ to, icon, title, body }: { to: string; icon: ReactNode; title: string; body: string }) {
  return (
    <Link to={to} className="group flex flex-col gap-2 p-5 transition-colors hover:bg-paper-50">
      <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-500/10 text-brand-600 transition-colors group-hover:bg-brand-500 group-hover:text-white">{icon}</span>
      <div className="mt-1 flex items-center gap-1.5 text-[14px] font-semibold text-ink-900">
        {title}
        <ArrowRight size={14} className="text-ink-300 transition-transform group-hover:translate-x-0.5 group-hover:text-brand-500" />
      </div>
      <p className="text-[12.5px] leading-relaxed text-ink-500">{body}</p>
    </Link>
  )
}
