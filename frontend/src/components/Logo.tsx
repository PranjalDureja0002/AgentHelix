import { clsx } from '../lib/format'
import { BRAND } from '../brand'

export function Logo({
  className,
  subtitle,
  size = 34,
}: {
  className?: string
  subtitle?: string
  size?: number
}) {
  const markSize = size
  const wordmarkSize = Math.max(15, Math.round(size * 0.56))
  return (
    <div className={clsx('flex items-center gap-3', className)}>
      <span
        className="inline-flex shrink-0 select-none items-center justify-center rounded-[9px] text-white"
        style={{
          width: markSize,
          height: markSize,
          background: 'linear-gradient(115deg,#2f6dff 0%,#7c5cdb 48%,#e26fb0 100%)',
        }}
        aria-hidden="true"
      >
        <svg
          viewBox="0 0 24 24"
          width={markSize * 0.58}
          height={markSize * 0.58}
          fill="none"
          stroke="currentColor"
          strokeWidth={1.8}
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <circle cx="12" cy="5" r="2" />
          <circle cx="5" cy="19" r="2" />
          <circle cx="19" cy="19" r="2" />
          <path d="M12 7v5m0 0l-5.5 5M12 12l5.5 5" />
        </svg>
      </span>
      <span
        className="font-serif font-bold tracking-tight text-ink-900"
        style={{ fontSize: wordmarkSize }}
      >
        {BRAND.name}
      </span>
      {subtitle && (
        <span className="hidden rounded-md border border-ink-900/[0.10] bg-white px-2.5 py-1 font-mono text-[9.5px] font-medium uppercase tracking-[0.18em] text-ink-500 sm:inline-block">
          {subtitle}
        </span>
      )}
    </div>
  )
}
