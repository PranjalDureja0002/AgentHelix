import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertTriangle,
  Cable,
  CheckCircle2,
  Database,
  Loader2,
  Plus,
  ShieldCheck,
  Trash2,
} from 'lucide-react'
import { BrandMark } from '../../components/BrandMark'
import { api, useApi, type HelixError } from '../../lib/api'
import { ago } from '../areas/Dashboard'
import {
  Badge,
  Chip,
  Empty,
  ErrorNote,
  Loading,
  Metric,
  PageHeader,
  Section,
  cx,
} from '../../components/ui'

/**
 * The Connections Health Board.
 *
 * Connect's default surface is an **operations board, not a setup wizard** —
 * most days the question is "is everything still reachable?", not "let me add
 * something". So the last test result rides on each row: the two things an
 * operator opens this for — *is it up* and *is it genuinely read-only* — are
 * both answers from that test, and a board that hides them behind a click is a
 * list rather than a board.
 *
 * **Read-only is reported as measured, never as configured.** A source the
 * platform *could* write to shows an amber shield even when nothing ever will,
 * because the customer is buying their database's guarantee rather than our
 * intention.
 */
export function Connections() {
  const [confirming, setConfirming] = useState<any>(null)
  const [removing, setRemoving] = useState(false)
  const [removeError, setRemoveError] = useState<HelixError | null>(null)
  const [forceNeeded, setForceNeeded] = useState<any>(null)

  const { data, error, loading, reload } = useApi<any>(() => api.connections(), [])

  /**
   * Remove a source.
   *
   * The server refuses once a compile has read it, and names the namespaces
   * that would be left grounded in nothing. That refusal is shown as a second
   * question rather than swallowed — the operator is usually right that they
   * want it gone, and they should see what it costs before they say so again.
   */
  async function remove(id: string, force = false) {
    setRemoving(true)
    setRemoveError(null)
    try {
      await api.deleteConnection(id, force)
      setConfirming(null)
      setForceNeeded(null)
      reload()
    } catch (e) {
      const err = e as HelixError
      const ns = (err as any)?.details?.namespaces
      if (ns?.length) setForceNeeded({ error: err, namespaces: ns })
      else setRemoveError(err)
    } finally {
      setRemoving(false)
    }
  }
  const conns: any[] = data?.connections ?? []

  const active = conns.filter((c) => c.status === 'active').length
  const unverified = conns.filter((c) => c.read_only_verified === false).length
  const failing = conns.filter((c) => c.last_test && !c.last_test.ok).length

  const dialog = confirming && (
    <div className="fixed inset-0 z-50 grid place-items-center p-4">
      <div
        className="absolute inset-0 bg-ink-900/25 backdrop-blur-[2px]"
        onClick={() => {
          setConfirming(null)
          setForceNeeded(null)
          setRemoveError(null)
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
            {forceNeeded ? 'This source has been compiled' : `Remove ${confirming.name}?`}
          </h3>

          {!forceNeeded ? (
            <>
              <p className="mt-2 text-[12.5px] leading-relaxed text-ink-600">
                The connection, its discovery history and its stored key are removed.
                The ledger keeps the record of what was connected and when it went.
              </p>
              <div className="mt-3 flex items-center gap-2.5 rounded-lg border border-ink-900/[0.08] bg-paper-50 px-3 py-2">
                <BrandMark kind={confirming.connector_kind} size={26} label="" />
                <div className="min-w-0 text-[11.5px]">
                  <div className="font-medium text-ink-800">{confirming.name}</div>
                  <div className="font-mono text-ink-400">
                    {confirming.connector_kind} · {confirming.objects} objects
                  </div>
                </div>
              </div>
            </>
          ) : (
            <>
              <p className="mt-2 text-[12.5px] leading-relaxed text-ink-600">
                {forceNeeded.namespaces.length} namespace
                {forceNeeded.namespaces.length === 1 ? ' was' : 's were'} compiled from
                this source. Removing it leaves those concepts grounded in a source that
                no longer exists — they will still <em>look</em> grounded.
              </p>
              <div className="mt-3 max-h-40 overflow-y-auto rounded-lg border border-warn/25 bg-warn/[0.05]">
                {forceNeeded.namespaces.map((n: any) => (
                  <div
                    key={`${n.lake}:${n.namespace}`}
                    className="border-b border-ink-900/[0.05] px-3 py-1.5 text-[11.5px] last:border-0"
                  >
                    <span className="font-mono text-ink-700">{n.namespace}</span>
                    <span className="text-ink-400"> in {n.lake}</span>
                  </div>
                ))}
              </div>
              <p className="mt-2 text-[11.5px] leading-relaxed text-ink-500">
                <em>Which system said this?</em> gets asked precisely when somebody is
                disputing a number. Delete the lake first if you can.
              </p>
            </>
          )}

          {removeError && (
            <div className="mt-3">
              <ErrorNote error={removeError} />
            </div>
          )}
        </div>

        <div className="flex items-center justify-end gap-2 border-t border-ink-900/[0.07] bg-paper-50 px-5 py-3">
          <button
            className="btn btn-light"
            onClick={() => {
              setConfirming(null)
              setForceNeeded(null)
              setRemoveError(null)
            }}
          >
            Cancel
          </button>
          <button
            className="btn btn-brand"
            disabled={removing}
            onClick={() => remove(confirming.id, Boolean(forceNeeded))}
          >
            {removing ? <Loader2 size={14} className="animate-spin" /> : <Trash2 size={14} />}
            {forceNeeded ? 'Remove anyway' : 'Remove'}
          </button>
        </div>
      </div>
    </div>
  )

  return (
    <div className="space-y-5 animate-fade-up">
      {dialog}
      <PageHeader
        eyebrow="Catalogue"
        title="Connections"
        sub="Every source this organisation has approved, and whether each one is currently reachable. Sources are read in place — no rows are copied out."
        right={
          <Link to="/catalogue/connections/new" className="btn btn-brand">
            <Plus size={14} /> Connect a source
          </Link>
        }
      />

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <Metric icon={<Cable size={19} />} label="Bound sources" value={conns.length} tone="brand" />
        <Metric icon={<CheckCircle2 size={19} />} label="Active" value={active} tone="ok" />
        <Metric
          icon={<ShieldCheck size={19} />}
          label="Write-capable"
          value={unverified}
          tone={unverified ? 'warn' : 'muted'}
          hint="Measured by attempting a write, not by configuration"
        />
        <Metric
          icon={<AlertTriangle size={19} />}
          label="Failing"
          value={failing}
          tone={failing ? 'danger' : 'muted'}
        />
      </div>

      <Section
        title="Sources"
        icon={<Database size={15} />}
        sub="Capability flags are honest — a connector declares what it truly supports."
        right={
          <button onClick={reload} className="btn btn-light !px-3 !py-1.5 !text-[12px]">
            Refresh
          </button>
        }
        bodyClass="p-0"
      >
        {loading && <Loading rows={4} />}
        {error && (
          <div className="p-5">
            <ErrorNote error={error} />
          </div>
        )}

        {data && conns.length === 0 && (
          <Empty
            icon={<Cable size={19} />}
            title="No sources connected yet."
            detail="A Context Lake cannot be composed without at least one bound source — the Autopilot inspects a discovered schema before it asks you anything, and a brief against nothing produces generic questions instead of informed ones."
            action={
              <Link to="/catalogue/connections/new" className="btn btn-brand">
                <Plus size={14} /> Connect your first source
              </Link>
            }
          />
        )}

        {conns.length > 0 && (
          <div className="overflow-x-auto">
            <table className="tbl">
              <thead>
                <tr>
                  <th>Source</th>
                  <th>Connector</th>
                  <th>Freshness</th>
                  <th>Read-only</th>
                  <th>Deletions</th>
                  <th className="text-right">Objects</th>
                  <th>Last test</th>
                  <th className="w-10"><span className="sr-only">Actions</span></th>
                </tr>
              </thead>
              <tbody>
                {conns.map((c) => (
                  <tr key={c.id}>
                    <td>
                      <div className="flex items-center gap-2.5">
                        <BrandMark kind={c.connector_kind} size={26} label="" />
                        <div className="min-w-0">
                      <Link
                        to={`/catalogue/connections/${c.id}`}
                        className="font-medium text-ink-900 hover:text-brand-600"
                      >
                        {c.name}
                      </Link>
                      <div className="font-mono text-[10.5px] text-ink-300">
                        {(c.schemas ?? []).join(', ') || c.key}
                      </div>
                        </div>
                      </div>
                    </td>
                    <td className="text-[12px] text-ink-500">
                      {c.connector_kind}
                      <span className="ml-1 text-ink-300">{c.connector_version}</span>
                    </td>
                    <td>
                      <Chip
                        title="The declared capture tier. Freshness honesty is a feature — a 'live' badge over a daily poll destroys trust the moment somebody checks."
                      >
                        {c.capture_tier ?? 'T5'}
                      </Chip>
                    </td>
                    <td>
                      {c.read_only_verified ? (
                        <Badge tone="ok" title="Verified by attempting a write inside a transaction that was rolled back.">
                          verified
                        </Badge>
                      ) : (
                        <Badge
                          tone="warn"
                          title="This connection CAN write. Read-only comes from the GRANT on the technical user, not from our intention to only issue SELECTs."
                        >
                          write-capable
                        </Badge>
                      )}
                    </td>
                    <td>
                      {c.capabilities?.deletes_detectable ? (
                        <span className="text-[11.5px] text-ok">detectable</span>
                      ) : (
                        <span
                          className="text-[11.5px] text-warn"
                          title="A watermark poll cannot see deletions — a row that vanishes leaves no updated_at behind. Without snapshot diff the lake drifts upward forever."
                        >
                          not detectable
                        </span>
                      )}
                    </td>
                    <td className="text-right font-mono text-[12px] text-ink-600">{c.objects}</td>
                    <td>
                      {!c.last_test ? (
                        <span className="text-[11.5px] text-ink-300">never tested</span>
                      ) : c.last_test.ok ? (
                        <span className="text-[11.5px] text-ok">passed · {ago(c.last_test.at)}</span>
                      ) : (
                        <Link
                          to={`/catalogue/connections/${c.id}`}
                          className="text-[11.5px] font-medium text-danger hover:underline"
                          title={c.last_test.remediation ?? undefined}
                        >
                          {c.last_test.failure_class} · {ago(c.last_test.at)}
                        </Link>
                      )}
                    </td>
                    <td className="text-right">
                      <button
                        className="btn btn-light !px-1.5 !py-1 !text-[11.5px] hover:!border-danger hover:!text-danger"
                        onClick={() => setConfirming(c)}
                        title={`Remove ${c.name}`}
                        aria-label={`Remove ${c.name}`}
                      >
                        <Trash2 size={12} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Section>
    </div>
  )
}
