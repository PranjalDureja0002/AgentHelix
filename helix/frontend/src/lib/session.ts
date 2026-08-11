/**
 * The session — who is acting, proved to the backend.
 *
 * **Identity is not a frontend constant.** The map of seeded people that used
 * to live in `api.ts` is gone: a bundle that knows a user's id and role can be
 * edited by anyone holding the devtools, so it was never a session — it was a
 * suggestion. What replaces it:
 *
 * * `POST /auth/signin` mints a real bearer token, refreshed before it expires
 *   and cleared on a 401.
 * * `GET /me` is the only source of the acting binding: user, org, role,
 *   scopes and areas all come back from the API.
 * * `GET /auth/config` says which sign-in methods this deployment offers, and
 *   supplies the dev identity chooser's list. The chooser exists only because
 *   the *backend* said `mode: 'dev'`.
 *
 * While BE-15 is in flight the `X-Helix-*` development headers still work, but
 * the values come from build-time configuration (`VITE_HELIX_DEV_*`) and the
 * acting identity is still read from `GET /me`. Nothing about who you are is
 * decided in this file.
 */
import { create } from 'zustand'

import {
  HelixError,
  apiGet,
  apiPost,
  setIdentityProvider,
  setUnauthorizedHandler,
  type HeaderMap,
} from './http'
import type { AuthConfig, DevIdentity, Me, ScopePath, SessionToken, UserSummary } from './types'

export type { AuthConfig, DevIdentity, Me } from './types'

/** The six closed personas. Kept for source compatibility; capabilities decide, not this. */
export type Role =
  | 'super_admin'
  | 'domain_admin'
  | 'workspace_admin'
  | 'creator'
  | 'reviewer'
  | 'consumer'

// --------------------------------------------------------------------------
//  Build-time configuration (never identity, only *which* dev principal)
// --------------------------------------------------------------------------

function readEnv(key: string): string | undefined {
  const env = import.meta.env as unknown as Record<string, string | undefined>
  const value = env?.[key]
  return typeof value === 'string' && value.length > 0 ? value : undefined
}

function normaliseIdentity(raw: unknown, index: number): DevIdentity | null {
  if (!raw || typeof raw !== 'object') return null
  const record = raw as Record<string, unknown>
  const id = typeof record.id === 'string' ? record.id : `identity-${index}`
  const scopes = record.scope_paths
  return {
    id,
    label: typeof record.label === 'string' ? record.label : null,
    email: typeof record.email === 'string' ? record.email : null,
    user_id: typeof record.user_id === 'string' ? record.user_id : null,
    org_id: typeof record.org_id === 'string' ? record.org_id : null,
    role: typeof record.role === 'string' ? record.role : null,
    title: typeof record.title === 'string' ? record.title : null,
    scope_paths: Array.isArray(scopes) ? scopes.filter((s): s is string => typeof s === 'string') : [],
  }
}

/**
 * Development identities from configuration, used only until `/auth/config`
 * answers. `VITE_HELIX_DEV_IDENTITIES` is a JSON array; the single-principal
 * form is the `VITE_HELIX_DEV_ORG`/`_USER`/`_ROLE`/`_SCOPES` quartet. With
 * neither set there is no dev identity and the app is signed out — which is the
 * correct behaviour, not a bug.
 */
function configuredIdentities(): DevIdentity[] {
  const raw = readEnv('VITE_HELIX_DEV_IDENTITIES')
  if (raw) {
    try {
      const parsed: unknown = JSON.parse(raw)
      if (Array.isArray(parsed)) {
        const list = parsed
          .map((item, i) => normaliseIdentity(item, i))
          .filter((item): item is DevIdentity => item !== null)
        if (list.length) return list
      }
    } catch {
      /* malformed configuration is not an identity */
    }
  }

  const org = readEnv('VITE_HELIX_DEV_ORG')
  if (!org) return []
  return [
    {
      id: 'configured',
      label: readEnv('VITE_HELIX_DEV_LABEL') ?? 'Configured development identity',
      org_id: org,
      user_id: readEnv('VITE_HELIX_DEV_USER') ?? null,
      role: readEnv('VITE_HELIX_DEV_ROLE') ?? null,
      scope_paths: (readEnv('VITE_HELIX_DEV_SCOPES') ?? '')
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean),
    },
  ]
}

// --------------------------------------------------------------------------
//  Persistence
// --------------------------------------------------------------------------

const STORAGE_KEY = 'helix.session.v2'
/** The key the removed persona switcher used. Cleared on boot so it cannot resurrect. */
const LEGACY_STORAGE_KEY = 'helix.session'

interface PersistedSession {
  token: string | null
  refreshToken: string | null
  expiresAt: number | null
  devIdentity: DevIdentity | null
  activeScope: ScopePath | null
}

function storage(): Storage | null {
  try {
    return typeof localStorage !== 'undefined' ? localStorage : null
  } catch {
    return null
  }
}

function loadPersisted(): PersistedSession {
  const empty: PersistedSession = {
    token: null,
    refreshToken: null,
    expiresAt: null,
    devIdentity: null,
    activeScope: null,
  }
  const store = storage()
  if (!store) return empty
  try {
    store.removeItem(LEGACY_STORAGE_KEY)
    const raw = store.getItem(STORAGE_KEY)
    if (!raw) return empty
    const parsed = JSON.parse(raw) as Partial<PersistedSession>
    return {
      token: typeof parsed.token === 'string' ? parsed.token : null,
      refreshToken: typeof parsed.refreshToken === 'string' ? parsed.refreshToken : null,
      expiresAt: typeof parsed.expiresAt === 'number' ? parsed.expiresAt : null,
      devIdentity: parsed.devIdentity ? normaliseIdentity(parsed.devIdentity, 0) : null,
      activeScope: typeof parsed.activeScope === 'string' ? parsed.activeScope : null,
    }
  } catch {
    // A corrupt session is not worth failing boot over; it is worth discarding.
    return empty
  }
}

function persist(state: PersistedSession): void {
  const store = storage()
  if (!store) return
  try {
    store.setItem(STORAGE_KEY, JSON.stringify(state))
  } catch {
    /* a full or blocked quota must not break the app */
  }
}

function clearPersisted(): void {
  const store = storage()
  if (!store) return
  try {
    store.removeItem(STORAGE_KEY)
  } catch {
    /* ignore */
  }
}

// --------------------------------------------------------------------------
//  Store
// --------------------------------------------------------------------------

export type SessionStatus = 'booting' | 'anonymous' | 'authenticating' | 'authenticated' | 'expired'

export interface SignInInput {
  method?: 'sso' | 'password' | 'dev_identity'
  email?: string
  password?: string
  idp_assertion?: string
  dev_identity_id?: string
}

export interface SessionState {
  status: SessionStatus
  token: string | null
  refreshToken: string | null
  /** Epoch milliseconds. Null when the backend did not say. */
  expiresAt: number | null
  me: Me | null
  authConfig: AuthConfig | null
  /** Set only in header-identity mode, and only from configuration or `/auth/config`. */
  devIdentity: DevIdentity | null
  activeScope: ScopePath | null
  error: HelixError | null
  /** True when a step-up assertion is required before the session is usable. */
  stepUpRequired: boolean

  bootstrap: () => Promise<void>
  loadAuthConfig: (force?: boolean) => Promise<AuthConfig>
  signIn: (input: SignInInput) => Promise<Me | null>
  signInAs: (identity: DevIdentity | string) => Promise<Me | null>
  refresh: () => Promise<boolean>
  reloadMe: () => Promise<Me | null>
  signOut: () => Promise<void>
  setActiveScope: (scope: ScopePath | null) => void
  clear: (status?: SessionStatus) => void
}

const persisted = loadPersisted()

function expiryFrom(token: SessionToken): number | null {
  if (typeof token.expires_in === 'number') return Date.now() + token.expires_in * 1000
  if (token.expires_at) {
    const parsed = Date.parse(token.expires_at)
    return Number.isNaN(parsed) ? null : parsed
  }
  return null
}

let refreshTimer: ReturnType<typeof setTimeout> | null = null
let inflightRefresh: Promise<boolean> | null = null

function cancelRefreshTimer(): void {
  if (refreshTimer !== null) {
    clearTimeout(refreshTimer)
    refreshTimer = null
  }
}

export const useSession = create<SessionState>((set, get) => ({
  status: 'booting',
  token: persisted.token,
  refreshToken: persisted.refreshToken,
  expiresAt: persisted.expiresAt,
  me: null,
  authConfig: null,
  devIdentity: persisted.devIdentity,
  activeScope: persisted.activeScope,
  error: null,
  stepUpRequired: false,

  // -- configuration -----------------------------------------------------
  loadAuthConfig: async (force = false) => {
    const existing = get().authConfig
    if (existing && !force) return existing

    try {
      const config = await apiGet<AuthConfig>('/auth/config', undefined, {
        anonymous: true,
        skipAuthRefresh: true,
      })
      const resolved: AuthConfig = {
        ...config,
        identities: config.identities?.length ? config.identities : configuredIdentities(),
      }
      set({ authConfig: resolved })
      return resolved
    } catch (cause) {
      // BE-15 has not landed (404), or the core is down. Fall back to what the
      // build was configured with, and SAY it is degraded — a sign-in screen
      // that silently invents its own options is worse than one that admits it
      // could not ask.
      const identities = configuredIdentities()
      const fallback: AuthConfig = {
        mode: identities.length ? 'dev' : 'prod',
        methods: identities.length ? ['dev_identity', 'dev_headers'] : ['sso'],
        identities,
        header_identity: identities.length > 0,
        step_up_supported: false,
        degraded: true,
      }
      set({ authConfig: fallback, error: HelixError.from(cause) })
      return fallback
    }
  },

  // -- boot --------------------------------------------------------------
  bootstrap: async () => {
    set({ status: 'booting', error: null })
    const config = await get().loadAuthConfig()

    if (get().token) {
      const me = await get().reloadMe()
      if (me) return
      const renewed = await get().refresh()
      if (renewed && (await get().reloadMe())) return
      get().clear('anonymous')
    }

    // Header-identity mode: a configured principal presents `X-Helix-*` and the
    // acting binding still comes back from `GET /me`.
    const identity =
      get().devIdentity ??
      (config.header_identity !== false && config.mode === 'dev'
        ? (config.identities?.[0] ?? null)
        : null)

    if (identity) {
      set({ devIdentity: identity })
      const me = await get().reloadMe()
      if (me) return
    }

    set({ status: 'anonymous', me: null })
  },

  // -- sign in -----------------------------------------------------------
  signIn: async (input) => {
    set({ status: 'authenticating', error: null, stepUpRequired: false })
    try {
      const token = await apiPost<SessionToken>('/auth/signin', input, {
        anonymous: true,
        skipAuthRefresh: true,
      })
      applyToken(set, get, token)
      if (token.step_up_required) {
        set({ status: 'anonymous', stepUpRequired: true })
        return null
      }
      return await get().reloadMe()
    } catch (cause) {
      const error = HelixError.from(cause)
      // The endpoint does not exist yet: a named dev identity can still act
      // through the development headers until BE-15 lands.
      if (error.isNotFound && input.dev_identity_id) {
        const config = await get().loadAuthConfig()
        const identity = (config.identities ?? []).find((i) => i.id === input.dev_identity_id)
        if (identity) return await get().signInAs(identity)
      }
      set({ status: get().token ? 'authenticated' : 'anonymous', error })
      throw error
    }
  },

  /**
   * Act as a listed development identity.
   *
   * This re-issues a **real session token** where the backend offers one. It
   * falls back to header identity only while `/auth/signin` is absent, and the
   * resulting identity is still read from `GET /me` — never assumed from the
   * chooser entry.
   */
  signInAs: async (identity) => {
    const config = await get().loadAuthConfig()
    const resolved =
      typeof identity === 'string'
        ? (config.identities ?? []).find((i) => i.id === identity || i.role === identity)
        : identity

    if (!resolved) {
      throw new HelixError(0, {
        error: {
          code: 'auth.identity_unknown',
          message: 'That identity is not offered by this deployment.',
          reason_code: 'IDENTITY_NOT_OFFERED',
          remediation: 'Sign in through the configured identity provider.',
        },
      })
    }

    set({ status: 'authenticating', error: null })
    try {
      const token = await apiPost<SessionToken>(
        '/auth/signin',
        { method: 'dev_identity', dev_identity_id: resolved.id },
        { anonymous: true, skipAuthRefresh: true },
      )
      applyToken(set, get, token)
      set({ devIdentity: resolved })
    } catch (cause) {
      const error = HelixError.from(cause)
      if (!error.isNotFound && error.status !== 501) {
        set({ status: get().token ? 'authenticated' : 'anonymous', error })
        throw error
      }
      cancelRefreshTimer()
      set({ token: null, refreshToken: null, expiresAt: null, devIdentity: resolved })
      persist({
        token: null,
        refreshToken: null,
        expiresAt: null,
        devIdentity: resolved,
        activeScope: get().activeScope,
      })
    }

    const me = await get().reloadMe()
    if (!me) set({ status: 'anonymous' })
    return me
  },

  // -- refresh -----------------------------------------------------------
  refresh: async () => {
    const { refreshToken } = get()
    if (!refreshToken) return false
    if (inflightRefresh) return await inflightRefresh

    inflightRefresh = (async () => {
      try {
        const token = await apiPost<SessionToken>(
          '/auth/refresh',
          { refresh_token: refreshToken },
          { anonymous: true, skipAuthRefresh: true },
        )
        applyToken(set, get, token)
        return true
      } catch {
        get().clear('expired')
        return false
      } finally {
        inflightRefresh = null
      }
    })()

    return await inflightRefresh
  },

  // -- identity ----------------------------------------------------------
  reloadMe: async () => {
    try {
      const me = await apiGet<Me>('/me', undefined, { skipAuthRefresh: true })
      const scope = get().activeScope ?? me.scope_paths?.[0] ?? null
      set({ me, status: 'authenticated', error: null, activeScope: scope })
      persist({
        token: get().token,
        refreshToken: get().refreshToken,
        expiresAt: get().expiresAt,
        devIdentity: get().devIdentity,
        activeScope: scope,
      })
      return me
    } catch (cause) {
      const error = HelixError.from(cause)
      if (error.isUnauthenticated) {
        get().clear('expired')
        return null
      }
      // A reachable API that refuses `/me` for any other reason leaves the
      // session unauthenticated rather than half-signed-in.
      set({ me: null, status: 'anonymous', error })
      return null
    }
  },

  signOut: async () => {
    const hadToken = Boolean(get().token)
    if (hadToken) {
      try {
        await apiPost('/auth/signout', undefined, { skipAuthRefresh: true, as: 'none' })
      } catch {
        /* the local session goes regardless of what the server says */
      }
    }
    get().clear('anonymous')
  },

  setActiveScope: (scope) => {
    set({ activeScope: scope })
    persist({
      token: get().token,
      refreshToken: get().refreshToken,
      expiresAt: get().expiresAt,
      devIdentity: get().devIdentity,
      activeScope: scope,
    })
  },

  clear: (status = 'anonymous') => {
    cancelRefreshTimer()
    clearPersisted()
    set({
      status,
      token: null,
      refreshToken: null,
      expiresAt: null,
      me: null,
      devIdentity: null,
      stepUpRequired: false,
    })
  },
}))

// --------------------------------------------------------------------------
//  Token plumbing
// --------------------------------------------------------------------------

type SetState = (partial: Partial<SessionState>) => void
type GetState = () => SessionState

function applyToken(set: SetState, get: GetState, token: SessionToken): void {
  const expiresAt = expiryFrom(token)
  set({
    token: token.session_token,
    refreshToken: token.refresh_token ?? get().refreshToken ?? null,
    expiresAt,
    status: 'authenticated',
    error: null,
  })
  persist({
    token: token.session_token,
    refreshToken: token.refresh_token ?? get().refreshToken ?? null,
    expiresAt,
    devIdentity: get().devIdentity,
    activeScope: get().activeScope,
  })
  scheduleRefresh(get, expiresAt)
}

/**
 * Renew a minute before expiry. A token that expires mid-compile would drop the
 * narration stream, and reconnecting is not the same as resuming.
 */
function scheduleRefresh(get: GetState, expiresAt: number | null): void {
  cancelRefreshTimer()
  if (!expiresAt) return
  const lead = 60_000
  const delay = Math.max(5_000, expiresAt - Date.now() - lead)
  refreshTimer = setTimeout(() => {
    void get().refresh()
  }, delay)
}

// --------------------------------------------------------------------------
//  Wiring the transport seams — done at module load, one direction only
// --------------------------------------------------------------------------

setIdentityProvider((): HeaderMap => {
  const state = useSession.getState()
  if (state.token) return { Authorization: `Bearer ${state.token}` }

  const identity = state.devIdentity
  if (!identity) return {}
  const headers: HeaderMap = {}
  if (identity.org_id) headers['X-Helix-Org'] = identity.org_id
  if (identity.user_id) headers['X-Helix-User'] = identity.user_id
  if (identity.role) headers['X-Helix-Role'] = identity.role
  if (identity.scope_paths?.length) headers['X-Helix-Scopes'] = identity.scope_paths.join(',')
  return headers
})

setUnauthorizedHandler(async () => {
  const state = useSession.getState()
  // Header-identity mode has nothing to refresh: a 401 means the request
  // carried no usable identity, which the sign-in screen must handle.
  if (!state.token) {
    state.clear('expired')
    return false
  }
  if (!state.refreshToken) {
    state.clear('expired')
    return false
  }
  return await state.refresh()
})

if (persisted.expiresAt) scheduleRefresh(useSession.getState, persisted.expiresAt)

// --------------------------------------------------------------------------
//  Reading the session outside React
// --------------------------------------------------------------------------

/** The acting binding, flattened. Every value comes from `GET /me`. */
export interface SessionSnapshot {
  orgId: string
  userId: string
  role: string
  scopes: string
  scopePaths: string[]
  displayName: string | null
  authenticated: boolean
}

export function getSession(): SessionSnapshot {
  const { me, status } = useSession.getState()
  return {
    orgId: me?.org_id ?? '',
    userId: me?.user_id ?? '',
    role: me?.role ?? '',
    scopes: (me?.scope_paths ?? []).join(','),
    scopePaths: me?.scope_paths ?? [],
    displayName: me?.display_name ?? me?.user?.display_name ?? null,
    authenticated: status === 'authenticated',
  }
}

/** Subscribe to session changes. Returns the unsubscribe. */
export function onSession(fn: (snapshot: SessionSnapshot) => void): () => void {
  return useSession.subscribe(() => fn(getSession()))
}

/**
 * Switch the acting development identity by role.
 *
 * The persona switcher is not a debug affordance — it is the access model made
 * visible. It survives only where `/auth/config` reports a dev deployment, and
 * it re-issues a real session rather than editing local state.
 */
export function setRole(role: Role | string): void {
  void useSession
    .getState()
    .signInAs(role)
    .catch(() => {
      /* the caller renders the store's error; a rejected switch must not crash the shell */
    })
}

/** The acting user, as the backend reports them. Null until `/me` answers. */
export function actingUser(): UserSummary | null {
  const me = useSession.getState().me
  if (!me) return null
  if (me.user) return me.user
  if (!me.user_id) return null
  return { id: me.user_id, display_name: me.display_name ?? null, email: me.email ?? null }
}

// --------------------------------------------------------------------------
//  Hooks
// --------------------------------------------------------------------------

export function useMe(): Me | null {
  return useSession((s) => s.me)
}

export function useAuthConfig(): AuthConfig | null {
  return useSession((s) => s.authConfig)
}

export function useSessionStatus(): SessionStatus {
  return useSession((s) => s.status)
}

export function useIsAuthenticated(): boolean {
  return useSession((s) => s.status === 'authenticated')
}

/** The scope the chrome is showing. A user with one binding renders a string, not a picker. */
export function useActiveScope(): ScopePath | null {
  return useSession((s) => s.activeScope)
}
