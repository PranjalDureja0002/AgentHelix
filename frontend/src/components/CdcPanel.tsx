import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { Activity, CheckCircle2, Loader2, RadioTower, RefreshCw, X, Zap } from 'lucide-react'
import { apiGet, apiPost, streamSSE } from '../lib/api'
import { clsx } from '../lib/format'
import { useSession } from '../lib/session'

// Change Data Capture control for a data source: enable triggers, watch pending
// changes, and stream an incremental sync of the Context Lake.
export function CdcPanel({ ds, onClose }: { ds: any; onClose: () => void }) {
  const persona = useSession((s) => s.persona)
  const canRun = ['admin', 'creator'].includes(persona.role)
  const [status, setStatus] = useState<any>(null)
  const [busy, setBusy] = useState('')
  const [events, setEvents] = useState<any[]>([])
  const [autoSync, setAutoSync] = useState(false)

  async function refresh() {
    try { setStatus(await apiGet(`/datasources/${ds.id}/cdc/status`)) } catch { /* ignore */ }
  }
  useEffect(() => {
    refresh()
    const t = setInterval(refresh, 4000)
    return () => clearInterval(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ds.id])

  // Live auto-sync: when the source-installed triggers report pending changes,
  // apply them automatically — a hands-off detect→capture→update pipeline.
  useEffect(() => {
    if (autoSync && status?.enabled && ((status?.pending ?? 0) + (status?.schema_changes ?? 0)) > 0 && busy !== 'sync') sync()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status, autoSync])

  async function enable() {
    setBusy('enable')
    try { await apiPost(`/datasources/${ds.id}/cdc/enable`); await refresh() }
    catch (e: any) { setEvents([{ stage: 'error', message: String(e?.message ?? e) }]) }
    finally { setBusy('') }
  }
  async function sync() {
    setBusy('sync')
    setEvents([])
    try {
      await streamSSE(`/datasources/${ds.id}/cdc/sync-stream`, {}, (e) => setEvents((p) => [...p, e].slice(-80)))
      await refresh()
    } catch (e: any) {
      setEvents((p) => [...p, { stage: 'error', message: String(e?.message ?? e) }])
    } finally { setBusy('') }
  }
  async function demoChange(mode: string) {
    setBusy('demo:' + mode)
    try {
      const r: any = await apiPost(`/datasources/${ds.id}/cdc/demo-change`, { mode })
      setEvents((p) => [...p, { stage: 'demo', message: r.description }].slice(-80))
      await refresh()
    } catch (e: any) {
      setEvents((p) => [...p, { stage: 'error', message: String(e?.message ?? e) }])
    } finally { setBusy('') }
  }

  const compiled = status?.compiled
  const enabled = status?.enabled
  const pending = status?.pending ?? 0
  const schemaChanges = status?.schema_changes ?? 0
  const total = pending + schemaChanges

  return (
    <>
      <motion.div className="fixed inset-0 z-40 bg-carbon-950/50 backdrop-blur-sm" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose} />
      <motion.div className="fixed inset-0 z-50 grid place-items-center p-4" initial={{ opacity: 0, scale: 0.97 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0, scale: 0.97 }}>
        <div className="flex max-h-[88vh] w-full max-w-xl flex-col overflow-hidden rounded-3xl border border-ink-900/[0.08] bg-white shadow-2xl">
          <div className="flex items-center justify-between border-b border-ink-900/[0.07] px-6 py-4">
            <div className="flex items-center gap-3">
              <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-violet/10 text-violet"><RadioTower size={20} /></span>
              <div>
                <div className="text-[15px] font-semibold text-ink-900">Context Pulse · {ds.name}</div>
                <div className="text-[11.5px] text-ink-400">Change Data Capture — keep the Context Lake live as the source changes</div>
              </div>
            </div>
            <button onClick={onClose} className="rounded-lg p-1.5 text-ink-400 hover:bg-paper-100"><X size={18} /></button>
          </div>

          <div className="flex-1 space-y-5 overflow-y-auto p-6">
            {/* status row */}
            <div className="grid grid-cols-3 gap-3">
              <Stat label="Capture" value={!status ? '…' : enabled ? 'live' : compiled ? 'off' : 'not compiled'} tone={enabled ? '#1aa251' : '#697079'} icon={<Activity size={14} />} />
              <Stat label="Pending changes" value={enabled ? String(total) : '—'} tone={total > 0 ? '#c77b08' : '#697079'} icon={<Zap size={14} />} />
              <Stat label="Last sync" value={status?.last_sync_at ? new Date(status.last_sync_at).toLocaleTimeString() : 'never'} tone="#697079" icon={<RefreshCw size={14} />} />
            </div>

            {!status && (
              <div className="flex items-center gap-2 rounded-xl border border-ink-900/[0.08] bg-paper-50 p-4 text-[13px] text-ink-400">
                <Loader2 size={15} className="animate-spin" /> Checking capture status…
              </div>
            )}

            {status && !compiled && (
              <div className="rounded-xl border border-warn/30 bg-warn/[0.06] p-4 text-[13px] text-warn">
                Compile this source into a project first (<b>Projects → Build Context Lake</b>), then enable capture here.
              </div>
            )}

            {compiled && !enabled && (
              <div className="space-y-2">
                <p className="text-[12.5px] text-ink-500">Installs lightweight DB triggers that log every row change to a <code className="font-mono">_cortex_cdc_log</code> table — no Kafka, no pipelines. New/changed rows, and even new tables or columns, are then captured.</p>
                <button onClick={enable} disabled={!canRun || busy === 'enable'} className="inline-flex items-center gap-2 rounded-xl bg-brand-500 px-4 py-2.5 text-[13px] font-semibold text-white hover:bg-brand-600 disabled:opacity-40">
                  {busy === 'enable' ? <Loader2 size={15} className="animate-spin" /> : <RadioTower size={15} />} Enable capture
                </button>
              </div>
            )}

            {enabled && (
              <div className="space-y-3">
                {/* Live auto-sync — the production-real detect→capture→update pipeline */}
                <div className="flex items-center justify-between rounded-xl border border-ink-900/[0.08] bg-gradient-to-br from-paper-50 to-white p-3">
                  <div className="min-w-0">
                    <div className="text-[12.5px] font-semibold text-ink-800">Live auto-sync</div>
                    <div className="text-[11px] text-ink-500">Watch the source's change-log and apply changes automatically — no clicks.</div>
                  </div>
                  <button role="switch" aria-checked={autoSync} onClick={() => setAutoSync((v) => !v)}
                    className={clsx('relative h-6 w-11 shrink-0 rounded-full transition-colors', autoSync ? 'bg-ok' : 'bg-ink-900/15')}>
                    <span className={clsx('absolute top-0.5 h-5 w-5 rounded-full bg-white shadow transition-all', autoSync ? 'left-[22px]' : 'left-0.5')} />
                  </button>
                </div>
                {autoSync && (
                  <div className="flex items-center gap-2 rounded-lg border border-ok/30 bg-ok/[0.06] px-3 py-2 text-[11.5px] font-semibold text-ok">
                    <span className="relative flex h-2 w-2"><span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-ok/70" /><span className="relative inline-flex h-2 w-2 rounded-full bg-ok" /></span>
                    Watching {ds.name} — changes made in the source (by any app or user) apply within seconds.
                  </div>
                )}

                {canRun && (
                  <div className="rounded-xl border border-ink-900/[0.08] bg-paper-50 p-3">
                    <div className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-400">Simulate a source change (demo shortcut)</div>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {[['salary', 'Give a raise'], ['training', 'Log a training'], ['new_table', 'Add a new table']].map(([mode, label]) => (
                        <button key={mode} onClick={() => demoChange(mode)} disabled={busy.startsWith('demo')}
                          className="inline-flex items-center gap-1 rounded-lg border border-ink-900/[0.12] bg-white px-2.5 py-1.5 text-[11.5px] font-semibold text-ink-700 hover:border-brand-500/40 disabled:opacity-40">
                          {busy === 'demo:' + mode ? <Loader2 size={12} className="animate-spin" /> : <Zap size={12} />} {label}
                        </button>
                      ))}
                    </div>
                    <div className="mt-2 text-[10.5px] text-ink-400">Or edit any row directly in your database — the triggers capture it identically.</div>
                  </div>
                )}
                <div className="flex items-center justify-between">
                  <div className="text-[12.5px] text-ink-600">
                    {total > 0 ? <><b className="text-warn">{total}</b> change{total === 1 ? '' : 's'} captured{schemaChanges > 0 ? ` (incl. ${schemaChanges} schema change${schemaChanges === 1 ? '' : 's'})` : ''}{autoSync ? ' — applying…' : ' — sync to update the Context Lake.'}</> : 'Context Lake is current. Change a row or add a table in your source to see it captured.'}
                  </div>
                  <button onClick={sync} disabled={busy === 'sync'} className="inline-flex items-center gap-1.5 rounded-lg bg-ink-900 px-3.5 py-2 text-[12.5px] font-semibold text-white hover:bg-ink-800 disabled:opacity-40">
                    {busy === 'sync' ? <Loader2 size={14} className="animate-spin" /> : <RefreshCw size={14} />} Sync now
                  </button>
                </div>

                {events.length > 0 && (
                  <div className="h-40 overflow-y-auto rounded-xl border border-ink-900/[0.08] bg-ink-900 p-3 font-mono text-[11.5px] leading-relaxed text-paper-100">
                    {events.map((e, i) => (
                      <div key={i} className="flex gap-2">
                        <span style={{ color: '#9b7bf0' }}>›</span>
                        <span className={clsx(e.stage === 'done' ? 'text-ok' : e.stage === 'error' ? 'text-danger' : e.stage === 'remodel' ? 'text-paper-200' : 'text-paper-100')}>
                          {e.stage === 'remodel' ? `re-modeled ${e.name}` : e.message}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
                {events.some((e) => e.stage === 'done') && (
                  <div className="flex items-center gap-2 rounded-xl border border-ok/30 bg-ok/[0.06] p-3 text-[12.5px] font-semibold text-ok">
                    <CheckCircle2 size={16} /> Context Lake updated from source changes.
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </motion.div>
    </>
  )
}

function Stat({ label, value, tone, icon }: { label: string; value: string; tone: string; icon: any }) {
  return (
    <div className="rounded-xl border border-ink-900/[0.08] bg-paper-50 p-3">
      <div className="flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-[0.1em]" style={{ color: tone }}>{icon}{label}</div>
      <div className="mt-1 text-[15px] font-bold" style={{ color: tone }}>{value}</div>
    </div>
  )
}
