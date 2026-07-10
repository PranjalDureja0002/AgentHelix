import { NavLink, Outlet } from 'react-router-dom'
import { Logo } from '../components/Logo'
import { PersonaSwitcher } from '../components/PersonaSwitcher'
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
            <div className="hidden items-center gap-2.5 lg:flex">
              <span className="inline-flex items-center gap-2 rounded-full border border-ink-900/[0.07] bg-white px-3 py-1.5 shadow-[0_1px_2px_rgba(20,23,28,0.05)]">
                <span className="h-1.5 w-1.5 shrink-0 rounded-full" style={{ background: 'linear-gradient(115deg,#2f6dff,#7c5cdb,#e26fb0)' }} />
                <span className="text-[11.5px] font-semibold tracking-tight text-ink-700">Enterprise Context Fabric</span>
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-full border border-ink-900/[0.08] bg-paper-50 px-3 py-1.5 text-[11px] font-medium text-ink-500">
                HR &amp; Finance · OKF-native
              </span>
            </div>
            <div className="ml-auto flex items-center gap-2.5">
              <PersonaSwitcher />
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
