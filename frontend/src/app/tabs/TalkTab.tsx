import { useEffect, useMemo, useState } from 'react'
import {
  Database,
  Lock,
  MessageSquare,
  Send,
  ShieldAlert,
  Sparkles,
  ThumbsDown,
} from 'lucide-react'
import { Badge, Chip, Donut, Empty, PanelHeader, PillButton, TabHeader } from '../../components/ui'
import { apiGet, apiPost } from '../../lib/api'
import { clsx } from '../../lib/format'
import { TONE_HEX, type Tone } from '../../lib/hues'
import { useSession } from '../../lib/session'
import { useAsync } from '../../lib/useAsync'

type TalkResult = {
  answer: string
  sql: string | null
  source: string | null
  confidence: number
  retrieved: string[]
  evidence: { concept?: string; title?: string }[]
  blocked: boolean
  masked: boolean
  outcome: string
  violations: string[]
  columns: string[] | null
  rows: (string | number | null)[][] | null
  token_estimate: number
  ledger_id?: number
}

type Msg = { role: 'user'; text: string } | { role: 'assistant'; result?: TalkResult; error?: string }

const OUTCOME: Record<string, { tone: Tone; label: string }> = {
  answered: { tone: 'ok', label: 'Answered' },
  masked_sensitivity: { tone: 'warn', label: 'Masked · sensitivity' },
  gated_unapproved: { tone: 'warn', label: 'Gated · unapproved' },
  blocked_by_shield: { tone: 'danger', label: 'Blocked · shield' },
  sql_error: { tone: 'danger', label: 'Query error' },
  no_match: { tone: 'muted', label: 'No governed match' },
}

const SUGGESTED = [
  'What is the active headcount by department?',
  'What is the average base salary of active employees?',
  'What is the regretted attrition rate?',
]

export function TalkTab() {
  const persona = useSession((s) => s.persona)
  const products = useAsync<any[]>(() => apiGet('/products'), [persona.email])
  const cfg = useAsync<any>(() => apiGet('/talk/config'), [])
  const [productId, setProductId] = useState<number | null>(null)

  useEffect(() => {
    if (products.data && productId == null) {
      const p = products.data.find((x) => x.slug === 'hr-workforce-360') ?? products.data[0]
      if (p) setProductId(p.id)
    }
  }, [products.data, productId])

  const compile = useAsync<any>(
    () => (productId ? apiGet(`/products/${productId}/compile`) : Promise.resolve(null)),
    [productId],
  )
  const product = useMemo(
    () => products.data?.find((p) => p.id === productId) ?? null,
    [products.data, productId],
  )

  const [messages, setMessages] = useState<Msg[]>([])
  const [q, setQ] = useState('')
  const [busy, setBusy] = useState(false)

  async function ask(question: string) {
    const text = question.trim()
    if (!text || productId == null || busy) return
    setMessages((m) => [...m, { role: 'user', text }])
    setQ('')
    setBusy(true)
    try {
      const result = await apiPost<TalkResult>('/talk', { product_id: productId, question: text })
      setMessages((m) => [...m, { role: 'assistant', result }])
    } catch (e: any) {
      setMessages((m) => [...m, { role: 'assistant', error: String(e?.message ?? e) }])
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-7">
      <TabHeader
        eyebrow="Context Copilot"
        title="Ask the business a question"
        sub="Every answer is compiled from a governed Context Product, checked by the Anti-Pattern Shield, and recorded in the Decision Ledger — scoped to who you are."
        right={
          <Chip variant="light" icon={<Sparkles size={13} />}>
            {cfg.data?.available ? `${cfg.data.provider} · ${cfg.data.model}` : 'Governed offline mode'}
          </Chip>
        }
      />

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[1fr_320px]">
        {/* chat column */}
        <div className="flex min-h-[560px] flex-col rounded-2xl border border-ink-900/[0.08] bg-white shadow-card-soft">
          <PanelHeader
            title={product ? product.name : 'Context Product'}
            icon={<MessageSquare size={15} />}
            right={product && <Badge tone={product.status === 'published' ? 'ok' : 'muted'}>{product.status}</Badge>}
            className="border-b border-ink-900/[0.06]"
          />

          <div className="flex-1 space-y-4 overflow-y-auto px-5 py-5">
            {messages.length === 0 && (
              <div className="space-y-4">
                <Empty icon={<MessageSquare size={26} />} text="Ask a question, or try one of these governed metrics:" />
                <div className="flex flex-wrap justify-center gap-2">
                  {SUGGESTED.map((s) => (
                    <button
                      key={s}
                      onClick={() => ask(s)}
                      className="rounded-full border border-ink-900/[0.1] bg-paper-50 px-3.5 py-1.5 text-[12.5px] text-ink-700 transition-colors hover:border-brand-500/40 hover:text-brand-600"
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            )}
            {messages.map((m, i) =>
              m.role === 'user' ? (
                <div key={i} className="flex justify-end">
                  <div className="max-w-[85%] rounded-2xl rounded-br-md bg-ink-900 px-4 py-2.5 text-[13.5px] text-white">
                    {m.text}
                  </div>
                </div>
              ) : (
                <AssistantBubble key={i} msg={m} />
              ),
            )}
            {busy && (
              <div className="flex items-center gap-2 text-[12.5px] text-ink-400">
                <span className="h-2 w-2 animate-pulse rounded-full bg-brand-500" /> compiling context, checking the shield…
              </div>
            )}
          </div>

          <div className="border-t border-ink-900/[0.06] p-3">
            <form
              onSubmit={(e) => {
                e.preventDefault()
                ask(q)
              }}
              className="flex items-center gap-2"
            >
              <input
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder={`Ask as ${persona.name} (${persona.role})…`}
                className="flex-1 rounded-xl border border-ink-900/[0.1] bg-paper-50 px-4 py-2.5 text-[13.5px] text-ink-900 placeholder:text-ink-400 focus:border-brand-500/50 focus:bg-white focus:outline-none"
              />
              <button
                type="submit"
                disabled={busy || !q.trim()}
                className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-500 text-white transition-colors hover:bg-brand-600 disabled:opacity-40"
              >
                <Send size={16} />
              </button>
            </form>
          </div>
        </div>

        {/* governed-context rail */}
        <aside className="space-y-4">
          <div className="rounded-2xl border border-ink-900/[0.08] bg-white shadow-card-soft">
            <PanelHeader title="Governed context" icon={<Database size={15} />} />
            <div className="space-y-3 px-5 pb-5">
              <div className="flex items-center justify-between text-[12.5px]">
                <span className="text-ink-500">Compiled briefing pack</span>
                <span className="font-display font-bold text-ink-900">
                  ~{compile.data?.token_estimate ?? '—'} tok
                </span>
              </div>
              <div className="text-[11px] text-ink-400">
                A few thousand tokens of approved meaning — not the whole database.
              </div>
              {compile.data?.metrics && (
                <div className="space-y-1.5 border-t border-ink-900/[0.06] pt-3">
                  <div className="text-[10.5px] font-semibold uppercase tracking-[0.12em] text-ink-400">
                    Approved metrics
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {compile.data.metrics.map((m: any) => (
                      <span
                        key={m.path}
                        className={clsx(
                          'rounded-md px-2 py-0.5 text-[11px]',
                          m.status === 'approved'
                            ? 'bg-ok/10 text-ok'
                            : 'bg-warn/10 text-warn',
                        )}
                      >
                        {m.title}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
          <div className="rounded-2xl border border-ink-900/[0.08] bg-paper-50 p-4 text-[12px] leading-relaxed text-ink-500">
            <ShieldAlert size={15} className="mb-1.5 text-warn" />
            Try the salary question as a <b className="text-ink-700">Consumer</b> (masked) then switch to{' '}
            <b className="text-ink-700">Owner</b> (answered). Ask headcount to see approved SQL run; ask attrition to
            see an unapproved metric gated.
          </div>
        </aside>
      </div>
    </div>
  )
}

function AssistantBubble({ msg }: { msg: Extract<Msg, { role: 'assistant' }> }) {
  const [sent, setSent] = useState(false)
  if (msg.error) {
    return (
      <div className="max-w-[92%] rounded-2xl rounded-bl-md border border-danger/30 bg-danger/[0.06] px-4 py-3 text-[13px] text-danger">
        {msg.error}
      </div>
    )
  }
  const r = msg.result!
  const meta = OUTCOME[r.outcome] ?? { tone: 'muted' as Tone, label: r.outcome }
  const icon = r.blocked ? <ShieldAlert size={13} /> : r.masked ? <Lock size={13} /> : null

  async function feedback() {
    if (!r.ledger_id) return
    try {
      await apiPost('/feedback', { ledger_id: r.ledger_id, title: `Feedback on: ${r.evidence?.[0]?.title ?? 'answer'}` })
      setSent(true)
    } catch {
      setSent(true)
    }
  }

  return (
    <div className="max-w-[92%] space-y-3 rounded-2xl rounded-bl-md border border-ink-900/[0.08] bg-white p-4 shadow-card-soft">
      <div className="flex items-center gap-2">
        <Badge tone={meta.tone}>
          {icon}
          {meta.label}
        </Badge>
        {r.source && <span className="font-mono text-[10.5px] text-ink-400">{r.source}</span>}
        <div className="ml-auto flex items-center gap-1.5">
          <Donut value={Math.round((r.confidence ?? 0) * 100)} size={30} stroke={4} color={TONE_HEX.info} />
          <span className="text-[10px] text-ink-400">conf</span>
        </div>
      </div>

      <p className="whitespace-pre-wrap text-[13.5px] leading-relaxed text-ink-800">{r.answer}</p>

      {r.violations?.length > 0 && (
        <ul className="list-inside list-disc rounded-lg bg-danger/[0.06] p-3 text-[12px] text-danger">
          {r.violations.map((v, i) => (
            <li key={i}>{v}</li>
          ))}
        </ul>
      )}

      {r.rows && r.columns && r.rows.length > 0 && (
        <div className="overflow-x-auto rounded-lg border border-ink-900/[0.07]">
          <table className="w-full text-[12px]">
            <thead>
              <tr className="bg-paper-50 text-ink-500">
                {r.columns.map((c) => (
                  <th key={c} className="px-3 py-1.5 text-left font-mono text-[10.5px] uppercase tracking-wide">
                    {c}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {r.rows.slice(0, 12).map((row, i) => (
                <tr key={i} className="border-t border-ink-900/[0.05]">
                  {row.map((cell, j) => (
                    <td key={j} className="px-3 py-1.5 text-ink-700">
                      {String(cell)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {r.sql && (
        <details className="group">
          <summary className="cursor-pointer text-[11px] font-medium text-ink-400 hover:text-ink-700">
            governed SQL
          </summary>
          <pre className="mt-1.5 overflow-x-auto rounded-lg bg-ink-900 p-3 font-mono text-[11px] leading-relaxed text-paper-100">
            {r.sql}
          </pre>
        </details>
      )}

      <div className="flex items-center gap-2 border-t border-ink-900/[0.06] pt-2.5">
        {r.retrieved?.map((p) => (
          <span key={p} className="font-mono text-[10px] text-ink-400">
            {p}
          </span>
        ))}
        <div className="ml-auto">
          {r.ledger_id && (
            <PillButton icon={<ThumbsDown size={12} />} onClick={feedback}>
              {sent ? 'Sent for review' : 'Flag / feedback'}
            </PillButton>
          )}
        </div>
      </div>
    </div>
  )
}
