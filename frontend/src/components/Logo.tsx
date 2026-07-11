import { clsx } from '../lib/format'
import logo from '../pwc-assets/newlogo.png'

// Context Helix brand lockup (DNA helix mark + wordmark).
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
        src={logo}
        alt="Context Helix"
        className="w-auto select-none"
        style={{ height: Math.round(size * 1.7) }}
      />
      {subtitle && (
        <span className="hidden rounded-md border border-ink-900/[0.10] bg-white px-2.5 py-1 text-[10px] font-semibold uppercase tracking-[0.14em] text-ink-500 sm:inline-block">
          {subtitle}
        </span>
      )}
    </div>
  )
}
