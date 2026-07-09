import { useState, type FormEvent, type ReactNode } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import {
  ArrowRight,
  CheckCircle2,
  Database,
  Download,
  FileText,
  Loader2,
  Network,
  Plus,
  RadioTower,
  Rows3,
  Server,
  Sparkles,
  Table2,
  Trash2,
  Upload,
  X,
  XCircle,
} from 'lucide-react'
import { BrandIcon } from '../../components/BrandIcon'
import { CdcPanel } from '../../components/CdcPanel'
import { Badge, PanelHeader, PillButton, TabHeader } from '../../components/ui'
import { CATALOG, type Connector } from '../../lib/connectorCatalog'
import { API_BASE, apiDelete, apiGet, apiPost, apiUpload } from '../../lib/api'
import { clsx } from '../../lib/format'
import { useSession } from '../../lib/session'
import { useAsync } from '../../lib/useAsync'

type Banner = { ok: boolean; text: string } | null

export function ConnectorsTab() {
  const persona = useSession((s) => s.persona)
  const canRun = ['admin', 'creator'].includes(persona.role)
  const sources = useAsync<any[]>(() => apiGet('/datasources'), [persona.email])
  const bundles = useAsync<any[]>(() => apiGet('/bundles'), [persona.email])
  const bundle = bundles.data?.[0]

  const [drawer, setDrawer] = useState<null | 'postgres' | 'files'>(null)
  const [tablesFor, setTablesFor] = useState<any | null>(null)
  const [cdcFor, setCdcFor] = useState<any | null>(null)
  const [banner, setBanner] = useState<Banner>(null)

  function pick(c: Connector) {
    if (!c.available || !canRun) return
    setDrawer(c.kind === 'files' ? 'files' : 'postgres')
  }

  return (
    <div className="space-y-9">
      <div className="relative overflow-hidden rounded-3xl border border-ink-900/[0.08] bg-white p-6 shadow-card-soft sm:p-8">
        <div
          className="pointer-events-none absolute -right-16 -top-24 h-72 w-72 rounded-full opacity-60 blur-3xl"
          style={{ background: 'radial-gradient(circle,#aed3f4,transparent 70%)' }}
        />
        <div
          className="pointer-events-none absolute -bottom-24 right-40 h-64 w-64 rounded-full opacity-50 blur-3xl"
          style={{ background: 'radial-gradient(circle,#d3c3f1,transparent 70%)' }}
        />
        <div className="relative">
          <TabHeader
            eyebrow="Connectors"
            title={<>Connect your <span className="text-sheen">enterprise data</span></>}
            sub="Structured systems and document stores read in place — never copied. Configure a source, introspect its raw tables, and hand it to a project to compile into your governed Context Lake."
            right={<Badge tone="info"><Database size={13} />{sources.data?.length ?? 0} configured</Badge>}
          />
        </div>
      </div>

      {banner && (
        <div className={clsx('flex items-center gap-2.5 rounded-xl border p-3.5 text-[13px]', banner.ok ? 'border-ok/30 bg-ok/[0.06] text-ok' : 'border-danger/30 bg-danger/[0.06] text-danger')}>
          {banner.ok ? <CheckCircle2 size={16} /> : <XCircle size={16} />}
          {banner.text}
        </div>
      )}
      {!canRun && <div className="rounded-xl border border-warn/30 bg-warn/[0.06] p-3.5 text-[13px] text-warn">Configuring sources requires the Creator or Admin persona (top-right).</div>}

      {/* Your data sources */}
      <section className="space-y-3">
        <h2 className="font-serif text-[22px] font-semibold tracking-tight text-ink-900">Your data sources</h2>
        {sources.data && sources.data.length > 0 ? (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
            {sources.data.map((ds) => (
              <DataSourceCard key={ds.id} ds={ds} canRun={canRun} setBanner={setBanner}
                onTables={() => setTablesFor(ds)} onCdc={() => setCdcFor(ds)} reload={sources.reload} />
            ))}
          </div>
        ) : (
          <div className="rounded-2xl border border-dashed border-ink-900/[0.14] bg-paper-50 p-8 text-center">
            <Server size={26} className="mx-auto text-ink-300" />
            <div className="mt-2 text-[14px] font-semibold text-ink-800">No sources yet</div>
            <p className="mt-1 text-[12.5px] text-ink-500">Pick a connector below — start with PostgreSQL to connect your pgAdmin database.</p>
          </div>
        )}
      </section>

      {tablesFor && <TablesPanel ds={tablesFor} onClose={() => setTablesFor(null)} />}

      {/* Catalogue */}
      <section className="space-y-7">
        <h2 className="font-serif text-[22px] font-semibold tracking-tight text-ink-900">Add a connector</h2>
        {CATALOG.map((cat) => (
          <div key={cat.title} className="space-y-3">
            <div className="flex items-baseline gap-3">
              <h3 className="text-[13.5px] font-semibold text-ink-800">{cat.title}</h3>
              <span className="text-[12px] text-ink-400">{cat.blurb}</span>
            </div>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {cat.connectors.map((c) => (
                <ConnectorCard key={c.name} c={c} disabled={!canRun} onClick={() => pick(c)} />
              ))}
            </div>
          </div>
        ))}
      </section>

      <AnimatePresence>
        {drawer === 'postgres' && (
          <PostgresDrawer
            onClose={() => setDrawer(null)}
            onConnected={(ds) => {
              setDrawer(null)
              sources.reload()
              setBanner({ ok: true, text: `Connected "${ds.name}" — ${ds.test?.tables ?? '?'} tables detected.` })
            }}
          />
        )}
        {drawer === 'files' && (
          <FilesDrawer
            bundleId={bundle?.id}
            onClose={() => setDrawer(null)}
            setBanner={(b) => { setBanner(b); bundles.reload() }}
          />
        )}
        {cdcFor && <CdcPanel ds={cdcFor} onClose={() => { setCdcFor(null); sources.reload() }} />}
      </AnimatePresence>
    </div>
  )
}

// ── connector card ──────────────────────────────────────────────────────────
function ConnectorCard({ c, onClick, disabled }: { c: Connector; onClick: () => void; disabled?: boolean }) {
  const clickable = c.available && !disabled
  return (
    <button
      onClick={onClick}
      disabled={!clickable}
      className={clsx(
        'group flex items-center gap-3.5 rounded-2xl border bg-white p-4 text-left transition-all duration-200',
        clickable
          ? 'border-ink-900/[0.08] shadow-card-soft hover:-translate-y-0.5 hover:border-brand-500/40 hover:shadow-card-hover'
          : 'border-ink-900/[0.06] opacity-70',
      )}
    >
      <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-ink-900/[0.06] bg-paper-50">
        <BrandIcon logo={c.logo} color={c.color} size={24} />
      </span>
      <span className="min-w-0 flex-1">
        <span className="block truncate text-[13.5px] font-semibold text-ink-900">{c.name}</span>
        <span className={clsx('mt-0.5 inline-flex items-center gap-1 text-[10.5px] font-semibold uppercase tracking-wide', c.available ? 'text-ok' : 'text-ink-400')}>
          {c.available ? <>Available <ArrowRight size={11} className="transition-transform group-hover:translate-x-0.5" /></> : 'Soon'}
        </span>
      </span>
    </button>
  )
}

// ── configured source card ──────────────────────────────────────────────────
function DataSourceCard({ ds, canRun, onTables, onCdc, reload, setBanner }: { ds: any; canRun: boolean; onTables: () => void; onCdc: () => void; reload: () => void; setBanner: (b: Banner) => void }) {
  const [busy, setBusy] = useState('')
  async function seed() {
    setBusy('seed')
    try {
      const r: any = await apiPost(`/datasources/${ds.id}/seed-hr`)
      setBanner({ ok: true, text: `Generated ${r.tables} HR tables (${r.total_rows.toLocaleString()} rows) into "${ds.name}".` })
      reload()
    } catch (e: any) {
      setBanner({ ok: false, text: String(e?.message ?? e) })
    } finally {
      setBusy('')
    }
  }
  async function remove() {
    await apiDelete(`/datasources/${ds.id}`)
    reload()
  }
  const ok = ds.status === 'ok'
  return (
    <div className="rounded-2xl border border-ink-900/[0.08] bg-white p-4 shadow-card-soft">
      <div className="flex items-center gap-3">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl border border-ink-900/[0.06] bg-paper-50">
          <BrandIcon logo={ds.kind === 'postgres' ? 'postgresql' : undefined} color="#2f6dff" size={22} />
        </span>
        <div className="min-w-0 flex-1">
          <div className="truncate text-[14px] font-semibold text-ink-900">{ds.name}</div>
          <div className="truncate font-mono text-[11px] text-ink-400">{ds.kind}://{ds.host}:{ds.port}/{ds.database}</div>
        </div>
        <Badge tone={ok ? 'ok' : 'danger'}>{ok ? 'connected' : 'error'}</Badge>
      </div>
      {ds.status_detail && <div className="mt-2 rounded-lg bg-danger/[0.06] p-2 text-[11px] text-danger">{ds.status_detail}</div>}
      <div className="mt-3 flex items-center justify-between">
        <span className="text-[12px] text-ink-500">{ds.table_count ?? 0} tables</span>
        <div className="flex items-center gap-1.5">
          <button onClick={onTables} className="inline-flex items-center gap-1 rounded-lg border border-ink-900/[0.1] bg-white px-2.5 py-1.5 text-[11.5px] font-semibold text-ink-700 hover:border-ink-900/25">
            <Table2 size={13} /> Tables
          </button>
          <button onClick={onCdc} className="inline-flex items-center gap-1 rounded-lg border border-violet/30 bg-violet/[0.06] px-2.5 py-1.5 text-[11.5px] font-semibold text-violet hover:bg-violet/10">
            <RadioTower size={13} /> CDC
          </button>
          {canRun && (
            <button onClick={seed} disabled={busy === 'seed'} className="inline-flex items-center gap-1 rounded-lg bg-ink-900 px-2.5 py-1.5 text-[11.5px] font-semibold text-white hover:bg-ink-800 disabled:opacity-40">
              {busy === 'seed' ? <Loader2 size={13} className="animate-spin" /> : <Sparkles size={13} />} Seed HR (30)
            </button>
          )}
          {canRun && (
            <button onClick={remove} className="rounded-lg p-1.5 text-ink-400 hover:bg-danger/10 hover:text-danger">
              <Trash2 size={14} />
            </button>
          )}
        </div>
      </div>
    </div>
  )
}

// ── raw tables panel ────────────────────────────────────────────────────────
function TablesPanel({ ds, onClose }: { ds: any; onClose: () => void }) {
  const persona = useSession((s) => s.persona)
  const data = useAsync<any>(() => apiGet(`/datasources/${ds.id}/tables`), [ds.id, persona.email])
  return (
    <div className="rounded-2xl border border-ink-900/[0.08] bg-white shadow-card-soft">
      <PanelHeader
        title={<>Raw source tables · <span className="text-ink-500">{ds.name}</span></>}
        icon={<Rows3 size={15} />}
        right={<button onClick={onClose} className="rounded-lg p-1 text-ink-400 hover:bg-paper-100"><X size={16} /></button>}
        className="border-b border-ink-900/[0.06]"
      />
      {data.error ? (
        <div className="p-5 text-[13px] text-danger">{data.error}</div>
      ) : data.loading ? (
        <div className="flex items-center gap-2 p-5 text-[13px] text-ink-400"><Loader2 size={15} className="animate-spin" /> reading schema…</div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[560px] text-[12.5px]">
            <thead className="bg-paper-50 text-ink-500">
              <tr>{['Table', 'Type', 'Columns', 'Rows', 'PK', 'FKs'].map((h) => (
                <th key={h} className="px-4 py-2.5 text-left font-mono text-[10px] uppercase tracking-wider">{h}</th>
              ))}</tr>
            </thead>
            <tbody>
              {(data.data?.tables ?? []).map((t: any) => (
                <tr key={t.name} className="border-t border-ink-900/[0.05] hover:bg-paper-50">
                  <td className="px-4 py-2 font-mono text-ink-800">{t.name}</td>
                  <td className="px-4 py-2"><Badge tone={t.kind === 'view' ? 'human' : 'muted'}>{t.kind}</Badge></td>
                  <td className="px-4 py-2 tabular-nums text-ink-600">{t.columns}</td>
                  <td className="px-4 py-2 tabular-nums text-ink-600">{t.rows != null ? t.rows.toLocaleString() : '—'}</td>
                  <td className="px-4 py-2 font-mono text-[11px] text-ink-400">{(t.primary_keys ?? []).join(', ') || '—'}</td>
                  <td className="px-4 py-2 tabular-nums text-ink-500">{t.foreign_keys}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="flex items-center justify-between gap-3 border-t border-ink-900/[0.06] bg-paper-50/60 px-4 py-3 text-[12px] text-ink-500">
            <span>{data.data?.tables?.length ?? 0} objects — read in place, nothing copied.</span>
            <span className="inline-flex items-center gap-1.5 text-brand-600">Next: create a Project to compile this into a Context Lake <ArrowRight size={13} /></span>
          </div>
        </div>
      )}
    </div>
  )
}

function parseConn(s: string) {
  try {
    const u = new URL(s.trim().replace(/^postgres(ql)?:\/\//, 'http://'))
    return {
      host: u.hostname, port: Number(u.port) || 5432, database: u.pathname.replace(/^\//, ''),
      username: decodeURIComponent(u.username), password: decodeURIComponent(u.password),
      sslmode: new URLSearchParams(u.search).get('sslmode') || '',
    }
  } catch { return null }
}

// ── PostgreSQL connect drawer ───────────────────────────────────────────────
function PostgresDrawer({ onClose, onConnected }: { onClose: () => void; onConnected: (ds: any) => void }) {
  const [form, setForm] = useState({ name: 'HR Production (Postgres)', host: 'localhost', port: 5432, database: '', username: 'postgres', password: '', sslmode: '' })
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  const set = (k: string, v: any) => setForm({ ...form, [k]: v })

  async function connect() {
    setBusy(true)
    setErr(null)
    try {
      const ds: any = await apiPost('/datasources/postgres', { ...form, sslmode: form.sslmode || null })
      if (ds.test?.ok) onConnected(ds)
      else setErr(ds.test?.error || 'connection failed')
    } catch (e: any) {
      setErr(String(e?.message ?? e))
    } finally {
      setBusy(false)
    }
  }

  const fld = 'w-full rounded-lg border border-ink-900/[0.12] bg-paper-50 px-3 py-2 text-[13px] text-ink-900 focus:border-brand-500/50 focus:bg-white focus:outline-none'
  return (
    <>
      <motion.div className="fixed inset-0 z-40 bg-carbon-950/40" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose} />
      <motion.aside
        className="fixed inset-y-0 right-0 z-50 flex w-full max-w-[440px] flex-col bg-white shadow-2xl"
        initial={{ x: '100%' }} animate={{ x: 0 }} exit={{ x: '100%' }} transition={{ type: 'tween', duration: 0.25 }}
      >
        <div className="flex items-center justify-between border-b border-ink-900/[0.07] px-6 py-4">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl border border-ink-900/[0.06] bg-paper-50"><BrandIcon logo="postgresql" size={24} /></span>
            <div>
              <div className="text-[15px] font-semibold text-ink-900">Connect PostgreSQL</div>
              <div className="text-[11.5px] text-ink-400">Read-only introspection · credentials stay in your VPC</div>
            </div>
          </div>
          <button onClick={onClose} className="rounded-lg p-1.5 text-ink-400 hover:bg-paper-100"><X size={18} /></button>
        </div>

        <div className="flex-1 space-y-4 overflow-y-auto p-6">
          <Field label="Paste connection string (optional — Neon, RDS, …)">
            <input className={fld} placeholder="postgresql://user:pass@host/db?sslmode=require"
              onChange={(e) => { const p = parseConn(e.target.value); if (p) setForm({ ...form, ...p }) }} />
          </Field>
          <Field label="Connection name"><input className={fld} value={form.name} onChange={(e) => set('name', e.target.value)} /></Field>
          <div className="grid grid-cols-[1fr_100px] gap-3">
            <Field label="Host"><input className={fld} value={form.host} onChange={(e) => set('host', e.target.value)} /></Field>
            <Field label="Port"><input className={fld} type="number" value={form.port} onChange={(e) => set('port', Number(e.target.value))} /></Field>
          </div>
          <Field label="Database"><input className={fld} placeholder="e.g. cortex_hr" value={form.database} onChange={(e) => set('database', e.target.value)} /></Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Username"><input className={fld} value={form.username} onChange={(e) => set('username', e.target.value)} /></Field>
            <Field label="Password"><input className={fld} type="password" value={form.password} onChange={(e) => set('password', e.target.value)} /></Field>
          </div>
          <Field label="SSL mode (optional)">
            <select className={fld} value={form.sslmode} onChange={(e) => set('sslmode', e.target.value)}>
              <option value="">default</option>
              {['disable', 'require', 'verify-full'].map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
          </Field>
          {err && <div className="rounded-lg border border-danger/30 bg-danger/[0.06] p-3 text-[12.5px] text-danger">{err}</div>}
          <p className="text-[11.5px] leading-relaxed text-ink-400">
            After connecting, use <b className="text-ink-600">Seed HR (30)</b> on the source card to generate a realistic 30-table HR schema into an empty database — then introspect its raw tables.
          </p>
        </div>

        <div className="flex items-center gap-2 border-t border-ink-900/[0.07] px-6 py-4">
          <button onClick={connect} disabled={busy || !form.database} className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-xl bg-brand-500 px-4 py-2.5 text-[13px] font-semibold text-white hover:bg-brand-600 disabled:opacity-40">
            {busy ? <Loader2 size={15} className="animate-spin" /> : <Plus size={15} />} Test &amp; Connect
          </button>
        </div>
      </motion.aside>
    </>
  )
}

// ── files / portability drawer ──────────────────────────────────────────────
function FilesDrawer({ bundleId, onClose, setBanner }: { bundleId?: number; onClose: () => void; setBanner: (b: Banner) => void }) {
  const [docPath, setDocPath] = useState('')
  const [busy, setBusy] = useState('')
  const open = (path: string) => window.open(`${API_BASE}${path}`, '_blank')

  async function ingest() {
    setBusy('docs')
    try {
      const r: any = await apiPost('/connectors/documents', docPath ? { path: docPath } : {})
      setBanner({ ok: true, text: `Ingested ${r.documents_added} documents from ${r.path}.` })
    } catch (e: any) {
      setBanner({ ok: false, text: String(e?.message ?? e) })
    } finally {
      setBusy('')
    }
  }
  async function importZip(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    if (!(form.get('file') as File)?.size) return
    setBusy('import')
    try {
      const r: any = await apiUpload('/bundles/import', form)
      setBanner({ ok: true, text: `Imported ${r.concepts} concepts as "${r.bundle_slug}".` })
    } catch (err: any) {
      setBanner({ ok: false, text: String(err?.message ?? err) })
    } finally {
      setBusy('')
    }
  }

  const fld = 'w-full rounded-lg border border-ink-900/[0.12] bg-paper-50 px-3 py-2 text-[13px] focus:outline-none'
  return (
    <>
      <motion.div className="fixed inset-0 z-40 bg-carbon-950/40" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose} />
      <motion.aside className="fixed inset-y-0 right-0 z-50 flex w-full max-w-[440px] flex-col bg-white shadow-2xl"
        initial={{ x: '100%' }} animate={{ x: 0 }} exit={{ x: '100%' }} transition={{ type: 'tween', duration: 0.25 }}>
        <div className="flex items-center justify-between border-b border-ink-900/[0.07] px-6 py-4">
          <div className="flex items-center gap-3">
            <span className="flex h-10 w-10 items-center justify-center rounded-xl border border-ink-900/[0.06] bg-paper-50"><FileText size={22} className="text-brand-600" /></span>
            <div className="text-[15px] font-semibold text-ink-900">Local files &amp; portability</div>
          </div>
          <button onClick={onClose} className="rounded-lg p-1.5 text-ink-400 hover:bg-paper-100"><X size={18} /></button>
        </div>
        <div className="flex-1 space-y-6 overflow-y-auto p-6">
          <div className="space-y-2">
            <div className="text-[12px] font-semibold uppercase tracking-[0.1em] text-ink-400">Ingest documents (PDF · Excel · CSV · notes)</div>
            <input className={fld} placeholder="directory path (blank = bundled samples)" value={docPath} onChange={(e) => setDocPath(e.target.value)} />
            <PillButton icon={busy === 'docs' ? <Loader2 size={13} className="animate-spin" /> : <FileText size={13} />} onClick={ingest} active>Ingest documents</PillButton>
          </div>
          <form onSubmit={importZip} className="space-y-2 border-t border-ink-900/[0.06] pt-5">
            <div className="text-[12px] font-semibold uppercase tracking-[0.1em] text-ink-400">Import an OKF bundle (.zip)</div>
            <input type="file" name="file" accept=".zip" className="block w-full text-[12px] file:mr-3 file:rounded-lg file:border-0 file:bg-ink-900 file:px-3 file:py-1.5 file:text-white" />
            <div className="flex gap-2">
              <input name="name" defaultValue="Imported OKF bundle" className={fld} />
              <input name="slug" defaultValue="imported" className="w-24 rounded-lg border border-ink-900/[0.12] bg-paper-50 px-3 py-2 text-[13px] focus:outline-none" />
            </div>
            <button type="submit" disabled={busy === 'import'} className="inline-flex items-center gap-1.5 rounded-lg bg-brand-500 px-3.5 py-1.5 text-[12px] font-semibold text-white hover:bg-brand-600 disabled:opacity-40"><Upload size={13} /> Import</button>
          </form>
          {bundleId && (
            <div className="space-y-2 border-t border-ink-900/[0.06] pt-5">
              <div className="text-[12px] font-semibold uppercase tracking-[0.1em] text-ink-400">Export &amp; visualize</div>
              <div className="flex flex-wrap gap-2">
                <PillButton icon={<Download size={13} />} onClick={() => open(`/bundles/${bundleId}/export`)}>Download .zip</PillButton>
                <PillButton icon={<Network size={13} />} onClick={() => open(`/bundles/${bundleId}/viz`)} active>Open viz.html</PillButton>
              </div>
            </div>
          )}
        </div>
      </motion.aside>
    </>
  )
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="flex flex-col gap-1.5">
      <span className="text-[10.5px] font-semibold uppercase tracking-[0.12em] text-ink-400">{label}</span>
      {children}
    </label>
  )
}
