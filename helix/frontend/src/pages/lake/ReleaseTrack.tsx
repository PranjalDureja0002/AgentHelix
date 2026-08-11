import { useState } from 'react'
import { ArrowRight, Check, GitCommitVertical, Loader2, RotateCcw, Snowflake, Users } from 'lucide-react'
import { api, useApi, type HelixError } from '../../lib/api'
import { useMe } from '../../lib/session'
import { Badge, Chip, ErrorNote, Section, cx } from '../../components/ui'

/**
 * Dev → Test → Prod.
 *
 * The screen makes two things visible that are easy to state and easy to lose:
 *
 * **Dev is not a version.** It renders as a state on the product, above the
 * version list, labelled as the Lake itself. Showing it as an empty version row
 * would teach exactly the wrong model.
 *
 * **Maker ≠ checker is shown, not just enforced.** When you froze the
 * candidate, the promote control is replaced by a sentence explaining that a
 * second person must look — *static text, never a disabled button*. A disabled
 * button with no explanation reads as a broken product; a sentence teaches the
 * rule. The server refuses regardless, because the UI only reflects.
 */
export function ReleaseTrack({ productId }: { productId: string }) {
  const me = useMe()
  const { data, error, loading, reload } = useApi<any>(() => api.versionsFor(productId), [productId])
  const [busy, setBusy] = useState<string | null>(null)
  const [actionError, setActionError] = useState<HelixError | null>(null)
  const [reason, setReason] = useState('')

  const versions: any[] = data?.versions ?? []
  const dev = data?.dev
  const candidate = versions.find((v) => v.stage === 'test' && !v.promoted_at)
  const serving = versions.find((v) => v.serving)
  const rollbackTargets = versions.filter((v) => v.promoted_at && !v.serving)

  async function act(kind: string, fn: () => Promise<any>) {
    setBusy(kind)
    setActionError(null)
    try {
      await fn()
      setReason('')
      reload()
    } catch (e) {
      setActionError(e as HelixError)
    } finally {
      setBusy(null)
    }
  }

  const frozeIt = candidate && me?.user_id && candidate.frozen_by === me.user_id

  return (
    <Section
      title="Release track"
      icon={<GitCommitVertical size={15} />}
      sub="Meaning is versioned like software. A candidate is frozen, reviewed by someone else, and only then serves."
    >
      {loading && <div className="skeleton h-20 w-full" />}
      {error && <ErrorNote error={error} />}
      {actionError && (
        <div className="mb-4">
          <ErrorNote error={actionError} />
        </div>
      )}

      {data && (
        <div className="space-y-4">
          {/* Dev — a state, not a row. */}
          <div className="rounded-xl border border-ink-900/[0.08] bg-paper-50 p-4">
            <div className="flex flex-wrap items-center gap-2">
              <span className="h-2.5 w-2.5 rounded-full bg-ink-400" />
              <span className="font-display text-[14px] font-bold text-ink-900">Dev</span>
              <Chip title="Dev is the Lake, curated in place and always current.">the Lake itself</Chip>
              {dev?.manifest_digest && (
                <span className="font-mono text-[11px] text-ink-400">{dev.manifest_digest}</span>
              )}
              {dev?.published_at && <Badge tone="ok">published</Badge>}
            </div>
            <p className="mt-1.5 text-[11.5px] leading-relaxed text-ink-500">{dev?.note}</p>

            {!candidate && (
              <div className="mt-3 space-y-2">
                <input
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  placeholder="Why are you cutting a candidate? Recorded on the ledger."
                  className="field-input w-full text-[12.5px]"
                />
                <button
                  className="btn btn-brand !px-3 !py-1.5 !text-[12px]"
                  disabled={reason.trim().length < 8 || busy === 'freeze'}
                  onClick={() => act('freeze', () => api.freezeCandidate(productId, { reason }))}
                >
                  {busy === 'freeze' ? (
                    <Loader2 size={13} className="animate-spin" />
                  ) : (
                    <Snowflake size={13} />
                  )}
                  Freeze a Test candidate
                </button>
                <p className="text-[11px] leading-relaxed text-ink-400">
                  A freeze pins <strong>record time</strong> — the graph as it stood at that instant.
                  The Lake keeps moving; the candidate does not.
                </p>
              </div>
            )}
          </div>

          {versions.length === 0 && (
            <p className="text-[12.5px] text-ink-400">
              No versions yet. Everything so far is Dev, which is the normal state for something
              being built.
            </p>
          )}

          {versions.map((v) => (
            <div
              key={v.id}
              className={cx(
                'rounded-xl border p-4',
                v.serving
                  ? 'border-ok/25 bg-ok/[0.04]'
                  : v.stage === 'test' && !v.promoted_at
                    ? 'border-warn/30 bg-warn/[0.05]'
                    : 'border-ink-900/[0.08] bg-white',
              )}
            >
              <div className="flex flex-wrap items-center gap-2">
                <span
                  className="h-2.5 w-2.5 rounded-full"
                  style={{ background: v.stage === 'prod' ? '#1F3A5F' : '#B26A00' }}
                />
                <span className="font-display text-[14px] font-bold text-ink-900">{v.version}</span>
                <Badge tone={v.stage === 'prod' ? 'info' : 'warn'}>{v.stage}</Badge>
                {v.serving && <Badge tone="ok">serving</Badge>}
                <span className="ml-auto font-mono text-[10.5px] text-ink-400">
                  pinned {String(v.pinned_recorded_at ?? '').slice(0, 19)}
                </span>
              </div>

              {v.stage === 'test' && !v.promoted_at && (
                <div className="mt-3 border-t border-warn/20 pt-3">
                  {frozeIt ? (
                    // Static text, never a disabled button. A missing explanation
                    // reads as a broken product; this teaches the rule.
                    <div className="flex items-start gap-2.5">
                      <Users size={15} className="mt-0.5 shrink-0 text-ink-500" />
                      <div>
                        <div className="text-[12.5px] font-semibold text-ink-900">
                          You cannot promote this — you froze it.
                        </div>
                        <p className="mt-0.5 text-[11.5px] leading-relaxed text-ink-500">
                          Maker is not checker. The platform compares two identities rather than
                          reading a permission, so no role grant satisfies this: a second person has
                          to look at what you built. Ask a Workspace Admin to review the candidate.
                        </p>
                      </div>
                    </div>
                  ) : (
                    <div className="space-y-2">
                      <input
                        value={reason}
                        onChange={(e) => setReason(e.target.value)}
                        placeholder="Why is this fit to serve? Recorded verbatim on the ledger."
                        className="field-input w-full text-[12.5px]"
                      />
                      <button
                        className="btn btn-brand !px-3 !py-1.5 !text-[12px]"
                        disabled={reason.trim().length < 8 || busy === 'promote'}
                        onClick={() => act('promote', () => api.promoteVersion(v.id, { reason }))}
                      >
                        {busy === 'promote' ? (
                          <Loader2 size={13} className="animate-spin" />
                        ) : (
                          <ArrowRight size={13} />
                        )}
                        Promote to Prod
                      </button>
                      <p className="text-[11px] text-ink-400">
                        Frozen by someone else — you are the second pair of eyes.
                      </p>
                    </div>
                  )}
                </div>
              )}

              {v.promoted_at && !v.serving && (
                <div className="mt-2.5 flex flex-wrap items-center gap-2">
                  <span className="text-[11.5px] text-ink-400">Previously served.</span>
                  <button
                    className="btn btn-light !px-2.5 !py-1 !text-[11.5px]"
                    disabled={busy === 'rollback' || reason.trim().length < 8}
                    onClick={() =>
                      act('rollback', () =>
                        api.rollbackProduct(productId, { to_version_id: v.id, reason }),
                      )
                    }
                    title="Re-points this product at a previous signed version. A single-column update — no recompile."
                  >
                    <RotateCcw size={12} /> Roll back to {v.version}
                  </button>
                </div>
              )}

              {v.serving && (
                <p className="mt-2 text-[11.5px] leading-relaxed text-ink-500">
                  Live. Rollback re-points to a previous signed version in seconds — the previous
                  one never stopped being servable.
                </p>
              )}
            </div>
          ))}

          {rollbackTargets.length > 0 && (
            <p className="text-[11px] leading-relaxed text-ink-400">
              Rollback runs on the expedited lane: one Workspace Admin, loudly ledgered, with a
              mandatory post-hoc review inside 48 hours. Emergencies get a path, not an exemption.
            </p>
          )}
        </div>
      )}
    </Section>
  )
}
