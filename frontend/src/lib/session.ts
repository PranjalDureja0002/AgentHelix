// Current-persona session (dev auth). The chosen persona's email is sent as the
// X-User-Email header on every API call, so the backend RBAC + sensitivity gates
// are demonstrable by switching who you are.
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

const KEY = 'cortex.persona.email'
const savedEmail = typeof localStorage !== 'undefined' ? localStorage.getItem(KEY) : null
const initial = PERSONAS.find((p) => p.email === savedEmail) ?? PERSONAS[1] // default: Creator

type SessionState = {
  persona: Persona
  setPersona: (p: Persona) => void
}

export const useSession = create<SessionState>((set) => ({
  persona: initial,
  setPersona: (p) => {
    try {
      localStorage.setItem(KEY, p.email)
    } catch {
      /* ignore */
    }
    set({ persona: p })
  },
}))

export const currentEmail = (): string => useSession.getState().persona.email
export const currentRole = (): string => useSession.getState().persona.role
