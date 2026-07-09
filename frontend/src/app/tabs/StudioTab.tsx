import { useState, type ReactNode } from 'react'
import {
  BadgeCheck,
  Boxes,
  CheckCircle2,
  Download,
  FlaskConical,
  GitCompare,
  Rocket,
  Save,
  ShieldCheck,
  XCircle,
} from 'lucide-react'
import { Badge, Empty, PanelHeader, PillButton, TabHeader } from '../../components/ui'
import { TYPE_COLOR } from '../../components/OKFGraph'
import { API_BASE, apiGet, apiPatch, apiPost } from '../../lib/api'
import { clsx } from '../../lib/format'
import { useSession } from '../../lib/session'
import { useAsync } from '../../lib/useAsync'

const STATUS_TONE = (s: string) =>
  s === 'approved' || s === 'published' ? 'ok' : s === 'in_review' ? 'warn' : s === 'deprecated' ? 'danger' : 'muted'

const FLD =
  'w-full rounded-lg border border-ink-900/[0.1] bg-paper-50 px-3 py-2 text-[13px] text-ink-800 focus:border-brand-500/50 focus:bg-white focus:outline-none disabled:cursor-not-allowed disabled:bg-paper-100'

export function StudioTab() {
  const persona = useSession((s) => s.persona)
  const canWrite = ['admin', 'creator'].includes(persona.role)
  const canVerify = ['admin', 'creator', 'owner', 'steward'].includes(persona.role)
  const canPublish = ['admin', 'owner'].includes(persona.role)

  const products = useAsync<any[]>(() => apiGet('/products'), [persona.email])
  const product = products.data?.find((p) => p.slug === 'hr-workforce-360') ?? products.data?.[0]
  const bundleId = product?.bundle_id ?? null
  const concepts = useAsync<any[]>(
    () => (bundleId ? apiGet(`/bundles/${bundleId}/concepts`) : Promise.resolve([])),
    [bundleId, persona.email],
  )
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [banner, setBanner] = useState<{ ok: boolean; text: string } | null>(null)

  const grouped = groupByType(concepts.data ?? [])

  async function runGolden() {
    if (!product) return
    try {
      const r: any = await apiPost(`/products/${product.id}/golden/run`)
      setBanner({ ok: r.failed === 0, text: `Golden tests: ${r.passed}/${r.total} passed.` })
      products.reload()
    } catch (e: any) {
      setBanner({ ok: false, text: String(e?.message ?? e) })
    }
  }
  async function publish() {
    if (!product) return
    try {
      const r: any = await apiPost(`/products/${product.id}/publish`)
      setBanner(
        r.published
          ? { ok: true, text: `Published v${r.version} — conformance + golden gates passed.` }
          : { ok: false, text: `Publish blocked: ${(r.reasons || []).join('; ')}` },
      )
      products.reload()
    } catch (e: any) {
      setBanner({ ok: false, text: String(e?.message ?? e) })
    }
  }
  async function rollback(version: string) {
    if (!product) return
    try {
      const r: any = await apiPost(`/products/${product.id}/rollback`, { version })
      setBanner(r.rolled_back
        ? { ok: true, text: `Rolled back to v${version} → new v${r.new_version}.` }
        : { ok: false, text: 'rollback failed' })
      products.reload()
    } catch (e: any) {
      setBanner({ ok: false, text: String(e?.message ?? e) })
    }
  }
  async function diff() {
    if (!product || (product.versions?.length ?? 0) < 2) return
    const vs = product.versions
    try {
      const d: any = await apiGet(`/products/${product.id}/diff?va=${vs[1].version}&vb=${vs[0].version}`)
      setBanner({ ok: true, text: `Diff v${vs[1].version}→v${vs[0].version}: ${d.changed.length} changed, ${d.added.length} added, ${d.removed.length} removed.` })
    } catch (e: any) {
      setBanner({ ok: false, text: String(e?.message ?? e) })
    }
  }

  return (
    <div className="space-y-6">
      <TabHeader
        eyebrow="Studio"
        title="Author knowledge like software"
        sub="Edit concepts, verify them (human-in-the-loop), and publish a Context Product through the golden-test + conformance gate."
      />

      {banner && (
        <div className={clsx('flex items-center gap-2.5 rounded-xl border p-3.5 text-[13px]', banner.ok ? 'border-ok/30 bg-ok/[0.06] text-ok' : 'border-danger/30 bg-danger/[0.06] text-danger')}>
          {banner.ok ? <CheckCircle2 size={16} /> : <XCircle size={16} />}
          {banner.text}
        </div>
      )}

      <div className="grid grid-cols-1 gap-5 xl:grid-cols-[380px_1fr]">
        {/* left: product + concept list */}
        <div className="space-y-5">
          {product && (
            <div className="rounded-2xl border border-ink-900/[0.08] bg-white shadow-card-soft">
              <PanelHeader
                title={product.name}
                icon={<Boxes size={15} />}
                right={<Badge tone={STATUS_TONE(product.status)}>{product.status}</Badge>}
                className="border-b border-ink-900/[0.06]"
              />
              <div className="space-y-3 p-4">
                <p className="text-[12.5px] text-ink-500">{product.purpose}</p>
                <div className="space-y-1.5">
                  <div className="text-[10.5px] font-semibold uppercase tracking-[0.12em] text-ink-400">Golden tests</div>
                  {(product.golden_tests ?? []).map((g: any) => (
                    <div key={g.id} className="flex items-center gap-2 text-[12px]">
                      <span className={clsx('h-2 w-2 rounded-full', g.last_result === 'pass' ? 'bg-ok' : g.last_result === 'fail' ? 'bg-danger' : 'bg-ink-300')} />
                      <span className="truncate text-ink-600">{g.question}</span>
                    </div>
                  ))}
                </div>
                {product.versions?.length > 0 && (
                  <div className="text-[11px] text-ink-400">Latest: v{product.versions[0].version} · {product.versions[0].approved_by?.split('@')[0]}</div>
                )}
                <div className="flex gap-2 pt-1">
                  <PillButton icon={<FlaskConical size={13} />} onClick={runGolden} className={clsx(!canWrite && 'pointer-events-none opacity-40')}>
                    Run golden tests
                  </PillButton>
                  <PillButton icon={<Rocket size={13} />} onClick={publish} active className={clsx(!canPublish && 'pointer-events-none opacity-40')}>
                    Publish
                  </PillButton>
                </div>
                {!canPublish && <div className="text-[11px] text-ink-400">Publishing requires the Owner or Admin persona.</div>}

                {product.versions?.length > 0 && (
                  <div className="space-y-2 border-t border-ink-900/[0.06] pt-3">
                    <div className="flex items-center justify-between">
                      <div className="text-[10.5px] font-semibold uppercase tracking-[0.12em] text-ink-400">Versions &amp; portability</div>
                      <div className="flex gap-3">
                        <button onClick={() => window.open(`${API_BASE}/products/${product.id}/export`, '_blank')} className="inline-flex items-center gap-1 text-[11px] text-brand-600 hover:underline">
                          <Download size={12} /> Export OKF
                        </button>
                        {product.versions.length >= 2 && (
                          <button onClick={diff} className="inline-flex items-center gap-1 text-[11px] text-brand-600 hover:underline">
                            <GitCompare size={12} /> Diff last two
                          </button>
                        )}
                      </div>
                    </div>
                    {product.versions.map((v: any, i: number) => (
                      <div key={v.version} className="flex items-center gap-2 text-[12px]">
                        <span className="font-mono text-ink-700">v{v.version}</span>
                        <span className="truncate text-[10.5px] text-ink-400">{v.notes ?? v.status}</span>
                        {canPublish && i > 0 && (
                          <button onClick={() => rollback(v.version)} className="ml-auto text-[11px] text-brand-600 hover:underline">
                            rollback
                          </button>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}

          <div className="rounded-2xl border border-ink-900/[0.08] bg-white shadow-card-soft">
            <PanelHeader title="Concepts" icon={<ShieldCheck size={15} />} right={<span className="font-mono text-[11px] text-ink-400">{concepts.data?.length ?? 0}</span>} className="border-b border-ink-900/[0.06]" />
            <div className="max-h-[520px] space-y-4 overflow-y-auto p-4">
              {Object.entries(grouped).map(([type, items]) => (
                <div key={type} className="space-y-1.5">
                  <div className="flex items-center gap-1.5 text-[10.5px] font-semibold uppercase tracking-[0.12em] text-ink-400">
                    <span className="h-2 w-2 rounded-full" style={{ background: TYPE_COLOR[type] ?? '#697079' }} />
                    {type}
                  </div>
                  {items.map((c) => (
                    <button
                      key={c.id}
                      onClick={() => setSelectedId(c.id)}
                      className={clsx(
                        'flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-left text-[12.5px] transition-colors',
                        selectedId === c.id ? 'bg-brand-500/[0.08] text-brand-700' : 'text-ink-700 hover:bg-paper-50',
                      )}
                    >
                      <span className="truncate">{c.title}</span>
                      {c.verified && <BadgeCheck size={13} className="ml-auto shrink-0 text-ok" />}
                      <Badge tone={STATUS_TONE(c.status)} className={clsx(!c.verified && 'ml-auto')}>{c.status}</Badge>
                    </button>
                  ))}
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* right: editor */}
        <div className="rounded-2xl border border-ink-900/[0.08] bg-white shadow-card-soft">
          {selectedId == null ? (
            <Empty icon={<ShieldCheck size={28} />} text="Select a concept to view, edit, and verify it." />
          ) : (
            <ConceptEditor
              key={selectedId}
              conceptId={selectedId}
              canWrite={canWrite}
              canVerify={canVerify}
              onChanged={() => concepts.reload()}
            />
          )}
        </div>
      </div>
    </div>
  )
}

function ConceptEditor({ conceptId, canWrite, canVerify, onChanged }: { conceptId: number; canWrite: boolean; canVerify: boolean; onChanged: () => void }) {
  const persona = useSession((s) => s.persona)
  const c = useAsync<any>(() => apiGet(`/concepts/${conceptId}`), [conceptId, persona.email])
  const [draft, setDraft] = useState<any | null>(null)
  const [saving, setSaving] = useState(false)

  const data = draft ?? c.data
  if (c.loading || !data) return <Empty text="loading concept…" />

  const set = (k: string, v: any) => setDraft({ ...(draft ?? c.data), [k]: v })

  async function save() {
    setSaving(true)
    try {
      await apiPatch(`/concepts/${conceptId}`, {
        description: data.description,
        tags: typeof data.tags === 'string' ? data.tags.split(',').map((s: string) => s.trim()).filter(Boolean) : data.tags,
        body: data.body,
        sensitivity: data.sensitivity,
        status: data.status,
      })
      setDraft(null)
      c.reload()
      onChanged()
    } finally {
      setSaving(false)
    }
  }
  async function verify() {
    await apiPost(`/concepts/${conceptId}/verify`)
    setDraft(null)
    c.reload()
    onChanged()
  }

  return (
    <div>
      <PanelHeader
        title={data.title}
        icon={<span className="h-3 w-3 rounded-full" style={{ background: TYPE_COLOR[data.type] ?? '#697079' }} />}
        right={
          <div className="flex items-center gap-1.5">
            {data.verified ? <Badge tone="ok"><BadgeCheck size={12} />verified</Badge> : <Badge tone="warn">unverified</Badge>}
          </div>
        }
        className="border-b border-ink-900/[0.06]"
      />
      <div className="grid grid-cols-1 gap-4 p-5 lg:grid-cols-2">
        <Field label="Type"><input disabled value={data.type} className={clsx(FLD, 'text-ink-400')} /></Field>
        <Field label="Path"><input disabled value={data.path} className={clsx(FLD, 'font-mono text-[11px] text-ink-400')} /></Field>
        <Field label="Description">
          <textarea disabled={!canWrite} value={data.description ?? ''} onChange={(e) => set('description', e.target.value)} rows={2} className={FLD} />
        </Field>
        <Field label="Tags (comma-separated)">
          <input disabled={!canWrite} value={Array.isArray(data.tags) ? data.tags.join(', ') : data.tags ?? ''} onChange={(e) => set('tags', e.target.value)} className={FLD} />
        </Field>
        <Field label="Sensitivity">
          <select disabled={!canWrite} value={data.sensitivity ?? 'internal'} onChange={(e) => set('sensitivity', e.target.value)} className={FLD}>
            {['public', 'internal', 'confidential', 'pii'].map((s) => <option key={s}>{s}</option>)}
          </select>
        </Field>
        <Field label="Status">
          <select disabled={!canWrite} value={data.status ?? 'draft'} onChange={(e) => set('status', e.target.value)} className={FLD}>
            {['draft', 'in_review', 'approved', 'published', 'deprecated'].map((s) => <option key={s}>{s}</option>)}
          </select>
        </Field>
        <div className="lg:col-span-2">
          <Field label="Body (markdown)">
            <textarea disabled={!canWrite} value={data.body ?? ''} onChange={(e) => set('body', e.target.value)} rows={12} className={clsx(FLD, 'font-mono text-[11.5px] leading-relaxed')} />
          </Field>
        </div>
      </div>

      {data.links && (
        <div className="flex flex-wrap gap-4 border-t border-ink-900/[0.06] px-5 py-3 text-[11.5px] text-ink-500">
          <span>→ links out: <b className="text-ink-700">{data.links.outbound?.length ?? 0}</b></span>
          <span>← linked from: <b className="text-ink-700">{data.links.inbound?.length ?? 0}</b></span>
        </div>
      )}

      <div className="flex items-center gap-2 border-t border-ink-900/[0.06] px-5 py-3.5">
        <PillButton icon={<Save size={13} />} onClick={save} active className={clsx((!canWrite || !draft || saving) && 'pointer-events-none opacity-40')}>
          {saving ? 'Saving…' : 'Save changes'}
        </PillButton>
        <PillButton icon={<BadgeCheck size={13} />} onClick={verify} className={clsx(!canVerify && 'pointer-events-none opacity-40')}>
          Verify (approve)
        </PillButton>
        {!canWrite && <span className="text-[11px] text-ink-400">Editing requires the Creator or Admin persona.</span>}
      </div>
    </div>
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

function groupByType(items: any[]): Record<string, any[]> {
  const out: Record<string, any[]> = {}
  for (const c of items) (out[c.type] ??= []).push(c)
  return out
}
