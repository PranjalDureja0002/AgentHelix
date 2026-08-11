import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, Boxes, Database, Layers, Loader2, Plus, Share2, TriangleAlert, X } from 'lucide-react'
import { ObjectMark } from '../../components/BrandMark'
import { api, useApi, type HelixError } from '../../lib/api'
import { Badge, Empty, ErrorNote, Loading, PageHeader, Section, cx } from '../../components/ui'

/**
 * The Lake Portfolio — where a Creator lands.
 *
 * A Context Lake is a **project container, not an environment**. It holds
 * sources and curated concepts, it is always current, and it does not compile:
 * the *products* built inside it are what compile, version and promote. That
 * distinction shapes this whole area, so the card states it rather than leaving
 * it to be inferred from an absent stage selector.
 */
export function LakePortfolio() {
  const { data, error, loading, reload } = useApi<any>(() => api.lakes(), [])
  const { data: prods } = useApi<any>(() => api.products(), [])
  const [creating, setCreating] = useState(false)

  const lakes: any[] = data?.lakes ?? []
  const products: any[] = prods?.products ?? []

  return (
    <div className="space-y-5 animate-fade-up">
      <PageHeader
        eyebrow="Lakes"
        title="What I build"
        sub="One continuously curated body of sources and meaning. A Lake has no environments and never compiles — the products inside it do, each on its own cadence."
        right={
          <button className="btn btn-brand" onClick={() => setCreating(true)}>
            <Plus size={14} /> New lake
          </button>
        }
      />

      {loading && <Loading rows={3} />}
      {error && <ErrorNote error={error} />}

      {data && lakes.length === 0 && (
        <Section title="No lakes yet">
          <Empty
            icon={<Layers size={19} />}
            title="This workspace has no Context Lake."
            detail="A lake is where sources become meaning. Connect a source first — the Autopilot inspects a discovered schema before it asks you anything, so a brief against nothing produces generic questions instead of informed ones."
            action={
              <div className="flex gap-2">
                <Link to="/catalogue/connections/new" className="btn btn-light">
                  Connect a source
                </Link>
                <button className="btn btn-brand" onClick={() => setCreating(true)}>
                  <Plus size={14} /> New lake
                </button>
              </div>
            }
          />
        </Section>
      )}

      {lakes.length > 0 && (
        <div className="stagger grid gap-4 lg:grid-cols-2">
          {lakes.map((l) => {
            const mine = products.filter((p) => p.lake_id === l.id)
            return (
              <Link key={l.id} to={`/lakes/${l.id}`} className="card-raised group block overflow-hidden !p-0">
                <div className="flex items-start justify-between gap-4 border-b border-ink-900/[0.06] px-5 py-4">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <ObjectMark kind="lake" size={26} label="" />
                      <h3 className="truncate font-serif text-[19px] leading-tight text-ink-900">
                        {l.name}
                      </h3>
                      <Badge tone={l.status === 'active' ? 'ok' : 'muted'}>{l.status}</Badge>
                    </div>
                    {l.description && (
                      <p className="mt-1.5 line-clamp-2 text-[12.5px] leading-relaxed text-ink-500">
                        {l.description}
                      </p>
                    )}
                    <div className="mt-2 font-mono text-[10.5px] text-ink-300">{l.scope_path}</div>
                  </div>
                  <ArrowRight
                    size={17}
                    className="mt-1 shrink-0 text-ink-300 transition-transform group-hover:translate-x-0.5 group-hover:text-brand-500"
                  />
                </div>

                <div className="grid grid-cols-4 divide-x divide-ink-900/[0.05]">
                  <Cell icon={<Share2 size={13} />} label="Concepts" value={l.concepts} />
                  <Cell icon={<Database size={13} />} label="Edges" value={l.edges} />
                  <Cell icon={<Boxes size={13} />} label="Products" value={l.products} />
                  <Cell
                    icon={<TriangleAlert size={13} />}
                    label="Open items"
                    value={l.open_items}
                    tone={l.open_items > 0 ? 'warn' : undefined}
                  />
                </div>

                {/* The hierarchy, made visible: a lake holds products. */}
                {mine.length > 0 && (
                  <div className="border-t border-ink-900/[0.05] bg-paper-50 px-5 py-2.5">
                    <div className="text-[10px] font-semibold uppercase tracking-[0.1em] text-ink-400">
                      Context products
                    </div>
                    <div className="mt-1.5 flex flex-wrap gap-1.5">
                      {mine.map((p) => (
                        <span key={p.id} className="chip chip-light">
                          {p.name}
                          <span className="ml-1 text-ink-300">{p.lifecycle ?? 'draft'}</span>
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </Link>
            )
          })}
        </div>
      )}

      {creating && (
        <NewLakeDialog
          onClose={() => setCreating(false)}
          onCreated={() => {
            setCreating(false)
            reload()
          }}
        />
      )}
    </div>
  )
}

function Cell({
  icon,
  label,
  value,
  tone,
}: {
  icon: React.ReactNode
  label: string
  value: number
  tone?: 'warn'
}) {
  return (
    <div className="px-4 py-3">
      <div className="flex items-center gap-1.5 text-ink-400">
        {icon}
        <span className="text-[10px] font-semibold uppercase tracking-[0.09em]">{label}</span>
      </div>
      <div
        className={cx(
          'mt-1 font-display text-[20px] font-bold leading-none',
          tone === 'warn' ? 'text-warn' : 'text-ink-900',
        )}
      >
        {value?.toLocaleString?.() ?? value ?? 0}
      </div>
    </div>
  )
}

/**
 * Creating a lake is a confirmation-shaped act — one name, one description — so
 * it is the rare case where a dialog is correct rather than a route. Anything
 * needing its own tabs was always a page.
 */
function NewLakeDialog({ onClose, onCreated }: { onClose: () => void; onCreated: () => void }) {
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<HelixError | null>(null)

  async function submit() {
    setBusy(true)
    setError(null)
    try {
      await api.createLake({ name, description } as any)
      onCreated()
    } catch (e) {
      setError(e as HelixError)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="fixed inset-0 z-[80] flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-ink-900/25 backdrop-blur-[2px]" onClick={onClose} />
      <div className="relative w-full max-w-[520px] border border-ink-900/[0.12] bg-white shadow-overlay">
        <div className="flex items-start justify-between border-b border-ink-900/[0.07] px-5 py-4">
          <div>
            <h3 className="font-serif text-[20px] text-ink-900">New Context Lake</h3>
            <p className="mt-1 text-[12px] leading-relaxed text-ink-500">
              A project container for one body of meaning. It has no stages — the products you build
              inside it are what version and promote.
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
              placeholder="e.g. Commercial Lending"
              className="field-input mt-1.5 w-full"
            />
            <span className="mt-1 block text-[11px] text-ink-400">
              The key and scope path derive from this once, at creation, and never change if you
              rename it later.
            </span>
          </label>

          <label className="block">
            <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
              What this lake is for
            </span>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={3}
              placeholder="The business meaning this lake will hold, in a sentence."
              className="field-input mt-1.5 w-full"
            />
          </label>

          {error && <ErrorNote error={error} />}
        </div>

        <div className="flex items-center justify-end gap-2 border-t border-ink-900/[0.07] bg-paper-50 px-5 py-3.5">
          <button className="btn btn-light" onClick={onClose}>
            Cancel
          </button>
          <button className="btn btn-brand" disabled={!name.trim() || busy} onClick={submit}>
            {busy ? <Loader2 size={14} className="animate-spin" /> : <Plus size={14} />}
            {busy ? 'Creating…' : 'Create lake'}
          </button>
        </div>
      </div>
    </div>
  )
}
