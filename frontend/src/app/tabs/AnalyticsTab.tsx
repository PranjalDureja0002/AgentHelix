import { useMemo, useState } from 'react'
import {
  Activity,
  ArrowLeft,
  BadgeCheck,
  Boxes,
  ChevronRight,
  Database,
  FileText,
  GitBranch,
  Layers,
  Link2,
  Network,
  Radio,
  Rocket,
  ScrollText,
  ShieldCheck,
  Target,
  Users,
} from 'lucide-react'
import { Sparkline, TabHeader } from '../../components/ui'
import { apiGet } from '../../lib/api'
import { clsx } from '../../lib/format'
import { useSession } from '../../lib/session'
import { useAsync } from '../../lib/useAsync'

const TYPE_COLOR: Record<string, string> = {
  'Source Table': '#3ba7f0', 'Source View': '#3ba7f0', Entity: '#1aa251', Metric: '#7c5cdb',
  'Glossary Term': '#a78bfa', 'Business Rule': '#e6a53a', 'Anti-Pattern': '#ff6b6b',
  Reference: '#6366f1', Document: '#0d9488', Playbook: '#c77b08', 'Few-Shot Example': '#0ea5e9',
}
const STATUS_COLOR: Record<string, string> = {
  draft: '#697079', in_review: '#c77b08', approved: '#2f6dff', published: '#1aa251', deprecated: '#ff6b6b',
}
const OUTCOME_COLOR: Record<string, string> = {
  answered: '#1aa251', masked_sensitivity: '#c77b08', gated_unapproved: '#7c5cdb',
  blocked_by_shield: '#e23b3b', no_match: '#697079', sql_error: '#e23b3b',
}
const ROLE_TONE: Record<string, string> = {
  admin: '#7c5cdb', creator: '#2f6dff', owner: '#1aa251', steward: '#c77b08', consumer: '#1d84d6', auditor: '#697079',
}
function dailyCounts(items: any[], days = 14): number[] {
  const now = Date.now()
  const buckets = new Array(days).fill(0)
  for (const it of items) {
    if (!it.created_at) continue
    const diff = Math.floor((now - new Date(it.created_at).getTime()) / 86_400_000)
    if (diff >= 0 && diff < days) buckets[days - 1 - diff] += 1
  }
  return buckets
}

export function AnalyticsTab() {
  const persona = useSession((s) => s.persona)
  const ov = useAsync<any>(() => apiGet('/analytics/overview'), [persona.email])
  const ledger = useAsync<any[]>(() => apiGet<any[]>('/ledger?limit=500').catch(() => []), [persona.email])
  const [scope, setScope] = useState<string>('platform')

  const data = ov.data
  const lakes: any[] = data?.lakes ?? []
  const users: any[] = data?.users ?? []
  const platform = data?.platform
  const answers = ledger.data ?? []

  const lake = scope.startsWith('lake:') ? lakes.find((l) => String(l.id) === scope.slice(5)) : null
  const user = scope.startsWith('user:') ? users.find((u) => u.email === scope.slice(5)) : null

  return (
    <div className="space-y-6">
      <TabHeader
        eyebrow="Context Analytics"
        title={<>The <span className="text-sheen">command view</span></>}
        sub="Platform-wide governance & adoption for every user and Context Lake — then drill into any lake or user for full detail."
        right={
          <select value={scope} onChange={(e) => setScope(e.target.value)}
            className="max-w-[240px] rounded-lg border border-ink-900/[0.12] bg-white px-3 py-2 text-[13px] shadow-card-soft focus:outline-none">
            <option value="platform">🌐 Platform overview</option>
            <optgroup label="Context Lakes">
              {lakes.map((l) => <option key={l.id} value={`lake:${l.id}`}>{l.name}</option>)}
            </optgroup>
            <optgroup label="Users">
              {users.filter((u) => u.role !== 'admin').map((u) => <option key={u.email} value={`user:${u.email}`}>{u.name}</option>)}
            </optgroup>
          </select>
        }
      />

      {ov.loading && <div className="text-[13px] text-ink-400">Loading analytics…</div>}
      {lake ? <LakeView lake={lake} onBack={() => setScope('platform')} />
        : user ? <UserView user={user} answers={answers} onBack={() => setScope('platform')} />
          : platform && <PlatformView platform={platform} lakes={lakes} users={users} answers={answers} onOpenLake={(id) => setScope(`lake:${id}`)} />}
    </div>
  )
}

/* ─────────────────────────── PLATFORM VIEW ─────────────────────────── */
function PlatformView({ platform: p, lakes, users, answers, onOpenLake }: { platform: any; lakes: any[]; users: any[]; answers: any[]; onOpenLake: (id: number) => void }) {
  const trend = useMemo(() => dailyCounts(answers), [answers])
  const kinds = Object.entries(p.datasources_by_kind || {})
  const avgIntegrity = lakes.length ? Math.round((lakes.reduce((s, l) => s + (l.link_health || 0), 0) / lakes.length) * 10) / 10 : 0

  const kpis = [
    { icon: <Users size={18} />, value: p.users, label: 'Platform users', hint: `${p.active_users} active`, tone: '#7c5cdb', sub: 'across all roles' },
    { icon: <Boxes size={18} />, value: p.lakes, label: 'Context Lakes', tone: '#2f6dff', sub: 'compiled & governed' },
    { icon: <Rocket size={18} />, value: p.shared, label: 'Live to agents', hint: `${p.published} published`, tone: '#1aa251', sub: 'consumable now' },
    { icon: <Database size={18} />, value: p.datasources, label: 'Data sources', hint: `${p.datasources_ok} connected`, tone: '#0d9488', sub: 'read in place' },
    { icon: <Network size={18} />, value: p.concepts, label: 'Concepts governed', tone: '#3ba7f0', sub: 'across all lakes' },
    { icon: <ScrollText size={18} />, value: p.answers, label: 'Governed answers', spark: trend, tone: '#c77b08' },
  ]

  return (
    <>
      <div className="grid grid-cols-2 items-stretch gap-4 md:grid-cols-3 xl:grid-cols-6">
        {kpis.map((k) => <KpiCard key={k.label} {...k} />)}
      </div>

      {/* secondary tiles */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <MiniStat icon={<GitBranch size={16} />} label="Graph integrity" value={`${avgIntegrity}%`} pct={avgIntegrity} tone={avgIntegrity >= 90 ? '#1aa251' : '#c77b08'} note="links resolve to real concepts" />
        <MiniStat icon={<Radio size={16} />} label="CDC changes captured" value={p.cdc_changes} tone="#2f6dff" note="row + schema events, all time" />
        <MiniStat icon={<FileText size={16} />} label="Documents governed" value={p.documents} tone="#0d9488" note="unstructured, read in place" />
      </div>

      {/* lakes table */}
      <div className="overflow-hidden rounded-2xl border border-ink-900/[0.07] bg-white shadow-card-soft">
        <div className="flex items-center gap-2 border-b border-ink-900/[0.06] px-5 py-3.5 text-[13.5px] font-semibold text-ink-900"><Layers size={15} className="text-brand-500" /> Context Lakes <span className="text-[11.5px] font-normal text-ink-400">· click to drill in</span></div>
        <div className="overflow-x-auto">
          <table className="w-full text-[12.5px]">
            <thead>
              <tr className="border-b border-ink-900/[0.05] bg-paper-50/50 text-left text-[10.5px] font-semibold uppercase tracking-[0.1em] text-ink-400">
                <th className="px-5 py-2.5">Lake</th><th className="px-4 py-2.5">Status</th>
                <th className="px-4 py-2.5 text-right">Concepts</th><th className="px-4 py-2.5">Integrity</th>
                <th className="px-4 py-2.5">Sources</th><th className="px-4 py-2.5 text-right">Answers</th><th className="px-4 py-2.5" />
              </tr>
            </thead>
            <tbody>
              {lakes.map((l) => {
                const st = l.product?.shared ? 'shared' : l.product?.status ?? 'draft'
                const tone = STATUS_COLOR[st] || '#697079'
                return (
                  <tr key={l.id} onClick={() => onOpenLake(l.id)} className="cursor-pointer border-b border-ink-900/[0.04] transition-colors last:border-0 hover:bg-paper-50">
                    <td className="px-5 py-3"><div className="font-semibold text-ink-900">{l.name}</div><div className="text-[10.5px] text-ink-400">{l.workspace}</div></td>
                    <td className="px-4 py-3">
                      <span className="inline-flex items-center gap-1.5 rounded-md px-2 py-0.5 text-[10.5px] font-semibold" style={{ background: `${tone}16`, color: tone }}>
                        <span className="h-1.5 w-1.5 rounded-full" style={{ background: tone }} />{l.product?.shared ? 'shared · live' : st}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right tabular-nums font-semibold text-ink-800">{l.concepts}</td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <div className="h-1.5 w-16 overflow-hidden rounded-full bg-paper-100"><div className="h-full rounded-full" style={{ width: `${l.link_health}%`, background: l.link_health >= 90 ? '#1aa251' : '#c77b08' }} /></div>
                        <span className="tabular-nums font-semibold text-ink-700">{l.link_health}%</span>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-ink-600">{l.sources.length} source{l.sources.length === 1 ? '' : 's'}{l.documents ? ` · ${l.documents} docs` : ''}</td>
                    <td className="px-4 py-3 text-right tabular-nums text-ink-700">{l.answers}</td>
                    <td className="px-4 py-3 text-right"><ChevronRight size={15} className="text-ink-300" /></td>
                  </tr>
                )
              })}
              {lakes.length === 0 && <tr><td colSpan={7} className="px-5 py-8 text-center text-ink-400">No lakes compiled yet.</td></tr>}
            </tbody>
          </table>
        </div>
      </div>

      {/* users + sources */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[1.4fr_1fr]">
        <div className="rounded-2xl border border-ink-900/[0.07] bg-white p-5 shadow-card-soft">
          <div className="mb-3 flex items-center gap-2 text-[13px] font-semibold text-ink-900"><Users size={15} className="text-brand-500" /> Users & activity</div>
          <div className="space-y-2.5">
            {users.map((u) => {
              const tone = ROLE_TONE[u.role] || '#697079'
              const max = Math.max(1, ...users.map((x) => x.answers))
              return (
                <div key={u.email} className="flex items-center gap-3">
                  <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-[10px] font-bold uppercase text-white" style={{ background: tone }}>{u.name?.[0] ?? '?'}</span>
                  <div className="w-32 shrink-0"><div className="truncate text-[12.5px] font-medium text-ink-800">{u.name}</div><div className="text-[10px] uppercase tracking-wide" style={{ color: tone }}>{u.role}</div></div>
                  <div className="h-2 flex-1 overflow-hidden rounded-full bg-paper-100"><div className="h-full rounded-full" style={{ width: `${(u.answers / max) * 100}%`, background: tone }} /></div>
                  <span className="w-16 text-right text-[11.5px] tabular-nums text-ink-500">{u.answers} ans</span>
                </div>
              )
            })}
          </div>
        </div>
        <div className="rounded-2xl border border-ink-900/[0.07] bg-white p-5 shadow-card-soft">
          <div className="mb-3 flex items-center gap-2 text-[13px] font-semibold text-ink-900"><Database size={15} className="text-brand-500" /> Connected sources</div>
          <div className="space-y-3">
            {kinds.map(([k, n]: any) => (
              <div key={k} className="flex items-center justify-between rounded-xl border border-ink-900/[0.06] bg-paper-50 px-3.5 py-2.5">
                <span className="inline-flex items-center gap-2 text-[12.5px] font-semibold capitalize text-ink-800">
                  {k === 'files' ? <FileText size={15} className="text-teal-600" /> : <Database size={15} className="text-brand-600" />}
                  {k === 'files' ? 'Document stores' : k}
                </span>
                <span className="font-display text-[18px] font-bold tabular-nums text-ink-900">{n as number}</span>
              </div>
            ))}
            {kinds.length === 0 && <div className="text-[12px] text-ink-400">No sources connected.</div>}
            <div className="pt-1 text-[11px] text-ink-400">All sources are read in place — never copied.</div>
          </div>
        </div>
      </div>
    </>
  )
}

/* ─────────────────────────── LAKE VIEW ─────────────────────────── */
function LakeView({ lake: l, onBack }: { lake: any; onBack: () => void }) {
  const persona = useSession((s) => s.persona)
  const pid = l.product?.id
  const led = useAsync<any[]>(() => (pid ? apiGet<any[]>(`/ledger?product_id=${pid}&limit=500`).catch(() => []) : Promise.resolve([] as any[])), [pid, persona.email])
  const answers = led.data ?? []
  const trend = useMemo(() => dailyCounts(answers), [answers])
  const outcomes = Object.entries(l.outcomes || {}).sort((a: any, b: any) => b[1] - a[1])
  const g = l.product
  const goldenPct = g?.golden_total ? Math.round((g.golden_pass / g.golden_total) * 100) : null
  const wsLabel = l.workspace && l.workspace !== l.name ? l.workspace : null

  const kpis = [
    { icon: <Network size={18} />, value: l.concepts, label: 'Concepts', tone: '#2f6dff', sub: 'governed nodes' },
    { icon: <BadgeCheck size={18} />, value: goldenPct != null ? `${goldenPct}%` : '—', label: 'Accuracy', pct: goldenPct ?? undefined, tone: '#1aa251', sub: 'golden benchmark' },
    { icon: <FileText size={18} />, value: l.documents, label: 'Documents', tone: '#0d9488', sub: 'read in place' },
    { icon: <GitBranch size={18} />, value: l.links, label: 'Graph links', tone: '#7c5cdb', sub: 'relationships' },
    { icon: <Link2 size={18} />, value: `${l.link_health}%`, label: 'Graph integrity', pct: l.link_health, tone: l.link_health >= 90 ? '#1aa251' : '#c77b08', sub: 'links resolve' },
    { icon: <ScrollText size={18} />, value: l.answers, label: 'Answers served', tone: '#c77b08', sub: 'all-time' },
  ]

  return (
    <>
      <div className="relative overflow-hidden rounded-2xl border border-ink-900/[0.07] bg-white p-5 shadow-card-soft">
        <div className="pointer-events-none absolute inset-y-0 left-0 w-1" style={{ background: 'linear-gradient(180deg,#2f6dff,#7c5cdb)' }} />
        <div className="pointer-events-none absolute -right-16 -top-24 h-64 w-64 rounded-full blur-3xl opacity-50" style={{ background: 'radial-gradient(circle,#c7d9ff,transparent 65%)' }} />
        <div className="relative flex flex-wrap items-center gap-4">
          <button onClick={onBack} className="inline-flex items-center gap-1.5 rounded-lg border border-ink-900/[0.12] bg-white px-2.5 py-1.5 text-[12px] font-semibold text-ink-600 transition-colors hover:border-brand-500/40 hover:text-brand-600"><ArrowLeft size={14} /> Platform</button>
          <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl text-white shadow-glow" style={{ background: 'linear-gradient(135deg,#2f6dff,#7c5cdb)' }}><Boxes size={22} /></span>
          <div className="min-w-0">
            <h2 className="font-serif text-[23px] font-semibold leading-tight tracking-tight text-ink-900">{l.name}</h2>
            <div className="mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-0.5 text-[11.5px] text-ink-400">
              <span className="inline-flex items-center gap-1 font-medium text-ink-500"><Layers size={12} /> Context Lake</span>
              {wsLabel && <span>· {wsLabel}</span>}
              {g?.slug && <span className="font-mono text-[10.5px]">· {g.slug}</span>}
              {l.last_updated && <span>· updated {new Date(l.last_updated).toLocaleDateString()}</span>}
            </div>
          </div>
          <div className="ml-auto flex flex-wrap items-center gap-2">
            {g?.version && <Badge tone="#2f6dff">v{g.version}</Badge>}
            <Badge tone={STATUS_COLOR[g?.status] || '#697079'}>{g?.status ?? 'draft'}</Badge>
            {g?.shared && <Badge tone="#1aa251"><span className="h-1.5 w-1.5 rounded-full bg-ok" /> shared · live</Badge>}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 items-stretch gap-4 md:grid-cols-3 xl:grid-cols-6">
        {kpis.map((k) => <KpiCard key={k.label} {...k} />)}
      </div>

      {/* sources · CDC · accuracy */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <Panel title="Sources" icon={<Database size={15} />} accent="#0d9488" right={<span className="font-display text-[18px] font-bold text-ink-900">{l.sources.length}</span>}>
          {l.sources.length === 0 ? <div className="text-[12px] text-ink-400">No source linked.</div> : (
            <div className="space-y-2">
              {l.sources.map((s: any, i: number) => {
                const isDoc = s.kind === 'files'
                const c = isDoc ? '#0d9488' : '#2f6dff'
                return (
                  <div key={s.id ?? `syn-${i}`} className="flex items-center gap-3 rounded-xl border border-ink-900/[0.06] bg-paper-50 px-3 py-2.5 transition-colors hover:bg-white">
                    <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg" style={{ background: `${c}14`, color: c }}>{isDoc ? <FileText size={15} /> : <Database size={15} />}</span>
                    <div className="min-w-0 flex-1">
                      <div className="truncate text-[12.5px] font-semibold text-ink-800">{s.name}</div>
                      <div className="text-[10px] uppercase tracking-wide text-ink-400">{isDoc ? 'document store' : s.kind}</div>
                    </div>
                    <span className="shrink-0 text-[11px] font-medium text-ink-500">{isDoc ? `${s.documents ?? 0} docs` : `${s.tables ?? 0} tables`}</span>
                  </div>
                )
              })}
            </div>
          )}
          <div className="mt-auto flex items-center gap-1.5 pt-3 text-[10.5px] text-ink-400"><ShieldCheck size={12} className="text-ok" /> Read in place · never copied</div>
        </Panel>

        <Panel title="Change data capture" icon={<Radio size={15} />} accent="#2f6dff">
          <span className={clsx('inline-flex w-fit items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-semibold', l.cdc.enabled ? 'bg-ok/10 text-ok' : 'bg-ink-900/[0.05] text-ink-500')}>
            <span className={clsx('h-1.5 w-1.5 rounded-full', l.cdc.enabled && 'animate-pulse')} style={{ background: l.cdc.enabled ? '#1aa251' : '#98a0ad' }} />{l.cdc.enabled ? 'Capturing' : 'Off'}
          </span>
          <div className="mt-4 flex items-end gap-2">
            <span className="font-display text-[36px] font-bold leading-none text-ink-900">{(l.cdc.changes ?? 0).toLocaleString()}</span>
            <span className="mb-1 text-[11.5px] text-ink-500">changes to date</span>
          </div>
          <div className="mt-auto border-t border-ink-900/[0.06] pt-3 text-[10.5px] text-ink-400">Last sync · {l.cdc.last_sync ? new Date(l.cdc.last_sync).toLocaleString() : 'never'}</div>
        </Panel>

        <Panel title="Golden evaluation" icon={<Target size={15} />} accent="#1aa251">
          {goldenPct != null ? (
            <>
              <div className="flex items-end gap-2">
                <span className="font-display text-[36px] font-bold leading-none" style={{ color: goldenPct >= 80 ? '#1aa251' : '#c77b08' }}>{goldenPct}%</span>
                <span className="mb-1 text-[11.5px] text-ink-500">tests pass</span>
              </div>
              <div className="mt-2.5 flex flex-wrap gap-1">
                {Array.from({ length: g.golden_total }).map((_: unknown, i: number) => (
                  <span key={i} className="h-2 w-5 rounded-full" style={{ background: i < g.golden_pass ? '#1aa251' : 'rgba(226,59,59,0.22)' }} />
                ))}
              </div>
              <div className="mt-2 text-[11px] text-ink-400">{g.golden_pass}/{g.golden_total} passing{g.golden_score != null ? ` · ${Math.round(g.golden_score * 100)}% avg score` : ''}</div>
            </>
          ) : <div className="text-[12px] text-ink-400">No golden tests run yet.</div>}
          <div className="mt-auto flex items-center justify-between border-t border-ink-900/[0.06] pt-3 text-[12px] text-ink-600">Avg answer confidence <b className="text-ink-900">{l.avg_confidence != null ? `${l.avg_confidence}%` : '—'}</b></div>
        </Panel>
      </div>

      {/* breakdowns */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Breakdown title="Concepts by type" icon={<Boxes size={14} />} data={l.by_type} colorMap={TYPE_COLOR} total={l.concepts} />
        <Breakdown title="Governance status" icon={<ShieldCheck size={14} />} data={l.by_status} colorMap={STATUS_COLOR} total={l.concepts} />
      </div>

      {/* answers */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[1.5fr_1fr]">
        <Panel title="Governed answers" icon={<Activity size={15} />} accent="#2f6dff" right={<span className="font-display text-[20px] font-bold tabular-nums text-ink-900">{answers.length}</span>}>
          <div className="text-[11px] text-ink-400">Daily volume · last 14 days</div>
          <div className="mt-auto pt-2">
            <Sparkline data={trend.length ? trend : [0, 0]} width={640} height={84} color="#2f6dff" className="w-full" />
          </div>
        </Panel>
        <Panel title="Answers by outcome" icon={<ScrollText size={15} />} accent="#7c5cdb">
          <div className="space-y-2.5">
            {outcomes.length === 0 && <div className="text-[12px] text-ink-400">No answers yet.</div>}
            {outcomes.map(([k, n]: any) => {
              const tone = OUTCOME_COLOR[k] || '#697079'
              const pct = answers.length ? Math.round((n / answers.length) * 100) : 0
              return (
                <div key={k}>
                  <div className="mb-1 flex items-center justify-between text-[12px]"><span className="inline-flex items-center gap-1.5 font-medium text-ink-700"><span className="h-2 w-2 rounded-full" style={{ background: tone }} />{k.replace(/_/g, ' ')}</span><span className="tabular-nums text-ink-400">{n} · {pct}%</span></div>
                  <div className="h-2 overflow-hidden rounded-full bg-paper-100"><div className="h-full rounded-full" style={{ width: `${pct}%`, background: tone }} /></div>
                </div>
              )
            })}
          </div>
        </Panel>
      </div>
    </>
  )
}

/* ─────────────────────────── USER VIEW ─────────────────────────── */
function UserView({ user: u, answers, onBack }: { user: any; answers: any[]; onBack: () => void }) {
  const mine = answers.filter((a) => a.consumer === u.email)
  const trend = useMemo(() => dailyCounts(mine), [mine])
  const tone = ROLE_TONE[u.role] || '#697079'
  const outcomes = useMemo(() => {
    const m: Record<string, number> = {}
    for (const a of mine) m[a.outcome] = (m[a.outcome] || 0) + 1
    return Object.entries(m).sort((a, b) => b[1] - a[1])
  }, [mine])

  return (
    <>
      <div className="flex flex-wrap items-center gap-3">
        <button onClick={onBack} className="inline-flex items-center gap-1.5 rounded-lg border border-ink-900/[0.12] bg-white px-3 py-2 text-[12.5px] font-semibold text-ink-700 hover:border-brand-500/40"><ArrowLeft size={14} /> Platform</button>
        <span className="flex h-9 w-9 items-center justify-center rounded-full text-[13px] font-bold uppercase text-white" style={{ background: tone }}>{u.name?.[0]}</span>
        <div><div className="font-serif text-[20px] font-semibold text-ink-900">{u.name}</div><div className="text-[11px] uppercase tracking-wide" style={{ color: tone }}>{u.role} · {u.email}</div></div>
      </div>

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3">
        <KpiCard icon={<ScrollText size={18} />} value={mine.length} label="Governed answers" spark={trend} tone={tone} />
        <KpiCard icon={<Target size={18} />} value={u.avg_confidence != null ? `${u.avg_confidence}%` : '—'} label="Avg confidence" tone="#1aa251" />
        <KpiCard icon={<ShieldCheck size={18} />} value={outcomes.find((o) => o[0] === 'answered')?.[1] ?? 0} label="Answered" tone="#2f6dff" />
      </div>

      <div className="overflow-hidden rounded-2xl border border-ink-900/[0.07] bg-white shadow-card-soft">
        <div className="flex items-center gap-2 border-b border-ink-900/[0.06] px-5 py-3.5 text-[13.5px] font-semibold text-ink-900"><ScrollText size={15} className="text-brand-500" /> Recent questions</div>
        <div className="overflow-x-auto">
          <table className="w-full text-[12.5px]">
            <tbody>
              {mine.slice(0, 12).map((e, i) => (
                <tr key={i} className="border-b border-ink-900/[0.04] last:border-0 hover:bg-paper-50">
                  <td className="max-w-[520px] truncate px-5 py-2.5 text-ink-800">{e.question}</td>
                  <td className="px-4 py-2.5"><span className="inline-flex items-center gap-1.5 rounded-md px-2 py-0.5 text-[11px] font-semibold" style={{ background: `${OUTCOME_COLOR[e.outcome] || '#697079'}16`, color: OUTCOME_COLOR[e.outcome] || '#697079' }}>{(e.outcome ?? '').replace(/_/g, ' ')}</span></td>
                  <td className="px-4 py-2.5 text-right tabular-nums text-ink-500">{Math.round((e.confidence ?? 0) * 100)}%</td>
                </tr>
              ))}
              {mine.length === 0 && <tr><td className="px-5 py-8 text-center text-ink-400">No questions asked yet.</td></tr>}
            </tbody>
          </table>
        </div>
      </div>
    </>
  )
}

/* ─────────────────────────── shared bits ─────────────────────────── */
function KpiCard({ icon, value, label, tone, hint, pct, spark, sub, onClick }: { icon: any; value: any; label: string; tone: string; hint?: string; pct?: number; spark?: number[]; sub?: string; onClick?: () => void }) {
  return (
    <div onClick={onClick} className={clsx('group relative flex h-full flex-col overflow-hidden rounded-2xl border border-ink-900/[0.07] bg-white p-4 shadow-card-soft transition-all duration-200 hover:-translate-y-0.5 hover:border-ink-900/[0.12] hover:shadow-card-hover', onClick && 'cursor-pointer')}>
      <div className="pointer-events-none absolute -right-8 -top-8 h-20 w-20 rounded-full blur-2xl opacity-70 transition-opacity duration-300 group-hover:opacity-100" style={{ background: `${tone}26` }} />
      <div className="relative flex items-start justify-between gap-2">
        <span className="flex h-9 w-9 items-center justify-center rounded-xl text-white shadow-glow" style={{ background: `linear-gradient(135deg,${tone},${tone}bb)` }}>{icon}</span>
        {hint && <span className="mt-0.5 rounded-full bg-ink-900/[0.05] px-2 py-0.5 text-[9.5px] font-semibold uppercase tracking-wide text-ink-500">{hint}</span>}
      </div>
      <div className="relative mt-3 font-display text-[26px] font-bold leading-none tracking-tight tabular-nums text-ink-900">{value}</div>
      <div className="relative mt-1 text-[11.5px] font-medium text-ink-500">{label}</div>
      <div className="relative mt-auto pt-3">
        {pct != null ? (
          <>
            <div className="h-1.5 overflow-hidden rounded-full bg-paper-100"><div className="h-full rounded-full transition-all duration-700" style={{ width: `${Math.min(100, pct)}%`, background: `linear-gradient(90deg,${tone},${tone}bb)` }} /></div>
            {sub && <div className="mt-1.5 text-[10px] text-ink-400">{sub}</div>}
          </>
        ) : spark && spark.some((v) => v > 0) ? (
          <div className="-mb-1"><Sparkline data={spark} width={170} height={30} color={tone} className="w-full" /></div>
        ) : sub ? (
          <div className="flex items-center gap-1.5 text-[10px] text-ink-400"><span className="h-1 w-1 rounded-full" style={{ background: tone }} />{sub}</div>
        ) : null}
      </div>
    </div>
  )
}

function MiniStat({ icon, label, value, tone, pct, note }: { icon: any; label: string; value: any; tone: string; pct?: number; note?: string }) {
  return (
    <div className="rounded-2xl border border-ink-900/[0.07] bg-white p-4 shadow-card-soft">
      <div className="flex items-center justify-between">
        <span className="flex h-8 w-8 items-center justify-center rounded-lg" style={{ background: `${tone}14`, color: tone }}>{icon}</span>
        <span className="font-display text-[24px] font-bold tabular-nums" style={{ color: tone }}>{value}</span>
      </div>
      <div className="mt-2 text-[12.5px] font-medium text-ink-700">{label}</div>
      {note && <div className="text-[10.5px] text-ink-400">{note}</div>}
      {pct != null && <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-paper-100"><div className="h-full rounded-full" style={{ width: `${Math.min(100, pct)}%`, background: tone }} /></div>}
    </div>
  )
}

function Badge({ children, tone }: { children: any; tone: string }) {
  return <span className="inline-flex items-center gap-1.5 rounded-md px-2 py-0.5 text-[11px] font-semibold" style={{ background: `${tone}16`, color: tone }}>{children}</span>
}

function Panel({ title, icon, right, children, accent }: { title: string; icon: any; right?: any; children: any; accent?: string }) {
  return (
    <div className="relative flex h-full flex-col overflow-hidden rounded-2xl border border-ink-900/[0.07] bg-white p-5 shadow-card-soft">
      {accent && <div className="pointer-events-none absolute -right-12 -top-14 h-36 w-36 rounded-full blur-3xl opacity-60" style={{ background: `${accent}1f` }} />}
      <div className="relative mb-3 flex items-center justify-between">
        <div className="flex items-center gap-2 text-[13px] font-semibold text-ink-900"><span style={{ color: accent || '#2f6dff' }}>{icon}</span>{title}</div>
        {right}
      </div>
      <div className="relative flex flex-1 flex-col">{children}</div>
    </div>
  )
}

function Breakdown({ title, icon, data, colorMap, total }: { title: string; icon: any; data?: Record<string, number>; colorMap: Record<string, string>; total: number }) {
  const rows = Object.entries(data || {}).sort((a, b) => b[1] - a[1])
  return (
    <Panel title={title} icon={icon}>
      <div className="space-y-3">
        {rows.length === 0 && <div className="text-[12px] text-ink-400">No data.</div>}
        {rows.map(([k, n]) => {
          const tone = colorMap[k] || '#697079'
          const pct = total ? Math.round((n / total) * 100) : 0
          return (
            <div key={k}>
              <div className="mb-1 flex items-center justify-between text-[12px]"><span className="inline-flex items-center gap-1.5 font-medium text-ink-700"><span className="h-2 w-2 shrink-0 rounded-full" style={{ background: tone }} />{k}</span><span className="tabular-nums text-ink-400">{n} · {pct}%</span></div>
              <div className="h-2.5 overflow-hidden rounded-full bg-paper-100"><div className="h-full rounded-full transition-all duration-500" style={{ width: `${pct}%`, background: `linear-gradient(90deg,${tone},${tone}bb)` }} /></div>
            </div>
          )
        })}
      </div>
    </Panel>
  )
}
