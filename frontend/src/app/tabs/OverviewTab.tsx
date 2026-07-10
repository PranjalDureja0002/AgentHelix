import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  Boxes,
  Database,
  MessageSquare,
  Network,
  ScrollText,
  ShieldCheck,
} from 'lucide-react'
import { BRAND } from '../../brand'
import { BiTemporalTimeline } from '../../components/BiTemporalTimeline'
import { Badge, Chip, MetricCard, PanelHeader, TabHeader } from '../../components/ui'
import { apiGet } from '../../lib/api'
import { useSession } from '../../lib/session'
import { useAsync } from '../../lib/useAsync'

const PILLARS = [
  { icon: <Network size={16} />, tone: 'info', title: 'Enterprise Knowledge Graph', body: 'One connected, time-aware map — served from git-backed OKF files, no Neo4j.' },
  { icon: <Boxes size={16} />, tone: 'human', title: 'Context Products & Compiler', body: 'Versioned, golden-tested briefing packs — approved before any agent uses them.' },
  { icon: <ShieldCheck size={16} />, tone: 'warn', title: 'Anti-Pattern Shield', body: 'Negative knowledge enforced at query time — mistakes made only once.' },
  { icon: <ScrollText size={16} />, tone: 'ok', title: 'Decision Ledger', body: 'Every answer recorded with its evidence — regulator-ready by design.' },
] as const

export function OverviewTab() {
  const persona = useSession((s) => s.persona)
  const ws = useAsync<any[]>(() => apiGet('/workspaces'), [persona.email])
  const products = useAsync<any[]>(() => apiGet('/products'), [persona.email])
  const ledger = useAsync<any[]>(() => apiGet<any[]>('/ledger?limit=500').catch(() => []), [persona.email])

  const concepts = (ws.data ?? []).reduce((a, w) => a + (w.concepts || 0), 0)
  const published = (products.data ?? []).filter((p) => p.status === 'published').length

  return (
    <div className="space-y-8">
      <TabHeader
        eyebrow={BRAND.full}
        title={
          <>
            The layer where the <span className="text-sheen">enterprise learns</span>.
          </>
        }
        sub={BRAND.tagline + ' — connect your data, compile governed OKF Context Products, and serve them to any agent with every answer provable.'}
        right={<Chip variant="light" icon={<Database size={13} />}>HR & Finance · OKF</Chip>}
      />

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <MetricCard icon={<Boxes size={20} />} tone="info" label="Workspaces" value={ws.data?.length ?? '—'} />
        <MetricCard icon={<Network size={20} />} tone="human" label="Concepts governed" value={concepts || '—'} />
        <MetricCard icon={<ShieldCheck size={20} />} tone="ok" label="Context Products" value={products.data?.length ?? '—'} trend={<span className="text-[11px] text-ink-400">{published} published</span>} />
        <MetricCard icon={<ScrollText size={20} />} tone="warn" label="Governed answers" value={ledger.data?.length ?? 0} />
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
        {PILLARS.map((p) => (
          <div key={p.title} className="rounded-2xl border border-ink-900/[0.08] bg-white p-5 shadow-card-soft">
            <Badge tone={p.tone as any}>{p.icon}</Badge>
            <h3 className="mt-3 text-[14px] font-semibold text-ink-900">{p.title}</h3>
            <p className="mt-1.5 text-[12.5px] leading-relaxed text-ink-500">{p.body}</p>
          </div>
        ))}
      </div>

      <BiTemporalTimeline />

      <div className="rounded-2xl border border-ink-900/[0.08] bg-white shadow-card-soft">
        <PanelHeader title="Get started" icon={<ArrowRight size={15} />} className="border-b border-ink-900/[0.06]" />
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
      <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-500/10 text-brand-600">{icon}</span>
      <div className="mt-1 flex items-center gap-1.5 text-[14px] font-semibold text-ink-900">
        {title}
        <ArrowRight size={14} className="text-ink-300 transition-transform group-hover:translate-x-0.5 group-hover:text-brand-500" />
      </div>
      <p className="text-[12.5px] leading-relaxed text-ink-500">{body}</p>
    </Link>
  )
}
