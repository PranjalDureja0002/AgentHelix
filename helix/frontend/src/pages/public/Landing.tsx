import { Link } from 'react-router-dom'
import {
  ArrowRight,
  Boxes,
  Cpu,
  Database,
  GitBranch,
  Layers,
  Lock,
  Plug,
  Radio,
  Share2,
  ShieldCheck,
  Sparkles,
  Users,
  Workflow,
} from 'lucide-react'
import { ASSETS } from '../../assets'
import { useReveal } from '../../lib/reveal'
import {
  IconAgentBuilder,
  IconEvals,
  IconHumanGoverned,
  IconLineage,
  IconMcp,
  IconObservability,
  IconOntology,
  IconTenancy,
} from './CapabilityIcons'
import { HelixBackdrop, LandingNav, ParallelogramField, UtilityBar } from './LandingChrome'
import { HeroStage } from './HeroStage'

/**
 * **PwC AgentHelix** — the Core Platform landing page.
 *
 * This page is about the *platform*, not Context Helix alone. AgentHelix is one
 * platform with two engines — Context Helix, which compiles governed meaning,
 * and Agent Builder, which orchestrates agents over it — and the page is
 * organised around that claim, because it is what distinguishes the product
 * from a catalogue on one side and an agent framework on the other.
 *
 * **Nothing here reads live data.** It is a home page: no KPI strip pulled from
 * the database, no counts, no health. A marketing surface that queries the
 * warehouse fails the moment the warehouse does, and the person it fails for is
 * a prospect rather than an operator. Every figure on this page is a property
 * of the architecture — true whether or not anything is running.
 */

const NAV = [
  { label: 'Platform', href: '#platform' },
  { label: 'Context Helix', href: '#helix' },
  { label: 'Agent Builder', href: '#agents' },
  { label: 'Trust', href: '#trust' },
  { label: 'Architecture', href: '#architecture' },
]

/**
 * What the platform does, as eight capabilities.
 *
 * **Icon-led, not number-led.** These replaced a strip of figures with a
 * paragraph under each — `26 ontology packs`, `0 rows copied`. Two things were
 * wrong with that. A visitor gets a few seconds here and four paragraphs is
 * more reading than the position earns; and naming vendors and counts on a
 * masthead dates the page the moment either changes, which turns the strongest
 * real estate on the site into a maintenance liability.
 *
 * A capability name is true for as long as the capability exists.
 *
 * **One line each, and it is a claim rather than a description.** "Approved by
 * a person, not merely logged" says what is different. "Human-in-the-loop
 * workflows" says what category it is in, which the reader already knew from
 * the heading.
 */
const CAPABILITIES = [
  {
    icon: <IconOntology />,
    label: 'Ontology & Context Graphs',
    line: 'Typed meaning, not undifferentiated chunks.',
  },
  {
    icon: <IconAgentBuilder />,
    label: 'Agent Builder',
    line: 'Compose, publish and version governed agents.',
  },
  {
    icon: <IconMcp />,
    label: 'MCP Native',
    line: 'Any agent consumes it — scoped and metered.',
  },
  {
    icon: <IconHumanGoverned />,
    label: 'Human Governed',
    line: 'Approved by a person, not merely logged.',
  },
  {
    icon: <IconObservability />,
    label: 'Observability',
    line: 'Every answer traceable to what produced it.',
  },
  {
    icon: <IconEvals />,
    label: 'Evaluations',
    line: 'Nothing ships without clearing its bar.',
  },
  {
    icon: <IconTenancy />,
    label: 'Multi-Tenancy',
    line: 'Isolation enforced in the database itself.',
  },
  {
    icon: <IconLineage />,
    label: 'Lineage & Provenance',
    line: 'Where every fact came from, end to end.',
  },
]

const HELIX_FEATURES = [
  {
    icon: <Sparkles size={19} />,
    title: 'Context Composer & Autopilot',
    body: 'Brief the platform in plain language. Autopilot reads the discovered schema first, then returns a reviewable composition plan — including what it will not do — before a single concept is written.',
  },
  {
    icon: <Share2 size={19} />,
    title: 'Knowledge graph & ontologies',
    body: 'Meaning compiles into a typed graph with seven edge families and a governed type registry — not undifferentiated vector chunks. Both business time and record time are carried, so history is a question with an answer.',
  },
  {
    icon: <Users size={19} />,
    title: 'Context Atlas & stewardship',
    body: 'Domain stewards verify, correct and certify. Every AI-authored concept arrives unverified, and editing a certified one resets it. Nothing reaches a production agent unchecked.',
  },
  {
    icon: <GitBranch size={19} />,
    title: 'Dev → Test → Prod gates',
    body: 'Meaning is versioned like software. A candidate is frozen, evaluated against a golden suite, and approved by somebody who did not author it before anything is served.',
  },
]

const AGENT_FEATURES = [
  {
    icon: <Workflow size={19} />,
    title: 'Low-code canvas',
    body: 'Drag-and-drop agent nodes, graph flows and tool bindings. A visual builder for branching agentic logic, under the same governance as everything else on the platform.',
  },
  {
    icon: <Plug size={19} />,
    title: 'MCP tool binding',
    body: 'Attach Context Helix products, databases and external APIs over the standard Model Context Protocol. One policy door, whichever transport an agent arrives on.',
  },
  {
    icon: <ShieldCheck size={19} />,
    title: 'Human-in-the-loop',
    body: 'Pause execution at high-risk steps for explicit approval. The approval is a governed act with a named human on it, not a callback somebody can disable.',
  },
  {
    icon: <Cpu size={19} />,
    title: 'IDE-native',
    body: 'Install into VS Code, Cursor, Claude Code or the web client. An agent gets the same governed context a person would, under its own grant.',
  },
]

const CATALOGUE = [
  { icon: <Database size={17} />, title: 'Connections', body: 'Warehouses, databases and document folders — read in place, never copied.' },
  { icon: <Cpu size={17} />, title: 'Models', body: 'Which models are allowed, under whose key, bound to which job.' },
  { icon: <Plug size={17} />, title: 'MCP servers', body: 'The hardened endpoints agents connect to, and the config they need.' },
  { icon: <Boxes size={17} />, title: 'Reference tools', body: 'Effective-dated FX, calendar and tax data behind deterministic arithmetic.' },
  { icon: <Layers size={17} />, title: 'Type registry', body: 'The node and edge types the organisation sanctions — a registry, not an enum.' },
  { icon: <Share2 size={17} />, title: 'Internal exchange', body: 'Finished products other teams published, with their trust signals.' },
]

const TRUST = [
  {
    icon: <Lock size={18} />,
    title: 'Maker ≠ checker',
    body: 'You cannot approve your own request. Enforced by a database constraint comparing two identities, not by a permission string an administrator could grant.',
  },
  {
    icon: <ShieldCheck size={18} />,
    title: 'The ledger is immutable',
    body: 'Append-only and hash-chained — unalterable even by a Super Admin. Altering one row invalidates every entry after it, so verification is a scan rather than a trust exercise.',
  },
  {
    icon: <GitBranch size={18} />,
    title: 'Inference proposes, never asserts',
    body: 'Everything the reasoner derives lands as a proposal naming the rule that produced it. Explainability is the product, so propose-only is permanent rather than a phase.',
  },
  {
    icon: <Radio size={18} />,
    title: 'Data flows; meaning waits',
    body: 'A changed row updates freshness silently. A changed column opens a review, because a new column is new meaning and applying it unreviewed is how a lake starts answering differently.',
  },
]

const UNITS = [
  { name: 'Context Core', body: 'Graph, ontology, retrieval, attestation and the compile pipeline.' },
  { name: 'Agent Runtime', body: 'Orchestration, tool binding, guardrails and the approval nodes.' },
  { name: 'Gateway', body: 'The public door — ask, primitives, MCP and the policy enforcement point.' },
  { name: 'Workers', body: 'Derivation, embedding, freshness sweeps and quality snapshots.' },
  { name: 'Sandbox', body: 'The attester. No platform credentials, no egress, no model.' },
  { name: 'Studio', body: 'The console both engines are operated from.' },
]

export function Landing() {
  useReveal()

  return (
    <div className="min-h-screen bg-white font-sans text-ink-800 [overflow-x:clip]">
      <UtilityBar />
      <LandingNav links={NAV} />
      <Hero />
      <Pillars />
      <Engines />
      <HelixEngine />
      <AgentEngine />
      <CatalogueBand />
      <Trust />
      <Architecture />
      <CallToAction />
      <Footer />
    </div>
  )
}

// ---------------------------------------------------------------------------
function Hero() {
  return (
    <section className="relative overflow-hidden bg-white">
      {/* `overflow-hidden` is correct again: nothing overhangs the band now.
          The earlier version had an answer card breaking the bottom edge, which
          landed on the figures below it. */}
      <div className="grid w-full grid-cols-1 items-stretch lg:h-[560px] lg:grid-cols-[minmax(0,42fr)_minmax(0,58fr)] lg:pr-10 xl:h-[600px] xl:pr-14">
        {/* The copy keeps the container's left edge even though the grid is now
            full width — `max()` pins it to the 1440px gutter on a wide screen and
            falls back to a fixed inset on a narrow one. Without this the text
            would slide to the viewport edge as the window grows. */}
        <div
          className="relative z-20 flex flex-col justify-center px-6 py-14 lg:py-0 lg:pr-14"
          style={{ paddingLeft: 'max(2rem, calc((100vw - 1440px) / 2 + 2.5rem))' }}
        >
          <div className="w-full max-w-[560px]">
            <div className="mb-6 flex items-center gap-3">
              <span className="para-rule" />
              <span className="text-[10.5px] font-semibold uppercase tracking-[0.2em] text-brand-600">
                Enterprise AI Engine &amp; Context Fabric
              </span>
            </div>

            <h1 className="font-serif text-[40px] font-normal leading-[1.04] tracking-[-0.016em] text-pwc-ink sm:text-[50px] lg:text-[54px] xl:text-[60px]">
              PwC <span className="text-pwc-logo-bright">AgentHelix</span>
              <br />
              <span className="font-light italic text-ink-500">The Context &amp; Agent Fabric</span>
            </h1>

            <p className="mt-6 max-w-lg text-[16.5px] leading-relaxed text-ink-600 sm:text-[18px]">
              Unifying governed enterprise context with autonomous multi-agent orchestration. Read
              data where it lives, compile verified business meaning, and deploy active AI workflows
              with complete auditability.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-4">
              <Link to="/signin" className="btn-pwc group">
                Sign in
                <ArrowRight
                  size={16}
                  className="transition-transform duration-300 group-hover:translate-x-1"
                />
              </Link>
              <a href="#platform" className="btn-pwc-ghost">
                Explore the platform
              </a>
            </div>
          </div>
        </div>

        {/* The stage. A platform's landing page that never shows the platform
            is describing rather than demonstrating. */}
        <div className="relative z-10 min-h-[380px] lg:min-h-0">
          <HeroStage />
        </div>
      </div>
    </section>
  )
}

// ---------------------------------------------------------------------------
/** The capability band. Icon-led, in the peach. */
function Pillars() {
  return (
    <section className="relative overflow-hidden bg-pwc-peach py-16 sm:py-20">
      <ParallelogramField className="opacity-50" />
      <div className="relative z-10 mx-auto max-w-[1440px] px-6 lg:px-10">
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          {CAPABILITIES.map((c, i) => (
            <div
              key={c.label}
              className="reveal group flex flex-col items-center rounded-xl bg-white/55 px-4 py-7 text-center transition-colors duration-300 hover:bg-white/85"
              style={{ transitionDelay: `${i * 55}ms` }}
            >
              <span className="transition-transform duration-500 ease-swift group-hover:scale-[1.07]">
                {c.icon}
              </span>
              <div className="mt-4 text-[12.5px] font-bold uppercase tracking-[0.08em] text-pwc-ink">
                {c.label}
              </div>
              <p className="mt-1.5 max-w-[26ch] text-[12px] leading-relaxed text-ink-600">
                {c.line}
              </p>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}

// ---------------------------------------------------------------------------
/** The claim the whole page rests on: one platform, two engines. */
function Engines() {
  return (
    <section id="platform" className="bg-white py-24 sm:py-28">
      <div className="mx-auto max-w-[1440px] px-6 lg:px-10">
        <div className="reveal mx-auto max-w-3xl text-center">
          <span className="text-[10.5px] font-semibold uppercase tracking-[0.2em] text-brand-600">
            The Core Platform
          </span>
          <h2 className="mt-4 font-serif text-[34px] leading-[1.12] text-pwc-ink sm:text-[46px]">
            One platform. Two powerhouse engines.
          </h2>
          <p className="mt-5 text-[16px] leading-relaxed text-ink-600">
            Most enterprises buy a catalogue that describes data and a framework that runs agents,
            then discover the two never meet. AgentHelix is one system: the meaning an agent needs
            and the runtime it acts in, under a single governance model.
          </p>
        </div>

        <div className="mt-14 grid gap-6 lg:grid-cols-2">
          <EngineCard
            kicker="Context engine"
            title="Context Helix"
            body="Reads your systems of record in place and compiles them into an ontology-grounded knowledge graph a human has verified. Serves it to any consumer with citations, masking and an immutable record of every answer."
            points={[
              'Read-in-place connectors — no row is copied out',
              'Typed knowledge graph with bitemporal history',
              'Context Atlas for human domain stewardship',
              'Dev → Test → Prod release gates on meaning',
            ]}
            href="#helix"
          />
          <EngineCard
            kicker="Action engine"
            title="Agent Builder"
            body="The orchestration studio. Compose autonomous agents and multi-agent teams over governed context, with human-in-the-loop approval nodes wired into live enterprise workflows."
            points={[
              'Visual multi-agent workflow canvas',
              'Native Model Context Protocol tooling',
              'Real-time guardrails and topic controls',
              'IDE-native — VS Code, Cursor, Claude Code',
            ]}
            href="#agents"
          />
        </div>
      </div>
    </section>
  )
}

function EngineCard({
  kicker,
  title,
  body,
  points,
  href,
}: {
  kicker: string
  title: string
  body: string
  points: string[]
  href: string
}) {
  return (
    <a href={href} className="card-pwc reveal group block p-8 sm:p-10">
      {/* The brand's own geometry rather than a photograph at 8% opacity —
          which is a photograph nobody can see. Two planes drift apart on
          hover, so the card acknowledges the pointer without moving anything
          a reader is trying to read. */}
      <span
        aria-hidden
        className="pointer-events-none absolute -right-10 -top-6 block h-24 w-64 bg-pwc-logo-bright/[0.10] transition-transform duration-[900ms] ease-swift group-hover:translate-x-3 group-hover:scale-105"
        style={{ clipPath: 'polygon(20% 0%, 100% 0%, 80% 100%, 0% 100%)' }}
      />
      <span
        aria-hidden
        className="pointer-events-none absolute -right-4 top-14 block h-14 w-40 bg-pwc-logo-bright/[0.07] transition-transform duration-[900ms] ease-swift group-hover:-translate-x-2"
        style={{ clipPath: 'polygon(20% 0%, 100% 0%, 80% 100%, 0% 100%)' }}
      />
      <div className="relative">
        <span className="bg-pwc-logo-bright/10 px-3 py-1 text-[10.5px] font-bold uppercase tracking-[0.1em] text-brand-600">
          {kicker}
        </span>
        <h3 className="mt-6 font-serif text-[30px] leading-tight text-pwc-ink sm:text-[36px]">
          {title}
        </h3>
        <p className="mt-4 max-w-xl text-[14px] leading-relaxed text-ink-600">{body}</p>
        <ul className="mt-7 space-y-2.5">
          {points.map((p) => (
            <li key={p} className="flex items-start gap-2.5 text-[13px] text-ink-700">
              <span className="mt-[7px] h-1.5 w-1.5 shrink-0 bg-pwc-logo-bright" />
              {p}
            </li>
          ))}
        </ul>
        <span className="mt-8 inline-flex items-center gap-2 text-[13px] font-semibold text-brand-600">
          Explore
          <ArrowRight
            size={14}
            className="transition-transform duration-300 group-hover:translate-x-1"
          />
        </span>
      </div>
    </a>
  )
}

// ---------------------------------------------------------------------------
function HelixEngine() {
  return (
    <FeatureBand
      id="helix"
      kicker="Context engine"
      title="Meaning, compiled and verified"
      lead="Rather than shredding documents into unverified vector chunks, Helix compiles business meaning into a typed knowledge graph — carrying both business time and record time, so “what did the policy say in March, as we understood it in April?” is a real question with a real answer."
      features={HELIX_FEATURES}
      art={ASSETS.banner2.src}
      flip={false}
    />
  )
}

function AgentEngine() {
  // banner1, not banner4: banner4 is 800×267 — a 3:1 frame — and the band's
  // window is 16/10, so `object-cover` would crop away 47% of its width.
  // banner1 is 16/9 and lands almost exactly.
  return (
    <FeatureBand
      id="agents"
      kicker="Action engine"
      title="Agents that act on governed ground"
      lead="An agent is only as trustworthy as the context it reasons over. Agent Builder composes autonomous workflows on top of the verified graph, with approval nodes at the steps that warrant a human and guardrails that fire before an answer leaves."
      features={AGENT_FEATURES}
      art={ASSETS.banner1.src}
      flip
      surface="mist"
    />
  )
}

function FeatureBand({
  id,
  kicker,
  title,
  lead,
  features,
  art,
  flip,
  surface = 'white',
}: {
  id: string
  kicker: string
  title: string
  lead: string
  features: { icon: React.ReactNode; title: string; body: string }[]
  art: string
  flip: boolean
  surface?: 'white' | 'mist'
}) {
  return (
    <section
      id={id}
      className={`border-t border-ink-900/[0.07] py-24 sm:py-28 ${
        surface === 'mist' ? 'bg-pwc-mist' : 'bg-white'
      }`}
    >
      <div className="mx-auto max-w-[1440px] px-6 lg:px-10">
        <div className="grid items-center gap-12 lg:grid-cols-12">
          <div className={`reveal lg:col-span-5 ${flip ? 'lg:order-2 lg:col-start-8' : ''}`}>
            <span className="text-[10.5px] font-semibold uppercase tracking-[0.2em] text-brand-600">
              {kicker}
            </span>
            <h2 className="mt-4 font-serif text-[32px] leading-[1.12] text-pwc-ink sm:text-[42px]">
              {title}
            </h2>
            <p className="mt-5 text-[15.5px] leading-relaxed text-ink-600">{lead}</p>
          </div>

          <div className={`lg:col-span-6 ${flip ? 'lg:order-1 lg:col-start-1' : 'lg:col-start-7'}`}>
            <div className="media-zoom reveal aspect-[16/10] border border-ink-900/[0.08]">
              <img src={art} alt="" aria-hidden />
              <div
                aria-hidden
                className="absolute bottom-0 left-0 h-7 w-1/2 -translate-x-6 bg-pwc-logo-bright"
                style={{ clipPath: 'polygon(20% 0%, 100% 0%, 80% 100%, 0% 100%)' }}
              />
            </div>
          </div>
        </div>

        <div className="mt-14 grid gap-6 sm:grid-cols-2">
          {features.map((f, i) => (
            <div
              key={f.title}
              className="card-pwc reveal p-6"
              style={{ transitionDelay: `${i * 70}ms` }}
            >
              <span className="flex h-10 w-10 items-center justify-center bg-pwc-logo-bright/10 text-brand-600">
                {f.icon}
              </span>
              <h4 className="mt-4 text-[15.5px] font-bold text-pwc-ink">{f.title}</h4>
              <p className="mt-2 text-[13px] leading-relaxed text-ink-600">{f.body}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}

// ---------------------------------------------------------------------------
/** The approved supply chain — one governance model across the AI plane. */
function CatalogueBand() {
  return (
    <section className="relative isolate overflow-hidden border-t border-ink-900/[0.07] bg-white py-24 sm:py-28">
      <HelixBackdrop opacity={0.16} />

      <div className="relative z-10 mx-auto max-w-[1440px] px-6 lg:px-10">
        <div className="reveal mx-auto max-w-3xl text-center">
          <span className="text-[10.5px] font-semibold uppercase tracking-[0.2em] text-brand-600">
            The Catalogue
          </span>
          <h2 className="mt-4 font-serif text-[32px] leading-[1.12] text-pwc-ink sm:text-[44px]">
            One governance model, whole supply chain
          </h2>
          <p className="mt-5 text-[15.5px] leading-relaxed text-ink-600">
            A model endpoint, a data source, an MCP server and a tax table are each registered,
            owned and revocable the same way. A platform that governs context but not the models
            reading it is only half governed.
          </p>
        </div>

        <div className="mt-14 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {CATALOGUE.map((c, i) => (
            <div
              key={c.title}
              className="card-pwc reveal p-6"
              style={{ transitionDelay: `${i * 60}ms` }}
            >
              <div className="flex items-center gap-3">
                <span className="flex h-9 w-9 items-center justify-center bg-pwc-logo-bright/10 text-brand-600">
                  {c.icon}
                </span>
                <h4 className="text-[14.5px] font-bold text-pwc-ink">{c.title}</h4>
              </div>
              <p className="mt-3 text-[13px] leading-relaxed text-ink-600">{c.body}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}

// ---------------------------------------------------------------------------
function Trust() {
  return (
    <section id="trust" className="border-t border-ink-900/[0.07] bg-pwc-mist py-24 sm:py-28">
      <div className="mx-auto max-w-[1440px] px-6 lg:px-10">
        <div className="reveal mx-auto max-w-3xl text-center">
          <span className="text-[10.5px] font-semibold uppercase tracking-[0.2em] text-brand-600">
            The trust fabric
          </span>
          <h2 className="mt-4 font-serif text-[32px] leading-[1.12] text-pwc-ink sm:text-[44px]">
            Provable by design. Ready for audit.
          </h2>
          <p className="mt-5 text-[15.5px] leading-relaxed text-ink-600">
            Four guarantees no configuration may remove — not even a Super Admin. They are enforced
            in the schema and the approval engine, not in a settings page.
          </p>
        </div>

        <div className="mt-14 grid gap-5 sm:grid-cols-2">
          {TRUST.map((g, i) => (
            <div
              key={g.title}
              className="card-pwc reveal p-7"
              style={{ transitionDelay: `${i * 70}ms` }}
            >
              <div className="flex items-center gap-3">
                <span className="flex h-10 w-10 items-center justify-center bg-pwc-logo-bright/10 text-brand-600">
                  {g.icon}
                </span>
                <h4 className="text-[15.5px] font-bold text-pwc-ink">{g.title}</h4>
              </div>
              <p className="mt-3 text-[13.5px] leading-relaxed text-ink-600">{g.body}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}

// ---------------------------------------------------------------------------
function Architecture() {
  return (
    <section id="architecture" className="border-t border-ink-900/[0.07] bg-white py-24 sm:py-28">
      <div className="mx-auto max-w-[1440px] px-6 lg:px-10">
        <div className="grid items-start gap-12 lg:grid-cols-12">
          <div className="reveal lg:col-span-5">
            <span className="text-[10.5px] font-semibold uppercase tracking-[0.2em] text-brand-600">
              Deployment
            </span>
            <h2 className="mt-4 font-serif text-[32px] leading-[1.12] text-pwc-ink sm:text-[42px]">
              A modular core, deployable where you are
            </h2>
            <p className="mt-5 text-[15.5px] leading-relaxed text-ink-600">
              Separately deployable units behind one control plane — so an organisation can adopt
              the context engine alone, the agent engine alone, or both. Azure, AWS, GCP or
              on-premises.
            </p>
            <Link to="/signin" className="btn-pwc group mt-8">
              Sign in to the Studio
              <ArrowRight
                size={16}
                className="transition-transform duration-300 group-hover:translate-x-1"
              />
            </Link>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:col-span-6 lg:col-start-7">
            {UNITS.map((u, i) => (
              <div
                key={u.name}
                className="card-pwc reveal p-5"
                style={{ transitionDelay: `${i * 60}ms` }}
              >
                <div className="font-mono text-[12.5px] font-bold text-pwc-ink">{u.name}</div>
                <p className="mt-1.5 text-[12.5px] leading-relaxed text-ink-500">{u.body}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  )
}

// ---------------------------------------------------------------------------
function CallToAction() {
  return (
    <section className="relative overflow-hidden bg-pwc-peach py-20 sm:py-24">
      <ParallelogramField className="opacity-55" />
      <div className="relative z-10 mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-10 px-6 lg:px-10">
        <div className="reveal max-w-2xl">
          <h2 className="font-serif text-[30px] leading-[1.14] text-pwc-ink sm:text-[40px]">
            Every answer carries its provenance.
          </h2>
          <p className="mt-4 text-[15.5px] leading-relaxed text-ink-600">
            Who asked, what was answered, from which version, under whose grant, and what was masked
            — recorded permanently, and verifiable by anyone holding the ledger capability.
          </p>
        </div>
        <Link to="/signin" className="btn-pwc group reveal">
          Sign in
          <ArrowRight
            size={16}
            className="transition-transform duration-300 group-hover:translate-x-1"
          />
        </Link>
      </div>
      <div
        aria-hidden
        className="pointer-events-none absolute bottom-0 left-0 h-9 w-1/2 -translate-x-16 translate-y-2 bg-pwc-logo-bright"
        style={{ clipPath: 'polygon(20% 0%, 100% 0%, 80% 100%, 0% 100%)' }}
      />
    </section>
  )
}

// ---------------------------------------------------------------------------
function Footer() {
  return (
    <footer className="border-t border-ink-900/[0.08] bg-white py-12">
      <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-6 px-6 lg:px-10">
        <div className="flex items-center gap-4">
          <img src={ASSETS.pwcWordmark.src} alt="PwC" className="h-7 w-auto" />
          <span className="border-l border-ink-900/[0.12] pl-4 font-serif text-[15px] font-bold text-pwc-ink">
            AgentHelix
          </span>
        </div>
        <p className="text-[11.5px] text-ink-400">
          © 2026 PwC. All rights reserved. PwC refers to the PwC network and/or one or more of its
          member firms.
        </p>
      </div>
    </footer>
  )
}
