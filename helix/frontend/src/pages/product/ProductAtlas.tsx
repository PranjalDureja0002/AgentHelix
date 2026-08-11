import { useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import {
  ArrowDownToLine,
  BookOpen,
  GitFork,
  Layers,
  Loader2,
  Map,
  Pencil,
  Plus,
  Search,
  ShieldCheck,
} from 'lucide-react'
import { api, useApi, type HelixError } from '../../lib/api'
import {
  Badge,
  Chip,
  cx,
  Empty,
  ErrorNote,
  Loading,
  Section,
  Segmented,
} from '../../components/ui'
import { ConceptDrawer } from '../lake/TabGraph'
import { ConceptEditor } from '../atlas/ConceptEditor'
import { NewConcept } from '../atlas/NewConcept'

/**
 * The **product's** Atlas — a resolved overlay, not a second copy.
 *
 * A read walks both layers and keeps the product's row when both define the
 * same path; the lake's row is untouched and still serves every other product.
 * That is what makes *"attrition excludes interns, but only for the Workforce
 * Planning product"* a governed, cited, versioned divergence rather than a
 * duplicated lake.
 *
 * Two design consequences, both load-bearing:
 *
 * 1. **Layer is shown on every row, never inferred.** A steward who cannot see
 *    that a definition is inherited will edit it believing the blast radius is
 *    one product, when it is all of them.
 * 2. **Forking is explicit and one-directional.** There is no "edit inherited"
 *    that silently copies — you fork, and then you own it, including the
 *    maintenance. A fork starts `uncertified` no matter what the lake concept
 *    held, because a certificate attests that a person read *that* text.
 */
export function ProductAtlas() {
  const { productId, lakeId, reload: reloadOverview } = useOutletContext<any>()
  const [face, setFace] = useState<'workbench' | 'glossary'>('workbench')
  const [layer, setLayer] = useState<'all' | 'own' | 'inherited'>('all')
  const [q, setQ] = useState('')
  const [open, setOpen] = useState<string | null>(null)
  const [editing, setEditing] = useState<string | null>(null)
  const [creating, setCreating] = useState(false)
  const [forking, setForking] = useState<string | null>(null)
  const [forkError, setForkError] = useState<HelixError | null>(null)

  const { data, error, loading, reload } = useApi<any>(
    () => api.productConcepts(productId, { q: q || undefined, layer: layer === 'all' ? undefined : layer }),
    [productId, q, layer],
  )

  const concepts: any[] = data?.concepts ?? []
  const counts = data?.counts ?? {}

  async function fork(conceptId: string) {
    setForking(conceptId)
    setForkError(null)
    try {
      await api.forkConcept(productId, conceptId)
      reload()
      reloadOverview?.()
    } catch (e) {
      setForkError(e as HelixError)
    } finally {
      setForking(null)
    }
  }

  return (
    <div className="space-y-5">
      {/* The overlay explained once, in place, in the words a steward uses. */}
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2 rounded-xl border border-ink-900/[0.08] bg-paper px-4 py-3">
        <Layers size={16} className="text-brand-600" />
        <span className="text-[12.5px] leading-relaxed text-ink-600">
          <strong className="text-ink-900">
            {counts.own ?? 0} own · {counts.inherited ?? 0} inherited
          </strong>{' '}
          — this product resolves its own meaning over the lake's shared layer. Where both define
          the same path, <strong className="text-ink-800">this product wins, here only</strong>.
        </span>
        {(counts.overriding ?? 0) > 0 && (
          <Chip
            variant="brand"
            title="These paths exist in both layers. The lake's definition is unchanged and still reaches every product that has not forked it."
          >
            {counts.overriding} overriding the lake
          </Chip>
        )}
      </div>

      <Section
        title={face === 'workbench' ? 'Product Atlas — Workbench' : 'Product Glossary'}
        icon={face === 'workbench' ? <Map size={15} /> : <BookOpen size={15} />}
        sub={
          face === 'workbench'
            ? "Every concept this product resolves, with the layer it came from."
            : 'The reading view for domain experts — definition, owner, what it is NOT.'
        }
        right={
          <div className="flex items-center gap-2">
            <Segmented
              value={face}
              onChange={setFace}
              options={[
                { value: 'workbench', label: 'Workbench' },
                { value: 'glossary', label: 'Glossary' },
              ]}
            />
            <button
              className="btn btn-brand !px-3 !py-1.5 !text-[12px]"
              onClick={() => setCreating(true)}
            >
              <Plus size={13} /> Author
            </button>
          </div>
        }
        bodyClass="p-0"
      >
        <div className="flex flex-wrap items-center gap-2 border-b border-ink-900/[0.06] px-5 py-3">
          <div className="relative min-w-[220px] flex-1">
            <Search size={13} className="absolute left-2.5 top-1/2 -translate-y-1/2 text-ink-300" />
            <input
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search this product's meaning…"
              className="field-input w-full !py-1.5 !pl-8 text-[12.5px]"
            />
          </div>
          <Segmented
            value={layer}
            onChange={setLayer}
            options={[
              { value: 'all', label: 'All' },
              { value: 'own', label: 'Own' },
              { value: 'inherited', label: 'Inherited' },
            ]}
          />
        </div>

        {loading && <Loading rows={4} />}
        {error && (
          <div className="p-5">
            <ErrorNote error={error} />
          </div>
        )}
        {forkError && (
          <div className="p-5">
            <ErrorNote error={forkError} />
          </div>
        )}

        {data && concepts.length === 0 && (
          <Empty
            icon={<Map size={19} />}
            title={
              layer === 'own'
                ? 'This product defines nothing of its own yet.'
                : layer === 'inherited'
                  ? 'Nothing inherited — the lake has no shared meaning yet.'
                  : 'No meaning resolves for this product yet.'
            }
            detail={
              layer === 'own'
                ? 'That is a normal and often correct state: a product that agrees with its lake entirely should own nothing. Fork a concept only when this product genuinely needs it to mean something different.'
                : 'Compile the lake on its Compose tab, or run a product-scoped compile from this product\'s Compose tab to build meaning this product owns outright.'
            }
          />
        )}

        {concepts.length > 0 && (
          <ul className="stagger divide-y divide-ink-900/[0.05]">
            {concepts.map((c) => (
              <li
                key={c.id}
                className={cx(
                  'group px-5 py-3.5 transition-colors hover:bg-paper',
                  // Own concepts carry a left rule. Scanning a long list, the
                  // question is almost always "what do I actually own here?"
                  c.layer === 'product' && 'border-l-2 border-l-brand-500 bg-brand-50/25',
                )}
              >
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    className="text-left font-serif text-[16px] text-ink-900 hover:text-brand-600"
                    onClick={() => setOpen(c.path)}
                  >
                    {c.title || c.path.split('/').pop()}
                  </button>
                  <Chip variant="light">{c.type}</Chip>

                  {c.layer === 'product' ? (
                    <Badge
                      tone="brand"
                      title="Defined by this product. Editing it affects this product and nothing else."
                    >
                      <ArrowDownToLine size={10} /> own
                    </Badge>
                  ) : (
                    <Badge
                      tone="muted"
                      title="Resolved from the lake's shared layer. An edit in the lake changes this and every other product that has not forked it."
                    >
                      <Layers size={10} /> inherited
                    </Badge>
                  )}

                  {c.overrides_lake && (
                    <Chip
                      variant="brand"
                      title="The lake also defines this path. Its definition is intact and still serves every other product — this one simply resolves to yours."
                    >
                      overrides lake
                    </Chip>
                  )}

                  <Badge
                    tone={
                      c.certification === 'certified'
                        ? 'ok'
                        : c.certification === 'steward_verified'
                          ? 'brand'
                          : 'muted'
                    }
                  >
                    {c.certification === 'certified' && <ShieldCheck size={10} />}
                    {c.certification}
                  </Badge>
                  {c.sensitivity && c.sensitivity !== 'internal' && (
                    <Badge tone={c.sensitivity === 'pii' ? 'danger' : 'warn'}>{c.sensitivity}</Badge>
                  )}
                  {c.via_autopilot && (
                    <Chip variant="light" title="Drafted by the Autopilot on a person's behalf; a human still verifies it.">
                      via autopilot
                    </Chip>
                  )}

                  {/* Own concepts are edited here. An INHERITED one is not:
                      editing it means editing the lake, which changes every
                      other product. Fork it first, and then it is yours. */}
                  {c.layer === 'product' && (
                    <button
                      className="btn btn-light ml-auto !px-2.5 !py-1 !text-[11.5px] opacity-0 transition-opacity group-hover:opacity-100 focus:opacity-100"
                      onClick={() => setEditing(c.id)}
                      title="Open the structured editor for this concept type."
                    >
                      <Pencil size={12} /> Edit
                    </button>
                  )}

                  {c.layer === 'lake' && (
                    <button
                      className="btn btn-light ml-auto !px-2.5 !py-1 !text-[11.5px] opacity-0 transition-opacity group-hover:opacity-100 focus:opacity-100"
                      onClick={() => fork(c.id)}
                      disabled={forking === c.id}
                      title="Copy this definition down into this product so it can diverge. The lake keeps its own; the fork starts uncertified."
                    >
                      {forking === c.id ? (
                        <Loader2 size={12} className="animate-spin" />
                      ) : (
                        <GitFork size={12} />
                      )}
                      Fork to this product
                    </button>
                  )}
                </div>

                <div className="mt-1 font-mono text-[10.5px] text-ink-400">{c.path}</div>

                {face === 'glossary' ? (
                  <>
                    {/* The anti-definition renders ABOVE the definition — it is
                        the correction a reader most needs and the one that
                        similarity search reliably throws away. */}
                    {(c.not_definitions ?? []).length > 0 && (
                      <div className="mt-2 border-l-2 border-warn/40 bg-warn/[0.05] px-3 py-2">
                        {c.not_definitions.map((n: any, i: number) => (
                          <div key={i} className="text-[12px] leading-relaxed text-ink-700">
                            <strong>Not {n.term}</strong>
                            {n.why && <> — {n.why}</>}
                            {n.instead && <span className="text-ink-500"> Instead: {n.instead}</span>}
                          </div>
                        ))}
                      </div>
                    )}
                    {c.description && (
                      <p className="mt-1.5 max-w-3xl text-[12.5px] leading-relaxed text-ink-600">
                        {c.description}
                      </p>
                    )}
                  </>
                ) : (
                  c.description && (
                    <p className="mt-1 max-w-3xl truncate text-[12px] text-ink-500">{c.description}</p>
                  )
                )}
              </li>
            ))}
          </ul>
        )}
      </Section>

      {open && <ConceptDrawer lakeId={lakeId} path={open} onClose={() => setOpen(null)} />}

      {editing && (
        <ConceptEditor
          lakeId={lakeId}
          conceptId={editing}
          onClose={() => setEditing(null)}
          onSaved={() => {
            reload()
            reloadOverview?.()
          }}
        />
      )}

      {creating && (
        <NewConcept
          lakeId={lakeId}
          // Authored into THIS product's own layer, not the shared one.
          productId={productId}
          namespaces={[...new Set(concepts.map((c: any) => c.namespace).filter(Boolean))] as string[]}
          onClose={() => setCreating(false)}
          onCreated={(id) => {
            setCreating(false)
            setEditing(id)
            reload()
            reloadOverview?.()
          }}
        />
      )}
    </div>
  )
}
