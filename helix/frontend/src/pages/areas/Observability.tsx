import { useState } from 'react'
import { Activity, FileCheck2, Fingerprint, Gauge, ScrollText, ShieldCheck } from 'lucide-react'
import { api, useApi } from '../../lib/api'
import { Badge, Chip, Empty, ErrorNote, Loading, Metric, PageHeader, Section, Segmented } from '../../components/ui'
import { ago } from './Dashboard'

/**
 * Observability & Governance — two planes, one area.
 *
 * They are grouped for the operator who owns both halves of one question, and
 * they stay distinct inside it:
 *
 * · The **diagnostic** plane answers *is it working* — from sampled telemetry
 *   that is complete enough to diagnose and expires in weeks.
 * · The **proof** plane answers *was it allowed* — from the Decision Ledger,
 *   which is total, permanent and tamper-evident.
 *
 * Housing them together does not fuse them. A number in an SLA report, an
 * invoice or a promotion gate must come from metrics or the ledger — never
 * from a sampled trace, which is a diagnostic aid and not evidence.
 */
export function Observability() {
  const [plane, setPlane] = useState<'proof' | 'diagnostic' | 'learn'>('proof')
  const { data: ledger, error, loading } = useApi<any>(() => api.ledger({ limit: 80 }), [])
  const { data: chain } = useApi<any>(() => api.verifyLedger(), [])
  const { data: obs } = useApi<any>(() => api.observability(), [])

  return (
    <div className="space-y-5 animate-fade-up">
      <PageHeader
        eyebrow="Observability &amp; Governance"
        title="Is it working, and was it allowed"
        sub="Traces explain, metrics measure, and the ledger proves. Keeping the three distinct is the discipline — a sampled trace is a diagnostic aid, never evidence."
        right={
          <Segmented
            value={plane}
            onChange={setPlane}
            options={[
              {
                value: 'proof',
                label: 'Governance',
                title: 'Was it allowed? Total, permanent, hash-chained — 13 months hot, 7 years WORM.',
              },
              {
                value: 'diagnostic',
                label: 'Telemetry',
                title: 'Is it working? ~2% sampled, expires in 7–30 days. Never a source for an SLA or invoice number.',
              },
              { value: 'learn', label: 'Learning loop' },
            ]}
          />
        }
      />

      {plane === 'proof' && (
        <>
          {chain && (
            <div
              className={`flex flex-wrap items-center gap-3 rounded-xl border px-4 py-3 ${
                chain.ok ? 'border-ok/25 bg-ok/[0.05]' : 'border-danger/30 bg-danger/[0.06]'
              }`}
            >
              <Fingerprint size={16} className={chain.ok ? 'text-ok' : 'text-danger'} />
              <span className="text-[13px] font-semibold text-ink-900">
                {chain.ok
                  ? `Hash chain intact across ${chain.checked} entries.`
                  : `Chain broken at seq ${chain.broken_at_seq}`}
              </span>
              <span className="text-[11.5px] text-ink-500">
                {chain.ok
                  ? 'Each entry’s hash covers the previous one, so altering a row invalidates every entry after it. Verification is a scan, not a trust exercise.'
                  : chain.reason}
              </span>
            </div>
          )}

          <Section
            title="Decision Ledger"
            icon={<ScrollText size={15} />}
            sub="Every governed answer and sensitive act. Append-only, hash-chained, and immutable even to a Super Admin."
            bodyClass="p-0"
          >
            {loading && <Loading rows={6} />}
            {error && <div className="p-5"><ErrorNote error={error} /></div>}
            {ledger && (ledger.entries ?? []).length === 0 && <Empty title="No ledger entries yet." />}
            {ledger && (ledger.entries ?? []).length > 0 && (
              <div className="overflow-x-auto">
                <table className="tbl">
                  <thead>
                    <tr>
                      <th>#</th>
                      <th>Event</th>
                      <th>Actor</th>
                      <th>Subject</th>
                      <th>Hash</th>
                      <th>When</th>
                    </tr>
                  </thead>
                  <tbody>
                    {ledger.entries.map((e: any) => (
                      <tr key={e.id}>
                        <td className="font-mono text-[11.5px] text-ink-400">{e.seq}</td>
                        <td className="font-mono text-[11.5px] text-ink-800">{e.event_type}</td>
                        <td>
                          {/* Dual attribution — one human, one delegate, never anonymous. */}
                          {e.actor_type === 'autopilot' ? (
                            <span className="text-[11.5px] text-brand-600" title="Dual attribution: an Autopilot act always names the human it acted for.">
                              via Autopilot · on behalf of {e.on_behalf_of?.slice(0, 8) ?? '—'}
                            </span>
                          ) : (
                            <span className="text-[11.5px] text-ink-500">{e.actor_type}</span>
                          )}
                        </td>
                        <td className="text-[11.5px] text-ink-500">{e.subject_kind ?? '—'}</td>
                        <td className="font-mono text-[10.5px] text-ink-300">{e.hash}</td>
                        <td className="text-[11px] text-ink-400">{ago(e.at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Section>
        </>
      )}

      {plane === 'diagnostic' && obs && (
        <>
          <div className="grid gap-3 sm:grid-cols-3">
            <Metric
              icon={<ShieldCheck size={19} />}
              label="Attestations passed"
              value={obs.attestation?.passed ?? 0}
              tone="ok"
              hint="Provenance and fidelity both checked"
            />
            <Metric
              icon={<FileCheck2 size={19} />}
              label="Attestations refused"
              value={obs.attestation?.refused ?? 0}
              tone={obs.attestation?.refused ? 'danger' : 'muted'}
              hint="Refusal is the default path, not an option"
            />
            <Metric
              icon={<Activity size={19} />}
              label="Retrieval traces"
              value={(obs.traces ?? []).length}
              tone="info"
              hint="Per-question instrumentation"
            />
          </div>

          <Section
            title="Retrieval traces"
            icon={<Activity size={15} />}
            sub="Per-hop timing for Helix-owned work only — the model call and the source read are excluded, so a slow model can never mask a slow walk."
            bodyClass="p-0"
          >
            {(obs.traces ?? []).length === 0 ? (
              <Empty title="No retrieval yet." detail="Ask something in a lake's Playground and the trace lands here." />
            ) : (
              <table className="tbl">
                <thead>
                  <tr>
                    <th>Seeder</th>
                    <th>Nodes</th>
                    <th>Attached</th>
                    <th>Hops (ms)</th>
                    <th>When</th>
                  </tr>
                </thead>
                <tbody>
                  {obs.traces.map((t: any, i: number) => (
                    <tr key={i}>
                      <td><Chip>{t.seeder}</Chip></td>
                      <td className="font-mono text-[12px]">
                        {t.nodes}
                        {t.truncated && <span className="ml-1.5 text-[10px] text-warn">truncated</span>}
                      </td>
                      <td className="font-mono text-[12px] text-ok">{t.pinned}</td>
                      <td className="font-mono text-[11px] text-ink-500">
                        {Object.entries(t.hop_ms ?? {})
                          .map(([k, v]) => `${k} ${v}`)
                          .join(' · ')}
                      </td>
                      <td className="text-[11px] text-ink-400">{ago(t.at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Section>
        </>
      )}

      {plane === 'learn' && obs?.learn && <LearnPanel health={obs.learn} />}
    </div>
  )
}

/**
 * The Learning Loop Health figure — the honest, falsifiable definition.
 *
 * *"Of everything we learned and shipped, what fraction measurably improved?"*
 * `shipped_inconclusive` is listed separately and **excluded from the
 * headline**, because counting it as an improvement would overstate and
 * counting it as a failure would revert good work on absent evidence.
 */
function LearnPanel({ health }: { health: any }) {
  return (
    <>
      <div className="rounded-2xl border border-ink-900/[0.07] bg-white p-6 shadow-card-soft">
        <div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-ink-400">
          Of everything shipped, what fraction measurably improved?
        </div>
        <div className="mt-1.5 font-display text-[44px] font-bold leading-none tracking-tightest text-ink-900">
          {health.pct_measurably_improved === null ? '—' : `${health.pct_measurably_improved}%`}
        </div>
        <p className="mt-3 max-w-3xl text-[12.5px] leading-relaxed text-ink-500">{health.note}</p>
      </div>

      <div className="grid gap-3 sm:grid-cols-3">
        <Funnel label="Generated" value={health.generated} />
        <Funnel label="In review" value={health.in_review} />
        <Funnel label="In flight" value={health.in_flight} />
        <Funnel label="Shipped · improved" value={health.shipped_improved} tone="ok" />
        <Funnel
          label="Shipped · no move → reverted"
          value={health.shipped_no_move_reverted}
          tone="warn"
          hint="Reopened, and the generating pattern suppressed for a cooldown."
        />
        <Funnel
          label="Shipped · inconclusive"
          value={health.shipped_inconclusive}
          hint="Never enough traffic to tell. NOT reverted — the human approval and the eval gate still stand."
        />
      </div>

      <Section title="The golden rule" icon={<Gauge size={15} />}>
        <p className="font-serif text-[17px] leading-snug text-ink-900">A signal is never an edit.</p>
        <p className="mt-2 max-w-3xl text-[12.5px] leading-relaxed text-ink-600">
          Learning never silently changes Prod meaning. Every learned change enters production exactly
          where new meaning does — through Dev → Test → Prod with the eval floor and human approval —
          and it is not <em>done</em> when it ships, only when the signal that caused it has measurably
          moved, or it is reverted.
        </p>
      </Section>
    </>
  )
}

function Funnel({ label, value, tone, hint }: { label: string; value: number; tone?: 'ok' | 'warn'; hint?: string }) {
  return (
    <div
      className={`rounded-xl border p-4 ${
        tone === 'ok' ? 'border-ok/25 bg-ok/[0.05]' : tone === 'warn' ? 'border-warn/25 bg-warn/[0.05]' : 'border-ink-900/[0.07] bg-white'
      }`}
    >
      <div className="text-[10.5px] font-semibold uppercase tracking-[0.1em] text-ink-500">{label}</div>
      <div className="mt-1 font-display text-[24px] font-bold leading-none text-ink-900">{value ?? 0}</div>
      {hint && <div className="mt-1.5 text-[10.5px] leading-snug text-ink-400">{hint}</div>}
    </div>
  )
}
