import { useState } from 'react'
import { Loader2, Trash2, TriangleAlert } from 'lucide-react'
import { ErrorNote } from './ui'
import type { HelixError } from '../lib/api'

/**
 * Delete, with the consequences shown before the second click.
 *
 * The server refuses any delete that would destroy dependent state and returns
 * **what** it would destroy, counted and named. That refusal is surfaced as a
 * second question rather than swallowed: the operator is usually right that
 * they want the thing gone, and they should see what it costs before saying so
 * again.
 *
 * Used by lakes, products and connections, so the flow is identical everywhere.
 * A per-screen dialog would drift — and the screen that drifts is the one where
 * somebody deletes a compiled lake believing it was empty.
 */
export function DeleteDialog({
  what,
  name,
  onDelete,
  onDone,
  onCancel,
  detail,
}: {
  /** "lake", "product", "source" — used in the prose. */
  what: string
  name: string
  /** Resolves when deleted; throws a HelixError carrying `details` on refusal. */
  onDelete: (force: boolean) => Promise<unknown>
  onDone: () => void
  onCancel: () => void
  /** What is lost that the server cannot know — e.g. "and every product in it". */
  detail?: string
}) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<HelixError | null>(null)
  const [consequences, setConsequences] = useState<any>(null)

  async function run(force: boolean) {
    setBusy(true)
    setError(null)
    try {
      await onDelete(force)
      onDone()
    } catch (e) {
      const err = e as HelixError
      const d = (err as any)?.details
      // A refusal that itemises what it is protecting becomes the second
      // question. Anything else is a real error and is shown as one.
      if (d?.named || d?.total_rows) setConsequences(d)
      else setError(err)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 grid place-items-center p-4">
      <div className="absolute inset-0 bg-ink-900/25 backdrop-blur-[2px]" onClick={onCancel} />
      <div
        role="dialog"
        aria-modal="true"
        aria-label={`Delete ${what}`}
        className="relative w-full max-w-[520px] overflow-hidden rounded-2xl border border-ink-900/10 bg-white shadow-overlay"
      >
        <div className="px-5 py-4">
          <h3 className="font-serif text-[18px] text-ink-900">
            {consequences ? `${name} is not empty` : `Delete ${name}?`}
          </h3>

          {!consequences ? (
            <p className="mt-2 text-[12.5px] leading-relaxed text-ink-600">
              The {what} is removed{detail ? `, ${detail}` : ''}. The ledger keeps the record
              of what existed and when it went — deleting the object does not delete its
              history.
            </p>
          ) : (
            <>
              <p className="mt-2 text-[12.5px] leading-relaxed text-ink-600">
                Deleting it destroys the following, and the provenance of anything that
                cited them goes with it.
              </p>
              <div className="mt-3 overflow-hidden rounded-lg border border-warn/25 bg-warn/[0.05]">
                {(consequences.named ?? []).map((c: any) => (
                  <div
                    key={c.what}
                    className="flex items-center justify-between border-b border-ink-900/[0.05] px-3 py-1.5 text-[12px] last:border-0"
                  >
                    <span className="text-ink-700">
                      {c.what}
                      {c.count === 1 ? '' : 's'}
                    </span>
                    <span className="font-mono text-ink-800">{c.count}</span>
                  </div>
                ))}
                {consequences.other_rows > 0 && (
                  <div className="flex items-center justify-between px-3 py-1.5 text-[12px] text-ink-500">
                    <span>other related records</span>
                    <span className="font-mono">{consequences.other_rows}</span>
                  </div>
                )}
              </div>
              <p className="mt-2.5 flex items-start gap-1.5 text-[11.5px] leading-relaxed text-ink-500">
                <TriangleAlert size={13} className="mt-0.5 shrink-0 text-warn" />
                <span>
                  <em>Where did this number come from?</em> is asked precisely when somebody
                  is disputing it. This cannot be undone.
                </span>
              </p>
            </>
          )}

          {error && (
            <div className="mt-3">
              <ErrorNote error={error} />
            </div>
          )}
        </div>

        <div className="flex items-center justify-end gap-2 border-t border-ink-900/[0.07] bg-paper-50 px-5 py-3">
          <button className="btn btn-light" onClick={onCancel} disabled={busy}>
            Cancel
          </button>
          <button
            className="btn btn-brand"
            disabled={busy}
            onClick={() => run(Boolean(consequences))}
          >
            {busy ? <Loader2 size={14} className="animate-spin" /> : <Trash2 size={14} />}
            {consequences ? 'Delete anyway' : 'Delete'}
          </button>
        </div>
      </div>
    </div>
  )
}
