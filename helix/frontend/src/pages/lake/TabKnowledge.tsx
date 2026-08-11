import { useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import {
  AlertTriangle,
  Blocks,
  CircleCheck,
  Download,
  FileCode2,
  Loader2,
  Play,
  ShieldCheck,
  TriangleAlert,
} from 'lucide-react'

import { API_BASE, api, useApi, type HelixError } from '../../lib/api'
import { Badge, Chip, ErrorNote, cx } from '../../components/ui'
import { GlassCard, GlassHeading, GlassStat } from '../../components/Glass'
import { OkfPanel } from './OkfPanel'

/**
 * Knowledge interchange — RDF out, SPARQL in, and the shapes that constrain both.
 *
 * An enterprise ontology team lives in Turtle and SPARQL. Telling them to learn
 * a REST API is how a platform gets rejected by the people it is for.
 *
 * **The fidelity note is on the screen, not in a footnote.** Concepts export
 * whole; edge *reasoning* does not — proposal state, confidence and the
 * inference rule behind an edge have no RDF equivalent. A customer who exports,
 * edits and re-imports without knowing that loses their entire review history,
 * and they will discover it during an audit rather than during the export.
 *
 * **SPARQL is read-only and says why.** The projection is built for the query
 * and discarded, so a write would mutate a graph that ceases to exist — a query
 * that silently does nothing is worse than one that refuses.
 */

type Ctx = { lakeId: string }

const SAMPLES: Array<{ label: string; query: string }> = [
  {
    label: 'Concepts grounded in a source',
    query: `PREFIX prov: <http://www.w3.org/ns/prov#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?concept ?source WHERE {
  ?c prov:wasDerivedFrom ?source ;
     rdfs:label ?concept .
} LIMIT 20`,
  },
  {
    label: 'Everything a Patient is part of',
    query: `PREFIX dct: <http://purl.org/dc/terms/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?child ?parent WHERE {
  ?a dct:isPartOf ?b .
  ?a rdfs:label ?child .
  ?b rdfs:label ?parent .
} LIMIT 20`,
  },
  {
    label: 'Uncertified concepts',
    query: `PREFIX helix: <https://helix.pwc.com/ns/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?label WHERE {
  ?c helix:certification "uncertified" ;
     rdfs:label ?label .
} LIMIT 20`,
  },
]

export default function TabKnowledge() {
  // Mounted on both scopes. Without a productId this projects the lake's
  // shared layer; with one, what that product actually resolves.
  const { lakeId, productId } = useOutletContext<Ctx & { productId?: string }>()
  const fidelity = useApi<any>(() => api.exportFidelity(lakeId, productId), [lakeId, productId])
  const shapes = useApi<any>(() => api.validateShapes(lakeId, false, productId), [lakeId, productId])

  const [query, setQuery] = useState(SAMPLES[0].query)
  const [rows, setRows] = useState<Array<Record<string, string>> | null>(null)
  const [meta, setMeta] = useState<{ count: number; projected_triples: number } | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<HelixError | null>(null)

  async function run() {
    setBusy(true)
    setError(null)
    try {
      const r = (await api.sparql(lakeId, { query }, productId)) as any
      setRows(r.rows ?? [])
      setMeta({ count: r.count ?? 0, projected_triples: r.projected_triples ?? 0 })
    } catch (e) {
      setError(e as HelixError)
      setRows(null)
    } finally {
      setBusy(false)
    }
  }

  const f = fidelity.data
  const s = shapes.data
  const columns = rows && rows.length ? Object.keys(rows[0]) : []

  return (
    <div className="space-y-6">
      {/* OKF first: it is the format the export IS, so its verdict frames
          everything below rather than trailing after it. */}
      <section>
        <OkfPanel lakeId={lakeId} productId={productId} />
      </section>

      {/* ---- export, with its limits stated up front ---- */}
      <section>
        <GlassHeading
          title="Take the graph with you"
          icon={<Download size={15} />}
          sub="Turtle, on demand. PostgreSQL stays the system of record — nothing here is synchronised, so nothing can drift."
          right={
            <a
              href={`${API_BASE}/lakes/${lakeId}/export.ttl${productId ? `?product_id=${productId}` : ''}`}
              className="btn-brand inline-flex rounded-lg px-3.5 py-1.5 text-[12px] font-semibold"
            >
              Download .ttl
            </a>
          }
        />

        {fidelity.error && <ErrorNote error={fidelity.error} />}
        {f && (
          <>
            <div className="grid gap-3 sm:grid-cols-3">
              <GlassStat label="Triples" value={f.triples.toLocaleString()} />
              <GlassStat label="Concepts" value={f.concepts} hint="export whole" />
              <GlassStat
                label="Relationships"
                value={f.edges}
                hint="reasoning does not survive"
                emphasis="soft"
              />
            </div>

            {/* The single most consequential thing on this screen. */}
            <GlassCard emphasis="strong" className="mt-3 p-4">
              <div className="flex items-start gap-2">
                <AlertTriangle size={15} className="mt-0.5 shrink-0 text-[#B03E02]" />
                <div>
                  <div className="text-[12.5px] font-semibold text-ink-800">
                    An export is a faithful snapshot of meaning and a lossy export of reasoning
                  </div>
                  <p className="mt-1 text-[11.5px] leading-relaxed text-ink-600">
                    RDF has no vocabulary for “a governance edge proposed by inference and not
                    yet accepted”. Re-importing this file will not restore what it drops:
                  </p>
                  <ul className="mt-1.5 space-y-0.5">
                    {(f.dropped_properties ?? []).map((d: string) => (
                      <li key={d} className="text-[11px] leading-snug text-ink-500">
                        · {d}
                      </li>
                    ))}
                  </ul>
                  {Object.keys(f.unmapped_edge_types ?? {}).length > 0 && (
                    <div className="mt-2 flex flex-wrap items-center gap-1.5">
                      <span className="text-[10.5px] uppercase tracking-wide text-ink-400">
                        kept a Helix predicate
                      </span>
                      {Object.entries(f.unmapped_edge_types as Record<string, number>).map(
                        ([k, n]) => (
                          <Chip key={k} variant="hollow">
                            {k} ×{n}
                          </Chip>
                        ),
                      )}
                    </div>
                  )}
                </div>
              </div>
            </GlassCard>
          </>
        )}
      </section>

      {/* ---- SPARQL ---- */}
      <section>
        <GlassHeading
          title="Ask in SPARQL"
          icon={<Play size={15} />}
          sub="Answered against a projection built for the query and thrown away afterwards. Read-only, because a write here would change a graph that no longer exists."
        />

        <div className="flex flex-wrap gap-1.5 pb-2">
          {SAMPLES.map((sample) => (
            <button
              key={sample.label}
              type="button"
              onClick={() => setQuery(sample.query)}
              className="rounded-md border border-ink-900/[0.10] px-2.5 py-1 text-[11px] text-ink-600 transition hover:border-brand-500 hover:text-brand-600"
            >
              {sample.label}
            </button>
          ))}
        </div>

        <textarea
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          rows={7}
          spellCheck={false}
          className="w-full rounded-lg border border-ink-900/[0.10] bg-paper p-3 font-mono text-[11.5px] leading-relaxed outline-none focus:border-brand-500"
        />

        <div className="mt-2 flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={run}
            disabled={busy}
            className="btn-brand rounded-lg px-3.5 py-1.5 text-[12px] font-semibold disabled:opacity-50"
          >
            {busy ? (
              <span className="flex items-center gap-2">
                <Loader2 size={12} className="animate-spin" /> Running…
              </span>
            ) : (
              'Run'
            )}
          </button>
          {meta && (
            <span className="text-[11px] text-ink-500">
              {meta.count} row{meta.count === 1 ? '' : 's'} over{' '}
              {meta.projected_triples.toLocaleString()} projected triples
            </span>
          )}
        </div>

        {error && (
          <div className="mt-2">
            <ErrorNote error={error} />
          </div>
        )}

        {rows && rows.length > 0 && (
          <div className="mt-3 overflow-x-auto rounded-lg border border-ink-900/[0.08]">
            <table className="w-full text-left text-[11.5px]">
              <thead className="bg-ink-900/[0.03] text-ink-500">
                <tr>
                  {columns.map((c) => (
                    <th key={c} className="px-3 py-2 font-medium">
                      {c}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((r, i) => (
                  <tr key={i} className="border-t border-ink-900/[0.06]">
                    {columns.map((c) => (
                      <td key={c} className="max-w-[28ch] truncate px-3 py-1.5 text-ink-700">
                        {r[c]}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {rows && rows.length === 0 && (
          <p className="mt-2 text-[12px] text-ink-500">
            No rows. The query is valid — nothing in this lake matches it.
          </p>
        )}
      </section>

      {/* ---- shapes ---- */}
      <section>
        <GlassHeading
          title="Shapes"
          icon={<Blocks size={15} />}
          sub="The constraints the editors enforce, written as SHACL so an ontology team can audit or extend them."
          right={
            <a
              href={`${API_BASE}/shapes.ttl`}
              className="inline-flex items-center gap-1.5 rounded-lg border border-ink-900/[0.14] px-3 py-1.5 text-[12px] font-medium text-ink-700 transition hover:border-brand-500 hover:text-brand-600"
            >
              <FileCode2 size={12} /> shapes.ttl
            </a>
          }
        />

        {shapes.error && <ErrorNote error={shapes.error} />}
        {s && (
          <>
            <div className="flex flex-wrap items-center gap-2 pb-2">
              {s.ok ? (
                <span className="flex items-center gap-1.5 text-[12px] text-ok">
                  <CircleCheck size={14} /> No blocking violations across{' '}
                  {s.concepts_checked} concepts
                </span>
              ) : (
                <span className="flex items-center gap-1.5 text-[12px] text-danger">
                  <TriangleAlert size={14} /> Blocking violations present
                </span>
              )}
              {Object.entries(s.counts ?? {}).map(([sev, n]) => (
                <Chip key={sev} variant="hollow">
                  {sev} ×{String(n)}
                </Chip>
              ))}
            </div>

            <div className="space-y-1.5">
              {(s.violations ?? []).slice(0, 12).map((v: any, i: number) => (
                <GlassCard key={i} className="p-3">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <Badge
                      tone={
                        v.severity === 'Violation'
                          ? 'danger'
                          : v.severity === 'Warning'
                            ? 'warn'
                            : 'muted'
                      }
                    >
                      {v.severity}
                    </Badge>
                    <span className="text-[12px] font-medium text-ink-800">
                      {v.concept_title}
                    </span>
                    <Chip variant="hollow">{v.node_type}</Chip>
                    <code className="text-[10.5px] text-ink-400">.{v.shape_path}</code>
                    {/* The tier is what determines consequence, so it is shown
                        beside the severity rather than left to be inferred. */}
                    <span
                      className={cx(
                        'ml-auto text-[10.5px]',
                        v.tier === 'tier1_blocking' ? 'text-danger' : 'text-ink-400',
                      )}
                    >
                      {v.tier === 'tier1_blocking'
                        ? 'blocks release'
                        : v.tier === 'tier2_scoring'
                          ? 'lowers the scorecard'
                          : 'raises a queue item'}
                    </span>
                  </div>
                  <p className="mt-1 text-[11.5px] leading-snug text-ink-600">{v.message}</p>
                </GlassCard>
              ))}
            </div>

            {(s.violations ?? []).length === 0 && (
              <div className="flex items-center gap-2 rounded-xl border border-ok/30 bg-ok/[0.06] p-3 text-[12px] text-ink-700">
                <ShieldCheck size={14} className="text-ok" />
                Every concept satisfies its node type's shape.
              </div>
            )}
          </>
        )}
      </section>
    </div>
  )
}
