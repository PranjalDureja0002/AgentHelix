import { Link } from 'react-router-dom'
import { ArrowRight, ShieldCheck, Store, Users } from 'lucide-react'
import { api, useApi } from '../../lib/api'
import { Badge, Chip, Empty, ErrorNote, Loading, Section, cx } from '../../components/ui'
import { ShelfHeader } from './CatalogueHub'

/**
 * The Internal Context Exchange.
 *
 * **Nobody joins anybody's workspace.** That single rule is what makes this an
 * exchange rather than a shared drive: a consuming team discovers a product
 * here, registers a service account, and requests a grant — and the owner of
 * the context decides. Access is a decision somebody makes about a named
 * consumer, not a membership somebody inherits by being added to a group.
 *
 * The trust signals exist so a consuming team can judge a product **without
 * asking its owner** — certification mix, live version, and how many consumers
 * already depend on it. A shelf that requires a conversation before you can
 * assess anything is a directory, not an exchange.
 *
 * Products with nothing promoted appear here greyed rather than hidden.
 * *"It exists but is not ready"* is more useful than an empty shelf, and it is
 * the answer to the question somebody is actually asking.
 */
export function Exchange() {
  const { data, error, loading } = useApi<any>(() => api.catalogueExchange(), [])
  const products: any[] = data?.products ?? []
  const consumable = products.filter((p) => p.consumable)

  return (
    <div className="space-y-5 animate-fade-up">
      <ShelfHeader
        icon={<Store size={15} />}
        eyebrow="Internal Exchange"
        title="Context other teams have published"
        sub="Discover a product, judge it on its trust signals, then request a grant from its owner. Nobody joins anybody’s workspace — the owner of the context decides who reads it."
        right={
          <div className="rounded-xl border border-ink-900/[0.08] bg-white/80 px-4 py-3 backdrop-blur-sm">
            <div className="text-[10.5px] font-semibold uppercase tracking-[0.14em] text-ink-500">
              Consumable
            </div>
            <div className="mt-1 flex items-baseline gap-2">
              <span className="figure text-[30px] leading-none">{consumable.length}</span>
              <span className="text-[12px] text-ink-400">of {products.length}</span>
            </div>
          </div>
        }
      />

      {loading && <Loading rows={4} />}
      {error && <ErrorNote error={error} />}

      {data && products.length === 0 && (
        <Empty
          icon={<Store size={19} />}
          title="Nothing published in this organisation yet."
          detail="A product appears here once it has a promoted version. Build one in a lake, freeze it to Test, and promote it to Prod."
        />
      )}

      {products.length > 0 && (
        <div className="stagger grid gap-4 md:grid-cols-2">
          {products.map((p) => (
            <div
              key={p.id}
              className={cx('tile p-5', !p.consumable && 'opacity-70')}
            >
              <div className="flex flex-wrap items-center gap-2">
                <Link
                  to={`/products/${p.id}`}
                  className="font-serif text-[18px] text-ink-900 transition-colors hover:text-brand-600"
                >
                  {p.name}
                </Link>
                <Chip variant="light">{p.lake}</Chip>
                {p.consumable ? (
                  <Badge tone="ok">live · {p.live_version}</Badge>
                ) : (
                  <Badge
                    tone="muted"
                    title="Nothing promoted yet. It exists, and it is not ready — which is more useful to know than not seeing it at all."
                  >
                    not yet published
                  </Badge>
                )}
              </div>

              {p.description && (
                <p className="mt-1.5 text-[12.5px] leading-relaxed text-ink-500">{p.description}</p>
              )}

              {/* The trust signals. A consuming team should be able to judge a
                  product here rather than by emailing its owner. */}
              <div className="mt-3 grid grid-cols-2 gap-3 border-t border-ink-900/[0.06] pt-3">
                <div>
                  <div className="flex items-center gap-1.5 text-[10.5px] font-semibold uppercase tracking-[0.1em] text-ink-400">
                    <ShieldCheck size={11} /> Certified meaning
                  </div>
                  <div className="mt-1 flex items-baseline gap-1.5">
                    <span className="figure text-[19px] leading-none">
                      {p.trust.certified_pct === null ? '—' : `${p.trust.certified_pct}%`}
                    </span>
                    <span className="text-[11px] text-ink-400">
                      {p.trust.certified_concepts} of {p.trust.total_concepts}
                    </span>
                  </div>
                </div>
                <div>
                  <div className="flex items-center gap-1.5 text-[10.5px] font-semibold uppercase tracking-[0.1em] text-ink-400">
                    <Users size={11} /> Consumers
                  </div>
                  <div className="mt-1 flex items-baseline gap-1.5">
                    <span className="figure text-[19px] leading-none">{p.consumers}</span>
                    <span className="text-[11px] text-ink-400">
                      {p.consumers === 1 ? 'team' : 'teams'} depend on it
                    </span>
                  </div>
                </div>
              </div>

              {p.promoted_at && (
                <div className="mt-2 text-[11px] text-ink-400">
                  Promoted {new Date(p.promoted_at).toLocaleDateString()}
                </div>
              )}

              <Link
                to={`/products/${p.id}`}
                className="btn btn-light mt-3 w-full !text-[12px]"
              >
                Open product <ArrowRight size={12} />
              </Link>
            </div>
          ))}
        </div>
      )}

      {data && (
        <Section title="How to consume one" icon={<Users size={15} />}>
          <ol className="space-y-2">
            {(data.how_to_consume ?? []).map((step: string, i: number) => (
              <li key={i} className="flex gap-2.5 text-[12.5px] leading-relaxed text-ink-600">
                <span className="mt-px flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-brand-50 font-mono text-[10.5px] font-semibold text-brand-600">
                  {i + 1}
                </span>
                {step}
              </li>
            ))}
          </ol>
          <p className="mt-3 border-t border-ink-900/[0.06] pt-2.5 text-[11.5px] leading-relaxed text-ink-500">
            {data.note}
          </p>
        </Section>
      )}
    </div>
  )
}
