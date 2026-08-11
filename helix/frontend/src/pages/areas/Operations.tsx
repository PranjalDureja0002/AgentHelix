import { KeyRound, Radio, Rocket, RotateCcw, Users } from 'lucide-react'
import { api, useApi } from '../../lib/api'
import { Badge, Chip, Empty, ErrorNote, Loading, NotBuilt, PageHeader, Section } from '../../components/ui'

/**
 * Operations — where releases are made and live products are run.
 *
 * The distinction this area exists to keep sharp: **publish is not share.**
 * Publishing changes *content state* — this version is fit to serve. Sharing
 * changes *audience* — this named consumer may read it. Two approvals on two
 * risk axes, and a consumer added months later can never ride the original
 * publish approval.
 */
export function Operations() {
  const { data, error, loading } = useApi<any>(() => api.products(), [])
  const products: any[] = data?.products ?? []

  return (
    <div className="space-y-5 animate-fade-up">
      <PageHeader
        eyebrow="Operations"
        title="What I run and serve"
        sub="Releases, live products, grants and running jobs. When a Creator is ready they do not publish — they request."
      />

      <Section
        title="Release console"
        icon={<Rocket size={15} />}
        sub="Every product's promotion state in one place. One promotion in flight per product; two products from one Lake may promote concurrently."
        bodyClass="p-0"
      >
        {loading && <Loading rows={4} />}
        {error && <div className="p-5"><ErrorNote error={error} /></div>}
        {data && products.length === 0 && (
          <Empty
            icon={<Rocket size={19} />}
            title="No products yet."
            detail="A product is built inside a Lake: it selects the concepts it exposes and binds the sources it compiles. Create one from a lake's Release tab."
          />
        )}
        {products.length > 0 && (
          <table className="tbl">
            <thead>
              <tr>
                <th>Product</th>
                <th>Lake</th>
                <th>Lifecycle</th>
                <th>Versions</th>
                <th>Live</th>
              </tr>
            </thead>
            <tbody>
              {products.map((p) => (
                <tr key={p.id}>
                  <td className="font-medium text-ink-900">{p.name}</td>
                  <td className="text-[12px] text-ink-500">{p.lake}</td>
                  <td><Badge tone={p.lifecycle === 'active' ? 'ok' : 'muted'}>{p.lifecycle}</Badge></td>
                  <td>
                    <div className="flex flex-wrap gap-1">
                      {(p.versions ?? []).slice(0, 4).map((v: any) => (
                        <Chip key={v.id}>{v.version ?? 'dev'} · {v.stage}</Chip>
                      ))}
                      {(p.versions ?? []).length === 0 && <span className="text-[11.5px] text-ink-300">none cut</span>}
                    </div>
                  </td>
                  <td>
                    {p.current_prod_version_id ? (
                      <Badge tone="ok">serving</Badge>
                    ) : (
                      <span className="text-[11.5px] text-ink-300">—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Section>

      <div className="grid gap-5 lg:grid-cols-2">
        <Section
          title="Grants and consumers"
          icon={<KeyRound size={15} />}
          sub="A grant is scoped, masked, time-boxed — and pinned to a version."
        >
          <Empty
            icon={<Users size={19} />}
            title="No grants issued."
            detail="A grant confers READ authority only. It never implies authority to write, send, trigger or transact — the response envelope says so on every answer, and an acting system cites the answer's ledger id as its own provenance."
          />
          <div className="mt-4 rounded-xl border border-ink-900/[0.07] bg-paper-50 p-3.5">
            <div className="text-[12px] font-semibold text-ink-900">Publish is not share</div>
            <p className="mt-1 text-[11.5px] leading-relaxed text-ink-500">
              Publishing changes content state — this version is fit to serve. Sharing changes
              audience — this named consumer may read it. Two approvals on two risk axes.
            </p>
          </div>
        </Section>

        <Section title="Rollback" icon={<RotateCcw size={15} />} sub="Seconds, not a rebuild.">
          <p className="text-[12.5px] leading-relaxed text-ink-600">
            Rolling back re-points the product's current Prod version to a previous signed tag — a
            single-column update, no recompile, and the previous version never stopped serving.
          </p>
          <p className="mt-2 text-[12.5px] leading-relaxed text-ink-600">
            It runs on the <strong>expedited lane</strong>: a Workspace Admin alone, loudly ledgered,
            with a mandatory post-hoc review inside 48 hours. Emergencies get a path, not an
            exemption.
          </p>
        </Section>
      </div>

      <Section title="Job &amp; run console" icon={<Radio size={15} />} sub="Every long-running task — compiles, evaluations, index builds.">
        <NotBuilt
          what="The job console"
          detail="Work is leased with SKIP LOCKED rather than pushed, so a worker that dies mid-job releases its lease instead of losing the work. helix-workers exposes queue depth and oldest-lease age on :8102/metrics; this console does not exist yet."
        />
      </Section>
    </div>
  )
}
