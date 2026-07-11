import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { AnimatePresence, motion } from 'framer-motion'
import { Check, ChevronDown, LogOut, ShieldCheck, Users } from 'lucide-react'
import { PERSONAS, useSession } from '../lib/session'
import { clsx } from '../lib/format'

const ROLE_TONE: Record<string, string> = {
  admin: '#7c5cdb', creator: '#2f6dff', owner: '#1aa251', steward: '#c77b08', consumer: '#1d84d6', auditor: '#697079',
}
const ROLE_LABEL: Record<string, string> = {
  admin: 'Administrator', creator: 'Context Creator', owner: 'Product Owner',
  steward: 'Data Steward', consumer: 'Consumer', auditor: 'Compliance Auditor',
}
const initials = (name: string) =>
  name.split(/\s+/).filter(Boolean).slice(0, 2).map((s) => s[0]).join('').toUpperCase() || '?'

// Enterprise user menu — avatar button that opens a profile dropdown with an
// account/persona switcher (drives the X-User-Email header) and sign-out.
export function UserMenu() {
  const navigate = useNavigate()
  const { persona, setPersona, logout } = useSession()
  const [open, setOpen] = useState(false)
  const ref = useRef<HTMLDivElement>(null)
  const tone = ROLE_TONE[persona.role] ?? '#697079'

  useEffect(() => {
    if (!open) return
    const onDown = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false) }
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') setOpen(false) }
    document.addEventListener('mousedown', onDown)
    document.addEventListener('keydown', onKey)
    return () => { document.removeEventListener('mousedown', onDown); document.removeEventListener('keydown', onKey) }
  }, [open])

  function signOut() {
    setOpen(false)
    logout()
    navigate('/', { replace: true })
  }

  return (
    <div ref={ref} className="relative">
      <button onClick={() => setOpen((o) => !o)} aria-haspopup="menu" aria-expanded={open}
        className={clsx('flex items-center gap-2.5 rounded-full border bg-white py-1 pl-1 pr-2.5 shadow-card-soft transition-colors',
          open ? 'border-brand-500/40' : 'border-ink-900/[0.08] hover:border-ink-900/[0.16]')}>
        <span className="flex h-8 w-8 items-center justify-center rounded-full text-[12px] font-bold text-white shadow-glow"
          style={{ background: `linear-gradient(135deg,${tone},${tone}bb)` }}>{initials(persona.name)}</span>
        <span className="hidden text-left leading-tight sm:block">
          <span className="block text-[12.5px] font-semibold text-ink-900">{persona.name}</span>
          <span className="block text-[10px] font-medium uppercase tracking-wide" style={{ color: tone }}>{ROLE_LABEL[persona.role] ?? persona.role}</span>
        </span>
        <ChevronDown size={15} className={clsx('text-ink-400 transition-transform duration-200', open && 'rotate-180')} />
      </button>

      <AnimatePresence>
        {open && (
          <motion.div role="menu"
            initial={{ opacity: 0, y: -6, scale: 0.97 }} animate={{ opacity: 1, y: 0, scale: 1 }} exit={{ opacity: 0, y: -6, scale: 0.97 }}
            transition={{ duration: 0.14, ease: 'easeOut' }}
            className="absolute right-0 top-[calc(100%+10px)] z-50 w-72 origin-top-right overflow-hidden rounded-2xl border border-ink-900/[0.08] bg-white shadow-2xl">
            {/* profile header */}
            <div className="relative overflow-hidden px-4 py-4" style={{ background: `linear-gradient(120deg,${tone}18,transparent 70%)` }}>
              <div className="flex items-center gap-3">
                <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full text-[15px] font-bold text-white shadow-glow"
                  style={{ background: `linear-gradient(135deg,${tone},${tone}bb)` }}>{initials(persona.name)}</span>
                <div className="min-w-0">
                  <div className="truncate text-[14px] font-semibold text-ink-900">{persona.name}</div>
                  <div className="truncate text-[11.5px] text-ink-400">{persona.email}</div>
                </div>
              </div>
              <span className="mt-3 inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[10.5px] font-semibold"
                style={{ background: `${tone}18`, color: tone }}>
                <ShieldCheck size={11} />{ROLE_LABEL[persona.role] ?? persona.role}
              </span>
            </div>

            {/* persona switcher */}
            <div className="border-t border-ink-900/[0.06] px-2 py-2">
              <div className="flex items-center gap-1.5 px-2 pb-1 pt-1 text-[9.5px] font-semibold uppercase tracking-[0.14em] text-ink-400">
                <Users size={11} /> Switch persona
              </div>
              <div className="max-h-[228px] overflow-y-auto">
                {PERSONAS.map((p) => {
                  const pt = ROLE_TONE[p.role] ?? '#697079'
                  const active = p.email === persona.email
                  return (
                    <button key={p.email} role="menuitem" onClick={() => { setPersona(p); setOpen(false) }}
                      className={clsx('flex w-full items-center gap-2.5 rounded-lg px-2 py-1.5 text-left transition-colors hover:bg-paper-50', active && 'bg-paper-50')}>
                      <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-[10px] font-bold text-white"
                        style={{ background: pt }}>{initials(p.name)}</span>
                      <span className="min-w-0 flex-1">
                        <span className="block truncate text-[12.5px] font-medium text-ink-800">{p.name}</span>
                        <span className="block text-[10px] uppercase tracking-wide" style={{ color: pt }}>{ROLE_LABEL[p.role] ?? p.role}</span>
                      </span>
                      {active && <Check size={15} className="shrink-0 text-brand-500" />}
                    </button>
                  )
                })}
              </div>
            </div>

            {/* sign out */}
            <div className="border-t border-ink-900/[0.06] p-2">
              <button role="menuitem" onClick={signOut}
                className="flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-[12.5px] font-semibold text-danger transition-colors hover:bg-danger/[0.06]">
                <LogOut size={15} /> Sign out
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
