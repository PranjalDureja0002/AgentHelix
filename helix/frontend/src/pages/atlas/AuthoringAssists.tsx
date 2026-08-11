import { useState } from 'react'
import {
  Check,
  Loader2,
  Pencil,
  Sparkles,
  Tag,
  Terminal,
  TriangleAlert,
  X,
} from 'lucide-react'

import { api, useApi, type HelixError } from '../../lib/api'
import { Badge, Chip, Empty, ErrorNote, Loading, cx } from '../../components/ui'
import { GlassCard } from '../../components/Glass'
import { EnrichDialog } from './EnrichDialog'

/**
 * AI-assisted authoring — drafted by a machine, decided by a human.
 *
 * **Every draft on this screen is a suggestion, and none of them is applied.**
 * That is why the three buttons are Accept, Edit and Reject rather than a
 * single Apply: an assist a steward always rewrites is a starting point, not
 * an accepted suggestion, and collapsing the two would let a useless assist
 * survive the 50% kill switch on the strength of being a decent first draft.
 *
 * **The rule/model split is shown, not hidden.** Grain, tags and query
 * patterns are derived from the schema — free, deterministic, re-checkable. A
 * model is asked for exactly one thing, the sentence, and only when it can add
 * something the table name does not already say. A steward reviewing thirty of
 * these needs to know which ones a machine guessed at, so the badge is on every
 * card rather than in a legend.
 */

function Verdict({ by }: { by: string }) {
  const derived = by === 'rule'
  return (
    <Badge tone={derived ? 'muted' : 'brand'}>
      {derived ? 'derived from the schema' : `drafted by ${by}`}
    </Badge>
  )
}

export function AuthoringAssists({ lakeId }: { lakeId: string }) {
  const { data, error, loading, reload } = useApi<any>(
    () => api.authoringAssists(lakeId, false),
    [lakeId],
  )
  const [busy, setBusy] = useState(false)
  const [runError, setRunError] = useState<HelixError | null>(null)
  const [lastRun, setLastRun] = useState<string | null>(null)
  const [editing, setEditing] = useState<string | null>(null)
  const [draftText, setDraftText] = useState('')
  const [enriching, setEnriching] = useState(false)

  async function run(useModel: boolean) {
    setBusy(true)
    setRunError(null)
    try {
      const r: any = await api.draftDescriptions(lakeId, {
        limit: 20,
        use_model: useModel,
      })
      setLastRun(
        r.drafted === 0
          ? 'Nothing to draft — every source table already carries a description, or a draft is already waiting below.'
          : `${r.drafted} drafted. ${r.model}`,
      )
      reload()
    } catch (e) {
      setRunError(e as HelixError)
    } finally {
      setBusy(false)
    }
  }

  async function decide(
    id: string,
    outcome: 'accepted' | 'edited' | 'rejected',
    description?: string,
  ) {
    setBusy(true)
    try {
      await api.decideAssist(id, { outcome, description })
      setEditing(null)
      reload()
    } catch (e) {
      setRunError(e as HelixError)
    } finally {
      setBusy(false)
    }
  }

  const assists: any[] = data?.assists ?? []
  const pending = assists.filter((a) => !a.decided_at)
  const rates: any[] = data?.accept_rates ?? []

  return (
    <div className="space-y-4">
      {enriching && (
        <EnrichDialog
          lakeId={lakeId}
          onClose={() => setEnriching(false)}
          onDone={reload}
        />
      )}

      {/* ---- the run controls, with the cost stated before the click ---- */}
      <GlassCard className="p-4">
        <div className="flex flex-wrap items-start gap-3">
          <Sparkles size={16} className="mt-0.5 shrink-0 text-brand-600" />
          <div className="min-w-0 flex-1">
            <div className="text-[13px] font-semibold text-ink-800">
              Draft what a schema cannot say
            </div>
            <p className="mt-1 max-w-[70ch] text-[11.5px] leading-relaxed text-ink-600">
              EXTRACT writes the schema. What it cannot write is the sentence a reader wants
              first — <em>what is one row of this, over what period, and what would I actually
              ask it</em>. Grain, tags and query patterns are derived from the source and cost
              nothing. Only the one-sentence description consults a model, and only where it can
              say something the table name does not.
            </p>
            <div className="mt-3 flex flex-wrap items-center gap-2">
              <button
                type="button"
                disabled={busy}
                onClick={() => run(false)}
                className="rounded-lg border border-ink-900/[0.14] px-3 py-1.5 text-[12px] font-medium text-ink-700 transition hover:border-brand-500 hover:text-brand-600 disabled:opacity-50"
              >
                Derive only — free
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => setEnriching(true)}
                className="btn-brand rounded-lg px-3.5 py-1.5 text-[12px] font-semibold disabled:opacity-50"
              >
                {busy ? (
                  <span className="flex items-center gap-2">
                    <Loader2 size={12} className="animate-spin" /> Drafting…
                  </span>
                ) : (
                  'Enrich descriptions…'
                )}
              </button>
              <span className="text-[11px] text-ink-500">
                Up to 20 per run, one batched call. Billed to whoever owns the model binding.
              </span>
            </div>
            {lastRun && (
              <p className="mt-2 rounded-md border border-ink-900/[0.08] bg-paper p-2 text-[11px] leading-relaxed text-ink-600">
                {lastRun}
              </p>
            )}
          </div>
        </div>
      </GlassCard>

      {runError && <ErrorNote error={runError} />}
      {error && <ErrorNote error={error} />}
      {loading && <Loading />}

      {/* ---- the kill switch, as a measurement ---- */}
      {rates.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {rates.map((r) => (
            <GlassCard
              key={r.assist_kind}
              className="flex-1 p-3"
              emphasis={r.accept_rate !== null && r.decided >= 20 && r.accept_rate < 0.5 ? 'strong' : 'none'}
            >
              <div className="flex items-baseline gap-2">
                <span
                  className="text-[20px] font-semibold leading-none text-ink-800"
                  style={{ fontVariantNumeric: 'tabular-nums' }}
                >
                  {r.accept_rate === null ? '—' : `${Math.round(r.accept_rate * 100)}%`}
                </span>
                <span className="text-[11.5px] font-medium text-ink-700">accepted outright</span>
              </div>
              <p className="mt-1 text-[10.5px] leading-snug text-ink-500">
                {r.accepted} accepted · {r.edited} edited · {r.rejected} rejected. An edit counts
                against the rate: a draft always rewritten is a starting point, not an accepted
                suggestion.
              </p>
              <p
                className={cx(
                  'mt-1.5 text-[10.5px] font-medium',
                  r.kill_switch.startsWith('below') ? 'text-danger' : 'text-ink-400',
                )}
              >
                {r.kill_switch.startsWith('below') && (
                  <TriangleAlert size={10} className="mr-1 inline" />
                )}
                {r.kill_switch}
              </p>
            </GlassCard>
          ))}
        </div>
      )}

      {/* ---- the queue ---- */}
      {!loading && pending.length === 0 && (
        <Empty
          title="Nothing waiting on you"
          detail="Run a pass above to draft descriptions for source tables that still carry the mechanical one EXTRACT wrote."
        />
      )}

      <div className="space-y-2">
        {pending.map((a) => {
          const s = a.suggestion || {}
          const isEditing = editing === a.id
          return (
            <GlassCard key={a.id} className="p-4">
              <div className="flex flex-wrap items-center gap-2">
                <code className="font-mono text-[11px] text-ink-500">{a.path}</code>
                <Verdict by={s.description_by || 'rule'} />
                {s.grain_unknown && (
                  <Badge tone="warn">grain not declared by the source</Badge>
                )}
              </div>

              {/* Before and after, side by side. A suggestion shown without
                  what it replaces asks a steward to remember the old text. */}
              <div className="mt-3 grid gap-3 md:grid-cols-2">
                <div>
                  <div className="pb-1 text-[10.5px] uppercase tracking-wide text-ink-400">
                    now
                  </div>
                  <p className="rounded-md border border-ink-900/[0.07] bg-ink-900/[0.02] p-2 text-[11.5px] leading-relaxed text-ink-500">
                    {a.current_description || <em>no description</em>}
                  </p>
                </div>
                <div>
                  <div className="pb-1 text-[10.5px] uppercase tracking-wide text-[#B03E02]">
                    proposed
                  </div>
                  {isEditing ? (
                    <textarea
                      value={draftText}
                      onChange={(e) => setDraftText(e.target.value)}
                      rows={3}
                      className="w-full rounded-md border border-brand-500 bg-paper p-2 text-[11.5px] leading-relaxed outline-none"
                    />
                  ) : (
                    <p className="rounded-md border border-pwc-logo-bright/25 bg-pwc-logo-bright/[0.05] p-2 text-[11.5px] leading-relaxed text-ink-800">
                      {s.description}
                    </p>
                  )}
                </div>
              </div>

              {/* What else lands on accept — never a surprise write. */}
              <div className="mt-3 space-y-1.5 text-[11px] text-ink-600">
                {s.lead && (
                  <div className="flex gap-2">
                    <Pencil size={11} className="mt-0.5 shrink-0 text-ink-400" />
                    <span>
                      <span className="text-ink-400">leads the body: </span>
                      {s.lead}
                    </span>
                  </div>
                )}
                {(s.tags || []).length > 0 && (
                  <div className="flex flex-wrap items-center gap-1.5">
                    <Tag size={11} className="shrink-0 text-ink-400" />
                    {s.tags.map((t: string) => (
                      <Chip key={t} variant="hollow">
                        {t}
                      </Chip>
                    ))}
                  </div>
                )}
                {(s.query_patterns || []).length > 0 && (
                  <details>
                    <summary className="flex cursor-pointer items-center gap-2 text-ink-500">
                      <Terminal size={11} className="text-ink-400" />
                      {s.query_patterns.length} query pattern
                      {s.query_patterns.length === 1 ? '' : 's'} — every column named exists on
                      the table
                    </summary>
                    <div className="mt-1.5 space-y-1.5">
                      {s.query_patterns.map((p: string, i: number) => (
                        <pre
                          key={i}
                          className="overflow-x-auto rounded-md border border-ink-900/[0.07] bg-ink-900/[0.02] p-2 font-mono text-[10.5px] leading-relaxed text-ink-600"
                        >
                          {p}
                        </pre>
                      ))}
                    </div>
                  </details>
                )}
              </div>

              <div className="mt-3 flex flex-wrap items-center gap-2">
                {isEditing ? (
                  <>
                    <button
                      type="button"
                      disabled={busy || !draftText.trim()}
                      onClick={() => decide(a.id, 'edited', draftText.trim())}
                      className="btn-brand rounded-lg px-3 py-1.5 text-[12px] font-semibold disabled:opacity-50"
                    >
                      Save my wording
                    </button>
                    <button
                      type="button"
                      onClick={() => setEditing(null)}
                      className="rounded-lg border border-ink-900/[0.14] px-3 py-1.5 text-[12px] text-ink-600"
                    >
                      Cancel
                    </button>
                  </>
                ) : (
                  <>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => decide(a.id, 'accepted')}
                      className="btn-brand inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[12px] font-semibold disabled:opacity-50"
                    >
                      <Check size={12} /> Accept
                    </button>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => {
                        setEditing(a.id)
                        setDraftText(s.description || '')
                      }}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-ink-900/[0.14] px-3 py-1.5 text-[12px] text-ink-700 transition hover:border-brand-500 hover:text-brand-600 disabled:opacity-50"
                    >
                      <Pencil size={12} /> Edit
                    </button>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => decide(a.id, 'rejected')}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-ink-900/[0.14] px-3 py-1.5 text-[12px] text-ink-600 transition hover:border-danger hover:text-danger disabled:opacity-50"
                    >
                      <X size={12} /> Reject
                    </button>
                    <span className="ml-auto text-[10.5px] text-ink-400">
                      Accept and Edit write a new revision. The prior text is retained.
                    </span>
                  </>
                )}
              </div>
            </GlassCard>
          )
        })}
      </div>
    </div>
  )
}
