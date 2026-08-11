import { useState } from 'react'
import { useNavigate, useOutletContext } from 'react-router-dom'
import { Settings, Sliders, Trash2, Users } from 'lucide-react'
import { Chip, NotBuilt, Section } from '../../components/ui'
import { DeleteDialog } from '../../components/DeleteDialog'
import { api } from '../../lib/api'

/** The lake's owners, its sensitivity defaults and its retrieval configuration. */
export function TabSettings() {
  const { lakeId, overview } = useOutletContext<any>()
  const lake = overview?.lake ?? {}
  const navigate = useNavigate()
  const [confirming, setConfirming] = useState(false)

  return (
    <div className="space-y-5">
      {confirming && (
        <DeleteDialog
          what="lake"
          name={lake.name ?? 'this lake'}
          detail="along with every product inside it. Its sources are untouched — they belong to the workspace, and reading them was this lake's choice, not its property"
          onDelete={(force) => api.deleteLake(lakeId, force)}
          onDone={() => navigate('/lakes')}
          onCancel={() => setConfirming(false)}
        />
      )}
      <Section title="Lake" icon={<Settings size={15} />}>
        <dl className="grid gap-x-8 gap-y-3 sm:grid-cols-2">
          <Field label="Name" value={lake.name} />
          <Field label="Key" value={lake.key} mono />
          <Field label="Status" value={lake.status} />
          <Field label="Identifier" value={lake.id} mono />
        </dl>
        <p className="mt-4 text-[12px] leading-relaxed text-ink-500">
          A Lake is the collaboration boundary's project container. Visibility defaults to the
          Creators and Reviewers bound to it, and widens only by an explicit, recorded act — there is
          no ambient sharing.
        </p>
      </Section>

      <Section
        title="Retrieval configuration"
        icon={<Sliders size={15} />}
        sub="Selected per lake, so switching seeders is a config change rather than a refactor — and one tenant can be A/B-switched without a deploy."
      >
        <div className="flex flex-wrap gap-2">
          <Chip variant="brand" title="The ruled default. No external call in the hot path at all.">
            seeder · lexical
          </Chip>
          <Chip title="The retrieval cap. Not a graph limit — impacted_by is deliberately unbounded.">
            max depth · 3
          </Chip>
          <Chip>token budget · 24,000</Chip>
          <Chip title="3–6, not 15–20. Returns diminish fast and irrelevant examples actively mislead.">
            exemplars · 4
          </Chip>
          <Chip title="warn past stale_after — except confidential and pii concepts, which refuse by default.">
            staleness · warn
          </Chip>
        </div>
        <p className="mt-3 text-[12px] leading-relaxed text-ink-500">
          Edge weights are a <strong>version-pinned promotable artifact</strong>, read once per
          serving index and never hot-reloaded — a live tuning knob on retrieval is exactly the
          ungated learning channel the Learn spine refuses.
        </p>
      </Section>

      <Section title="Ownership and stewardship" icon={<Users size={15} />}>
        <NotBuilt
          what="Owner and steward assignment"
          detail="Ownership is recorded explicitly rather than left to org charts, and certification is governed by the same maker ≠ checker floor that governs a promotion — nobody certifies their own change into a live product. The service exists; this editor does not."
        />
      </Section>

      {/* Last, and visually separate. A destructive action beside a routine one
          gets clicked by muscle memory. */}
      <Section title="Delete this lake" icon={<Trash2 size={15} />} tone="danger">
        <p className="text-[12.5px] leading-relaxed text-ink-600">
          Removes the lake, its concepts and edges, and every product inside it.
          <strong className="text-ink-800"> Its connections are not touched</strong> — those
          belong to the workspace, and this lake reading them was a choice rather than
          ownership.
        </p>
        <p className="mt-1.5 text-[11.5px] leading-relaxed text-ink-500">
          Refused while anything is inside it, so you see what is lost before confirming.
          The ledger keeps the record either way.
        </p>
        <button
          className="btn btn-light mt-3 hover:!border-danger hover:!text-danger"
          onClick={() => setConfirming(true)}
        >
          <Trash2 size={14} /> Delete lake
        </button>
      </Section>
    </div>
  )
}

function Field({ label, value, mono }: { label: string; value?: string; mono?: boolean }) {
  return (
    <div>
      <dt className="text-[10.5px] font-semibold uppercase tracking-[0.1em] text-ink-400">{label}</dt>
      <dd className={`mt-0.5 text-[13px] text-ink-800 ${mono ? 'font-mono text-[11.5px]' : ''}`}>
        {value ?? '—'}
      </dd>
    </div>
  )
}
