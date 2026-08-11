import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Check,
  Copy,
  Database,
  FileText,
  Loader2,
  Search,
  ShieldCheck,
} from 'lucide-react'
import { BrandMark } from '../../components/BrandMark'
import { api, useApi, type HelixError } from '../../lib/api'
import { CredentialsStep } from './CredentialsStep'
import { Badge, Chip, ErrorNote, PageHeader, Section, cx } from '../../components/ui'

/**
 * The guided connection wizard.
 *
 * **The Test step blocks.** You cannot proceed past it, and a failure does not
 * produce a red toast — it produces a diagnosis: the failure class, the
 * remediation for that specific class, and a copy-ready least-privilege grant
 * script. An auth failure and a permission failure look identical in a toast
 * and need opposite responses, which is exactly why the failure earns a panel
 * of its own rather than a notification that scrolls away.
 *
 * Discovery reads **structure only** — names, types and keys. Row counts and
 * sampled values are `profile`, a separate call at a separate elevation,
 * because a table named `layoff_candidates_2026` is a disclosure with zero rows
 * attached.
 */
type Step = 'source' | 'credentials' | 'test' | 'discover' | 'done'

const STEPS: { id: Step; label: string }[] = [
  { id: 'source', label: 'Source' },
  { id: 'credentials', label: 'Credentials' },
  { id: 'test', label: 'Test' },
  { id: 'discover', label: 'Discover' },
]

export function ConnectionWizard() {
  const navigate = useNavigate()
  const { data: catalogue } = useApi<any>(() => api.connectors(), [])
  const connectors: any[] = catalogue?.connectors ?? []

  const [step, setStep] = useState<Step>('source')
  const [kind, setKind] = useState<string | null>(null)
  const [name, setName] = useState('')
  // Whatever the chosen connector's auth method declares — not a Postgres
  // URL and a schema list, which is what every connector used to be asked for.
  const [values, setValues] = useState<Record<string, any>>({})
  const [method, setMethod] = useState('')

  const [connectionId, setConnectionId] = useState<string | null>(null)
  const [testResult, setTestResult] = useState<any>(null)
  const [discovered, setDiscovered] = useState<any>(null)
  const [error, setError] = useState<HelixError | null>(null)
  const [busy, setBusy] = useState(false)

  const chosen = connectors.find((c) => c.kind === kind)

  async function createAndTest() {
    setBusy(true)
    setError(null)
    try {
      // The secret fields go to the vault; everything else is configuration.
      // Splitting them HERE, from what the connector declared, is what makes a
      // secretless method (a folder path, a managed identity) store no secret
      // at all rather than an empty envelope.
      const declared: any[] = chosen?.auth_methods?.find((m: any) => m.key === method)?.fields ?? []
      const secretNames = new Set(
        declared.filter((f) => f.type === 'secret').map((f) => f.name),
      )
      const config: Record<string, any> = {}
      const secret: Record<string, any> = {}
      for (const [k, v] of Object.entries(values)) {
        if (v === '' || v === undefined) continue
        ;(secretNames.has(k) ? secret : config)[k] = v
      }

      const created: any = await api.createConnection({
        name,
        connector_kind: kind!,
        auth_method: method,
        config,
        ...(Object.keys(secret).length ? { secret } : {}),
      } as any)
      setConnectionId(created.id)
      setStep('test')
      const t: any = await api.testConnection(created.id)
      setTestResult(t)
    } catch (e) {
      setError(e as HelixError)
      setStep('credentials')
    } finally {
      setBusy(false)
    }
  }

  /** Discovery is a SEPARATE elevation from the test — structure, not values. */
  async function runDiscovery() {
    if (!connectionId) return
    setBusy(true)
    setError(null)
    try {
      setStep('discover')
      setDiscovered(await api.discoverConnection(connectionId))
    } catch (e) {
      setError(e as HelixError)
    } finally {
      setBusy(false)
    }
  }

  /** Re-run the blocking test after fixing whatever it named. */
  async function retest() {
    if (!connectionId) return
    setBusy(true)
    setError(null)
    try {
      setTestResult(await api.testConnection(connectionId))
    } catch (e) {
      setError(e as HelixError)
    } finally {
      setBusy(false)
    }
  }

  const stepIndex = STEPS.findIndex((s) => s.id === step)

  return (
    <div className="space-y-5 animate-fade-up">
      <PageHeader
        eyebrow="Catalogue ▸ Connect"
        title="Connect a source"
        sub="Helix reads your systems of record in place. Credentials go straight to the vault — they are written once, used just-in-time, and displayed to nobody."
        right={
          <Link to="/catalogue/connections" className="btn btn-light">
            <ArrowLeft size={14} /> All connections
          </Link>
        }
      />

      {/* Step rail. An unreachable step says why rather than looking clickable. */}
      <div className="flex flex-wrap items-center gap-1.5 rounded-xl border border-ink-900/[0.07] bg-white px-4 py-3">
        {STEPS.map((s, i) => {
          const done = i < stepIndex || step === 'done'
          const current = s.id === step
          return (
            <div key={s.id} className="flex items-center gap-1.5">
              {i > 0 && <span className="mx-1 h-px w-6 bg-ink-900/10" />}
              <span
                className={cx(
                  'flex items-center gap-2 rounded-lg px-2.5 py-1 text-[12px] font-medium',
                  current && 'bg-brand-500/[0.10] text-brand-600',
                  done && !current && 'text-ok',
                  !current && !done && 'text-ink-300',
                )}
              >
                <span
                  className={cx(
                    'flex h-5 w-5 items-center justify-center rounded-full text-[10px] font-bold',
                    current && 'bg-brand-500 text-white',
                    done && !current && 'bg-ok text-white',
                    !current && !done && 'bg-ink-900/[0.07] text-ink-400',
                  )}
                >
                  {done && !current ? <Check size={11} /> : i + 1}
                </span>
                {s.label}
              </span>
            </div>
          )
        })}
      </div>

      {error && <ErrorNote error={error} />}

      {/* ---- 1 · Source ------------------------------------------------- */}
      {step === 'source' && (
        <Section
          title="Choose a source type"
          icon={<Database size={15} />}
          sub="This list comes from the platform's connector registry — a connector that is specified but not installed is absent rather than offered and broken."
        >
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {connectors.map((c) => (
              <button
                key={c.kind}
                onClick={() => {
                  setKind(c.kind)
                  setStep('credentials')
                }}
                className="group flex flex-col items-start gap-2 rounded-xl border border-ink-900/[0.10] bg-white p-4 text-left transition-all hover:-translate-y-0.5 hover:border-brand-500/40 hover:shadow-card-light"
              >
                <div className="flex w-full items-center justify-between">
                  {/* The provider's own mark. At a glance across a grid of
                      connectors, the brand colour is what the eye sorts by
                      long before it reads a word — which is exactly why a
                      wall of identical grey database glyphs is unusable. */}
                  <BrandMark kind={c.kind} size={36} label="" />
                  <Chip>{c.freshness_label?.split('·')[0]?.trim() ?? c.capabilities?.capture_tier}</Chip>
                </div>
                <span className="text-[14px] font-semibold text-ink-900">{c.name}</span>
                <span className="flex flex-wrap gap-1">
                  {c.capabilities?.incremental && <Chip variant="light">incremental</Chip>}
                  {c.capabilities?.pushdown && <Chip variant="light">pushdown</Chip>}
                  {c.capabilities?.deletes_detectable === false && (
                    <Chip
                      variant="light"
                      title="A watermark poll cannot see deletions. Declared honestly rather than discovered later as a lake that only ever grows."
                    >
                      no delete detection
                    </Chip>
                  )}
                </span>
              </button>
            ))}
            {connectors.length === 0 && (
              <div className="col-span-full rounded-xl border border-dashed border-ink-900/15 bg-paper-50 p-6 text-center text-[12.5px] text-ink-400">
                The platform reported no installed connectors.
              </div>
            )}
          </div>

          <div className="mt-5 rounded-xl border border-ink-900/[0.07] bg-paper-50 p-4">
            <div className="flex items-center gap-2 text-[12.5px] font-semibold text-ink-900">
              <FileText size={14} className="text-ink-400" />
              Documents and unstructured files
            </div>
            <p className="mt-1 text-[11.5px] leading-relaxed text-ink-500">
              Document ingest shares this same wizard. Choose{' '}
              <strong>Local Files &amp; Folders</strong> and you can either upload the documents
              from this machine or point at a folder the server already sees — a mounted share is
              read in place, with nothing copied and no upload limit. Extraction failures become
              concepts that say why they failed, never silently missing files.
            </p>
          </div>
        </Section>
      )}

      {/* ---- 2 · Credentials --------------------------------------------- */}
      {step === 'credentials' && chosen && (
        <CredentialsStep
          connector={chosen}
          name={name}
          onName={setName}
          values={values}
          onValues={setValues}
          method={method}
          onMethod={setMethod}
          busy={busy}
          error={error}
          onBack={() => setStep('source')}
          onSubmit={createAndTest}
        />
      )}

      {/* ---- 3 · Test (BLOCKING) ----------------------------------------- */}
      {step === 'test' && (
        <Section
          title="Connection test"
          icon={<ShieldCheck size={15} />}
          sub="This step blocks. Read-only is measured by attempting a write inside a transaction that is rolled back — never assumed from configuration."
        >
          {busy && !testResult && (
            <div className="flex items-center gap-3 py-6 text-[13px] text-ink-500">
              <Loader2 size={16} className="animate-spin text-brand-500" />
              Reaching the source…
            </div>
          )}

          {testResult && testResult.ok && (
            <>
              <div className="flex flex-wrap items-center gap-3 rounded-xl border border-ok/25 bg-ok/[0.05] px-4 py-3">
                <Check size={17} className="text-ok" />
                <span className="text-[13.5px] font-semibold text-ink-900">Connected.</span>
                <span className="font-mono text-[11.5px] text-ink-500">{testResult.detail}</span>
              </div>

              <div className="mt-4 grid gap-3 sm:grid-cols-2">
                <div
                  className={cx(
                    'rounded-xl border p-4',
                    testResult.read_only_verified
                      ? 'border-ok/25 bg-ok/[0.04]'
                      : 'border-warn/30 bg-warn/[0.05]',
                  )}
                >
                  <div className="text-[10.5px] font-semibold uppercase tracking-[0.1em] text-ink-400">
                    Read-only
                  </div>
                  <div className="mt-1 text-[14px] font-semibold text-ink-900">
                    {testResult.read_only_verified ? 'Verified' : 'This connection can write'}
                  </div>
                  <p className="mt-1.5 text-[11.5px] leading-relaxed text-ink-500">
                    {testResult.read_only_verified
                      ? 'A write was attempted and the database refused it.'
                      : 'A write was attempted and succeeded. Read-only comes from the GRANT on the technical user, not from our intention to issue only SELECTs — use the least-privilege script on the connection page to tighten it.'}
                  </p>
                </div>
                <div className="rounded-xl border border-ink-900/[0.07] bg-white p-4">
                  <div className="text-[10.5px] font-semibold uppercase tracking-[0.1em] text-ink-400">
                    Permitted operations
                  </div>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {(testResult.permitted_operations ?? []).map((o: string) => (
                      <Chip key={o} variant={o === 'write' ? 'light' : 'brand'}>
                        {o}
                      </Chip>
                    ))}
                  </div>
                </div>
              </div>

              <div className="mt-5">
                <button className="btn btn-brand" onClick={runDiscovery} disabled={busy}>
                  <Search size={14} /> Discover structure
                </button>
              </div>
            </>
          )}

          {testResult && !testResult.ok && (
            <div className="space-y-4">
              <div className="rounded-xl border border-danger/30 bg-danger/[0.05] p-4">
                <div className="flex items-center gap-2.5">
                  <AlertTriangle size={17} className="text-danger" />
                  <span className="text-[13.5px] font-semibold text-ink-900">
                    Could not connect
                  </span>
                  <Badge tone="danger">{testResult.failure_class}</Badge>
                </div>
                <p className="mt-2.5 text-[12.5px] leading-relaxed text-ink-700">
                  {testResult.remediation}
                </p>
                {testResult.detail && (
                  <pre className="mt-3 overflow-x-auto rounded-lg bg-ink-900/[0.04] p-3 font-mono text-[11px] leading-relaxed text-ink-600">
                    {testResult.detail}
                  </pre>
                )}
              </div>

              {testResult.grant_script && <GrantScript script={testResult.grant_script} />}

              <div className="flex items-center gap-3">
                <button className="btn btn-light" onClick={() => setStep('credentials')}>
                  <ArrowLeft size={14} /> Change credentials
                </button>
                <button className="btn btn-brand" onClick={retest} disabled={busy}>
                  {busy ? <Loader2 size={14} className="animate-spin" /> : null} Test again
                </button>
              </div>
            </div>
          )}
        </Section>
      )}

      {/* ---- 4 · Discover ------------------------------------------------ */}
      {step === 'discover' && (
        <Section
          title="Discovered structure"
          icon={<Search size={15} />}
          sub="Names, types and keys only. Row counts and sampled values require profiling, which is a separate elevation."
        >
          {busy && (
            <div className="flex items-center gap-3 py-6 text-[13px] text-ink-500">
              <Loader2 size={16} className="animate-spin text-brand-500" />
              Reading information_schema…
            </div>
          )}

          {discovered && (
            <>
              {discovered.warning && (
                <div className="mb-4 rounded-xl border border-warn/30 bg-warn/[0.06] px-4 py-3 text-[12.5px] leading-relaxed text-ink-700">
                  <strong>{discovered.warning}</strong> An empty discovery almost always means the
                  technical user lacks metadata grants rather than that the source is empty — which
                  is why this is a warning and not a success message.
                </div>
              )}

              <div className="mb-4 flex flex-wrap items-center gap-3">
                <Badge tone="ok">{discovered.discovered} object(s)</Badge>
                {discovered.inferred_prefixes?.length > 0 && (
                  <Chip title="Measured: the longest prefix that more than 60% of discovered objects actually carry. Nothing is stripped when no prefix clears the bar.">
                    inferred prefix: {discovered.inferred_prefixes.join(', ')}
                  </Chip>
                )}
              </div>

              <div className="overflow-x-auto">
                <table className="tbl">
                  <thead>
                    <tr>
                      <th>Object</th>
                      <th className="text-right">Fields</th>
                      <th>Suggested sensitivity</th>
                      <th>Why</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(discovered.objects ?? []).map((o: any) => (
                      <tr key={o.id}>
                        <td>
                          <span className="font-medium text-ink-900">{o.name}</span>
                          {o.schema && (
                            <span className="ml-1.5 font-mono text-[10.5px] text-ink-300">
                              {o.schema}
                            </span>
                          )}
                        </td>
                        {/* A document has no columns. The files connector
                            describes one with a handful of metadata fields, and
                            calling those "columns" on a PDF invites somebody to
                            go looking for a schema that does not exist. */}
                        <td className="text-right font-mono text-[12px] text-ink-600">
                          {o.kind === 'table' || o.kind === 'view' ? (
                            o.columns
                          ) : (
                            <span className="text-ink-300">—</span>
                          )}
                        </td>
                        <td>
                          {o.suggested_sensitivity ? (
                            <Badge tone={o.suggested_sensitivity === 'pii' ? 'warn' : 'muted'}>
                              {o.suggested_sensitivity}
                              {o.confidence ? ` · ${o.confidence}` : ''}
                            </Badge>
                          ) : (
                            <span className="text-[11.5px] text-ink-300">none suggested</span>
                          )}
                        </td>
                        <td className="max-w-[380px] text-[11px] leading-snug text-ink-500">
                          {/* Grouped by REASON, not listed per column. One rule
                              firing on four fields used to print four
                              near-identical sentences, and the repetition
                              buried the one thing that differed between rows. */}
                          {(() => {
                            const byWhy = new Map<string, string[]>()
                            ;(o.evidence ?? []).forEach((e: any) => {
                              const cols = byWhy.get(e.why) ?? []
                              if (e.column) cols.push(e.column)
                              byWhy.set(e.why, cols)
                            })
                            if (!byWhy.size) return <span className="text-ink-300">—</span>
                            return (
                              <ul className="space-y-0.5">
                                {[...byWhy.entries()].slice(0, 3).map(([why, cols]) => (
                                  <li key={why}>
                                    {cols.length > 0 && (
                                      <span className="font-mono text-ink-600">
                                        {cols.slice(0, 3).join(', ')}
                                        {cols.length > 3 ? ` +${cols.length - 3}` : ''}
                                      </span>
                                    )}{' '}
                                    {why}
                                  </li>
                                ))}
                                {byWhy.size > 3 && (
                                  <li className="text-ink-300">
                                    +{byWhy.size - 3} more reason(s)
                                  </li>
                                )}
                              </ul>
                            )
                          })()}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="mt-4 rounded-xl border border-ink-900/[0.07] bg-paper-50 p-4">
                <p className="text-[12px] leading-relaxed text-ink-600">
                  {discovered.note}
                </p>
              </div>

              <div className="mt-5 flex items-center gap-3">
                <Link to="/lakes" className="btn btn-brand">
                  Build a lake from this <ArrowRight size={14} />
                </Link>
                <Link to="/catalogue/connections" className="btn btn-light">
                  Back to connections
                </Link>
              </div>
            </>
          )}
        </Section>
      )}
    </div>
  )
}

// ---------------------------------------------------------------------------
function Field({
  label,
  hint,
  children,
}: {
  label: string
  hint?: string
  children: React.ReactNode
}) {
  return (
    <label className="block">
      <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
        {label}
      </span>
      <div className="mt-1.5">{children}</div>
      {hint && <span className="mt-1 block text-[11px] leading-snug text-ink-400">{hint}</span>}
    </label>
  )
}

/**
 * The least-privilege grant script.
 *
 * It rides on a *failure* so the fix is one copy away, and it always includes
 * `ALTER DEFAULT PRIVILEGES` — the line teams omit, without which the grant is
 * point-in-time: the role reads today's tables and silently misses every table
 * created afterwards. That surfaces months later as "new tables stopped
 * appearing" and is close to undiagnosable from the symptom.
 */
function GrantScript({ script }: { script: string }) {
  const [copied, setCopied] = useState(false)
  useEffect(() => {
    if (!copied) return
    const t = window.setTimeout(() => setCopied(false), 1800)
    return () => window.clearTimeout(t)
  }, [copied])

  return (
    <div className="overflow-hidden rounded-xl border border-ink-900/[0.10] bg-white">
      <div className="flex items-center justify-between border-b border-ink-900/[0.07] bg-paper-50 px-4 py-2.5">
        <span className="text-[12px] font-semibold text-ink-900">Least-privilege grant script</span>
        <button
          onClick={() => {
            void navigator.clipboard.writeText(script)
            setCopied(true)
          }}
          className="btn btn-light !px-2.5 !py-1 !text-[11px]"
        >
          {copied ? <Check size={12} /> : <Copy size={12} />}
          {copied ? 'Copied' : 'Copy'}
        </button>
      </div>
      <pre className="max-h-[300px] overflow-auto p-4 font-mono text-[11px] leading-relaxed text-ink-700">
        {script}
      </pre>
    </div>
  )
}
