import { useState } from 'react'
import { Fingerprint, FileCheck2, ScrollText, ShieldAlert, Siren } from 'lucide-react'
import { api, useApi } from '../../lib/api'
import { Badge, Empty, ErrorNote, Loading, NotBuilt, PageHeader, Section, Segmented } from '../../components/ui'
import { ago } from './Dashboard'

/**
 * Section 6 · Governance — *"was it allowed?"*
 *
 * This section had **no route at all** in the previous build, which left about
 * a dozen specified surfaces unreachable. It is deliberately separate from
 * Observability (§5), and the separation is structural rather than tidiness:
 *
 * · §5 answers *why was this **slow*** from traces that are ~2% sampled and
 *   expire in 7–30 days. §6 answers *why was this **allowed*** from the
 *   Decision Ledger, which is total, hash-chained and kept 13 months hot with
 *   seven years in WORM.
 * · A merged page invites a compliance number sourced from a sampled span —
 *   which is exactly the thing the observability ruling forbids.
 * · A `ledger.read` holder — an external auditor on a one-month grant — gets
 *   **this section and nothing else**. Merged, they would either receive
 *   infrastructure telemetry they must not see, or land somewhere mostly blank.
 *
 * The one link between them runs **one direction only**: a ledger entry
 * deep-links to its trace, and renders *"trace expired"* honestly when the
 * trace is gone. A trace never links back, because that link must always
 * resolve and a ledger entry outlives every trace.
 */
export function Governance() {
  const [view, setView] = useState<'ledger' | 'audit' | 'posture'>('ledger')
  const { data: chain } = useApi<any>(() => api.verifyLedger(), [])
  const { data, error, loading } = useApi<any>(() => api.ledger({ limit: 100 }), [])

  return (
    <div className="space-y-5 animate-fade-up">
      <PageHeader
        eyebrow="Governance"
        title="Was it allowed"
        sub="The total, permanent, tamper-evident record. Every governed answer and every sensitive act, with who asked, what was answered, from which version and under whose binding."
        right={
          <Segmented
            value={view}
            onChange={setView}
            options={[
              { value: 'ledger', label: 'Decision Ledger' },
              { value: 'audit', label: 'Audit Explorer' },
              { value: 'posture', label: 'Compliance' },
            ]}
          />
        }
      />

      {view === 'ledger' && (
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
                  : `Chain broken at seq ${chain.broken_at_seq}.`}
              </span>
              <span className="text-[11.5px] leading-snug text-ink-500">
                {chain.ok
                  ? 'Each entry’s hash covers the one before it, so altering a row invalidates every entry after it. Verification is a scan, not a trust exercise — and it is immutable even to a Super Admin.'
                  : chain.reason}
              </span>
            </div>
          )}

          <Section
            title="Decision Ledger"
            icon={<ScrollText size={15} />}
            sub="Append-only. 13 months hot, seven years WORM."
            bodyClass="p-0"
          >
            {loading && <Loading rows={6} />}
            {error && (
              <div className="p-5">
                <ErrorNote error={error} />
              </div>
            )}
            {data && (data.entries ?? []).length === 0 && (
              <Empty
                title="No ledger entries yet."
                detail="The ledger fills as governed acts occur — a connection approved, a plan executed, a concept certified, an answer served."
              />
            )}
            {data && (data.entries ?? []).length > 0 && (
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
                    {data.entries.map((e: any) => (
                      <tr key={e.id}>
                        <td className="font-mono text-[11.5px] text-ink-400">{e.seq}</td>
                        <td className="font-mono text-[11.5px] text-ink-800">{e.event_type}</td>
                        <td>
                          {/* Dual attribution — never the machine alone, never
                              the human alone. An AI-executed act is never
                              anonymous and never orphaned. */}
                          {e.actor_type === 'autopilot' ? (
                            <span className="text-[11.5px] text-brand-600">
                              via Autopilot · on behalf of {String(e.on_behalf_of ?? '—').slice(0, 8)}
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

      {view === 'audit' && (
        <Section title="Unified Audit Explorer" icon={<FileCheck2 size={15} />}>
          <NotBuilt
            what="Cross-plane correlation chain and evidence export"
            detail="The surface that turns “who changed the definition of this term?” into one lookup — connection created, lake compiled, concept revised, approval granted, promotion completed, answer served — all for one thread, with a tamper-evident dossier export. The ledger beneath it is live; this explorer over it is not built."
          />
        </Section>
      )}

      {view === 'posture' && (
        <div className="grid gap-5 lg:grid-cols-2">
          <Section title="Anti-Pattern Shield" icon={<ShieldAlert size={15} />}>
            <NotBuilt what="Compiled rulesets with per-rule hit and false-positive rates" />
          </Section>
          <Section title="Compliance posture" icon={<Siren size={15} />}>
            <NotBuilt what="SOC 2 · ISO 27001 · GDPR / DPDP · AI governance" />
          </Section>
        </div>
      )}
    </div>
  )
}
