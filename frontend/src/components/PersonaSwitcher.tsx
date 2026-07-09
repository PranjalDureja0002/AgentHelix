import { ChevronsUpDown } from 'lucide-react'
import { PERSONAS, useSession } from '../lib/session'
import { TONE_HEX } from '../lib/hues'

const ROLE_TONE: Record<string, string> = {
  admin: TONE_HEX.human ?? '#7c5cdb',
  creator: '#2f6dff',
  owner: TONE_HEX.ok ?? '#1aa251',
  steward: TONE_HEX.warn ?? '#c77b08',
  consumer: TONE_HEX.info ?? '#1d84d6',
  auditor: TONE_HEX.muted ?? '#697079',
}

// Dev "act as" persona switcher — drives the X-User-Email header on every call.
export function PersonaSwitcher() {
  const { persona, setPersona } = useSession()
  const hex = ROLE_TONE[persona.role] ?? '#697079'

  return (
    <label className="relative flex items-center gap-2 rounded-lg border border-ink-900/[0.08] bg-white px-2.5 py-1.5 shadow-card-soft">
      <span className="h-2 w-2 shrink-0 rounded-full" style={{ background: hex }} />
      <span className="hidden text-[9.5px] font-semibold uppercase tracking-[0.14em] text-ink-400 sm:inline">
        Acting as
      </span>
      <select
        aria-label="Act as persona"
        value={persona.email}
        onChange={(e) => {
          const p = PERSONAS.find((x) => x.email === e.target.value)
          if (p) setPersona(p)
        }}
        className="cursor-pointer appearance-none bg-transparent pr-4 text-[12.5px] font-semibold text-ink-900 focus:outline-none"
      >
        {PERSONAS.map((p) => (
          <option key={p.email} value={p.email}>
            {p.name} · {p.role}
          </option>
        ))}
      </select>
      <ChevronsUpDown size={13} className="pointer-events-none -ml-3 text-ink-400" />
    </label>
  )
}
