import { useOutletContext } from 'react-router-dom'
import { GitCommitVertical, Lock } from 'lucide-react'
import { Section } from '../../components/ui'
import { DevRelease } from '../lake/DevRelease'
import { ReleaseTrack } from '../lake/ReleaseTrack'

/**
 * Release, at the level it actually belongs to.
 *
 * A lake has no environments and never ships; a **product** does. Both release
 * gates live here because both are decisions about this product: gate 4 is
 * *"is the Dev pack fit to publish"*, and the freeze/promote track is
 * *"who signs off on serving it"* — and nobody signs off on their own.
 */
export function ProductRelease() {
  const { productId, overview, reload } = useOutletContext<any>()
  const name = overview?.product?.name

  return (
    <div className="space-y-5">
      <DevRelease productId={productId} productName={name} onPublished={reload} />
      <ReleaseTrack productId={productId} />

      <div className="grid gap-5 sm:grid-cols-2">
        <Section title="What a version pins" icon={<Lock size={15} />}>
          <ul className="space-y-1.5 text-[12.5px] text-ink-600">
            {[
              [
                'Lake tree at freeze',
                'Resolved as a record-time coordinate — one body of meaning, read as it stood, not a second copy to keep consistent',
              ],
              ['This product\'s own layer', 'Frozen with the shared layer, at the same instant'],
              ['Concept selector', 'Which concepts this product exposes'],
              ['Source bindings', 'A rebind changes what the governed SQL runs against'],
              ['Answering and judge model', 'A model name can change underneath a version'],
              ['Golden suite revision', 'What the certificate actually attests to'],
            ].map(([k, v]) => (
              <li key={k} className="flex gap-2">
                <GitCommitVertical size={13} className="mt-0.5 shrink-0 text-ink-300" />
                <span>
                  <strong className="text-ink-800">{k}</strong>
                  <span className="text-ink-400"> — {v}</span>
                </span>
              </li>
            ))}
          </ul>
        </Section>

        <Section title="Why Dev has no version row" icon={<GitCommitVertical size={15} />}>
          <p className="text-[12.5px] leading-relaxed text-ink-600">
            The stage vocabulary admits only <code className="font-mono text-[11.5px]">test</code>{' '}
            and <code className="font-mono text-[11.5px]">prod</code>. There is no draft version,
            because <strong>Dev is the lake plus this product's layer</strong> — curated in place,
            always current.
          </p>
          <p className="mt-2 text-[12.5px] leading-relaxed text-ink-600">
            That one choice turns release discipline from an expensive copy-management problem into
            a pointer move — which is also why a rollback is instant and cannot half-fail.
          </p>
        </Section>
      </div>
    </div>
  )
}
