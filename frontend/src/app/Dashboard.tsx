import { NavLink, Outlet } from 'react-router-dom'
import { Logo } from '../components/Logo'
import { UserMenu } from '../components/UserMenu'
import { Sidebar, TABS } from './Sidebar'
import { clsx } from '../lib/format'

export function Dashboard() {
  return (
    <div className="flex min-h-screen bg-page text-ink-700 [overflow-x:clip]">
      <Sidebar />

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 border-b border-ink-900/[0.06] bg-white/80 backdrop-blur-xl">
          <div className="flex h-[68px] items-center gap-3 px-4 sm:px-6">
            <div className="lg:hidden">
              <Logo size={26} />
            </div>
            <div className="hidden items-center gap-3 lg:flex">
              <span className="text-[12.5px] font-semibold tracking-tight text-ink-800">Enterprise Context Fabric</span>
              <span className="h-3.5 w-px bg-ink-900/10" />
              <span className="text-[11.5px] font-medium tracking-tight text-ink-400">Governed · Context-native</span>
            </div>
            <div className="ml-auto flex items-center gap-2.5">
              <UserMenu />
            </div>
          </div>
        </header>

        {/* mobile nav */}
        <div className="border-b border-ink-900/[0.06] bg-white/60 backdrop-blur lg:hidden">
          <nav className="no-scrollbar flex gap-1 overflow-x-auto px-4 sm:px-6">
            {TABS.map((t) => (
              <NavLink key={t.to} to={t.to} className={({ isActive }) => clsx('subtab', isActive && 'subtab-active')}>
                {({ isActive }) => (
                  <>
                    <t.icon size={14} strokeWidth={2} />
                    {t.label}
                    <span
                      className={clsx(
                        'absolute inset-x-2 -bottom-px h-0.5 rounded-full bg-brand-sheen transition-opacity',
                        isActive ? 'opacity-100' : 'opacity-0',
                      )}
                    />
                  </>
                )}
              </NavLink>
            ))}
          </nav>
        </div>

        <main className="mx-auto w-full max-w-[1320px] flex-1 px-4 py-6 sm:px-6 sm:py-8">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
