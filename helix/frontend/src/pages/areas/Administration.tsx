import { KeyRound, Lock, ShieldCheck, UserCog, Users } from 'lucide-react'
import { useMe } from '../../lib/session'

/** Persona labels. These name the ACCESS MODEL, not any person — identities
 *  come from the directory endpoint, never from a constant in the frontend. */
type Role = 'super_admin' | 'domain_admin' | 'workspace_admin' | 'creator' | 'reviewer' | 'consumer'
const ROLE_LABEL: Record<Role, string> = {
  super_admin: 'Super Admin',
  domain_admin: 'Domain Admin',
  workspace_admin: 'Ws Admin',
  creator: 'Creator',
  reviewer: 'Reviewer',
  consumer: 'Consumer',
}
import { Badge, Chip, NotBuilt, PageHeader, Section } from '../../components/ui'

/**
 * Administration — where the access model is operated.
 *
 * The four floors are the reason a journey can be trusted, and what makes them
 * safe is that they are **not permission strings the matrix could grant**. They
 * are enforced in the approval engine and the schema, which compare two
 * identities rather than reading a catalogue. There is no edit anywhere that
 * expresses *"Creator may approve their own promotion"*, because the engine
 * never asks the catalogue that question.
 */

const FLOORS = [
  {
    name: 'Maker ≠ checker',
    body: 'You cannot approve your own request. It survives delegation, cover and every temporary binding, because the engine compares two identities rather than reading a permission string.',
    proof: 'CHECK (approver_id <> author_id) on helix_proposals',
  },
  {
    name: 'The Ledger is immutable',
    body: 'Append-only and unalterable even by a Super Admin. Enforced two ways — a revoked privilege and a blocking trigger — because doing both leaves a trail.',
    proof: 'helix_make_immutable() + revoked UPDATE/DELETE',
  },
  {
    name: 'One live binding per person',
    body: 'Authority cannot be quietly widened by stacking roles. Breadth comes from moving the binding up a scope, never from holding two.',
    proof: 'partial unique index on live bindings',
  },
  {
    name: 'Nobody grades their own release',
    body: 'If the requester of a promotion also last changed the judge mapping or its calibration, the gate refuses and escalates.',
    proof: 'helix_ci_judge_family_collisions',
  },
]

const MATRIX: Array<{ action: string; cells: Record<Role, string> }> = [
  { action: 'Build in the Lake — compile, author, edit', cells: { super_admin: '●', domain_admin: '◐', workspace_admin: '●', creator: '●', reviewer: '●', consumer: '○' } },
  { action: 'Connect a new source', cells: { super_admin: 'A', domain_admin: 'A', workspace_admin: 'A', creator: 'M', reviewer: '○', consumer: '○' } },
  { action: 'Freeze Dev → Test', cells: { super_admin: 'A', domain_admin: 'A', workspace_admin: 'A', creator: 'M', reviewer: 'A', consumer: '○' } },
  { action: 'Promote Test → Prod', cells: { super_admin: 'A', domain_admin: 'A', workspace_admin: 'A', creator: 'M', reviewer: '○', consumer: '○' } },
  { action: 'Change Prod meaning (proposal)', cells: { super_admin: 'A', domain_admin: 'A', workspace_admin: 'A', creator: '○', reviewer: 'M', consumer: '○' } },
  { action: 'Grant a role binding', cells: { super_admin: 'A', domain_admin: 'A', workspace_admin: 'A', creator: '○', reviewer: '○', consumer: '○' } },
  { action: 'Reveal a source credential', cells: { super_admin: 'A', domain_admin: '○', workspace_admin: 'M', creator: 'M', reviewer: '○', consumer: '○' } },
  { action: 'Consume a Prod product', cells: { super_admin: '●', domain_admin: '●', workspace_admin: '●', creator: '●', reviewer: '●', consumer: '●' } },
]

const ROLES: Role[] = ['super_admin', 'domain_admin', 'workspace_admin', 'creator', 'reviewer', 'consumer']

export function Administration() {
  const me = useMe()
  const actingRole = (me?.role ?? '') as Role

  return (
    <div className="space-y-5 animate-fade-up">
      <PageHeader
        eyebrow="Administration"
        title="The people and their access"
        sub="Six human personas plus three non-persona identities. Breadth always comes from the scope a role is bound at — never from stacking roles, because a person holds exactly one live binding."
      />

      <Section
        title="The four floors"
        icon={<Lock size={15} />}
        sub="No configuration — not even a Super Admin — may collapse these."
      >
        <div className="grid gap-3 sm:grid-cols-2">
          {FLOORS.map((f) => (
            <div key={f.name} className="rounded-xl border border-ink-900/[0.07] bg-paper-50 p-4">
              <div className="flex items-center gap-2">
                <ShieldCheck size={14} className="text-brand-500" />
                <span className="text-[13px] font-semibold text-ink-900">{f.name}</span>
              </div>
              <p className="mt-1.5 text-[11.5px] leading-relaxed text-ink-500">{f.body}</p>
              <div className="mt-2 font-mono text-[10px] text-ink-300">{f.proof}</div>
            </div>
          ))}
        </div>
      </Section>

      <Section
        title="The action-permission matrix"
        icon={<UserCog size={15} />}
        sub="● self-serve · M may initiate (the maker) · A may approve (the checker) · ○ not available. A gated action always needs an M and a different A."
        bodyClass="p-0"
      >
        <div className="overflow-x-auto">
          <table className="tbl">
            <thead>
              <tr>
                <th>Action</th>
                {ROLES.map((r) => (
                  <th key={r} className="text-center">
                    <span className={r === actingRole ? 'text-brand-600' : ''}>
                      {ROLE_LABEL[r]}
                    </span>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {MATRIX.map((row) => (
                <tr key={row.action}>
                  <td className="text-[12.5px] text-ink-700">{row.action}</td>
                  {ROLES.map((r) => {
                    const v = row.cells[r]
                    return (
                      <td
                        key={r}
                        className={`text-center font-mono text-[13px] ${
                          r === actingRole ? 'bg-brand-500/[0.06]' : ''
                        } ${v === 'A' ? 'font-bold text-brand-600' : v === 'M' ? 'font-bold text-ink-900' : v === '○' ? 'text-ink-200' : 'text-ok'}`}
                        title={
                          v === 'A' ? 'May approve — the checker' : v === 'M' ? 'May initiate — the maker' : v === '○' ? 'Not available' : 'Self-serve'
                        }
                      >
                        {v}
                      </td>
                    )
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="border-t border-ink-900/[0.06] px-5 py-3 text-[11.5px] leading-relaxed text-ink-500">
          Root-only acts — provision an organisation, publish a platform version, edit the action
          catalogue — are <strong>no persona's to perform</strong>. They belong to the platform
          operator, which lives outside every tenant and can never read a customer's business content.
        </div>
      </Section>

      <div className="grid gap-5 lg:grid-cols-2">
        <Section title="Identities" icon={<Users size={15} />} bodyClass="p-0">
          <ul className="divide-y divide-ink-900/[0.05]">
            {ROLES.map((r) => (
              <li key={r} className="flex items-center gap-3 px-5 py-3">
                <span
                  className={`flex h-8 w-8 items-center justify-center rounded-lg text-[11px] font-bold ${
                    r === actingRole ? 'text-white' : 'bg-ink-900/[0.06] text-ink-500'
                  }`}
                  style={r === actingRole ? { background: 'linear-gradient(135deg,#D04A02,#EB8C00)' } : undefined}
                >
                  {ROLE_LABEL[r].split(' ').map((n) => n[0]).join('')}
                </span>
                <div className="min-w-0">
                  <div className="text-[13px] font-medium text-ink-900">{ROLE_LABEL[r]}</div>
                  <div className="text-[11px] text-ink-400">persona</div>
                </div>
                {r === actingRole && <Badge tone="brand" className="ml-auto">acting</Badge>}
              </li>
            ))}
          </ul>
        </Section>

        <Section title="Secrets" icon={<KeyRound size={15} />}>
          <p className="text-[12.5px] leading-relaxed text-ink-600">
            Secret material is displayed to <strong>no persona at all</strong>. It is written once,
            used just-in-time, and a reveal is a dual-control, step-up, loudly-ledgered break-glass
            event. There is no reveal endpoint.
          </p>
          <div className="mt-3 rounded-xl border border-ink-900/[0.07] bg-paper-50 p-3.5">
            <div className="text-[12px] font-semibold text-ink-900">Steal the database?</div>
            <p className="mt-1 text-[11.5px] leading-relaxed text-ink-500">
              An attacker holds ciphertext plus a wrapped key, but not the key-encryption key — which
              lives in the vault. It yields nothing. That is the design goal, stated as a test rather
              than a hope.
            </p>
          </div>
        </Section>
      </div>

      <Section title="Bindings, IdP and quotas" icon={<UserCog size={15} />}>
        <NotBuilt
          what="Role binding editor · IdP &amp; SCIM · quotas"
          detail="These resolve through the platform control plane on :8007, which is a separate track. Helix binds to it through a client whose base URL is the only thing that changes when the real one arrives — so switching is a configuration change, not a refactor."
        />
      </Section>
    </div>
  )
}
