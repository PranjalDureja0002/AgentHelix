import { useState } from 'react'
import { Link } from 'react-router-dom'
import { AlertTriangle, Check, Copy, KeyRound, Plug, Radio, ShieldCheck } from 'lucide-react'
import { api, useApi } from '../../lib/api'
import { Badge, Chip, Empty, ErrorNote, Loading, Section, cx } from '../../components/ui'
import { ShelfHeader } from './CatalogueHub'

/**
 * MCP servers — the door an outside agent knocks on.
 *
 * The load-bearing claim on this page is that **MCP is not a second security
 * model**. It is the same policy door as the Copilot and the SDK, wearing a
 * protocol: the same grant, the same masking, the same ledger entry. Whether an
 * answer left through MCP or through the shell is a transport detail, and
 * treating it as a governance question is how organisations end up with a
 * "quick agent integration" that bypasses everything.
 *
 * Two things are therefore shown per server that a URL list would omit: the
 * **grant count**, because a server with none serves nobody and that otherwise
 * surfaces as a silent 403 in somebody else's logs; and the **serving
 * version**, because an agent pinned to a product with nothing promoted is
 * pointed at an endpoint that cannot answer.
 */
export function McpServers() {
  const { data, error, loading } = useApi<any>(() => api.catalogueMcp(), [])
  const [configFor, setConfigFor] = useState<any>(null)

  const servers: any[] = data?.servers ?? []
  const live = servers.filter((s) => s.live)

  return (
    <div className="space-y-5 animate-fade-up">
      <ShelfHeader
        icon={<Plug size={15} />}
        eyebrow="MCP Servers"
        title="How an outside agent connects"
        sub="One endpoint per context product. The same grant, the same masking, the same ledger entry as every other consumption path — MCP is a protocol, not a second security model."
        right={
          <div className="rounded-xl border border-ink-900/[0.08] bg-white/80 px-4 py-3 backdrop-blur-sm">
            <div className="text-[10.5px] font-semibold uppercase tracking-[0.14em] text-ink-500">
              Serving now
            </div>
            <div className="mt-1 flex items-baseline gap-2">
              <span className="figure text-[30px] leading-none">{live.length}</span>
              <span className="text-[12px] text-ink-400">of {servers.length}</span>
            </div>
          </div>
        }
      />

      {loading && <Loading rows={4} />}
      {error && <ErrorNote error={error} />}

      {data && (
        <>
          <Section
            title="Endpoints"
            icon={<Radio size={15} />}
            sub="Derived from the product key, never stored — a URL that drifts from the product it serves is a support ticket nobody can reproduce."
            bodyClass="p-0"
          >
            {servers.length === 0 ? (
              <Empty
                icon={<Plug size={19} />}
                title="No context products yet."
                detail="An MCP endpoint exists for every product. Build one in a lake, promote it, and it becomes reachable here."
              />
            ) : (
              <ul className="stagger divide-y divide-ink-900/[0.05]">
                {servers.map((s) => (
                  <li key={s.product_id} className="px-5 py-4 transition-colors hover:bg-paper">
                    <div className="flex flex-wrap items-center gap-2">
                      <Link
                        to={`/products/${s.product_id}`}
                        className="text-[14px] font-semibold text-ink-900 transition-colors hover:text-brand-600"
                      >
                        {s.product}
                      </Link>
                      <Chip variant="light">{s.lake}</Chip>
                      {s.live ? (
                        <Badge tone="ok">
                          <span className="live-dot !h-1.5 !w-1.5" /> serving {s.serving_version}
                        </Badge>
                      ) : (
                        <Badge
                          tone="muted"
                          title="The endpoint resolves, but nothing is promoted behind it — an agent pointed here cannot be answered."
                        >
                          nothing promoted
                        </Badge>
                      )}
                      <button
                        className="btn btn-light ml-auto !px-2.5 !py-1 !text-[11.5px]"
                        onClick={() => setConfigFor(configFor?.id === s.product_id ? null : { id: s.product_id })}
                      >
                        {configFor?.id === s.product_id ? 'Hide config' : 'Client config'}
                      </button>
                    </div>

                    <div className="mt-1.5 flex flex-wrap items-center gap-x-4 gap-y-1">
                      <code className="font-mono text-[11.5px] text-ink-600">{s.endpoint}</code>
                      <span
                        className={cx(
                          'text-[11.5px]',
                          s.grants === 0 ? 'text-warn' : 'text-ink-400',
                        )}
                        title={
                          s.grants === 0
                            ? 'No grant reaches this endpoint. It will refuse every caller — which otherwise surfaces only as a 403 in somebody else’s agent logs.'
                            : undefined
                        }
                      >
                        {s.grants === 0 ? (
                          <span className="inline-flex items-center gap-1">
                            <AlertTriangle size={11} /> no grants — refuses every caller
                          </span>
                        ) : (
                          `${s.grants} grant${s.grants === 1 ? '' : 's'}${s.agent_grants ? ` · ${s.agent_grants} to agents` : ''}`
                        )}
                      </span>
                    </div>

                    {configFor?.id === s.product_id && <ClientConfig productId={s.product_id} />}
                  </li>
                ))}
              </ul>
            )}
          </Section>

          <div className="grid gap-5 lg:grid-cols-2">
            <Section title="Two surfaces, certified differently" icon={<ShieldCheck size={15} />}>
              <div className="space-y-3">
                {(data.surfaces ?? []).map((s: any) => (
                  <div key={s.id} className="rounded-lg border border-ink-900/[0.08] bg-paper p-3.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-[13px] font-semibold text-ink-900">{s.label}</span>
                      <Chip variant="brand">certifies {s.certifies}</Chip>
                    </div>
                    <p className="mt-1 text-[12px] leading-relaxed text-ink-500">{s.blurb}</p>
                    <div className="mt-2 flex flex-wrap gap-1">
                      {s.tools.map((t: string) => (
                        <code
                          key={t}
                          className="rounded bg-ink-900/[0.04] px-1.5 py-0.5 font-mono text-[10.5px] text-ink-600"
                        >
                          {t}
                        </code>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </Section>

            <Section title="Authentication" icon={<KeyRound size={15} />}>
              <dl className="space-y-2.5 text-[12.5px]">
                <div className="flex justify-between gap-3">
                  <dt className="text-ink-500">Method</dt>
                  <dd className="font-mono text-ink-800">{data.auth?.method}</dd>
                </div>
                <div className="flex justify-between gap-3">
                  <dt className="text-ink-500">Token shape</dt>
                  <dd className="font-mono text-[11px] text-ink-800">{data.auth?.token_shape}</dd>
                </div>
                <div className="flex justify-between gap-3">
                  <dt className="text-ink-500">Transports</dt>
                  <dd className="font-mono text-[11px] text-ink-800">
                    {(data.transports ?? []).join(' · ')}
                  </dd>
                </div>
              </dl>
              <p className="mt-3 border-t border-ink-900/[0.06] pt-2.5 text-[11.5px] leading-relaxed text-ink-500">
                {data.auth?.note}
              </p>
            </Section>
          </div>

          <div className="rounded-xl border border-ink-900/[0.08] bg-paper px-4 py-3">
            <p className="text-[12px] leading-relaxed text-ink-600">{data.note}</p>
          </div>
        </>
      )}
    </div>
  )
}

function ClientConfig({ productId }: { productId: string }) {
  const { data, error, loading } = useApi<any>(() => api.mcpClientConfig(productId), [productId])
  const [copied, setCopied] = useState(false)

  const block = data ? JSON.stringify(data.config, null, 2) : ''

  return (
    <div className="mt-3 rounded-xl border border-ink-900/[0.08] bg-paper-50 p-4">
      {loading && <Loading rows={2} />}
      {error && <ErrorNote error={error} />}
      {data && (
        <>
          <div className="flex items-center justify-between gap-3">
            <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
              Paste into your agent
            </span>
            <button
              className="btn btn-light !px-2.5 !py-1 !text-[11.5px]"
              onClick={() => {
                void navigator.clipboard?.writeText(block)
                setCopied(true)
                setTimeout(() => setCopied(false), 1600)
              }}
            >
              {copied ? <Check size={12} /> : <Copy size={12} />}
              {copied ? 'Copied' : 'Copy'}
            </button>
          </div>
          <pre className="mt-2 overflow-x-auto rounded-lg border border-ink-900/[0.07] bg-white p-3 font-mono text-[11px] leading-relaxed text-ink-700">
            {block}
          </pre>

          <div className="mt-3 flex items-start gap-2 rounded-lg border border-warn/30 bg-warn/[0.06] px-3 py-2">
            <AlertTriangle size={13} className="mt-0.5 shrink-0 text-warn" />
            <span className="text-[11.5px] leading-relaxed text-ink-700">{data.warning}</span>
          </div>

          <ol className="mt-3 space-y-1">
            {(data.next_steps ?? []).map((n: string, i: number) => (
              <li key={i} className="flex gap-2 text-[12px] leading-relaxed text-ink-600">
                <span className="font-mono text-[11px] text-brand-600">{i + 1}</span>
                {n}
              </li>
            ))}
          </ol>
        </>
      )}
    </div>
  )
}
