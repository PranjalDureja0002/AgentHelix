import { useState } from 'react'
import { Link, useNavigate, useOutletContext } from 'react-router-dom'
import { ArrowRight, Boxes, GitCommitVertical, Loader2, Lock, Plus, Rocket, X } from 'lucide-react'
import { ObjectMark } from '../../components/BrandMark'
import { api, useApi, type HelixError } from '../../lib/api'
import { Badge, Chip, Empty, ErrorNote, Loading, Section } from '../../components/ui'

/**
 * The Products tab — the second half of the hierarchy.
 *
 * **Dev is not a version.** `helix_product_versions` admits only `test` and
 * `prod`, because a version begins life as a frozen Test candidate; Dev *is*
 * the Lake, curated in place and always current. So a product with no versions
 * is not unfinished — it is in Dev, which is the normal state for everything
 * being built. The card says so rather than showing an empty version list that
 * reads as a failure.
 *
 * Several products can live in one Lake, each selecting its own slice of the
 * shared meaning and shipping on its own cadence. That is the reason
 * compilation belongs to the product rather than the Lake.
 */
export function TabProducts() {
  const { lakeId, overview } = useOutletContext<any>()
  const navigate = useNavigate()
  const { data, error, loading, reload } = useApi<any>(() => api.products(), [])
  const [creating, setCreating] = useState(false)

  const products: any[] = (data?.products ?? []).filter((p: any) => p.lake_id === lakeId)

  return (
    <div className="space-y-5">
      <Section
        title="Context products"
        icon={<Boxes size={15} />}
        sub="A product is the curated, servable slice of this lake — it selects which concepts it exposes and binds which sources it reads."
        right={
          <button className="btn btn-brand !px-3 !py-1.5 !text-[12px]" onClick={() => setCreating(true)}>
            <Plus size={13} /> New product
          </button>
        }
        bodyClass="p-0"
      >
        {loading && <Loading rows={3} />}
        {error && (
          <div className="p-5">
            <ErrorNote error={error} />
          </div>
        )}

        {data && products.length === 0 && (
          <Empty
            icon={<Boxes size={19} />}
            title="No products built from this lake yet."
            detail="Compile the lake's meaning first on the Compose tab, then carve a product from it. Two products from one lake can expose different slices and ship on different cadences — which is exactly why compilation belongs to the product."
            action={
              <button className="btn btn-brand" onClick={() => setCreating(true)}>
                <Plus size={14} /> Create a product
              </button>
            }
          />
        )}

        {products.length > 0 && (
          <ul className="stagger divide-y divide-ink-900/[0.05]">
            {products.map((p) => (
              <li key={p.id} className="group px-5 py-4 transition-colors hover:bg-paper">
                <div className="flex flex-wrap items-center gap-2">
                  {/* The card IS the door. A product is an object with its own
                      cockpit — Overview, Compose, Atlas, Graph, Release,
                      Playground — not a row that expands in place. */}
                  <ObjectMark kind="product" size={24} label="" />
                  <Link
                    to={`/products/${p.id}`}
                    className="font-serif text-[18px] text-ink-900 transition-colors hover:text-brand-600"
                  >
                    {p.name}
                  </Link>
                  <Badge tone={p.lifecycle === 'active' ? 'ok' : 'muted'}>
                    {p.lifecycle ?? 'draft'}
                  </Badge>
                  {p.owns_meaning_layer && (
                    <Chip
                      variant="brand"
                      title="This product compiles its own meaning, overlaying the lake-shared layer. Reads resolve product over shared on the same path."
                    >
                      own meaning layer
                    </Chip>
                  )}
                  <Link
                    to={`/products/${p.id}`}
                    className="btn btn-light ml-auto !px-2.5 !py-1 !text-[11.5px] opacity-0 transition-opacity group-hover:opacity-100 focus:opacity-100"
                  >
                    Open product <ArrowRight size={12} />
                  </Link>
                </div>
                {p.description && (
                  <p className="mt-1 max-w-2xl text-[12.5px] leading-relaxed text-ink-500">
                    {p.description}
                  </p>
                )}

                <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
                  {(p.versions ?? []).length === 0 ? (
                    <>
                      <Chip variant="light" title="Dev is the Lake itself — always current, never frozen.">
                        stage · dev
                      </Chip>
                      <span className="text-[11.5px] text-ink-400">
                        No frozen version yet. A version is cut at the Dev → Test freeze; until then
                        this product serves the lake's live meaning.
                      </span>
                    </>
                  ) : (
                    p.versions.map((v: any) => (
                      <span
                        key={v.id}
                        className="chip chip-light"
                        title={
                          v.stage === 'prod'
                            ? 'Live. Rollback is a single-column pointer move — no recompile.'
                            : 'A frozen, immutable candidate.'
                        }
                      >
                        {v.version ?? '—'} · {v.stage}
                      </span>
                    ))
                  )}
                  <span className="ml-auto flex flex-wrap gap-1.5">
                    {[
                      ['compose', 'Compose'],
                      ['atlas', 'Atlas'],
                      ['release', 'Release'],
                    ].map(([slug, label]) => (
                      <Link
                        key={slug}
                        to={`/products/${p.id}/${slug}`}
                        className="text-[11.5px] text-link hover:underline"
                      >
                        {label}
                      </Link>
                    ))}
                  </span>
                </div>
              </li>
            ))}
          </ul>
        )}
      </Section>

      <div className="grid gap-5 sm:grid-cols-2">
        <Section title="What a version pins" icon={<Lock size={15} />}>
          <ul className="space-y-1.5 text-[12.5px] text-ink-600">
            {[
              ['Lake concept-graph tree at freeze', 'Decouples an immutable candidate from the moving Lake'],
              ['Concept selector', 'Which concepts this product curates'],
              ['Source bindings', 'A rebind changes what the SQL runs against'],
              ['Answering and judge model', 'A model name can change underneath a version'],
              ['Golden suite revision', 'What the certificate actually means'],
            ].map(([k, v]) => (
              <li key={k} className="flex gap-2">
                <GitCommitVertical size={13} className="mt-0.5 shrink-0 text-ink-300" />
                <span>
                  <strong className="text-ink-800">{k}</strong>
                  <span className="text-ink-400"> — {v}</span>
                </span>
              </li>
            ))}
          </ul>
        </Section>

        <Section title="Why Dev has no version row" icon={<Rocket size={15} />}>
          <p className="text-[12.5px] leading-relaxed text-ink-600">
            The schema admits only <code className="font-mono text-[11.5px]">test</code> and{' '}
            <code className="font-mono text-[11.5px]">prod</code> as version stages. There is no
            draft version because <strong>Dev is the Lake itself</strong> — one body of meaning,
            curated in place, rather than three copies of it to keep consistent.
          </p>
          <p className="mt-2 text-[12.5px] leading-relaxed text-ink-600">
            That single choice is what turns release discipline from an expensive
            copy-management problem into a pointer move.
          </p>
        </Section>
      </div>

      {creating && (
        <NewProductDialog
          lakeId={lakeId}
          lakeName={overview?.lake?.name}
          onClose={() => setCreating(false)}
          onCreated={(id?: string) => {
            setCreating(false)
            reload()
            // Land the user IN the product they just made. Creating a thing
            // and being returned to the list of things is how a product level
            // stays invisible — the next step is always inside it.
            if (id) navigate(`/products/${id}`)
          }}
        />
      )}
    </div>
  )
}

function NewProductDialog({
  lakeId,
  lakeName,
  onClose,
  onCreated,
}: {
  lakeId: string
  lakeName?: string
  onClose: () => void
  onCreated: (id?: string) => void
}) {
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [ownsMeaning, setOwnsMeaning] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<HelixError | null>(null)

  async function submit() {
    setBusy(true)
    setError(null)
    try {
      const created: any = await api.createProduct({
        lake_id: lakeId,
        name,
        description,
        owns_meaning_layer: ownsMeaning,
      } as any)
      onCreated(created?.id ?? created?.product?.id)
    } catch (e) {
      setError(e as HelixError)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="fixed inset-0 z-[80] flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-ink-900/25 backdrop-blur-[2px]" onClick={onClose} />
      <div className="relative w-full max-w-[560px] border border-ink-900/[0.12] bg-white shadow-overlay">
        <div className="flex items-start justify-between border-b border-ink-900/[0.07] px-5 py-4">
          <div>
            <h3 className="font-serif text-[20px] text-ink-900">New Context Product</h3>
            <p className="mt-1 text-[12px] leading-relaxed text-ink-500">
              A servable slice of {lakeName ? <strong>{lakeName}</strong> : 'this lake'}. It starts in
              Dev — which is the lake itself — and cuts its first version at the Test freeze.
            </p>
          </div>
          <button onClick={onClose} className="btn btn-ghost !p-1.5">
            <X size={16} />
          </button>
        </div>

        <div className="space-y-4 p-5">
          <label className="block">
            <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
              Name
            </span>
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              autoFocus
              placeholder="e.g. Loan Officer Assistant"
              className="field-input mt-1.5 w-full"
            />
          </label>

          <label className="block">
            <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
              Who consumes it, and for what
            </span>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={3}
              placeholder="The questions this product exists to answer."
              className="field-input mt-1.5 w-full"
            />
          </label>

          <label className="flex cursor-pointer items-start gap-3 rounded-xl border border-ink-900/[0.08] bg-paper-50 p-3.5">
            <input
              type="checkbox"
              checked={ownsMeaning}
              onChange={(e) => setOwnsMeaning(e.target.checked)}
              className="mt-0.5"
            />
            <span>
              <span className="block text-[12.5px] font-semibold text-ink-900">
                Compile its own meaning layer
              </span>
              <span className="mt-0.5 block text-[11.5px] leading-relaxed text-ink-500">
                Leave this off to inherit the lake's shared meaning — the usual choice. Turn it on
                only when this product genuinely needs a different definition of something the lake
                already defines; reads then resolve product over shared on that path, and the
                divergence is shown rather than hidden.
              </span>
            </span>
          </label>

          {error && <ErrorNote error={error} />}
        </div>

        <div className="flex items-center justify-end gap-2 border-t border-ink-900/[0.07] bg-paper-50 px-5 py-3.5">
          <button className="btn btn-light" onClick={onClose}>
            Cancel
          </button>
          <button className="btn btn-brand" disabled={!name.trim() || busy} onClick={submit}>
            {busy ? <Loader2 size={14} className="animate-spin" /> : <Plus size={14} />}
            {busy ? 'Creating…' : 'Create product'}
          </button>
        </div>
      </div>
    </div>
  )
}
