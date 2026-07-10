import { NavLink } from 'react-router-dom'
import { Cable, FolderKanban, LayoutDashboard, Map, MessagesSquare, Plug, RadioTower, Rocket, ScrollText, Share2, ShieldCheck } from 'lucide-react'
import { Logo } from '../components/Logo'
import { clsx } from '../lib/format'

export const TABS = [
  { to: 'overview', label: 'Overview', icon: LayoutDashboard },
  { to: 'connectors', label: 'Context Connect', icon: Cable },
  { to: 'projects', label: 'Context Foundry', icon: FolderKanban },
  { to: 'graph', label: 'Context Graph', icon: Share2 },
  { to: 'atlas', label: 'Context Atlas', icon: Map },
  { to: 'context-ops', label: 'Context Pulse', icon: RadioTower },
  { to: 'studio', label: 'Context Ops', icon: Rocket },
  { to: 'trust', label: 'Context Trust', icon: ShieldCheck },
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

      <div className="m-3 rounded-2xl border border-ink-900/[0.07] bg-paper-50 p-3.5">
        <div className="text-[10.5px] font-semibold uppercase tracking-[0.14em] text-ink-400">Knowledge layer</div>
        <div className="mt-1.5 text-[12.5px] font-semibold text-ink-800">OKF-native · git-backed</div>
        <div className="mt-0.5 text-[11px] leading-relaxed text-ink-400">
          No Neo4j. Governed by RBAC, human approval, and the Anti-Pattern Shield.
        </div>
      </div>
    </aside>
  )
}
