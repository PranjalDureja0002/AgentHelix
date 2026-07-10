import { useEffect, useMemo, useRef, useState, type MouseEvent, type ReactNode, type WheelEvent } from 'react'
import { Minus, Plus, RotateCcw, X } from 'lucide-react'

export type GNode = {
  path: string
  title: string
  type: string
  description?: string | null
  tags?: string[]
  status?: string
  sensitivity?: string | null
  verified?: boolean
  is_stub?: boolean
}
export type GEdge = { source: string; target: string; text?: string; stub?: boolean }

export const TYPE_COLOR: Record<string, string> = {
  'Source Table': '#1d84d6',
  'Source View': '#3ba7f0',
  Metric: '#2f6dff',
  Entity: '#1aa251',
  'Glossary Term': '#7c5cdb',
  'Business Rule': '#c77b08',
  'Anti-Pattern': '#e23b3b',
  Document: '#0f766e',
  Playbook: '#9b7bf0',
  'Decision Record': '#14171c',
  Reference: '#6366f1',
  Stub: '#bdc2c9',
  Concept: '#697079',
}

const W = 1200
const H = 780

type Pt = { x: number; y: number }

function finalLayout(nodes: GNode[], edges: GEdge[]): Map<string, Pt> {
  const n = nodes.length
  if (!n) return new Map()
  const R = Math.min(W, H) * 0.4
  const P = nodes.map((_, i) => {
    const a = (i / n) * Math.PI * 2
    return { x: W / 2 + Math.cos(a) * R, y: H / 2 + Math.sin(a) * R, vx: 0, vy: 0 }
  })
  const idx = new Map(nodes.map((nd, i) => [nd.path, i]))
  const E = edges.map((e) => [idx.get(e.source), idx.get(e.target)] as [number | undefined, number | undefined])
    .filter((e): e is [number, number] => e[0] != null && e[1] != null)
  const deg = new Array(n).fill(0)
  E.forEach(([a, b]) => { deg[a]++; deg[b]++ })
  for (let it = 0; it < 360; it++) {
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
      let dx = P[i].x - P[j].x, dy = P[i].y - P[j].y
      const d2 = dx * dx + dy * dy + 0.01, d = Math.sqrt(d2), f = 3400 / d2
      const fx = (f * dx) / d, fy = (f * dy) / d
      P[i].vx += fx; P[i].vy += fy; P[j].vx -= fx; P[j].vy -= fy
    }
    for (const [a, b] of E) {
      const dx = P[b].x - P[a].x, dy = P[b].y - P[a].y, d = Math.sqrt(dx * dx + dy * dy) || 1
      const f = 0.018 * (d - 96), fx = (f * dx) / d, fy = (f * dy) / d
      P[a].vx += fx; P[a].vy += fy; P[b].vx -= fx; P[b].vy -= fy
    }
    for (let i = 0; i < n; i++) {
      P[i].vx += (W / 2 - P[i].x) * 0.014; P[i].vy += (H / 2 - P[i].y) * 0.014
      P[i].vx *= 0.85; P[i].vy *= 0.85
      P[i].x += P[i].vx; P[i].y += P[i].vy
    }
  }
  return new Map(nodes.map((nd, i) => [nd.path, { x: P[i].x, y: P[i].y }]))
}

export function OKFGraph({
  nodes, edges, selected, onSelect, onOpen, focusTypes, onClearFocus,
}: {
  nodes: GNode[]
  edges: GEdge[]
  selected: string | null
  onSelect: (path: string) => void
  onOpen?: (path: string) => void
  focusTypes?: Set<string>
  onClearFocus?: () => void
}) {
  const target = useMemo(() => finalLayout(nodes, edges), [nodes, edges])
  const [pos, setPos] = useState<Map<string, Pt>>(new Map())
  const [view, setView] = useState({ x: 0, y: 0, k: 1 })
  const [hover, setHover] = useState<string | null>(null)
  const [focusPath, setFocusPath] = useState<string | null>(null)
  const svgRef = useRef<SVGSVGElement>(null)
  const drag = useRef<null | { path?: string; sx: number; sy: number; ox: number; oy: number; moved?: boolean }>(null)

  const degree = useMemo(() => {
    const d: Record<string, number> = {}
    edges.forEach((e) => { d[e.source] = (d[e.source] || 0) + 1; d[e.target] = (d[e.target] || 0) + 1 })
    return d
  }, [edges])

  // animated entrance: ease from circle → final layout
  useEffect(() => {
    if (!nodes.length) return
    const n = nodes.length
    const start = new Map(nodes.map((nd, i) => {
      const a = (i / n) * Math.PI * 2, r = Math.min(W, H) * 0.12
      return [nd.path, { x: W / 2 + Math.cos(a) * r, y: H / 2 + Math.sin(a) * r }]
    }))
    let t0 = 0, raf = 0
    const dur = 1100
    const tick = (ts: number) => {
      if (!t0) t0 = ts
      const p = Math.min(1, (ts - t0) / dur)
      const e = 1 - Math.pow(1 - p, 3)
      const m = new Map<string, Pt>()
      nodes.forEach((nd) => {
        const s = start.get(nd.path)!, f = target.get(nd.path)!
        m.set(nd.path, { x: s.x + (f.x - s.x) * e, y: s.y + (f.y - s.y) * e })
      })
      setPos(m)
      if (p < 1) raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    setView({ x: 0, y: 0, k: 1 })
    return () => cancelAnimationFrame(raf)
  }, [target, nodes])

  const neighbors = useMemo(() => {
    const anchor = focusPath ?? selected
    const s = new Set<string>()
    if (anchor) { s.add(anchor); edges.forEach((e) => { if (e.source === anchor) s.add(e.target); if (e.target === anchor) s.add(e.source) }) }
    return s
  }, [focusPath, selected, edges])

  const typeByPath = useMemo(() => new Map(nodes.map((n) => [n.path, n.type])), [nodes])
  const hasTypeFocus = !!focusTypes && focusTypes.size > 0

  // a type filter and a double-click node focus are mutually exclusive
  useEffect(() => { if (hasTypeFocus) setFocusPath(null) }, [focusTypes, hasTypeFocus])

  // Ego layout: when a node is focused, recenter it and ring its neighbors —
  // even a hub like Employee reads cleanly instead of a fan of long lines.
  const anchorNode = focusPath ?? selected
  const egoPos = useMemo(() => {
    if (!anchorNode || !pos.size || !pos.has(anchorNode)) return null
    const nbrs = [...neighbors].filter((p) => p !== anchorNode && pos.has(p))
    if (!nbrs.length) return null
    const m = new Map<string, Pt>()
    m.set(anchorNode, { x: W / 2, y: H / 2 })
    const R = Math.min(W, H) * 0.37
    const twoRing = nbrs.length > 16
    nbrs.forEach((p, i) => {
      const ang = (i / nbrs.length) * Math.PI * 2 - Math.PI / 2
      const ring = twoRing && i % 2 === 1 ? R * 0.58 : R
      m.set(p, { x: W / 2 + Math.cos(ang) * ring, y: H / 2 + Math.sin(ang) * ring })
    })
    return m
  }, [anchorNode, neighbors, pos])

  // center the ego view when a node is focused
  useEffect(() => { if (anchorNode) setView({ x: 0, y: 0, k: 1 }) }, [anchorNode])

  function svgPoint(e: { clientX: number; clientY: number }): Pt {
    const svg = svgRef.current!
    const ctm = svg.getScreenCTM()!
    return { x: (e.clientX - ctm.e) / ctm.a, y: (e.clientY - ctm.f) / ctm.d }
  }
  function onWheel(e: WheelEvent) {
    e.preventDefault()
    const s = svgPoint(e)
    const k1 = Math.max(0.35, Math.min(3.5, view.k * (e.deltaY < 0 ? 1.12 : 0.89)))
    const gx = (s.x - view.x) / view.k, gy = (s.y - view.y) / view.k
    setView({ k: k1, x: s.x - gx * k1, y: s.y - gy * k1 })
  }
  function down(e: MouseEvent, path?: string) {
    const s = svgPoint(e)
    if (path) { const p = pos.get(path)!; drag.current = { path, sx: s.x, sy: s.y, ox: p.x, oy: p.y } }
    else drag.current = { sx: s.x, sy: s.y, ox: view.x, oy: view.y }
  }
  function move(e: MouseEvent) {
    const d = drag.current
    if (!d) return
    const s = svgPoint(e)
    if (Math.abs(s.x - d.sx) + Math.abs(s.y - d.sy) > 2) d.moved = true
    if (d.path) {
      const m = new Map(pos)
      m.set(d.path, { x: d.ox + (s.x - d.sx) / view.k, y: d.oy + (s.y - d.sy) / view.k })
      setPos(m)
    } else {
      setView({ ...view, x: d.ox + (s.x - d.sx), y: d.oy + (s.y - d.sy) })
    }
  }
  function up() { drag.current = null }
  function zoom(f: number) { setView((v) => ({ ...v, k: Math.max(0.35, Math.min(3.5, v.k * f)) })) }
  function reset() { setView({ x: 0, y: 0, k: 1 }); setFocusPath(null); onClearFocus?.() }

  const types = useMemo(() => Array.from(new Set(nodes.map((n) => n.type))), [nodes])

  return (
    <div className="relative h-full w-full">
      <svg
        ref={svgRef}
        viewBox={`0 0 ${W} ${H}`}
        className="h-full w-full touch-none"
        style={{ cursor: drag.current?.path ? 'grabbing' : 'grab' }}
        onWheel={onWheel}
        onMouseDown={(e) => down(e)}
        onMouseMove={move}
        onMouseUp={up}
        onMouseLeave={up}
      >
        <defs>
          <radialGradient id="okf-bg" cx="50%" cy="42%" r="75%">
            <stop offset="0%" stopColor="#ffffff" />
            <stop offset="100%" stopColor="#eef1f8" />
          </radialGradient>
          {types.map((t) => {
            const c = TYPE_COLOR[t] ?? TYPE_COLOR.Concept
            return (
              <radialGradient key={t} id={`okf-${cssId(t)}`} cx="35%" cy="30%" r="80%">
                <stop offset="0%" stopColor={lighten(c, 0.55)} />
                <stop offset="100%" stopColor={c} />
              </radialGradient>
            )
          })}
          <filter id="okf-glow" x="-60%" y="-60%" width="220%" height="220%">
            <feGaussianBlur stdDeviation="5" result="b" />
            <feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge>
          </filter>
        </defs>

        <rect x={0} y={0} width={W} height={H} fill="url(#okf-bg)" onMouseDown={(e) => down(e)} />

        <g transform={`translate(${view.x},${view.y}) scale(${view.k})`}>
          {edges.map((e, i) => {
            const a = egoPos ? egoPos.get(e.source) : pos.get(e.source)
            const b = egoPos ? egoPos.get(e.target) : pos.get(e.target)
            if (!a || !b) return null  // in ego view, only neighborhood edges have positions
            const anchor = focusPath ?? selected ?? hover
            const on = anchor && (e.source === anchor || e.target === anchor)
            const typeOn = !hasTypeFocus || focusTypes!.has(typeByPath.get(e.source) || '') || focusTypes!.has(typeByPath.get(e.target) || '')
            // a selected/hovered node's edges win over the type filter
            const dim = anchor ? !on : !typeOn
            const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2 - dist(a, b) * 0.12
            return (
              <path key={i} d={`M${a.x},${a.y} Q${mx},${my} ${b.x},${b.y}`} fill="none"
                stroke={on ? '#2f6dff' : '#5b6472'} strokeOpacity={dim ? 0.04 : on ? 0.55 : 0.13}
                strokeWidth={on ? 1.8 / view.k : 1 / view.k} strokeDasharray={e.stub ? '4 4' : undefined} />
            )
          })}
          {nodes.map((nd) => {
            const p = egoPos ? egoPos.get(nd.path) : pos.get(nd.path)
            if (!p) return null  // in ego view, only the neighborhood is drawn
            const anchor = focusPath ?? selected
            const isSel = selected === nd.path
            const isHover = hover === nd.path
            const typeDim = hasTypeFocus && !focusTypes!.has(nd.type)
            // selecting/focusing a node reveals its FULL neighborhood, overriding the type filter
            const dim = anchor ? !neighbors.has(nd.path) : typeDim
            const r = (nd.is_stub ? 6 : 8 + Math.min(8, (degree[nd.path] || 0) * 0.7))
            // disambiguate: physical tables show their technical name, business entities the pretty name
            const isTable = nd.type === 'Source Table' || nd.type === 'Source View'
            const label = isTable ? (nd.path.split('/').pop() || nd.title || '').replace(/\.md$/, '') : (nd.title || '')
            return (
              <g key={nd.path} transform={`translate(${p.x},${p.y})`} opacity={dim ? (anchor ? 0.18 : 0.1) : 1}
                style={{ cursor: 'pointer' }}
                onMouseEnter={() => setHover(nd.path)} onMouseLeave={() => setHover((h) => (h === nd.path ? null : h))}
                onMouseDown={(e) => { e.stopPropagation(); if (!egoPos) down(e, nd.path) }}
                onClick={(e) => { e.stopPropagation(); if (!drag.current?.moved) onSelect(nd.path) }}
                onDoubleClick={(e) => { e.stopPropagation(); setFocusPath((f) => (f === nd.path ? null : nd.path)); onOpen?.(nd.path) }}
              >
                {(isSel || isHover) && <circle r={r + 6} fill={TYPE_COLOR[nd.type] ?? '#697079'} opacity={0.18} filter="url(#okf-glow)" />}
                <circle r={isSel ? r + 2 : r} fill={nd.is_stub ? '#ffffff' : `url(#okf-${cssId(nd.type)})`}
                  stroke={isSel ? '#14171c' : '#ffffff'} strokeWidth={(isSel ? 2.4 : 1.6) / 1}
                  strokeDasharray={nd.is_stub ? '2 2' : undefined} />
                {(isSel || isHover || (!dim && (hasTypeFocus || anchor)) || (degree[nd.path] || 0) >= 5 || view.k > 1.5) && (
                  <text y={r + 13} textAnchor="middle" fontSize={isSel ? 12 : 10.5} fontWeight={isSel ? 700 : 500}
                    fill="#2a2f37" style={{ pointerEvents: 'none', paintOrder: 'stroke', stroke: '#ffffff', strokeWidth: 3 }}>
                    {label.length > 26 ? label.slice(0, 25) + '…' : label}
                  </text>
                )}
              </g>
            )
          })}
        </g>
      </svg>

      {/* zoom controls */}
      <div className="absolute bottom-3 right-3 flex flex-col gap-1 rounded-xl border border-ink-900/[0.08] bg-white/90 p-1 shadow-card-soft backdrop-blur">
        <Ctrl onClick={() => zoom(1.2)}><Plus size={15} /></Ctrl>
        <Ctrl onClick={() => zoom(0.83)}><Minus size={15} /></Ctrl>
        <Ctrl onClick={reset}><RotateCcw size={14} /></Ctrl>
      </div>
      {anchorNode && (
        <button onClick={() => { setFocusPath(null); onClearFocus?.() }}
          className="absolute left-3 top-3 inline-flex items-center gap-1.5 rounded-lg border border-brand-500/30 bg-white/90 px-3 py-1.5 text-[11.5px] font-semibold text-brand-700 shadow-card-soft backdrop-blur hover:bg-brand-500/10">
          <X size={13} /> Exit focused view
        </button>
      )}
    </div>
  )
}

function Ctrl({ children, onClick }: { children: ReactNode; onClick: () => void }) {
  return <button onClick={onClick} className="grid h-8 w-8 place-items-center rounded-lg text-ink-600 hover:bg-paper-100">{children}</button>
}

function dist(a: Pt, b: Pt) { return Math.hypot(a.x - b.x, a.y - b.y) }
function cssId(t: string) { return t.replace(/[^a-z0-9]/gi, '') }
function lighten(hex: string, amt: number) {
  const h = hex.replace('#', '')
  const r = parseInt(h.slice(0, 2), 16), g = parseInt(h.slice(2, 4), 16), b = parseInt(h.slice(4, 6), 16)
  const mix = (c: number) => Math.round(c + (255 - c) * amt)
  return `rgb(${mix(r)},${mix(g)},${mix(b)})`
}
