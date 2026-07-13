import { useState } from 'react'
import { ClipboardCheck, FileText, Lock, ScrollText, ShieldAlert } from 'lucide-react'
import { Badge, Empty, PanelHeader, PillButton, TabHeader } from '../../components/ui'
import { apiGet, apiPost } from '../../lib/api'
import { clsx } from '../../lib/format'
import { type Tone } from '../../lib/hues'
import { useSession } from '../../lib/session'
import { useAsync } from '../../lib/useAsync'

const OUTCOME_TONE: Record<string, Tone> = {
  answered: 'ok',
  masked_sensitivity: 'warn',
  gated_unapproved: 'warn',
  blocked_by_shield: 'danger',
  sql_error: 'danger',
  no_match: 'muted',
}

const fmtTime = (iso?: string) =>
  iso ? new Date(iso).toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' }) : '—'

export function LedgerTab() {
  const persona = useSession((s) => s.persona)
  const ledger = useAsync<any[]>(() => apiGet('/ledger?limit=100'), [persona.email])
  const crs = useAsync<any[]>(() => apiGet<any[]>('/change-requests').catch(() => []), [persona.email])
  const [open, setOpen] = useState<number | null>(null)

  return (
    <div className="space-y-7">
      <TabHeader
        eyebrow="Decision Ledger"
        title="Every answer, accountable"
        sub="An immutable activity log of every governed answer — who asked, when, which Context Lake and data sources were used, the governed SQL, and the outcome. Enterprise observability, regulator-ready by design."
      />

      {ledger.error ? (
        <AccessNotice error={ledger.error} />
      ) : (
        <div className="grid grid-cols-1 gap-5 xl:grid-cols-[1fr_360px]">
          <div className="overflow-hidden rounded-2xl border border-ink-900/[0.08] bg-white shadow-card-soft">
            <PanelHeader
              title="Ledger entries"
              icon={<ScrollText size={15} />}
              right={<span className="font-mono text-[11px] text-ink-400">{ledger.data?.length ?? 0} records</span>}
              className="border-b border-ink-900/[0.06]"
            />
            <div className="overflow-x-auto">
              <table className="w-full min-w-[880px] text-[12.5px]">
                <thead className="bg-paper-50 text-ink-500">
                  <tr>
                    {['#', 'Time', 'User', 'Question', 'Context Lake', 'Data Sources', 'Outcome', ''].map((h) => (
                      <th key={h} className="px-4 py-2.5 text-left font-mono text-[10px] uppercase tracking-wider">
                        {h}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {(ledger.data ?? []).map((e) => (
                    <>
                      <tr
                        key={e.id}
                        onClick={() => setOpen(open === e.id ? null : e.id)}
                        className="cursor-pointer border-t border-ink-900/[0.05] hover:bg-paper-50"
                      >
                        <td className="px-4 py-2.5 font-mono text-ink-400">{e.id}</td>
                        <td className="whitespace-nowrap px-4 py-2.5 text-ink-500">{fmtTime(e.created_at)}</td>
                        <td className="whitespace-nowrap px-4 py-2.5 text-ink-600">{(e.consumer ?? '').split('@')[0]}</td>
                        <td className="max-w-[260px] truncate px-4 py-2.5 text-ink-800">{e.question}</td>
                        <td className="whitespace-nowrap px-4 py-2.5 text-ink-600">{e.lake ?? '—'}</td>
                        <td className="px-4 py-2.5">
                          {(e.sources ?? []).length ? (
                            <span className="flex flex-wrap gap-1">
                              {(e.sources ?? []).map((s: string) => (
                                <span key={s} className="whitespace-nowrap rounded bg-ink-900/[0.05] px-1.5 py-0.5 text-[10.5px] text-ink-500">{s}</span>
                              ))}
                            </span>
                          ) : <span className="text-ink-300">—</span>}
                        </td>
                        <td className="px-4 py-2.5">
                          <Badge tone={OUTCOME_TONE[e.outcome] ?? 'muted'}>
                            {e.blocked_by_shield && <ShieldAlert size={11} />}
                            {e.outcome}
                          </Badge>
                        </td>
                        <td className="px-4 py-2.5 text-right text-ink-300">{open === e.id ? '−' : '+'}</td>
                      </tr>
                      {open === e.id && (
                        <tr key={`${e.id}-d`} className="border-t border-ink-900/[0.05] bg-paper-50/60">
                          <td colSpan={8} className="px-4 py-3">
                            <div className="space-y-2 text-[12.5px]">
                              <p className="text-ink-800">{e.answer}</p>
                              {e.generated_sql && (
                                <pre className="overflow-x-auto rounded-lg bg-ink-900 p-3 font-mono text-[11px] text-paper-100">
                                  {e.generated_sql}
                                </pre>
                              )}
                              <div className="flex flex-wrap gap-1.5">
                                {(e.retrieved ?? []).map((p: string) => (
                                  <span key={p} className="rounded bg-ink-900/[0.05] px-2 py-0.5 font-mono text-[10px] text-ink-500">
                                    {p}
                                  </span>
                                ))}
                              </div>
                            </div>
                          </td>
                        </tr>
                      )}
                    </>
                  ))}
                </tbody>
              </table>
              {ledger.data?.length === 0 && <Empty icon={<FileText size={24} />} text="No decisions recorded yet — ask a question in Talk-to-Data." />}
            </div>
          </div>

          <ChangeRequests data={crs.data ?? []} canResolve={['admin', 'owner', 'steward'].includes(persona.role)} onResolved={() => crs.reload()} />
        </div>
      )}
    </div>
  )
}

function ChangeRequests({ data, canResolve, onResolved }: { data: any[]; canResolve: boolean; onResolved: () => void }) {
  async function resolve(id: number, decision: 'accept' | 'reject') {
    try {
      await apiPost(`/change-requests/${id}/resolve`, { decision })
    } finally {
      onResolved()
    }
  }
  return (
    <aside className="rounded-2xl border border-ink-900/[0.08] bg-white shadow-card-soft">
      <PanelHeader title="Change requests" icon={<ClipboardCheck size={15} />} className="border-b border-ink-900/[0.06]" />
      <div className="space-y-3 p-4">
        {data.length === 0 && <Empty icon={<ClipboardCheck size={22} />} text="No change requests. Consumer feedback lands here for approval." />}
        {data.map((cr) => (
          <div key={cr.id} className="rounded-xl border border-ink-900/[0.07] bg-paper-50 p-3">
            <div className="flex items-start justify-between gap-2">
              <div className="text-[12.5px] font-semibold text-ink-900">{cr.title}</div>
              <Badge tone={cr.status === 'open' ? 'warn' : cr.status === 'accepted' ? 'ok' : 'muted'}>{cr.status}</Badge>
            </div>
            <div className="mt-1 text-[11px] text-ink-400">
              by {(cr.submitted_by ?? '').split('@')[0]} · {cr.kind}
            </div>
            {cr.payload?.note && <p className="mt-1.5 text-[12px] text-ink-600">{cr.payload.note}</p>}
            {canResolve && cr.status === 'open' && (
              <div className="mt-2.5 flex gap-2">
                <PillButton onClick={() => resolve(cr.id, 'accept')} active>
                  Accept
                </PillButton>
                <PillButton onClick={() => resolve(cr.id, 'reject')}>Reject</PillButton>
              </div>
            )}
          </div>
        ))}
      </div>
    </aside>
  )
}

function AccessNotice({ error }: { error: string }) {
  const denied = error.toLowerCase().includes('permitted') || error.includes('403')
  return (
    <div className={clsx('flex items-center gap-3 rounded-2xl border p-5', denied ? 'border-warn/30 bg-warn/[0.06]' : 'border-danger/30 bg-danger/[0.06]')}>
      <Lock size={18} className={denied ? 'text-warn' : 'text-danger'} />
      <div className="text-[13px] text-ink-700">
        {denied
          ? 'This persona cannot read the Decision Ledger. Switch to Auditor, Owner, or Admin (top-right).'
          : `Could not load the ledger: ${error}`}
      </div>
    </div>
  )
}
