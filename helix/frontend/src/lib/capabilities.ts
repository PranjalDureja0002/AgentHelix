/**
 * Capabilities — what may be done, and the machine-readable reason where it may not.
 *
 * **Every screen renders from this, never from a role string.** `if (role ===
 * 'admin')` encodes today's permission matrix into the bundle and is wrong the
 * moment a binding is time-boxed, delegated or revoked; asking the API keeps
 * the screen honest and keeps the deny reason attached to the control that is
 * disabled.
 *
 * The UI never enforces — it reflects. Every route re-checks server-side, which
 * is why a stale answer here is a cosmetic bug rather than a security one. It
 * is still worth not being stale: the cache is keyed on `cap_epoch`, and the
 * backend moves that epoch (stamped on every response as `X-Helix-Cap-Epoch`)
 * whenever a binding changes.
 */
import { useEffect, useMemo } from 'react'
import { create } from 'zustand'

import { HelixError, apiGet, onCapEpoch } from './http'
import { useSession } from './session'
import type { AreaAccess, AreaKey, CapabilityMatrix, CapabilityVerdict, Me } from './types'

export type { CapabilityMatrix, CapabilityVerdict } from './types'

// --------------------------------------------------------------------------
//  Deny reasons
// --------------------------------------------------------------------------

/**
 * Platform-level deny codes, rendered as sentences. These are properties of the
 * access model — never of a customer's domain — so this map stays correct for
 * every tenant. An unknown code renders as itself rather than as a guess.
 */
const DENY_SENTENCES: Record<string, string> = {
  CAPABILITY_NOT_HELD: 'Your binding does not include this capability.',
  SCOPE_NOT_HELD: 'You hold no binding at this scope.',
  BINDING_EXPIRED: 'Your binding for this scope has expired.',
  BINDING_PENDING: 'Your binding has been requested and is awaiting approval.',
  STEP_UP_REQUIRED: 'This action needs a step-up assertion before it can run.',
  MAKER_IS_CHECKER: 'You authored this change, so you cannot also approve it.',
  APPROVAL_REQUIRED: 'This action opens an approval rather than applying directly.',
  SELF_APPROVAL_REFUSED: 'A second reviewer must approve this.',
  READ_ONLY_MODE: 'The platform is in read-only mode.',
  REGULATED_MODE: 'Regulated mode withholds this action at this scope.',
  BREAK_GLASS_ACTIVE: 'Break-glass is active; ordinary writes are suspended.',
  RESOURCE_LOCKED: 'Another actor holds this object.',
  NOT_INTERACTIVE: 'Service accounts consume products; they do not act here.',
  CAPABILITY_UNKNOWN: 'The platform does not recognise this action.',
  CAPABILITIES_UNAVAILABLE: 'Permissions could not be read, so nothing is offered.',
}

/** A readable sentence for a deny code, or the code itself when it is not ours. */
export function describeDenyReason(code: string | null | undefined): string | null {
  if (!code) return null
  return DENY_SENTENCES[code] ?? code
}

// --------------------------------------------------------------------------
//  Matching
// --------------------------------------------------------------------------

/**
 * Does this matrix hold `action`?
 *
 * `*` is the super-admin wildcard and `lake.*` is a prefix wildcard, matching
 * what the backend's permission matrix expresses. Nothing else is inferred: an
 * action absent from the list is denied, which is the safe direction to be
 * wrong in.
 */
export function can(matrix: CapabilityMatrix | null, action: string | null | undefined): boolean {
  if (!action) return true
  if (!matrix) return false
  const actions = matrix.actions ?? []
  if (actions.includes('*')) return true
  if (actions.includes(action)) return true
  return actions.some((held) => held.endsWith('.*') && action.startsWith(held.slice(0, -1)))
}

export function denyReasonFor(
  matrix: CapabilityMatrix | null,
  action: string | null | undefined,
): string | null {
  if (!action || can(matrix, action)) return null
  if (!matrix) return 'CAPABILITIES_UNAVAILABLE'
  return matrix.deny_reasons?.[action] ?? 'CAPABILITY_NOT_HELD'
}

function verdictFrom(
  matrix: CapabilityMatrix | null,
  action: string | null | undefined,
  loading: boolean,
): CapabilityVerdict {
  const allowed = can(matrix, action)
  const reason = denyReasonFor(matrix, action)
  return {
    action: action ?? '',
    allowed,
    reason,
    explanation: describeDenyReason(reason),
    requiredBinding: action ? (matrix?.required_bindings?.[action] ?? null) : null,
    requestAccessRoute: matrix?.request_access_route ?? '#/work/access',
    loading,
  }
}

// --------------------------------------------------------------------------
//  Store
// --------------------------------------------------------------------------

interface CapabilityState {
  matrix: CapabilityMatrix | null
  loading: boolean
  error: HelixError | null
  /** The `cap_epoch` the cached matrix was fetched at. */
  epoch: string | null
  /** `org:user` the cached matrix belongs to — a switch must not reuse it. */
  identityKey: string | null
  load: (options?: { force?: boolean; identityKey?: string | null }) => Promise<CapabilityMatrix | null>
  invalidate: () => void
  reset: () => void
}

function identityKeyOf(me: Me | null): string | null {
  if (!me) return null
  return `${me.org_id}:${me.user_id ?? 'anonymous'}`
}

/**
 * `/me` already carries `actions` and `areas`. Until BE-15 ships
 * `/me/capabilities`, that is a real, backend-sourced answer — just without the
 * per-action deny reasons, which then default to the one true statement we can
 * make: the capability is not held.
 */
function matrixFromMe(me: Me): CapabilityMatrix {
  return {
    role: me.role,
    actions: me.actions ?? [],
    deny_reasons: {},
    cap_epoch: me.cap_epoch ?? 'me',
    bindings: me.bindings ?? [],
    areas: me.areas,
  }
}

let inflight: Promise<CapabilityMatrix | null> | null = null

export const useCapabilityStore = create<CapabilityState>((set, get) => ({
  matrix: null,
  loading: false,
  error: null,
  epoch: null,
  identityKey: null,

  load: async (options = {}) => {
    const { force = false } = options
    const state = useSession.getState()
    const key = options.identityKey ?? identityKeyOf(state.me)

    if (!key) {
      set({ matrix: null, loading: false, epoch: null, identityKey: null })
      return null
    }
    if (!force && get().matrix && get().identityKey === key) return get().matrix
    if (inflight) return await inflight

    set({ loading: true, error: null })
    inflight = (async () => {
      try {
        const matrix = await apiGet<CapabilityMatrix>('/me/capabilities')
        const resolved: CapabilityMatrix = {
          ...matrix,
          actions: matrix.actions ?? [],
          deny_reasons: matrix.deny_reasons ?? {},
          bindings: matrix.bindings ?? [],
        }
        set({
          matrix: resolved,
          epoch: resolved.cap_epoch ?? null,
          identityKey: key,
          loading: false,
          error: null,
        })
        return resolved
      } catch (cause) {
        const error = HelixError.from(cause)
        const me = useSession.getState().me
        if (error.isNotFound && me) {
          const fallback = matrixFromMe(me)
          set({
            matrix: fallback,
            epoch: fallback.cap_epoch,
            identityKey: key,
            loading: false,
            error: null,
          })
          return fallback
        }
        // Nothing is offered when permissions cannot be read. Failing open here
        // would render controls that the API will refuse — teaching the user a
        // rule that does not exist.
        set({ matrix: null, epoch: null, identityKey: key, loading: false, error })
        return null
      } finally {
        inflight = null
      }
    })()

    return await inflight
  },

  invalidate: () => {
    set({ epoch: null })
    void get().load({ force: true })
  },

  reset: () => {
    set({ matrix: null, loading: false, error: null, epoch: null, identityKey: null })
  },
}))

// --------------------------------------------------------------------------
//  Invalidation — identity changes, and the server's own epoch
// --------------------------------------------------------------------------

let lastIdentityKey: string | null = null

useSession.subscribe((state) => {
  const key = identityKeyOf(state.me)
  if (key === lastIdentityKey) return
  lastIdentityKey = key
  const store = useCapabilityStore.getState()
  store.reset()
  if (key) void store.load({ identityKey: key })
})

onCapEpoch((epoch) => {
  const store = useCapabilityStore.getState()
  if (!store.matrix) return
  if (store.epoch && store.epoch === epoch) return
  void store.load({ force: true })
})

// --------------------------------------------------------------------------
//  Hooks
// --------------------------------------------------------------------------

export interface CapabilitiesHandle {
  matrix: CapabilityMatrix | null
  role: string | null
  actions: string[]
  loading: boolean
  error: HelixError | null
  reload: () => void
}

/** The whole matrix, fetched once per identity and shared by every consumer. */
export function useCapabilities(): CapabilitiesHandle {
  const matrix = useCapabilityStore((s) => s.matrix)
  const loading = useCapabilityStore((s) => s.loading)
  const error = useCapabilityStore((s) => s.error)
  const authenticated = useSession((s) => s.status === 'authenticated')

  useEffect(() => {
    if (authenticated) void useCapabilityStore.getState().load()
  }, [authenticated])

  return {
    matrix,
    role: matrix?.role ?? null,
    actions: matrix?.actions ?? [],
    loading,
    error,
    reload: () => {
      void useCapabilityStore.getState().load({ force: true })
    },
  }
}

/**
 * The one hook `<Gate>`, the rail and every route guard consume.
 *
 * Passing `null` or `undefined` returns an allowed verdict, so a control with
 * no required action is not accidentally gated.
 */
export function useCapability(action: string | null | undefined): CapabilityVerdict {
  const { matrix, loading } = useCapabilities()
  return useMemo(() => verdictFrom(matrix, action, loading), [matrix, action, loading])
}

/** Several actions at once, without a hook per control. */
export function useCapabilityMap(actions: string[]): Record<string, CapabilityVerdict> {
  const { matrix, loading } = useCapabilities()
  const key = actions.join('|')
  return useMemo(() => {
    const out: Record<string, CapabilityVerdict> = {}
    for (const action of key ? key.split('|') : []) {
      out[action] = verdictFrom(matrix, action, loading)
    }
    return out
  }, [matrix, key, loading])
}

/**
 * How much of a navigation area this binding reaches.
 *
 * A `none` area is genuinely **absent** from the rail rather than greyed,
 * because existence does not leak — that is the one place the product hides
 * rather than disables, and it is deliberate.
 */
export function useAreaAccess(area: AreaKey): AreaAccess {
  const { matrix } = useCapabilities()
  const me = useSession((s) => s.me)
  return matrix?.areas?.[area] ?? me?.areas?.[area] ?? 'none'
}

/** Every area the acting binding reaches, for the rail to render from. */
export function useAreas(): Partial<Record<AreaKey, AreaAccess>> {
  const { matrix } = useCapabilities()
  const me = useSession((s) => s.me)
  return matrix?.areas ?? me?.areas ?? {}
}

/** Imperative check, for route guards resolved outside render. */
export function checkCapability(action: string | null | undefined): CapabilityVerdict {
  const state = useCapabilityStore.getState()
  return verdictFrom(state.matrix, action, state.loading)
}

/** Force a refetch — after accepting a delegation, or ending break-glass. */
export function refreshCapabilities(): Promise<CapabilityMatrix | null> {
  return useCapabilityStore.getState().load({ force: true })
}
