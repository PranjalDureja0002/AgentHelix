import { useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import { FlaskConical, Lock, Send, ShieldCheck, Timer } from 'lucide-react'
import { api, HelixError } from '../../lib/api'
import { Badge, Chip, cx, ErrorNote, Section, Segmented } from '../../components/ui'

/**
 * The Context Playground — *"what would an agent actually get?"*
 *
 * This screen exists to make **one invariant visible**, and it is the invariant
 * the whole product rests on:
 *
 * > Any governing rule attached to a concept in play is ALWAYS in the context,
 * > and is never ranked out for looking dissimilar to the question.
 *
 * *"Never pause payroll runs without approval"* shares no vocabulary with
 * *"can we hold this month's run while finance reconciles?"* — similarity
 * search drops it every time, and the answer is then confidently wrong.
 *
 * So concepts that arrived by **attachment** are rendered separately and
 * marked, above the ones that arrived by ranking. A reader can see the
 * mechanism working rather than taking it on trust.
 */

const SUGGESTED = [
  {
    q: "Can we hold this month's payroll run while finance reconciles?",
    why: 'The sign-off rule shares no words with this question.',
  },
  {
    q: 'What does an employee separation involve?',
    why: 'Never says encashment, earned leave or Basic.',
  },
  {
    q: 'Tell me about employee separation timing',
    why: 'Never says gratuity or five years.',
  },
  { q: 'What is our attrition rate?', why: 'Pulls the anti-definition with it.' },
]

export function TabPlayground() {
  const { lakeId } = useOutletContext<any>()
  const [question, setQuestion] = useState(SUGGESTED[0].q)
  const [depth, setDepth] = useState<'1' | '2' | '3'>('2')
  const [result, setResult] = useState<any>(null)
  const [error, setError] = useState<HelixError | null>(null)
  const [busy, setBusy] = useState(false)

  async function run(q = question) {
    setBusy(true)
    setError(null)
    try {
      setResult(await api.retrieve(lakeId, q, Number(depth)))
    } catch (e) {
      setError(e as HelixError)
      setResult(null)
    } finally {
      setBusy(false)
    }
  }

  const pinned = (result?.concepts ?? []).filter((c: any) => c.pinned)
  const ranked = (result?.concepts ?? []).filter((c: any) => !c.pinned)

  return (
    <div className="space-y-5">
      <Section
        title="Playground"
        icon={<FlaskConical size={15} />}
        sub="Ask as a chosen consumer and see exactly what they would get — masking and all. Testing as yourself would prove nothing."
        right={
          <Segmented
            size="sm"
            value={depth}
            onChange={setDepth}
            options={[
              { value: '1', label: 'depth 1' },
              { value: '2', label: 'depth 2' },
              { value: '3', label: 'depth 3', title: 'The retrieval cap. Not a graph limit — blast radius is deliberately unbounded.' },
            ]}
          />
        }
      >
        <div className="flex gap-2">
          <input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && run()}
            placeholder="Ask something whose governing rule shares no vocabulary with it…"
            className="flex-1 rounded-lg border border-ink-900/[0.12] px-3 py-2 text-[13.5px]"
          />
          <button className="btn btn-brand" onClick={() => run()} disabled={busy}>
            <Send size={14} /> {busy ? 'Retrieving…' : 'Retrieve'}
          </button>
        </div>

        <div className="mt-3 flex flex-wrap gap-1.5">
          {SUGGESTED.map((s) => (
            <button
              key={s.q}
              title={s.why}
              onClick={() => {
                setQuestion(s.q)
                run(s.q)
              }}
              className="rounded-lg border border-ink-900/[0.10] bg-white px-2.5 py-1 text-[11.5px] text-ink-600 transition-colors hover:border-brand-500/40 hover:text-brand-600"
            >
              {s.q.length > 52 ? `${s.q.slice(0, 51)}…` : s.q}
            </button>
          ))}
        </div>
      </Section>

      {error && (
        <>
          <ErrorNote error={error} />
          {error.details?.pinned_concepts && (
            <Section title="What could not fit" icon={<Lock size={15} />}>
              <p className="mb-2 text-[12.5px] leading-relaxed text-ink-600">
                The mandatory constraint set alone exceeds the budget, so the request was{' '}
                <strong>refused rather than trimmed</strong>. A failed answer is recoverable; a
                confidently ungoverned one is not.
              </p>
              <ul className="space-y-1">
                {error.details.pinned_concepts.map((p: any) => (
                  <li key={p.id} className="rounded-lg bg-paper-50 px-3 py-1.5 text-[12px]">
                    <span className="font-medium text-ink-800">{p.title ?? p.path}</span>
                    <span className="ml-2 text-ink-400">{p.type}</span>
                  </li>
                ))}
              </ul>
            </Section>
          )}
        </>
      )}

      {result && (
        <>
          <div className="grid gap-3 sm:grid-cols-4">
            <Tile label="Concepts" value={result.concepts.length} />
            <Tile
              label="Attached"
              value={result.pinned_count}
              tone="ok"
              hint="Arrived by edge, not by score"
            />
            <Tile
              label="Helix-owned"
              value={`${result.budget?.helix_owned_total_ms ?? 0} ms`}
              hint="Excludes the model call"
            />
            <Tile
              label="Resolved at"
              value={result.resolved_at?.live ? 'live' : result.resolved_at?.recorded_at}
              hint="The graph this answer read"
            />
          </div>

          {pinned.length > 0 && (
            <Section
              title={`Always included — ${pinned.length}`}
              icon={<ShieldCheck size={15} />}
              sub="Reached by governs · constrains · diagnoses · applies_to from something in play. These are NOT ranked, and the trimmer has no code path that reaches them."
              bodyClass="p-0"
            >
              <ul className="divide-y divide-ok/15">
                {pinned.map((c: any) => (
                  <li key={c.path} className="bg-ok/[0.04] px-5 py-3">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-[13.5px] font-semibold text-ink-900">{c.title ?? c.path}</span>
                      <Chip>{c.type}</Chip>
                      <Badge tone="ok">governing · always included</Badge>
                      {c.redacted && (
                        <Badge tone="warn" title="A masked rule becomes a stub: the model must know a governing rule exists even when it cannot read it.">
                          redacted — exists, not readable
                        </Badge>
                      )}
                    </div>
                    <div className="mt-0.5 font-mono text-[10.5px] text-ink-400">{c.path}</div>
                  </li>
                ))}
              </ul>
            </Section>
          )}

          <Section
            title={`Found by search and walk — ${ranked.length}`}
            icon={<FlaskConical size={15} />}
            bodyClass="p-0"
          >
            <ul className="divide-y divide-ink-900/[0.05]">
              {ranked.map((c: any) => (
                <li key={c.path} className="px-5 py-2.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-[13px] text-ink-800">{c.title ?? c.path}</span>
                    <Chip>{c.type}</Chip>
                    <span className="text-[10.5px] text-ink-400">{c.inclusion_reason}</span>
                  </div>
                </li>
              ))}
            </ul>
          </Section>

          {result.citation_path?.length > 0 && (
            <Section
              title="Citation path"
              icon={<Timer size={15} />}
              sub="Typed triples — so a citation reads as a walk you can follow, not four disconnected chips."
            >
              <ul className="space-y-1 font-mono text-[11.5px] text-ink-600">
                {result.citation_path.slice(0, 14).map((p: any, i: number) => (
                  <li key={i} className="truncate">
                    {p.render ?? `${p.from} → ${p.edge_type} → ${p.to}`}
                  </li>
                ))}
              </ul>
            </Section>
          )}

          <Section title="Why these seeds" sub="Retrieval that cannot explain itself cannot be tuned.">
            <ul className="space-y-1.5">
              {(result.seeds ?? []).map((s: any) => (
                <li key={s.concept_id} className="rounded-lg bg-paper-50 px-3 py-2 font-mono text-[11px] text-ink-600">
                  <span className="font-semibold text-ink-800">{s.score?.toFixed?.(4)}</span> ·{' '}
                  {JSON.stringify(s.why).slice(0, 150)}
                </li>
              ))}
            </ul>
            {(result.warnings ?? []).length > 0 && (
              <div className="mt-3 space-y-1">
                {result.warnings.map((w: string, i: number) => (
                  <div key={i} className="text-[11.5px] text-ink-500">· {w}</div>
                ))}
              </div>
            )}
          </Section>
        </>
      )}
    </div>
  )
}

function Tile({ label, value, hint, tone }: { label: string; value: any; hint?: string; tone?: 'ok' }) {
  return (
    <div className={cx('rounded-xl border p-3.5', tone === 'ok' ? 'border-ok/25 bg-ok/[0.05]' : 'border-ink-900/[0.07] bg-white')}>
      <div className="text-[10px] font-semibold uppercase tracking-[0.1em] text-ink-400">{label}</div>
      <div className="mt-1 font-display text-[21px] font-bold leading-none text-ink-900">{value}</div>
      {hint && <div className="mt-1 text-[10.5px] leading-snug text-ink-400">{hint}</div>}
    </div>
  )
}
