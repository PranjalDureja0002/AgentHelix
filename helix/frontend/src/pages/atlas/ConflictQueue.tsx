import { useState } from 'react'
import { ArrowLeftRight, CircleCheck, Layers, Loader2, PauseCircle, TriangleAlert } from 'lucide-react'

import { api, useApi, type HelixError } from '../../lib/api'
import { Badge, Chip, Empty, ErrorNote, Section, cx } from '../../components/ui'
import { MediationDrawer } from '../../components/MediationDrawer'

/**
 * The conflict queue — every unsettled question about whether two systems are
 * describing the same thing.
 *
 * The headline is deliberately the **state breakdown**, not a ranked list. A
 * queue whose parked pile grows faster than its decided pile is telling you
 * something about the evidence you are giving people, and a list sorted by
 * confidence hides exactly that.
 *
 * `Apply decisions` is separated from deciding, and says why it is refusing
 * when it refuses. Unification will not run while any question is open, and a
 * disabled button with no explanation is how a team concludes the product is
 * broken.
 */

interface Row {
  id: string
  conflict_type: string
  state: string
  confidence: number | null
  measured_pct: number | null
  proposed_action: string
  left_ref: string
  right_ref: string
  decided: boolean
  decision_reason: string | null
  measurement_error: string | null
}

const STATE_TONE: Record<string, 'brand' | 'ok' | 'warn' | 'muted' | 'danger'> = {
  proposed: 'brand',
  approved: 'ok',
  rejected: 'muted',
  parked: 'warn',
}

export function ConflictQueue({ lakeId }: { lakeId: string }) {
  const { data, error, loading, reload } = useApi<{
    proposals: Row[]
    counts: Record<string, number>
    open: number
  }>(() => api.reconciliationQueue(lakeId), [lakeId])

  const [openId, setOpenId] = useState<string | null>(null)
  const [applying, setApplying] = useState(false)
  const [applyError, setApplyError] = useState<HelixError | null>(null)
  const [applied, setApplied] = useState<{ canonical_entities: number; bridges: number } | null>(
    null,
  )

  async function apply() {
    setApplying(true)
    setApplyError(null)
    try {
      setApplied((await api.unifyLake(lakeId)) as any)
      reload()
    } catch (e) {
      setApplyError(e as HelixError)
    } finally {
      setApplying(false)
    }
  }

  const rows = data?.proposals ?? []
  const counts = data?.counts ?? {}

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-3 rounded-xl border border-ink-900/[0.08] bg-paper px-4 py-3">
        <ArrowLeftRight size={16} className="text-brand-600" />
        <span className="text-[12.5px] leading-relaxed text-ink-600">
          Where two systems might be describing the same thing. Every one carries a number counted
          against the sources — never a model's estimate.
        </span>
      </div>

      {error && <ErrorNote error={error} />}
      {loading && (
        <div className="flex items-center gap-2 px-1 py-6 text-[12.5px] text-ink-500">
          <Loader2 size={14} className="animate-spin" /> Reading the queue…
        </div>
      )}

      {data && (
        <>
          <div className="grid gap-3 sm:grid-cols-4">
            {(['proposed', 'approved', 'parked', 'rejected'] as const).map((s) => (
              <div
                key={s}
                className={cx(
                  'rounded-xl border p-3',
                  s === 'proposed' && (counts[s] ?? 0) > 0
                    ? 'border-pwc-logo-bright/40 bg-pwc-logo-bright/[0.05]'
                    : 'border-ink-900/[0.08] bg-paper',
                )}
              >
                <div className="figure text-[24px] leading-none text-ink-800">
                  {counts[s] ?? 0}
                </div>
                <div className="mt-1 text-[11px] font-medium capitalize text-ink-600">{s}</div>
                {s === 'parked' && (
                  <div className="mt-0.5 text-[10.5px] leading-snug text-ink-400">
                    blocks nothing
                  </div>
                )}
              </div>
            ))}
          </div>

          {rows.length === 0 ? (
            <Empty
              title="No identity questions"
              detail="Either the sources share no candidate keys, or nothing has been extracted from more than one source into this lake yet."
            />
          ) : (
            <Section
              title="Questions"
              icon={<Layers size={15} />}
              sub={`${data.open} still open`}
            >
              <div className="space-y-2">
                {rows.map((r) => (
                  <button
                    key={r.id}
                    type="button"
                    onClick={() => setOpenId(r.id)}
                    className="flex w-full items-center gap-3 rounded-lg border border-ink-900/[0.08] bg-paper p-3 text-left transition hover:border-pwc-logo-bright/50 hover:shadow-sm"
                  >
                    <span className="min-w-0 flex-1">
                      <span className="flex flex-wrap items-center gap-1.5">
                        <Badge tone={STATE_TONE[r.state] ?? 'muted'}>{r.state}</Badge>
                        <Chip variant="hollow">{r.conflict_type.replace(/_/g, ' ')}</Chip>
                        {r.state === 'parked' && (
                          <PauseCircle size={12} className="text-ink-400" />
                        )}
                      </span>
                      <span className="mt-1 block truncate font-mono text-[11px] text-ink-600">
                        {r.left_ref} <span className="text-ink-400">↔</span> {r.right_ref}
                      </span>
                      {r.decision_reason && (
                        <span className="mt-0.5 block truncate text-[11px] italic text-ink-500">
                          “{r.decision_reason}”
                        </span>
                      )}
                    </span>
                    <span className="shrink-0 text-right">
                      {r.measured_pct !== null ? (
                        <>
                          <span className="figure text-[18px] leading-none text-ink-800">
                            {r.measured_pct}%
                          </span>
                          <span className="mt-0.5 block text-[10px] text-ink-400">overlap</span>
                        </>
                      ) : (
                        <span className="flex items-center gap-1 text-[11px] text-warn">
                          <TriangleAlert size={11} /> unmeasured
                        </span>
                      )}
                    </span>
                  </button>
                ))}
              </div>
            </Section>
          )}

          {/* ---- applying, kept separate from deciding ---- */}
          {applyError && <ErrorNote error={applyError} />}
          {applied ? (
            <div className="flex items-start gap-2 rounded-xl border border-ok/30 bg-ok/[0.06] p-4">
              <CircleCheck size={16} className="mt-0.5 shrink-0 text-ok" />
              <div className="text-[12.5px] leading-relaxed text-ink-700">
                Applied — <span className="figure">{applied.canonical_entities}</span> canonical
                entities and <span className="figure">{applied.bridges}</span> bridges. The source
                records survive underneath, so “which system said this?” is still answerable.
              </div>
            </div>
          ) : (
            <div className="flex flex-wrap items-center gap-3 rounded-xl border border-ink-900/[0.08] bg-paper px-4 py-3">
              <span className="text-[11.5px] leading-relaxed text-ink-500">
                {data.open > 0
                  ? `${data.open} question${data.open === 1 ? '' : 's'} still open. Applying is refused until every one is decided or parked — an unresolved question must never be guessed past.`
                  : 'Every question is settled. Applying writes the approved decisions into the graph.'}
              </span>
              <button
                type="button"
                onClick={apply}
                disabled={applying || data.open > 0}
                className="btn-brand ml-auto shrink-0 rounded-lg px-4 py-2 text-[12.5px] font-semibold disabled:cursor-not-allowed disabled:opacity-50"
              >
                {applying ? (
                  <span className="flex items-center gap-2">
                    <Loader2 size={13} className="animate-spin" /> Applying…
                  </span>
                ) : (
                  'Apply decisions'
                )}
              </button>
            </div>
          )}
        </>
      )}

      {openId && (
        <MediationDrawer
          proposalId={openId}
          onClose={() => setOpenId(null)}
          onDecided={reload}
        />
      )}
    </div>
  )
}
