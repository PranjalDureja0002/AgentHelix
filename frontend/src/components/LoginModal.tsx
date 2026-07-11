import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { ArrowRight, Building2, Loader2, Lock, Mail, User, X } from 'lucide-react'
import { useSession } from '../lib/session'
import { clsx } from '../lib/format'
import brandLockup from '../pwc-assets/newlogo.png'

const FLD = 'min-w-0 flex-1 bg-transparent text-[14px] text-ink-900 placeholder:text-ink-400 focus:outline-none'

export function LoginModal({ onClose, initialTab = 'login' }: { onClose: () => void; initialTab?: 'login' | 'signup' }) {
  const navigate = useNavigate()
  const login = useSession((s) => s.login)
  const loginAs = useSession((s) => s.loginAs)
  const [tab, setTab] = useState<'login' | 'signup'>(initialTab)
  const [username, setUsername] = useState('admin')
  const [password, setPassword] = useState('')
  const [err, setErr] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  function enter() {
    onClose()
    navigate('/app/analytics')
  }

  function submit(e: FormEvent) {
    e.preventDefault()
    setErr(null)
    setBusy(true)
    // brief delay to feel like a real sign-in
    window.setTimeout(() => {
      if (tab === 'signup') {
        loginAs('consumer@cortex.local')
        setBusy(false)
        enter()
        return
      }
      const ok = login(username, password)
      setBusy(false)
      if (ok) enter()
      else setErr('Invalid username or password.')
    }, 550)
  }

  return (
    <>
      <motion.div className="fixed inset-0 z-[60] bg-carbon-950/50 backdrop-blur-sm"
        initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose} />
      <motion.div className="fixed inset-0 z-[70] grid place-items-center p-4"
        initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
        <motion.div initial={{ scale: 0.96, y: 12 }} animate={{ scale: 1, y: 0 }} exit={{ scale: 0.96, y: 12 }}
          transition={{ type: 'spring', damping: 26, stiffness: 320 }}
          onClick={(e) => e.stopPropagation()}
          className="relative w-full max-w-[420px] overflow-hidden rounded-3xl border border-ink-900/[0.08] bg-white shadow-2xl">
          {/* banner */}
          <div className="relative overflow-hidden px-6 pb-5 pt-6" style={{ background: 'linear-gradient(120deg,#2f6dff 0%,#5a63e6 46%,#7c5cdb 100%)' }}>
            <div className="pointer-events-none absolute -right-10 -top-16 h-40 w-40 rounded-full bg-white/20 blur-2xl" />
            <button onClick={onClose} className="absolute right-4 top-4 rounded-lg p-1 text-white/70 transition-colors hover:bg-white/15 hover:text-white"><X size={18} /></button>
            <div className="relative inline-flex rounded-lg bg-white px-3 py-1.5 shadow-sm">
              <img src={brandLockup} alt="Context Helix" className="h-11 w-auto" />
            </div>
            <h2 className="relative mt-3.5 font-serif text-[23px] font-normal leading-tight text-white">
              {tab === 'login' ? 'Sign in to your workspace' : 'Request platform access'}
            </h2>
            <p className="relative mt-1 text-[12.5px] text-white/75">The enterprise context fabric — governed, provable, live.</p>
          </div>

          {/* tabs */}
          <div className="flex border-b border-ink-900/[0.06] px-6 pt-3">
            {(['login', 'signup'] as const).map((t) => (
              <button key={t} onClick={() => { setTab(t); setErr(null) }}
                className={clsx('relative -mb-px px-3 pb-2.5 text-[13px] font-semibold transition-colors',
                  tab === t ? 'text-ink-900' : 'text-ink-400 hover:text-ink-700')}>
                {t === 'login' ? 'Log in' : 'Sign up'}
                {tab === t && <span className="absolute inset-x-2 -bottom-px h-0.5 rounded-full bg-brand-500" />}
              </button>
            ))}
          </div>

          <form onSubmit={submit} className="space-y-3.5 p-6">
            {tab === 'signup' && (
              <>
                <Field icon={<User size={15} />}><input required placeholder="Full name" className={FLD} /></Field>
                <Field icon={<Building2 size={15} />}><input required placeholder="Company" className={FLD} /></Field>
                <Field icon={<Mail size={15} />}><input required type="email" placeholder="Work email" className={FLD} /></Field>
              </>
            )}
            {tab === 'login' && (
              <Field icon={<User size={15} />}>
                <input value={username} onChange={(e) => setUsername(e.target.value)} placeholder="Username" autoFocus className={FLD} />
              </Field>
            )}
            <Field icon={<Lock size={15} />}>
              <input value={password} onChange={(e) => setPassword(e.target.value)} type="password" placeholder="Password" className={FLD} />
            </Field>

            {err && <div className="rounded-lg border border-danger/25 bg-danger/[0.06] px-3 py-2 text-[12px] text-danger">{err}</div>}

            <button type="submit" disabled={busy}
              className="group flex w-full items-center justify-center gap-2 rounded-xl px-4 py-3 text-[14px] font-semibold text-white shadow-glow transition-transform hover:-translate-y-0.5 disabled:opacity-60"
              style={{ background: 'linear-gradient(115deg,#2f6dff,#5a63e6 50%,#7c5cdb)' }}>
              {busy ? <Loader2 size={16} className="animate-spin" /> : null}
              {tab === 'login' ? (busy ? 'Signing in…' : 'Sign in') : (busy ? 'Creating…' : 'Create account')}
              {!busy && <ArrowRight size={15} className="transition-transform group-hover:translate-x-0.5" />}
            </button>

          </form>
        </motion.div>
      </motion.div>
    </>
  )
}

function Field({ icon, children }: { icon: React.ReactNode; children: React.ReactNode }) {
  return (
    <label className="flex items-center gap-2.5 rounded-xl border border-ink-900/[0.1] bg-paper-50 px-3.5 py-3 transition-colors focus-within:border-brand-500/50 focus-within:bg-white">
      <span className="text-ink-400">{icon}</span>
      {children}
    </label>
  )
}
