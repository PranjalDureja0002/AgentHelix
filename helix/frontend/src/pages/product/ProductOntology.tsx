import { useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import { Library } from 'lucide-react'
import { api, useApi } from '../../lib/api'
import { Empty, ErrorNote, Loading, PageHeader, Section, Chip } from '../../components/ui'
import { ObjectMark } from '../../components/BrandMark'
import { PackDetail } from '../lake/TabOntology'

/**
 * Ontology packs, adopted into **this product's own meaning layer**.
 *
 * The complaint this answers: having chosen to compile meaning per product, a
 * creator was still sent back to the lake to adopt a vocabulary — and whatever
 * they adopted landed in the shared layer every product inherits, which is the
 * opposite of what "product-owned meaning" means.
 *
 * The backend never had this limitation. `preview_pack` and `propose_import`
 * have both taken `product_id` since the overlay landed, and
 * `helix_sub_ontologies` carries the column. Nothing in the frontend passed it
 * and no tab existed to pass it from — so this is a wiring job, not an
 * architectural one.
 *
 * **The same `PackDetail` component serves both doors.** A second copy would be
 * two implementations of one decision, which is the mistake that has already
 * cost this codebase a duplicated mediation path.
 */
export function ProductOntology() {
  const { productId, lakeId, overview } = useOutletContext<any>()
  const [selected, setSelected] = useState<string | null>(null)

  const packs = useApi<any>(() => api.ontologyPacks(), [])

  if (selected) {
    return (
      <PackDetail
        lakeId={lakeId}
        productId={productId}
        packKey={selected}
        onBack={() => setSelected(null)}
      />
    )
  }

  const items: any[] = packs.data?.packs ?? []
  const bound = overview?.source_selection

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Context Product"
        title="Ontology"
        sub="A published vocabulary adopted into this product's own layer, where it overrides the lake on the same path and leaves every other product untouched."
      />

      {/* Fit is scored against the sources THIS product reads. Saying so up
          front stops the obvious misreading of a low match rate — the pack is
          not a poor fit for the business, it is a fit for the data connected. */}
      {bound && (
        <div className="panel flex flex-wrap items-center gap-2 px-4 py-3 text-[12px] text-ink-600">
          <ObjectMark kind="connection" size={20} />
          <span>
            Packs are scored against the{' '}
            <strong className="text-ink-800">{bound.bound}</strong> source
            {bound.bound === 1 ? '' : 's'} this product compiles from
            {bound.explicit ? '' : ' (all of them — no selection made yet)'}.
          </span>
        </div>
      )}

      <Section
        title="Published packs"
        icon={<Library size={15} />}
        sub="Adopting is a proposal followed by an accept. Nothing is written until you accept, and everything written is an uncertified draft."
        bodyClass="p-0"
      >
        {packs.loading && <Loading rows={4} />}
        {packs.error && (
          <div className="p-5">
            <ErrorNote error={packs.error} />
          </div>
        )}
        {packs.data && items.length === 0 && (
          <Empty
            icon={<Library size={19} />}
            title="No packs published to this organisation."
            detail="A pack is installed once and then available to every lake and product. Nothing here means nothing has been installed yet."
          />
        )}
        {items.length > 0 && (
          <ul className="divide-y divide-ink-900/[0.05]">
            {items.map((p) => (
              <li key={p.key}>
                <button
                  type="button"
                  onClick={() => setSelected(p.key)}
                  className="flex w-full items-center gap-3 px-5 py-3 text-left transition hover:bg-paper-50"
                >
                  <ObjectMark kind="ontology" size={26} />
                  <div className="min-w-0 flex-1">
                    <div className="text-[13px] font-semibold text-ink-900">{p.title}</div>
                    <div className="truncate text-[11.5px] text-ink-500">{p.description}</div>
                  </div>
                  <Chip variant="light">{p.concepts ?? p.item_count ?? '—'} concepts</Chip>
                </button>
              </li>
            ))}
          </ul>
        )}
      </Section>
    </div>
  )
}
