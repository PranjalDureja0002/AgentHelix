import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { AnimatePresence, motion } from 'framer-motion'
import {
  ArrowUpRight,
  BadgeCheck,
  CheckCircle2,
  Code2,
  FilePlus2,
  FileUp,
  Layers,
  Loader2,
  Map,
  Mic,
  MicOff,
  Network,
  Pencil,
  Plus,
  Save,
  Search,
  Sparkles,
  Trash2,
  Upload,
  X,
} from 'lucide-react'
import { Badge, Empty, TabHeader } from '../../components/ui'
import { apiDelete, apiGet, apiPatch, apiPost, apiText, apiUpload } from '../../lib/api'
import { clsx } from '../../lib/format'
import { useSession } from '../../lib/session'
import { useAsync } from '../../lib/useAsync'

const TYPE_COLOR: Record<string, string> = {
  'Source Table': '#3ba7f0', 'Source View': '#3ba7f0', Entity: '#1aa251', Metric: '#7c5cdb',
  'Glossary Term': '#a78bfa', 'Business Rule': '#e6a53a', 'Anti-Pattern': '#ff6b6b',
  Reference: '#6366f1', Document: '#0d9488', Playbook: '#c77b08', 'Few-Shot Example': '#0ea5e9',
}
const color = (t: string) => TYPE_COLOR[t] || '#697079'
const NEW_TYPES = ['Reference', 'Glossary Term', 'Metric', 'Business Rule', 'Entity', 'Anti-Pattern', 'Playbook', 'Few-Shot Example']
const FLD = 'w-full rounded-lg border border-ink-900/[0.1] bg-paper-50 px-3 py-2 text-[13px] text-ink-800 focus:border-brand-500/50 focus:bg-white focus:outline-none disabled:cursor-not-allowed disabled:bg-paper-100'

// browser-native speech-to-text (no dependency)
function useSpeech(onText: (t: string) => void) {
  const [listening, setListening] = useState(false)
  const recRef = useRef<any>(null)
  const SR = typeof window !== 'undefined' ? (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition : null
  function toggle() {
    if (!SR) return
    if (listening) { recRef.current?.stop(); return }
    const rec = new SR(); rec.lang = 'en-US'; rec.interimResults = true; rec.continuous = false
    let finalText = ''
    rec.onresult = (e: any) => {
      let interim = ''
      for (let i = e.resultIndex; i < e.results.length; i++) { const t = e.results[i][0].transcript; if (e.results[i].isFinal) finalText += t; else interim += t }
      onText(finalText || interim)
    }
    rec.onend = () => { setListening(false); if (finalText) onText(finalText) }
    rec.onerror = () => setListening(false)
    recRef.current = rec; rec.start(); setListening(true)
  }
  return { listening, toggle, supported: !!SR }
}

export function AtlasTab() {
  const persona = useSession((s) => s.persona)
  const canWrite = ['admin', 'creator'].includes(persona.role)
  const bundles = useAsync<any[]>(() => apiGet('/bundles'), [persona.email])
  const [bundleId, setBundleId] = useState<number | ''>('')
  const [q, setQ] = useState('')
  const [type, setType] = useState<string | null>(null)
  const [openId, setOpenId] = useState<number | null>(null)
  const [adding, setAdding] = useState(false)

  useEffect(() => {
    if (bundleId === '' && bundles.data?.length) {
      const best = [...bundles.data].sort((a, b) => (b.concepts || 0) - (a.concepts || 0))[0]
      setBundleId(best.id)
    }
  }, [bundles.data, bundleId])

  const concepts = useAsync<any[]>(() => (bundleId ? apiGet(`/bundles/${bundleId}/concepts`) : Promise.resolve([])), [bundleId, persona.email])

  const types = useMemo(() => {
    const m: Record<string, number> = {}
    for (const c of concepts.data ?? []) m[c.type] = (m[c.type] || 0) + 1
    return Object.entries(m).sort((a, b) => b[1] - a[1])
  }, [concepts.data])

  const filtered = useMemo(() => {
    const needle = q.trim().toLowerCase()
    return (concepts.data ?? []).filter((c) => {
      if (type && c.type !== type) return false
      if (!needle) return true
      return `${c.title} ${c.description} ${c.path} ${(c.tags ?? []).join(' ')}`.toLowerCase().includes(needle)
    })
  }, [concepts.data, q, type])

  return (
    <div className="space-y-7">
      <TabHeader
        eyebrow="Context Atlas"
        title={<>The <span className="text-sheen">workbench</span> for your context</>}
        sub="The context repository for a lake — open any concept to read its frontmatter and body, edit or verify it, or drop a raw file (few-shot examples, a KPI sheet) and let the platform author governed context and re-sync the lake."
        right={
          <select value={bundleId} onChange={(e) => setBundleId(Number(e.target.value))}
            className="rounded-lg border border-ink-900/[0.12] bg-paper-50 px-3 py-2 text-[13px] focus:outline-none">
            {(bundles.data ?? []).map((b) => <option key={b.id} value={b.id}>{b.name} · {b.concepts} concepts</option>)}
          </select>
        }
      />

      <div className="flex flex-wrap items-center gap-2.5">
        <div className="relative min-w-[240px] flex-1">
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-ink-400" />
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search concepts, tags, paths…"
            className="w-full rounded-xl border border-ink-900/[0.12] bg-white py-2.5 pl-9 pr-3 text-[13.5px] focus:border-brand-500/50 focus:outline-none" />
        </div>
        <Link to="/app/graph" className="inline-flex items-center gap-1.5 rounded-xl border border-ink-900/[0.12] bg-white px-3.5 py-2.5 text-[12.5px] font-semibold text-ink-700 hover:border-brand-500/40">
          <Network size={14} /> Open graph
        </Link>
        <button onClick={() => setAdding(true)} disabled={!canWrite || !bundleId}
          className="inline-flex items-center gap-1.5 rounded-xl bg-brand-500 px-3.5 py-2.5 text-[12.5px] font-semibold text-white hover:bg-brand-600 disabled:opacity-40">
          <Plus size={15} /> Add to lake
        </button>
      </div>

      <div className="flex flex-wrap gap-1.5">
        <TypePill label="All" count={(concepts.data ?? []).length} active={type === null} onClick={() => setType(null)} dot="#697079" />
        {types.map(([t, n]) => <TypePill key={t} label={t} count={n} active={type === t} onClick={() => setType(t)} dot={color(t)} />)}
      </div>

      {concepts.loading ? (
        <div className="text-[13px] text-ink-400">Loading concepts…</div>
      ) : filtered.length === 0 ? (
        <Empty icon={<Map size={26} />} text="No concepts match your search." />
      ) : (
        <div className="grid grid-cols-1 gap-3.5 md:grid-cols-2 xl:grid-cols-3">
          {filtered.map((c) => <ConceptCard key={c.id} c={c} onOpen={() => setOpenId(c.id)} />)}
        </div>
      )}

      <AnimatePresence>
        {openId != null && (
          <ConceptDrawer key={openId} conceptId={openId} canWrite={canWrite}
            onClose={() => setOpenId(null)} onChanged={() => concepts.reload()} onDeleted={() => { setOpenId(null); concepts.reload() }} />
        )}
        {adding && bundleId !== '' && (
          <AddDrawer bundleId={bundleId} onClose={() => setAdding(false)} onDone={() => concepts.reload()} />
        )}
      </AnimatePresence>
    </div>
  )
}

function TypePill({ label, count, active, onClick, dot }: { label: string; count: number; active: boolean; onClick: () => void; dot: string }) {
  return (
    <button onClick={onClick}
      className={clsx('inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-[12px] font-semibold transition-all',
        active ? 'border-transparent bg-ink-900 text-white' : 'border-ink-900/[0.12] bg-white text-ink-600 hover:border-ink-900/25')}>
      <span className="h-2 w-2 rounded-full" style={{ background: dot }} />
      {label}
      <span className={clsx('tabular-nums', active ? 'text-white/70' : 'text-ink-400')}>{count}</span>
    </button>
  )
}

function ConceptCard({ c, onOpen }: { c: any; onOpen: () => void }) {
  const tone = color(c.type)
  return (
    <button onClick={onOpen}
      className="group flex flex-col rounded-2xl border border-ink-900/[0.08] bg-white p-4 text-left shadow-card-soft transition-all duration-200 hover:-translate-y-0.5 hover:border-brand-500/30 hover:shadow-card-hover">
      <div className="flex items-center gap-2">
        <span className="text-[10.5px] font-bold uppercase tracking-[0.13em]" style={{ color: tone }}>{c.type}</span>
        {c.verified && <BadgeCheck size={13} className="text-ok" />}
        <span className="ml-auto text-[9.5px] font-semibold uppercase tracking-[0.12em] text-ink-300">{c.status}</span>
      </div>
      <div className="mt-2.5 line-clamp-1 text-[14px] font-semibold leading-snug text-ink-900">{c.title || c.path}</div>
      <div className="mt-1 line-clamp-2 min-h-[34px] text-[12px] leading-relaxed text-ink-500">{c.description || 'No description yet.'}</div>
      <div className="mt-3 flex items-center gap-1.5 border-t border-ink-900/[0.05] pt-2.5">
        <Layers size={11} className="shrink-0 text-ink-300" />
        <span className="truncate font-mono text-[10px] text-ink-400">{c.path}</span>
        <ArrowUpRight size={13} className="ml-auto shrink-0 translate-x-1 text-brand-500 opacity-0 transition-all duration-200 group-hover:translate-x-0 group-hover:opacity-100" />
      </div>
    </button>
  )
}

// ── right-side drawer shell ──────────────────────────────────────────────────
function Drawer({ onClose, children }: { onClose: () => void; children: ReactNode }) {
  return (
    <>
      <motion.div className="fixed inset-0 z-40 bg-carbon-950/40 backdrop-blur-sm" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose} />
      <motion.aside className="fixed inset-y-0 right-0 z-50 flex w-full max-w-xl flex-col border-l border-ink-900/[0.08] bg-white shadow-2xl"
        initial={{ x: '100%' }} animate={{ x: 0 }} exit={{ x: '100%' }} transition={{ type: 'spring', damping: 30, stiffness: 300 }}>
        {children}
      </motion.aside>
    </>
  )
}

function ConceptDrawer({ conceptId, canWrite, onClose, onChanged, onDeleted }: { conceptId: number; canWrite: boolean; onClose: () => void; onChanged: () => void; onDeleted: () => void }) {
  const persona = useSession((s) => s.persona)
  const canVerify = ['admin', 'creator', 'owner', 'steward'].includes(persona.role)
  const c = useAsync<any>(() => apiGet(`/concepts/${conceptId}`), [conceptId, persona.email])
  const [draft, setDraft] = useState<any | null>(null)
  const [editing, setEditing] = useState(false)
  const [raw, setRaw] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const data = draft ?? c.data
  const set = (k: string, v: any) => setDraft({ ...(draft ?? c.data), [k]: v })

  async function save() {
    setSaving(true)
    try {
      await apiPatch(`/concepts/${conceptId}`, {
        description: data.description,
        tags: typeof data.tags === 'string' ? data.tags.split(',').map((s: string) => s.trim()).filter(Boolean) : data.tags,
        body: data.body, sensitivity: data.sensitivity, status: data.status,
      })
      setDraft(null); setEditing(false); setRaw(null); c.reload(); onChanged()
    } finally { setSaving(false) }
  }
  async function verify() { await apiPost(`/concepts/${conceptId}/verify`); setDraft(null); c.reload(); onChanged() }
  async function del() {
    if (!window.confirm('Delete this concept? Inbound links become dangling references.')) return
    await apiDelete(`/concepts/${conceptId}`); onDeleted()
  }
  async function showRaw() { if (raw == null) setRaw(await apiText(`/concepts/${conceptId}/raw`)) ; else setRaw(null) }

  const tone = data ? color(data.type) : '#697079'
  const fm: Record<string, any> = (data?.frontmatter ?? {})

  return (
    <Drawer onClose={onClose}>
      <div className="flex items-center justify-between gap-3 border-b border-ink-900/[0.07] px-5 py-4">
        <div className="flex min-w-0 items-center gap-2.5">
          <span className="h-3 w-3 shrink-0 rounded-full" style={{ background: tone }} />
          <div className="min-w-0">
            <div className="truncate text-[15px] font-semibold text-ink-900">{data?.title ?? 'loading…'}</div>
            <div className="truncate font-mono text-[10.5px] text-ink-400">{data?.path}</div>
          </div>
        </div>
        <button onClick={onClose} className="rounded-lg p-1.5 text-ink-400 hover:bg-paper-100"><X size={18} /></button>
      </div>

      {!data ? <Empty text="loading concept…" /> : (
        <div className="min-h-0 flex-1 space-y-5 overflow-y-auto p-5">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="rounded-md px-2 py-0.5 text-[10.5px] font-bold" style={{ background: `${tone}18`, color: tone }}>{data.type}</span>
            {data.verified ? <Badge tone="ok"><BadgeCheck size={12} /> verified</Badge> : <Badge tone="warn">unverified</Badge>}
            <Badge tone="muted">{data.status}</Badge>
            <button onClick={showRaw} className="ml-auto inline-flex items-center gap-1 text-[11.5px] font-semibold text-brand-600 hover:underline"><Code2 size={13} /> {raw == null ? 'View source' : 'Hide raw'}</button>
          </div>

          {raw != null && (
            <pre className="max-h-72 overflow-auto rounded-xl border border-ink-900/[0.08] bg-ink-900 p-3.5 font-mono text-[11px] leading-relaxed text-paper-100">{raw}</pre>
          )}

          {/* frontmatter */}
          <div>
            <div className="mb-2 text-[10.5px] font-semibold uppercase tracking-[0.12em] text-ink-400">Frontmatter</div>
            <div className="overflow-hidden rounded-xl border border-ink-900/[0.08]">
              {Object.entries(fm).filter(([k]) => !['body'].includes(k)).map(([k, v], i) => (
                <div key={k} className={clsx('flex gap-3 px-3 py-1.5 text-[12px]', i % 2 === 1 && 'bg-paper-50')}>
                  <span className="w-32 shrink-0 font-mono text-ink-500">{k}</span>
                  <span className="min-w-0 flex-1 break-words text-ink-800">{Array.isArray(v) ? v.join(', ') : String(v)}</span>
                </div>
              ))}
              {Object.keys(fm).length === 0 && <div className="px-3 py-2 text-[12px] text-ink-400">—</div>}
            </div>
          </div>

          {/* body / editor */}
          {!editing ? (
            <div>
              <div className="mb-2 text-[10.5px] font-semibold uppercase tracking-[0.12em] text-ink-400">Body</div>
              <pre className="whitespace-pre-wrap rounded-xl border border-ink-900/[0.08] bg-paper-50 p-4 font-mono text-[11.5px] leading-relaxed text-ink-700">{data.body || '—'}</pre>
            </div>
          ) : (
            <div className="space-y-4">
              <EditField label="Description"><textarea disabled={!canWrite} value={data.description ?? ''} onChange={(e) => set('description', e.target.value)} rows={2} className={FLD} /></EditField>
              <EditField label="Tags (comma-separated)"><input disabled={!canWrite} value={Array.isArray(data.tags) ? data.tags.join(', ') : data.tags ?? ''} onChange={(e) => set('tags', e.target.value)} className={FLD} /></EditField>
              <div className="grid grid-cols-2 gap-3">
                <EditField label="Sensitivity"><select disabled={!canWrite} value={data.sensitivity ?? 'internal'} onChange={(e) => set('sensitivity', e.target.value)} className={FLD}>{['public', 'internal', 'confidential', 'pii'].map((s) => <option key={s}>{s}</option>)}</select></EditField>
                <EditField label="Status"><select disabled={!canWrite} value={data.status ?? 'draft'} onChange={(e) => set('status', e.target.value)} className={FLD}>{['draft', 'in_review', 'approved', 'published', 'deprecated'].map((s) => <option key={s}>{s}</option>)}</select></EditField>
              </div>
              <EditField label="Body (markdown)"><textarea disabled={!canWrite} value={data.body ?? ''} onChange={(e) => set('body', e.target.value)} rows={14} className={clsx(FLD, 'font-mono text-[11.5px] leading-relaxed')} /></EditField>
            </div>
          )}

          {data.links && (
            <div className="flex flex-wrap gap-4 text-[11.5px] text-ink-500">
              <span>→ links out: <b className="text-ink-700">{data.links.outbound?.length ?? 0}</b></span>
              <span>← linked from: <b className="text-ink-700">{data.links.inbound?.length ?? 0}</b></span>
            </div>
          )}
        </div>
      )}

      {/* actions */}
      <div className="flex items-center gap-2 border-t border-ink-900/[0.07] bg-white px-5 py-4 shadow-[0_-10px_28px_-16px_rgba(20,23,28,0.28)]">
        {!editing ? (
          <button onClick={() => setEditing(true)} disabled={!canWrite} className="inline-flex items-center gap-1.5 rounded-lg bg-ink-900 px-3.5 py-2 text-[12.5px] font-semibold text-white hover:bg-ink-800 disabled:opacity-40"><Pencil size={13} /> Edit</button>
        ) : (
          <>
            <button onClick={save} disabled={!canWrite || saving} className="inline-flex items-center gap-1.5 rounded-lg bg-brand-500 px-3.5 py-2 text-[12.5px] font-semibold text-white hover:bg-brand-600 disabled:opacity-40">{saving ? <Loader2 size={13} className="animate-spin" /> : <Save size={13} />} Save</button>
            <button onClick={() => { setDraft(null); setEditing(false) }} className="rounded-lg border border-ink-900/[0.12] px-3.5 py-2 text-[12.5px] font-semibold text-ink-600 hover:border-ink-900/25">Cancel</button>
          </>
        )}
        <button onClick={verify} disabled={!canVerify} className="inline-flex items-center gap-1.5 rounded-lg border border-ink-900/[0.12] px-3.5 py-2 text-[12.5px] font-semibold text-ink-700 hover:border-ok/40 hover:text-ok disabled:opacity-40"><BadgeCheck size={13} /> Verify</button>
        <button onClick={del} disabled={!canWrite} className="ml-auto inline-flex items-center gap-1.5 rounded-lg border border-ink-900/[0.12] px-3 py-2 text-[12.5px] font-semibold text-ink-500 hover:border-danger/40 hover:text-danger disabled:opacity-40"><Trash2 size={13} /> Delete</button>
      </div>
    </Drawer>
  )
}

function EditField({ label, children }: { label: string; children: ReactNode }) {
  return <label className="flex flex-col gap-1.5"><span className="text-[10.5px] font-semibold uppercase tracking-[0.12em] text-ink-400">{label}</span>{children}</label>
}

// ── Add drawer: raw-file HITL ingest + manual new concept ────────────────────
function AddDrawer({ bundleId, onClose, onDone }: { bundleId: number; onClose: () => void; onDone: () => void }) {
  const [tab, setTab] = useState<'raw' | 'manual'>('raw')
  return (
    <Drawer onClose={onClose}>
      <div className="flex items-center justify-between gap-3 border-b border-ink-900/[0.07] px-5 py-4">
        <div className="flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-500/10 text-brand-600"><Plus size={18} /></span>
          <div className="text-[15px] font-semibold text-ink-900">Add to the lake</div>
        </div>
        <button onClick={onClose} className="rounded-lg p-1.5 text-ink-400 hover:bg-paper-100"><X size={18} /></button>
      </div>
      <div className="border-b border-ink-900/[0.06] px-5 pt-3">
        <div className="inline-flex items-center gap-0.5 rounded-lg border border-ink-900/[0.08] bg-paper-100/80 p-0.5">
          <TabBtn active={tab === 'raw'} onClick={() => setTab('raw')} icon={<FileUp size={13} />}>Raw file (assisted)</TabBtn>
          <TabBtn active={tab === 'manual'} onClick={() => setTab('manual')} icon={<FilePlus2 size={13} />}>New concept</TabBtn>
        </div>
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto p-5">
        {tab === 'raw' ? <RawIngest bundleId={bundleId} onDone={onDone} onClose={onClose} /> : <ManualNew bundleId={bundleId} onDone={onDone} onClose={onClose} />}
      </div>
    </Drawer>
  )
}

function TabBtn({ active, onClick, icon, children }: { active: boolean; onClick: () => void; icon: ReactNode; children: ReactNode }) {
  return <button onClick={onClick} className={clsx('inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-[12px] font-semibold', active ? 'bg-ink-900 text-white' : 'text-ink-500 hover:text-ink-900')}>{icon}{children}</button>
}

function RawIngest({ bundleId, onDone, onClose }: { bundleId: number; onDone: () => void; onClose: () => void }) {
  const [files, setFiles] = useState<File[]>([])
  const [instruction, setInstruction] = useState('')
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState<any | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const speech = useSpeech((t) => setInstruction(t))

  async function ingest() {
    if (!files.length) { setErr('Choose one or more raw files to ingest.'); return }
    setBusy(true); setErr(null)
    try {
      const form = new FormData()
      form.append('instruction', instruction)
      files.forEach((f) => form.append('files', f))
      const r: any = await apiUpload(`/bundles/${bundleId}/ingest-raw`, form)
      setResult(r); onDone()
    } catch (e: any) { setErr(String(e?.message ?? e)) } finally { setBusy(false) }
  }

  if (result) {
    return (
      <div className="space-y-4">
        <div className="flex items-center gap-2 text-[14px] font-semibold text-ok"><CheckCircle2 size={18} /> Authored {result.count} governed concept{result.count === 1 ? '' : 's'} — lake re-synced</div>
        <div className="space-y-1.5">
          {(result.created ?? []).map((c: any) => (
            <div key={c.path} className="flex items-center gap-2 rounded-lg border border-ink-900/[0.07] bg-paper-50 px-3 py-2 text-[12.5px]">
              <span className="rounded px-1.5 py-0.5 text-[10px] font-bold" style={{ background: `${color(c.type)}18`, color: color(c.type) }}>{c.type}</span>
              <span className="font-medium text-ink-800">{c.title}</span>
              <span className="ml-auto truncate font-mono text-[10.5px] text-ink-400">{c.path}</span>
            </div>
          ))}
        </div>
        <div className="flex gap-2">
          <button onClick={() => { setResult(null); setFiles([]); setInstruction('') }} className="rounded-lg border border-ink-900/[0.12] px-3.5 py-2 text-[12.5px] font-semibold text-ink-700 hover:border-ink-900/25">Ingest more</button>
          <button onClick={onClose} className="rounded-lg bg-brand-500 px-3.5 py-2 text-[12.5px] font-semibold text-white hover:bg-brand-600">Done</button>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <p className="text-[12.5px] leading-relaxed text-ink-500">Drop a raw file that isn't structured yet — a <code className="font-mono text-[11px]">few_shot.txt</code>, a <code className="font-mono text-[11px]">KPI_formulas.xlsx</code>, a policy note — then say or type what you want. The platform authors governed context concept(s) and re-syncs the lake.</p>

      <div className="flex flex-wrap items-center gap-2">
        <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-ink-900 px-3.5 py-2 text-[12.5px] font-semibold text-white hover:bg-ink-800">
          <Upload size={14} /> Choose files
          <input type="file" multiple accept=".txt,.md,.csv,.xlsx,.pdf,.json" className="hidden" onChange={(e) => setFiles(Array.from(e.target.files || []))} />
        </label>
        {files.length > 0 && <span className="text-[12px] text-ink-500"><b className="text-ink-800">{files.length}</b> file{files.length === 1 ? '' : 's'}: {files.map((f) => f.name).join(', ')}</span>}
      </div>

      <div className="rounded-xl border border-ink-900/[0.08] bg-white p-4">
        <div className="mb-2 text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-400">Tell the platform what you want</div>
        <div className="flex items-start gap-2">
          <button onClick={speech.toggle} disabled={!speech.supported} title={speech.supported ? 'Speak' : 'Speech not supported'}
            className={clsx('flex h-11 w-11 shrink-0 items-center justify-center rounded-xl transition-all', speech.listening ? 'bg-danger text-white' : 'bg-ink-900 text-white hover:bg-ink-800 disabled:opacity-30')}>
            {speech.listening ? <span className="relative flex h-5 w-5 items-center justify-center"><span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-white/60" /><Mic size={17} /></span> : speech.supported ? <Mic size={17} /> : <MicOff size={17} />}
          </button>
          <textarea value={instruction} onChange={(e) => setInstruction(e.target.value)} rows={3}
            placeholder={speech.listening ? 'Listening…' : 'e.g. "Turn these into few-shot examples for the attrition metric" or "Add each KPI formula as a governed Metric."'}
            className="min-h-[64px] flex-1 resize-none rounded-lg border border-ink-900/[0.12] bg-white px-3 py-2 text-[13px] focus:border-brand-500/50 focus:outline-none" />
        </div>
      </div>

      {err && <div className="rounded-lg border border-danger/30 bg-danger/[0.06] p-3 text-[12.5px] text-danger">{err}</div>}

      <button onClick={ingest} disabled={busy || !files.length} className="inline-flex items-center gap-2 rounded-xl bg-brand-500 px-5 py-2.5 text-[13.5px] font-semibold text-white hover:bg-brand-600 disabled:opacity-40">
        {busy ? <Loader2 size={16} className="animate-spin" /> : <Sparkles size={16} />} Ingest &amp; re-sync
      </button>
    </div>
  )
}

function ManualNew({ bundleId, onDone, onClose }: { bundleId: number; onDone: () => void; onClose: () => void }) {
  const [type, setType] = useState('Reference')
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [body, setBody] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)

  const folder: Record<string, string> = { Metric: 'metrics', 'Glossary Term': 'glossary', 'Business Rule': 'rules', Entity: 'entities', 'Anti-Pattern': 'anti-patterns', Reference: 'references', Playbook: 'playbooks', 'Few-Shot Example': 'examples' }
  const slug = (title || 'concept').toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '')
  const path = `${folder[type] || 'references'}/${slug || 'concept'}.md`

  async function create() {
    if (!title.trim()) { setErr('Give it a title.'); return }
    setBusy(true); setErr(null)
    try {
      await apiPost(`/bundles/${bundleId}/concepts`, { path, type, title, description, body, sensitivity: 'internal' })
      onDone(); onClose()
    } catch (e: any) { setErr(String(e?.message ?? e)) } finally { setBusy(false) }
  }

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3">
        <EditField label="Type"><select value={type} onChange={(e) => setType(e.target.value)} className={FLD}>{NEW_TYPES.map((t) => <option key={t}>{t}</option>)}</select></EditField>
        <EditField label="Path (auto)"><input disabled value={path} className={clsx(FLD, 'font-mono text-[11px] text-ink-400')} /></EditField>
      </div>
      <EditField label="Title"><input value={title} onChange={(e) => setTitle(e.target.value)} className={FLD} placeholder="e.g. Regretted Attrition — few-shot examples" /></EditField>
      <EditField label="Description"><textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={2} className={FLD} /></EditField>
      <EditField label="Body (markdown)"><textarea value={body} onChange={(e) => setBody(e.target.value)} rows={12} className={clsx(FLD, 'font-mono text-[11.5px] leading-relaxed')} placeholder="# Definition&#10;…" /></EditField>
      {err && <div className="rounded-lg border border-danger/30 bg-danger/[0.06] p-3 text-[12.5px] text-danger">{err}</div>}
      <button onClick={create} disabled={busy || !title.trim()} className="inline-flex items-center gap-2 rounded-xl bg-brand-500 px-5 py-2.5 text-[13.5px] font-semibold text-white hover:bg-brand-600 disabled:opacity-40">
        {busy ? <Loader2 size={16} className="animate-spin" /> : <Save size={16} />} Create &amp; index
      </button>
    </div>
  )
}
