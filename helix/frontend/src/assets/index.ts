/**
 * The asset registry.
 *
 * Every image in the product is referenced by NAME from here, never by a
 * relative path from a component. Three reasons, in order of how much they
 * cost when ignored:
 *
 * · A path typed in a component is a path Vite cannot check. It fails at
 *   runtime, on the one screen nobody opened before the demo.
 * · Alt text belongs with the asset, not with each of the six places it is
 *   used. Decorative art carries `alt: ''` exactly once, here, rather than
 *   being given six different well-meant descriptions of a gradient.
 * · `#FD5108` is the logo swoosh and nothing else. Keeping the marks in one
 *   registry is what makes "which file is the wordmark" a question with one
 *   answer.
 *
 * Names describe the asset's ROLE, not its filename. The files were exported
 * from a brand pack and are named `newUI_4.webp`; that is not a name any screen
 * should have to reason about.
 */

import brandLogo from './pwc-full/brand-logo.png'
import helixNew from './pwc-full/helix_new.png'
import iop1 from './pwc-full/iop1.png'
import newLogo from './pwc-full/newlogo.png'
import banner1 from './pwc-full/pwc-com-banner-1.jpg'
import banner2 from './pwc-full/pwc-com-banner-2.webp'
import agentHelixArt from './pwc-full/agenthelix.png'
import banner3 from './pwc-full/pwc-com-banner-3.jpg'
import banner4 from './pwc-full/pwc-com-banner-4.jpg'
import comLogoDark from './pwc-full/pwc-com-logo-dark.png'
import comLogo from './pwc-full/pwc-com-logo.png'
import comWordmark from './pwc-full/pwc-com-wordmark.png'
import pwcImg2 from './pwc-full/pwc_img2.jpg'
import pwcImg3 from './pwc-full/pwcimg3.jpg'
import pwcImg4 from './pwc-full/pwcimg4.jpg'
import pwcImg5 from './pwc-full/pwcimg5.jpg'

import helixHero from './helix/helix-hero.png'
import helixMarkPng from './helix/helix-mark.png'
import platformArt from './helix/platform-art.png'
import helixBrandLogo from './helix/brand-logo.png'

export type AssetKind = 'logo' | 'wordmark' | 'banner' | 'photograph' | 'illustration'

export interface AssetEntry {
  readonly src: string
  readonly kind: AssetKind
  /**
   * Empty string means genuinely decorative — the element gets `alt=""` and
   * disappears from the accessibility tree, which is correct for a gradient
   * and wrong for a logo.
   */
  readonly alt: string
  readonly file: string
}

export const ASSETS = {
  // ---- Marks -------------------------------------------------------------
  pwcLogo: { src: comLogo, kind: 'logo', alt: 'PwC', file: 'pwc-com-logo.png' },
  pwcLogoDark: { src: comLogoDark, kind: 'logo', alt: 'PwC', file: 'pwc-com-logo-dark.png' },
  pwcWordmark: { src: comWordmark, kind: 'wordmark', alt: 'PwC', file: 'pwc-com-wordmark.png' },
  pwcBrandLogo: { src: brandLogo, kind: 'logo', alt: 'PwC', file: 'brand-logo.png' },
  pwcLogoAlt: { src: newLogo, kind: 'logo', alt: 'PwC', file: 'newlogo.png' },
  helixMark: { src: helixNew, kind: 'logo', alt: 'Context Helix', file: 'helix_new.png' },
  helixMarkFlat: { src: helixMarkPng, kind: 'logo', alt: 'Context Helix', file: 'helix/helix-mark.png' },
  helixBrandLogo: { src: helixBrandLogo, kind: 'logo', alt: 'Context Helix', file: 'helix/brand-logo.png' },

  // ---- Banners — wide, for hero bands and cover blocks --------------------
  banner1: { src: banner1, kind: 'banner', alt: '', file: 'pwc-com-banner-1.jpg' },
  banner2: { src: banner2, kind: 'banner', alt: '', file: 'pwc-com-banner-2.webp' },
  banner3: { src: banner3, kind: 'banner', alt: '', file: 'pwc-com-banner-3.jpg' },
  /** The helix form. Used as a large, low-opacity backdrop — decorative. */
  helixArt: { src: agentHelixArt, kind: 'illustration', alt: '', file: 'agenthelix.png' },
  banner4: { src: banner4, kind: 'banner', alt: '', file: 'pwc-com-banner-4.jpg' },

  // ---- Photography -------------------------------------------------------
  photo1: { src: pwcImg2, kind: 'photograph', alt: '', file: 'pwc_img2.jpg' },
  photo2: { src: pwcImg3, kind: 'photograph', alt: '', file: 'pwcimg3.jpg' },
  photo3: { src: pwcImg4, kind: 'photograph', alt: '', file: 'pwcimg4.jpg' },
  photo4: { src: pwcImg5, kind: 'photograph', alt: '', file: 'pwcimg5.jpg' },

  // ---- Illustration ------------------------------------------------------
  platformArt: { src: platformArt, kind: 'illustration', alt: '', file: 'helix/platform-art.png' },
  helixHero: { src: helixHero, kind: 'illustration', alt: '', file: 'helix/helix-hero.png' },
  productShot: { src: iop1, kind: 'illustration', alt: '', file: 'iop1.png' },

  // ---- Deliberately absent · third-party 3D stock -------------------------
  //
  // `newUI_1..10.webp`, `new-img-1.webp` and `uii10.webp` are still on disk in
  // `pwc-full/`, and they have **no entry here on purpose.**
  //
  // The first three are purple/indigo 3D illustration stock — glass shields,
  // floating brains with thumbs up and down, isometric platform stacks. They
  // are not PwC. They were once registered as `texture`, which reads as "brand
  // surface", and that is exactly how a purple shield ended up on the landing
  // page. `uii10.webp` is genuine but is a screen capture of pwc.com with the
  // live site's own navigation bar baked into the frame.
  //
  // Since this registry is the only supported way to reach an image, leaving
  // them out is what makes them unreachable rather than merely discouraged —
  // and it keeps 475KB of unrendered stock out of the bundle, which a comment
  // could not do. PwC photography is `banner*` and `photo*`; the brand's own
  // geometry is the parallelogram, drawn in CSS.
} as const satisfies Record<string, AssetEntry>

export type AssetName = keyof typeof ASSETS

/** `asset('pwcWordmark')` → the resolved URL. Typo-proof at compile time. */
export function asset(name: AssetName): string {
  return ASSETS[name].src
}

/** `altFor('pwcWordmark')` → `'PwC'`; decorative assets return `''` by design. */
export function altFor(name: AssetName): string {
  return ASSETS[name].alt
}

/** Everything of one kind, for a gallery or a rotating cover. */
export function assetsOfKind(kind: AssetKind): AssetEntry[] {
  return (Object.keys(ASSETS) as AssetName[]).map((k) => ASSETS[k]).filter((a) => a.kind === kind)
}

/**
 * The marks a screen is likely to reach for by role rather than by name.
 * `logoSwoosh` is intentionally absent — `#FD5108` belongs to the mark files
 * and never to a UI fill.
 */
export const BRAND = {
  wordmark: ASSETS.pwcWordmark,
  logo: ASSETS.pwcLogo,
  logoDark: ASSETS.pwcLogoDark,
  productMark: ASSETS.helixMark,
} as const
