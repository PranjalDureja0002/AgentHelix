import { NavLink } from 'react-router-dom'
import { BarChart3, Cable, FolderKanban, Map, MessagesSquare, Plug, RadioTower, Rocket, ScrollText, Share2 } from 'lucide-react'
import { Logo } from '../components/Logo'
import { clsx } from '../lib/format'
import platformArt from '../pwc-assets/iop1.png'

export const TABS = [
  { to: 'analytics', label: 'Context Analytics', icon: BarChart3 },
  { to: 'connectors', label: 'Context Connect', icon: Cable },
  { to: 'projects', label: 'Context Composer', icon: FolderKanban },
  { to: 'graph', label: 'Context Graph', icon: Share2 },
  { to: 'atlas', label: 'Context Atlas', icon: Map },
  { to: 'context-ops', label: 'Context Pulse', icon: RadioTower },
  { to: 'studio', label: 'Context Ops', icon: Rocket },
  { to: 'ledger', label: 'Decision Ledger', icon: ScrollText },
  { to: 'talk', label: 'Context Copilot', icon: MessagesSquare },
  { to: 'mcp', label: 'Context MCP Hub', icon: Plug },
]

export function Sidebar() {
  return (
    <aside className="sticky top-0 z-40 hidden h-screen w-[248px] shrink-0 flex-col border-r border-ink-900/[0.06] bg-white lg:flex">
      <div className="flex h-[68px] items-center px-5">
        <Logo size={26} />
      </div>

      <nav className="flex flex-col gap-0.5 px-3 pt-2">
        {TABS.map((t) => (
          <NavLink
            key={t.to}
            to={t.to}
            className={({ isActive }) => clsx('nav-link', isActive && 'nav-link-active')}
          >
            <t.icon size={17} strokeWidth={2} />
            {t.label}
          </NavLink>
        ))}
      </nav>

      <div className="flex-1" />

      <div className="m-3 space-y-1">
        <div className="relative flex items-center justify-center overflow-hidden rounded-2xl px-2 pb-2 pt-3">
          {/* ambient glow echoing the illustration's core */}
          <div className="pointer-events-none absolute left-1/2 top-[46%] h-36 w-36 -translate-x-1/2 -translate-y-1/2 rounded-full blur-2xl"
            style={{ background: 'radial-gradient(circle, rgba(124,92,219,0.30), rgba(47,109,255,0.15) 45%, transparent 72%)' }} />
          <img src={platformArt} alt="" draggable={false}
            className="relative w-[88%] animate-float select-none drop-shadow-[0_14px_24px_rgba(52,62,120,0.20)]" />
        </div>
        <div className="px-1 text-[10px] font-medium text-ink-300">© 2026 PwC. A PwC product.</div>
      </div>
    </aside>
  )
}
