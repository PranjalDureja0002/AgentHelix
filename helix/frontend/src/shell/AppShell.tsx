import { useEffect, useMemo, useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
  ChevronDown,
  ChevronRight,
  LogOut,
  Menu,
  PanelLeftClose,
  Search,
  ShieldAlert,
  X,
} from 'lucide-react'
import { AREA_GROUPS, AREAS, type Area } from './nav'
import { ASSETS } from '../assets'
import { cx } from '../components/ui'
import { onPlatformCondition, type HelixError } from '../lib/http'
import { usePersisted, useResizable } from '../lib/panels'
import { PlatformState } from '../pages/states/PlatformStates'
import { useMe, useSession } from '../lib/session'
import { useAreas } from '../lib/capabilities'
import { CommandPalette } from './CommandPalette'
import { AutopilotPanel, AutopilotToggle } from './AutopilotPanel'

/**
 * The authenticated shell.
 *
 * A 56px bar that never scrolls away, carrying the four things that keep a
 * person oriented and accountable — scope breadcrumb, stage selector, command
 * palette, acting-binding chip — above a 252px rail holding the nine sections.
 *
 * **The stage selector is deliberately absent here.** Stages belong to a
 * product version, not to a Lake, so it renders inside Context Product context
 * only. A persistent global switcher would imply a "Draft Lake", which does not
 * exist — the Lake *is* Dev.
 */
export function AppShell() {
  const navigate = useNavigate()
  const me = useMe()
  const areaAccess = useAreas()
  const status = useSession((s) => s.status)
  const signOut = useSession((s) => s.signOut)
  const [paletteOpen, setPaletteOpen] = useState(false)
  // Rail layout is owned here so the desktop rail and the mobile drawer render
  // the same grouping rather than each persisting its own copy.
  const [railCollapsed, setRailCollapsed] = usePersisted('helix.rail.collapsed', false)
  const [shutGroups, setShutGroups] = usePersisted<string[]>('helix.rail.shut', [])
  const [navOpen, setNavOpen] = useState(false)
  // Docked, not modal: the Autopilot is a companion to whatever is on screen,
  // so the work stays visible beside it rather than behind it.
  const [autopilotOpen, setAutopilotOpen] = useState(false)
  // Width lives HERE rather than inside the panel, because the main column has
  // to reserve exactly as much room as the panel occupies. Two components
  // deriving that number independently is how they drift apart.
  const autopilot = useResizable({
    key: 'helix.autopilot.width',
    initial: 400,
    min: 320,
    max: 720,
    edge: 'left',
    label: 'Resize Autopilot',
  })

  // Guard the route, not the link: hiding a menu item is presentation, never
  // access control, so the shell itself refuses to render for an anonymous
  // session rather than trusting that no link was shown.
  useEffect(() => {
    if (status === 'anonymous' || status === 'expired') navigate('/signin', { replace: true })
  }, [status, navigate])

  // Platform-wide conditions — over quota, or a dependency down. Announced by
  // the HTTP layer and rendered here ONCE, rather than by each page that
  // happened to be the one to discover it.
  const [condition, setCondition] = useState<HelixError | null>(null)
  useEffect(() => onPlatformCondition(setCondition), [])
  // A route change is a deliberate act — clear the takeover so the person can
  // try somewhere else rather than being held on one screen.
  const { pathname } = useLocation()
  useEffect(() => setCondition(null), [pathname])

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setPaletteOpen((v) => !v)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  // A section appears when the acting binding reaches it. `none` is ABSENT
  // rather than greyed — a Consumer's short nav and a Super Admin's nine are the
  // access model made visible, and existence never leaks. Before the matrix
  // arrives every section renders, so the rail does not flicker from empty.
  const visible = useMemo(() => {
    const known = Object.keys(areaAccess).length > 0
    if (!known) return AREAS
    return AREAS.filter((a) => (areaAccess as Record<string, string>)[a.key] !== 'none')
  }, [areaAccess])

  if (status === 'booting') return <ShellSkeleton />

  return (
    <div className="flex min-h-screen bg-page text-ink-700 [overflow-x:clip]">
      <Rail
        areas={visible}
        collapsed={railCollapsed}
        setCollapsed={setRailCollapsed}
        shut={shutGroups}
        setShut={setShutGroups}
      />
      <div className="flex min-w-0 flex-1 flex-col">
        <TopBar
          me={me}
          onOpenNav={() => setNavOpen(true)}
          onSearch={() => setPaletteOpen(true)}
          onSignOut={signOut}
          autopilotOpen={autopilotOpen}
          onToggleAutopilot={() => setAutopilotOpen((v) => !v)}
        />
        <main
          // A CSS variable rather than an inline `paddingRight`, so the reserve
          // stays inside the `lg:` breakpoint — below it the panel overlays
          // full-width and the main column must NOT be indented behind it.
          style={{ '--ap-w': `${autopilot.size + 20}px` } as React.CSSProperties}
          className={cx(
            'mx-auto w-full max-w-[1360px] flex-1 px-5 py-6 sm:px-7',
            !autopilot.dragging && 'transition-[padding]',
            autopilotOpen && 'lg:pr-[var(--ap-w)]',
          )}
        >
          {/* The condition replaces the page rather than sitting above it: a
              screen that cannot load its data is not improved by being shown
              half-rendered beneath a banner explaining why. */}
          {condition ? (
            <PlatformState error={condition} onRetry={() => setCondition(null)} />
          ) : (
            <Outlet />
          )}
        </main>
      </div>
      {navOpen && (
        <MobileNav
          areas={visible}
          shut={shutGroups}
          setShut={setShutGroups}
          onClose={() => setNavOpen(false)}
        />
      )}
      {paletteOpen && <CommandPalette onClose={() => setPaletteOpen(false)} />}
      <AutopilotPanel
        open={autopilotOpen}
        onClose={() => setAutopilotOpen(false)}
        width={autopilot.size}
        dragging={autopilot.dragging}
        separatorProps={autopilot.separatorProps}
      />
    </div>
  )
}

// ---------------------------------------------------------------------------
/**
 * The navigation rail — collapsible, resizable, and it remembers.
 *
 * Three behaviours an enterprise shell is expected to have, and one decision
 * that shapes all of them:
 *
 * · **Collapse to icons.** On a 1366×768 laptop a 252px rail is 18% of the
 *   width, permanently. Collapsed it is 60px, and the section numbers keep
 *   working as labels because the ordering is part of the model rather than
 *   decoration.
 * · **Resize by dragging the edge**, 200–380px, with a real focusable
 *   separator so it is not mouse-only.
 * · **Collapsible groups**, following the taxonomy `nav.ts` already documents.
 *
 * The decision: **the active section's group cannot be collapsed shut.** A rail
 * that hides where you currently are is a rail that has lost its main job, so
 * the group containing the active route always renders open regardless of
 * stored state — and its disclosure control says so rather than silently
 * ignoring the click.
 */
const RAIL_COLLAPSED_W = 60

function Rail({
  areas,
  collapsed,
  setCollapsed,
  shut,
  setShut,
}: {
  areas: typeof AREAS
  collapsed: boolean
  setCollapsed: (f: (v: boolean) => boolean) => void
  shut: string[]
  setShut: (f: (v: string[]) => string[]) => void
}) {
  const rail = useResizable({
    key: 'helix.rail.width',
    initial: 252,
    min: 200,
    max: 380,
    edge: 'right',
    label: 'Resize navigation',
  })

  const width = collapsed ? RAIL_COLLAPSED_W : rail.size

  return (
    <aside
      style={{ width }}
      className={cx(
        'sticky top-0 z-40 hidden h-screen shrink-0 flex-col border-r border-ink-900/[0.07] bg-white lg:flex',
        // Animate the collapse, but never the drag — a transition on width
        // makes a resize feel like it is lagging the pointer.
        !rail.dragging && 'transition-[width] duration-200 ease-swift',
      )}
    >
      {/* The masthead carries the one piece of geometry that is genuinely PwC's
          — the parallelogram — as a rule under the wordmark rather than as a
          shape around it. Text inside a slanted box is unreadable at 12px. */}
      <div
        className={cx(
          'relative flex h-[56px] shrink-0 items-center overflow-hidden border-b border-ink-900/[0.06]',
          collapsed ? 'justify-center px-2' : 'gap-2.5 px-5',
        )}
      >
        <img
          src={ASSETS.pwcWordmark.src}
          alt="PwC"
          className={cx('w-auto shrink-0', collapsed ? 'h-5' : 'h-6')}
        />
        {!collapsed && (
          <span className="flex min-w-0 flex-col border-l border-ink-900/12 pl-2.5 leading-none">
            <span className="truncate font-serif text-[14.5px] font-bold tracking-tight text-ink-900">
              Context Helix
            </span>
            <span className="mt-[3px] font-mono text-[8.5px] font-semibold uppercase tracking-[0.12em] text-brand-500">
              Context Fabric
            </span>
          </span>
        )}
        <span
          className={cx(
            'para pointer-events-none absolute -bottom-px h-[2.5px] bg-pwc-logo-bright',
            collapsed ? 'left-1/2 w-7 -translate-x-1/2' : 'left-5 w-11',
          )}
        />
      </div>

      <RailNav areas={areas} collapsed={collapsed} shut={shut} setShut={setShut} />

      <button
        type="button"
        onClick={() => setCollapsed((v) => !v)}
        title={collapsed ? 'Expand navigation' : 'Collapse navigation'}
        aria-label={collapsed ? 'Expand navigation' : 'Collapse navigation'}
        className={cx(
          'flex shrink-0 items-center gap-2 border-t border-ink-900/[0.06] py-2 text-[11px] font-medium text-ink-400 transition-colors hover:bg-ink-900/[0.03] hover:text-ink-700',
          collapsed ? 'justify-center px-2' : 'px-4',
        )}
      >
        <PanelLeftClose
          size={15}
          className={cx('shrink-0 transition-transform duration-200 ease-swift', collapsed && 'rotate-180')}
        />
        {!collapsed && <span>Collapse</span>}
      </button>

      {/* The claim card is prose, and prose has no useful 60px rendering — so
          collapsed drops it rather than shrinking it into a mystery tile. */}
      <div className={cx('shrink-0 border-t border-ink-900/[0.06] p-3', collapsed && 'hidden')}>
        {/* Peach, not near-black. A photograph at 25% behind 10.5px type was
            unreadable anyway; the helix form carries the surface instead and
            the text sits on a flat tint where it can actually be read. */}
        <div className="relative overflow-hidden rounded-lg bg-pwc-peach p-3">
          <img
            src={ASSETS.helixArt.src}
            alt=""
            aria-hidden
            className="pointer-events-none absolute -bottom-6 -right-8 h-[190%] w-auto max-w-none opacity-[0.18] mix-blend-multiply"
          />
          <div className="relative">
            <div className="font-mono text-[9px] font-semibold uppercase tracking-[0.12em] text-brand-600">
              Read in place
            </div>
            <p className="mt-1 text-[10.5px] leading-snug text-ink-600">
              No rows are copied out. Every answer is ledgered.
            </p>
          </div>
          <div
            className="pointer-events-none absolute bottom-0 right-0 h-1.5 w-2/3 translate-x-3 bg-pwc-logo-bright"
            style={{ clipPath: 'polygon(20% 0%, 100% 0%, 80% 100%, 0% 100%)' }}
          />
        </div>
        <div className="mt-2.5 px-1 text-[9.5px] text-ink-300">© 2026 PwC · A PwC product</div>
      </div>

      {/* The drag handle. Collapsed there is nothing to resize, so it is absent
          rather than present-and-inert — a 60px rail dragged to 340px would
          simply be an expanded rail with the wrong state. */}
      {!collapsed && (
        <div
          {...rail.separatorProps}
          className={cx(
            'group absolute inset-y-0 right-0 z-10 w-[7px] translate-x-[3px] cursor-col-resize',
            'focus-visible:outline-none',
          )}
        >
          <span
            className={cx(
              'pointer-events-none absolute inset-y-0 left-1/2 w-[2px] -translate-x-1/2 transition-colors duration-150',
              rail.dragging
                ? 'bg-pwc-logo-bright'
                : 'bg-transparent group-hover:bg-pwc-logo-bright/50 group-focus-visible:bg-pwc-logo-bright',
            )}
          />
        </div>
      )}
    </aside>
  )
}

/**
 * The section list, shared by the desktop rail and the mobile drawer.
 *
 * One implementation rather than two, because a second copy is how a nav ends
 * up with a section on desktop that phone users cannot reach. Group open/shut
 * state is owned by the shell and passed in — two independently persisted
 * copies of the same preference would fight over the same storage key.
 */
function RailNav({
  areas,
  collapsed,
  shut,
  setShut,
  onNavigate,
}: {
  areas: typeof AREAS
  collapsed: boolean
  shut: string[]
  setShut: (f: (v: string[]) => string[]) => void
  onNavigate?: () => void
}) {
  const location = useLocation()

  // Only groups that actually have a reachable section. A Consumer whose
  // binding reaches nothing under `Configure` must not see an empty heading —
  // that leaks the existence of what they cannot reach.
  const groups = useMemo(
    () =>
      AREA_GROUPS.map((g) => ({ ...g, items: areas.filter((a) => a.group === g.key) })).filter(
        (g) => g.items.length > 0,
      ),
    [areas],
  )
  const ungrouped = useMemo(() => areas.filter((a) => a.group === null), [areas])

  const activeGroup = useMemo(() => {
    const hit = areas.find((a) => location.pathname.startsWith(a.to))
    return hit?.group ?? null
  }, [areas, location.pathname])

  return (
    <nav className="stagger flex flex-1 flex-col gap-0.5 overflow-y-auto overflow-x-hidden px-2.5 py-3">
      {groups.map((g) => {
        // The active group is pinned open — see the note on `Rail`.
        const pinned = g.key === activeGroup
        const open = pinned || !shut.includes(g.key)
        return (
          <div key={g.key} className="mb-0.5">
            {!collapsed ? (
              <button
                type="button"
                onClick={() =>
                  setShut((prev) =>
                    prev.includes(g.key) ? prev.filter((k) => k !== g.key) : [...prev, g.key],
                  )
                }
                disabled={pinned}
                aria-expanded={open}
                title={
                  pinned
                    ? 'This group holds the section you are in, so it stays open'
                    : open
                      ? `Collapse ${g.label}`
                      : `Expand ${g.label}`
                }
                className="group/h flex w-full items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[9.5px] font-bold uppercase tracking-[0.13em] text-ink-400 transition-colors hover:bg-ink-900/[0.03] hover:text-ink-600 disabled:cursor-default disabled:hover:bg-transparent"
              >
                <ChevronRight
                  size={11}
                  strokeWidth={2.5}
                  className={cx(
                    'shrink-0 transition-transform duration-200 ease-swift',
                    open && 'rotate-90',
                    pinned && 'opacity-35',
                  )}
                />
                <span className="truncate">{g.label}</span>
              </button>
            ) : (
              // Collapsed, a heading has nowhere to go — a hairline keeps the
              // grouping legible without pretending to be a label.
              <div className="mx-auto my-1.5 h-px w-6 bg-ink-900/[0.09]" />
            )}

            {(open || collapsed) &&
              g.items.map((a) => (
                <RailLink key={a.key} area={a} collapsed={collapsed} onNavigate={onNavigate} />
              ))}
          </div>
        )
      })}

      {ungrouped.length > 0 && (
        <div className={cx('mt-1 border-t border-ink-900/[0.06]', collapsed ? 'pt-2' : 'pt-2.5')}>
          {ungrouped.map((a) => (
            <RailLink key={a.key} area={a} collapsed={collapsed} onNavigate={onNavigate} />
          ))}
        </div>
      )}
    </nav>
  )
}

/**
 * The same navigation, below `lg`, as a dismissible drawer.
 *
 * Without this there is no way to change section on a phone or a narrow tablet
 * — the rail is `hidden lg:flex` and the top bar's only menu is the account
 * menu. Escape closes it, the backdrop closes it, and choosing a section closes
 * it, because a drawer that stays open over the page you just asked for is a
 * drawer you have to dismiss twice.
 */
function MobileNav({
  areas,
  shut,
  setShut,
  onClose,
}: {
  areas: typeof AREAS
  shut: string[]
  setShut: (f: (v: string[]) => string[]) => void
  onClose: () => void
}) {
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKey)
    // The page behind a drawer must not scroll under it.
    const prev = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      window.removeEventListener('keydown', onKey)
      document.body.style.overflow = prev
    }
  }, [onClose])

  return (
    <div className="fixed inset-0 z-50 lg:hidden">
      <div
        className="absolute inset-0 bg-ink-900/25 backdrop-blur-[1px]"
        onClick={onClose}
        aria-hidden
      />
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Navigation"
        className="absolute inset-y-0 left-0 flex w-[80%] max-w-[300px] animate-slide-in-left flex-col border-r border-ink-900/[0.08] bg-white shadow-overlay"
      >
        <div className="relative flex h-[56px] shrink-0 items-center gap-2.5 overflow-hidden border-b border-ink-900/[0.06] px-5">
          <img src={ASSETS.pwcWordmark.src} alt="PwC" className="h-6 w-auto shrink-0" />
          <span className="flex min-w-0 flex-col border-l border-ink-900/12 pl-2.5 leading-none">
            <span className="truncate font-serif text-[14.5px] font-bold tracking-tight text-ink-900">
              Context Helix
            </span>
          </span>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close navigation"
            className="btn btn-ghost ml-auto !p-1.5"
          >
            <X size={16} />
          </button>
          <span className="para pointer-events-none absolute -bottom-px left-5 h-[2.5px] w-11 bg-pwc-logo-bright" />
        </div>

        <RailNav areas={areas} collapsed={false} shut={shut} setShut={setShut} onNavigate={onClose} />
      </div>
    </div>
  )
}

/**
 * One rail entry, in both widths.
 *
 * Collapsed keeps the section NUMBER rather than only the icon. The numbering
 * encodes the rhythm of the work, so it is the one label that still carries
 * meaning at 60px — and eight icons with no text are otherwise a memory test.
 */
function RailLink({
  area,
  collapsed,
  onNavigate,
}: {
  area: Area
  collapsed: boolean
  onNavigate?: () => void
}) {
  return (
    <NavLink
      to={area.to}
      onClick={onNavigate}
      // Collapsed, the native tooltip is the only label — so it names the
      // section first and the question it answers second.
      title={collapsed ? `${area.label} — ${area.question}` : area.question}
      className={({ isActive }) =>
        cx('nav-link group', isActive && 'nav-link-active', collapsed && 'justify-center !gap-0 !px-0')
      }
    >
      {!collapsed && <span className="nav-num">{area.n}</span>}
      <area.icon
        size={16.5}
        strokeWidth={2}
        className="shrink-0 transition-transform duration-200 ease-swift group-hover:scale-110"
      />
      {!collapsed && <span className="truncate">{area.label}</span>}
      {collapsed && <span className="sr-only">{area.label}</span>}
    </NavLink>
  )
}

// ---------------------------------------------------------------------------
function TopBar({
  me,
  onOpenNav,
  onSearch,
  onSignOut,
  autopilotOpen,
  onToggleAutopilot,
}: {
  me: any
  onOpenNav: () => void
  onSearch: () => void
  onSignOut: () => void
  autopilotOpen: boolean
  onToggleAutopilot: () => void
}) {
  const loc = useLocation()
  const [menu, setMenu] = useState(false)

  // A rendered ltree path. Scopes the person holds no binding at are OMITTED,
  // not greyed — existence never leaks. One binding renders a static string.
  const crumbs: string[] = useMemo(() => {
    const scope = me?.scope_paths?.[0] ?? me?.active_scope ?? ''
    return String(scope).split('.').filter(Boolean)
  }, [me])

  const area = AREAS.find((a) => loc.pathname.startsWith(a.to))

  return (
    <header className="sticky top-0 z-30 h-[56px] shrink-0 border-b border-ink-900/[0.07] bg-white/85 backdrop-blur-xl">
      <div className="flex h-full items-center gap-3 px-5 sm:px-7">
        {/* Below `lg` the rail is hidden, so this is the ONLY way to change
            section. It sits first in the bar for the same reason it does in
            every app that has one — it is the control people reach for when
            they are lost. */}
        <button
          type="button"
          onClick={onOpenNav}
          aria-label="Open navigation"
          className="btn btn-ghost -ml-1.5 !p-1.5 lg:hidden"
        >
          <Menu size={18} />
        </button>
        <img src={ASSETS.pwcWordmark.src} alt="PwC" className="h-5 w-auto lg:hidden" />

        <nav className="hidden min-w-0 items-center gap-1.5 font-mono text-[11px] text-ink-400 md:flex">
          {crumbs.length === 0 ? (
            <span className="text-ink-300">no scope binding</span>
          ) : (
            crumbs.map((c, i) => (
              <span key={`${c}-${i}`} className="flex shrink-0 items-center gap-1.5">
                {i > 0 && <ChevronRight size={11} className="text-ink-200" />}
                <span className={i === crumbs.length - 1 ? 'font-semibold text-ink-700' : ''}>{c}</span>
              </span>
            ))
          )}
          {area && (
            <>
              <span className="mx-1 h-3 w-px bg-ink-900/12" />
              <span className="text-ink-500">{area.label}</span>
            </>
          )}
        </nav>

        <div className="ml-auto flex items-center gap-2.5">
          <AutopilotToggle open={autopilotOpen} onToggle={onToggleAutopilot} />
          <button
            onClick={onSearch}
            className="hidden items-center gap-2 border border-ink-900/[0.12] bg-white px-3 py-1.5 text-[12px] text-ink-400 transition-colors hover:border-ink-900/25 md:flex"
          >
            <Search size={13} />
            Search
            <kbd className="ml-3 border border-ink-900/10 bg-paper-100 px-1.5 py-px font-mono text-[9.5px] text-ink-400">
              ⌘K
            </kbd>
          </button>

          {/* The acting-binding chip: every action is stamped with the exact
              role that authorised it, so it is never ambiguous which one did. */}
          <div className="relative">
            <button
              onClick={() => setMenu((v) => !v)}
              className="flex items-center gap-2.5 border border-ink-900/[0.12] bg-white py-1.5 pl-2 pr-2.5 transition-colors hover:border-ink-900/25"
            >
              <span
                className="flex h-6 w-6 shrink-0 items-center justify-center text-[9.5px] font-bold text-white"
                style={{ background: 'linear-gradient(135deg,#D04A02,#EB8C00)' }}
              >
                {initialsOf(me)}
              </span>
              <span className="hidden text-left leading-tight sm:block">
                <span className="block text-[12px] font-semibold text-ink-900">
                  {me?.display_name ?? me?.email ?? 'Signing in…'}
                </span>
                <span className="block text-[10px] font-medium text-brand-600">
                  {(me?.role ?? '').replace(/_/g, ' ') || '—'}
                </span>
              </span>
              <ChevronDown size={13} className="text-ink-400" />
            </button>

            {menu && (
              <>
                <div className="fixed inset-0 z-40" onClick={() => setMenu(false)} />
                <div className="absolute right-0 z-50 mt-2 w-[300px] border border-ink-900/[0.12] bg-white shadow-overlay">
                  <div className="border-b border-ink-900/[0.06] bg-paper-50 px-4 py-3">
                    <div className="text-[10px] font-semibold uppercase tracking-[0.12em] text-ink-400">
                      Acting binding
                    </div>
                    <p className="mt-1 text-[11px] leading-snug text-ink-500">
                      One live binding per person. Breadth comes from the scope it sits at, never
                      from stacking roles.
                    </p>
                    {me?.scope_paths?.[0] && (
                      <div className="mt-2 truncate font-mono text-[10.5px] text-ink-600">
                        {me.scope_paths[0]}
                      </div>
                    )}
                  </div>
                  <button
                    onClick={() => {
                      setMenu(false)
                      void onSignOut()
                    }}
                    className="flex w-full items-center gap-2.5 px-4 py-2.5 text-left text-[12.5px] text-ink-700 transition-colors hover:bg-ink-900/[0.04]"
                  >
                    <LogOut size={14} className="text-ink-400" />
                    Sign out
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      </div>
    </header>
  )
}

function initialsOf(me: any): string {
  const src = me?.display_name ?? me?.email ?? ''
  return (
    String(src)
      .split(/[\s_.@]/)
      .filter(Boolean)
      .map((w: string) => w[0])
      .join('')
      .slice(0, 2)
      .toUpperCase() || '··'
  )
}

// ---------------------------------------------------------------------------
function ShellSkeleton() {
  return (
    <div className="flex min-h-screen bg-page">
      <div className="hidden w-[252px] shrink-0 border-r border-ink-900/[0.07] bg-white lg:block">
        <div className="h-[56px] border-b border-ink-900/[0.06]" />
        <div className="space-y-2 p-3">
          {Array.from({ length: 9 }).map((_, i) => (
            <div key={i} className="skeleton h-8 w-full" />
          ))}
        </div>
      </div>
      <div className="flex-1">
        <div className="h-[56px] border-b border-ink-900/[0.07] bg-white" />
        <div className="mx-auto max-w-[1360px] space-y-3 p-7">
          <div className="skeleton h-24 w-full" />
          <div className="skeleton h-64 w-full" />
        </div>
      </div>
    </div>
  )
}

/** Rendered when a route resolves but the binding does not permit it. */
export function AccessDenied({
  action,
  requiredBinding,
  scope,
}: {
  action?: string
  requiredBinding?: string
  scope?: string
}) {
  return (
    <div className="mx-auto max-w-2xl py-16">
      <div className="border border-warn/30 bg-warn/[0.05] p-8">
        <div className="flex items-center gap-3">
          <ShieldAlert size={20} className="text-warn" />
          <h1 className="font-serif text-[26px] text-ink-900">Access denied</h1>
        </div>
        <p className="mt-3 text-[13.5px] leading-relaxed text-ink-600">
          Your acting binding does not permit this. Nothing about the object itself is implied by
          this message — a valid-but-foreign identifier returns the same shape, so existence never
          leaks.
        </p>
        <dl className="mt-5 space-y-2 border-t border-warn/20 pt-4 font-mono text-[12px]">
          {action && (
            <div className="flex gap-3">
              <dt className="w-32 shrink-0 text-ink-400">action</dt>
              <dd className="text-ink-800">{action}</dd>
            </div>
          )}
          {requiredBinding && (
            <div className="flex gap-3">
              <dt className="w-32 shrink-0 text-ink-400">requires</dt>
              <dd className="font-semibold text-ink-900">{requiredBinding}</dd>
            </div>
          )}
          {scope && (
            <div className="flex gap-3">
              <dt className="w-32 shrink-0 text-ink-400">at scope</dt>
              <dd className="text-ink-800">{scope}</dd>
            </div>
          )}
        </dl>
      </div>
    </div>
  )
}
