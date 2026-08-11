import {
  Boxes,
  Gauge,
  Inbox,
  Layers,
  MessagesSquare,
  Rocket,
  ScrollText,
  Activity,
  Users,
  type LucideIcon,
} from 'lucide-react'

/**
 * The nine navigation sections.
 *
 * **Observability and Governance are ONE section**, by product decision.
 *
 * The specification argues for two, and the argument is real: they answer
 * different questions from different data with different guarantees —
 *
 * | | Observability | Governance |
 * |---|---|---|
 * | Asks | why was this **slow** | why was this **allowed** |
 * | Source | traces + metrics | the Decision Ledger |
 * | Completeness | ~2% sampled | total |
 * | Retention | 7–30 days | 13 months hot / 7 years WORM |
 * | Audience | engineers, on-call | auditors, risk, compliance |
 *
 * So the merge keeps them as distinct VIEWS inside one section rather than one
 * blended page. That preserves what the separation was protecting: a number in
 * an SLA report still comes from the ledger and never from a sampled trace, and
 * a `ledger.read` holder still sees only the governance views. What it gives up
 * is the guarantee that an auditor never *sees* a telemetry tab exists — which
 * is a smaller cost than a nav most people find confusing.
 *
 * The ordering encodes the rhythm of the work: 1–2 time-ordered (what is
 * happening, what is mine), 3–4 object-ordered (what I build, what I run),
 * 5–6 evidence-ordered (is it working, was it allowed), 7–8 configuration.
 * **Section 9 sits outside that taxonomy on purpose** — the Copilot is neither
 * build, serve, evidence nor config; it is consumption, and it is the section
 * most people in the organisation open most days.
 */
/**
 * Rail groups.
 *
 * These are not a new taxonomy — they are the one this file already documents
 * above, made visible. 1–2 are time-ordered, 3–4 object-ordered, 5 is evidence,
 * 6–7 configuration. Section 8 sits outside it deliberately: the Copilot is
 * neither build, serve, evidence nor config, so it carries `group: null` and
 * renders ungrouped at the foot of the rail rather than being filed under a
 * heading that would misdescribe it.
 */
export type GroupKey = 'now' | 'build' | 'evidence' | 'configure'

export interface AreaGroup {
  key: GroupKey
  label: string
}

/** Render order. A group with no reachable areas is not rendered at all. */
export const AREA_GROUPS: AreaGroup[] = [
  { key: 'now', label: 'Now' },
  { key: 'build', label: 'Build & run' },
  { key: 'evidence', label: 'Evidence' },
  { key: 'configure', label: 'Configure' },
]

export interface Area {
  key: string
  n: number
  to: string
  label: string
  icon: LucideIcon
  question: string
  /** Any one of these grants the section. The nav is permission-driven — never `role === 'x'`. */
  actions: string[]
  /**
   * Which rail group this sits in. **Required** — a new section must declare a
   * group rather than quietly disappearing from a grouped rail. `null` is the
   * explicit "outside the taxonomy" answer, not a default.
   */
  group: GroupKey | null
}

export const AREAS: Area[] = [
  {
    key: 'dashboard',
    n: 1,
    to: '/dashboard',
    label: 'Dashboard',
    icon: Gauge,
    question: 'What is happening, and what needs a human now?',
    actions: ['dashboard.read', 'lake.read', 'product.read'],
    group: 'now',
  },
  {
    key: 'work',
    n: 2,
    to: '/work',
    label: 'My Work',
    icon: Inbox,
    question: 'What is waiting for me?',
    actions: ['queue.read', 'approval.read', 'proposal.read'],
    group: 'now',
  },
  {
    key: 'lakes',
    n: 3,
    to: '/lakes',
    label: 'Lakes',
    icon: Layers,
    question: 'What I build — the cockpit for a domain and its products',
    actions: ['lake.read'],
    group: 'build',
  },
  {
    key: 'operations',
    n: 4,
    to: '/operations',
    label: 'Operations',
    icon: Rocket,
    question: 'What I run and serve — releases, products, grants, jobs',
    actions: ['product.read', 'release.read', 'grant.read', 'job.read'],
    group: 'build',
  },
  {
    key: 'observability',
    n: 5,
    to: '/observability',
    label: 'Observability & Governance',
    icon: ScrollText,
    question: 'Is it working, and was it allowed?',
    actions: ['trace.read', 'metric.read', 'readiness.read', 'ledger.read', 'audit.read'],
    group: 'evidence',
  },
  {
    key: 'catalogue',
    n: 6,
    to: '/catalogue',
    label: 'Catalogue',
    icon: Boxes,
    question: 'The approved models, sources, tools and packs',
    actions: ['connection.read', 'catalogue.read', 'model.read'],
    group: 'configure',
  },
  {
    key: 'administration',
    n: 7,
    to: '/administration',
    label: 'Administration',
    icon: Users,
    question: 'The people, their access, identity and quotas',
    actions: ['binding.read', 'user.read', 'org.read'],
    group: 'configure',
  },
  {
    key: 'copilot',
    n: 8,
    to: '/copilot',
    label: 'Copilot',
    icon: MessagesSquare,
    question: 'Ask the business a question',
    actions: ['copilot.ask', 'glossary.read'],
    group: null,
  },
]

/** The Lake Cockpit's tabs — lenses on one lake, never separate destinations. */
export const LAKE_TABS = [
  { to: '', label: 'Overview', end: true },
  { to: 'compose', label: 'Compose' },
  { to: 'graph', label: 'Graph' },
  { to: 'lineage', label: 'Lineage' },
  { to: 'atlas', label: 'Atlas' },
  { to: 'products', label: 'Products' },
  { to: 'pulse', label: 'Pulse' },
  { to: 'playground', label: 'Playground' },
  { to: 'settings', label: 'Settings' },
] as const


/**
 * **Where each persona lands after signing in.**
 *
 * Everyone signs in through the same door and then arrives somewhere
 * different, because a Reviewer wants a queue and a Consumer wants a search
 * box — and giving both a dashboard serves neither. Sending everyone to
 * `/dashboard` is not a neutral default: it puts a Reviewer one navigation away
 * from the only screen they use all day, and shows a Consumer a fleet view of
 * work they cannot reach.
 *
 * The landing is chosen by the ACTING BINDING, not by a stored preference, so
 * a person who switches scope lands where that binding belongs.
 */
export const LANDING_BY_ROLE: Record<string, string> = {
  // Their first responsibility is access, not the fleet.
  super_admin: '/administration',
  // The question is "where is my domain drifting", which the dashboard answers.
  domain_admin: '/dashboard',
  // The attention band is dominated by their own gates and grants.
  workspace_admin: '/dashboard',
  // Straight to the work.
  creator: '/lakes',
  // An inbox, not a dashboard: a queue with a claim button and the next item ready.
  reviewer: '/work',
  // A search box, and none of the workshop behind it.
  consumer: '/copilot',
}

/** The landing for an acting role, falling back to the dashboard. */
export function landingFor(role: string | null | undefined): string {
  return (role && LANDING_BY_ROLE[role]) || '/dashboard'
}
