import { NavLink, Outlet, useParams, Link } from 'react-router-dom'
import {
  Activity,
  Blocks,
  GitCompareArrows as Gauge2,
  FlaskConical,
  Gauge,
  Gavel,
  Layers,
  Library,
  Map,
  Rocket,
  Settings,
  Share2,
  ShieldCheck,
  Sparkles,
  Waypoints,
} from 'lucide-react'
import { api, useApi } from '../../lib/api'
import { Badge, cx, ErrorNote, Loading } from '../../components/ui'

/**
 * The Context Product Cockpit.
 *
 * The Lake Cockpit answers *"what does this domain mean?"*. This answers a
 * different question — *"what does **this product** mean, and what does it
 * serve?"* — and they are not the same question, which is why this is its own
 * object with its own tabs rather than a filter on the lake.
 *
 * **A product is an overlay, not a copy.** Everything it does not define
 * itself, it inherits from the lake's shared layer; what it does define wins
 * on that path for this product alone. So every count in this cockpit splits
 * into *owned* and *inherited*, and the Atlas marks each row's layer. A
 * product that shows "142 concepts" without saying that 138 of them came from
 * the lake has told you nothing about what you own.
 *
 * The tab set deliberately mirrors the lake's, because the operations are the
 * same operations at a narrower scope — compose, inspect, curate, release,
 * test. What differs is the scope banner, which is always visible: you are
 * looking at one product's slice, and the lake is one click up.
 */

const TABS = [
  { to: '', label: 'Overview', icon: Gauge, end: true },
  { to: 'compose', label: 'Compose', icon: Sparkles },
  // Ontology and Rules were lake-only, which made "compile meaning per product"
  // a half-promise: a creator chose product-scoped meaning and was then sent
  // back to the lake to adopt a vocabulary or author a rule — where it applied
  // to every product, which is the opposite of what they chose. Both surfaces
  // already carried product_id in the schema.
  // Where the representation is chosen and compared. Sits next to Compose
  // because it decides what a compile produces.
  { to: 'methods', label: 'Methods', icon: Gauge2 },
  { to: 'ontology', label: 'Ontology', icon: Library },
  { to: 'rules', label: 'Rules', icon: Gavel },
  { to: 'atlas', label: 'Atlas', icon: Map },
  { to: 'graph', label: 'Graph', icon: Share2 },
  { to: 'lineage', label: 'Lineage', icon: Waypoints },
  // Pulse and Govern were lake-only, which left a product unable to answer
  // "is my data fresh?" and "can my meaning be relied on?" — two questions a
  // product owner is asked far more often than a lake owner is.
  { to: 'pulse', label: 'Pulse', icon: Activity },
  { to: 'govern', label: 'Govern', icon: ShieldCheck },
  // Interchange exports what this product RESOLVES — its own layer over the
  // lake's — rather than the lake's shared vocabulary under a product's name.
  { to: 'interchange', label: 'Interchange', icon: Blocks },
  { to: 'release', label: 'Release', icon: Rocket },
  { to: 'playground', label: 'Playground', icon: FlaskConical },
  { to: 'settings', label: 'Settings', icon: Settings },
]

export function ProductCockpit() {
  const { productId = '' } = useParams()
  const { data, error, loading, reload } = useApi<any>(
    () => api.productOverview(productId),
    [productId],
  )

  if (loading) return <Loading rows={5} />
  if (error) return <ErrorNote error={error} />

  const product = data?.product ?? {}
  const lake = product.lake ?? {}
  const meaning = data?.meaning ?? {}
  const live = (data?.versions ?? []).find((v: any) => v.serving)

  return (
    <div className="space-y-5 animate-fade-up">
      <div className="surface-mesh relative overflow-hidden rounded-2xl border border-ink-900/[0.07] shadow-card-soft">
        <div className="pointer-events-none absolute inset-0 bg-dots opacity-50" />
        <div className="relative px-6 pb-0 pt-6 sm:px-8">
          {/* The lake is always one click up. A product read out of the context
              of its lake is how someone edits the wrong meaning layer. */}
          <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.16em]">
            <Link
              to={`/lakes/${lake.id}/products`}
              className="inline-flex items-center gap-1.5 text-ink-400 transition-colors hover:text-brand-600"
            >
              <Layers size={12} />
              {lake.name ?? 'Lake'}
            </Link>
            <span className="text-ink-300">/</span>
            <span className="flex items-center gap-2 text-brand-600">
              <span className="para h-[3px] w-6 bg-pwc-logo-bright" />
              Context Product
            </span>
          </div>

          <div className="mt-2 flex flex-wrap items-start justify-between gap-4">
            <div className="min-w-0">
              <h1 className="font-serif text-[29px] leading-[1.14] tracking-[-0.014em] text-ink-900 sm:text-[35px]">
                {product.name}
              </h1>
              {product.description && (
                <p className="mt-2 max-w-2xl text-[13.5px] leading-relaxed text-ink-500">
                  {product.description}
                </p>
              )}
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone={product.listing_state === 'listed' ? 'ok' : 'muted'}>
                {product.listing_state ?? 'unlisted'}
              </Badge>
              {product.owns_meaning_layer && (
                <span
                  className="chip chip-brand"
                  title="This product compiles its own meaning on top of the lake's shared layer."
                >
                  own meaning layer
                </span>
              )}
              {live ? (
                <span
                  className="chip chip-brand"
                  title="One live binding. Rollback moves this pointer; it never recompiles."
                >
                  live · {live.version}
                </span>
              ) : (
                <span
                  className="chip chip-light"
                  title="Dev is the lake plus this product's own layer — always current, never frozen. A version row exists only from the Test freeze onward."
                >
                  stage · dev
                </span>
              )}
            </div>
          </div>

          {/* The overlay, stated numerically and permanently. This strip is the
              single most load-bearing thing on the page: it is what stops a
              steward believing they own meaning they merely inherited. */}
          <div className="mt-4 flex flex-wrap items-center gap-x-5 gap-y-2 text-[12px]">
            <ScopeStat
              label="own"
              value={meaning.owned_by_product ?? 0}
              tone="brand"
              title="Concepts this product defines. These override the lake on the same path — for this product only."
            />
            <ScopeStat
              label="inherited"
              value={meaning.inherited_from_lake ?? 0}
              tone="muted"
              title="Resolved from the lake's shared layer. Editing them in the lake changes every product that has not forked them."
            />
            <ScopeStat
              label="overriding"
              value={meaning.overriding_lake ?? 0}
              tone="warn"
              title="Own concepts sitting on a path the lake also defines. The lake's version still exists and still serves every other product."
            />
            <span className="text-ink-300">·</span>
            {/* CHOSEN, not available. This counted every source the Catalogue
                offers and labelled it "bound", so a product reading one of six
                reported six. */}
            <span className="text-ink-500">
              {data?.source_selection?.bound ?? 0} of {data?.source_selection?.available ?? 0}{' '}
              source{(data?.source_selection?.available ?? 0) === 1 ? '' : 's'} chosen
            </span>
          </div>

          <nav className="no-scrollbar -mb-px mt-5 flex gap-1 overflow-x-auto">
            {TABS.map((t) => (
              <NavLink
                key={t.to || 'overview'}
                to={t.to}
                end={t.end}
                className={({ isActive }) => cx('subtab', isActive && 'subtab-active')}
              >
                <t.icon size={14} strokeWidth={2} />
                {t.label}
              </NavLink>
            ))}
          </nav>
        </div>
      </div>

      {/* `lake.id`, NOT `product.lake_id` — the overview nests the lake, and
          the flat key does not exist. Every product tab that opens a concept
          editor or a drawer keys off this, so an undefined here fails as a
          404 three components away from the mistake. */}
      <Outlet context={{ productId, lakeId: lake.id, overview: data, reload }} />
    </div>
  )
}

function ScopeStat({
  label,
  value,
  tone,
  title,
}: {
  label: string
  value: number
  tone: 'brand' | 'muted' | 'warn'
  title: string
}) {
  return (
    <span className="inline-flex items-baseline gap-1.5" title={title}>
      <span
        className={cx(
          'figure text-[21px] leading-none',
          tone === 'brand' && 'text-brand-600',
          tone === 'muted' && 'text-ink-400',
          tone === 'warn' && (value > 0 ? 'text-warn' : 'text-ink-300'),
        )}
      >
        {value}
      </span>
      <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
        {label}
      </span>
    </span>
  )
}
