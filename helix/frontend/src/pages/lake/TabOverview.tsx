import { useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import {
  Cable,
  Check,
  CheckCircle2,
  GitBranch,
  Layers,
  Loader2,
  ShieldAlert,
  Share2,
  SlidersHorizontal,
} from 'lucide-react'
import { api, type HelixError } from '../../lib/api'
import { Badge, Chip, Empty, ErrorNote, Metric, Section, Donut, cx } from '../../components/ui'

/** One lake's health, its sources and its shape, in a single glance. */
export function TabOverview() {
  const { lakeId, overview, reload } = useOutletContext<any>()
  const byType: any[] = overview?.concepts_by_type ?? []
  const byFamily: any[] = overview?.edges_by_family ?? []
  const cert: Record<string, number> = overview?.certification ?? {}
  const connections: any[] = overview?.connections ?? []
  const sel = overview?.source_selection

  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState<Set<string>>(new Set())
  const [saving, setSaving] = useState(false)
  const [selErr, setSelErr] = useState<HelixError | null>(null)

  async function saveSelection() {
    setSaving(true)
    setSelErr(null)
    try {
      await api.setLakeSources(lakeId, { connection_ids: [...draft] })
      setEditing(false)
      reload?.()
    } catch (e) {
      setSelErr(e as HelixError)
    } finally {
      setSaving(false)
    }
  }

  const totalConcepts = byType.reduce((s, t) => s + t.count, 0)
  const totalEdges = byFamily.reduce((s, f) => s + f.count, 0)
  const certified = cert.certified ?? 0
  const certPct = totalConcepts ? Math.round((certified / totalConcepts) * 100) : 0

  return (
    <div className="space-y-5">
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <Metric icon={<Share2 size={19} />} label="Concepts" value={totalConcepts} tone="brand" hint={`${byType.length} governed types in use`} />
        <Metric icon={<GitBranch size={19} />} label="Typed edges" value={totalEdges} tone="info" hint={`${byFamily.length} of the seven families`} />
        <Metric
          icon={<ShieldAlert size={19} />}
          label="Awaiting a decision"
          value={(overview?.open_reconciliation_proposals ?? 0) + (overview?.proposed_edges ?? 0)}
          tone={overview?.open_reconciliation_proposals || overview?.proposed_edges ? 'warn' : 'muted'}
          hint="Reconciliation + inferred edges — none auto-applied"
        />
        {/* "Bound sources: 3" on a lake nobody had bound anything to was the
            defect here: the query behind it had no filter of any kind, and the
            label made the number read as a decision. It now counts what this
            lake COMPILES FROM, and says when that is a default rather than a
            choice. */}
        <Metric
          icon={<Cable size={19} />}
          label="Sources chosen"
          value={sel ? `${sel.bound}` : connections.length}
          tone={sel && !sel.chosen ? 'warn' : 'ok'}
          hint={
            sel
              ? `of ${sel.available} your Catalogue offers`
              : 'read in place, never copied'
          }
        />
      </div>

      <div className="grid gap-5 lg:grid-cols-3">
        <Section
          className="lg:col-span-2"
          title="What this lake knows"
          icon={<Layers size={15} />}
          sub="Concepts by governed type. Registering a custom type is an approved act with an impact preview — ontology sprawl is the failure mode of every catalogue product."
        >
          {byType.length === 0 ? (
            <Empty title="No concepts yet." detail="Brief the Autopilot on the Compose tab to build this lake's meaning." />
          ) : (
            <div className="space-y-2">
              {byType.map((t) => (
                <Bar key={t.type} label={t.type} value={t.count} max={byType[0].count} />
              ))}
            </div>
          )}
        </Section>

        <Section title="Certification" icon={<CheckCircle2 size={15} />} sub="uncertified → steward_verified → certified">
          <div className="flex flex-col items-center gap-3 py-2">
            <Donut
              value={certPct}
              tone={certPct >= 60 ? 'ok' : certPct > 0 ? 'warn' : 'muted'}
              center={
                <>
                  <span className="font-display text-[22px] font-bold leading-none text-ink-900">{certPct}%</span>
                  <span className="mt-0.5 text-[10px] font-medium text-ink-400">certified</span>
                </>
              }
            />
            <div className="w-full space-y-1.5">
              {['certified', 'steward_verified', 'uncertified'].map((k) => (
                <div key={k} className="flex items-center justify-between text-[12px]">
                  <span className="text-ink-500">{k.replace('_', ' ')}</span>
                  <span className="font-semibold text-ink-800">{cert[k] ?? 0}</span>
                </div>
              ))}
            </div>
            <p className="text-[11px] leading-snug text-ink-400">
              A certificate that expires drops the concept to steward-verified — it does not vanish,
              because the audit question is <em>“was this certified in March?”</em>
            </p>
          </div>
        </Section>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <Section
          title="Edge families"
          icon={<GitBranch size={15} />}
          sub="Seven families: grounding · structure · governance · time · quality · expertise · consumption."
        >
          {byFamily.length === 0 ? (
            <Empty title="No edges yet." />
          ) : (
            <div className="flex flex-wrap gap-2">
              {byFamily.map((f) => (
                <Chip key={f.family} variant="light">
                  {f.family} · {f.count}
                </Chip>
              ))}
            </div>
          )}
        </Section>

        <Section
          title="Sources it compiles from"
          icon={<Cable size={15} />}
          sub={
            sel?.note ??
            'Capability flags, not promises — the UI shows what each connector truly supports.'
          }
          right={
            connections.length > 0 &&
            (editing ? (
              <div className="flex items-center gap-2">
                <button
                  className="btn btn-light !px-2.5 !py-1 !text-[11.5px]"
                  onClick={() => setEditing(false)}
                >
                  Cancel
                </button>
                <button
                  className="btn btn-brand !px-2.5 !py-1 !text-[11.5px]"
                  disabled={saving}
                  onClick={saveSelection}
                >
                  {saving ? <Loader2 size={12} className="animate-spin" /> : <Check size={12} />}
                  Save
                </button>
              </div>
            ) : (
              <button
                className="btn btn-light !px-2.5 !py-1 !text-[11.5px]"
                onClick={() => {
                  setDraft(new Set(connections.filter((c) => c.bound).map((c) => c.id)))
                  setSelErr(null)
                  setEditing(true)
                }}
              >
                <SlidersHorizontal size={12} /> Choose
              </button>
            ))
          }
          bodyClass="p-0"
        >
          {selErr && (
            <div className="px-5 pt-4">
              <ErrorNote error={selErr} />
            </div>
          )}
          {connections.length === 0 ? (
            <Empty
              title="Your Catalogue has no approved sources."
              detail="A Workspace Admin approves connectors in Catalogue → Connections. This lake can only choose from what is on that shelf."
            />
          ) : sel && !sel.chosen && !editing ? (
            /* Unchosen is not broken, it is unconfigured — and the difference
               is a picker rather than a number. The old behaviour attached
               every approved connector automatically, which made approving a
               source for a department the same act as binding it to a lake. */
            <Empty
              title="No sources chosen yet."
              detail={`Your Catalogue offers ${sel.available}. Pick the ones this lake should compile from — nothing is read until you do.`}
              action={
                <button
                  className="btn btn-brand"
                  onClick={() => {
                    setDraft(new Set())
                    setSelErr(null)
                    setEditing(true)
                  }}
                >
                  <SlidersHorizontal size={14} /> Choose sources
                </button>
              }
            />
          ) : (
            <ul className="divide-y divide-ink-900/[0.05]">
              {connections.map((c) => {
                const on = editing ? draft.has(c.id) : c.bound !== false
                return (
                <li
                  key={c.id}
                  className={cx(
                    'px-5 py-3',
                    editing && 'cursor-pointer hover:bg-paper-50',
                    !on && 'opacity-45',
                  )}
                  onClick={() => {
                    if (!editing) return
                    const next = new Set(draft)
                    next.has(c.id) ? next.delete(c.id) : next.add(c.id)
                    setDraft(next)
                  }}
                >
                  <div className="flex flex-wrap items-center gap-2">
                    {editing && (
                      <span
                        className={cx(
                          'grid h-3.5 w-3.5 shrink-0 place-items-center rounded border',
                          on ? 'border-brand-500 bg-brand-500 text-white' : 'border-ink-900/20',
                        )}
                        aria-hidden
                      >
                        {on && <Check size={9} strokeWidth={3} />}
                      </span>
                    )}
                    <span className="text-[13px] font-semibold text-ink-900">{c.name}</span>
                    {!editing && c.bound === false && (
                      <Chip
                        variant="hollow"
                        title="Reachable in this workspace, but this lake does not compile from it."
                      >
                        excluded
                      </Chip>
                    )}
                    <Badge tone={c.status === 'active' ? 'ok' : 'muted'}>{c.status}</Badge>
                    <Chip title="The declared capture tier. Freshness honesty is a feature — no fake 'live' badges.">
                      {c.capture_tier ?? 'T5'}
                    </Chip>
                    {c.read_only_verified && (
                      <Chip variant="brand" title="Read-only comes from the GRANT on the technical user, not from an OAuth scope — and it was verified, not assumed.">
                        read-only verified
                      </Chip>
                    )}
                  </div>
                  <div className="mt-1.5 flex flex-wrap gap-x-4 gap-y-0.5 text-[11px] text-ink-400">
                    <span>{c.objects} object(s) discovered</span>
                    {c.capabilities?.deletes_detectable === false && (
                      <span
                        className="text-warn"
                        title="A watermark poll cannot see deletions: a row that vanishes leaves no updated_at behind. Declared honestly rather than left to corrupt the lake silently."
                      >
                        deletions not detectable
                      </span>
                    )}
                  </div>
                </li>
                )
              })}
            </ul>
          )}
          {editing && (
            <p className="border-t border-ink-900/[0.06] px-5 py-3 text-[11.5px] leading-relaxed text-ink-500">
              {draft.size === 0
                ? 'Nothing selected. This lake will read no sources, and a compile against it is refused rather than quietly producing an empty graph.'
                : `${draft.size} of ${connections.length} selected. Products in this lake inherit the choice unless they have made one of their own.`}
            </p>
          )}
        </Section>
      </div>
    </div>
  )
}

function Bar({ label, value, max }: { label: string; value: number; max: number }) {
  const pct = max ? (value / max) * 100 : 0
  return (
    <div>
      <div className="flex items-baseline justify-between gap-3 text-[12.5px]">
        <span className="font-medium text-ink-700">{label}</span>
        <span className="font-display font-bold text-ink-900">{value}</span>
      </div>
      <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-ink-900/[0.06]">
        <div className="h-full rounded-full bg-pwc-logo-bright" style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}
