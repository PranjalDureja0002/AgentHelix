import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  ArrowRight,
  BellRing,
  CheckCircle2,
  Database,
  FilePen,
  FilePlus2,
  FileText,
  FolderOpen,
  GitCompare,
  Layers,
  Loader2,
  Mic,
  MicOff,
  Network,
  Radar,
  RadioTower,
  Replace,
  Scissors,
  Sparkles,
  Square,
  Upload,
  Waypoints,
} from 'lucide-react'
import { Badge, Empty, TabHeader } from '../../components/ui'
import { CdcPanel } from '../../components/CdcPanel'
import { apiDelete, apiGet, apiPost, apiUpload } from '../../lib/api'
import { clsx } from '../../lib/format'
import { useSession } from '../../lib/session'
import { useAsync } from '../../lib/useAsync'

const STRATEGY_META: Record<string, { label: string; icon: any; tone: string; blurb: string }> = {
  version_link: { label: 'Version & link', icon: Layers, tone: '#2f6dff', blurb: 'Keep both; new is current, old retained & cross-linked (time-travel).' },
  supersede: { label: 'Supersede', icon: Replace, tone: '#c77b08', blurb: 'Retire the old version; the new document becomes the single source of truth.' },
  amend: { label: 'Amend', icon: FilePen, tone: '#7c5cdb', blurb: 'Splice the changed clauses into the existing concept; one living document.' },
  partial: { label: 'Partial', icon: Scissors, tone: '#0d9488', blurb: 'Incorporate only the specifically changed clauses.' },
  add_new: { label: 'Add as new', icon: FilePlus2, tone: '#1aa251', blurb: 'No existing match — onboard as a fresh governed concept.' },
}

// ── Web Speech API hook (browser-native STT, no dependency) ──────────────────
function useSpeech(onFinal: (t: string) => void) {
  const [listening, setListening] = useState(false)
  const recRef = useRef<any>(null)
  const SR = typeof window !== 'undefined' ? (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition : null
  const supported = !!SR

  function toggle() {
    if (!SR) return
    if (listening) { recRef.current?.stop(); return }
    const rec = new SR()
    rec.lang = 'en-US'
    rec.interimResults = true
    rec.continuous = false
    let finalText = ''
    rec.onresult = (e: any) => {
      let interim = ''
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const t = e.results[i][0].transcript
        if (e.results[i].isFinal) finalText += t
        else interim += t
      }
      onFinal(finalText || interim)
    }
    rec.onend = () => { setListening(false); if (finalText) onFinal(finalText) }
    rec.onerror = () => setListening(false)
    recRef.current = rec
    rec.start()
    setListening(true)
  }
  return { listening, toggle, supported }
}

export function ContextOpsTab() {
  const persona = useSession((s) => s.persona)
  const canRun = ['admin', 'creator'].includes(persona.role)
  const bundles = useAsync<any[]>(() => apiGet('/contextops/bundles'), [persona.email])
  const sources = useAsync<any[]>(() => apiGet('/datasources'), [persona.email])
  const dbSources = (sources.data ?? []).filter((s) => s.kind === 'postgres' || s.kind === 'sqlite')
  const [cdcFor, setCdcFor] = useState<any | null>(null)
  const [bundleId, setBundleId] = useState<number | ''>('')
  const [mode, setMode] = useState<'directory' | 'upload'>('upload')
  const [directory, setDirectory] = useState('')
  const [files, setFiles] = useState<File[]>([])
  const [analyzing, setAnalyzing] = useState(false)
  const [plans, setPlans] = useState<any[] | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [watch, setWatch] = useState<any>(null)
  const [watchDir, setWatchDir] = useState('')
  // one merge decision applied across ALL analyzed files
  const [batchStrategy, setBatchStrategy] = useState<string>('recommended')
  const [batchTranscript, setBatchTranscript] = useState('')
  const [batchEffective, setBatchEffective] = useState('')
  const [batchDecision, setBatchDecision] = useState<any | null>(null)
  const [interpreting, setInterpreting] = useState(false)
  const [applyingAll, setApplyingAll] = useState(false)
  const [results, setResults] = useState<any[] | null>(null)
  const batchSpeech = useSpeech((t) => setBatchTranscript(t))

  useEffect(() => {
    if (bundleId === '' && bundles.data && bundles.data.length) setBundleId(bundles.data[0].id)
  }, [bundles.data, bundleId])

  // poll the watched drop-folder for new / updated documents
  useEffect(() => {
    if (!bundleId) return
    let alive = true
    async function poll() {
      try { const w: any = await apiGet(`/contextops/watch?bundle_id=${bundleId}`); if (alive) setWatch(w) } catch { /* ignore */ }
    }
    poll()
    const t = setInterval(poll, 5000)
    return () => { alive = false; clearInterval(t) }
  }, [bundleId, persona.email])

  async function startWatch() {
    setErr(null)
    try { const w: any = await apiPost('/contextops/watch', { bundle_id: bundleId || undefined, directory: watchDir }); setWatch(w) }
    catch (e: any) { setErr(String(e?.message ?? e)) }
  }
  async function stopWatch() {
    try { await apiDelete(`/contextops/watch?bundle_id=${bundleId}`) } catch { /* ignore */ }
    setWatch({ watching: false })
  }
  async function reviewPending() {
    setMode('directory'); setDirectory(watch.directory)
    await analyze(watch.directory)
  }

  async function analyze(overrideDir?: string) {
    setAnalyzing(true); setErr(null); setPlans(null)
    setResults(null); setBatchDecision(null); setBatchStrategy('recommended'); setBatchTranscript('')
    try {
      let dir = overrideDir ?? directory
      if (!overrideDir && mode === 'upload') {
        if (!files.length) { setErr('Choose one or more files (or a folder) to upload.'); setAnalyzing(false); return }
        const form = new FormData()
        files.forEach((f) => form.append('files', f))
        const up: any = await apiUpload('/contextops/upload', form)
        dir = up.directory
      }
      const res: any = await apiPost('/contextops/analyze', { bundle_id: bundleId || undefined, directory: dir })
      setPlans(res.plans || [])
      setBatchEffective(res.plans?.[0]?.incoming?.effective || '')
      if (!res.plans?.length) setErr('No ingestable documents found at that location.')
    } catch (e: any) {
      setErr(String(e?.message ?? e))
    } finally {
      setAnalyzing(false)
    }
  }

  const resolvedStrategy = (plan: any) =>
    plan.match ? (batchStrategy === 'recommended' ? plan.recommended : batchStrategy) : 'add_new'

  async function interpretBatch() {
    if (!batchTranscript.trim() || !plans?.length) return
    setInterpreting(true)
    try {
      const first = plans[0]
      const d: any = await apiPost('/contextops/interpret', {
        transcript: batchTranscript, recommended: first.recommended, incoming: first.incoming, match: first.match,
      })
      setBatchDecision(d)
      if (d.strategy) setBatchStrategy(d.strategy)
      if (d.effective_date) setBatchEffective(d.effective_date)
    } catch { /* ignore */ } finally { setInterpreting(false) }
  }

  async function applyAll() {
    if (!plans?.length) return
    setApplyingAll(true)
    const out: any[] = []
    for (const plan of plans) {
      const strat = resolvedStrategy(plan)
      try {
        const res: any = await apiPost('/contextops/apply', {
          bundle_id: bundleId || undefined, file_path: plan.file_path, match_path: plan.match?.path || null,
          strategy: strat, effective_date: batchEffective || plan.incoming?.effective || null,
          notes: batchDecision?.notes || batchTranscript || '',
        })
        out.push({ file: plan.file, strategy: strat, ...res })
      } catch (e: any) {
        out.push({ file: plan.file, ok: false, message: String(e?.message ?? e) })
      }
    }
    setResults(out)
    setApplyingAll(false)
    bundles.reload()
  }

  return (
    <div className="space-y-8">
      <div className="relative overflow-hidden rounded-3xl border border-ink-900/[0.08] bg-white p-6 shadow-card-soft sm:p-8">
        <div className="pointer-events-none absolute -right-10 -top-20 h-72 w-72 rounded-full opacity-60 blur-3xl" style={{ background: 'radial-gradient(circle,#c9b6f2,transparent 70%)' }} />
        <div className="pointer-events-none absolute -bottom-24 right-52 h-64 w-64 rounded-full opacity-50 blur-3xl" style={{ background: 'radial-gradient(circle,#aed3f4,transparent 70%)' }} />
        <div className="relative">
          <TabHeader
            eyebrow="Context Pulse"
            title={<>Keep the lake <span className="text-sheen">alive</span></>}
            sub="One hub for every dynamic change. Enable Change Data Capture so structured database edits flow in automatically, and let policy-document updates be diffed and merged — approved by voice or text. Every change is versioned, linked, and logged."
            right={<Badge tone="human"><Waypoints size={13} /> live sync · speech-assisted</Badge>}
          />
        </div>
      </div>

      {!canRun && <div className="rounded-xl border border-warn/30 bg-warn/[0.06] p-3.5 text-[13px] text-warn">Applying changes requires the Creator or Admin persona (top-right).</div>}

      {/* ── Structured · Change Data Capture ─────────────────────────────── */}
      <section className="space-y-3.5">
        <div className="flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-500/10 text-brand-600"><Database size={18} /></span>
          <div>
            <h2 className="font-serif text-[21px] font-semibold tracking-tight text-ink-900">Live data · structured sources</h2>
            <p className="text-[12.5px] text-ink-500">Enable capture on a connected database — row changes, and even new tables or columns, flow into its Context Lake automatically.</p>
          </div>
        </div>
        {dbSources.length === 0 ? (
          <Empty icon={<Database size={24} />} text="No database connected yet. Add a PostgreSQL source in Context Connect and compile it into a lake, then enable capture here." />
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
            {dbSources.map((s) => <CdcSourceCard key={s.id} ds={s} onManage={() => setCdcFor(s)} />)}
          </div>
        )}
      </section>

      {/* ── Unstructured · documents ─────────────────────────────────────── */}
      <section className="space-y-1 pt-1">
        <div className="flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-violet/10 text-violet"><FileText size={18} /></span>
          <div>
            <h2 className="font-serif text-[21px] font-semibold tracking-tight text-ink-900">Documents · unstructured updates</h2>
            <p className="text-[12.5px] text-ink-500">When policies change, the agent diffs the new documents against what's governed and proposes a merge for your approval.</p>
          </div>
        </div>
      </section>

      {/* Watched drop-folder — auto-detect, human-approve */}
      <div className="rounded-2xl border border-ink-900/[0.08] bg-white p-5 shadow-card-soft">
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-violet/10 text-violet"><Radar size={18} /></span>
            <div>
              <div className="text-[14px] font-semibold text-ink-900">Watched drop-folder</div>
              <div className="text-[12px] text-ink-500">Auto-detects new / updated policy documents and queues them for your approval — the documents pipeline, running itself.</div>
            </div>
          </div>
          {watch?.watching && <Badge tone="ok"><span className="relative flex h-2 w-2"><span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-ok/70" /><span className="relative inline-flex h-2 w-2 rounded-full bg-ok" /></span> watching</Badge>}
        </div>

        {!watch?.watching ? (
          <div className="mt-4 flex flex-wrap gap-2">
            <input value={watchDir} onChange={(e) => setWatchDir(e.target.value)} placeholder="C:\\path\\to\\drop\\folder"
              className="min-w-[240px] flex-1 rounded-lg border border-ink-900/[0.12] bg-paper-50 px-3 py-2.5 font-mono text-[12.5px] focus:border-brand-500/50 focus:bg-white focus:outline-none" />
            <button onClick={startWatch} disabled={!canRun || !bundleId} className="inline-flex items-center gap-1.5 rounded-xl bg-ink-900 px-4 py-2.5 text-[13px] font-semibold text-white hover:bg-ink-800 disabled:opacity-40">
              <Radar size={15} /> Start watching
            </button>
          </div>
        ) : (
          <div className="mt-4 space-y-2.5">
            <div className="flex items-center justify-between gap-3 rounded-xl border border-ink-900/[0.08] bg-paper-50 px-3 py-2.5">
              <span className="truncate font-mono text-[11.5px] text-ink-500">{watch.directory}</span>
              <button onClick={stopWatch} className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-ink-900/[0.12] px-2.5 py-1.5 text-[11.5px] font-semibold text-ink-600 hover:border-danger/40 hover:text-danger">
                <Square size={12} /> Stop
              </button>
            </div>
            {watch.pending?.length > 0 ? (
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-warn/40 bg-warn/[0.07] p-3.5">
                <div className="flex items-center gap-2 text-[13px] font-semibold text-warn">
                  <BellRing size={16} /> {watch.pending.length} new / updated document{watch.pending.length === 1 ? '' : 's'} detected
                  <span className="font-normal text-ink-500">— {watch.pending.slice(0, 3).map((f: any) => f.name).join(', ')}{watch.pending.length > 3 ? '…' : ''}</span>
                </div>
                <button onClick={reviewPending} disabled={!canRun || analyzing} className="inline-flex items-center gap-1.5 rounded-xl bg-brand-500 px-4 py-2 text-[12.5px] font-semibold text-white hover:bg-brand-600 disabled:opacity-40">
                  {analyzing ? <Loader2 size={14} className="animate-spin" /> : <GitCompare size={14} />} Review &amp; approve
                </button>
              </div>
            ) : (
              <div className="text-[12px] text-ink-400">No pending documents. Drop a policy file into this folder and it appears here within seconds.</div>
            )}
          </div>
        )}
      </div>

      {/* Step 1 — target + source */}
      <div className="rounded-2xl border border-ink-900/[0.08] bg-white p-5 shadow-card-soft">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <label className="flex flex-col gap-1.5">
            <span className="text-[10.5px] font-semibold uppercase tracking-[0.12em] text-ink-400">Target Context Lake</span>
            <select value={bundleId} onChange={(e) => setBundleId(Number(e.target.value))} className="rounded-lg border border-ink-900/[0.12] bg-paper-50 px-3 py-2.5 text-[13.5px] focus:outline-none">
              {(bundles.data ?? []).map((b) => <option key={b.id} value={b.id}>{b.name} · {b.documents} docs</option>)}
            </select>
          </label>
          <div className="flex flex-col gap-1.5">
            <span className="text-[10.5px] font-semibold uppercase tracking-[0.12em] text-ink-400">New / updated documents</span>
            <div className="inline-flex w-fit items-center gap-0.5 rounded-lg border border-ink-900/[0.08] bg-paper-100/80 p-0.5">
              {(['directory', 'upload'] as const).map((m) => (
                <button key={m} onClick={() => setMode(m)} className={clsx('rounded-md px-3 py-1.5 text-[12px] font-semibold capitalize', mode === m ? 'bg-ink-900 text-white' : 'text-ink-500 hover:text-ink-900')}>{m}</button>
              ))}
            </div>
          </div>
        </div>
        <div className="mt-4">
          {mode === 'directory' ? (
            <input value={directory} onChange={(e) => setDirectory(e.target.value)} placeholder="C:\\path\\to\\updated\\policies"
              className="w-full rounded-lg border border-ink-900/[0.12] bg-paper-50 px-3 py-2.5 font-mono text-[12.5px] focus:border-brand-500/50 focus:bg-white focus:outline-none" />
          ) : (
            <div className="flex flex-wrap items-center gap-2">
              <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-ink-900 px-3.5 py-2 text-[12.5px] font-semibold text-white hover:bg-ink-800">
                <Upload size={14} /> Choose files
                <input type="file" multiple accept=".pdf,.xlsx,.csv,.txt,.md" className="hidden" onChange={(e) => setFiles(Array.from(e.target.files || []))} />
              </label>
              <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-ink-900/[0.12] bg-white px-3.5 py-2 text-[12.5px] font-semibold text-ink-700 hover:border-brand-500/40">
                <FolderOpen size={14} /> Choose folder
                <input type="file" className="hidden" {...({ webkitdirectory: '', directory: '' } as any)} onChange={(e) => setFiles(Array.from(e.target.files || []))} />
              </label>
              {files.length > 0 && <span className="text-[12px] text-ink-500"><b className="text-ink-800">{files.length}</b> file{files.length === 1 ? '' : 's'} selected</span>}
            </div>
          )}
        </div>
        <div className="mt-4 flex items-center gap-3">
          <button onClick={() => analyze()} disabled={!canRun || analyzing || !bundleId} className="inline-flex items-center gap-2 rounded-xl bg-brand-500 px-5 py-2.5 text-[13.5px] font-semibold text-white hover:bg-brand-600 disabled:opacity-40">
            {analyzing ? <Loader2 size={16} className="animate-spin" /> : <GitCompare size={16} />} Analyze changes
          </button>
          <span className="text-[12px] text-ink-400">The agent extracts, matches, and diffs each document against the governed lake.</span>
        </div>
        {err && <div className="mt-3 rounded-lg border border-danger/30 bg-danger/[0.06] p-3 text-[12.5px] text-danger">{err}</div>}
      </div>

      {/* Step 2 — one batch decision, then per-file review */}
      {plans && plans.length > 0 && (
        <div className="space-y-5">
          <h2 className="font-serif text-[22px] font-semibold tracking-tight text-ink-900">Proposed changes ({plans.length})</h2>

          {results ? (
            <div className="rounded-2xl border border-ok/30 bg-ok/[0.05] p-5 shadow-card-soft">
              <div className="flex items-center gap-2 text-[14px] font-semibold text-ok"><CheckCircle2 size={18} /> Applied {results.filter((r) => r.ok !== false).length} of {results.length} documents</div>
              <div className="mt-3 space-y-1.5">
                {results.map((r, i) => (
                  <div key={i} className="flex items-center gap-2 text-[12.5px]">
                    {r.ok !== false ? <CheckCircle2 size={14} className="text-ok" /> : <Square size={14} className="text-danger" />}
                    <span className="font-medium text-ink-800">{r.file}</span>
                    <span className="text-ink-500">— {r.message}</span>
                  </div>
                ))}
              </div>
              <div className="mt-4 flex flex-wrap gap-2">
                <Link to="/app/graph" className="inline-flex items-center gap-1.5 rounded-lg bg-brand-500 px-3.5 py-2 text-[12.5px] font-semibold text-white hover:bg-brand-600"><Network size={14} /> See in the graph</Link>
                <Link to="/app/atlas" className="inline-flex items-center gap-1.5 rounded-lg border border-ink-900/[0.12] px-3.5 py-2 text-[12.5px] font-semibold text-ink-700 hover:border-ink-900/25"><Sparkles size={14} /> Review in Atlas</Link>
              </div>
            </div>
          ) : (
            <>
              {/* batch decision bar */}
              <div className="space-y-4 rounded-2xl border border-brand-500/25 bg-gradient-to-br from-brand-500/[0.04] to-white p-5 shadow-card-soft">
                <div className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.1em] text-brand-600"><Layers size={13} /> One decision for all {plans.length} documents</div>

                <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-5">
                  {(['recommended', 'version_link', 'supersede', 'amend', 'partial'] as const).map((s) => {
                    const active = batchStrategy === s
                    const meta = s === 'recommended'
                      ? { label: 'Recommended', tone: '#2f6dff', icon: Sparkles, blurb: "each file's suggested strategy" }
                      : STRATEGY_META[s]
                    const Icon = meta.icon
                    return (
                      <button key={s} onClick={() => setBatchStrategy(s)}
                        className={clsx('flex flex-col gap-1 rounded-xl border p-3 text-left transition-all', active ? 'border-transparent ring-2' : 'border-ink-900/[0.1] hover:border-ink-900/20')}
                        style={active ? { boxShadow: `0 0 0 2px ${meta.tone}`, background: `${meta.tone}0a` } : undefined}>
                        <span className="flex h-7 w-7 items-center justify-center rounded-lg" style={{ background: `${meta.tone}18`, color: meta.tone }}><Icon size={15} /></span>
                        <span className="text-[12px] font-semibold text-ink-900">{meta.label}</span>
                        <span className="text-[10.5px] leading-snug text-ink-500">{meta.blurb}</span>
                      </button>
                    )
                  })}
                </div>

                <div className="rounded-xl border border-ink-900/[0.08] bg-white p-4">
                  <div className="mb-2 flex items-center justify-between">
                    <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-400">Tell the steward what to do (applies to all)</span>
                    {batchDecision && <Badge tone="human">{batchDecision.source === 'llm' ? 'understood by AI' : 'parsed'}</Badge>}
                  </div>
                  <div className="flex items-start gap-2">
                    <button onClick={batchSpeech.toggle} disabled={!batchSpeech.supported} title={batchSpeech.supported ? 'Speak your instruction' : 'Speech not supported in this browser'}
                      className={clsx('flex h-11 w-11 shrink-0 items-center justify-center rounded-xl transition-all', batchSpeech.listening ? 'bg-danger text-white' : 'bg-ink-900 text-white hover:bg-ink-800 disabled:opacity-30')}>
                      {batchSpeech.listening ? <span className="relative flex h-5 w-5 items-center justify-center"><span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-white/60" /><Mic size={17} /></span> : batchSpeech.supported ? <Mic size={17} /> : <MicOff size={17} />}
                    </button>
                    <textarea value={batchTranscript} onChange={(e) => setBatchTranscript(e.target.value)} rows={2}
                      placeholder={batchSpeech.listening ? 'Listening…' : 'e.g. "For all of these, keep both versions and link them, effective April 1st"'}
                      className="min-h-[44px] flex-1 resize-none rounded-lg border border-ink-900/[0.12] bg-white px-3 py-2 text-[13px] focus:border-brand-500/50 focus:outline-none" />
                    <button onClick={interpretBatch} disabled={interpreting || !batchTranscript.trim()} className="inline-flex h-11 items-center gap-1.5 rounded-xl border border-ink-900/[0.12] bg-white px-3.5 text-[12.5px] font-semibold text-ink-700 hover:border-brand-500/40 disabled:opacity-40">
                      {interpreting ? <Loader2 size={14} className="animate-spin" /> : <Sparkles size={14} />} Interpret
                    </button>
                  </div>
                  {batchDecision && <div className="mt-2 text-[12.5px] text-ink-600"><b className="text-ink-800">Decision:</b> {batchDecision.summary || STRATEGY_META[batchDecision.strategy]?.label}</div>}
                </div>

                <div className="flex flex-wrap items-end justify-between gap-3 border-t border-ink-900/[0.06] pt-4">
                  <label className="flex flex-col gap-1">
                    <span className="text-[10.5px] font-semibold uppercase tracking-[0.12em] text-ink-400">Effective date (all)</span>
                    <input type="date" value={batchEffective} onChange={(e) => setBatchEffective(e.target.value)} className="rounded-lg border border-ink-900/[0.12] bg-paper-50 px-3 py-2 text-[13px] focus:outline-none" />
                  </label>
                  <button onClick={applyAll} disabled={!canRun || applyingAll} className="inline-flex items-center gap-2 rounded-xl bg-brand-500 px-5 py-2.5 text-[13.5px] font-semibold text-white hover:bg-brand-600 disabled:opacity-40">
                    {applyingAll ? <Loader2 size={16} className="animate-spin" /> : <CheckCircle2 size={16} />} Approve &amp; apply to all {plans.length}
                  </button>
                </div>
              </div>

              {/* per-file review (read-only) */}
              {plans.map((p, i) => (
                <ReviewCard key={p.file + i} plan={p} strategy={resolvedStrategy(p)} />
              ))}
            </>
          )}
        </div>
      )}

      {cdcFor && <CdcPanel ds={cdcFor} onClose={() => { setCdcFor(null); sources.reload() }} />}
    </div>
  )
}

// One connected database's capture status, with a "manage" entry into the CDC console.
function CdcSourceCard({ ds, onManage }: { ds: any; onManage: () => void }) {
  const [status, setStatus] = useState<any>(null)
  useEffect(() => {
    let alive = true
    const load = async () => { try { const s = await apiGet(`/datasources/${ds.id}/cdc/status`); if (alive) setStatus(s) } catch { /* ignore */ } }
    load()
    const t = setInterval(load, 5000)
    return () => { alive = false; clearInterval(t) }
  }, [ds.id])

  const enabled = status?.enabled
  const compiled = status?.compiled
  const pending = (status?.pending ?? 0) + (status?.schema_changes ?? 0)
  const tone = enabled ? '#1aa251' : compiled ? '#697079' : '#c77b08'
  const label = !status ? '…' : enabled ? 'capturing' : compiled ? 'off' : 'not compiled'

  return (
    <div className="rounded-2xl border border-ink-900/[0.08] bg-white p-4 shadow-card-soft">
      <div className="flex items-center gap-2.5">
        <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-paper-100 text-ink-600"><Database size={17} /></span>
        <div className="min-w-0 flex-1">
          <div className="truncate text-[14px] font-semibold text-ink-900">{ds.name}</div>
          <div className="truncate font-mono text-[11px] text-ink-400">{ds.kind}://{ds.database}</div>
        </div>
        <span className="inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10.5px] font-semibold" style={{ background: `${tone}18`, color: tone }}>
          {enabled && <span className="relative flex h-1.5 w-1.5"><span className="absolute inline-flex h-full w-full animate-ping rounded-full" style={{ background: tone }} /><span className="relative inline-flex h-1.5 w-1.5 rounded-full" style={{ background: tone }} /></span>}
          {label}
        </span>
      </div>
      <div className="mt-3 flex items-center justify-between gap-2">
        <span className="text-[12px] text-ink-500">
          {enabled ? (pending > 0 ? <><b className="text-warn">{pending}</b> pending change{pending === 1 ? '' : 's'}</> : 'lake is current') : compiled ? 'ready to enable' : 'compile it into a lake first'}
        </span>
        <button onClick={onManage} className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-violet/30 bg-violet/[0.06] px-3 py-1.5 text-[12px] font-semibold text-violet hover:bg-violet/10">
          <RadioTower size={13} /> Manage capture
        </button>
      </div>
    </div>
  )
}

function ReviewCard({ plan, strategy }: { plan: any; strategy: string }) {
  const changes: any[] = plan.diff?.changes || []
  const meta = STRATEGY_META[strategy]
  const Icon = meta?.icon
  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}
      className="overflow-hidden rounded-2xl border border-ink-900/[0.08] bg-white shadow-card-soft">
      {/* header: incoming + match + resolved strategy */}
      <div className="flex flex-wrap items-center gap-3 border-b border-ink-900/[0.06] bg-paper-50/60 px-5 py-4">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-500/10 text-brand-600"><FolderOpen size={20} /></span>
        <div className="min-w-0 flex-1">
          <div className="truncate text-[14.5px] font-semibold text-ink-900">{plan.file}</div>
          <div className="mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-[11.5px] text-ink-500">
            {plan.incoming?.doc_id && <span className="font-mono">{plan.incoming.doc_id}</span>}
            <span>v{plan.incoming?.version}</span>
            {plan.incoming?.effective && <span>· effective {plan.incoming.effective}</span>}
          </div>
        </div>
        {plan.match ? (
          <div className="flex items-center gap-2 text-[12px]">
            <Badge tone="human">updates v{plan.match.version}</Badge>
            <ArrowRight size={14} className="text-ink-400" />
            <span className="max-w-[150px] truncate font-medium text-ink-700">{plan.match.title}</span>
          </div>
        ) : <Badge tone="ok">new document</Badge>}
        {meta && (
          <span className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11px] font-semibold" style={{ background: `${meta.tone}16`, color: meta.tone }}>
            {Icon && <Icon size={12} />} {meta.label}
          </span>
        )}
      </div>

      <div className="space-y-4 p-5">
        <div>
          <div className="mb-2 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-400"><GitCompare size={13} /> Semantic diff (AI)</div>
          <p className="text-[13px] leading-relaxed text-ink-700">{plan.diff?.summary}</p>
          {changes.length > 0 && (
            <div className="mt-3 space-y-1.5">
              {changes.map((c, idx) => (
                <div key={idx} className="flex flex-wrap items-center gap-x-2 gap-y-1 rounded-lg border border-ink-900/[0.07] bg-paper-50 px-3 py-2 text-[12.5px]">
                  <span className="font-semibold text-ink-800">{c.item}:</span>
                  <span className="rounded bg-danger/[0.08] px-1.5 py-0.5 text-danger line-through decoration-danger/50">{c.previous}</span>
                  <ArrowRight size={12} className="text-ink-400" />
                  <span className="rounded bg-ok/[0.1] px-1.5 py-0.5 font-medium text-ok">{c.updated}</span>
                </div>
              ))}
            </div>
          )}
          {plan.diff?.impact && <p className="mt-2 text-[12px] italic text-ink-500">Impact: {plan.diff.impact}</p>}
          {plan.rationale && <p className="mt-2 text-[12px] text-ink-500"><b className="text-ink-700">Why:</b> {plan.rationale}</p>}
        </div>
      </div>
    </motion.div>
  )
}
