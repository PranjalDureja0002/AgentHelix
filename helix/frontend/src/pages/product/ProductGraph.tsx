import { useMemo, useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import { Share2 } from 'lucide-react'
import { api, useApi } from '../../lib/api'
import { ErrorNote, Loading, Section } from '../../components/ui'
import { ConceptExplorer } from '../../components/canvas/ConceptExplorer'
import { ConceptDrawer } from '../lake/TabGraph'

/**
 * The product's graph — **the resolved overlay**, not the whole lake.
 *
 * This used to be 190 lines of bare SVG: a fixed radial scatter of dots with
 * labels, no zoom, no search, no way to walk an edge. A fifteen-concept product
 * rendered as fifteen dots you could look at and do nothing with, which is a
 * picture of a graph rather than a graph.
 *
 * It now uses the same `ConceptExplorer` the lake does, so there is one
 * renderer to improve rather than three that drift. What stays product-specific
 * is the *layer* distinction: owned concepts carry a filled dot, inherited ones
 * do not, and `Own layer only` answers the question you open this tab to ask —
 * does this product have meaning of its own, or is it a selector over the lake?
 */
export function ProductGraph() {
  const { productId, lakeId } = useOutletContext<any>()
  const { data, error, loading } = useApi<any>(() => api.productGraph(productId), [productId])
  const [selected, setSelected] = useState<string | null>(null)
  const [onlyOwn, setOnlyOwn] = useState(false)

  const allNodes: any[] = data?.nodes ?? []
  const allEdges: any[] = data?.edges ?? []

  const nodes = useMemo(
    () => (onlyOwn ? allNodes.filter((n) => n.layer === 'product') : allNodes),
    [allNodes, onlyOwn],
  )
  const visible = useMemo(() => new Set(nodes.map((n) => n.id)), [nodes])
  const edges = useMemo(
    () => allEdges.filter((e) => visible.has(e.from) && visible.has(e.to)),
    [allEdges, visible],
  )

  const selectedNode = nodes.find((n) => n.id === selected) ?? null

  return (
    <div className="space-y-5">
      <Section
        title="Product graph"
        icon={<Share2 size={15} />}
        sub="What this product actually resolves — its own concepts over the lake's, with the edges that survive inside that set."
        bodyClass="p-0"
      >
        {loading && <Loading rows={4} />}
        {error && (
          <div className="p-5">
            <ErrorNote error={error} />
          </div>
        )}

        {data && (
          <div className="p-3">
            <ConceptExplorer
              nodes={nodes}
              edges={edges}
              selected={selected}
              onSelect={setSelected}
              height={640}
              right={
                <label className="ml-auto flex cursor-pointer items-center gap-2 text-[12px] text-ink-600">
                  <input
                    type="checkbox"
                    checked={onlyOwn}
                    onChange={(e) => {
                      setOnlyOwn(e.target.checked)
                      setSelected(null)
                    }}
                    className="accent-brand-500"
                  />
                  Own layer only
                  <span className="font-mono text-ink-400">
                    {allNodes.filter((n) => n.layer === 'product').length}/{allNodes.length}
                  </span>
                </label>
              }
            />
          </div>
        )}
      </Section>

      {selectedNode && (
        <ConceptDrawer
          lakeId={lakeId}
          path={selectedNode.path}
          onClose={() => setSelected(null)}
        />
      )}
    </div>
  )
}
