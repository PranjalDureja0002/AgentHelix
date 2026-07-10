import { useState } from 'react'
import { Check, Copy, Plug, Terminal, Wrench } from 'lucide-react'
import { Badge, TabHeader } from '../../components/ui'
import { API_BASE, apiGet } from '../../lib/api'
import { useSession } from '../../lib/session'
import { useAsync } from '../../lib/useAsync'

export function McpTab() {
  const persona = useSession((s) => s.persona)
  const mcp = useAsync<any>(() => apiGet('/consume/mcp'), [persona.email])
  const products = useAsync<any[]>(() => apiGet('/consume/products'), [persona.email])
  const base = `${API_BASE}/consume`

  const config = JSON.stringify({
    mcpServers: {
      'cortex-okf': { type: 'http', url: base, description: mcp.data?.description || 'OKF Context Lake' },
    },
  }, null, 2)

  return (
    <div className="space-y-7">
      <TabHeader
        eyebrow="Context MCP Hub"
        title={<>Serve context to <span className="text-sheen">any agent</span></>}
        sub="The governed front door. External copilots, MCP clients, and BI tools consume the OKF Context Lake here — read-only, cited, permission-aware. The platform never runs the agent; it serves the context."
        right={<Badge tone="ok"><Plug size={13} /> {mcp.data?.name ?? 'cortex-okf'} · v{mcp.data?.version ?? '0.1'}</Badge>}
      />

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Copyable title="MCP client config" icon={<Plug size={15} />} text={config} lang="json" />
        <Copyable title="Or call the REST gateway" icon={<Terminal size={15} />} lang="bash"
          text={`# search governed context\ncurl "${base}/search?q=headcount&product=<slug>"\n\n# governed data query (SQL + shield + rows)\ncurl -X POST "${base}/data" \\\n  -H "Content-Type: application/json" \\\n  -d '{"question":"How many active employees?","product":"<slug>"}'`} />
      </div>

      <section className="space-y-3">
        <h2 className="flex items-center gap-2 font-serif text-[20px] font-semibold tracking-tight text-ink-900"><Wrench size={17} /> Tools exposed</h2>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {(mcp.data?.tools ?? []).map((t: any) => (
            <div key={t.name} className="rounded-xl border border-ink-900/[0.08] bg-white p-4 shadow-card-soft">
              <div className="flex items-center gap-2">
                <span className="font-mono text-[13px] font-semibold text-brand-600">{t.name}</span>
              </div>
              <div className="mt-1 text-[12.5px] text-ink-500">{t.description}</div>
              <div className="mt-2 inline-block rounded bg-paper-100 px-2 py-1 font-mono text-[10.5px] text-ink-500">{t.http}</div>
            </div>
          ))}
        </div>
      </section>

      <section className="space-y-3">
        <h2 className="font-serif text-[20px] font-semibold tracking-tight text-ink-900">Available Context Products</h2>
        <div className="flex flex-wrap gap-2">
          {(products.data ?? []).map((p) => (
            <span key={p.slug} className="inline-flex items-center gap-2 rounded-lg border border-ink-900/[0.1] bg-white px-3 py-2 text-[12.5px] shadow-card-soft">
              <span className="font-semibold text-ink-800">{p.name}</span>
              <span className="font-mono text-[10.5px] text-ink-400">{p.slug}</span>
              <Badge tone={p.status === 'published' ? 'ok' : 'muted'}>{p.status}</Badge>
            </span>
          ))}
        </div>
      </section>
    </div>
  )
}

function Copyable({ title, icon, text, lang }: { title: string; icon: any; text: string; lang: string }) {
  const [copied, setCopied] = useState(false)
  async function copy() {
    try { await navigator.clipboard.writeText(text); setCopied(true); setTimeout(() => setCopied(false), 1500) } catch { /* ignore */ }
  }
  return (
    <div className="overflow-hidden rounded-2xl border border-ink-900/[0.08] bg-white shadow-card-soft">
      <div className="flex items-center justify-between border-b border-ink-900/[0.06] px-4 py-2.5">
        <div className="flex items-center gap-2 text-[12.5px] font-semibold text-ink-800">{icon} {title}</div>
        <button onClick={copy} className="inline-flex items-center gap-1.5 rounded-lg border border-ink-900/[0.12] px-2.5 py-1.5 text-[11.5px] font-semibold text-ink-600 hover:border-brand-500/40">
          {copied ? <><Check size={13} className="text-ok" /> Copied</> : <><Copy size={13} /> Copy</>}
        </button>
      </div>
      <pre className="overflow-x-auto bg-ink-900 p-4 font-mono text-[11.5px] leading-relaxed text-paper-100"><code>{text}</code></pre>
      <div className="px-4 py-1.5 font-mono text-[10px] uppercase tracking-wider text-ink-400">{lang}</div>
    </div>
  )
}
