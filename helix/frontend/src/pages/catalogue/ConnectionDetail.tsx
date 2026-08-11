import { useMemo, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  ArrowLeft,
  Columns3,
  Database,
  FlaskConical,
  Layers,
  Link2,
  Loader2,
  RefreshCw,
  ScrollText,
  Settings2,
  ShieldCheck,
  Table2,
  Trash2,
} from 'lucide-react'
import { BrandMark } from '../../components/BrandMark'
import { api, useApi, type HelixError } from '../../lib/api'
import { ago } from '../areas/Dashboard'
import {
  Badge,
  Chip,
  CodeBlock,
  Empty,
  ErrorNote,
  Loading,
  Metric,
  Section,
  Segmented,
  Toolbar,
  cx,
} from '../../components/ui'

/**
 * One bound source, in full.
 *
 * The Connections board answers *is it up*. This answers the two questions that
 * follow — **what does it hold** and **has it been reliable** — and it is where
 * the operator lands from every row on that board, from the command palette,
 * and from a failing test.
 *
 * Reliability needs **history, not a latest row**: a source that failed four
 * times this week and passed once is not the same source as one that has always
 * passed, and the board cannot tell them apart. So the test tab is a list, and
 * a failure keeps its grant script attached — the fix stays one copy away long
 * after the failure scrolled off the board.
 */
type Tab = 'objects' | 'relationships' | 'tests' | 'config'

export function ConnectionDetail() {
  const { connectionId = '' } = useParams()
  const navigate = useNavigate()
  const [tab, setTab] = useState<Tab>('objects')
  const [busy, setBusy] = useState<null | 'test' | 'discover' | 'delete'>(null)
  const [actionError, setActionError] = useState<HelixError | null>(null)
  const [confirming, setConfirming] = useState(false)
  const [forceNeeded, setForceNeeded] = useState<any[] | null>(null)

  const conn = useApi<any>(() => api.connection(connectionId), [connectionId])
  const objs = useApi<any>(() => api.connectionObjects(connectionId), [connectionId])

  const c = conn.data
  const objects: any[] = objs.data?.objects ?? []

  /** Declared foreign keys, flattened across objects into readable pairs. */
  const relationships = useMemo(() => {
    const out: { from: string; to: string; cols: string; toCols: string }[] = []
    for (const o of objects) {
      for (const fk of o.foreign_keys ?? []) {
        const toTable = fk.references_table ?? fk.referred_table
        if (!toTable) continue
        const fromCols = fk.constrained_columns ?? (fk.column ? [fk.column] : [])
        const toCols = fk.referred_columns ?? (fk.references_column ? [fk.references_column] : [])
        out.push({
          from: o.name,
          to: toTable,
          cols: fromCols.join(', '),
          toCols: toCols.join(', '),
        })
      }
    }
    return out
  }, [objects])

  async function run(what: 'test' | 'discover') {
    setBusy(what)
    setActionError(null)
    try {
      if (what === 'test') await api.testConnection(connectionId)
      else await api.discoverConnection(connectionId)
      conn.reload()
      objs.reload()
    } catch (e) {
      setActionError(e as HelixError)
    } finally {
      setBusy(null)
    }
  }

  async function remove(force = false) {
    setBusy('delete')
    setActionError(null)
    try {
      await api.deleteConnection(connectionId, force)
      navigate('/catalogue/connections')
    } catch (e) {
      const err = e as HelixError
      const ns = (err as any)?.details?.namespaces
      if (ns?.length) setForceNeeded(ns)
      else setActionError(err)
    } finally {
      setBusy(null)
    }
  }

  if (conn.loading) return <Loading rows={6} />
  if (conn.error) return <ErrorNote error={conn.error} />
  if (!c) return null

  const lastTest = c.tests?.[0]
  const failures = (c.tests ?? []).filter((t: any) => !t.ok).length

  const dialog = confirming && (
    <div className="fixed inset-0 z-50 grid place-items-center p-4">
      <div
        className="absolute inset-0 bg-ink-900/25 backdrop-blur-[2px]"
        onClick={() => {
          setConfirming(false)
          setForceNeeded(null)
        }}
      />
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Remove source"
        className="relative w-full max-w-[500px] overflow-hidden rounded-2xl border border-ink-900/10 bg-white shadow-overlay"
      >
        <div className="px-5 py-4">
          <h3 className="font-serif text-[18px] text-ink-900">
            {forceNeeded ? 'This source has been compiled' : `Remove ${c.name}?`}
          </h3>
          {!forceNeeded ? (
            <p className="mt-2 text-[12.5px] leading-relaxed text-ink-600">
              The connection, its discovery history and its stored key are removed. The
              ledger keeps the record of what was connected and when it went.
            </p>
          ) : (
            <>
              <p className="mt-2 text-[12.5px] leading-relaxed text-ink-600">
                {forceNeeded.length} namespace{forceNeeded.length === 1 ? ' was' : 's were'}{' '}
                compiled from this source. Removing it leaves those concepts grounded in a
                source that no longer exists — they will still <em>look</em> grounded.
              </p>
              <div className="mt-3 max-h-40 overflow-y-auto rounded-lg border border-warn/25 bg-warn/[0.05]">
                {forceNeeded.map((n: any) => (
                  <div
                    key={`${n.lake}:${n.namespace}`}
                    className="border-b border-ink-900/[0.05] px-3 py-1.5 text-[11.5px] last:border-0"
                  >
                    <span className="font-mono text-ink-700">{n.namespace}</span>
                    <span className="text-ink-400"> in {n.lake}</span>
                  </div>
                ))}
              </div>
            </>
          )}
          {actionError && (
            <div className="mt-3">
              <ErrorNote error={actionError} />
            </div>
          )}
        </div>
        <div className="flex items-center justify-end gap-2 border-t border-ink-900/[0.07] bg-paper-50 px-5 py-3">
          <button
            className="btn btn-light"
            onClick={() => {
              setConfirming(false)
              setForceNeeded(null)
            }}
          >
            Cancel
          </button>
          <button
            className="btn btn-brand"
            disabled={busy === 'delete'}
            onClick={() => remove(Boolean(forceNeeded))}
          >
            {busy === 'delete' ? (
              <Loader2 size={14} className="animate-spin" />
            ) : (
              <Trash2 size={14} />
            )}
            {forceNeeded ? 'Remove anyway' : 'Remove'}
          </button>
        </div>
      </div>
    </div>
  )

  return (
    <div className="space-y-5 animate-fade-up">
      {dialog}

      <Link
        to="/catalogue/connections"
        className="inline-flex items-center gap-1.5 text-[12px] text-ink-500 hover:text-brand-600"
      >
        <ArrowLeft size={13} /> Connections
      </Link>

      {/* ---- identity ---------------------------------------------------- */}
      <div className="panel overflow-hidden">
        <div className="flex flex-wrap items-start justify-between gap-4 p-5">
          <div className="flex min-w-0 items-center gap-3.5">
            <BrandMark kind={c.connector_kind} size={44} label="" />
            <div className="min-w-0">
              <h1 className="font-serif text-[26px] leading-tight text-ink-900">{c.name}</h1>
              <div className="mt-1 flex flex-wrap items-center gap-2 font-mono text-[11px] text-ink-400">
                <span>{c.key}</span>
                <span className="text-ink-200">·</span>
                <span>
                  {c.connector_kind} {c.connector_version}
                </span>
                <span className="text-ink-200">·</span>
                <span>{c.auth_method}</span>
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              className="btn btn-light"
              disabled={busy !== null}
              onClick={() => run('test')}
              title="Reach the source and attempt a write inside a transaction that is rolled back."
            >
              {busy === 'test' ? (
                <Loader2 size={14} className="animate-spin" />
              ) : (
                <FlaskConical size={14} />
              )}
              Test
            </button>
            <button
              className="btn btn-light"
              disabled={busy !== null}
              onClick={() => run('discover')}
              title="Re-read structure. Existing concepts are untouched — discovery proposes, it never writes meaning."
            >
              {busy === 'discover' ? (
                <Loader2 size={14} className="animate-spin" />
              ) : (
                <RefreshCw size={14} />
              )}
              Re-discover
            </button>
            <button
              className="btn btn-light hover:!border-danger hover:!text-danger"
              disabled={busy !== null}
              onClick={() => setConfirming(true)}
            >
              <Trash2 size={14} /> Remove
            </button>
          </div>
        </div>

        {c.status !== 'active' && (
          <div className="border-t border-warn/25 bg-warn/[0.06] px-5 py-2.5 text-[12px] text-ink-700">
            This source is <strong>{c.status}</strong>
            {c.paused_reason ? ` — ${c.paused_reason}` : ''}. Nothing reads from it while
            it is not active.
          </div>
        )}
        {actionError && !confirming && (
          <div className="border-t border-ink-900/[0.06] p-4">
            <ErrorNote error={actionError} />
          </div>
        )}
      </div>

      {/* ---- the four numbers -------------------------------------------- */}
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <Metric
          icon={<Table2 size={19} />}
          label="Objects discovered"
          value={c.objects}
          tone="brand"
        />
        <Metric
          icon={<ShieldCheck size={19} />}
          label="Read-only"
          value={c.read_only_verified ? 'verified' : 'write-capable'}
          tone={c.read_only_verified ? 'ok' : 'warn'}
          hint="Measured by attempting a write, not by configuration"
        />
        <Metric
          icon={<Layers size={19} />}
          label="Capture tier"
          value={c.capture_tier ?? 'T5'}
          tone="muted"
          hint={
            c.capabilities?.deletes_detectable
              ? 'Deletions are detectable on this tier'
              : 'Deletions are NOT detectable — a row that vanishes leaves nothing behind'
          }
        />
        <Metric
          icon={<FlaskConical size={19} />}
          label="Last test"
          value={!lastTest ? 'never' : lastTest.ok ? 'passed' : lastTest.failure_class}
          tone={!lastTest ? 'muted' : lastTest.ok ? 'ok' : 'danger'}
          hint={lastTest ? ago(lastTest.at) : 'This source has not been reached yet'}
        />
      </div>

      {/* ---- what a compile made of it ----------------------------------- */}
      {c.compiled_into?.length > 0 && (
        <div className="panel flex flex-wrap items-center gap-2 px-4 py-3 text-[12px] text-ink-600">
          <Database size={14} className="text-brand-500" />
          <span>Compiled into</span>
          {c.compiled_into.map((n: any) => (
            <Link key={`${n.lake_id}:${n.namespace}`} to={`/lakes/${n.lake_id}`}>
              <Chip variant="light" title={`namespace ${n.namespace} in ${n.lake}`}>
                {n.namespace}
                <span className="ml-1 text-ink-400">{n.lake}</span>
              </Chip>
            </Link>
          ))}
          <span className="text-ink-400">
            — concepts here are grounded in this source. That is what makes removing it a
            second question rather than a button.
          </span>
        </div>
      )}

      {/* ---- tabs --------------------------------------------------------- */}
      <Section
        title={
          {
            objects: 'Discovered structure',
            relationships: 'Declared relationships',
            tests: 'Test history',
            config: 'Configuration',
          }[tab]
        }
        icon={
          {
            objects: <Columns3 size={15} />,
            relationships: <Link2 size={15} />,
            tests: <ScrollText size={15} />,
            config: <Settings2 size={15} />,
          }[tab]
        }
        sub={
          {
            objects:
              'Structure only. Row counts and sample values are a separate, elevated act — a table named layoff_candidates_2026 is a disclosure with zero rows attached.',
            relationships:
              'Read from the source’s own foreign keys, never inferred. This is the database stating its own referential truth.',
            tests:
              'Every attempt, not the latest. A source that fails intermittently reads as healthy on a board that keeps one row.',
            config:
              'What this connection was configured with. Secrets live in the vault and are referenced, never shown.',
          }[tab]
        }
        right={
          <Segmented<Tab>
            size="sm"
            ariaLabel="Connection detail view"
            value={tab}
            onChange={setTab}
            options={[
              { value: 'objects', label: `Objects ${objects.length ? `· ${objects.length}` : ''}` },
              {
                value: 'relationships',
                label: `Relationships ${relationships.length ? `· ${relationships.length}` : ''}`,
              },
              {
                value: 'tests',
                label: `Tests ${failures ? `· ${failures} failed` : ''}`,
              },
              { value: 'config', label: 'Configuration' },
            ]}
          />
        }
        bodyClass="p-0"
      >
        {tab === 'objects' && <ObjectsTab loading={objs.loading} objects={objects} note={objs.data?.note} />}
        {tab === 'relationships' && <RelationshipsTab rows={relationships} />}
        {tab === 'tests' && <TestsTab tests={c.tests ?? []} />}
        {tab === 'config' && <ConfigTab conn={c} />}
      </Section>
    </div>
  )
}

// --------------------------------------------------------------------------
//  Objects
// --------------------------------------------------------------------------
function ObjectsTab({
  loading,
  objects,
  note,
}: {
  loading: boolean
  objects: any[]
  note?: string
}) {
  const [open, setOpen] = useState<string | null>(null)

  if (loading) return <Loading rows={4} />
  if (!objects.length)
    return (
      <Empty
        icon={<Table2 size={19} />}
        title="Nothing discovered yet."
        detail="Run Discover to read this source’s structure. An empty result after a successful discovery almost always means the technical user lacks metadata grants rather than that the source is empty."
      />
    )

  return (
    <>
      <div className="overflow-x-auto">
        <table className="tbl">
          <thead>
            <tr>
              <th>Object</th>
              <th>Kind</th>
              <th className="text-right">Fields</th>
              <th>Suggested sensitivity</th>
              <th>Why</th>
            </tr>
          </thead>
          <tbody>
            {objects.map((o) => {
              const tabular = o.kind === 'table' || o.kind === 'view'
              const expanded = open === o.id
              return (
                <>
                  <tr
                    key={o.id}
                    className={cx(tabular && 'cursor-pointer')}
                    onClick={() => tabular && setOpen(expanded ? null : o.id)}
                  >
                    <td>
                      <span className="font-medium text-ink-900">{o.name}</span>
                      {o.schema && (
                        <span className="ml-1.5 font-mono text-[10.5px] text-ink-300">
                          {o.schema}
                        </span>
                      )}
                    </td>
                    <td className="text-[11.5px] text-ink-500">{o.kind}</td>
                    {/* A document has no columns — showing a number invites
                        somebody to go looking for a schema that isn't there. */}
                    <td className="text-right font-mono text-[12px] text-ink-600">
                      {tabular ? (
                        (o.columns ?? []).length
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
                      <Why evidence={o.evidence} />
                    </td>
                  </tr>
                  {expanded && (
                    <tr key={`${o.id}-cols`}>
                      <td colSpan={5} className="!bg-paper-50 !py-3">
                        <div className="flex flex-wrap gap-1.5">
                          {(o.columns ?? []).map((col: any) => (
                            <span
                              key={col.name ?? col}
                              className="rounded-md border border-ink-900/[0.08] bg-white px-2 py-1 font-mono text-[11px] text-ink-700"
                            >
                              {col.name ?? col}
                              {col.type && (
                                <span className="ml-1.5 text-ink-300">{col.type}</span>
                              )}
                            </span>
                          ))}
                        </div>
                      </td>
                    </tr>
                  )}
                </>
              )
            })}
          </tbody>
        </table>
      </div>
      {note && (
        <p className="border-t border-ink-900/[0.06] px-4 py-3 text-[12px] leading-relaxed text-ink-500">
          {note}
        </p>
      )}
    </>
  )
}

/**
 * Classification evidence, grouped by **reason** rather than listed per column.
 *
 * One rule firing on four fields printed four near-identical sentences, and the
 * repetition buried the one thing that differed between rows.
 */
function Why({ evidence }: { evidence?: any[] }) {
  const byWhy = new Map<string, string[]>()
  ;(evidence ?? []).forEach((e) => {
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
      {byWhy.size > 3 && <li className="text-ink-300">+{byWhy.size - 3} more reason(s)</li>}
    </ul>
  )
}

// --------------------------------------------------------------------------
//  Relationships
// --------------------------------------------------------------------------
function RelationshipsTab({ rows }: { rows: any[] }) {
  if (!rows.length)
    return (
      <Empty
        icon={<Link2 size={19} />}
        title="No foreign keys declared."
        detail="This source states no referential constraints of its own. That is not the same as having no relationships — it means joins here are a matter of convention, and the Autopilot will propose them from observed value overlap for a human to settle rather than assert them."
      />
    )
  return (
    <div className="overflow-x-auto">
      <table className="tbl">
        <thead>
          <tr>
            <th>From</th>
            <th>Column</th>
            <th>References</th>
            <th>Column</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={`${r.from}-${r.to}-${i}`}>
              <td className="font-medium text-ink-900">{r.from}</td>
              <td className="font-mono text-[11.5px] text-ink-600">{r.cols}</td>
              <td className="font-medium text-ink-900">{r.to}</td>
              <td className="font-mono text-[11.5px] text-ink-600">{r.toCols}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

// --------------------------------------------------------------------------
//  Tests
// --------------------------------------------------------------------------
function TestsTab({ tests }: { tests: any[] }) {
  if (!tests.length)
    return (
      <Empty
        icon={<FlaskConical size={19} />}
        title="This source has never been tested."
        detail="A test reaches the source, reads its catalogue, and attempts a write inside a transaction it rolls back — so read-only is reported as measured rather than as configured."
      />
    )
  return (
    <div className="divide-y divide-ink-900/[0.06]">
      {tests.map((t) => (
        <div key={t.id} className="p-4">
          <div className="flex flex-wrap items-center gap-2.5">
            <Badge tone={t.ok ? 'ok' : 'danger'}>{t.ok ? 'passed' : t.failure_class}</Badge>
            <span className="text-[12px] text-ink-500">{ago(t.at)}</span>
            {t.latency_ms != null && (
              <Chip variant="light">{t.latency_ms} ms</Chip>
            )}
            {t.server_version && <Chip variant="light">{t.server_version}</Chip>}
            {t.read_only_verified === true && <Chip variant="light">read-only verified</Chip>}
            {t.read_only_verified === false && (
              <Chip
                variant="light"
                title="The technical user CAN write. Read-only comes from the GRANT, not from our intention to only issue SELECTs."
              >
                write-capable
              </Chip>
            )}
          </div>

          {t.failure_detail && (
            <p className="mt-2 font-mono text-[11.5px] leading-relaxed text-ink-600">
              {t.failure_detail}
            </p>
          )}
          {t.remediation && (
            <p className="mt-1.5 text-[12px] leading-relaxed text-ink-700">{t.remediation}</p>
          )}
          {/* The single most useful artefact a failed permission test can
              produce. It stays attached to the failure rather than being
              regenerated, so the fix is one copy away weeks later. */}
          {t.grant_script && (
            <CodeBlock
              className="mt-3"
              language="sql"
              caption="Least-privilege grant — includes the FUTURE clause, so tables created after today are covered too."
              code={t.grant_script}
            />
          )}
        </div>
      ))}
    </div>
  )
}

// --------------------------------------------------------------------------
//  Configuration
// --------------------------------------------------------------------------
function ConfigTab({ conn }: { conn: any }) {
  const caps = Object.entries(conn.capabilities ?? {})
  const cfg = Object.entries(conn.config ?? {})

  return (
    <div className="grid gap-0 md:grid-cols-2 md:divide-x md:divide-ink-900/[0.06]">
      <div className="p-4">
        <h4 className="mb-3 text-[11px] font-semibold uppercase tracking-[0.14em] text-ink-400">
          Declared capabilities
        </h4>
        {!caps.length && <p className="text-[12px] text-ink-400">None declared.</p>}
        <ul className="space-y-1.5">
          {caps.map(([k, v]) => (
            <li key={k} className="flex items-center justify-between gap-3 text-[12px]">
              <span className="font-mono text-ink-600">{k}</span>
              <Badge tone={v ? 'ok' : 'muted'}>{v ? 'yes' : 'no'}</Badge>
            </li>
          ))}
        </ul>
        <p className="mt-3 text-[11.5px] leading-relaxed text-ink-500">
          A connector declares what it truly supports. <code>deletes_detectable</code> is
          the flag teams forget and the one that silently corrupts a lake — without it, a
          row that vanishes at the source stays in the graph forever.
        </p>
      </div>

      <div className="p-4">
        <h4 className="mb-3 text-[11px] font-semibold uppercase tracking-[0.14em] text-ink-400">
          Connection settings
        </h4>
        {!cfg.length && <p className="text-[12px] text-ink-400">Nothing beyond the credential.</p>}
        <ul className="space-y-1.5">
          {cfg.map(([k, v]) => (
            <li key={k} className="flex items-start justify-between gap-3 text-[12px]">
              <span className="font-mono text-ink-600">{k}</span>
              <span className="break-all text-right font-mono text-ink-800">
                {Array.isArray(v) ? v.join(', ') : String(v)}
              </span>
            </li>
          ))}
        </ul>
        <div className="mt-3 flex items-center gap-2 rounded-lg border border-ink-900/[0.07] bg-paper-50 px-3 py-2">
          <ShieldCheck size={14} className="shrink-0 text-ok" />
          <p className="text-[11.5px] leading-relaxed text-ink-600">
            {conn.has_credential
              ? 'The credential is held in the vault and referenced by this connection. It is not readable through any API, including this one.'
              : 'No credential is stored for this source.'}
          </p>
        </div>
      </div>
    </div>
  )
}
