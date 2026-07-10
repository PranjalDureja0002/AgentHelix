import { useEffect, useState, type ReactNode } from 'react'
import {
  Boxes,
  Check,
  CheckCircle2,
  ChevronDown,
  Copy,
  Download,
  FlaskConical,
  GitCompare,
  Globe,
  Link2,
  Loader2,
  Lock,
  Plug,
  Plus,
  Rocket,
  Share2,
  Terminal,
  Trash2,
  Upload,
  XCircle,
} from 'lucide-react'
import { Badge, Empty, PanelHeader, TabHeader } from '../../components/ui'
import { API_BASE, apiDelete, apiGet, apiPost, apiUpload } from '../../lib/api'
import { clsx } from '../../lib/format'
import { useSession } from '../../lib/session'
import { useAsync } from '../../lib/useAsync'

const STATUS_TONE = (s: string) =>
  s === 'approved' || s === 'published' ? 'ok' : s === 'in_review' ? 'warn' : s === 'deprecated' ? 'danger' : 'muted'

export function StudioTab() {
  const persona = useSession((s) => s.persona)
  const canWrite = ['admin', 'creator'].includes(persona.role)
  const canPublish = ['admin', 'owner'].includes(persona.role)

  const products = useAsync<any[]>(() => apiGet('/products'), [persona.email])
  const [productId, setProductId] = useState<number | null>(null)
  useEffect(() => {
    if (productId == null && products.data?.length) setProductId(products.data[0].id)
  }, [products.data, productId])
  const product = products.data?.find((p) => p.id === productId) ?? products.data?.[0]

  const [banner, setBanner] = useState<{ ok: boolean; text: string } | null>(null)
  const [gq, setGq] = useState('')
  const [running, setRunning] = useState(false)
  const [publishing, setPublishing] = useState(false)

  async function addGolden() {
    if (!product || !gq.trim()) return
    try { await apiPost(`/products/${product.id}/golden`, { question: gq.trim() }); setGq(''); products.reload() }
    catch (e: any) { setBanner({ ok: false, text: String(e?.message ?? e) }) }
  }
  async function delGolden(gid: number) {
    if (!product) return
    try { await apiDelete(`/products/${product.id}/golden/${gid}`); products.reload() }
    catch (e: any) { setBanner({ ok: false, text: String(e?.message ?? e) }) }
  }
  async function uploadGolden(f: File) {
    if (!product) return
    try {
      const form = new FormData(); form.append('file', f)
      const r: any = await apiUpload(`/products/${product.id}/golden/upload`, form)
      setBanner({ ok: true, text: `Imported ${r.count} golden test${r.count === 1 ? '' : 's'} from ${f.name}.` })
      products.reload()
    } catch (e: any) { setBanner({ ok: false, text: String(e?.message ?? e) }) }
  }

  async function runGolden() {
    if (!product || running) return
    setRunning(true)
    setBanner(null)
    try {
      const r: any = await apiPost(`/products/${product.id}/golden/run`)
      setBanner({ ok: r.failed === 0, text: `Golden tests: ${r.passed}/${r.total} passed (LLM-judged).` })
      products.reload()
    } catch (e: any) { setBanner({ ok: false, text: String(e?.message ?? e) }) }
    finally { setRunning(false) }
  }
  async function publish() {
    if (!product || publishing) return
    setPublishing(true)
    setBanner(null)
    try {
      const r: any = await apiPost(`/products/${product.id}/publish`)
      setBanner(r.published
        ? { ok: true, text: `Published v${r.version} — conformance + golden gates passed.` }
        : { ok: false, text: `Publish blocked: ${(r.reasons || []).join('; ')}` })
      products.reload()
    } catch (e: any) { setBanner({ ok: false, text: String(e?.message ?? e) }) }
    finally { setPublishing(false) }
  }
  async function toggleShare(enable: boolean) {
    if (!product) return
    try {
      const r: any = await apiPost(`/products/${product.id}/share`, { enable })
      setBanner(r.shared
        ? { ok: true, text: 'Shared — the lake is now live for external agents through the Consumption gateway.' }
        : r.reason
          ? { ok: false, text: r.reason }
          : { ok: true, text: 'Sharing disabled — external agents can no longer reach this lake.' })
      products.reload()
    } catch (e: any) { setBanner({ ok: false, text: String(e?.message ?? e) }) }
  }
  async function rollback(version: string) {
    if (!product) return
    try {
      const r: any = await apiPost(`/products/${product.id}/rollback`, { version })
      setBanner(r.rolled_back ? { ok: true, text: `Rolled back to v${version} → new v${r.new_version}.` } : { ok: false, text: 'rollback failed' })
      products.reload()
    } catch (e: any) { setBanner({ ok: false, text: String(e?.message ?? e) }) }
  }
  async function diff() {
    if (!product || (product.versions?.length ?? 0) < 2) return
    const vs = product.versions
    try {
      const d: any = await apiGet(`/products/${product.id}/diff?va=${vs[1].version}&vb=${vs[0].version}`)
      setBanner({ ok: true, text: `Diff v${vs[1].version}→v${vs[0].version}: ${d.changed.length} changed, ${d.added.length} added, ${d.removed.length} removed.` })
    } catch (e: any) { setBanner({ ok: false, text: String(e?.message ?? e) }) }
  }

  const published = product?.status === 'published'
  const shared = !!product?.shared

  return (
    <div className="space-y-6">
      <TabHeader
        eyebrow="Context Ops"
        title={<>Version, publish &amp; <span className="text-sheen">share</span></>}
        sub="The release lifecycle for your Context Lake — one governed approval gate (OKF conformance + golden tests), semantic versioning, and controlled sharing to external agents through the Consumption API."
        right={
          (products.data?.length ?? 0) > 0 ? (
            <select value={productId ?? ''} onChange={(e) => setProductId(Number(e.target.value))}
              className="rounded-lg border border-ink-900/[0.12] bg-paper-50 px-3 py-2 text-[13px] focus:outline-none">
              {(products.data ?? []).map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
          ) : undefined
        }
      />

      {banner && (
        <div className={clsx('flex items-center gap-2.5 rounded-xl border p-3.5 text-[13px]', banner.ok ? 'border-ok/30 bg-ok/[0.06] text-ok' : 'border-danger/30 bg-danger/[0.06] text-danger')}>
          {banner.ok ? <CheckCircle2 size={16} /> : <XCircle size={16} />}
          {banner.text}
        </div>
      )}

      {!product ? (
        <Empty icon={<Boxes size={28} />} text="No Context Product yet. Compile a lake in Context Foundry, then version and publish it here." />
      ) : (
        <>
          {/* lifecycle stepper */}
          <Stepper steps={[
            { label: 'Drafted', done: true },
            { label: 'Tested', done: (product.golden_tests ?? []).some((g: any) => g.last_result === 'pass') },
            { label: 'Published', done: published },
            { label: 'Shared', done: shared },
          ]} />

          <div className="grid grid-cols-1 gap-5 xl:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
            {/* ── Release ── */}
            <div className="rounded-2xl border border-ink-900/[0.08] bg-white shadow-card-soft">
              <PanelHeader
                title={product.name}
                icon={<Rocket size={15} />}
                right={<div className="flex items-center gap-1.5"><Badge tone={STATUS_TONE(product.status)}>{product.status}</Badge>{shared && <Badge tone="ok"><Share2 size={11} /> shared</Badge>}</div>}
                className="border-b border-ink-900/[0.06]"
              />
              <div className="space-y-4 p-4">
                <p className="text-[12.5px] text-ink-500">{product.purpose}</p>

                <div className="space-y-2">
                  <div className="text-[10.5px] font-semibold uppercase tracking-[0.12em] text-ink-400">Golden tests · release gate</div>
                  {(product.golden_tests ?? []).length === 0 && <div className="text-[12px] text-ink-400">No golden tests yet — add a question below, or upload a CSV/Excel suite. Each runs through the copilot's grounded pipeline and is scored by an LLM judge; all must pass to publish.</div>}
                  {(product.golden_tests ?? []).map((g: any) => (
                    <GoldenRow key={g.id} g={g} running={running} canWrite={canWrite} onDelete={() => delGolden(g.id)} />
                  ))}
                  {running && <div className="flex items-center gap-2 text-[11.5px] text-ink-400"><Loader2 size={13} className="animate-spin" /> Running each test through the answer pipeline + LLM judge…</div>}
                  {canWrite && (
                    <div className="flex items-center gap-1.5 pt-1">
                      <input value={gq} onChange={(e) => setGq(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && addGolden()}
                        placeholder="Add a golden question…"
                        className="min-w-0 flex-1 rounded-lg border border-ink-900/[0.1] bg-paper-50 px-2.5 py-1.5 text-[12px] focus:border-brand-500/50 focus:bg-white focus:outline-none" />
                      <button onClick={addGolden} disabled={!gq.trim()} className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-ink-900/[0.12] px-2.5 py-1.5 text-[11.5px] font-semibold text-ink-700 hover:border-brand-500/40 disabled:opacity-40"><Plus size={12} /> Add</button>
                      <label className="inline-flex shrink-0 cursor-pointer items-center gap-1 rounded-lg border border-ink-900/[0.12] px-2.5 py-1.5 text-[11.5px] font-semibold text-ink-700 hover:border-brand-500/40" title="Import a CSV/Excel suite (columns: question, expected)">
                        <Upload size={12} /> CSV/Excel
                        <input type="file" accept=".csv,.xlsx,.xlsm" className="hidden" onChange={(e) => { const f = e.target.files?.[0]; if (f) uploadGolden(f); e.currentTarget.value = '' }} />
                      </label>
                    </div>
                  )}
                </div>

                <div className="flex flex-wrap gap-2">
                  <button onClick={runGolden} disabled={!canWrite || running || publishing || (product.golden_tests ?? []).length === 0}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-ink-900/[0.12] bg-white px-3.5 py-2 text-[12.5px] font-semibold text-ink-700 transition-colors hover:border-brand-500/40 disabled:opacity-40">
                    {running ? <Loader2 size={13} className="animate-spin" /> : <FlaskConical size={13} />}
                    {running ? 'Running…' : 'Run golden tests'}
                  </button>
                  <button onClick={publish} disabled={!canPublish || publishing || running}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-brand-500 px-3.5 py-2 text-[12.5px] font-semibold text-white transition-colors hover:bg-brand-600 disabled:opacity-40">
                    {publishing ? <Loader2 size={13} className="animate-spin" /> : <Rocket size={13} />}
                    {publishing ? 'Publishing…' : 'Publish release'}
                  </button>
                </div>
                {publishing && <div className="flex items-center gap-2 text-[11.5px] text-ink-400"><Loader2 size={13} className="animate-spin" /> Running the release gate — OKF conformance + golden tests — then packaging the version…</div>}
                {!canPublish && <div className="text-[11px] text-ink-400">Publishing &amp; sharing require the Owner or Admin persona (top-right).</div>}

                {product.versions?.length > 0 && (
                  <div className="space-y-2 border-t border-ink-900/[0.06] pt-3">
                    <div className="flex items-center justify-between">
                      <div className="text-[10.5px] font-semibold uppercase tracking-[0.12em] text-ink-400">Versions &amp; portability</div>
                      <div className="flex gap-3">
                        <button onClick={() => window.open(`${API_BASE}/products/${product.id}/export`, '_blank')} className="inline-flex items-center gap-1 text-[11px] text-brand-600 hover:underline"><Download size={12} /> Export OKF</button>
                        {product.versions.length >= 2 && <button onClick={diff} className="inline-flex items-center gap-1 text-[11px] text-brand-600 hover:underline"><GitCompare size={12} /> Diff last two</button>}
                      </div>
                    </div>
                    {product.versions.map((v: any, i: number) => (
                      <div key={v.version} className="flex items-center gap-2 text-[12px]">
                        <span className="font-mono text-ink-700">v{v.version}</span>
                        <span className="truncate text-[10.5px] text-ink-400">{v.notes ?? v.status}</span>
                        {canPublish && i > 0 && <button onClick={() => rollback(v.version)} className="ml-auto text-[11px] text-brand-600 hover:underline">rollback</button>}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {/* ── Share & integration ── */}
            <SharePanel product={product} shared={shared} published={published} canShare={canPublish} onToggle={toggleShare} />
          </div>
        </>
      )}
    </div>
  )
}

function GoldenRow({ g, running, canWrite, onDelete }: { g: any; running: boolean; canWrite: boolean; onDelete: () => void }) {
  const [open, setOpen] = useState(false)
  const pct = g.last_score != null ? Math.round(g.last_score * 100) : null
  const hasDetail = !!(g.expected || g.last_answer)
  return (
    <div className="overflow-hidden rounded-lg border border-ink-900/[0.06]">
      <div className="group flex items-center gap-2 px-2.5 py-1.5 text-[12px]">
        <span className={clsx('h-2 w-2 shrink-0 rounded-full', running ? 'animate-pulse bg-ink-300' : g.last_result === 'pass' ? 'bg-ok' : g.last_result === 'fail' ? 'bg-danger' : 'bg-ink-300')} />
        <button onClick={() => hasDetail && setOpen((o) => !o)} className="min-w-0 flex-1 truncate text-left text-ink-700 hover:text-ink-900">{g.question}</button>
        {pct != null && <span className={clsx('shrink-0 rounded px-1.5 py-0.5 font-mono text-[10px]', g.last_result === 'pass' ? 'bg-ok/10 text-ok' : 'bg-danger/10 text-danger')}>{pct}%</span>}
        {canWrite && <button onClick={onDelete} title="Remove" className="shrink-0 text-ink-300 opacity-0 transition-opacity hover:text-danger group-hover:opacity-100"><Trash2 size={13} /></button>}
        {hasDetail && <button onClick={() => setOpen((o) => !o)} className="shrink-0 text-ink-300 hover:text-ink-600"><ChevronDown size={14} className={clsx('transition-transform', open && 'rotate-180')} /></button>}
      </div>
      {open && (
        <div className="space-y-2 border-t border-ink-900/[0.06] bg-paper-50/60 px-2.5 py-2 text-[11.5px]">
          <div>
            <span className="font-semibold uppercase tracking-[0.08em] text-ink-400">Expected</span>
            <div className="mt-0.5 text-ink-700">{g.expected || '— (judged on responsiveness & grounding)'}</div>
          </div>
          <div>
            <span className="font-semibold uppercase tracking-[0.08em] text-ink-400">Actual answer</span>
            <div className="mt-0.5 whitespace-pre-wrap text-ink-600">{g.last_answer || 'Not run yet.'}</div>
          </div>
        </div>
      )}
    </div>
  )
}

function Stepper({ steps }: { steps: { label: string; done: boolean }[] }) {
  return (
    <div className="flex items-center gap-1 overflow-x-auto rounded-2xl border border-ink-900/[0.08] bg-white px-4 py-3 shadow-card-soft">
      {steps.map((s, i) => (
        <div key={s.label} className="flex flex-1 items-center gap-1">
          <div className="flex items-center gap-2">
            <span className={clsx('flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-[11px] font-bold', s.done ? 'bg-ok text-white' : 'bg-paper-100 text-ink-400')}>
              {s.done ? <Check size={13} /> : i + 1}
            </span>
            <span className={clsx('whitespace-nowrap text-[12.5px] font-semibold', s.done ? 'text-ink-800' : 'text-ink-400')}>{s.label}</span>
          </div>
          {i < steps.length - 1 && <span className={clsx('mx-1 h-px flex-1', s.done ? 'bg-ok/40' : 'bg-ink-900/10')} />}
        </div>
      ))}
    </div>
  )
}

function SharePanel({ product, shared, published, canShare, onToggle }: { product: any; shared: boolean; published: boolean; canShare: boolean; onToggle: (enable: boolean) => void }) {
  const slug = product.slug
  const token = product.share_token || '<share-token>'
  const rest = `${API_BASE}/consume`
  const mcpConfig = `{
  "mcpServers": {
    "cortex-okf": {
      "url": "${rest}/mcp",
      "headers": { "X-Share-Token": "${token}" }
    }
  }
}`
  const curl = `curl -s "${rest}/search?product=${slug}&q=headcount" \\
  -H "X-Share-Token: ${token}"`

  return (
    <div className="rounded-2xl border border-ink-900/[0.08] bg-white shadow-card-soft">
      <PanelHeader
        title="Share & integration"
        icon={<Share2 size={15} />}
        right={shared ? <Badge tone="ok"><Globe size={11} /> live</Badge> : <Badge tone="muted"><Lock size={11} /> private</Badge>}
        className="border-b border-ink-900/[0.06]"
      />
      <div className="space-y-4 p-4">
        {/* share toggle */}
        <div className="flex items-center justify-between gap-3 rounded-xl border border-ink-900/[0.08] bg-gradient-to-br from-paper-50 to-white p-3.5">
          <div className="min-w-0">
            <div className="text-[13px] font-semibold text-ink-900">Share with external agents</div>
            <div className="text-[11.5px] text-ink-500">Exposes this lake through the governed Consumption API. Requires a published release.</div>
          </div>
          <button role="switch" aria-checked={shared} disabled={!canShare || (!published && !shared)}
            onClick={() => onToggle(!shared)}
            className={clsx('relative h-6 w-11 shrink-0 rounded-full transition-colors disabled:opacity-40', shared ? 'bg-ok' : 'bg-ink-900/15')}>
            <span className={clsx('absolute top-0.5 h-5 w-5 rounded-full bg-white shadow transition-all', shared ? 'left-[22px]' : 'left-0.5')} />
          </button>
        </div>

        {!published && !shared && (
          <div className="rounded-xl border border-warn/30 bg-warn/[0.06] p-3.5 text-[12.5px] text-warn">
            <b>Not shared yet.</b> Publish a release above, then flip this switch. Until you do, no external agent can see this lake.
          </div>
        )}

        {shared ? (
          <div className="space-y-3">
            <div className="flex items-start gap-2 rounded-xl border border-ok/25 bg-ok/[0.05] p-3 text-[12.5px] text-ink-700">
              <Plug size={15} className="mt-0.5 shrink-0 text-ok" />
              <span>Agents consume this lake through the gateway below — <b>never</b> your source database. Any agent given the details below can now select this lake.</span>
            </div>

            <Field label="REST base — governed, read-only">
              <Copyable value={rest} mono />
            </Field>
            <div className="rounded-lg border border-ink-900/[0.07] bg-paper-50 p-3 text-[11.5px] text-ink-500">
              <div className="mb-1 flex items-center gap-1.5 font-semibold text-ink-600"><Link2 size={12} /> Endpoints</div>
              <div className="space-y-0.5 font-mono text-[10.5px] leading-relaxed">
                <div>GET&nbsp; /consume/products</div>
                <div>GET&nbsp; /consume/search?product={slug}&amp;q=…</div>
                <div>GET&nbsp; /consume/concept?product={slug}&amp;path=…</div>
                <div>POST /consume/data · {'{'} question, product {'}'}</div>
              </div>
            </div>

            <Field label="Share token — the credential agent developers embed">
              <Copyable value={token} mono mask />
            </Field>

            <Field label={<span className="inline-flex items-center gap-1"><Boxes size={12} /> MCP client config</span>}>
              <Copyable value={mcpConfig} block />
            </Field>

            <Field label={<span className="inline-flex items-center gap-1"><Terminal size={12} /> Try it (curl)</span>}>
              <Copyable value={curl} block />
            </Field>
          </div>
        ) : (
          <div className="rounded-xl border border-ink-900/[0.07] bg-paper-50 p-4 text-[12.5px] text-ink-500">
            When shared, this panel reveals the REST base, MCP config, and share token an agent developer pastes into their own environment to consume the lake.
          </div>
        )}
      </div>
    </div>
  )
}

function Field({ label, children }: { label: ReactNode; children: ReactNode }) {
  return (
    <label className="flex flex-col gap-1.5">
      <span className="text-[10.5px] font-semibold uppercase tracking-[0.12em] text-ink-400">{label}</span>
      {children}
    </label>
  )
}

function Copyable({ value, mono, block, mask }: { value: string; mono?: boolean; block?: boolean; mask?: boolean }) {
  const [copied, setCopied] = useState(false)
  const [revealed, setRevealed] = useState(false)
  const shown = mask && !revealed ? value.replace(/./g, '•').slice(0, 24) : value
  async function copy() {
    try { await navigator.clipboard.writeText(value); setCopied(true); setTimeout(() => setCopied(false), 1400) } catch { /* ignore */ }
  }
  if (block) {
    return (
      <div className="relative">
        <pre className="max-h-56 overflow-auto rounded-lg border border-ink-900/[0.08] bg-ink-900 p-3 font-mono text-[11px] leading-relaxed text-paper-100">{value}</pre>
        <button onClick={copy} className="absolute right-2 top-2 inline-flex items-center gap-1 rounded-md bg-white/10 px-2 py-1 text-[10.5px] font-semibold text-paper-100 hover:bg-white/20">
          {copied ? <Check size={11} /> : <Copy size={11} />} {copied ? 'copied' : 'copy'}
        </button>
      </div>
    )
  }
  return (
    <div className="flex items-center gap-1.5">
      <code className={clsx('min-w-0 flex-1 truncate rounded-lg border border-ink-900/[0.1] bg-paper-50 px-3 py-2 text-ink-700', mono && 'font-mono text-[11.5px]')}>{shown}</code>
      {mask && <button onClick={() => setRevealed((v) => !v)} className="shrink-0 rounded-lg border border-ink-900/[0.1] px-2.5 py-2 text-[11px] font-semibold text-ink-600 hover:border-ink-900/25">{revealed ? 'hide' : 'show'}</button>}
      <button onClick={copy} className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-ink-900/[0.1] px-2.5 py-2 text-[11px] font-semibold text-ink-600 hover:border-ink-900/25">
        {copied ? <Check size={12} /> : <Copy size={12} />}
      </button>
    </div>
  )
}
