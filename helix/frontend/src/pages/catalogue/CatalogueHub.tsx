import { Link } from 'react-router-dom'
import {
  ArrowRight,
  Bot,
  Boxes,
  Cable,
  Calculator,
  Cpu,
  Plug,
  Share2,
  Shapes,
  Store,
  Wrench,
} from 'lucide-react'
import { api, useApi } from '../../lib/api'
import { ErrorNote, Loading, Section, cx } from '../../components/ui'

/**
 * The Catalogue Hub — **the approved supply chain for the whole AI plane.**
 *
 * This screen previously rendered four read-only tables and linked nowhere,
 * which meant the connector catalogue and the model catalogue were reachable
 * only by typing their URLs. A hub that does not lead anywhere is a table with
 * a title on it.
 *
 * The organising claim is that **one governance model covers all of it**: a
 * model endpoint, a data source, an MCP server and a tax table are each
 * registered, owned, and revocable the same way. A platform that governs
 * context but not the models reading it, the tools computing against it, or the
 * servers exposing it, is only half governed — so they sit on one shelf rather
 * than in four unrelated admin screens.
 */

interface Shelf {
  key: string
  to: string
  label: string
  icon: typeof Cable
  blurb: string
  /** The decision registering something on this shelf actually represents. */
  weight: string
  stat: (s: any) => string
  detail?: (s: any) => string | null
}

const SHELVES: Shelf[] = [
  {
    key: 'connections',
    to: '/catalogue/connections',
    label: 'Context Connect',
    icon: Cable,
    blurb: 'The data sources this organisation reads — in place, never copied out.',
    weight: 'Connecting a source grants standing read access to somebody’s production database.',
    stat: (s) => `${s.connections?.active ?? 0} active`,
    detail: (s) =>
      s.connections?.total
        ? `${s.connections.total} registered${s.connections.unhealthy ? ` · ${s.connections.unhealthy} unhealthy` : ''}`
        : null,
  },
  {
    key: 'models',
    to: '/catalogue/models',
    label: 'Model Catalogue',
    icon: Cpu,
    blurb: 'Which models are allowed, under whose key, and which job each one serves.',
    weight: 'Registering a model says our context may be sent to that provider.',
    stat: (s) => `${s.models?.active ?? 0} active`,
    detail: (s) => `${s.models?.bound_slots ?? 0} of ${s.models?.slots ?? 0} task slots bound`,
  },
  {
    key: 'consumers',
    to: '/catalogue/consumers',
    label: 'Consumers',
    icon: Bot,
    blurb: 'Every agent, copilot and workflow that reads a product — and how to switch it off.',
    weight:
      'Publishing puts a product on the shelf; a grant decides who may read it. Possession of an endpoint URL grants nothing.',
    stat: (s) => `${s.consumers?.active ?? 0} active`,
    detail: (s) =>
      s.consumers?.pending
        ? `${s.consumers.pending} awaiting approval`
        : `${s.consumers?.total ?? 0} registered`,
  },
  {
    key: 'mcp',
    to: '/catalogue/mcp',
    label: 'MCP Servers',
    icon: Plug,
    blurb: 'The hardened endpoints outside agents connect to, and the config they need.',
    weight: 'An MCP server is the same policy door as every other path, wearing a protocol.',
    stat: (s) => `${s.mcp?.live ?? 0} serving`,
    detail: (s) => `${s.mcp?.servers ?? 0} product endpoint(s)`,
  },
  {
    key: 'tools',
    to: '/catalogue/tools',
    label: 'Reference Tools',
    icon: Calculator,
    blurb: 'Effective-dated FX, calendar and tax data behind deterministic arithmetic.',
    weight: 'A model that computes a working-day count is guessing. This is where it stops.',
    stat: (s) => `${s.reference_tools?.total ?? 0} tools`,
  },
  {
    key: 'skills',
    to: '/catalogue/skills',
    label: 'Skills',
    icon: Wrench,
    blurb: 'Expertise as a governed asset — when and why, bound to a deterministic how.',
    weight: 'A Skill reasons; a Rule evaluates; a Process maps. They are not interchangeable.',
    stat: (s) => `${s.skills ?? 0} governed`,
  },
  {
    key: 'types',
    to: '/catalogue/types',
    label: 'Type Registry',
    icon: Shapes,
    blurb: 'The node and edge types this organisation sanctions — a registry, not an enum.',
    weight: 'Ontology sprawl is the failure mode of every catalogue product ever sold.',
    stat: (s) => `${s.types?.node_types ?? 0} node types`,
    detail: (s) => `${s.types?.edge_types ?? 0} edge types across seven families`,
  },
  {
    key: 'exchange',
    to: '/catalogue/exchange',
    label: 'Internal Exchange',
    icon: Store,
    blurb: 'Finished products other teams have published, with their trust signals.',
    weight: 'Nobody joins anybody’s workspace — the owner of the context decides.',
    stat: (s) => `${s.exchange?.published ?? 0} published`,
    detail: (s) => `${s.exchange?.total ?? 0} product(s) in this organisation`,
  },
]

export function CatalogueHub() {
  const { data, error, loading } = useApi<any>(() => api.catalogueHub(), [])
  const shelves = data?.shelves ?? {}

  return (
    <div className="space-y-5 animate-fade-up">
      <div className="surface-mesh relative overflow-hidden rounded-2xl border border-ink-900/[0.07] shadow-card-soft">
        <div className="pointer-events-none absolute inset-0 bg-dots opacity-50" />
        <div className="relative px-6 py-6 sm:px-8 sm:py-7">
          <div className="flex items-center gap-2.5">
            <span className="para-rule" />
            <span className="text-[11px] font-semibold uppercase tracking-[0.2em] text-brand-600">
              Catalogue
            </span>
          </div>
          <h1 className="mt-3 max-w-3xl font-serif text-[30px] leading-[1.12] tracking-[-0.014em] text-ink-900 sm:text-[36px]">
            The approved list
          </h1>
          <p className="mt-2.5 max-w-2xl text-[13.5px] leading-relaxed text-ink-500">
            One governance model across the whole AI supply chain. A model endpoint, a data source,
            an MCP server and a tax table are each{' '}
            <strong className="text-ink-700">registered, owned and revocable the same way</strong> —
            because a platform that governs context but not the models reading it is only half
            governed.
          </p>
        </div>
      </div>

      {loading && <Loading rows={4} />}
      {error && <ErrorNote error={error} />}

      {/* Degradation is surfaced, not swallowed. A shelf reading zero because
          its query failed must be distinguishable from one that is empty. */}
      {data?.degraded && (
        <div className="rounded-xl border border-warn/30 bg-warn/[0.06] px-4 py-3">
          <div className="text-[12.5px] font-semibold text-ink-900">
            Some shelf counts could not be read.
          </div>
          <ul className="mt-1 space-y-0.5">
            {data.degraded.map((d: string, i: number) => (
              <li key={i} className="font-mono text-[11px] text-ink-600">
                {d}
              </li>
            ))}
          </ul>
        </div>
      )}

      {data && (
        <div className="stagger grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {SHELVES.map((sh) => {
            const detail = sh.detail?.(shelves)
            return (
              <Link key={sh.key} to={sh.to} className="tile group block p-5">
                <div className="flex items-start gap-3.5">
                  <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-brand-500/15 bg-brand-50 text-brand-600 transition-transform duration-200 ease-swift group-hover:scale-105">
                    <sh.icon size={19} />
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-baseline justify-between gap-2">
                      <span className="text-[14.5px] font-semibold text-ink-900">{sh.label}</span>
                      <ArrowRight
                        size={14}
                        className="shrink-0 text-ink-300 transition-transform duration-200 ease-swift group-hover:translate-x-0.5 group-hover:text-brand-600"
                      />
                    </div>
                    <p className="mt-1 text-[12.5px] leading-relaxed text-ink-500">{sh.blurb}</p>
                    <div className="mt-2.5 flex flex-wrap items-baseline gap-2">
                      <span className="figure text-[20px] leading-none">{sh.stat(shelves)}</span>
                      {detail && <span className="text-[11.5px] text-ink-400">{detail}</span>}
                    </div>
                  </div>
                </div>
                {/* What registering here actually commits the organisation to.
                    A catalogue that reads as a settings page invites people to
                    treat a vendor decision as a config edit. */}
                <div className="mt-3.5 border-t border-ink-900/[0.06] pt-2.5">
                  <p className="text-[11px] leading-snug text-ink-400">{sh.weight}</p>
                </div>
              </Link>
            )
          })}
        </div>
      )}

      <Section title="One shelf, one governance model" icon={<Boxes size={15} />}>
        <div className="grid gap-4 sm:grid-cols-3">
          {[
            [
              'Registered',
              'Nothing reaches a lake or an answer without appearing on a shelf first. There is no side door for a model somebody added in an environment variable.',
            ],
            [
              'Owned',
              'Every entry names an accountable human — including the non-human ones. A service account with no owner is an unattributable act waiting to happen.',
            ],
            [
              'Revocable',
              'Anything approved here can be withdrawn here, and the withdrawal takes effect at the next call rather than at the next deploy.',
            ],
          ].map(([k, v]) => (
            <div key={k}>
              <div className="flex items-center gap-2">
                <Share2 size={13} className="text-brand-500" />
                <span className="text-[12.5px] font-semibold text-ink-900">{k}</span>
              </div>
              <p className="mt-1 text-[12px] leading-relaxed text-ink-500">{v}</p>
            </div>
          ))}
        </div>
      </Section>
    </div>
  )
}

/** Shared by every shelf page, so the way back is identical from all of them. */
export function ShelfHeader({
  icon,
  eyebrow,
  title,
  sub,
  right,
}: {
  icon: React.ReactNode
  eyebrow: string
  title: string
  sub: string
  right?: React.ReactNode
}) {
  return (
    <div className="surface-mesh relative overflow-hidden rounded-2xl border border-ink-900/[0.07] shadow-card-soft">
      <div className="pointer-events-none absolute inset-0 bg-dots opacity-50" />
      <div className="relative px-6 py-5 sm:px-8">
        <Link
          to="/catalogue"
          className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-[0.16em] text-ink-400 transition-colors hover:text-brand-600"
        >
          <Boxes size={12} /> Catalogue
        </Link>
        <div className="mt-2 flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0">
            <div className="flex items-center gap-2.5">
              <span className={cx('text-brand-600')}>{icon}</span>
              <span className="text-[11px] font-semibold uppercase tracking-[0.2em] text-brand-600">
                {eyebrow}
              </span>
            </div>
            <h1 className="mt-2 font-serif text-[27px] leading-[1.14] tracking-[-0.014em] text-ink-900 sm:text-[32px]">
              {title}
            </h1>
            <p className="mt-2 max-w-2xl text-[13px] leading-relaxed text-ink-500">{sub}</p>
          </div>
          {right && <div className="shrink-0">{right}</div>}
        </div>
      </div>
    </div>
  )
}
