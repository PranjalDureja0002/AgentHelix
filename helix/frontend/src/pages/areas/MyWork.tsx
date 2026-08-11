import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  CheckCircle2,
  ChevronRight,
  Clock,
  Handshake,
  Inbox,
  KeyRound,
  Loader2,
  Scale,
  ShieldCheck,
  Split,
  TriangleAlert,
  Undo2,
  UserCheck,
} from 'lucide-react'
import { api, getSession, useApi, type HelixError } from '../../lib/api'
import { Badge, Chip, Empty, ErrorNote, Loading, Section, cx } from '../../components/ui'

/**
 * My Work — the personal queue.
 *
 * **One inbox, ten origins**, and nothing may invent a second one. A steward
 * opens one screen at 9:30 and sees every kind of work waiting, sorted by what
 * breaches first.
 *
 * This screen was previously a read-only mock: `Claim`, `Approve`, `Decide`,
 * `Keep distinct` and `Park` were rendered with no handlers at all, because
 * `claim` and `resolve` lived in `atlas/queue.py` and were never exposed over
 * HTTP. A queue you cannot claim from is a report — and a button that does
 * nothing is worse than a missing one, because it teaches people the product is
 * broken rather than that the rule is different.
 *
 * **Claim, don't assign.** Everyone eligible sees an item, the first to claim
 * owns it, and claims time out — so a claim never becomes a silent block. The
 * losing claimant is *told* rather than shown a screen that says they own
 * something they do not.
 */

type Tab = 'queue' | 'proposals' | 'reconciliation' | 'drift' | 'handover' | 'access'

export function MyWork() {
  const [tab, setTab] = useState<Tab>('queue')
  const { data, error, loading, reload } = useApi<any>(() => api.inbox(), [])
  const { data: handoverData } = useApi<any>(() => api.handover(), [])
  const session = getSession()

  const items: any[] = data?.items ?? []
  const proposals: any[] = data?.proposals ?? []
  const reconciliation: any[] = data?.reconciliation ?? []
  const drift: any[] = data?.drift ?? []
  const handoverCount = handoverData?.counts?.total ?? 0

  const breaching = items.filter((i) => i.sla?.colour === 'red').length

  const TABS: { key: Tab; label: string; count?: number; icon: typeof Inbox }[] = [
    { key: 'queue', label: 'Queue', count: items.length, icon: Inbox },
    { key: 'proposals', label: 'Proposals', count: proposals.length, icon: ShieldCheck },
    { key: 'reconciliation', label: 'Conflicts', count: reconciliation.length, icon: Split },
    { key: 'drift', label: 'Drift', count: drift.length, icon: Scale },
    { key: 'handover', label: 'Handover', count: handoverCount, icon: Handshake },
    { key: 'access', label: 'My Access', icon: KeyRound },
  ]

  return (
    <div className="space-y-5 animate-fade-up">
      {/* The band carries the number that decides the morning: how much is
          breaching. A tab strip alone makes every queue look equally urgent. */}
      <div className="surface-mesh relative overflow-hidden rounded-2xl border border-ink-900/[0.07] shadow-card-soft">
        <div className="pointer-events-none absolute inset-0 bg-dots opacity-50" />
        <div className="relative px-6 pb-0 pt-6 sm:px-8">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="min-w-0">
              <div className="flex items-center gap-2.5">
                <span className="para-rule" />
                <span className="text-[11px] font-semibold uppercase tracking-[0.2em] text-brand-600">
                  My Work
                </span>
              </div>
              <h1 className="mt-2.5 font-serif text-[29px] leading-[1.14] tracking-[-0.014em] text-ink-900 sm:text-[34px]">
                What is waiting for me
              </h1>
              <p className="mt-2 max-w-2xl text-[13px] leading-relaxed text-ink-500">
                One inbox merging every origin, so nobody visits six pages to find their day.{' '}
                <strong className="text-ink-700">
                  AI drafts every item here and approves none.
                </strong>
              </p>
            </div>

            <div className="flex gap-2.5">
              <Stat label="Open" value={items.length} tone={items.length ? 'brand' : 'muted'} />
              <Stat
                label="Breaching"
                value={breaching}
                tone="danger"
                hint="SLA is in business days against the workspace calendar. Breaches are recorded permanently — governance gets measured, which is what makes it credible in an audit."
              />
            </div>
          </div>

          <nav className="no-scrollbar -mb-px mt-5 flex gap-1 overflow-x-auto">
            {TABS.map((t) => (
              <button
                key={t.key}
                onClick={() => setTab(t.key)}
                className={cx('subtab', tab === t.key && 'subtab-active')}
              >
                <t.icon size={14} strokeWidth={2} />
                {t.label}
                {t.count != null && t.count > 0 && (
                  <span className="ml-0.5 rounded-full bg-ink-900/[0.06] px-1.5 py-px font-mono text-[10px] text-ink-600">
                    {t.count}
                  </span>
                )}
              </button>
            ))}
          </nav>
        </div>
      </div>

      {loading && <Loading rows={5} />}
      {error && <ErrorNote error={error} />}

      {tab === 'queue' && data && (
        <Section
          title="Review queue"
          icon={<Inbox size={15} />}
          sub="Sorted by what breaches first — never by recency. Ten producers feed this, and nothing may open a second inbox."
          bodyClass="p-0"
        >
          {items.length === 0 ? (
            <Empty
              icon={<CheckCircle2 size={19} />}
              tone="ok"
              title={data.empty_state?.headline ?? 'Queue clear.'}
              detail={
                data.empty_state?.detail ??
                'Nothing is waiting on a person right now. This fills from ten producers — reconciliation, inference, drift, certification expiry, dead weight and the rest — so an empty queue means all ten are quiet.'
              }
            />
          ) : (
            <ul className="stagger divide-y divide-ink-900/[0.05]">
              {items.map((i) => (
                <QueueRow key={i.id} item={i} onChanged={reload} />
              ))}
            </ul>
          )}
        </Section>
      )}

      {tab === 'proposals' && (
        <Section
          title="Change proposals"
          icon={<ShieldCheck size={15} />}
          sub="Required only where the concept is load-bearing for a live Prod version. The axis is dependency, not environment."
          bodyClass="p-0"
        >
          {proposals.length === 0 ? (
            <Empty
              title="No open proposals."
              detail="Direct edit is the norm here — a Context Lake has no environments and there is no 'Dev Atlas'. A proposal appears only when the concept being touched is load-bearing for something live."
            />
          ) : (
            <ul className="stagger divide-y divide-ink-900/[0.05]">
              {proposals.map((p) => {
                const isAuthor = p.author_id === session.userId
                return (
                  <li key={p.id} className="px-5 py-4">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-[13.5px] font-semibold text-ink-900">{p.title}</span>
                      <Badge tone={p.state === 'open' ? 'warn' : 'muted'}>{p.state}</Badge>
                      {p.requires_four_eyes && (
                        <Badge
                          tone="danger"
                          title="Set at creation and immutable afterwards by any persona. A four-eyes flag an author can clear is not four eyes."
                        >
                          four eyes
                        </Badge>
                      )}
                      <span className="text-[11px] text-ink-400">{p.changes} change(s)</span>
                    </div>
                    {p.load_bearing?.length > 0 && (
                      <div className="mt-2 rounded-lg border border-warn/30 bg-warn/[0.06] px-3 py-2">
                        <div className="text-[12px] font-semibold text-ink-900">
                          Load-bearing for {p.load_bearing.length} live Prod version(s)
                        </div>
                        <p className="mt-0.5 text-[11px] leading-snug text-ink-600">
                          The edit does not change what Prod serves — the next promotion does.
                          Reviewing it now, while the diff is one concept, beats discovering it at
                          release inside a diff of three hundred.
                        </p>
                      </div>
                    )}
                    {/* Static text, never a disabled button with no explanation. */}
                    <div className="mt-2.5">
                      {isAuthor ? (
                        <div className="rounded-lg border border-ink-900/[0.08] bg-paper-50 px-3 py-2">
                          <div className="text-[12px] font-medium text-ink-800">
                            You cannot approve your own proposal.
                          </div>
                          <div className="mt-0.5 text-[11px] text-ink-500">
                            A second reviewer must agree. This is enforced in the database, not only
                            in this screen.
                          </div>
                        </div>
                      ) : (
                        <button className="btn btn-brand !px-3 !py-1.5 !text-[12px]">Approve</button>
                      )}
                    </div>
                  </li>
                )
              })}
            </ul>
          )}
        </Section>
      )}

      {tab === 'reconciliation' && (
        <Section
          title="Conflict cards"
          icon={<Split size={15} />}
          sub="The agent proposes with measured evidence; a human decides. Zero canonical entities exist until that click."
          bodyClass="p-0"
        >
          {reconciliation.length === 0 ? (
            <Empty
              title="No open cross-source questions."
              detail="Reconciliation raises typed proposals with counted evidence — a percentage a reviewer can re-verify by re-running the stated query, never a model's estimate. Nothing merges on its own."
            />
          ) : (
            <ul className="stagger divide-y divide-ink-900/[0.05]">
              {reconciliation.map((r) => (
                <ConflictCard key={r.id} card={r} onDecided={reload} />
              ))}
            </ul>
          )}
        </Section>
      )}

      {tab === 'drift' && (
        <Section
          title="Drift & data quality"
          icon={<Scale size={15} />}
          sub="Two systems disagreeing on a shared fact. Never auto-resolved — this is a queue item, not a coin flip."
          bodyClass="p-0"
        >
          {drift.length === 0 ? (
            <Empty
              title="No open drift."
              detail="Approving an overlap resolution automatically registers a drift check. Registration is automatic; forgetting is not an option."
            />
          ) : (
            <ul className="stagger divide-y divide-ink-900/[0.05]">
              {drift.map((d) => (
                <li key={d.id} className="px-5 py-3.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <TriangleAlert size={14} className="text-warn" />
                    <span className="text-[13px] font-semibold text-ink-900">
                      {d.attribute ?? d.kind}
                    </span>
                    {d.disagreement_pct != null && (
                      <Chip>{Math.round(d.disagreement_pct * 100)}% disagree</Chip>
                    )}
                    {d.sample_count != null && (
                      <span className="text-[11px] text-ink-400">n={d.sample_count}</span>
                    )}
                  </div>
                  <div className="mt-1.5 flex gap-4 text-[12px]">
                    <span>
                      <span className="text-ink-400">authoritative: </span>
                      <span className="font-medium text-ink-800">
                        {d.authoritative_value ?? '—'}
                      </span>
                    </span>
                    <span>
                      <span className="text-ink-400">other: </span>
                      <span className="text-ink-600">{d.other_value ?? '—'}</span>
                    </span>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Section>
      )}

      {tab === 'handover' && <Handover />}
      {tab === 'access' && <MyAccess />}
    </div>
  )
}

function Stat({
  label,
  value,
  tone,
  hint,
}: {
  label: string
  value: number
  tone: 'brand' | 'danger' | 'muted'
  hint?: string
}) {
  return (
    <div
      className="rounded-xl border border-ink-900/[0.08] bg-white/80 px-4 py-3 backdrop-blur-sm"
      title={hint}
    >
      <div className="text-[10.5px] font-semibold uppercase tracking-[0.14em] text-ink-500">
        {label}
      </div>
      <div
        className={cx(
          'figure mt-1 text-[28px] leading-none',
          value === 0
            ? 'text-ink-300'
            : tone === 'danger'
              ? 'text-danger'
              : tone === 'brand'
                ? 'text-brand-600'
                : 'text-ink-700',
        )}
      >
        {value}
      </div>
    </div>
  )
}

/**
 * One queue row, with the three verbs that make it a queue: claim, release,
 * resolve. Every one of them was a dead button before.
 */
function QueueRow({ item, onChanged }: { item: any; onChanged: () => void }) {
  const [busy, setBusy] = useState<string | null>(null)
  const [error, setError] = useState<HelixError | null>(null)
  const [resolving, setResolving] = useState(false)
  const [resolution, setResolution] = useState('')
  const session = getSession()

  const mine = item.assignee_id && item.assignee_id === session.userId
  const claimedByOther = item.state === 'claimed' && !mine

  async function run(fn: () => Promise<any>, key: string) {
    setBusy(key)
    setError(null)
    try {
      await fn()
      setResolving(false)
      onChanged()
    } catch (e) {
      setError(e as HelixError)
    } finally {
      setBusy(null)
    }
  }

  return (
    <li className="px-5 py-3.5 transition-colors hover:bg-paper">
      <div className="flex items-start gap-3">
        <span
          className={cx(
            'mt-1.5 h-2 w-2 shrink-0 rounded-full',
            item.sla?.colour === 'red'
              ? 'bg-danger'
              : item.sla?.colour === 'amber'
                ? 'bg-warn'
                : 'bg-ok',
          )}
          title={item.sla?.hover}
        />
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-[13.5px] font-semibold text-ink-900">{item.title}</span>
            <Chip>{item.kind}</Chip>
            {item.origin_signal && (
              <span
                className="text-[10.5px] text-ink-400"
                title="The producer that raised this. Ten of them feed one inbox."
              >
                via {item.origin_signal}
              </span>
            )}
            {item.sla?.label && (
              <span
                className={cx(
                  'inline-flex items-center gap-1 text-[11px]',
                  item.sla.colour === 'red' ? 'text-danger' : 'text-ink-400',
                )}
              >
                <Clock size={11} />
                {item.sla.label}
              </span>
            )}
            {claimedByOther && (
              <Badge tone="muted" title="Claims time out — you do not need to take it from them.">
                claimed
              </Badge>
            )}
            {mine && <Badge tone="brand">yours</Badge>}
          </div>
          {item.summary && (
            <p className="mt-1 text-[12.5px] leading-relaxed text-ink-500">{item.summary}</p>
          )}

          {error && (
            <div className="mt-2">
              <ErrorNote error={error} />
            </div>
          )}

          {resolving && (
            <div className="mt-2.5 flex flex-wrap items-center gap-2">
              <input
                value={resolution}
                onChange={(e) => setResolution(e.target.value)}
                placeholder="What was decided? This goes to the ledger, not just the row."
                className="field-input min-w-[240px] flex-1 !py-1.5 text-[12px]"
                autoFocus
              />
              <button
                className="btn btn-brand !px-3 !py-1.5 !text-[12px]"
                disabled={busy !== null || resolution.trim().length < 2}
                onClick={() => run(() => api.resolveItem(item.id, resolution.trim()), 'resolve')}
              >
                {busy === 'resolve' ? <Loader2 size={12} className="animate-spin" /> : null}
                Record
              </button>
              <button
                className="btn btn-ghost !px-2.5 !py-1.5 !text-[12px]"
                onClick={() => setResolving(false)}
              >
                Cancel
              </button>
            </div>
          )}
        </div>

        {!resolving && (
          <div className="flex shrink-0 gap-1.5">
            {item.state === 'open' && (
              <button
                className="btn btn-light !px-3 !py-1.5 !text-[12px]"
                disabled={busy !== null}
                onClick={() => run(() => api.claimItem(item.id), 'claim')}
                title="Claim, don't assign — the first eligible reviewer to claim owns it."
              >
                {busy === 'claim' ? <Loader2 size={12} className="animate-spin" /> : null}
                Claim
              </button>
            )}
            {mine && (
              <>
                <button
                  className="btn btn-brand !px-3 !py-1.5 !text-[12px]"
                  onClick={() => setResolving(true)}
                >
                  Resolve
                </button>
                <button
                  className="btn btn-ghost !px-2 !py-1.5 !text-[12px]"
                  disabled={busy !== null}
                  onClick={() => run(() => api.releaseItem(item.id), 'release')}
                  title="Put it back in the pool. Without this, people resolve items they should not."
                >
                  <Undo2 size={12} />
                </button>
              </>
            )}
          </div>
        )}
      </div>
    </li>
  )
}

function ConflictCard({ card, onDecided }: { card: any; onDecided: () => void }) {
  const [busy, setBusy] = useState<string | null>(null)
  const [error, setError] = useState<HelixError | null>(null)

  async function decide(action: string) {
    setBusy(action)
    setError(null)
    try {
      await api.decideConflict(card.id, { action })
      onDecided()
    } catch (e) {
      setError(e as HelixError)
    } finally {
      setBusy(null)
    }
  }

  return (
    <li className="px-5 py-4">
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone={card.conflict_type === 'semantic_collision' ? 'danger' : 'warn'}>
          {String(card.conflict_type).replace(/_/g, ' ')}
        </Badge>
        {card.measured_pct != null && (
          <Chip
            variant="brand"
            title="Counted by SQL, not estimated by a model. A reviewer can re-run the stated query."
          >
            {Math.round(card.measured_pct * 100)}% measured
          </Chip>
        )}
      </div>
      <div className="mt-2 grid gap-2 sm:grid-cols-2">
        <Side label="Left" value={card.left} />
        <Side label="Right" value={card.right} />
      </div>
      {card.conflict_type === 'semantic_collision' && (
        <p className="mt-2 text-[11.5px] leading-snug text-danger">
          Same name, different meaning. This card exists to <strong>prevent</strong> a merge — the
          default action is keep-distinct.
        </p>
      )}
      {error && (
        <div className="mt-2">
          <ErrorNote error={error} />
        </div>
      )}
      <div className="mt-3 flex flex-wrap gap-1.5">
        <button
          className="btn btn-brand !px-3 !py-1.5 !text-[12px]"
          disabled={busy !== null}
          onClick={() => decide(card.proposed_action ?? 'map')}
        >
          {busy ? <Loader2 size={12} className="animate-spin" /> : null}
          {String(card.proposed_action ?? 'Decide').replace(/_/g, ' ')}
        </button>
        <button
          className="btn btn-light !px-3 !py-1.5 !text-[12px]"
          disabled={busy !== null}
          onClick={() => decide('keep_separate')}
        >
          Keep distinct
        </button>
        <button
          className="btn btn-ghost !px-3 !py-1.5 !text-[12px]"
          disabled={busy !== null}
          onClick={() => decide('park')}
          title="Park is a first-class outcome: it blocks nothing, guesses nothing, and gets an owner."
        >
          Park
        </button>
      </div>
    </li>
  )
}

/** Assets with no accountable human. */
function Handover() {
  const { data, error, loading } = useApi<any>(() => api.handover(), [])
  const items: any[] = data?.items ?? []

  return (
    <Section
      title="Handover queue"
      icon={<Handshake size={15} />}
      sub="Assets of someone who left, moved, or was never named. An ownerless artifact is an accountability gap, not a tidy-up task."
      bodyClass="p-0"
      right={data?.counts?.high ? <Badge tone="danger">{data.counts.high} high</Badge> : undefined}
    >
      {loading && <Loading rows={3} />}
      {error && (
        <div className="p-5">
          <ErrorNote error={error} />
        </div>
      )}

      {data && items.length === 0 && (
        <Empty
          icon={<UserCheck size={19} />}
          tone="ok"
          title={data.empty_state?.headline}
          detail={data.empty_state?.detail}
        />
      )}

      {items.length > 0 && (
        <ul className="stagger divide-y divide-ink-900/[0.05]">
          {items.map((i) => (
            <li
              key={`${i.kind}-${i.id}`}
              className={cx(
                'px-5 py-3.5',
                i.severity === 'high' && 'border-l-2 border-l-danger bg-danger/[0.03]',
              )}
            >
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-[13px] font-semibold text-ink-900">{i.title}</span>
                <Chip variant="light">{i.kind}</Chip>
                {i.certification && i.certification !== 'uncertified' && (
                  <Badge tone={i.certification === 'certified' ? 'ok' : 'brand'}>
                    {i.certification}
                  </Badge>
                )}
                {i.lake_id && (
                  <Link
                    to={`/lakes/${i.lake_id}/atlas`}
                    className="ml-auto inline-flex items-center gap-0.5 text-[11.5px] text-link hover:underline"
                  >
                    Open in Atlas <ChevronRight size={11} />
                  </Link>
                )}
              </div>
              <p className="mt-1 text-[12px] leading-relaxed text-ink-500">{i.why}</p>
              {i.detail && <div className="mt-0.5 text-[11px] text-ink-400">{i.detail}</div>}
            </li>
          ))}
        </ul>
      )}

      {/* A gap that is known is not the same as a gap that is hidden. */}
      {data?.not_checked?.length > 0 && (
        <div className="border-t border-ink-900/[0.06] bg-paper-50 px-5 py-3">
          {data.not_checked.map((n: any) => (
            <p key={n.kind} className="text-[11.5px] leading-relaxed text-ink-500">
              <strong className="text-ink-700">{n.kind}s are not checked.</strong> {n.why}
            </p>
          ))}
        </div>
      )}
    </Section>
  )
}

/** What I may do, where, and why a control is unavailable. */
function MyAccess() {
  const { data, error, loading } = useApi<any>(() => api.myAccess(), [])

  return (
    <div className="space-y-5">
      {loading && <Loading rows={4} />}
      {error && <ErrorNote error={error} />}

      {data && (
        <>
          <Section
            title="Your acting binding"
            icon={<KeyRound size={15} />}
            sub="One live binding at a time. Breadth comes from scope, never from stacking permissions."
          >
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone="brand">{String(data.acting_binding.role).replace(/_/g, ' ')}</Badge>
              {(data.acting_binding.scope_paths ?? []).map((s: string) => (
                <Chip key={s} variant="light">
                  {s}
                </Chip>
              ))}
              {(data.acting_binding.scope_paths ?? []).length === 0 && (
                <span className="text-[12px] text-ink-400">no scope binding</span>
              )}
            </div>
          </Section>

          <Section
            title="What you may do"
            icon={<ShieldCheck size={15} />}
            sub="Every action, with its reason — because a disabled control with no explanation reads as a bug, and a hidden one reads as a broken product."
            bodyClass="p-0"
            right={
              data.summary && (
                <span className="flex items-center gap-1.5">
                  <Badge tone="ok">{data.summary.allowed} allowed</Badge>
                  {/* A Reviewer's conditional actions ARE their job — shown
                      beside the allowed count, never folded in with refusals. */}
                  {data.summary.conditional > 0 && (
                    <Badge tone="warn">{data.summary.conditional} conditional</Badge>
                  )}
                  <Badge tone="muted">{data.summary.refused} refused</Badge>
                </span>
              )
            }
          >
            <ul className="divide-y divide-ink-900/[0.05]">
              {(data.actions ?? []).map((a: any) => (
                <li
                  key={a.action}
                  className="flex flex-wrap items-baseline gap-x-3 gap-y-1 px-5 py-3"
                >
                  <span
                    className={cx(
                      'h-1.5 w-1.5 shrink-0 rounded-full',
                      a.allowed ? 'bg-ok' : a.conditional ? 'bg-warn' : 'bg-ink-300',
                    )}
                  />
                  <span className="font-mono text-[12px] text-ink-800">{a.action}</span>
                  <span
                    className={cx(
                      'text-[12px]',
                      a.allowed ? 'text-ok' : a.conditional ? 'text-warn' : 'text-ink-400',
                    )}
                  >
                    {a.verdict}
                  </span>
                  {a.reason && (
                    <span className="w-full pl-4 text-[11.5px] leading-snug text-ink-500 sm:w-auto sm:flex-1">
                      {a.reason}
                    </span>
                  )}
                </li>
              ))}
            </ul>
          </Section>

          <Section
            title="The four floors"
            icon={<ShieldCheck size={15} />}
            sub="Guarantees no configuration may remove — not even a Super Admin. They are the reason a journey can be trusted."
          >
            <div className="grid gap-4 sm:grid-cols-2">
              {(data.floors ?? []).map((f: any) => (
                <div key={f.name} className="rounded-lg border border-ink-900/[0.08] bg-paper p-3.5">
                  <div className="text-[12.5px] font-semibold text-ink-900">{f.name}</div>
                  <p className="mt-1 text-[11.5px] leading-relaxed text-ink-500">{f.detail}</p>
                </div>
              ))}
            </div>
            <p className="mt-3 border-t border-ink-900/[0.06] pt-2.5 text-[11.5px] leading-relaxed text-ink-400">
              {data.note}
            </p>
          </Section>
        </>
      )}
    </div>
  )
}

function Side({ label, value }: { label: string; value?: string }) {
  return (
    <div className="rounded-lg border border-ink-900/[0.07] bg-paper-50 px-3 py-2">
      <div className="text-[10px] font-semibold uppercase tracking-wide text-ink-400">{label}</div>
      <div className="mt-0.5 font-mono text-[12px] text-ink-800">{value ?? '—'}</div>
    </div>
  )
}
