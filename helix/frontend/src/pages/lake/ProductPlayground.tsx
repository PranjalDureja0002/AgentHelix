import { useState } from 'react'
import {
  AlertTriangle,
  Ban,
  Check,
  EyeOff,
  KeyRound,
  Loader2,
  Plus,
  Send,
  ShieldCheck,
  Zap,
} from 'lucide-react'
import { api, useApi, type HelixError } from '../../lib/api'
import { Badge, Chip, Empty, ErrorNote, Section, cx } from '../../components/ui'

/**
 * Share, then test as the thing you shared with.
 *
 * **Publish is not share.** Publishing changed content state — *this version is
 * fit to serve*. A grant changes audience — *this named consumer may read it*.
 * Two acts on two risk axes, which is why a consumer added eight months later
 * can never ride the original publish approval.
 *
 * The Playground then asks **through that grant**. There is no "ask as
 * yourself" — the schema refuses a run with no grant attached, because you can
 * see everything and every question would therefore pass. An instrument that
 * always reports success is not an instrument.
 */
export function ProductPlayground({ productId }: { productId: string }) {
  const { data, error, loading, reload } = useApi<any>(() => api.consumersFor(productId), [productId])
  const consumers: any[] = data?.consumers ?? []

  const [sharing, setSharing] = useState(false)
  const [actingId, setActingId] = useState<string | null>(null)
  const [question, setQuestion] = useState('')
  const [result, setResult] = useState<any>(null)
  const [askError, setAskError] = useState<HelixError | null>(null)
  const [busy, setBusy] = useState(false)

  const acting = consumers.find((c) => c.consumer_id === actingId)

  async function ask() {
    if (!actingId) return
    setBusy(true)
    setAskError(null)
    try {
      setResult(await api.askAsConsumer(productId, { question, as_consumer_id: actingId }))
    } catch (e) {
      setAskError(e as HelixError)
      setResult(null)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-4">
      <Section
        title="Consumers"
        icon={<KeyRound size={15} />}
        sub="Who may read this product, under what masking, pinned to which stage."
        right={
          <button className="btn btn-light !px-3 !py-1.5 !text-[12px]" onClick={() => setSharing((v) => !v)}>
            <Plus size={13} /> {sharing ? 'Cancel' : 'Share'}
          </button>
        }
        bodyClass="p-0"
      >
        {loading && <div className="skeleton m-5 h-16" />}
        {error && (
          <div className="p-5">
            <ErrorNote error={error} />
          </div>
        )}

        {sharing && <ShareForm productId={productId} onDone={() => { setSharing(false); reload() }} />}

        {data && consumers.length === 0 && !sharing && (
          <Empty
            icon={<KeyRound size={19} />}
            title="Nobody may read this yet."
            detail="Publishing made this version fit to serve; it did not give anyone access. A grant is scoped, masked, stage-pinned and time-boxed — and it confers read authority only, never authority to write, send or transact."
          />
        )}

        {consumers.length > 0 && (
          <ul className="divide-y divide-ink-900/[0.05]">
            {consumers.map((c) => (
              <li key={c.grant_id} className="flex flex-wrap items-center gap-2 px-5 py-3">
                <button
                  onClick={() => setActingId(actingId === c.consumer_id ? null : c.consumer_id)}
                  className={cx(
                    'flex items-center gap-2 rounded-lg border px-2.5 py-1 text-[12.5px] transition-colors',
                    actingId === c.consumer_id
                      ? 'border-brand-500/40 bg-brand-50 font-semibold text-brand-600'
                      : 'border-ink-900/[0.12] bg-white text-ink-800 hover:border-ink-900/25',
                  )}
                >
                  {actingId === c.consumer_id && <Check size={12} />}
                  {c.name}
                </button>
                <Chip>{c.kind}</Chip>
                <Chip
                  variant="light"
                  title="A grant is PINNED to a stage — promoting a new version does not silently widen what this consumer sees."
                >
                  {c.stage}
                </Chip>
                {c.masked_fields.length > 0 ? (
                  <Badge tone="warn" title={c.masked_fields.join(', ')}>
                    <EyeOff size={11} /> {c.masked_fields.length} masked
                  </Badge>
                ) : (
                  <Badge tone="muted" title="Nothing is masked for this consumer.">
                    no masking
                  </Badge>
                )}
                {c.expires_at && (
                  <span className="ml-auto text-[11px] text-ink-400">
                    expires {String(c.expires_at).slice(0, 10)}
                  </span>
                )}
              </li>
            ))}
          </ul>
        )}
      </Section>

      <Section
        title="Playground"
        icon={<ShieldCheck size={15} />}
        sub="Ask through a consumer's grant and see exactly what they would get. Every run is ledgered."
      >
        {consumers.length === 0 ? (
          <Empty
            title="No consumer to test as."
            detail="Share this product with someone first. There is deliberately no way to ask as yourself: you can see everything, so every question would pass and the test would prove nothing."
          />
        ) : (
          <>
            <div className="mb-3 flex flex-wrap items-center gap-2 rounded-lg border border-ink-900/[0.08] bg-paper-50 px-3 py-2">
              <span className="text-[11.5px] text-ink-500">Acting as</span>
              {acting ? (
                <>
                  <span className="text-[12.5px] font-semibold text-ink-900">{acting.name}</span>
                  {acting.masked_fields.length > 0 && (
                    <span className="text-[11px] text-warn">
                      · sees {acting.masked_fields.join(', ')} masked
                    </span>
                  )}
                </>
              ) : (
                <span className="text-[12px] text-warn">
                  choose a consumer above — there is no ask-as-yourself
                </span>
              )}
            </div>

            <div className="flex gap-2">
              <input
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && actingId && ask()}
                placeholder="Ask what this consumer would ask…"
                className="field-input flex-1 text-[13.5px]"
              />
              <button
                className="btn btn-brand"
                onClick={ask}
                disabled={!actingId || question.trim().length < 3 || busy}
              >
                {busy ? <Loader2 size={14} className="animate-spin" /> : <Send size={14} />}
                {busy ? 'Asking…' : 'Ask'}
              </button>
            </div>

            {askError && (
              <div className="mt-3">
                <ErrorNote error={askError} />
              </div>
            )}

            {result && <AnswerPanel result={result} />}
          </>
        )}
      </Section>
    </div>
  )
}

// ---------------------------------------------------------------------------
function AnswerPanel({ result }: { result: any }) {
  const outcome = result.outcome as 'answered' | 'refused' | 'errored'
  return (
    <div className="mt-4 space-y-3">
      <div
        className={cx(
          'flex flex-wrap items-center gap-3 rounded-xl border px-4 py-3',
          outcome === 'answered'
            ? 'border-ok/25 bg-ok/[0.05]'
            : outcome === 'refused'
              ? 'border-warn/30 bg-warn/[0.05]'
              : 'border-ink-900/25 bg-ink-900/[0.05]',
        )}
      >
        {outcome === 'answered' ? (
          <Check size={16} className="text-ok" />
        ) : outcome === 'refused' ? (
          <Ban size={16} className="text-warn" />
        ) : (
          <Zap size={16} className="text-ink-700" />
        )}
        <span className="text-[13px] font-semibold text-ink-900">
          {outcome === 'answered'
            ? `${result.concepts.length} concept(s) returned`
            : outcome === 'refused'
              ? 'Refused — no governed context matched'
              : 'The retrieval could not run'}
        </span>
        <span className="ml-auto flex items-center gap-3 font-mono text-[10.5px] text-ink-400">
          <span>{result.latency_ms} ms</span>
          {result.ledger_id && <span>ledger {String(result.ledger_id).slice(0, 8)}</span>}
        </span>
      </div>

      {outcome === 'refused' && (
        <div className="rounded-xl border border-ink-900/[0.08] bg-paper-50 p-3.5 text-[12.5px] leading-relaxed text-ink-600">
          {result.refusal_reason}
        </div>
      )}
      {outcome === 'errored' && (
        <div className="rounded-xl border border-ink-900/[0.08] bg-paper-50 p-3.5">
          <div className="text-[12.5px] font-semibold text-ink-900">
            {result.error_class}
          </div>
          <p className="mt-1 text-[11.5px] leading-relaxed text-ink-500">
            Counted as an <strong>error</strong>, not a refusal. A refusal is a coverage gap worth
            fixing; an error is an outage. Merging them would make the refusal rate useless as a
            signal.
          </p>
        </div>
      )}

      {result.concepts?.length > 0 && (
        <ul className="space-y-1">
          {result.concepts.map((c: any) => (
            <li
              key={c.path}
              className={cx(
                'rounded-lg border px-3 py-2',
                c.pinned ? 'border-ok/25 bg-ok/[0.04]' : 'border-ink-900/[0.07] bg-white',
              )}
            >
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-[12.5px] font-medium text-ink-900">{c.title ?? c.path}</span>
                <Chip>{c.type}</Chip>
                {c.pinned && (
                  <Badge
                    tone="ok"
                    title="Arrived by attachment, not by score. The trimmer has no code path that reaches it."
                  >
                    governing · always included
                  </Badge>
                )}
                {c.redacted && (
                  <Badge tone="warn" title="A masked rule becomes a stub: the model must know a governing rule exists even when it cannot read it.">
                    redacted — exists, not readable
                  </Badge>
                )}
              </div>
              {c.inclusion_reason && (
                <div className="mt-0.5 text-[10.5px] text-ink-400">{c.inclusion_reason}</div>
              )}
            </li>
          ))}
        </ul>
      )}

      {result.pinned_count === 0 && outcome === 'answered' && (
        <p className="text-[11px] leading-relaxed text-ink-400">
          Nothing was pinned by attachment — this lake has no Business Rules governing these
          concepts yet. Author one in Atlas and it will ride along with every question that touches
          what it governs, whether or not it shares vocabulary with the question.
        </p>
      )}
    </div>
  )
}

// ---------------------------------------------------------------------------
function ShareForm({ productId, onDone }: { productId: string; onDone: () => void }) {
  const [name, setName] = useState('')
  const [kind, setKind] = useState('agent')
  const [masked, setMasked] = useState('')
  const [stage, setStage] = useState('prod')
  const [days, setDays] = useState(90)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<HelixError | null>(null)

  async function submit() {
    setBusy(true)
    setError(null)
    try {
      await api.issueGrant(productId, {
        consumer_name: name,
        kind,
        masked_fields: masked.split(',').map((s) => s.trim()).filter(Boolean),
        stage,
        expires_in_days: days,
      })
      onDone()
    } catch (e) {
      setError(e as HelixError)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-3 border-b border-ink-900/[0.06] bg-paper-50 p-5">
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="block">
          <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
            Consumer name
          </span>
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. Credit Review Agent"
            className="field-input mt-1.5 w-full text-[13px]"
          />
        </label>
        <label className="block">
          <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
            Kind
          </span>
          <select
            value={kind}
            onChange={(e) => setKind(e.target.value)}
            className="field-input mt-1.5 w-full text-[13px]"
          >
            {['agent', 'copilot', 'dashboard', 'person', 'coding_agent'].map((k) => (
              <option key={k} value={k}>
                {k.replace('_', ' ')}
              </option>
            ))}
          </select>
          <span className="mt-1 block text-[10.5px] leading-snug text-ink-400">
            What sort of thing consumes. An identity is registered separately in Administration —
            who exists and what they may read are different questions.
          </span>
        </label>
      </div>

      <label className="block">
        <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
          Masked fields
        </span>
        <input
          value={masked}
          onChange={(e) => setMasked(e.target.value)}
          placeholder="tax_id, email_address"
          className="field-input mt-1.5 w-full font-mono text-[12.5px]"
        />
        <span className="mt-1 block text-[10.5px] leading-snug text-ink-400">
          Masking is per grant, not per product — the same product answers one colleague in full and
          another in bands.
        </span>
      </label>

      <div className="grid gap-3 sm:grid-cols-2">
        <label className="block">
          <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
            Stage
          </span>
          <select
            value={stage}
            onChange={(e) => setStage(e.target.value)}
            className="field-input mt-1.5 w-full text-[13px]"
          >
            <option value="test">test — reads the frozen candidate</option>
            <option value="prod">prod — reads what is live</option>
          </select>
        </label>
        <label className="block">
          <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
            Expires in (days)
          </span>
          <input
            type="number"
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
            className="field-input mt-1.5 w-full text-[13px]"
          />
          <span className="mt-1 block text-[10.5px] leading-snug text-ink-400">
            Time-boxed on purpose. A grant that never expires is one nobody revisits.
          </span>
        </label>
      </div>

      {error && <ErrorNote error={error} />}

      <div className="flex items-center gap-2">
        <button className="btn btn-brand" onClick={submit} disabled={name.trim().length < 2 || busy}>
          {busy ? <Loader2 size={14} className="animate-spin" /> : <KeyRound size={14} />}
          Issue grant
        </button>
        {!masked.trim() && (
          <span className="flex items-center gap-1.5 text-[11.5px] text-warn">
            <AlertTriangle size={13} /> Nothing masked — check that is intended.
          </span>
        )}
      </div>
    </div>
  )
}
