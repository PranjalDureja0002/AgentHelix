import { useEffect, useMemo, useState } from 'react'
import { ArrowLeft, FileCode2, FileText, Network, ScrollText, Search, X } from 'lucide-react'
import { Badge, Chip, Empty, TabHeader } from '../../components/ui'
import { MarkdownView } from '../../components/MarkdownView'
import { OKFGraph, TYPE_COLOR, type GNode } from '../../components/OKFGraph'
import { apiGet, apiText } from '../../lib/api'
import { clsx } from '../../lib/format'
import { useSession } from '../../lib/session'
import { useAsync } from '../../lib/useAsync'

const SENS_TONE: Record<string, string> = { public: '#1aa251', internal: '#697079', confidential: '#c77b08', pii: '#e23b3b' }

export function GraphExplorerTab() {
  const persona = useSession((s) => s.persona)
  const bundles = useAsync<any[]>(() => apiGet('/bundles'), [persona.email])
  const [bundleId, setBundleId] = useState<number | null>(null)
  useEffect(() => {
    if (bundles.data && bundleId == null && bundles.data.length) {
      const richest = bundles.data.reduce((a: any, b: any) => (b.concepts > (a?.concepts ?? -1) ? b : a), null)
      setBundleId(richest?.id ?? bundles.data[0].id)
    }
  }, [bundles.data, bundleId])

  const graph = useAsync<any>(() => (bundleId ? apiGet(`/bundles/${bundleId}/graph`) : Promise.resolve(null)), [bundleId, persona.email])
  const conceptList = useAsync<any[]>(() => (bundleId ? apiGet(`/bundles/${bundleId}/concepts?include_stubs=true`) : Promise.resolve([])), [bundleId, persona.email])
  const idByPath = useMemo(() => new Map((conceptList.data ?? []).map((c) => [c.path, c.id])), [conceptList.data])

  const [focusTypes, setFocusTypes] = useState<Set<string>>(new Set())
  const [selected, setSelected] = useState<string | null>(null)
  const [history, setHistory] = useState<string[]>([])
  const [mode, setMode] = useState<'concept' | 'index' | 'log'>('concept')
  const [q, setQ] = useState('')

  const allNodes: GNode[] = graph.data?.nodes ?? []
  const allEdges = graph.data?.edges ?? []
  const types = useMemo(() => Array.from(new Set(allNodes.map((n) => n.type))).sort(), [allNodes])
  const nodePaths = useMemo(() => new Set(allNodes.map((n) => n.path)), [allNodes])
  const nodes = allNodes
  const edges = allEdges.filter((e: any) => nodePaths.has(e.source) && nodePaths.has(e.target))

  function toggle(t: string) {
    // switching to a type filter drops any node drill-down (mutually exclusive focus modes)
    setSelected(null); setHistory([])
    setFocusTypes((h) => { const n = new Set(h); n.has(t) ? n.delete(t) : n.add(t); return n })
  }
  function clearFocus() { setFocusTypes(new Set()); setSelected(null); setHistory([]) }
  function openConcept(path: string) {
    if (selected && selected !== path) setHistory((h) => [...h, selected])
    setSelected(path)
    setMode('concept')
    setFocusTypes(new Set())  // drilling into a node takes over from the type filter (keeps the legend honest)
  }
  function goBack() {
    if (history.length) {
      const prev = history[history.length - 1]
      setHistory(history.slice(0, -1))
      setSelected(prev)
      setMode('concept')
    } else {
      // no history — exit the focused view back to the full graph
      setSelected(null)
      setFocusTypes(new Set())
    }
  }

  const nodeLabel = (n: GNode) => (n.type === 'Source Table' || n.type === 'Source View')
    ? (n.path.split('/').pop() || n.title || '').replace(/\.md$/, '')
    : (n.title || n.path)
  const matches = useMemo(() => {
    const s = q.trim().toLowerCase()
    if (!s) return [] as GNode[]
    return allNodes
      .filter((n) => `${n.title} ${n.path}`.toLowerCase().includes(s))
      .sort((a, b) => (degOf(b) - degOf(a)))
      .slice(0, 8)
    function degOf(n: GNode) { return allEdges.filter((e: any) => e.source === n.path || e.target === n.path).length }
  }, [q, allNodes, allEdges])
  function pick(path: string) { openConcept(path); setQ('') }

  return (
    <div className="space-y-5">
      <TabHeader
        eyebrow="Context Graph"
        title="The knowledge graph"
        sub="Concepts are nodes; context links are edges. Click a legend type to isolate it (others dim); double-click a node to focus its neighborhood. Scroll to zoom, drag to pan."
        right={
          <div className="flex items-center gap-2">
            <Chip variant="light" icon={<Network size={13} />}>{graph.data?.stats?.concepts ?? 0} · {graph.data?.stats?.edges ?? 0} edges</Chip>
            <select value={bundleId ?? ''} onChange={(e) => { setBundleId(Number(e.target.value)); setSelected(null); setHistory([]) }}
              className="rounded-lg border border-ink-900/[0.12] bg-white px-3 py-1.5 text-[12.5px] font-semibold text-ink-800 focus:outline-none">
              {(bundles.data ?? []).map((b) => <option key={b.id} value={b.id}>{b.name} ({b.concepts})</option>)}
            </select>
          </div>
        }
      />

      <div className="relative max-w-md">
        <Search size={15} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink-400" />
        <input value={q} onChange={(e) => setQ(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Enter' && matches[0]) pick(matches[0].path); if (e.key === 'Escape') setQ('') }}
          placeholder="Search nodes… e.g. employee, salary, notice period"
          className="w-full rounded-xl border border-ink-900/[0.12] bg-white py-2 pl-9 pr-8 text-[13px] focus:border-brand-500/50 focus:outline-none" />
        {q && <button onClick={() => setQ('')} className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-0.5 text-ink-400 hover:text-ink-700"><X size={14} /></button>}
        {matches.length > 0 && (
          <div className="absolute z-30 mt-1 w-full overflow-hidden rounded-xl border border-ink-900/[0.1] bg-white shadow-card-hover">
            {matches.map((n) => (
              <button key={n.path} onClick={() => pick(n.path)} className="flex w-full items-center gap-2.5 px-3 py-2 text-left hover:bg-paper-50">
                <span className="h-2.5 w-2.5 shrink-0 rounded-full" style={{ background: TYPE_COLOR[n.type] ?? '#697079' }} />
                <span className="flex-1 truncate text-[13px] text-ink-800">{nodeLabel(n)}</span>
                <span className="shrink-0 text-[10px] font-semibold uppercase tracking-wide text-ink-400">{n.type}</span>
              </button>
            ))}
          </div>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <button onClick={clearFocus}
          className={clsx('inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[11.5px] font-semibold transition-all',
            focusTypes.size === 0 && !selected ? 'border-transparent bg-ink-900 text-white' : 'border-ink-900/[0.12] bg-white text-ink-600 hover:border-ink-900/25')}>
          All <span className={focusTypes.size === 0 && !selected ? 'text-white/70' : 'text-ink-300'}>{allNodes.length}</span>
        </button>
        {types.map((t) => {
          const active = focusTypes.has(t)
          const anyFocus = focusTypes.size > 0
          const color = TYPE_COLOR[t] ?? '#697079'
          return (
            <button key={t} onClick={() => toggle(t)}
              className={clsx('inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[11.5px] font-medium transition-all',
                active ? 'border-transparent text-white' : anyFocus ? 'border-ink-900/[0.06] bg-paper-50 text-ink-300' : 'border-ink-900/[0.12] bg-white text-ink-700')}
              style={active ? { background: color } : undefined}>
              <span className="h-2.5 w-2.5 rounded-full" style={{ background: active ? '#fff' : color, opacity: anyFocus && !active ? 0.4 : 1 }} />
              {t} <span className={active ? 'text-white/70' : 'text-ink-300'}>{allNodes.filter((n) => n.type === t).length}</span>
            </button>
          )
        })}
        {focusTypes.size > 0 && <span className="text-[11px] text-ink-400">focusing {focusTypes.size} type{focusTypes.size === 1 ? '' : 's'} — others dimmed</span>}
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[1fr_380px]">
        <div className="relative h-[640px] overflow-hidden rounded-2xl border border-ink-900/[0.08] shadow-card-soft">
          {graph.loading && <div className="flex h-full items-center justify-center text-ink-400">laying out graph…</div>}
          {graph.data && <OKFGraph key={bundleId} nodes={nodes} edges={edges} selected={selected} onSelect={openConcept} onOpen={openConcept} focusTypes={focusTypes} onClearFocus={clearFocus} />}
        </div>

        <aside className="flex max-h-[640px] flex-col overflow-hidden rounded-2xl border border-ink-900/[0.08] bg-white shadow-card-soft">
          <div className="flex items-center gap-1 border-b border-ink-900/[0.06] p-2">
            {(history.length > 0 || selected) && (
              <button onClick={goBack} title={history.length > 0 ? 'Back to the previous concept' : 'Exit the focused view'}
                className="inline-flex items-center gap-1 rounded-lg px-2 py-1.5 text-[11.5px] font-semibold text-brand-600 hover:bg-brand-500/10">
                <ArrowLeft size={13} /> {history.length > 0 ? 'Back' : 'Show all'}
              </button>
            )}
            <ModeBtn active={mode === 'concept'} onClick={() => setMode('concept')} icon={<FileCode2 size={13} />}>Concept</ModeBtn>
            <ModeBtn active={mode === 'index'} onClick={() => setMode('index')} icon={<FileText size={13} />}>index.md</ModeBtn>
            <ModeBtn active={mode === 'log'} onClick={() => setMode('log')} icon={<ScrollText size={13} />}>log.md</ModeBtn>
          </div>
          <div className="flex-1 overflow-y-auto">
            {mode === 'index' && <FileText2 bundleId={bundleId} kind="index" onLink={openConcept} />}
            {mode === 'log' && <FileText2 bundleId={bundleId} kind="log" onLink={openConcept} />}
            {mode === 'concept' && (selected && idByPath.get(selected) ? (
              <ConceptView conceptId={idByPath.get(selected)!} onLink={openConcept} />
            ) : (
              <Empty icon={<Network size={26} />} text={selected ? 'Unwritten stub node — no file yet.' : 'Click a node to open its context file.'} />
            ))}
          </div>
        </aside>
      </div>
    </div>
  )
}

function ModeBtn({ active, onClick, icon, children }: { active: boolean; onClick: () => void; icon: any; children: any }) {
  return (
    <button onClick={onClick} className={clsx('inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[11.5px] font-semibold transition-colors',
      active ? 'bg-ink-900 text-white' : 'text-ink-500 hover:bg-paper-100')}>{icon}{children}</button>
  )
}

function ConceptView({ conceptId, onLink }: { conceptId: number; onLink: (p: string) => void }) {
  const persona = useSession((s) => s.persona)
  const c = useAsync<any>(() => apiGet(`/concepts/${conceptId}`), [conceptId, persona.email])
  if (c.loading || !c.data) return <Empty text="loading…" />
  const d = c.data
  return (
    <div className="p-5">
      <div className="flex items-center gap-2">
        <span className="h-3 w-3 rounded-full" style={{ background: TYPE_COLOR[d.type] ?? '#697079' }} />
        <h3 className="font-serif text-[18px] font-semibold text-ink-900">{d.title}</h3>
      </div>
      <div className="mt-1 font-mono text-[10.5px] text-ink-400">{d.path}</div>

      {/* frontmatter card */}
      <div className="mt-3 space-y-1.5 rounded-xl border border-ink-900/[0.08] bg-paper-50 p-3 font-mono text-[11px]">
        {[['type', d.type], ['status', d.status], ['sensitivity', d.sensitivity], ['owner', d.owner], ['version', d.version], ['domain', d.domain]].map(([k, v]) => v ? (
          <div key={k} className="flex gap-2"><span className="w-20 shrink-0 text-ink-400">{k}:</span><span className="text-ink-700">{String(v)}</span></div>
        ) : null)}
        <div className="flex gap-2"><span className="w-20 shrink-0 text-ink-400">verified:</span><span className={d.verified ? 'text-ok' : 'text-warn'}>{String(!!d.verified)}</span></div>
        {(d.tags ?? []).length > 0 && <div className="flex flex-wrap gap-1 pt-1">{d.tags.map((t: string) => <span key={t} className="rounded bg-ink-900/[0.06] px-1.5 py-0.5 text-[10px] text-ink-500">#{t}</span>)}</div>}
      </div>

      <div className="mt-2 flex flex-wrap gap-1.5">
        <Badge tone={d.status === 'approved' || d.status === 'published' ? 'ok' : d.status === 'in_review' ? 'warn' : 'muted'}>{d.status}</Badge>
        {d.sensitivity && <span className="inline-flex items-center rounded-md px-2 py-1 text-[11px] font-semibold" style={{ background: `${SENS_TONE[d.sensitivity] ?? '#697079'}16`, color: SENS_TONE[d.sensitivity] ?? '#697079' }}>{d.sensitivity}</span>}
      </div>

      {/* rendered body */}
      <div className="mt-4 border-t border-ink-900/[0.06] pt-3">
        <MarkdownView body={d.body} onLink={onLink} />
      </div>

      {/* links */}
      {d.links && (d.links.inbound?.length > 0) && (
        <div className="mt-3 border-t border-ink-900/[0.06] pt-3">
          <div className="text-[10.5px] font-semibold uppercase tracking-[0.12em] text-ink-400">Linked from ({d.links.inbound.length})</div>
          {d.links.inbound.map((l: any, i: number) => (
            <button key={i} onClick={() => l.source && onLink(l.source)} className="block truncate text-left text-[12px] text-brand-600 hover:underline">{l.source}</button>
          ))}
        </div>
      )}
    </div>
  )
}

function FileText2({ bundleId, kind, onLink }: { bundleId: number | null; kind: 'index' | 'log'; onLink: (p: string) => void }) {
  const persona = useSession((s) => s.persona)
  const t = useAsync<string>(() => (bundleId ? apiText(`/bundles/${bundleId}/${kind}`) : Promise.resolve('')), [bundleId, kind, persona.email])
  if (t.loading) return <Empty text="loading…" />
  return <div className="p-5"><MarkdownView body={t.data ?? ''} onLink={onLink} /></div>
}
