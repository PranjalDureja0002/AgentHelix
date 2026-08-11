import { useState } from 'react'
import { BookOpen, MessagesSquare, Send, ShieldCheck } from 'lucide-react'
import { useSearchParams } from 'react-router-dom'
import { HelixError, api, useApi } from '../../lib/api'
import { Badge, Chip, Empty, ErrorNote, PageHeader, Section } from '../../components/ui'

/**
 * The Copilot — governed consumption for everyone.
 *
 * For most people in the organisation this *is* Context Helix: none of the
 * workshop is visible — no lakes, no stages, no plane vocabulary — only a way
 * to get a trusted answer.
 *
 * Beside the answer sits the governance itself: the approved definitions it
 * was allowed to draw on, what was masked, the version that produced it, and
 * the ledger reference. That makes governance visible **at the moment of
 * consumption** rather than asserted in a brochure.
 */
export function Copilot() {
  // The Copilot answers from a PRODUCT through the Gateway. Until one is
  // selected there is nothing to ask against, and saying so beats guessing.
  const [params, setParams] = useSearchParams()
  const { data: lakes } = useApi<any>(() => api.lakes(), [])
  const lakeId = params.get('lake') ?? lakes?.lakes?.[0]?.id ?? null
  const [question, setQuestion] = useState('What does attrition mean here?')
  const [result, setResult] = useState<any>(null)
  const [error, setError] = useState<HelixError | null>(null)
  const [busy, setBusy] = useState(false)

  async function ask() {
    setBusy(true)
    setError(null)
    try {
      if (!lakeId) throw new HelixError(0, { error: { code: 'copilot.no_scope', message: 'No lake is in scope.', remediation: 'Choose a lake, or ask an administrator for a grant against a published product.' } })
      setResult(await api.retrieve(lakeId, question, 2))
    } catch (e) {
      setError(e as HelixError)
      setResult(null)
    } finally {
      setBusy(false)
    }
  }

  const pinned = (result?.concepts ?? []).filter((c: any) => c.pinned)

  return (
    <div className="space-y-5 animate-fade-up">
      <PageHeader
        eyebrow="Copilot"
        title="Ask the business a question"
        sub="A governed, cited answer scoped to who you are — not raw data. The same door applies masking, records the answer, and refuses to invent one it cannot ground."
      />

      <Section title="Ask" icon={<MessagesSquare size={15} />}>
        <div className="flex gap-2">
          <input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && ask()}
            placeholder="Ask in plain English…"
            className="flex-1 rounded-lg border border-ink-900/[0.12] px-3 py-2.5 text-[14px]"
          />
          <button className="btn btn-brand" onClick={ask} disabled={busy}>
            <Send size={14} /> {busy ? 'Thinking…' : 'Ask'}
          </button>
        </div>
        <div className="mt-2.5 flex flex-wrap gap-1.5">
          {[
            'What does attrition mean here?',
            "Can we hold this month's payroll run while finance reconciles?",
            'What does an employee separation involve?',
          ].map((q) => (
            <button
              key={q}
              onClick={() => {
                setQuestion(q)
                setTimeout(ask, 0)
              }}
              className="rounded-lg border border-ink-900/[0.10] bg-white px-2.5 py-1 text-[11.5px] text-ink-600 hover:border-brand-500/40 hover:text-brand-600"
            >
              {q.length > 46 ? `${q.slice(0, 45)}…` : q}
            </button>
          ))}
        </div>
      </Section>

      {error && <ErrorNote error={error} />}

      {result && (
        <div className="grid gap-5 lg:grid-cols-3">
          <Section className="lg:col-span-2" title="Answer" icon={<MessagesSquare size={15} />}>
            {result.concepts.length === 0 ? (
              <Empty
                title="No governed context for this question."
                detail="Nothing was fabricated. An honest refusal beats a plausible answer, and this refusal is itself a coverage signal — a question the lake could not answer, counted rather than lost."
              />
            ) : (
              <>
                <div className="rounded-xl border border-ink-900/[0.07] bg-paper-50 p-4">
                  <p className="text-[13.5px] leading-relaxed text-ink-700">
                    The governed context for this question is assembled below —{' '}
                    <strong>{result.concepts.length} concept(s)</strong>, of which{' '}
                    <strong>{result.pinned_count}</strong> arrived because a governing rule attaches
                    to something in play rather than because they scored well.
                  </p>
                  <p className="mt-2 text-[12px] leading-relaxed text-ink-500">
                    Synthesis runs server-side in the deployed product. This build shows the context
                    package itself rather than a generated sentence, because the model service is not
                    wired here and a fabricated answer would be exactly the thing this platform
                    exists to prevent.
                  </p>
                </div>

                <div className="mt-4 space-y-2">
                  {result.concepts.map((c: any) => (
                    <div
                      key={c.path}
                      className={`rounded-lg border p-3 ${
                        c.pinned ? 'border-ok/25 bg-ok/[0.04]' : 'border-ink-900/[0.07] bg-white'
                      }`}
                    >
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-[13px] font-medium text-ink-900">{c.title ?? c.path}</span>
                        <Chip>{c.type}</Chip>
                        {c.pinned && <Badge tone="ok">governing</Badge>}
                      </div>
                    </div>
                  ))}
                </div>
              </>
            )}
          </Section>

          {/* The governance, beside the answer. */}
          <div className="space-y-5">
            <Section title="Governed context" icon={<ShieldCheck size={15} />} sub="What this answer was allowed to draw on.">
              <div className="space-y-2.5">
                <Row label="Version" value={result.resolved_at?.product_version_id ?? 'live lake'} />
                <Row label="Valid at" value={result.resolved_at?.valid_at} />
                <Row label="Recorded at" value={result.resolved_at?.recorded_at} />
                <Row label="Pinned by rule" value={String(result.pinned_count)} />
                <Row label="Truncated" value={result.truncated ? 'yes' : 'no'} />
              </div>
              <p className="mt-3 text-[11px] leading-relaxed text-ink-400">
                A grant confers <strong>read authority only</strong>. It never implies authority to
                write, send, trigger or transact — any action taken on this answer carries its own
                authorisation and cites this answer's ledger id as provenance.
              </p>
            </Section>

            {pinned.length > 0 && (
              <Section title="Rules that applied" icon={<BookOpen size={15} />} bodyClass="p-0">
                <ul className="divide-y divide-ink-900/[0.05]">
                  {pinned.map((c: any) => (
                    <li key={c.path} className="px-4 py-2.5">
                      <div className="text-[12.5px] font-medium text-ink-800">{c.title ?? c.path}</div>
                      <div className="text-[10.5px] text-ink-400">
                        included because it governs something in play — not because it looked similar
                      </div>
                    </li>
                  ))}
                </ul>
              </Section>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

function Row({ label, value }: { label: string; value?: string }) {
  return (
    <div className="flex items-baseline justify-between gap-3 text-[12px]">
      <span className="text-ink-400">{label}</span>
      <span className="font-mono text-[11px] text-ink-700">{value ?? '—'}</span>
    </div>
  )
}
