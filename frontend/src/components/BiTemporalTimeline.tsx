import { useState } from 'react'
import { CalendarClock, TrendingUp } from 'lucide-react'
import { PanelHeader, Sparkline } from './ui'
import { apiGet } from '../lib/api'
import { TONE_HEX } from '../lib/hues'
import { useSession } from '../lib/session'
import { useAsync } from '../lib/useAsync'

// Bi-temporal: headcount + as-of average salary across the snapshot months, plus
// an "as of" query that reads the effective-dated compensation at any past date.
export function BiTemporalTimeline() {
  const persona = useSession((s) => s.persona)
  const tl = useAsync<any>(() => apiGet('/timeline'), [persona.email])
  const [date, setDate] = useState('2025-06-01')
  const [asof, setAsof] = useState<any>(null)
  const [busy, setBusy] = useState(false)

  const hc = (tl.data?.headcount ?? []).map((p: any) => p.value)
  const sal = (tl.data?.salary ?? []).map((p: any) => p.value)
  const fmtINR = (n: number) => '₹' + Math.round(n).toLocaleString('en-IN')

  async function query() {
    setBusy(true)
    try {
      setAsof(await apiGet(`/asof?date=${date}`))
    } catch (e: any) {
      setAsof({ error: String(e?.message ?? e) })
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="rounded-2xl border border-ink-900/[0.08] bg-white shadow-card-soft">
      <PanelHeader title="Bi-temporal timeline" icon={<CalendarClock size={15} />} className="border-b border-ink-900/[0.06]" />
      <div className="grid grid-cols-1 gap-5 p-5 md:grid-cols-3">
        <Series label="Active headcount" series={hc} color={TONE_HEX.info} suffix="" latest={hc[hc.length - 1]} />
        <Series label="Avg base salary (as-of)" series={sal} color={TONE_HEX.human ?? '#7c5cdb'} latest={sal[sal.length - 1]} fmt={fmtINR} />
        <div className="flex flex-col gap-2">
          <div className="text-[10.5px] font-semibold uppercase tracking-[0.12em] text-ink-400">Query "as of" a past date</div>
          <div className="flex gap-2">
            <input
              type="date"
              value={date}
              onChange={(e) => setDate(e.target.value)}
              className="flex-1 rounded-lg border border-ink-900/[0.1] bg-paper-50 px-2.5 py-1.5 text-[12.5px] text-ink-800 focus:outline-none"
            />
            <button onClick={query} disabled={busy} className="rounded-lg bg-ink-900 px-3 py-1.5 text-[12px] font-semibold text-white hover:bg-ink-800 disabled:opacity-40">
              Ask
            </button>
          </div>
          {asof && (
            <div className="rounded-lg bg-paper-50 p-3 text-[13px]">
              {asof.error ? (
                <span className="text-danger">{asof.error}</span>
              ) : (
                <>
                  <div className="font-display text-[20px] font-bold text-ink-900">{fmtINR(asof.value)}</div>
                  <div className="text-[11px] text-ink-400">avg base salary of active employees as of {asof.as_of}</div>
                </>
              )}
            </div>
          )}
          <div className="mt-auto flex items-center gap-1.5 text-[11px] text-ink-400">
            <TrendingUp size={12} /> reads effective-dated compensation — the past stays reproducible.
          </div>
        </div>
      </div>
    </div>
  )
}

function Series({ label, series, color, latest, fmt, suffix }: { label: string; series: number[]; color: string; latest?: number; fmt?: (n: number) => string; suffix?: string }) {
  return (
    <div className="flex flex-col gap-1">
      <div className="text-[10.5px] font-semibold uppercase tracking-[0.12em] text-ink-400">{label}</div>
      <div className="font-display text-[22px] font-bold text-ink-900">
        {latest != null ? (fmt ? fmt(latest) : latest + (suffix ?? '')) : '—'}
      </div>
      {series.length >= 2 && <Sparkline data={series} color={color} width={220} height={44} />}
      <div className="text-[10.5px] text-ink-400">{series.length} months</div>
    </div>
  )
}
