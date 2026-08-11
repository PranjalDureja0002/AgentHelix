import { useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import {
  AlertTriangle,
  CalendarClock,
  Check,
  ClipboardList,
  Clock,
  History,
  Layers,
  Loader2,
  Play,
  ShieldCheck,
  Target,
} from 'lucide-react'
import { api, useApi, type HelixError } from '../../lib/api'
import { Badge, Chip, Empty, ErrorNote, Loading, Section, Segmented, cx } from '../../components/ui'

/**
 * Govern — the four steward surfaces that make a governance claim falsifiable.
 *
 * They share a tab because they share a user: the person who owns whether the
 * meaning in this lake is trustworthy. Splitting them into four destinations
 * would mean four places to check the same question.
 *
 * · **Certification** — what a badge means, and what is about to stop meaning it.
 * · **Scorecards** — a number on the governance, drilling through to the concepts
 *   that produced it. A red number with no list is a complaint, not a tool.
 * · **Bulk** — a reorganisation as one recorded act rather than four thousand
 *   invisible edits, with a mandatory preview that goes stale in ten minutes.
 * · **Time-travel** — two independent clocks, and editing disabled behind a
 *   banner so nobody edits believing they are looking at the present.
 */
type View = 'certification' | 'scorecards' | 'bulk' | 'time'

export function TabGovern() {
  // Mounted on both the lake and the product. The product cockpit supplies
  // `productId` alongside `lakeId`, so the same four surfaces report on
  // whichever layer the reader is standing in.
  const { lakeId, productId } = useOutletContext<any>()
  const [view, setView] = useState<View>('certification')

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-3 rounded-xl border border-ink-900/[0.08] bg-paper px-4 py-3">
        <ShieldCheck size={16} className="text-brand-600" />
        <span className="text-[12.5px] leading-relaxed text-ink-600">
          The surfaces that decide whether this lake's meaning can be relied on — and the numbers
          the promotion gate reads.
        </span>
        <Segmented
          className="ml-auto"
          value={view}
          onChange={setView}
          options={[
            { value: 'certification', label: 'Certification' },
            { value: 'scorecards', label: 'Scorecards' },
            { value: 'bulk', label: 'Bulk' },
            { value: 'time', label: 'Time-travel' },
          ]}
        />
      </div>

      {view === 'certification' && <Certification lakeId={lakeId} productId={productId} />}
      {view === 'scorecards' && <Scorecards lakeId={lakeId} productId={productId} />}
      {view === 'bulk' && <BulkConsole lakeId={lakeId} productId={productId} />}
      {view === 'time' && <TimeTravel lakeId={lakeId} productId={productId} />}
    </div>
  )
}

// --------------------------------------------------------------------------
//  1 · Certification Manager
// --------------------------------------------------------------------------
function Certification({ lakeId, productId }: { lakeId: string; productId?: string }) {
  const { data, error, loading } = useApi<any>(() => api.certification(lakeId, productId), [lakeId, productId])

  const ladder: any[] = data?.ladder ?? []
  const total = ladder.reduce((n, l) => n + l.count, 0)

  return (
    <div className="space-y-5">
      {loading && <Loading rows={4} />}
      {error && <ErrorNote error={error} />}

      {data && (
        <>
          <Section
            title="The ladder"
            icon={<ShieldCheck size={15} />}
            sub="uncertified → steward_verified → certified. Each rung is a claim about who has read the thing."
          >
            {/* Drawn to scale, because the shape of the ladder is the point: a
                lake that is 90% uncertified is not governed, whatever the badge
                on any single concept says. */}
            <div className="flex h-2.5 overflow-hidden rounded-full bg-ink-900/[0.06]">
              {ladder.map((l) => (
                <div
                  key={l.level}
                  className={cx(
                    l.level === 'certified'
                      ? 'bg-ok'
                      : l.level === 'steward_verified'
                        ? 'bg-pwc-logo-bright'
                        : 'bg-ink-300',
                  )}
                  style={{ width: `${(l.count / Math.max(1, total)) * 100}%` }}
                  title={`${l.count} ${l.level}`}
                />
              ))}
            </div>
            <div className="mt-3 grid gap-3 sm:grid-cols-3">
              {ladder.map((l) => (
                <div key={l.level} className="rounded-lg border border-ink-900/[0.08] bg-paper p-3">
                  <div className="flex items-baseline gap-2">
                    <span className="figure text-[22px] leading-none">{l.count}</span>
                    <span className="text-[11.5px] font-semibold text-ink-700">
                      {l.level.replace(/_/g, ' ')}
                    </span>
                  </div>
                  <p className="mt-1 text-[11.5px] leading-snug text-ink-500">{l.meaning}</p>
                </div>
              ))}
            </div>
          </Section>

          <div className="grid gap-5 lg:grid-cols-2">
            <Section
              title="Lapsing"
              icon={<CalendarClock size={15} />}
              sub={`Raised ${data.notice_days} days before expiry, and again at expiry.`}
              bodyClass="p-0"
              right={
                data.expired.length > 0 ? (
                  <Badge tone="danger">{data.expired.length} expired</Badge>
                ) : undefined
              }
            >
              {data.expired.length === 0 && data.expiring_soon.length === 0 ? (
                <Empty
                  icon={<Check size={19} />}
                  tone="ok"
                  title="Nothing lapsing."
                  detail="No certificate in this lake expires within the notice window."
                />
              ) : (
                <ul className="divide-y divide-ink-900/[0.05]">
                  {[...data.expired, ...data.expiring_soon].map((c: any) => (
                    <li key={c.id} className="flex items-center gap-2 px-5 py-2.5">
                      <Clock
                        size={12}
                        className={(c.days_remaining ?? 0) <= 0 ? 'text-danger' : 'text-warn'}
                      />
                      <span className="min-w-0 flex-1 truncate text-[12.5px] text-ink-800">
                        {c.title ?? c.path}
                      </span>
                      <Chip variant="light">{c.node_type}</Chip>
                      <span
                        className={cx(
                          'text-[11.5px]',
                          (c.days_remaining ?? 0) <= 0 ? 'text-danger' : 'text-warn',
                        )}
                      >
                        {(c.days_remaining ?? 0) <= 0
                          ? `expired ${Math.abs(c.days_remaining)}d ago`
                          : `${c.days_remaining}d left`}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </Section>

            <Section
              title="Expiry by type"
              icon={<Target size={15} />}
              sub="Rules expire fastest — a statute moves underneath a definition without anyone touching it."
              bodyClass="p-0"
            >
              <ul className="divide-y divide-ink-900/[0.05]">
                {(data.expiry_policy ?? []).map((p: any) => (
                  <li key={p.node_type} className="flex items-center justify-between px-5 py-2">
                    <span className="text-[12.5px] text-ink-700">{p.node_type}</span>
                    <span className="font-mono text-[12px] text-ink-600">{p.months} months</span>
                  </li>
                ))}
              </ul>
            </Section>
          </div>

          <Section title="The rules that make a badge mean something" icon={<ShieldCheck size={15} />}>
            <ul className="space-y-1.5">
              {(data.rules ?? []).map((r: string, i: number) => (
                <li key={i} className="flex gap-2 text-[12.5px] leading-relaxed text-ink-600">
                  <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-pwc-logo-bright" />
                  {r}
                </li>
              ))}
            </ul>
          </Section>
        </>
      )}
    </div>
  )
}

// --------------------------------------------------------------------------
//  2 · Quality Scorecards
// --------------------------------------------------------------------------
function Scorecards({ lakeId, productId }: { lakeId: string; productId?: string }) {
  const { data, error, loading } = useApi<any>(() => api.scorecards(lakeId, productId), [lakeId, productId])
  const [open, setOpen] = useState<string | null>(null)

  return (
    <div className="space-y-5">
      {loading && <Loading rows={4} />}
      {error && <ErrorNote error={error} />}

      {data && (
        <>
          <Section
            title="Governance scorecards"
            icon={<Target size={15} />}
            sub="Seven metrics over this lake's shared layer. Every number opens to the concepts that produced it."
            bodyClass="p-0"
            right={<Chip variant="light">{data.total_concepts} concepts</Chip>}
          >
            <ul className="divide-y divide-ink-900/[0.05]">
              {(data.metrics ?? []).map((m: any) => (
                <li key={m.key}>
                  <button
                    className="flex w-full items-center gap-3 px-5 py-3.5 text-left transition-colors hover:bg-paper"
                    onClick={() => setOpen(open === m.key ? null : m.key)}
                    disabled={m.failing_count === 0}
                  >
                    <span className="min-w-0 flex-1">
                      <span className="flex flex-wrap items-center gap-2">
                        <span className="text-[13px] font-semibold text-ink-900">{m.label}</span>
                        <Badge
                          tone={
                            m.state === 'ok' ? 'ok' : m.state === 'watch' ? 'warn' : 'danger'
                          }
                        >
                          {m.state}
                        </Badge>
                        <span className="text-[11px] text-ink-400">target {m.target}%</span>
                      </span>
                      <span className="mt-0.5 block text-[11.5px] leading-snug text-ink-500">
                        {m.question} — {m.why}
                      </span>
                    </span>

                    <span className="shrink-0 text-right">
                      <span
                        className={cx(
                          'figure block text-[24px] leading-none',
                          m.state === 'ok'
                            ? 'text-ok'
                            : m.state === 'watch'
                              ? 'text-warn'
                              : 'text-danger',
                        )}
                      >
                        {m.pct === null ? '—' : `${m.pct}%`}
                      </span>
                      {m.failing_count > 0 && (
                        <span className="mt-0.5 block text-[11px] text-link">
                          {m.failing_count} failing →
                        </span>
                      )}
                    </span>
                  </button>

                  {/* The drill-through. A red number a person cannot open is a
                      complaint; this is a morning's work. */}
                  {open === m.key && m.failing.length > 0 && (
                    <div className="border-t border-ink-900/[0.05] bg-paper-50 px-5 py-3">
                      <ul className="space-y-1">
                        {m.failing.map((f: any) => (
                          <li key={f.id} className="flex items-center gap-2 text-[12px]">
                            <span className="font-mono text-[10.5px] text-ink-400">
                              {f.node_type}
                            </span>
                            <span className="text-ink-700">{f.title ?? f.path}</span>
                            <span className="truncate font-mono text-[10.5px] text-ink-300">
                              {f.path}
                            </span>
                          </li>
                        ))}
                      </ul>
                      {m.failing_truncated > 0 && (
                        <p className="mt-2 text-[11px] text-ink-400">
                          …and {m.failing_truncated} more. The cap is stated rather than silently
                          applied.
                        </p>
                      )}
                    </div>
                  )}
                </li>
              ))}
            </ul>
          </Section>

          <div className="rounded-xl border border-ink-900/[0.08] bg-paper px-4 py-3">
            <p className="text-[12px] leading-relaxed text-ink-600">
              <strong className="text-ink-800">No trend is shown.</strong> {data.trend_note}
            </p>
            <p className="mt-1.5 text-[11.5px] leading-relaxed text-ink-500">{data.gate_note}</p>
          </div>
        </>
      )}
    </div>
  )
}

// --------------------------------------------------------------------------
//  3 · Bulk Operations Console
// --------------------------------------------------------------------------
function BulkConsole({ lakeId, productId }: { lakeId: string; productId?: string }) {
  const { data, error, loading, reload } = useApi<any>(() => api.bulkHistory(lakeId), [lakeId])
  const [op, setOp] = useState('reowner')
  const [selector, setSelector] = useState<Record<string, any>>({ unowned: true })
  const [params, setParams] = useState<Record<string, any>>({})
  const [preview, setPreview] = useState<any>(null)
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState<string | null>(null)
  const [err, setErr] = useState<HelixError | null>(null)

  const ops: any[] = data?.ops ?? []
  const spec = ops.find((o) => o.key === op)

  async function runPreview() {
    setBusy('preview')
    setErr(null)
    setPreview(null)
    try {
      setPreview(await api.bulkPreview(lakeId, { op, selector, params, product_id: productId }))
    } catch (e) {
      setErr(e as HelixError)
    } finally {
      setBusy(null)
    }
  }

  async function apply() {
    if (!preview) return
    setBusy('apply')
    setErr(null)
    try {
      const r = await api.bulkApply(lakeId, {
        operation_id: preview.operation_id,
        reason: reason.trim(),
      })
      setPreview({ ...preview, applied: r })
      reload()
    } catch (e) {
      setErr(e as HelixError)
    } finally {
      setBusy(null)
    }
  }

  return (
    <div className="space-y-5">
      {loading && <Loading rows={3} />}
      {error && <ErrorNote error={error} />}

      <Section
        title="Bulk operations"
        icon={<ClipboardList size={15} />}
        sub="A reorganisation as one recorded act. Preview is mandatory — the database itself refuses an apply without one."
      >
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="block">
            <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
              Operation
            </span>
            <select
              value={op}
              onChange={(e) => {
                setOp(e.target.value)
                setPreview(null)
                setParams({})
              }}
              className="field-input mt-1.5 w-full text-[13px]"
            >
              {ops.map((o) => (
                <option key={o.key} value={o.key}>
                  {o.label}
                </option>
              ))}
            </select>
            {spec?.blurb && (
              <span className="mt-1 block text-[11px] leading-snug text-ink-400">{spec.blurb}</span>
            )}
          </label>

          <label className="block">
            <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
              {spec?.param ?? 'Value'}
            </span>
            <input
              value={params[spec?.param ?? 'value'] ?? ''}
              onChange={(e) => setParams({ [spec?.param ?? 'value']: e.target.value })}
              className="field-input mt-1.5 w-full font-mono text-[12.5px]"
              placeholder={spec?.param}
            />
          </label>
        </div>

        <div className="mt-4">
          <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
            Selection
          </span>
          <div className="mt-1.5 flex flex-wrap gap-3">
            {[
              ['unowned', 'No owner or steward'],
              ['node_type', 'Node type'],
              ['certification', 'Certification'],
              ['path_prefix', 'Path prefix'],
            ].map(([key, label]) =>
              key === 'unowned' ? (
                <label key={key} className="flex items-center gap-2 text-[12.5px] text-ink-700">
                  <input
                    type="checkbox"
                    checked={Boolean(selector.unowned)}
                    onChange={(e) => {
                      setSelector({ ...selector, unowned: e.target.checked || undefined })
                      setPreview(null)
                    }}
                    className="accent-brand-500"
                  />
                  {label}
                </label>
              ) : (
                <input
                  key={key}
                  value={selector[key] ?? ''}
                  onChange={(e) => {
                    setSelector({ ...selector, [key]: e.target.value || undefined })
                    setPreview(null)
                  }}
                  placeholder={label}
                  className="field-input !w-auto !py-1.5 text-[12px]"
                />
              ),
            )}
          </div>
          <p className="mt-2 text-[11px] leading-snug text-ink-400">
            Structural selection only — never free SQL. A bulk operation is powerful enough without
            also being arbitrary. It touches this lake's <strong>shared layer</strong>; a product's
            own forks are its own.
          </p>
        </div>

        {err && (
          <div className="mt-3">
            <ErrorNote error={err} />
          </div>
        )}

        <div className="mt-4 flex flex-wrap items-center gap-3">
          <button className="btn btn-light" onClick={runPreview} disabled={busy !== null}>
            {busy === 'preview' ? <Loader2 size={14} className="animate-spin" /> : <Play size={14} />}
            Preview
          </button>
          <span className="text-[11.5px] text-ink-400">
            A preview older than 10 minutes is stale and blocks apply — the lake moves.
          </span>
        </div>
      </Section>

      {preview && (
        <Section
          title={`Preview · ${preview.label}`}
          icon={<AlertTriangle size={15} />}
          sub={`${preview.item_count} concept(s) selected. Before and after per concept — "this affects 412" is not a review.`}
          bodyClass="p-0"
        >
          {(preview.warnings ?? []).length > 0 && (
            <div className="border-b border-warn/25 bg-warn/[0.06] px-5 py-2.5">
              {preview.warnings.map((w: string, i: number) => (
                <p key={i} className="text-[12px] leading-relaxed text-ink-700">
                  {w}
                </p>
              ))}
            </div>
          )}

          {preview.changes.length > 0 && (
            <ul className="max-h-[320px] divide-y divide-ink-900/[0.05] overflow-y-auto">
              {preview.changes.map((c: any) => (
                <li
                  key={c.id}
                  className={cx(
                    'flex items-center gap-2 px-5 py-2 text-[12px]',
                    c.no_change && 'opacity-50',
                  )}
                >
                  <Chip variant="light">{c.node_type}</Chip>
                  <span className="min-w-0 flex-1 truncate font-mono text-[11px] text-ink-600">
                    {c.path}
                  </span>
                  <span className="font-mono text-[11px] text-ink-400">{String(c.before)}</span>
                  <span className="text-ink-300">→</span>
                  <span className="font-mono text-[11px] text-ink-800">{String(c.after)}</span>
                </li>
              ))}
            </ul>
          )}

          {preview.applied ? (
            <div className="border-t border-ok/25 bg-ok/[0.05] px-5 py-3.5">
              <div className="flex items-center gap-2 text-[13px] font-semibold text-ink-900">
                <Check size={15} className="text-ok" />
                Applied to {preview.applied.applied} concept(s)
              </div>
              <p className="mt-1 text-[11.5px] leading-relaxed text-ink-600">
                {preview.applied.note}
              </p>
            </div>
          ) : (
            <div className="flex flex-wrap items-center gap-3 border-t border-ink-900/[0.06] bg-paper-50 px-5 py-3.5">
              <input
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                placeholder="Why? One ledger entry carries this — not four thousand."
                className="field-input min-w-[240px] flex-1 !py-1.5 text-[12px]"
              />
              <button
                className="btn btn-brand"
                onClick={apply}
                disabled={busy !== null || reason.trim().length < 3 || preview.item_count === 0}
              >
                {busy === 'apply' ? <Loader2 size={14} className="animate-spin" /> : <Check size={14} />}
                Apply
              </button>
            </div>
          )}
        </Section>
      )}

      <Section title="History" icon={<History size={15} />} bodyClass="p-0">
        {(data?.operations ?? []).length === 0 ? (
          <Empty title="No bulk operations yet." />
        ) : (
          <ul className="divide-y divide-ink-900/[0.05]">
            {(data?.operations ?? []).map((o: any) => (
              <li key={o.id} className="flex flex-wrap items-center gap-2 px-5 py-3">
                <span className="text-[12.5px] font-semibold text-ink-900">{o.label}</span>
                <Chip variant="light">{o.item_count} items</Chip>
                <Badge tone={o.state === 'applied' ? 'ok' : o.state === 'undone' ? 'muted' : 'warn'}>
                  {o.state}
                </Badge>
                {o.applied_at && (
                  <span className="text-[11px] text-ink-400">
                    {new Date(o.applied_at).toLocaleString()}
                  </span>
                )}
                {/* Disabled WITH the reason — a greyed button with no
                    explanation reads as a bug. */}
                <span className="ml-auto text-[11px] text-ink-400" title={o.undo_disabled_reason}>
                  {o.undoable ? 'undoable for 30 days' : o.undo_disabled_reason}
                </span>
              </li>
            ))}
          </ul>
        )}
      </Section>
    </div>
  )
}

// --------------------------------------------------------------------------
//  4 · Time-Travel
// --------------------------------------------------------------------------
function TimeTravel({ lakeId, productId }: { lakeId: string; productId?: string }) {
  const [recordedAt, setRecordedAt] = useState('')
  const [validAt, setValidAt] = useState('')
  const [coord, setCoord] = useState<{ recorded_at?: string; valid_at?: string }>({})

  const { data, error, loading } = useApi<any>(
    () => api.timeTravel(lakeId, { ...coord, ...(productId ? { product_id: productId } : {}) }),
    [lakeId, coord, productId],
  )

  return (
    <div className="space-y-5">
      {/* The banner is persistent, not a toast: nobody should edit believing
          they are looking at the present. */}
      {data && !data.coordinate.is_live && (
        <div className="flex flex-wrap items-center gap-3 rounded-xl border border-warn/35 bg-warn/[0.08] px-4 py-3">
          <History size={17} className="text-warn" />
          <span className="text-[12.5px] leading-relaxed text-ink-800">
            <strong>Viewing a past coordinate.</strong> {data.read_only_reason}
          </span>
        </div>
      )}

      <Section
        title="Two clocks"
        icon={<History size={15} />}
        sub="Record time is the auditor's clock; valid time is the analyst's. Collapsing them makes a late correction and a change in the world indistinguishable."
      >
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="block">
            <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
              Record time — when we wrote it down
            </span>
            <input
              type="datetime-local"
              value={recordedAt}
              onChange={(e) => setRecordedAt(e.target.value)}
              className="field-input mt-1.5 w-full text-[13px]"
            />
          </label>
          <label className="block">
            <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
              Valid time — when it was true of the world
            </span>
            <input
              type="date"
              value={validAt}
              onChange={(e) => setValidAt(e.target.value)}
              className="field-input mt-1.5 w-full text-[13px]"
            />
          </label>
        </div>
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <button
            className="btn btn-brand"
            onClick={() =>
              setCoord({
                recorded_at: recordedAt ? new Date(recordedAt).toISOString() : undefined,
                valid_at: validAt || undefined,
              })
            }
          >
            <History size={14} /> Travel
          </button>
          <button
            className="btn btn-light"
            onClick={() => {
              setRecordedAt('')
              setValidAt('')
              setCoord({})
            }}
          >
            Back to live
          </button>
          {data && (
            <span className="ml-auto text-[12px] text-ink-500">
              <strong className="text-ink-800">{data.count}</strong> concepts at this coordinate
              {!data.coordinate.is_live && (
                <>
                  {' '}
                  ·{' '}
                  <span className={data.delta < 0 ? 'text-warn' : 'text-ok'}>
                    {data.delta > 0 ? '+' : ''}
                    {data.delta}
                  </span>{' '}
                  vs live ({data.live_count})
                </>
              )}
            </span>
          )}
        </div>
      </Section>

      {loading && <Loading rows={4} />}
      {error && <ErrorNote error={error} />}

      {data && (
        <Section
          title="The lake at this coordinate"
          icon={<Layers size={15} />}
          sub={
            data.includes_retired
              ? 'Retired concepts are included — they existed then, and hiding them would answer a different question.'
              : undefined
          }
          bodyClass="p-0"
          right={data.read_only ? <Badge tone="muted">read only</Badge> : undefined}
        >
          {data.concepts.length === 0 ? (
            <Empty
              icon={<History size={19} />}
              title="Nothing existed at this coordinate."
              detail="The lake had not been compiled yet, or the date is before this organisation's first write."
            />
          ) : (
            <ul className="stagger divide-y divide-ink-900/[0.05]">
              {data.concepts.map((c: any) => (
                <li key={c.id} className="px-5 py-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-[13px] font-medium text-ink-900">
                      {c.title ?? c.path}
                    </span>
                    <Chip variant="light">{c.node_type}</Chip>
                    <Badge
                      tone={
                        c.certification === 'certified'
                          ? 'ok'
                          : c.certification === 'steward_verified'
                            ? 'brand'
                            : 'muted'
                      }
                    >
                      {c.certification}
                    </Badge>
                    {c.lifecycle !== 'active' && <Badge tone="muted">{c.lifecycle}</Badge>}
                    {c.recorded_to && (
                      <span
                        className="ml-auto text-[10.5px] text-ink-400"
                        title="Superseded after this coordinate — you are seeing the row as it stood."
                      >
                        superseded {new Date(c.recorded_to).toLocaleDateString()}
                      </span>
                    )}
                  </div>
                  <div className="mt-0.5 font-mono text-[10.5px] text-ink-400">{c.path}</div>
                  {c.description && (
                    <p className="mt-1 max-w-3xl truncate text-[12px] text-ink-500">
                      {c.description}
                    </p>
                  )}
                </li>
              ))}
            </ul>
          )}
        </Section>
      )}
    </div>
  )
}
