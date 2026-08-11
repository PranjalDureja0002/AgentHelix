import { useState } from 'react'
import { Link, useOutletContext } from 'react-router-dom'
import {
  ArrowRight,
  Check,
  Database,
  GitCommitVertical,
  Layers,
  Loader2,
  Rocket,
  ShieldCheck,
  SlidersHorizontal,
  Sparkles,
} from 'lucide-react'
import { BrandMark } from '../../components/BrandMark'
import { api, type HelixError } from '../../lib/api'
import { Badge, Chip, Empty, ErrorNote, Section, cx } from '../../components/ui'

/**
 * The product's front page.
 *
 * It answers three questions in order, and deliberately no others: *what does
 * this product mean*, *what does it read*, and *what is it serving right now*.
 * Anything else belongs on a tab, because an overview that tries to be every
 * tab is a dashboard nobody reads twice.
 */
export function ProductOverview() {
  const { productId, overview, reload } = useOutletContext<any>()

  const meaning = overview?.meaning ?? {}
  const dev = overview?.dev ?? {}
  const versions: any[] = overview?.versions ?? []
  const sources: any[] = overview?.sources ?? []
  const byType: any[] = meaning.by_type ?? []
  const cert: Record<string, number> = meaning.certification ?? {}
  const live = versions.find((v) => v.serving)

  return (
    <div className="grid gap-5 lg:grid-cols-3">
      <div className="space-y-5 lg:col-span-2">
        <Section
          title="This product's meaning"
          icon={<Layers size={15} />}
          sub="Resolved from two layers — what this product owns, over what the lake shares."
        >
          {meaning.total === 0 ? (
            <Empty
              icon={<Sparkles size={19} />}
              title="No meaning resolves here yet."
              detail="Either the lake has not been compiled, or this product has not compiled its own layer. Both start on Compose."
              action={
                <Link to={`/products/${productId}/compose`} className="btn btn-brand">
                  <Sparkles size={14} /> Open Compose
                </Link>
              }
            />
          ) : (
            <>
              {/* The split, drawn to scale. A bar is the fastest way to see that
                  a product owns almost nothing — which is usually correct, and
                  is the fact people most often get wrong about this model. */}
              <div className="flex h-2.5 overflow-hidden rounded-full bg-ink-900/[0.06]">
                <div
                  className="bg-pwc-logo-bright"
                  style={{
                    width: `${((meaning.owned_by_product ?? 0) / Math.max(1, meaning.total)) * 100}%`,
                  }}
                  title={`${meaning.owned_by_product} owned by this product`}
                />
                <div
                  className="bg-ink-300"
                  style={{
                    width: `${((meaning.inherited_from_lake ?? 0) / Math.max(1, meaning.total)) * 100}%`,
                  }}
                  title={`${meaning.inherited_from_lake} inherited from the lake`}
                />
              </div>
              <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11.5px]">
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-2 w-2 rounded-sm bg-pwc-logo-bright" />
                  <strong className="text-ink-800">{meaning.owned_by_product ?? 0}</strong>
                  <span className="text-ink-500">owned by this product</span>
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-2 w-2 rounded-sm bg-ink-300" />
                  <strong className="text-ink-800">{meaning.inherited_from_lake ?? 0}</strong>
                  <span className="text-ink-500">inherited from the lake</span>
                </span>
                {(meaning.overriding_lake ?? 0) > 0 && (
                  <span className="text-warn">
                    {meaning.overriding_lake} of the owned concepts redefine a path the lake also
                    defines
                  </span>
                )}
              </div>

              <div className="mt-4 flex flex-wrap gap-1.5">
                {byType.map((t) => (
                  <Chip key={t.type} variant="light">
                    {t.type} × {t.count}
                  </Chip>
                ))}
              </div>

              <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-ink-900/[0.06] pt-3">
                <ShieldCheck size={14} className="text-ink-400" />
                {Object.entries(cert).map(([k, v]) => (
                  <Badge
                    key={k}
                    tone={k === 'certified' ? 'ok' : k === 'steward_verified' ? 'brand' : 'muted'}
                  >
                    {v} {k}
                  </Badge>
                ))}
                <Link
                  to={`/products/${productId}/atlas`}
                  className="ml-auto inline-flex items-center gap-1 text-[12px] font-semibold text-link hover:underline"
                >
                  Open this product's Atlas <ArrowRight size={12} />
                </Link>
              </div>
            </>
          )}
        </Section>

        <SourceSelection
          productId={productId}
          sources={sources}
          selection={overview?.source_selection}
          onChanged={reload}
        />
      </div>

      <div className="space-y-5">
        <Section title="Release position" icon={<Rocket size={15} />}>
          {live ? (
            <div className="space-y-1.5">
              <div className="flex items-center gap-2">
                <span className="font-serif text-[24px] text-ink-900">{live.version}</span>
                <Badge tone="ok">serving</Badge>
              </div>
              <p className="text-[12px] leading-relaxed text-ink-500">
                Promoted {live.promoted_at ? new Date(live.promoted_at).toLocaleString() : '—'}.
                Rollback moves one pointer — it never recompiles.
              </p>
            </div>
          ) : (
            <div className="space-y-1.5">
              <div className="flex items-center gap-2">
                <span className="chip chip-light">stage · dev</span>
              </div>
              <p className="text-[12px] leading-relaxed text-ink-500">
                Nothing frozen yet. <strong className="text-ink-700">Dev is not a version</strong> —
                it is the lake plus this product's own layer, current at all times. The first
                version row is cut at the Test freeze.
              </p>
            </div>
          )}

          <div className="mt-3 space-y-1 border-t border-ink-900/[0.06] pt-3">
            {versions.length === 0 ? (
              <span className="text-[11.5px] text-ink-400">No frozen versions.</span>
            ) : (
              versions.map((v) => (
                <div key={v.id} className="flex items-center gap-2 text-[12px]">
                  <GitCommitVertical size={12} className="text-ink-300" />
                  <span className="font-mono text-ink-800">{v.version}</span>
                  <Badge tone={v.stage === 'prod' ? 'ok' : 'muted'}>{v.stage}</Badge>
                  {v.serving && <span className="text-[10.5px] text-brand-600">live</span>}
                </div>
              ))
            )}
          </div>

          <Link
            to={`/products/${productId}/release`}
            className="btn btn-light mt-3 w-full !text-[12px]"
          >
            Open Release <ArrowRight size={12} />
          </Link>
        </Section>

        <Section title="Dev state" icon={<Sparkles size={15} />}>
          <dl className="space-y-2 text-[12px]">
            <div className="flex justify-between gap-3">
              <dt className="text-ink-500">Manifest digest</dt>
              <dd className="font-mono text-[11px] text-ink-800">
                {dev.manifest_digest ?? 'not compiled'}
              </dd>
            </div>
            <div className="flex justify-between gap-3">
              <dt className="text-ink-500">Compiled</dt>
              <dd className="text-ink-800">
                {dev.compiled_at ? new Date(dev.compiled_at).toLocaleString() : '—'}
              </dd>
            </div>
            <div className="flex justify-between gap-3">
              <dt className="text-ink-500">Published to Dev</dt>
              <dd className="text-ink-800">
                {dev.published_at ? new Date(dev.published_at).toLocaleString() : '—'}
              </dd>
            </div>
          </dl>
          <p className="mt-2.5 border-t border-ink-900/[0.06] pt-2.5 text-[11.5px] leading-relaxed text-ink-400">
            {dev.note}
          </p>
        </Section>
      </div>
    </div>
  )
}

/**
 * Which sources this product compiles its own meaning layer from.
 *
 * This panel used to be a read-only list rendered from a query with no filter
 * on it at all — every active connection in the organisation — under a caption
 * claiming connections bind to the lake. They bind to the **workspace**:
 * `helix_connections` carries `workspace_id` and no `lake_id`. Two wrong
 * statements that happened to agree, which is why neither looked wrong.
 *
 * **Excluded sources stay on the list, greyed.** Hiding them would make an
 * exclusion invisible on the one screen that owns the decision, and the reader
 * could not tell *"I excluded it"* from *"it was never there"*.
 */
function SourceSelection({
  productId,
  sources,
  selection,
  onChanged,
}: {
  productId: string
  sources: any[]
  selection?: any
  onChanged: () => void
}) {
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState<Set<string>>(new Set())
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<HelixError | null>(null)

  const explicit = Boolean(selection?.explicit)
  const bound = new Set<string>(
    (sources.filter((s) => s.bound) as any[]).map((s) => s.id),
  )

  function begin() {
    setDraft(new Set(bound))
    setError(null)
    setEditing(true)
  }

  async function save() {
    setSaving(true)
    setError(null)
    try {
      await api.setProductSources(productId, { connection_ids: [...draft] })
      setEditing(false)
      onChanged()
    } catch (e) {
      setError(e as HelixError)
    } finally {
      setSaving(false)
    }
  }

  return (
    <Section
      title="Sources it compiles from"
      icon={<Database size={15} />}
      sub={selection?.note}
      right={
        sources.length > 0 &&
        (editing ? (
          <div className="flex items-center gap-2">
            <button className="btn btn-light !py-1.5 !text-[12px]" onClick={() => setEditing(false)}>
              Cancel
            </button>
            <button className="btn btn-brand !py-1.5 !text-[12px]" disabled={saving} onClick={save}>
              {saving ? <Loader2 size={13} className="animate-spin" /> : <Check size={13} />}
              Save selection
            </button>
          </div>
        ) : (
          <button className="btn btn-light !py-1.5 !text-[12px]" onClick={begin}>
            <SlidersHorizontal size={13} /> Choose sources
          </button>
        ))
      }
      bodyClass="p-0"
    >
      {sources.length === 0 ? (
        <div className="px-5 py-4 text-[12.5px] text-ink-500">
          Your Catalogue has no approved sources. A Workspace Admin approves them in{' '}
          <Link to="/catalogue/connections" className="text-link hover:underline">
            Catalogue → Connections
          </Link>
          , and this product can only choose from that shelf.
        </div>
      ) : selection && !selection.chosen && !editing ? (
        <div className="px-5 py-6 text-center">
          <p className="text-[13px] font-medium text-ink-800">No sources chosen yet.</p>
          <p className="mx-auto mt-1 max-w-md text-[12px] leading-relaxed text-ink-500">
            Neither this product nor its lake has picked any. Your Catalogue offers{' '}
            {selection.available} — nothing is read until one of them chooses.
          </p>
          <button className="btn btn-brand mt-3" onClick={begin}>
            <SlidersHorizontal size={14} /> Choose sources
          </button>
        </div>
      ) : (
        <>
          {error && (
            <div className="px-5 pt-4">
              <ErrorNote error={error} />
            </div>
          )}
          <ul className="divide-y divide-ink-900/[0.05]">
            {sources.map((s) => {
              const on = editing ? draft.has(s.id) : s.bound
              return (
                <li
                  key={s.id}
                  className={cx(
                    'flex flex-wrap items-center gap-2 px-5 py-3',
                    editing && 'cursor-pointer hover:bg-paper-50',
                    !on && 'opacity-45',
                  )}
                  onClick={() => {
                    if (!editing) return
                    const next = new Set(draft)
                    next.has(s.id) ? next.delete(s.id) : next.add(s.id)
                    setDraft(next)
                  }}
                >
                  {editing && (
                    <span
                      className={cx(
                        'grid h-4 w-4 shrink-0 place-items-center rounded border',
                        on ? 'border-brand-500 bg-brand-500 text-white' : 'border-ink-900/20',
                      )}
                      aria-hidden
                    >
                      {on && <Check size={11} strokeWidth={3} />}
                    </span>
                  )}
                  <BrandMark kind={s.kind} size={22} label="" />
                  <span className="text-[13px] font-semibold text-ink-900">{s.name}</span>
                  <Chip variant="light">{s.kind}</Chip>
                  <Chip
                    variant="light"
                    title="How change is captured. The tier is stated honestly — a polled source is never badged 'live'."
                  >
                    {s.capture_tier}
                  </Chip>
                  {!editing && !s.bound && (
                    <Chip variant="hollow" title="Reachable, but this product does not compile from it.">
                      excluded
                    </Chip>
                  )}
                  <span className="ml-auto text-[11.5px] text-ink-400">
                    {s.objects} object{s.objects === 1 ? '' : 's'} discovered
                  </span>
                </li>
              )
            })}
          </ul>
          {editing && (
            <p className="border-t border-ink-900/[0.06] px-5 py-3 text-[11.5px] leading-relaxed text-ink-500">
              {draft.size === 0 ? (
                <>
                  <strong className="text-ink-700">Nothing selected</strong> — this product falls
                  back to its lake's choice. If the lake has not chosen either, a compile is
                  refused rather than quietly producing an empty product.
                </>
              ) : (
                <>
                  {draft.size} of {sources.length} selected. Dropping a source does not remove
                  concepts already authored from it — they keep their grounding, and the change
                  applies to the next compile.
                </>
              )}
            </p>
          )}
        </>
      )}
    </Section>
  )
}
