import { useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import {
  ArrowLeftRight,
  BookOpen,
  Filter,
  Map,
  Pencil,
  Plus,
  Search,
  ShieldAlert,
  Sparkles,
} from 'lucide-react'
import { api, useApi, type HelixError } from '../../lib/api'
import { Badge, Chip, cx, Empty, ErrorNote, Loading, Section, Segmented } from '../../components/ui'
import { ConceptDrawer } from './TabGraph'
import { DocumentViewer } from '../../components/DocumentViewer'
import { ConceptEditor } from '../atlas/ConceptEditor'
import { NewConcept } from '../atlas/NewConcept'
import { ConflictQueue } from '../atlas/ConflictQueue'
import { AuthoringAssists } from '../atlas/AuthoringAssists'

/**
 * Context Atlas — where humans keep the graph honest.
 *
 * **Two faces, one dataset.** The Workbench is a governance IDE for stewards;
 * the Business Glossary is a clean reading view for the domain experts who
 * actually know whether "active employee" is right — with zero YAML and zero
 * jargon. That second face is strategic: it recruits the people whose judgment
 * the platform depends on without asking them to learn frontmatter.
 */
export function TabAtlas() {
  const { lakeId } = useOutletContext<any>()
  const [face, setFace] = useState<'workbench' | 'glossary' | 'conflicts' | 'assists'>(
    'workbench',
  )
  const [q, setQ] = useState('')
  const [type, setType] = useState('')
  const [open, setOpen] = useState<string | null>(null)
  // A Document opens in the VIEWER, not the concept drawer. A drawer showing
  // a PDF's frontmatter answers none of the questions somebody opens a
  // document to ask.
  const [viewing, setViewing] = useState<{ id: string; title: string } | null>(null)
  const [editing, setEditing] = useState<string | null>(null)
  const [creating, setCreating] = useState(false)
  //  Gate 3. Selection is deliberately opt-in per concept rather than a
  //  select-all: verification is a claim that a person read the thing, and a
  //  control that makes it easy to claim it for 400 concepts at once is a
  //  control that makes the ladder decorative.
  const [selected, setSelected] = useState<string[]>([])
  const [verifyResult, setVerifyResult] = useState<any>(null)
  const [verifying, setVerifying] = useState(false)

  const { data, error, loading, reload } = useApi<any>(
    () => api.concepts(lakeId, { q: q || undefined, node_type: type || undefined }),
    [lakeId, q, type],
  )

  async function verify(level: 'steward_verified' | 'certified') {
    if (selected.length === 0) return
    setVerifying(true)
    try {
      const r: any = await api.verifyInLake(lakeId, { concept_ids: selected, level })
      setVerifyResult(r)
      setSelected([])
      reload()
    } finally {
      setVerifying(false)
    }
  }
  const { data: constraints } = useApi<any>(() => api.constraints(lakeId), [lakeId])

  const concepts: any[] = data?.concepts ?? []
  const types = [...new Set(concepts.map((c) => c.type))].sort()

  return (
    <div className="space-y-5">
      {constraints && (
        <div
          className={cx(
            'flex flex-wrap items-center gap-x-4 gap-y-2 rounded-xl border px-4 py-3',
            constraints.would_block_promotion
              ? 'border-warn/30 bg-warn/[0.06]'
              : 'border-ok/25 bg-ok/[0.05]',
          )}
        >
          <ShieldAlert size={16} className={constraints.would_block_promotion ? 'text-warn' : 'text-ok'} />
          <span className="text-[13px] font-semibold text-ink-900">
            {constraints.error_count} error · {constraints.warning_count} warning across{' '}
            {constraints.checked} active concepts
          </span>
          <span className="text-[12px] text-ink-600">
            Advisory here.{' '}
            {constraints.would_block_promotion ? (
              <strong className="text-warn">A promotion would be refused today.</strong>
            ) : (
              'A promotion would pass today.'
            )}
          </span>
          <span className="ml-auto text-[11px] text-ink-400">
            Same rule set, staged enforcement — authoring gently, release strictly.
          </span>
        </div>
      )}

      <Section
        title={
          face === 'workbench'
            ? 'Atlas Workbench'
            : face === 'conflicts'
              ? 'Identity questions'
              : face === 'assists'
                ? 'Drafted for you'
                : 'Business Glossary'
        }
        icon={
          face === 'workbench' ? (
            <Map size={15} />
          ) : face === 'conflicts' ? (
            <ArrowLeftRight size={15} />
          ) : face === 'assists' ? (
            <Sparkles size={15} />
          ) : (
            <BookOpen size={15} />
          )
        }
        sub={
          face === 'workbench'
            ? 'The governance IDE — every concept at scale, with its trust surface.'
            : face === 'conflicts'
              ? 'Where two sources may describe the same thing. Measured, never guessed.'
              : face === 'assists'
                ? 'AI drafts every one of these and approves none. You decide each.'
                : 'The reading view. Definition, owner, what it is NOT — no YAML, no jargon.'
        }
        right={
          <div className="flex items-center gap-2">
            <Segmented
              size="sm"
              value={face}
              onChange={setFace}
              options={[
                { value: 'workbench', label: 'Workbench', title: 'For stewards and context engineers' },
                { value: 'glossary', label: 'Glossary', title: 'For domain experts and executives' },
                // A third face rather than a nested tab: identity questions are
                // their own kind of work, done by a different person on a
                // different cadence than concept curation.
                { value: 'conflicts', label: 'Conflicts', title: 'Identity questions between sources' },
                // A fourth face, not a button on the Workbench: reviewing
                // drafts is a different job from curating concepts, and mixing
                // them puts a machine's guess beside a human's ruling with no
                // visible difference between them.
                { value: 'assists', label: 'Assists', title: 'Drafted by AI, decided by you' },
              ]}
            />
            <button
              className="btn btn-brand !px-3 !py-1.5 !text-[12px]"
              onClick={() => setCreating(true)}
              title="Author meaning the sources cannot produce — a term, a metric, a rule."
            >
              <Plus size={13} /> Author
            </button>
          </div>
        }
        bodyClass="p-0"
      >
        {/* Gate 3. Appears only when something is selected — a permanently
            visible bulk-verify control invites verifying in bulk, which is the
            behaviour the ladder exists to discourage. */}
        {selected.length > 0 && (
          <div className="flex flex-wrap items-center gap-3 border-b border-brand-500/20 bg-brand-50 px-5 py-3">
            <span className="text-[12.5px] font-semibold text-ink-900">
              {selected.length} selected
            </span>
            <button
              className="btn btn-brand !px-3 !py-1.5 !text-[12px]"
              onClick={() => verify('steward_verified')}
              disabled={verifying}
            >
              Verify as steward
            </button>
            <button
              className="btn btn-light !px-3 !py-1.5 !text-[12px]"
              onClick={() => verify('certified')}
              disabled={verifying}
            >
              Certify
            </button>
            <button className="btn btn-ghost !px-2.5 !py-1.5 !text-[12px]" onClick={() => setSelected([])}>
              Clear
            </button>
            <span className="ml-auto text-[11px] text-ink-500">
              You cannot verify a concept you authored — the server refuses, and says which.
            </span>
          </div>
        )}

        {verifyResult && (
          <div className="border-b border-ink-900/[0.06] bg-paper-50 px-5 py-3">
            {verifyResult.verified.length > 0 && (
              <div className="text-[12.5px] text-ok">
                Verified {verifyResult.verified.length} concept(s).
              </div>
            )}
            {verifyResult.refused.map((r: any) => (
              <div key={r.id} className="mt-1 text-[12px] leading-relaxed text-warn">
                <strong>{r.path ?? r.id}</strong> — {r.explanation ?? r.reason}
              </div>
            ))}
            <div className="mt-1.5 text-[11px] leading-relaxed text-ink-400">{verifyResult.note}</div>
          </div>
        )}

        <div className="flex flex-wrap items-center gap-2 border-b border-ink-900/[0.06] px-5 py-3">
          <div className="relative flex-1 min-w-[200px]">
            <Search size={14} className="absolute left-2.5 top-1/2 -translate-y-1/2 text-ink-300" />
            <input
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search concepts…"
              className="w-full rounded-lg border border-ink-900/[0.12] py-1.5 pl-8 pr-3 text-[13px]"
            />
          </div>
          <div className="flex items-center gap-1.5">
            <Filter size={13} className="text-ink-300" />
            <select
              value={type}
              onChange={(e) => setType(e.target.value)}
              className="rounded-lg border border-ink-900/[0.12] px-2.5 py-1.5 text-[12.5px]"
            >
              <option value="">All types</option>
              {types.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>
          <span className="ml-auto text-[11.5px] text-ink-400">{concepts.length} concept(s)</span>
        </div>

        {loading && <Loading rows={6} />}
        {error && <div className="p-5"><ErrorNote error={error as HelixError} /></div>}

        {data && concepts.length === 0 && (
          <Empty
            icon={<Map size={19} />}
            title="Nothing matches."
            detail={q ? 'No concept matches that search in this lake.' : 'This lake has no concepts yet.'}
          />
        )}

        {face === 'assists' && (
          <div className="pt-1">
            <AuthoringAssists lakeId={lakeId} />
          </div>
        )}

        {face === 'conflicts' && (
          <div className="p-4">
            <ConflictQueue lakeId={lakeId} />
          </div>
        )}

        {face === 'workbench' && concepts.length > 0 && (
          <div className="overflow-x-auto">
            <table className="tbl">
              <thead>
                <tr>
                  <th className="w-8" />
                  <th>Concept</th>
                  <th>Type</th>
                  <th>Trust</th>
                  <th>Certification</th>
                  <th>Sensitivity</th>
                  <th className="text-right">Edges</th>
                  <th className="w-16" />
                </tr>
              </thead>
              <tbody>
                {concepts.map((c) => (
                  <tr
                    key={c.id}
                    className="cursor-pointer"
                    onClick={() =>
                      c.node_type === 'Document'
                        ? setViewing({ id: c.id, title: c.title })
                        : setOpen(c.path)
                    }
                  >
                    <td onClick={(e) => e.stopPropagation()}>
                      <input
                        type="checkbox"
                        checked={selected.includes(c.id)}
                        onChange={(e) =>
                          setSelected((prev) =>
                            e.target.checked ? [...prev, c.id] : prev.filter((x) => x !== c.id),
                          )
                        }
                        aria-label={`Select ${c.title ?? c.path} for verification`}
                      />
                    </td>
                    <td>
                      <div className="flex items-center gap-2">
                        <span className="font-medium text-ink-900">{c.title ?? c.path}</span>
                        {c.has_anti_definition && (
                          <span
                            className="rounded bg-danger/10 px-1.5 py-px text-[9.5px] font-semibold text-danger"
                            title="Carries an anti-definition. It travels WITH the concept and is never ranked out separately."
                          >
                            not
                          </span>
                        )}
                        {c.via_autopilot && (
                          <span className="text-[9.5px] font-semibold text-brand-600" title="Dual-attributed — never anonymous">
                            AI
                          </span>
                        )}
                      </div>
                      <div className="font-mono text-[10.5px] text-ink-300">{c.path}</div>
                    </td>
                    <td><Chip>{c.type}</Chip></td>
                    <td>
                      <span
                        className={cx(
                          'text-[11.5px] font-medium',
                          c.trust_tier === 'human-reviewed' ? 'text-ok' : c.trust_tier === 'machine-confirmed' ? 'text-warn' : 'text-ink-400',
                        )}
                        title="Derived at read time from the verified[] list — never stored, so it cannot drift."
                      >
                        {c.trust_tier}
                      </span>
                    </td>
                    <td>
                      <Badge tone={c.certification === 'certified' ? 'ok' : c.certification === 'steward_verified' ? 'warn' : 'muted'}>
                        {c.certification}
                      </Badge>
                    </td>
                    <td className="text-[11.5px] text-ink-500">{c.sensitivity}</td>
                    <td className="text-right font-mono text-[12px] text-ink-600">{c.degree}</td>
                    <td onClick={(e) => e.stopPropagation()}>
                      <button
                        className="btn btn-ghost !px-2 !py-1 !text-[11.5px]"
                        onClick={() => setEditing(c.id)}
                        title="Open the structured editor for this concept type. Nobody edits YAML."
                      >
                        <Pencil size={12} /> Edit
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {face === 'glossary' && concepts.length > 0 && (
          <div className="divide-y divide-ink-900/[0.05]">
            {concepts.map((c) => (
              <button
                key={c.id}
                onClick={() => setOpen(c.path)}
                className="block w-full px-5 py-4 text-left transition-colors hover:bg-ink-900/[0.015]"
              >
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-serif text-[17px] text-ink-900">{c.title ?? c.path}</span>
                  {c.certification === 'certified' && <Badge tone="ok">certified</Badge>}
                  {c.is_stale && (
                    <Badge tone="warn" title="Past its stale_after date — an absolute date, not a TTL.">
                      needs re-verification
                    </Badge>
                  )}
                </div>
                {c.description && (
                  <p className="mt-1.5 max-w-3xl text-[13px] leading-relaxed text-ink-600">{c.description}</p>
                )}
                {c.has_anti_definition && (
                  <p className="mt-1.5 text-[12px] font-medium text-danger">
                    ⚠ This term has a documented “not” — open it before using the word loosely.
                  </p>
                )}
              </button>
            ))}
          </div>
        )}
      </Section>

      {open && <ConceptDrawer lakeId={lakeId} path={open} onClose={() => setOpen(null)} />}

      {viewing && (
        <div className="fixed inset-0 z-50 grid place-items-center p-4">
          <div
            className="absolute inset-0 bg-ink-900/30 backdrop-blur-[2px]"
            onClick={() => setViewing(null)}
          />
          <div className="relative h-[86vh] w-full max-w-[1180px] overflow-hidden rounded-2xl border border-ink-900/10 bg-white shadow-overlay">
            <DocumentViewer
              lakeId={lakeId}
              conceptId={viewing.id}
              title={viewing.title}
              onClose={() => setViewing(null)}
            />
          </div>
        </div>
      )}

      {editing && (
        <ConceptEditor
          lakeId={lakeId}
          conceptId={editing}
          onClose={() => setEditing(null)}
          onSaved={reload}
        />
      )}

      {creating && (
        <NewConcept
          lakeId={lakeId}
          namespaces={[...new Set(concepts.map((c: any) => c.namespace).filter(Boolean))] as string[]}
          onClose={() => setCreating(false)}
          onCreated={(id) => {
            setCreating(false)
            // Straight into the structured form — creating a thing and being
            // returned to the list is how the form never gets filled in.
            setEditing(id)
            reload()
          }}
        />
      )}
    </div>
  )
}
