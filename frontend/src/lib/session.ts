// Current-persona session (dev auth). The chosen persona's email is sent as the
// X-User-Email header on every API call, so the backend RBAC + sensitivity gates
// are demonstrable by switching who you are. A lightweight front-end login gate
// picks the persona from a credential (demo only — no secrets, no backend change).
import { create } from 'zustand'

export type Persona = { email: string; name: string; role: string }

// Mirrors the personas the backend seeds (GET /personas).
export const PERSONAS: Persona[] = [
  { email: 'admin@cortex.local', name: 'Alex Rao', role: 'admin' },
  { email: 'maya.creator@cortex.local', name: 'Maya Sethi', role: 'creator' },
  { email: 'rahul.owner@cortex.local', name: 'Rahul Menon', role: 'owner' },
  { email: 'steward@cortex.local', name: 'Priya Nair', role: 'steward' },
  { email: 'consumer@cortex.local', name: 'Sales Consumer', role: 'consumer' },
  { email: 'auditor@cortex.local', name: 'Compliance Auditor', role: 'auditor' },
]

// Demo credentials → persona (all passwords are 12345 for the walkthrough).
export const CREDENTIALS: Record<string, { password: string; email: string }> = {
  admin: { password: '12345', email: 'admin@cortex.local' },
  maya: { password: '12345', email: 'maya.creator@cortex.local' },
  rahul: { password: '12345', email: 'rahul.owner@cortex.local' },
  priya: { password: '12345', email: 'steward@cortex.local' },
  consumer: { password: '12345', email: 'consumer@cortex.local' },
}

const KEY = 'cortex.persona.email'
const AUTH_KEY = 'cortex.authed'
const ls = typeof localStorage !== 'undefined' ? localStorage : null
const savedEmail = ls?.getItem(KEY) ?? null
const initial = PERSONAS.find((p) => p.email === savedEmail) ?? PERSONAS[0] // default: Admin
const savedAuth = ls?.getItem(AUTH_KEY) === '1'

type SessionState = {
  persona: Persona
  authed: boolean
  setPersona: (p: Persona) => void
  login: (username: string, password: string) => boolean
  loginAs: (email: string) => void
  logout: () => void
}

export const useSession = create<SessionState>((set) => ({
  persona: initial,
  authed: savedAuth,
  setPersona: (p) => {
    try { ls?.setItem(KEY, p.email) } catch { /* ignore */ }
    set({ persona: p })
  },
  login: (username, password) => {
    const c = CREDENTIALS[(username || '').trim().toLowerCase()]
    if (!c || c.password !== password) return false
    const p = PERSONAS.find((x) => x.email === c.email) ?? PERSONAS[0]
    try { ls?.setItem(KEY, p.email); ls?.setItem(AUTH_KEY, '1') } catch { /* ignore */ }
    set({ persona: p, authed: true })
    return true
  },
  loginAs: (email) => {
    const p = PERSONAS.find((x) => x.email === email) ?? PERSONAS[0]
    try { ls?.setItem(KEY, p.email); ls?.setItem(AUTH_KEY, '1') } catch { /* ignore */ }
    set({ persona: p, authed: true })
  },
  logout: () => {
    try { ls?.removeItem(AUTH_KEY) } catch { /* ignore */ }
    set({ authed: false })
  },
}))

export const currentEmail = (): string => useSession.getState().persona.email
export const currentRole = (): string => useSession.getState().persona.role
