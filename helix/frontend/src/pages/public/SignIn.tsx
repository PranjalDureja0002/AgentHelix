import { useEffect, useState, type FormEvent } from 'react'
import { landingFor } from '../../shell/nav'
import { Link, useNavigate } from 'react-router-dom'
import { AlertCircle, ArrowRight, Building2, Check, Loader2, Lock, Mail, ShieldCheck } from 'lucide-react'
import { ASSETS } from '../../assets'
import { cx } from '../../components/ui'
import { useSession, type DevIdentity } from '../../lib/session'

/**
 * Sign-in.
 *
 * Two panels: the brand half carries the product claim, the form half carries
 * the work. The split exists because a full-bleed marketing background behind a
 * login form makes the form harder to read for no gain.
 *
 * The identity chooser below the form appears **only when the platform reports
 * dev mode** from `GET /auth/config`. It is not a demo affordance — it is the
 * access model made operable: switching identity redraws the entire navigation,
 * because what a persona cannot do is absent from their sidebar rather than
 * greyed.
 */
/**
 * Where Agent Builder lives, if this deployment has one.
 *
 * AgentHelix is two products behind one door, but they are separately
 * deployable and Agent Builder is not part of this bundle — it has no route
 * here. So its destination is deployment configuration, and when it is absent
 * the card says so plainly rather than offering a click that goes nowhere. A
 * disabled card with a reason is honest; a dead link is not.
 */
const AGENT_BUILDER_URL = (import.meta.env.VITE_AGENT_BUILDER_URL as string | undefined) || null

type ProductKey = 'helix' | 'agents'

export function SignIn() {
  const navigate = useNavigate()
  const signIn = useSession((s) => s.signIn)
  const signInAs = useSession((s) => s.signInAs)
  const loadAuthConfig = useSession((s) => s.loadAuthConfig)
  const authConfig = useSession((s) => s.authConfig)
  const status = useSession((s) => s.status)

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [product, setProduct] = useState<ProductKey>('helix')

  // Ask the platform what sign-in methods it actually offers, rather than
  // assuming. A password field rendered against an SSO-only deployment is a
  // dead end the user cannot diagnose.
  useEffect(() => {
    void loadAuthConfig()
  }, [loadAuthConfig])

  const devIdentities: DevIdentity[] = authConfig?.mode === 'dev' ? (authConfig.identities ?? []) : []
  // Before the config arrives, show the password path rather than an empty card;
  // once it arrives, render only what the deployment actually accepts.
  const showPassword = authConfig ? authConfig.methods.includes('password') : true

  /**
   * One sign-in, two destinations.
   *
   * The session is identical either way — same credential, same role binding,
   * same scope. Only where the browser lands differs, which is what makes this
   * a chooser and not two products with two logins. Inside Helix the landing
   * route is decided by the ACTING BINDING rather than a fixed path, so a
   * Consumer and a Steward signing in identically arrive somewhere different.
   */
  function enter(role: string | null | undefined) {
    if (product === 'agents' && AGENT_BUILDER_URL) {
      window.location.assign(AGENT_BUILDER_URL)
      return
    }
    navigate(landingFor(role))
  }

  async function submit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    setBusy(true)
    try {
      const session = await signIn({ method: 'password', email, password })
      enter(session?.role)
    } catch (err: any) {
      // The envelope's remediation is the useful half — show it when present.
      setError(err?.remediation ? `${err.message} ${err.remediation}` : (err?.message ?? 'Sign-in failed.'))
    } finally {
      setBusy(false)
    }
  }

  async function enterAs(identity: DevIdentity) {
    setError(null)
    setBusy(true)
    try {
      const session = await signInAs(identity)
      enter(session?.role ?? identity.role)
    } catch (err: any) {
      setError(err?.message ?? 'Could not switch identity.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="flex min-h-screen bg-white">
      <BrandPanel />

      <div className="flex flex-1 items-center justify-center px-6 py-12">
        <div className="w-full max-w-[420px]">
          <Link to="/" className="mb-10 flex items-center gap-3 lg:hidden">
            <img src={ASSETS.pwcWordmark.src} alt="PwC" className="h-7 w-auto" />
            <span className="border-l border-ink-900/15 pl-3 font-serif text-[18px] font-bold text-ink-900">
              Context Helix
            </span>
          </Link>

          <h1 className="font-serif text-[32px] leading-tight text-ink-900">Sign in</h1>
          <p className="mt-2 text-[13.5px] leading-relaxed text-ink-500">
            Access is granted by a role binding at a scope. Every action you take is stamped with
            the binding that authorised it.
          </p>

          <ProductChooser value={product} onChange={setProduct} />

          <form onSubmit={submit} className="mt-8 space-y-4">
            {showPassword && (
            <label className="block">
              <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
                Work email
              </span>
              <div className="mt-1.5 flex items-center gap-2.5 border border-ink-900/15 bg-white px-3 py-2.5 transition-colors focus-within:border-brand-500">
                <Mail size={15} className="shrink-0 text-ink-400" />
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@pwc.com"
                  autoComplete="username"
                  className="min-w-0 flex-1 bg-transparent text-[14px] text-ink-900 placeholder:text-ink-300 focus:outline-none"
                />
              </div>
            </label>
            )}

            {showPassword && (
            <label className="block">
              <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
                Password
              </span>
              <div className="mt-1.5 flex items-center gap-2.5 border border-ink-900/15 bg-white px-3 py-2.5 transition-colors focus-within:border-brand-500">
                <Lock size={15} className="shrink-0 text-ink-400" />
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  autoComplete="current-password"
                  className="min-w-0 flex-1 bg-transparent text-[14px] text-ink-900 placeholder:text-ink-300 focus:outline-none"
                />
              </div>
            </label>
            )}

            {error && (
              <div className="flex items-start gap-2.5 border border-danger/25 bg-danger/[0.06] px-3 py-2.5">
                <AlertCircle size={15} className="mt-px shrink-0 text-danger" />
                <p className="text-[12.5px] leading-relaxed text-ink-700">{error}</p>
              </div>
            )}

            {showPassword && (
            <button
              type="submit"
              disabled={busy || status === 'authenticating'}
              className="group flex w-full items-center justify-center gap-2.5 bg-pwc-logo-bright px-6 py-3 text-[13px] font-semibold text-white transition-colors hover:bg-brand-500 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {busy ? <Loader2 size={15} className="animate-spin" /> : null}
              {busy
                ? 'Signing in…'
                : `Sign in to ${product === 'agents' ? 'Agent Builder' : 'Context Helix'}`}
              {!busy && <ArrowRight size={15} className="transition-transform group-hover:translate-x-0.5" />}
            </button>
            )}

            {authConfig?.sso_start_url && (
              <button
                type="button"
                onClick={() => (window.location.href = authConfig.sso_start_url!)}
                className="flex w-full items-center justify-center gap-2.5 border border-ink-900/15 bg-white px-6 py-3 text-[13px] font-semibold text-ink-800 transition-colors hover:border-ink-900/30"
              >
                <Building2 size={15} />
                Continue with {authConfig.idp_name ?? 'single sign-on'}
              </button>
            )}

            {authConfig?.degraded && (
              <p className="text-[11.5px] leading-relaxed text-warn">
                The platform did not answer <code className="font-mono">/auth/config</code>. These
                options come from build configuration, not from the server.
              </p>
            )}
          </form>

          {devIdentities.length > 0 && (
            <div className="mt-9 border-t border-ink-900/[0.08] pt-6">
              <div className="flex items-center gap-2">
                <ShieldCheck size={13} className="text-ink-400" />
                <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
                  Development identities
                </span>
              </div>
              <p className="mt-1.5 text-[11.5px] leading-relaxed text-ink-400">
                This deployment reports <code className="font-mono">mode: dev</code>. Choosing an
                identity redraws the whole navigation — what a persona cannot reach is absent from
                their sidebar, not greyed.
              </p>
              <div className="mt-3 grid gap-1.5">
                {devIdentities.map((p) => {
                  const name = p.label ?? p.email ?? p.id
                  const scope = p.scope_paths?.[0]
                  return (
                    <button
                      key={p.id}
                      onClick={() => enterAs(p)}
                      disabled={busy}
                      className="group flex items-center gap-3 border border-ink-900/10 bg-white px-3 py-2 text-left transition-colors hover:border-brand-500/40 hover:bg-brand-50 disabled:opacity-50"
                    >
                      <span
                        className="flex h-7 w-7 shrink-0 items-center justify-center text-[10px] font-bold text-white"
                        style={{ background: 'linear-gradient(135deg,#D04A02,#EB8C00)' }}
                      >
                        {name
                          .split(/[\s_.@]/)
                          .filter(Boolean)
                          .map((w) => w[0])
                          .join('')
                          .slice(0, 2)
                          .toUpperCase()}
                      </span>
                      <span className="min-w-0 flex-1">
                        <span className="block truncate text-[12.5px] font-medium text-ink-900">{name}</span>
                        <span className="block truncate text-[11px] text-ink-400">
                          {(p.title ?? p.role ?? 'identity').replace(/_/g, ' ')}
                          {scope ? ` @ ${scope}` : ''}
                        </span>
                      </span>
                      <ArrowRight
                        size={14}
                        className="shrink-0 text-ink-300 transition-transform group-hover:translate-x-0.5 group-hover:text-brand-500"
                      />
                    </button>
                  )
                })}
              </div>
            </div>
          )}

          <p className="mt-8 text-[11px] leading-relaxed text-ink-400">
            © 2026 PwC. Strictly Private &amp; Confidential. Access to this platform is logged.
          </p>
        </div>
      </div>
    </div>
  )
}

// ---------------------------------------------------------------------------
/**
 * Which product to open after signing in.
 *
 * This is a destination, **not an authorisation**. The credential, the role
 * binding and the scope are identical whichever card is chosen — AgentHelix has
 * one RBAC across both engines, and picking a card cannot grant anything. The
 * copy says so, because a chooser at a login screen otherwise reads as "pick
 * your access level", which would be exactly wrong.
 *
 * Radios, not buttons: this is a single choice among a fixed set, and arrow
 * keys should move between them.
 */
function ProductChooser({
  value,
  onChange,
}: {
  value: ProductKey
  onChange: (v: ProductKey) => void
}) {
  const OPTIONS = [
    {
      key: 'helix' as const,
      name: 'Context Helix',
      blurb: 'Governed context, ontologies, catalogues',
      available: true,
    },
    {
      key: 'agents' as const,
      name: 'Agent Builder',
      blurb: 'Compose agents over governed context',
      available: AGENT_BUILDER_URL !== null,
    },
  ]

  return (
    <fieldset className="mt-7">
      <legend className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
        Open in
      </legend>
      <div className="mt-2.5 grid grid-cols-2 gap-2.5">
        {OPTIONS.map((o) => {
          const selected = value === o.key
          return (
            <label
              key={o.key}
              className={cx(
                'relative flex cursor-pointer flex-col border p-3 transition-all duration-200',
                !o.available && 'cursor-not-allowed opacity-55',
                selected
                  ? 'border-brand-500 bg-brand-50 shadow-[inset_0_0_0_1px_rgba(208,74,2,0.35)]'
                  : 'border-ink-900/12 bg-white hover:border-ink-900/25',
              )}
            >
              <input
                type="radio"
                name="product"
                value={o.key}
                checked={selected}
                disabled={!o.available}
                onChange={() => onChange(o.key)}
                className="sr-only"
              />
              <span className="flex items-center gap-1.5">
                <span className="text-[13px] font-semibold text-ink-900">{o.name}</span>
                {selected && <Check size={13} className="shrink-0 text-brand-600" />}
              </span>
              <span className="mt-1 text-[11px] leading-snug text-ink-500">{o.blurb}</span>
              {!o.available && (
                <span className="mt-1.5 text-[10.5px] font-medium leading-snug text-ink-400">
                  Not provisioned in this deployment
                </span>
              )}
            </label>
          )
        })}
      </div>
      <p className="mt-2 text-[11px] leading-relaxed text-ink-400">
        Your role binding is the same in both — this only decides where you land.
      </p>
    </fieldset>
  )
}

// ---------------------------------------------------------------------------
/**
 * The representation half — light, and PwC.
 *
 * This panel used to be near-black (`#0D0D0D`) with an inverted wordmark and a
 * photograph dropped to 22% behind a dot grid. It read as a generic developer
 * tool, and inverting the PwC mark to sit on black is the one thing the brand
 * asks you not to do with it.
 *
 * It is now peach with the helix form as an opaque backdrop, the mark rendered
 * as supplied, and the parallelogram carrying the accent. The only strong
 * colour is the brand's own geometry, which is where `#FF5100` is allowed to
 * live — as a large shape, never behind text.
 */
function BrandPanel() {
  return (
    <div className="relative hidden w-[46%] max-w-[620px] overflow-hidden bg-pwc-peach lg:block">
      {/* The helix, large and opaque, bled off the bottom-left corner. */}
      <img
        src={ASSETS.helixArt.src}
        alt=""
        aria-hidden
        className="pointer-events-none absolute -bottom-24 -left-24 w-[125%] max-w-none opacity-[0.16] mix-blend-multiply"
      />
      {/* One PwC photograph, feathered into the peach rather than laid over it,
          so the panel stays a surface and does not become a picture. */}
      <div className="pointer-events-none absolute inset-x-0 top-0 h-[42%]">
        <img src={ASSETS.banner2.src} alt="" aria-hidden className="h-full w-full object-cover" />
        <div className="absolute inset-0 bg-gradient-to-b from-pwc-peach/45 via-pwc-peach/85 to-pwc-peach" />
      </div>
      <div
        aria-hidden
        className="pointer-events-none absolute -right-16 top-[38%] h-28 w-[70%] bg-pwc-logo-bright/[0.13]"
        style={{ clipPath: 'polygon(20% 0%, 100% 0%, 80% 100%, 0% 100%)' }}
      />

      <div className="relative z-10 flex h-full flex-col justify-between p-12">
        <Link to="/" className="flex items-center gap-4">
          <img src={ASSETS.pwcWordmark.src} alt="PwC" className="h-8 w-auto" />
          <span className="flex flex-col border-l border-pwc-ink/20 pl-4 leading-none">
            <span className="font-serif text-[20px] font-bold text-pwc-ink">AgentHelix</span>
            <span className="mt-1 font-mono text-[9px] font-semibold uppercase tracking-[0.14em] text-brand-600">
              Context · Agents · Governance
            </span>
          </span>
        </Link>

        <div className="max-w-md space-y-5">
          <h2 className="font-serif text-[34px] leading-[1.12] text-pwc-ink">
            One platform.
            <br />
            <span className="italic text-brand-600">Two engines.</span>
          </h2>
          <p className="text-[14px] leading-relaxed text-ink-600">
            Context Helix compiles your systems of record into governed, cited meaning. Agent Builder
            composes agents that act on it. One identity, one role binding, one record of every
            action taken in either.
          </p>
        </div>

        <div className="grid grid-cols-2 gap-5 border-t border-pwc-ink/12 pt-6">
          <div>
            <span className="block text-[12.5px] font-bold text-pwc-ink">Read in place</span>
            <span className="text-[11.5px] text-ink-500">No rows copied out</span>
          </div>
          <div>
            <span className="block text-[12.5px] font-bold text-pwc-ink">Hash-chained</span>
            <span className="text-[11.5px] text-ink-500">Immutable decision ledger</span>
          </div>
        </div>
      </div>

      <div
        className="pointer-events-none absolute bottom-0 right-0 h-8 w-3/4 translate-x-12 translate-y-2 bg-pwc-logo-bright"
        style={{ clipPath: 'polygon(20% 0%, 100% 0%, 80% 100%, 0% 100%)' }}
      />
    </div>
  )
}
