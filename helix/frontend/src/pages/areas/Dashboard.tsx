import { Link } from 'react-router-dom'
import {
  AlertTriangle,
  Boxes,
  Cable,
  CheckCircle2,
  GitBranch,
  Layers,
  ScrollText,
  Share2,
  Users,
} from 'lucide-react'
import { api, useApi } from '../../lib/api'
import { Badge, Dot, Empty, ErrorNote, Loading, Metric, Section } from '../../components/ui'

/**
 * The Context Command Center.
 *
 * The band below the KPI strip is the most important thing on the screen: a
 * short, ranked list of **what needs a human right now**, ordered by blast
 * radius then age, **never by recency**. Each item is one sentence, one object
 * link and one button.
 *
 * When it is empty it says so quietly. This is a safety surface, not a place
 * for celebration.
 */
export function Dashboard() {
  const { data, error, loading } = useApi<any>(() => api.dashboard(), [])

  if (loading) return <Loading rows={6} />
  if (error) return <ErrorNote error={error} />

  const c = data?.counts ?? {}
  const attention: any[] = data?.attention ?? []
  const recent: any[] = data?.recent ?? []

  return (
    <div className="space-y-5 animate-fade-up">
      {/* The hero band. It earns its height by carrying the one number that
          decides what you do next — how much is waiting on a person — rather
          than by being large. A masthead that says only the product's name is
          a masthead nobody reads twice. */}
      <div className="surface-mesh relative overflow-hidden rounded-2xl border border-ink-900/[0.07] shadow-card-soft">
        <div className="pointer-events-none absolute inset-0 bg-dots opacity-50" />
        <div className="relative px-6 py-6 sm:px-8 sm:py-7">
          <div className="flex flex-wrap items-start justify-between gap-5">
            <div className="min-w-0 max-w-2xl">
              <div className="flex items-center gap-2.5">
                <span className="para-rule" />
                <span className="text-[11px] font-semibold uppercase tracking-[0.2em] text-brand-600">
                  Context Command Center
                </span>
              </div>
              <h1 className="mt-3 font-serif text-[30px] leading-[1.12] tracking-[-0.014em] text-ink-900 sm:text-[36px]">
                What is happening, and what needs a human now
              </h1>
              <p className="mt-2.5 text-[13.5px] leading-relaxed text-ink-500">
                Every lake and product at a glance, and the ranked band of work that cannot proceed
                without a person. <strong className="text-ink-700">Governance is measured here, not
                asserted.</strong>
              </p>
              <div className="mt-4 flex flex-wrap items-center gap-2">
                <Link to="/lakes" className="btn btn-brand">
                  <Layers size={14} /> Open a lake
                </Link>
                <Link to="/work" className="btn btn-light">
                  <AlertTriangle size={14} /> My work
                </Link>
              </div>
            </div>

            {/* The single number that changes behaviour. Rendered at display
                size because it is the reason to be on this page at all. */}
            <div className="min-w-[168px] rounded-xl border border-ink-900/[0.08] bg-white/80 px-5 py-4 backdrop-blur-sm">
              <div className="flex items-center gap-2">
                {attention.length > 0 ? (
                  <span className="h-2 w-2 shrink-0 rounded-full bg-warn" />
                ) : (
                  <span className="live-dot" />
                )}
                <span className="text-[10.5px] font-semibold uppercase tracking-[0.14em] text-ink-500">
                  Awaiting a person
                </span>
              </div>
              <div className="mt-1.5 flex items-baseline gap-2">
                <span className="figure text-[42px] leading-none">{attention.length}</span>
                <span className="text-[12px] text-ink-400">
                  item{attention.length === 1 ? '' : 's'}
                </span>
              </div>
              <div className="mt-2 rule-fade" />
              <p className="mt-2 text-[11px] leading-snug text-ink-500">
                {attention.some((a: any) => a.breached)
                  ? 'At least one has breached its SLA. Breaches are recorded permanently.'
                  : attention.length > 0
                    ? 'Ranked by blast radius, then age — never by recency.'
                    : 'All ten queue producers are quiet.'}
              </p>
            </div>
          </div>
        </div>
      </div>

      <div className="stagger grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <Metric icon={<Layers size={19} />} label="Context Lakes" value={c.lakes ?? 0} tone="brand" hint={`${c.products ?? 0} product(s) built inside them`} />
        <Metric icon={<Share2 size={19} />} label="Concepts" value={fmt(c.concepts)} tone="info" hint={`${fmt(c.edges)} typed edges`} />
        <Metric icon={<Cable size={19} />} label="Active connections" value={c.connections ?? 0} tone="ok" hint="Read in place — never copied out" />
        <Metric icon={<ScrollText size={19} />} label="Ledger entries" value={fmt(c.ledger_entries)} tone="muted" hint="Append-only, hash-chained" />
      </div>

      <div className="grid gap-5 lg:grid-cols-3">
        <Section
          className="lg:col-span-2"
          title="Needs a human"
          icon={<AlertTriangle size={15} />}
          sub="Ordered by blast radius then age — never by recency."
          right={
            attention.length > 0 ? (
              <Badge tone={attention.some((a) => a.breached) ? 'danger' : 'warn'}>
                {attention.length} open
              </Badge>
            ) : (
              <Badge tone="ok">clear</Badge>
            )
          }
          bodyClass="p-0"
        >
          {attention.length === 0 ? (
            <Empty
              icon={<CheckCircle2 size={19} />}
              tone="ok"
              title="Queue clear."
              detail="Nothing is waiting on a person right now. This band fills from ten producers — reconciliation, inference, drift, certification expiry, dead weight and the rest — so an empty band means all ten are quiet."
            />
          ) : (
            <ul className="divide-y divide-ink-900/[0.05]">
              {attention.map((a) => (
                <li key={a.id} className="flex items-start gap-3 px-5 py-3.5 transition-colors hover:bg-ink-900/[0.015]">
                  <Dot tone={a.breached ? 'danger' : 'warn'} pulse={a.breached} title={a.breached ? 'Past SLA — recorded permanently' : 'Within SLA'} />
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-[13.5px] font-semibold text-ink-900">{a.title}</span>
                      <span className="chip chip-dark">{a.kind}</span>
                    </div>
                    {a.summary && <p className="mt-1 text-[12.5px] leading-relaxed text-ink-500">{a.summary}</p>}
                    <div className="mt-1.5 text-[11px] text-ink-400">
                      AI drafted this item and approved none of it.
                      {a.confidence != null && ` · confidence ${a.confidence.toFixed(2)}`}
                    </div>
                  </div>
                  <Link to="/work" className="btn btn-light shrink-0 !px-3 !py-1.5 !text-[12px]">
                    Open
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Section>

        <div className="space-y-5">
          <Section title="Waiting on a decision" icon={<GitBranch size={15} />} sub="Nothing here is ever auto-applied.">
            <div className="space-y-2.5">
              <Stat label="Reconciliation proposals" value={c.reconciliation ?? 0} note="Cross-source identity — decided by a person, never auto-merged" />
              <Stat label="Inferred edges" value={c.proposed_edges ?? 0} note="Propose-only, permanently. Each names the rule that produced it" />
              <Stat label="SLA breaches" value={c.breached ?? 0} note="Recorded permanently — governance gets measured" tone={c.breached ? 'danger' : undefined} />
            </div>
          </Section>

          <Section title="Recent governed acts" icon={<ScrollText size={15} />} bodyClass="p-0">
            {recent.length === 0 ? (
              <Empty title="No ledger activity yet." />
            ) : (
              <ul className="divide-y divide-ink-900/[0.05]">
                {recent.map((r, i) => (
                  <li key={i} className="px-5 py-2.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="truncate font-mono text-[11.5px] text-ink-700">{r.event_type}</span>
                      <span className="shrink-0 text-[10.5px] text-ink-300">{ago(r.at)}</span>
                    </div>
                    <div className="mt-0.5 text-[10.5px] text-ink-400">
                      {r.actor_type === 'autopilot' ? 'via Autopilot — dual-attributed' : r.actor_type}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </Section>
        </div>
      </div>

      <Section title="Consumers" icon={<Users size={15} />} sub="Who is using which product, on what version.">
        {(c.consumers ?? 0) === 0 ? (
          <Empty
            icon={<Boxes size={19} />}
            title="No registered consumers."
            detail="A consumer is registered as a service account with a named accountable owner, then granted a scoped, masked, time-boxed read of one product version. Registration and the grant are two gates on purpose."
          />
        ) : (
          <div className="text-[13px] text-ink-600">{c.consumers} registered.</div>
        )}
      </Section>
    </div>
  )
}

function Stat({ label, value, note, tone }: { label: string; value: number; note: string; tone?: 'danger' }) {
  return (
    <div className="rounded-xl border border-ink-900/[0.07] bg-paper-50 px-3.5 py-3">
      <div className="flex items-baseline justify-between gap-3">
        <span className="text-[12.5px] font-medium text-ink-700">{label}</span>
        <span className={`font-display text-[19px] font-bold leading-none ${tone === 'danger' ? 'text-danger' : 'text-ink-900'}`}>
          {value}
        </span>
      </div>
      <p className="mt-1 text-[11px] leading-snug text-ink-400">{note}</p>
    </div>
  )
}

function fmt(n?: number) {
  if (n == null) return '—'
  return n.toLocaleString()
}

export function ago(iso?: string | null) {
  if (!iso) return '—'
  const s = (Date.now() - new Date(iso).getTime()) / 1000
  if (s < 60) return 'just now'
  if (s < 3600) return `${Math.floor(s / 60)}m ago`
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`
  return `${Math.floor(s / 86400)}d ago`
}
