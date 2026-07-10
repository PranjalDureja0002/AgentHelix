import { useEffect, useState } from 'react'
import { BadgeCheck, FileText, GitBranch, Link2, ShieldCheck, Boxes } from 'lucide-react'
import { Donut, TabHeader } from '../../components/ui'
import { apiGet } from '../../lib/api'
import { useSession } from '../../lib/session'
import { useAsync } from '../../lib/useAsync'

const TYPE_COLOR: Record<string, string> = {
  'Source Table': '#3ba7f0', 'Source View': '#3ba7f0', Entity: '#1aa251', Metric: '#7c5cdb',
  'Glossary Term': '#a78bfa', 'Business Rule': '#e6a53a', 'Anti-Pattern': '#ff6b6b',
  Reference: '#6366f1', Document: '#0d9488', Playbook: '#c77b08',
}
const STATUS_COLOR: Record<string, string> = {
  draft: '#697079', in_review: '#c77b08', approved: '#2f6dff', published: '#1aa251', deprecated: '#ff6b6b',
}
const scoreColor = (s: number) => (s >= 75 ? '#1aa251' : s >= 50 ? '#c77b08' : '#ff6b6b')

export function TrustTab() {
  const persona = useSession((s) => s.persona)
  const bundles = useAsync<any[]>(() => apiGet('/bundles'), [persona.email])
  const [bundleId, setBundleId] = useState<number | ''>('')
  useEffect(() => {
    if (bundleId === '' && bundles.data?.length) {
      const best = [...bundles.data].sort((a, b) => (b.concepts || 0) - (a.concepts || 0))[0]
      setBundleId(best.id)
    }
  }, [bundles.data, bundleId])
  const q = useAsync<any>(() => (bundleId ? apiGet(`/bundles/${bundleId}/quality`) : Promise.resolve(null)), [bundleId, persona.email])
  const d = q.data

  return (
    <div className="space-y-7">
      <TabHeader
        eyebrow="Context Trust"
        title={<>Is your context <span className="text-sheen">trustworthy</span>?</>}
        sub="Freshness, coverage, human verification, and link health of the Context Lake — the governance scorecard that tells leadership how much to trust what the agents consume."
        right={
          <select value={bundleId} onChange={(e) => setBundleId(Number(e.target.value))}
            className="rounded-lg border border-ink-900/[0.12] bg-paper-50 px-3 py-2 text-[13px] focus:outline-none">
            {(bundles.data ?? []).map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
          </select>
        }
      />

      {!d ? (
        <div className="text-[13px] text-ink-400">Loading scorecard…</div>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-[280px_1fr]">
            {/* trust score */}
            <div className="flex flex-col items-center justify-center rounded-2xl border border-ink-900/[0.08] bg-white p-6 shadow-card-soft">
              <Donut value={d.trust_score} size={150} stroke={13} color={scoreColor(d.trust_score)}
                center={<><div className="font-display text-[40px] font-bold" style={{ color: scoreColor(d.trust_score) }}>{d.trust_score}</div><div className="text-[11px] font-semibold uppercase tracking-wide text-ink-400">Trust score</div></>} />
              <div className="mt-3 text-center text-[12px] text-ink-500">Weighted from verification, documentation, and link health.</div>
            </div>

            {/* metric tiles */}
            <div className="grid grid-cols-2 gap-3.5 sm:grid-cols-3">
              <Tile icon={<Boxes size={16} />} label="Concepts" value={d.total_concepts} tone="#2f6dff" />
              <Tile icon={<BadgeCheck size={16} />} label="Verified" value={`${d.verified_pct}%`} sub={`${d.verified} of ${d.total_concepts}`} tone="#1aa251" />
              <Tile icon={<Link2 size={16} />} label="Link health" value={`${d.link_health}%`} sub={`${d.broken_links} broken`} tone={d.link_health >= 90 ? '#1aa251' : '#c77b08'} />
              <Tile icon={<FileText size={16} />} label="Documented" value={`${d.described_pct}%`} sub={`${d.described} described`} tone="#7c5cdb" />
              <Tile icon={<GitBranch size={16} />} label="Graph links" value={d.links} sub={`${d.documents} documents`} tone="#0d9488" />
              <Tile icon={<ShieldCheck size={16} />} label="Ghost nodes" value={d.stubs} sub="unresolved links" tone={d.stubs > 0 ? '#c77b08' : '#697079'} />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            <Breakdown title="By concept type" data={d.by_type} colorMap={TYPE_COLOR} total={d.total_concepts} />
            <Breakdown title="By governance status" data={d.by_status} colorMap={STATUS_COLOR} total={d.total_concepts} />
          </div>

          {d.last_updated && (
            <div className="text-[12px] text-ink-400">Last change to the lake: {new Date(d.last_updated).toLocaleString()}</div>
          )}
        </>
      )}
    </div>
  )
}

function Tile({ icon, label, value, sub, tone }: { icon: any; label: string; value: any; sub?: string; tone: string }) {
  return (
    <div className="rounded-2xl border border-ink-900/[0.08] bg-white p-4 shadow-card-soft">
      <span className="flex h-9 w-9 items-center justify-center rounded-xl" style={{ background: `${tone}14`, color: tone, border: `1px solid ${tone}2e` }}>{icon}</span>
      <div className="mt-3 font-display text-[26px] font-bold leading-none tabular-nums" style={{ color: tone }}>{value}</div>
      <div className="mt-1 text-[12px] font-medium text-ink-500">{label}</div>
      {sub && <div className="text-[10.5px] text-ink-400">{sub}</div>}
    </div>
  )
}

function Breakdown({ title, data, colorMap, total }: { title: string; data: Record<string, number>; colorMap: Record<string, string>; total: number }) {
  const rows = Object.entries(data || {}).sort((a, b) => b[1] - a[1])
  return (
    <div className="rounded-2xl border border-ink-900/[0.08] bg-white p-5 shadow-card-soft">
      <div className="mb-3 text-[13px] font-semibold text-ink-900">{title}</div>
      <div className="space-y-2.5">
        {rows.map(([k, n]) => {
          const tone = colorMap[k] || '#697079'
          const pct = total ? Math.round((n / total) * 100) : 0
          return (
            <div key={k}>
              <div className="mb-1 flex items-center justify-between text-[12px]">
                <span className="font-medium text-ink-700">{k}</span>
                <span className="tabular-nums text-ink-400">{n} · {pct}%</span>
              </div>
              <div className="h-2 overflow-hidden rounded-full bg-paper-100">
                <div className="h-full rounded-full" style={{ width: `${pct}%`, background: tone }} />
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
