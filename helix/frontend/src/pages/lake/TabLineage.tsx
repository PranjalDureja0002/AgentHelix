import { useMemo, useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import {
  Columns3,
  Database,
  FileText,
  GitBranch,
  KeyRound,
  Link2,
  Ruler,
  Share2,
  ShieldAlert,
  Table2,
} from 'lucide-react'

import { BrandMark, ObjectMark, resolveBrand } from '../../components/BrandMark'
import { api, useApi } from '../../lib/api'
import { Badge, Chip, ErrorNote, Loading, Section, Segmented, TONE, INK, cx } from '../../components/ui'
import { Canvas, layeredLayout, NODE_W, type CanvasEdge, type CanvasNode } from '../../components/canvas/Canvas'

/**
 * Lineage and the ER view.
 *
 * **Two questions, one canvas, and they are deliberately not merged.**
 *
 * · *Lineage* — where did this come from and what breaks if I change it. Drawn
 *   from the grounding and derivation families, because those are the edges
 *   along which data actually moves.
 * · *ER* — how do these tables relate. Drawn from the sources' own **declared
 *   foreign keys**, plus join rules a human settled at MEDIATE.
 *
 * A single "relationships" view that mixed them would put *"this metric is
 * governed by that policy"* on the same arrow as *"this column references that
 * primary key"*, and a data engineer reading it could not tell which arrows
 * they are allowed to join on.
 *
 * **Provenance is drawn, not footnoted.** A declared foreign key is solid; a
 * relationship the platform inferred and nobody confirmed is dashed. A lineage
 * diagram that presents a hypothesis as a fact is worse than none, because
 * people plan migrations from it.
 */

type Ctx = { lakeId: string; productId?: string }

/**
 * Which provider a node belongs to, from the connectors bound to this lake.
 *
 * The namespace is derived from the connection NAME, so it is the only thing
 * on a node that can be matched back to a source system — and only where the
 * name happens to contain the product. Guessing beyond that would put a
 * MongoDB leaf on a Postgres table, which is worse than no mark at all.
 */
function brandOf(node: any): string | null {
  const hay = `${node.namespace ?? ''} ${node.path ?? ''}`.toLowerCase()
  for (const key of ['postgres', 'mysql', 'mongodb', 'snowflake', 'databricks',
                     'bigquery', 'redshift', 'oracle', 'sqlserver', 's3',
                     'kafka', 'redis', 'elasticsearch', 'sap', 'salesforce',
                     'workday', 'servicenow']) {
    if (hay.includes(key) && resolveBrand(key)) return key
  }
  return null
}

const TYPE_ICON: Record<string, typeof Table2> = {
  'Source Table': Table2,
  Entity: Share2,
  Metric: Ruler,
  Document: FileText,
}

const PROVENANCE: Record<string, { label: string; color: string; dashed: boolean; why: string }> = {
  declared: {
    label: 'Declared',
    color: INK[500],
    dashed: false,
    why: 'The source itself says so — a foreign key in its own schema.',
  },
  settled: {
    label: 'Settled by a human',
    color: TONE.brand,
    dashed: false,
    why: 'Decided during mediation. Stronger than the DDL, because a person weighed it.',
  },
  inferred: {
    label: 'Inferred, unconfirmed',
    color: TONE.warn,
    dashed: true,
    why: 'The platform proposed it and nobody has confirmed it. Do not plan a migration on this.',
  },
}

export default function TabLineage() {
  const { lakeId, productId } = useOutletContext<Ctx>()
  const [mode, setMode] = useState<'er' | 'lineage'>('er')
  const [root, setRoot] = useState<string | null>(null)
  const [selected, setSelected] = useState<string | null>(null)
  const [openCols, setOpenCols] = useState<Set<string>>(new Set())

  const { data, error, loading } = useApi<any>(
    () => api.lineage(lakeId, { mode, product_id: productId, root_id: root ?? undefined }),
    [lakeId, mode, productId, root],
  )

  const nodes: any[] = data?.nodes ?? []
  const edges: any[] = data?.edges ?? []

  // Only draw what is connected, plus the root. A canvas showing eighty
  // unconnected cards is a list with extra steps — and it buries the seven
  // relationships that are the entire reason to open this screen.
  const connected = useMemo(() => {
    const touched = new Set<string>()
    edges.forEach((e: any) => {
      touched.add(e.from)
      touched.add(e.to)
    })
    if (root) touched.add(root)
    return nodes.filter((n: any) => touched.has(n.id))
  }, [nodes, edges, root])

  const layout = useMemo(
    () =>
      layeredLayout(
        connected.map((n: any) => n.id),
        edges.map((e: any) => ({ from: e.from, to: e.to })),
        { nodeH: 92, gapX: 132, gapY: 34 },
      ),
    [connected, edges],
  )

  const canvasNodes: CanvasNode[] = useMemo(
    () =>
      connected.map((n: any) => {
        const p = layout.get(n.id) ?? { x: 0, y: 0 }
        const Icon = TYPE_ICON[n.node_type] ?? Database
        const showCols = openCols.has(n.id)
        // Column names taking part in a join, so the expanded list can mark
        // them — the whole reason to expand a table is to find the join key.
        const joinCols = new Set<string>()
        edges.forEach((e: any) => {
          ;(e.columns ?? []).forEach((c: any) => {
            if (e.from === n.id) joinCols.add(c.from)
            if (e.to === n.id) joinCols.add(c.to)
          })
        })

        return {
          id: n.id,
          x: p.x,
          y: p.y,
          w: NODE_W,
          h: 92,
          expandLeft: n.more_upstream || undefined,
          expandRight: n.more_downstream || undefined,
          onExpand: () => setRoot(n.id),
          render: () => (
            <div>
              <div className="flex items-center gap-1.5">
                {/* The SOURCE SYSTEM's mark where we know it, our own type
                    glyph where we do not. On a lineage diagram spanning three
                    systems, which system a table belongs to is the first thing
                    a reader needs and the slowest thing to read from a path. */}
                {brandOf(n) ? (
                  <BrandMark kind={brandOf(n)} size={14} variant="bare" label="" />
                ) : (
                  <ObjectMark kind={n.node_type} size={13} variant="bare" label="" />
                )}
                <span className="canvas-eyebrow">{n.node_type}</span>
                {n.sensitivity === 'confidential' || n.sensitivity === 'pii' ? (
                  <ShieldAlert
                    size={11}
                    className="ml-auto shrink-0"
                    style={{ color: TONE.warn }}
                  />
                ) : null}
              </div>
              <div className="mt-1 truncate text-[12.5px] font-semibold text-ink-900">
                {n.title}
              </div>
              <div className="truncate text-[10.5px] text-ink-400">{n.namespace}</div>

              {n.columns?.length > 0 && (
                <div
                  role="button"
                  tabIndex={0}
                  onClick={(ev) => {
                    ev.stopPropagation()
                    setOpenCols((s) => {
                      const next = new Set(s)
                      next.has(n.id) ? next.delete(n.id) : next.add(n.id)
                      return next
                    })
                  }}
                  onKeyDown={(ev) => {
                    if (ev.key === 'Enter' || ev.key === ' ') {
                      ev.preventDefault()
                      ev.stopPropagation()
                      setOpenCols((s) => {
                        const next = new Set(s)
                        next.has(n.id) ? next.delete(n.id) : next.add(n.id)
                        return next
                      })
                    }
                  }}
                  className="mt-1.5 inline-flex items-center gap-1 text-[10.5px] font-medium text-[#B03E02]"
                >
                  <Columns3 size={10} />
                  {showCols ? 'hide columns' : `${n.columns.length} columns`}
                </div>
              )}
            </div>
          ),
        }
      }),
    [connected, layout, openCols, edges],
  )

  // The expanded column list renders as its own overlay beneath the card, so
  // the layout does not reflow every time somebody peeks at a schema.
  const columnPanels = useMemo(
    () =>
      connected
        .filter((n: any) => openCols.has(n.id))
        .map((n: any) => {
          const p = layout.get(n.id) ?? { x: 0, y: 0 }
          const joinCols = new Set<string>()
          edges.forEach((e: any) => {
            ;(e.columns ?? []).forEach((c: any) => {
              if (e.from === n.id) joinCols.add(c.from)
              if (e.to === n.id) joinCols.add(c.to)
            })
          })
          return { node: n, pos: p, joinCols }
        }),
    [connected, openCols, layout, edges],
  )

  const canvasEdges: CanvasEdge[] = edges.map((e: any) => {
    const meta = PROVENANCE[e.provenance] ?? PROVENANCE.declared
    return {
      id: e.id,
      from: e.from,
      to: e.to,
      label: e.label ?? e.edge_type,
      color: meta.color,
      dashed: meta.dashed,
    }
  })

  const sel = selected ? nodes.find((n: any) => n.id === selected) : null
  const counts = edges.reduce((acc: Record<string, number>, e: any) => {
    acc[e.provenance] = (acc[e.provenance] ?? 0) + 1
    return acc
  }, {})

  return (
    <div className="space-y-4">
      <Section
        title={mode === 'er' ? 'How these tables relate' : 'Where this came from'}
        icon={mode === 'er' ? <Link2 size={15} /> : <GitBranch size={15} />}
        sub={
          mode === 'er'
            ? "Read from each source's own declared foreign keys, plus the join rules a human settled at MEDIATE. Nothing here is a stored copy — it is derived when you open it, so it cannot go stale."
            : 'The grounding and derivation edges — the paths along which data actually moves. Governance and measurement edges live on the Graph, because nothing flows along them.'
        }
        right={
          <div className="flex items-center gap-2">
            {root && (
              <button
                type="button"
                onClick={() => setRoot(null)}
                className="rounded-lg border border-ink-900/[0.14] px-2.5 py-1 text-[11.5px] text-ink-600 transition hover:border-brand-500 hover:text-brand-600"
              >
                Show everything
              </button>
            )}
            <Segmented
              size="sm"
              value={mode}
              onChange={(v: any) => {
                setMode(v)
                setRoot(null)
              }}
              options={[
                { value: 'er', label: 'ER', title: 'Foreign keys and settled joins' },
                { value: 'lineage', label: 'Lineage', title: 'What feeds what' },
              ]}
            />
          </div>
        }
      >
        {error && <ErrorNote error={error} />}
        {loading && <Loading />}

        {data && (
          <>
            <div className="relative">
              <Canvas
                nodes={canvasNodes}
                edges={canvasEdges}
                selected={selected}
                onSelect={setSelected}
                height={560}
                empty={
                  <div className="max-w-[46ch] text-center">
                    <div className="text-[13px] font-semibold text-ink-800">
                      {mode === 'er'
                        ? 'No relationships between these tables'
                        : 'Nothing feeds anything here yet'}
                    </div>
                    <p className="mt-1.5 text-[11.5px] leading-relaxed text-ink-500">
                      {mode === 'er'
                        ? 'The sources declare no foreign keys between the tables in scope, and no join rule has been settled. That is a real finding about the estate, not an empty screen — sources that declare nothing are exactly the ones a reconciliation pass has to measure.'
                        : 'Grounding edges appear once entities are authored above the source tables. Run a compile, or author an Entity in Atlas and ground it.'}
                    </p>
                  </div>
                }
                toolbar={
                  <div className="flex flex-wrap items-center gap-1.5 rounded-xl border border-ink-900/[0.08] bg-paper/95 px-2.5 py-1.5 backdrop-blur">
                    {Object.entries(PROVENANCE).map(([k, v]) => (
                      <span
                        key={k}
                        title={v.why}
                        className={cx(
                          'inline-flex items-center gap-1.5 rounded-md px-1.5 py-0.5 text-[10.5px]',
                          counts[k] ? 'text-ink-600' : 'text-ink-300',
                        )}
                      >
                        <svg width="18" height="6" aria-hidden>
                          <line
                            x1="0"
                            y1="3"
                            x2="18"
                            y2="3"
                            stroke={counts[k] ? v.color : INK[300]}
                            strokeWidth="1.8"
                            strokeDasharray={v.dashed ? '4 3' : undefined}
                          />
                        </svg>
                        {v.label}
                        {counts[k] ? ` · ${counts[k]}` : ''}
                      </span>
                    ))}
                  </div>
                }
              />

              {/* Column lists, positioned against the canvas transform is not
                  possible from outside it — so they render inside the card
                  instead when open. Kept here as a summary strip so an
                  expanded schema is readable without zooming. */}
              {columnPanels.length > 0 && (
                <div className="mt-3 grid gap-3 md:grid-cols-2 lg:grid-cols-3">
                  {columnPanels.map(({ node, joinCols }) => (
                    <div
                      key={node.id}
                      className="overflow-hidden rounded-xl border border-ink-900/[0.08] bg-paper"
                    >
                      <div className="flex items-center gap-2 border-b border-ink-900/[0.06] px-3 py-2">
                        <Table2 size={12} className="text-ink-400" />
                        <span className="text-[12px] font-semibold text-ink-800">
                          {node.title}
                        </span>
                        <span className="ml-auto text-[10.5px] text-ink-400">
                          {node.columns.length} columns
                        </span>
                      </div>
                      <div className="max-h-56 overflow-y-auto">
                        {node.columns.map((c: any) => (
                          <div
                            key={c.name}
                            className={cx(
                              'canvas-col',
                              joinCols.has(c.name) && 'canvas-col--linked',
                            )}
                          >
                            {c.primary_key ? (
                              <KeyRound size={10} className="shrink-0 text-[#B26A00]" />
                            ) : joinCols.has(c.name) ? (
                              <Link2 size={10} className="shrink-0 text-[#B03E02]" />
                            ) : (
                              <span className="w-2.5" />
                            )}
                            <span className="font-mono text-ink-700">{c.name}</span>
                            <span className="ml-auto text-[10px] text-ink-400">{c.type}</span>
                            {!c.nullable && (
                              <span className="text-[9.5px] uppercase text-ink-300">req</span>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="mt-3 flex flex-wrap items-center gap-3 text-[11.5px] text-ink-500">
              <Chip variant="hollow">{connected.length} drawn</Chip>
              <Chip variant="hollow">{edges.length} relationships</Chip>
              {nodes.length > connected.length && (
                <span>
                  {nodes.length - connected.length} asset(s) have no relationship in this
                  view and are not drawn — that is a finding, not a filter.
                </span>
              )}
              {data.truncated && <Badge tone="warn">Capped at {data.cap}</Badge>}
            </div>
          </>
        )}
      </Section>

      {sel && (
        <Section title={sel.title} icon={<Table2 size={15} />} sub={sel.path}>
          <div className="flex flex-wrap items-center gap-2">
            <Chip variant="hollow">{sel.node_type}</Chip>
            {sel.namespace && <Chip variant="hollow">{sel.namespace}</Chip>}
            {sel.sensitivity && <Badge tone={sel.sensitivity === 'confidential' || sel.sensitivity === 'pii' ? 'warn' : 'muted'}>{sel.sensitivity}</Badge>}
            {sel.certification && <Badge tone={sel.certification === 'certified' ? 'ok' : 'muted'}>{sel.certification}</Badge>}
            <button
              type="button"
              onClick={() => setRoot(sel.id)}
              className="ml-auto rounded-lg border border-ink-900/[0.14] px-3 py-1.5 text-[12px] text-ink-700 transition hover:border-brand-500 hover:text-brand-600"
            >
              Focus on this
            </button>
          </div>
        </Section>
      )}
    </div>
  )
}
