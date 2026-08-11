import { Fragment, useMemo, useState, type ReactNode } from 'react'
import { cx, Segmented } from './ui'

/**
 * Markdown — Rendered by default, Source one click away.
 *
 * Two rules from the User Journey document are implemented here, and both are
 * about who the document is for:
 *
 * · **Rendered is always the default.** The people who review a context
 *   document are not the people who wrote its markup, and opening on the source
 *   quietly says the artefact belongs to engineering.
 * · **YAML is storage, never UI.** Frontmatter is parsed out and shown as
 *   labelled attributes with the rest of the document's typography. Nobody is
 *   asked to read `certification: gold` off a grey block to find out whether a
 *   thing is certified. The raw text is still one click away under Source,
 *   because an auditor is entitled to the bytes.
 *
 * The renderer builds React elements rather than HTML strings, so no document —
 * including one that arrived from a connector — can inject markup into the
 * page. There is no `dangerouslySetInnerHTML` in this file and there should
 * never be one.
 */

export interface ParsedDoc {
  frontmatter: Record<string, string | string[]>
  body: string
  raw: string
}

/**
 * Splits `---` frontmatter off the top. Deliberately a small parser: keys,
 * scalars, and `- ` lists. Anything more structural than that is configuration
 * pretending to be a document, and belongs in a typed field.
 */
export function splitFrontmatter(src: string): ParsedDoc {
  const raw = src ?? ''
  const match = /^---\r?\n([\s\S]*?)\r?\n---\r?\n?/.exec(raw)
  if (!match) return { frontmatter: {}, body: raw, raw }

  const frontmatter: Record<string, string | string[]> = {}
  let key: string | null = null
  for (const line of match[1].split(/\r?\n/)) {
    if (!line.trim()) continue
    const item = /^\s*-\s+(.*)$/.exec(line)
    if (item && key) {
      const cur = frontmatter[key]
      const value = unquote(item[1])
      frontmatter[key] = Array.isArray(cur) ? [...cur, value] : cur ? [String(cur), value] : [value]
      continue
    }
    const kv = /^([A-Za-z0-9_.-]+)\s*:\s*(.*)$/.exec(line)
    if (kv) {
      key = kv[1]
      const value = kv[2].trim()
      if (value === '') frontmatter[key] = []
      else if (/^\[.*\]$/.test(value))
        frontmatter[key] = value
          .slice(1, -1)
          .split(',')
          .map((v) => unquote(v.trim()))
          .filter(Boolean)
      else frontmatter[key] = unquote(value)
    }
  }
  return { frontmatter, body: raw.slice(match[0].length), raw }
}

function unquote(v: string): string {
  return v.replace(/^['"]|['"]$/g, '')
}

// ---------------------------------------------------------------------------
//  Inline rendering
// ---------------------------------------------------------------------------
const INLINE = /(`[^`]+`)|(\*\*[^*]+\*\*)|(\*[^*\n]+\*)|(_[^_\n]+_)|(\[[^\]]+\]\([^)\s]+\))/g

/** Anything not obviously a document link is dropped rather than rendered. */
function safeHref(href: string): string | undefined {
  const t = href.trim()
  return /^(https?:\/\/|mailto:|#|\/)/i.test(t) ? t : undefined
}

function inline(text: string, keyBase: string): ReactNode[] {
  const out: ReactNode[] = []
  let last = 0
  let m: RegExpExecArray | null
  INLINE.lastIndex = 0
  let n = 0
  while ((m = INLINE.exec(text))) {
    if (m.index > last) out.push(text.slice(last, m.index))
    const tok = m[0]
    const key = `${keyBase}-i${n++}`
    if (tok.startsWith('`')) {
      out.push(<code key={key}>{tok.slice(1, -1)}</code>)
    } else if (tok.startsWith('**')) {
      out.push(<strong key={key}>{tok.slice(2, -2)}</strong>)
    } else if (tok.startsWith('*') || tok.startsWith('_')) {
      out.push(<em key={key}>{tok.slice(1, -1)}</em>)
    } else {
      const link = /^\[([^\]]+)\]\(([^)\s]+)\)$/.exec(tok)
      const href = link ? safeHref(link[2]) : undefined
      if (link && href) {
        const external = /^https?:\/\//i.test(href)
        out.push(
          <a key={key} href={href} {...(external ? { target: '_blank', rel: 'noreferrer noopener' } : {})}>
            {link[1]}
          </a>,
        )
      } else if (link) {
        out.push(<span key={key}>{link[1]}</span>)
      } else {
        out.push(tok)
      }
    }
    last = m.index + tok.length
  }
  if (last < text.length) out.push(text.slice(last))
  return out
}

// ---------------------------------------------------------------------------
//  Block rendering
// ---------------------------------------------------------------------------
function renderBlocks(src: string): ReactNode[] {
  const lines = src.replace(/\r\n/g, '\n').split('\n')
  const out: ReactNode[] = []
  let i = 0
  let n = 0

  const push = (node: ReactNode) => out.push(<Fragment key={`b${n++}`}>{node}</Fragment>)

  while (i < lines.length) {
    const line = lines[i]

    if (!line.trim()) {
      i++
      continue
    }

    // fenced code
    const fence = /^```(\w+)?\s*$/.exec(line)
    if (fence) {
      const buf: string[] = []
      i++
      while (i < lines.length && !/^```\s*$/.test(lines[i])) buf.push(lines[i++])
      i++
      push(
        <pre>
          <code>{buf.join('\n')}</code>
        </pre>,
      )
      continue
    }

    // heading
    const h = /^(#{1,4})\s+(.*)$/.exec(line)
    if (h) {
      const level = h[1].length
      const content = inline(h[2], `h${n}`)
      push(
        level === 1 ? <h1>{content}</h1> : level === 2 ? <h2>{content}</h2> : level === 3 ? <h3>{content}</h3> : <h4>{content}</h4>,
      )
      i++
      continue
    }

    // horizontal rule
    if (/^\s*(---|\*\*\*|___)\s*$/.test(line)) {
      push(<hr />)
      i++
      continue
    }

    // table
    if (/^\s*\|/.test(line) && i + 1 < lines.length && /^\s*\|?[\s:|-]+\|[\s:|-]*$/.test(lines[i + 1])) {
      const cells = (row: string) =>
        row
          .trim()
          .replace(/^\||\|$/g, '')
          .split('|')
          .map((c) => c.trim())
      const head = cells(line)
      i += 2
      const body: string[][] = []
      while (i < lines.length && /^\s*\|/.test(lines[i])) body.push(cells(lines[i++]))
      push(
        <div className="scroll-x">
          <table>
            <thead>
              <tr>
                {head.map((c, ci) => (
                  <th key={ci}>{inline(c, `th${n}-${ci}`)}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {body.map((r, ri) => (
                <tr key={ri}>
                  {r.map((c, ci) => (
                    <td key={ci}>{inline(c, `td${n}-${ri}-${ci}`)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>,
      )
      continue
    }

    // blockquote
    if (/^\s*>\s?/.test(line)) {
      const buf: string[] = []
      while (i < lines.length && /^\s*>\s?/.test(lines[i])) buf.push(lines[i++].replace(/^\s*>\s?/, ''))
      push(<blockquote>{inline(buf.join(' '), `q${n}`)}</blockquote>)
      continue
    }

    // lists
    const bullet = /^\s*[-*+]\s+/
    const ordered = /^\s*\d+[.)]\s+/
    if (bullet.test(line) || ordered.test(line)) {
      const isOrdered = ordered.test(line)
      const re = isOrdered ? ordered : bullet
      const items: string[] = []
      while (i < lines.length && re.test(lines[i])) items.push(lines[i++].replace(re, ''))
      const rendered = items.map((it, ii) => <li key={ii}>{inline(it, `li${n}-${ii}`)}</li>)
      push(isOrdered ? <ol>{rendered}</ol> : <ul>{rendered}</ul>)
      continue
    }

    // paragraph — consumes until a blank line or the start of another block
    const para: string[] = []
    while (
      i < lines.length &&
      lines[i].trim() &&
      !/^(#{1,4})\s/.test(lines[i]) &&
      !/^```/.test(lines[i]) &&
      !/^\s*>/.test(lines[i]) &&
      !bullet.test(lines[i]) &&
      !ordered.test(lines[i]) &&
      !/^\s*\|/.test(lines[i])
    ) {
      para.push(lines[i++])
    }
    push(<p>{inline(para.join(' '), `p${n}`)}</p>)
  }

  return out
}

// ---------------------------------------------------------------------------
//  Attributes strip — frontmatter, rendered as fields rather than as YAML
// ---------------------------------------------------------------------------
function Attributes({ data }: { data: Record<string, string | string[]> }) {
  const keys = Object.keys(data)
  if (!keys.length) return null
  return (
    <dl className="mb-4 flex flex-wrap gap-x-6 gap-y-2 rounded-xl border border-ink-900/[0.07] bg-paper-50 px-4 py-3">
      {keys.map((k) => {
        const v = data[k]
        return (
          <div key={k} className="min-w-0">
            <dt className="text-[10.5px] font-semibold uppercase tracking-[0.1em] text-ink-400">
              {k.replace(/[_-]+/g, ' ')}
            </dt>
            <dd className="mt-0.5 flex flex-wrap gap-1">
              {Array.isArray(v) ? (
                v.length ? (
                  v.map((item) => (
                    <span key={item} className="chip chip-light">
                      {item}
                    </span>
                  ))
                ) : (
                  <span className="text-[12px] text-ink-300">none</span>
                )
              ) : (
                <span className="font-mono text-[12px] text-ink-700">{v}</span>
              )}
            </dd>
          </div>
        )
      })}
    </dl>
  )
}

// ---------------------------------------------------------------------------
//  Markdown
// ---------------------------------------------------------------------------
export function Markdown({
  source,
  showAttributes = true,
  showToggle = true,
  className,
  maxHeight,
}: {
  source: string
  /** Frontmatter as labelled fields above the document. */
  showAttributes?: boolean
  showToggle?: boolean
  className?: string
  maxHeight?: number
}) {
  const [view, setView] = useState<'rendered' | 'source'>('rendered')
  const doc = useMemo(() => splitFrontmatter(source ?? ''), [source])
  const blocks = useMemo(() => (view === 'rendered' ? renderBlocks(doc.body) : []), [doc.body, view])

  return (
    <div className={cx('min-w-0', className)}>
      {showToggle && (
        <div className="mb-3 flex justify-end">
          <Segmented
            size="sm"
            ariaLabel="Document view"
            value={view}
            onChange={setView}
            options={[
              { value: 'rendered', label: 'Rendered' },
              { value: 'source', label: 'Source' },
            ]}
          />
        </div>
      )}

      <div className={maxHeight ? 'overflow-y-auto' : undefined} style={maxHeight ? { maxHeight } : undefined}>
        {view === 'rendered' ? (
          <>
            {showAttributes && <Attributes data={doc.frontmatter} />}
            <div className="prose-helix max-w-reading">
              {blocks.length ? blocks : <p className="text-ink-300">This document is empty.</p>}
            </div>
          </>
        ) : (
          <pre className="scroll-x rounded-xl border border-ink-900/[0.07] bg-ink-900 p-3 font-mono text-[12px] leading-[1.6] text-ink-200">
            <code>{doc.raw}</code>
          </pre>
        )}
      </div>
    </div>
  )
}
