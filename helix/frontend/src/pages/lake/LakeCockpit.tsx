import { NavLink, Outlet, useParams } from 'react-router-dom'
import {
  Boxes,
  FlaskConical,
  Gauge,
  Gavel,
  Blocks,
  Library,
  Map,
  RadioTower,
  Settings,
  ShieldCheck,
  Share2,
  Sparkles,
} from 'lucide-react'
import { api, useApi } from '../../lib/api'
import { Badge, cx, ErrorNote, Loading } from '../../components/ui'

/**
 * The Lake Cockpit — the single most important structural decision in the
 * product, and an inversion of how most tools work.
 *
 * In most tools you pick a *function* first — open the graph viewer, then hunt
 * for your project. Here you open the **object** — your HR Operations lake —
 * and the functions appear as tabs on it: compose, graph, curate, keep fresh,
 * release, test.
 *
 * A lake's truth stops being smeared across six pages that never quite agree,
 * and lives in one place.
 */

/**
 * **Products sits second, immediately after Overview.** The lake is a
 * container and a shared meaning layer; the products inside it are what get
 * built, versioned and served. Burying that tab at the end — or, as it was,
 * omitting it from this array while the route existed — made the whole product
 * level unreachable and left the lake looking like the terminal object. It is
 * not: it is the parent.
 *
 * `Release` is deliberately absent here. A lake has no environments and never
 * ships; releasing belongs to a product and lives in the product cockpit.
 */
const TABS = [
  { to: '', label: 'Overview', icon: Gauge, end: true },
  { to: 'products', label: 'Products', icon: Boxes },
  { to: 'compose', label: 'Compose', icon: Sparkles },
  // Before Graph, because adopting a published vocabulary is what a new lake
  // does first -- an empty graph viewer is the screen this tab exists to avoid.
  { to: 'ontology', label: 'Ontology', icon: Library },
  { to: 'graph', label: 'Graph', icon: Share2 },
  { to: 'atlas', label: 'Atlas', icon: Map },
  // After Atlas: a rule has to BE a concept before it can be made
  // executable, so authoring comes first in the tab order too.
  { to: 'rules', label: 'Rules', icon: Gavel },
  { to: 'pulse', label: 'Pulse', icon: RadioTower },
  // Certification, scorecards, bulk and time-travel share a tab because
  // they share a user: whoever owns whether this lake can be relied on.
  { to: 'govern', label: 'Govern', icon: ShieldCheck },
  // Interchange sits late: it is what you do WITH a lake, once there is
  // one worth exporting.
  { to: 'knowledge', label: 'Interchange', icon: Blocks },
  { to: 'playground', label: 'Playground', icon: FlaskConical },
  { to: 'settings', label: 'Settings', icon: Settings },
]

export function LakeCockpit() {
  const { lakeId = '' } = useParams()
  const { data, error, loading, reload } = useApi<any>(() => api.lakeOverview(lakeId), [lakeId])

  if (loading) return <Loading rows={5} />
  if (error) return <ErrorNote error={error} />

  const lake = data?.lake ?? {}

  return (
    <div className="space-y-5 animate-fade-up">
      {/* Object header — the lake itself, not the current function. */}
      <div className="surface-mesh relative overflow-hidden rounded-2xl border border-ink-900/[0.07] shadow-card-soft">
        <div className="pointer-events-none absolute inset-0 bg-dots opacity-50" />
        <div className="relative px-6 pb-0 pt-6 sm:px-8">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="min-w-0">
              <div className="flex items-center gap-2.5">
                <span className="para-rule" />
                <span className="text-[11px] font-semibold uppercase tracking-[0.2em] text-brand-600">
                  Context Lake
                </span>
              </div>
              <h1 className="mt-2.5 font-serif text-[29px] leading-[1.14] tracking-[-0.014em] text-ink-900 sm:text-[35px]">
                {lake.name}
              </h1>
              <p className="mt-2 max-w-2xl text-[13.5px] leading-relaxed text-ink-500">{lake.description}</p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone={lake.status === 'active' ? 'ok' : 'muted'}>{lake.status}</Badge>
              {/* The clarification that shapes the whole area. */}
              <span
                className="chip chip-dark"
                title="Stages belong to a product's compiled version, not to the Lake. There is one Lake, curated in place — not three copies of it."
              >
                no environments
              </span>
            </div>
          </div>

          {/* Planes as lenses on the object, never as destinations. */}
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

      <Outlet context={{ lakeId, overview: data, reload }} />
    </div>
  )
}
