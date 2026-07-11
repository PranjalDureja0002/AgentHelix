import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { AnimatePresence, motion } from 'framer-motion'
import {
  ArrowRight,
  Boxes,
  CheckCircle2,
  Database,
  FolderKanban,
  Layers,
  Loader2,
  Network,
  Play,
  Plus,
  Sparkles,
  TerminalSquare,
  X,
} from 'lucide-react'
import { Empty, TabHeader } from '../../components/ui'
import { apiGet, apiPost, streamSSE } from '../../lib/api'
import { clsx } from '../../lib/format'
import { useSession } from '../../lib/session'
import { useAsync } from '../../lib/useAsync'

const slugify = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/(^-|-$)/g, '') || 'context-lake'

export function ProjectsTab() {
  const persona = useSession((s) => s.persona)
  const canRun = ['admin', 'creator'].includes(persona.role)
  const projects = useAsync<any[]>(() => apiGet('/workspaces'), [persona.email])
  const sources = useAsync<any[]>(() => apiGet('/datasources'), [persona.email])

  const [showNew, setShowNew] = useState(false)
  const [newName, setNewName] = useState('')
  const [newDesc, setNewDesc] = useState('')
  const [compileFor, setCompileFor] = useState<any | null>(null)

  async function createProject() {
    if (!newName.trim()) return
    await apiPost('/workspaces', { name: newName, description: newDesc })
    setNewName('')
    setNewDesc('')
    setShowNew(false)
    projects.reload()
  }

  return (
    <div className="space-y-8">
      <TabHeader
        eyebrow="Context Composer"
        title="Compile data into a Context Lake"
        sub="A project pairs a data source with a governed Context Lake. Pick a connected source and watch raw tables transform into business ontology, live."
        right={canRun && (
          <button onClick={() => setShowNew((v) => !v)} className="inline-flex items-center gap-1.5 rounded-xl bg-brand-500 px-4 py-2 text-[13px] font-semibold text-white hover:bg-brand-600">
            <Plus size={15} /> New project
          </button>
        )}
      />

      <AnimatePresence>
        {showNew && (
          <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }} exit={{ opacity: 0, height: 0 }} className="overflow-hidden">
            <div className="rounded-2xl border border-ink-900/[0.08] bg-white p-5 shadow-card-soft">
              <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                <input autoFocus value={newName} onChange={(e) => setNewName(e.target.value)} placeholder="Project name — e.g. HR Workforce Intelligence"
                  className="rounded-lg border border-ink-900/[0.12] bg-paper-50 px-3 py-2.5 text-[13.5px] focus:border-brand-500/50 focus:bg-white focus:outline-none" />
                <input value={newDesc} onChange={(e) => setNewDesc(e.target.value)} placeholder="Description (optional)"
                  className="rounded-lg border border-ink-900/[0.12] bg-paper-50 px-3 py-2.5 text-[13.5px] focus:border-brand-500/50 focus:bg-white focus:outline-none" />
              </div>
              <div className="mt-3 flex gap-2">
                <button onClick={createProject} className="rounded-lg bg-ink-900 px-4 py-2 text-[12.5px] font-semibold text-white hover:bg-ink-800">Create project</button>
                <button onClick={() => setShowNew(false)} className="rounded-lg border border-ink-900/[0.12] px-4 py-2 text-[12.5px] font-semibold text-ink-600">Cancel</button>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">
        {(projects.data ?? []).map((ws) => (
          <ProjectCard key={ws.id} ws={ws} canRun={canRun} onCompile={() => setCompileFor(ws)} />
        ))}
        {projects.data?.length === 0 && <Empty icon={<FolderKanban size={26} />} text="No projects yet — create one to begin." />}
      </div>

      <AnimatePresence>
        {compileFor && (
          <CompileModal
            ws={compileFor}
            sources={(sources.data ?? []).filter((d) => d.status === 'ok')}
            onClose={() => { setCompileFor(null); projects.reload() }}
          />
        )}
      </AnimatePresence>
    </div>
  )
}

function ProjectCard({ ws, canRun, onCompile }: { ws: any; canRun: boolean; onCompile: () => void }) {
  return (
    <div className="flex flex-col rounded-2xl border border-ink-900/[0.08] bg-white p-5 shadow-card-soft">
      <div className="flex items-center gap-3">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-500/10 text-brand-600"><FolderKanban size={20} /></span>
        <div className="min-w-0 flex-1">
          <div className="truncate text-[15px] font-semibold text-ink-900">{ws.name}</div>
          <div className="font-mono text-[10.5px] text-ink-400">{ws.slug}</div>
        </div>
      </div>
      <p className="mt-3 min-h-[34px] text-[12.5px] text-ink-500">{ws.description || 'No description.'}</p>
      <div className="mt-3 flex items-center gap-4 border-t border-ink-900/[0.06] pt-3 text-[12px] text-ink-500">
        <span className="inline-flex items-center gap-1.5"><Layers size={13} /> {ws.bundles} bundle{ws.bundles === 1 ? '' : 's'}</span>
        <span className="inline-flex items-center gap-1.5"><Network size={13} /> {ws.concepts} concepts</span>
      </div>
      <div className="mt-4 flex gap-2">
        <button onClick={onCompile} disabled={!canRun} className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-ink-900 px-3 py-2 text-[12.5px] font-semibold text-white hover:bg-ink-800 disabled:opacity-40">
          <Sparkles size={14} /> Build Context Lake
        </button>
        <Link to="/app/graph" className="inline-flex items-center justify-center rounded-lg border border-ink-900/[0.12] px-3 py-2 text-[12.5px] font-semibold text-ink-700 hover:border-ink-900/25">
          <Network size={14} />
        </Link>
      </div>
    </div>
  )
}

const STAGES = [
  { key: 'connect', label: 'Connect' },
  { key: 'discover', label: 'Discover' },
  { key: 'concept', label: 'Model' },
  { key: 'entities', label: 'Entities' },
  { key: 'enrich', label: 'AI author' },
  { key: 'documents', label: 'Documents' },
  { key: 'link', label: 'Link graph' },
  { key: 'index', label: 'Index' },
  { key: 'done', label: 'Ready' },
]

function CompileModal({ ws, sources, onClose }: { ws: any; sources: any[]; onClose: () => void }) {
  const sqlSources = sources.filter((d) => d.kind !== 'files')
  const fileSources = sources.filter((d) => d.kind === 'files')
  const [dsId, setDsId] = useState<number | ''>(sqlSources[0]?.id ?? '')
  const [docIds, setDocIds] = useState<number[]>(fileSources.map((d) => d.id))
  const [name, setName] = useState(ws.name)
  const [running, setRunning] = useState(false)
  const [events, setEvents] = useState<any[]>([])
  const [stage, setStage] = useState<string>('')
  const [progress, setProgress] = useState({ i: 0, total: 0 })
  const [done, setDone] = useState<any | null>(null)
  const [error, setError] = useState<string | null>(null)
  const logRef = useRef<HTMLDivElement>(null)

  useEffect(() => { logRef.current?.scrollTo({ top: 1e9 }) }, [events])

  const toggleDoc = (id: number) =>
    setDocIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]))

  async function start() {
    if (!dsId) return
    setRunning(true); setEvents([]); setDone(null); setError(null); setStage('connect'); setProgress({ i: 0, total: 0 })
    try {
      await streamSSE(`/workspaces/${ws.id}/compile-stream`,
        { datasource_id: dsId, name, slug: slugify(name), doc_datasource_ids: docIds }, (e) => {
        setStage(e.stage)
        if (e.stage === 'concept') setProgress({ i: e.i, total: e.total })
        if (e.stage === 'error') setError(e.message)
        if (e.stage === 'done') setDone(e)
        setEvents((prev) => [...prev, e].slice(-160))
      })
    } catch (err: any) {
      setError(String(err?.message ?? err))
    } finally {
      setRunning(false)
    }
  }

  const stageIdx = STAGES.findIndex((s) => s.key === stage)
  const pct = progress.total ? Math.round((progress.i / progress.total) * 100) : done ? 100 : 0

  return (
    <>
      <motion.div className="fixed inset-0 z-40 bg-carbon-950/50 backdrop-blur-sm" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={running ? undefined : onClose} />
      <motion.div className="fixed inset-0 z-50 grid place-items-center p-4" initial={{ opacity: 0, scale: 0.97 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0, scale: 0.97 }}>
        <div className="flex max-h-[88vh] w-full max-w-3xl flex-col overflow-hidden rounded-3xl border border-ink-900/[0.08] bg-white shadow-2xl">
          <div className="flex items-center justify-between border-b border-ink-900/[0.07] px-6 py-4">
            <div className="flex items-center gap-3">
              <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-500/10 text-brand-600"><Sparkles size={20} /></span>
              <div>
                <div className="text-[15px] font-semibold text-ink-900">Build Context Lake · {ws.name}</div>
                <div className="text-[11.5px] text-ink-400">Raw source tables → governed context ontology</div>
              </div>
            </div>
            <button onClick={onClose} disabled={running} className="rounded-lg p-1.5 text-ink-400 hover:bg-paper-100 disabled:opacity-30"><X size={18} /></button>
          </div>

          {!running && !done && !error && (
            <div className="space-y-4 p-6">
              {sqlSources.length === 0 ? (
                <div className="rounded-xl border border-warn/30 bg-warn/[0.06] p-4 text-[13px] text-warn">
                  No connected database source. Go to <b>Context Connect</b> and connect a database first.
                </div>
              ) : (
                <>
                  <label className="flex flex-col gap-1.5">
                    <span className="text-[10.5px] font-semibold uppercase tracking-[0.12em] text-ink-400">Structured source (database)</span>
                    <select value={dsId} onChange={(e) => setDsId(Number(e.target.value))} className="rounded-lg border border-ink-900/[0.12] bg-paper-50 px-3 py-2.5 text-[13.5px] focus:outline-none">
                      {sqlSources.map((d) => <option key={d.id} value={d.id}>{d.name} · {d.table_count ?? '?'} tables</option>)}
                    </select>
                  </label>
                  {fileSources.length > 0 && (
                    <div className="flex flex-col gap-1.5">
                      <span className="text-[10.5px] font-semibold uppercase tracking-[0.12em] text-ink-400">Document sources (directories) — folded into the same lake</span>
                      <div className="space-y-1.5">
                        {fileSources.map((d) => (
                          <label key={d.id} className="flex cursor-pointer items-center gap-2.5 rounded-lg border border-ink-900/[0.1] bg-paper-50 px-3 py-2 text-[13px] hover:border-brand-500/40">
                            <input type="checkbox" checked={docIds.includes(d.id)} onChange={() => toggleDoc(d.id)} className="h-4 w-4 accent-brand-500" />
                            <FolderKanban size={14} className="text-amber-500" />
                            <span className="flex-1 truncate font-medium text-ink-800">{d.name}</span>
                            <span className="text-[11.5px] text-ink-400">{d.table_count ?? '?'} docs</span>
                          </label>
                        ))}
                      </div>
                    </div>
                  )}
                  <label className="flex flex-col gap-1.5">
                    <span className="text-[10.5px] font-semibold uppercase tracking-[0.12em] text-ink-400">Context Lake name</span>
                    <input value={name} onChange={(e) => setName(e.target.value)} className="rounded-lg border border-ink-900/[0.12] bg-paper-50 px-3 py-2.5 text-[13.5px] focus:outline-none" />
                  </label>
                  <button onClick={start} className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-brand-500 px-4 py-3 text-[14px] font-semibold text-white hover:bg-brand-600">
                    <Play size={16} /> Transform to Context Lake
                  </button>
                </>
              )}
            </div>
          )}

          {(running || done || error) && (
            <div className="flex-1 space-y-5 overflow-y-auto p-6">
              {/* stage rail */}
              <div className="flex items-center gap-1.5">
                {STAGES.map((s, i) => {
                  const active = s.key === stage
                  const passed = done ? true : i < stageIdx
                  return (
                    <div key={s.key} className="flex flex-1 items-center gap-1.5">
                      <div className={clsx('flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[10.5px] font-semibold',
                        active ? 'bg-brand-500 text-white' : passed ? 'bg-ok/12 text-ok' : 'bg-paper-100 text-ink-400')}>
                        {passed && !active ? <CheckCircle2 size={11} /> : active ? <Loader2 size={11} className="animate-spin" /> : null}
                        {s.label}
                      </div>
                      {i < STAGES.length - 1 && <div className={clsx('h-px flex-1', passed ? 'bg-ok/40' : 'bg-ink-900/[0.08]')} />}
                    </div>
                  )
                })}
              </div>

              {/* raw → lake counters */}
              <div className="grid grid-cols-[1fr_auto_1fr] items-center gap-4">
                <Counter icon={<Database size={16} />} label="Raw source tables" value={progress.total || done?.summary?.concepts || 0} tone="#697079" />
                <div className="flex flex-col items-center text-brand-500">
                  <motion.div animate={{ x: [0, 6, 0] }} transition={{ repeat: running ? Infinity : 0, duration: 1.1 }}><ArrowRight size={22} /></motion.div>
                </div>
                <Counter icon={<Boxes size={16} />} label="Context concepts" value={done ? done.concepts : progress.i} tone="#2f6dff" highlight />
              </div>

              {/* progress bar */}
              <div className="h-2 overflow-hidden rounded-full bg-paper-100">
                <motion.div className="h-full rounded-full" style={{ background: 'linear-gradient(90deg,#2f6dff,#7c5cdb)' }} animate={{ width: `${pct}%` }} transition={{ duration: 0.2 }} />
              </div>

              {/* live log — terminal */}
              <div className="overflow-hidden rounded-xl border border-white/10 shadow-[0_12px_36px_rgba(10,14,25,0.42)]">
                {/* title bar */}
                <div className="flex items-center gap-2 border-b border-white/[0.07] px-3.5 py-2" style={{ background: 'linear-gradient(180deg,#171d2c,#121724)' }}>
                  <span className="flex gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-full" style={{ background: '#ff5f57' }} />
                    <span className="h-2.5 w-2.5 rounded-full" style={{ background: '#febc2e' }} />
                    <span className="h-2.5 w-2.5 rounded-full" style={{ background: '#28c840' }} />
                  </span>
                  <span className="ml-1.5 inline-flex items-center gap-1.5 font-mono text-[10.5px] text-white/45">
                    <TerminalSquare size={12} /> compile-stream · {ws.name}
                  </span>
                  <span className="ml-auto inline-flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-wide">
                    {running ? (
                      <span className="inline-flex items-center gap-1.5 text-ok"><span className="h-1.5 w-1.5 animate-pulse rounded-full" style={{ background: '#34d399' }} /> live</span>
                    ) : done ? (
                      <span className="inline-flex items-center gap-1.5 text-ok"><CheckCircle2 size={11} /> done</span>
                    ) : error ? (
                      <span className="text-danger">error</span>
                    ) : null}
                  </span>
                </div>
                {/* body */}
                <div ref={logRef} className="h-44 overflow-y-auto px-3.5 py-3 font-mono text-[11.5px] leading-relaxed" style={{ background: 'linear-gradient(180deg,#0e1320,#0b0f18)' }}>
                  {events.map((e, i) => {
                    const isConcept = e.stage === 'concept'
                    return (
                      <div key={i} className="flex gap-2">
                        <span className="select-none" style={{ color: 'rgba(124,155,255,0.7)' }}>›</span>
                        <span className={clsx(e.stage === 'done' ? 'text-ok' : e.stage === 'error' ? 'text-danger' : isConcept ? 'text-white/60' : 'text-white/90')}>
                          {isConcept ? (
                            <>modeled <span className="text-white">{e.name}</span> <span className="text-white/30">→ tables/{e.name}.md</span></>
                          ) : e.message}
                        </span>
                      </div>
                    )
                  })}
                  {running && (
                    <div className="flex gap-2">
                      <span className="select-none" style={{ color: 'rgba(124,155,255,0.7)' }}>›</span>
                      <span className="inline-block h-3.5 w-[7px] animate-pulse rounded-[1px]" style={{ background: 'rgba(124,155,255,0.85)' }} />
                    </div>
                  )}
                </div>
              </div>

              {error && <div className="rounded-xl border border-danger/30 bg-danger/[0.06] p-3 text-[13px] text-danger">{error}</div>}

              {done && (
                <div className="rounded-2xl border border-ok/30 bg-ok/[0.06] p-4">
                  <div className="flex items-center gap-2 text-[14px] font-semibold text-ok"><CheckCircle2 size={18} /> Context Lake ready</div>
                  <div className="mt-1 text-[12.5px] text-ink-600">{done.concepts} concepts · {done.entities} entities · {done.documents ?? 0} documents · {done.links} links — governed Context Lake written with index.md + log.md.</div>
                  <div className="mt-3 flex flex-wrap gap-2">
                    <Link to="/app/graph" onClick={onClose} className="inline-flex items-center gap-1.5 rounded-lg bg-brand-500 px-3.5 py-2 text-[12.5px] font-semibold text-white hover:bg-brand-600"><Network size={14} /> Open Graph Explorer</Link>
                    <Link to="/app/atlas" onClick={onClose} className="inline-flex items-center gap-1.5 rounded-lg border border-ink-900/[0.12] px-3.5 py-2 text-[12.5px] font-semibold text-ink-700 hover:border-ink-900/25"><Boxes size={14} /> Review in Atlas</Link>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </motion.div>
    </>
  )
}

function Counter({ icon, label, value, tone, highlight }: { icon: ReactNode; label: string; value: number; tone: string; highlight?: boolean }) {
  return (
    <div className={clsx('rounded-2xl border p-4 text-center', highlight ? 'border-brand-500/30 bg-brand-500/[0.05]' : 'border-ink-900/[0.08] bg-paper-50')}>
      <div className="flex items-center justify-center gap-1.5 text-[10.5px] font-semibold uppercase tracking-[0.1em]" style={{ color: tone }}>{icon}{label}</div>
      <div className="mt-1 font-display text-[32px] font-bold tabular-nums" style={{ color: tone }}>{value}</div>
    </div>
  )
}
