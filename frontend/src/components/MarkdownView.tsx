import { type ReactNode } from 'react'

const INLINE = /(\[([^\]]+)\]\(([^)]+)\))|(\*\*([^*]+)\*\*)|(`([^`]+)`)/

function inline(text: string, onLink?: (path: string) => void): ReactNode[] {
  const out: ReactNode[] = []
  let rest = text
  let key = 0
  for (;;) {
    const m = rest.match(INLINE)
    if (!m || m.index == null) {
      out.push(rest)
      break
    }
    if (m.index > 0) out.push(rest.slice(0, m.index))
    if (m[1]) {
      const label = m[2]
      const url = m[3]
      const internal = url.endsWith('.md')
      out.push(
        <a
          key={key++}
          className="cursor-pointer text-brand-600 hover:underline"
          onClick={internal && onLink ? () => onLink(url.replace(/^\//, '')) : undefined}
          href={internal ? undefined : url}
          target={internal ? undefined : '_blank'}
          rel="noreferrer"
        >
          {label}
        </a>,
      )
    } else if (m[4]) {
      out.push(<strong key={key++} className="text-ink-900">{m[5]}</strong>)
    } else if (m[6]) {
      out.push(<code key={key++} className="rounded bg-ink-900/[0.06] px-1 py-0.5 font-mono text-[0.86em] text-ink-800">{m[7]}</code>)
    }
    rest = rest.slice(m.index + m[0].length)
  }
  return out
}

// Lightweight markdown renderer with clickable context (.md) links.
export function MarkdownView({ body, onLink }: { body: string; onLink?: (path: string) => void }) {
  const lines = (body || '').split('\n')
  const out: ReactNode[] = []
  let i = 0
  let key = 0
  while (i < lines.length) {
    const ln = lines[i]
    if (ln.startsWith('```')) {
      const code: string[] = []
      i++
      while (i < lines.length && !lines[i].startsWith('```')) { code.push(lines[i]); i++ }
      i++
      out.push(<pre key={key++} className="my-2 overflow-x-auto rounded-lg bg-ink-900 p-3 font-mono text-[11.5px] leading-relaxed text-paper-100"><code>{code.join('\n')}</code></pre>)
      continue
    }
    if (ln.startsWith('### ')) out.push(<h4 key={key++} className="mt-3 text-[12.5px] font-semibold uppercase tracking-wide text-ink-500">{inline(ln.slice(4), onLink)}</h4>)
    else if (ln.startsWith('## ')) out.push(<h3 key={key++} className="mt-3 text-[14px] font-semibold text-ink-900">{inline(ln.slice(3), onLink)}</h3>)
    else if (ln.startsWith('# ')) out.push(<h2 key={key++} className="mt-1 font-serif text-[18px] font-semibold text-ink-900">{inline(ln.slice(2), onLink)}</h2>)
    else if (ln.startsWith('- ') || ln.startsWith('* ')) {
      const items: string[] = []
      while (i < lines.length && (lines[i].startsWith('- ') || lines[i].startsWith('* '))) { items.push(lines[i].slice(2)); i++ }
      out.push(<ul key={key++} className="my-1.5 list-disc space-y-0.5 pl-5 text-[12.5px] text-ink-700">{items.map((it, j) => <li key={j}>{inline(it, onLink)}</li>)}</ul>)
      continue
    }
    else if (ln.startsWith('> ')) out.push(<blockquote key={key++} className="my-1.5 border-l-2 border-warn/50 bg-warn/[0.05] px-3 py-1 text-[12.5px] text-ink-600">{inline(ln.slice(2), onLink)}</blockquote>)
    else if (ln.trim() !== '') out.push(<p key={key++} className="my-1 text-[12.5px] leading-relaxed text-ink-700">{inline(ln, onLink)}</p>)
    i++
  }
  return <div>{out}</div>
}
