import { clsx } from '../lib/format'
import { BRAND } from '../brand'
import pwcWordmark from '../pwc-assets/pwc-com-wordmark.png'

export function Logo({
  className,
  subtitle,
  size = 34,
}: {
  className?: string
  subtitle?: string
  size?: number
}) {
  return (
    <div className={clsx('flex items-center gap-2.5', className)}>
      <img
        src={pwcWordmark}
        alt="PwC"
        className="w-auto shrink-0 select-none"
        style={{ height: Math.round(size * 0.74) }}
      />
      <span className="w-px shrink-0 rounded-full bg-ink-900/15" style={{ height: Math.round(size * 0.6) }} aria-hidden="true" />
      <span
        className="font-serif font-bold leading-none tracking-tight text-ink-900"
        style={{ fontSize: Math.max(14, Math.round(size * 0.52)) }}
      >
        {BRAND.name}
      </span>
      {subtitle && (
        <span className="hidden rounded-md border border-ink-900/[0.10] bg-white px-2.5 py-1 text-[10px] font-semibold uppercase tracking-[0.14em] text-ink-500 sm:inline-block">
          {subtitle}
        </span>
      )}
    </div>
  )
}
