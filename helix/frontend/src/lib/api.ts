/**
 * The Helix API client.
 *
 * Everything goes through here rather than bare `fetch`, for the same reason
 * the backend routes everything through the Graph API: one place to change when
 * identity moves from dev headers to real tokens, and one place where the typed
 * error envelope is unwrapped into something a component can render.
 *
 * What used to live in this file and no longer does:
 *
 * * **`PEOPLE`** — a map of seeded user ids and roles compiled into the bundle.
 *   Identity now comes from `POST /auth/signin` and `GET /me` (see `session.ts`).
 * * **`FIXTURE`** — a hardcoded lake and workspace id. Every screen resolves its
 *   own object from the API or from the route; a demo id in the data layer is a
 *   demo that only works on one database.
 *
 * The transport, session, capability, streaming, upload and formatting concerns
 * live in their own modules; this file is the endpoint map plus the two data
 * hooks, and it re-exports the pieces a screen usually wants together.
 */
import { useCallback, useEffect, useRef, useState } from 'react'

import {
  API_BASE,
  HelixError,
  apiDelete,
  apiGet,
  apiPatch,
  apiPost,
  apiPut,
  apiText,
  buildUrl,
  request,
  type QueryParams,
  type RequestOptions,
} from './http'
import {
  actingUser,
  getSession,
  onSession,
  setRole,
  useSession,
  type SessionSnapshot,
} from './session'
import type {
  AnswerResult,
  CapabilityMatrix,
  ClassificationRule,
  CompileRunHandle,
  Connection,
  ConnectionHealth,
  ConnectionTestResult,
  Connector,
  ConsumptionGrant,
  DevPack,
  DiscoveredObject,
  Job,
  JobEvent,
  Lake,
  LedgerVerification,
  MediationAction,
  MediationCheckpoint,
  Me,
  ObjectStoreRef,
  OnboardingChecklist,
  Plan,
  PlanDiff,
  PlanItem,
  Product,
  ProductVersion,
  ReadinessReport,
  ReconcileProposal,
  SchemaDriftEvent,
  SearchResults,
  SelectorPreview,
  Thread,
} from './types'

// --------------------------------------------------------------------------
//  Re-exports — one import for the common case
// --------------------------------------------------------------------------

export {
  API_BASE,
  HelixError,
  apiDelete,
  apiGet,
  apiPatch,
  apiPost,
  apiPut,
  apiText,
  buildUrl,
  request,
}
export type { QueryParams, RequestOptions }

export { actingUser, getSession, onSession, setRole, useSession }
export type { SessionSnapshot }
export {
  useAuthConfig,
  useIsAuthenticated,
  useMe,
  useActiveScope,
  useSessionStatus,
  type Role,
} from './session'

export {
  can,
  checkCapability,
  describeDenyReason,
  refreshCapabilities,
  useAreaAccess,
  useAreas,
  useCapabilities,
  useCapability,
  useCapabilityMap,
} from './capabilities'

export {
  clearResume,
  openStream,
  streamSSE,
  useJobStream,
  useSSE,
  useThreadStream,
  type SseFrame,
  type StreamState,
} from './sse'

export { apiUpload, screenFiles, uploadEach, uploadFiles, type UploadProgress } from './upload'

export type * from './types'

/** The acting binding, flattened. Kept for source compatibility with the old shape. */
export type Session = SessionSnapshot

// --------------------------------------------------------------------------
//  Endpoints
// --------------------------------------------------------------------------

/**
 * Every route the flow touches, in the order the flow walks them.
 *
 * Endpoints whose screens are being rewritten under FE-06…FE-15 still answer as
 * `any` so the pages that consume them today keep compiling; the response
 * shapes they will be narrowed to are already in `types.ts`, so a screen can
 * annotate its own call: `useApi<LakeOverview>(() => api.lakeOverview(id), [id])`.
 * Everything new below is typed at the call site.
 */
/**
 * How long a bulk write may take before the client gives up.
 *
 * Deliberately generous. These operations write tens of rows across a remote
 * database; the cost is round trips, not computation, and a client that gives
 * up mid-write leaves the caller unable to tell a slow success from a failure.
 */
export const BULK_WRITE_TIMEOUT_MS = 180_000

export const api = {
  // -- platform ----------------------------------------------------------
  /** Public. The landing page renders reachability from this and nothing else. */
  health: () => apiGet('/health', undefined, { anonymous: true, skipAuthRefresh: true }),

  me: () => apiGet<Me>('/me'),
  capabilities: () => apiGet<CapabilityMatrix>('/me/capabilities'),
  onboarding: () => apiGet<OnboardingChecklist>('/onboarding/checklist'),
  dashboard: () => apiGet('/dashboard'),
  search: (q: string, p: { kinds?: string[]; limit?: number } = {}) =>
    apiGet<SearchResults>('/search', { q, ...p }),

  // -- catalogue: connectors and connections -----------------------------
  connectors: () => apiGet<{ connectors: Connector[] }>('/connectors'),
  connector: (kind: string) => apiGet<Connector>(`/connectors/${kind}`),

  connections: (p: { status?: string; connector_kind?: string; lake_id?: string } = {}) =>
    apiGet<{ connections: Connection[] }>('/connections', p),
  connection: (id: string) => apiGet<Connection>(`/connections/${id}`),
  createConnection: (body: Partial<Connection> & { config?: Record<string, unknown> }) =>
    apiPost<Connection>('/connections', body),
  updateConnection: (id: string, body: Partial<Connection>) =>
    apiPatch<Connection>(`/connections/${id}`, body),
  /**
   * Remove a source, its discovery history and its stored key.
   *
   * Refused with `400` once a compile has read it — the refusal names the
   * namespaces that would be left grounded in a source that no longer exists.
   * `force` is the deliberate override.
   */
  deleteConnection: (id: string, force = false) =>
    apiDelete(`/connections/${id}${force ? '?force=true' : ''}`),

  /**
   * Delete a lake and everything inside it, products included. Refused while
   * anything hangs off it; the refusal names the consequences, and `force`
   * is the deliberate override.
   */
  deleteLake: (id: string, force = false) =>
    apiDelete(`/lakes/${id}${force ? '?force=true' : ''}`),

  // ---- compilation methods: which representation meaning lives in --------
  /** Every registered method with its availability. Unavailable ones are
   *  listed with a reason rather than omitted. */
  compilationMethods: () => apiGet<any>('/compile/methods'),

  /** Identity and compilation method. Changing the method does NOT recompile. */
  updateProductMethod: (
    productId: string,
    body: { compilation_method?: string; name?: string; description?: string },
  ) => apiPatch<any>(`/products/${productId}`, body),

  evaluationQuestions: (productId: string) =>
    apiGet<any>(`/products/${productId}/evaluation/questions`),
  addEvaluationQuestion: (
    productId: string,
    body: { question: string; expected: string[]; note?: string },
  ) => apiPost<any>(`/products/${productId}/evaluation/questions`, body),
  /** Runs every AVAILABLE method over the question set. A bulk operation. */
  runEvaluation: (productId: string) =>
    apiPost<any>(`/products/${productId}/evaluation:run`, undefined, {
      timeoutMs: BULK_WRITE_TIMEOUT_MS,
    }),
  evaluationHistory: (productId: string) => apiGet<any>(`/products/${productId}/evaluation`),

  /** Delete a product. Its own meaning layer goes; the lake's shared layer stays. */
  deleteProduct: (id: string, force = false) =>
    apiDelete(`/products/${id}${force ? '?force=true' : ''}`),

  /** The wizard's blocking gate: `ok` **and** `read_only_verified`, or no Next. */
  testConnection: (id: string) => apiPost<ConnectionTestResult>(`/connections/${id}:test`),
  connectionTest: (id: string, testId: string) =>
    apiGet<ConnectionTestResult>(`/connections/${id}/tests/${testId}`),
  discoverConnection: (id: string) =>
    apiPost<{ objects: DiscoveredObject[]; count: number }>(`/connections/${id}:discover`),
  connectionObjects: (id: string, p: { cursor?: string; limit?: number; q?: string } = {}) =>
    apiGet<{ objects: DiscoveredObject[]; next_cursor?: string | null }>(
      `/connections/${id}/objects`,
      p,
    ),
  connectionDrift: (id: string) =>
    apiGet<{ events: SchemaDriftEvent[] }>(`/connections/${id}/drift`),
  connectionHealth: (id: string) => apiGet<ConnectionHealth>(`/connections/${id}/health`),
  activateConnection: (id: string) => apiPost<Connection>(`/connections/${id}:activate`),
  pauseConnection: (id: string, reason?: string) =>
    apiPost<Connection>(`/connections/${id}:pause`, reason ? { reason } : undefined),

  /** Structured upload lives in `upload.ts`; this is the read side of what landed. */
  uploads: (p: { purpose?: string } = {}) => apiGet<{ objects: ObjectStoreRef[] }>('/uploads', p),

  catalogue: () => apiGet('/catalogue'),

  // -- lakes -------------------------------------------------------------
  lakes: () => apiGet('/lakes'),
  createLake: (body: {
    key: string
    name: string
    description?: string
    scope_path: string
    workspace_id: string
    sensitivity_label?: string
  }) => apiPost<Lake>('/lakes', body),
  lakeOverview: (id: string) => apiGet(`/lakes/${id}/overview`),

  // -- Ontology Hub ------------------------------------------------------
  // Four calls, and only the last one writes. The split is the feature: a pack
  // in the catalogue is a definition nobody has adopted, and the interesting
  // question -- what does this collide with? -- has no answer until a lake is
  // named.
  ontologyPacks: () => apiGet('/ontology/packs'),
  ontologyPack: (key: string) => apiGet(`/ontology/packs/${key}`),
  ontologyPreview: (lakeId: string, key: string, productId?: string) =>
    apiGet(
      `/lakes/${lakeId}/ontology/packs/${key}/preview`,
      productId ? { product_id: productId } : undefined,
    ),
  ontologyImports: (lakeId: string) => apiGet(`/lakes/${lakeId}/ontology/imports`),

  // -- Mediation ---------------------------------------------------------
  // Deciding and applying are separate calls because they are separate acts:
  // `decide` records a human's answer and writes no meaning, `unify` applies
  // every approved answer and refuses while any question is still open.
  reconciliationQueue: (lakeId: string, state?: string) =>
    apiGet(`/lakes/${lakeId}/reconciliation`, state ? { state } : undefined),
  reconciliationCard: (proposalId: string) => apiGet(`/reconciliation/${proposalId}`),
  decideReconciliation: (
    proposalId: string,
    body: { decision: string; reason?: string; attributes?: string[] },
  ) => apiPost(`/reconciliation/${proposalId}:decide`, body),
  unifyLake: (lakeId: string) => apiPost(`/lakes/${lakeId}/reconciliation:unify`, {}),

  // -- Induction ---------------------------------------------------------
  // `dry_run` defaults true server-side too. A first run that dumps sixty items
  // into a queue teaches a team to ignore the queue permanently.
  induct: (
    lakeId: string,
    body: { dry_run?: boolean; from_schemas?: boolean; from_passages?: boolean } = {},
  ) => apiPost(`/lakes/${lakeId}/induct`, body),

  // -- Pulse -------------------------------------------------------------
  /**
   * Freshness and the derivation gate, scoped. With `productId` it shows the
   * sources THAT product reads and the items gated against its own meaning —
   * a lens over one set of change events, never a second capture.
   */
  pulseOverview: (lakeId: string, productId?: string) =>
    apiGet(`/lakes/${lakeId}/pulse`, productId ? { product_id: productId } : {}),
  derivePulse: (
    lakeId: string,
    body: { events: Array<Record<string, unknown>>; dry_run?: boolean },
  ) => apiPost(`/lakes/${lakeId}/pulse:derive`, body),
  meaningLevelKinds: () => apiGet('/pulse/meaning-level-kinds'),

  // -- Decision rules ----------------------------------------------------
  // `preview` does not write an evaluation row; `evaluate` does. A builder that
  // recorded a receipt per keystroke would bury the real evaluations.
  ruleOperators: () => apiGet('/rules/operators'),
  /**
   * Decision rules, resolved as the same two-layer overlay as concepts.
   * With `productId` the product's own rules override the lake's on the same
   * key; without it, only the shared layer comes back.
   */
  rules: (lakeId: string, productId?: string) =>
    apiGet(`/lakes/${lakeId}/rules`, productId ? { product_id: productId } : {}),
  upsertRule: (
    lakeId: string,
    key: string,
    body: Record<string, unknown>,
    productId?: string,
  ) =>
    apiPut(
      `/lakes/${lakeId}/rules/${key}${productId ? `?product_id=${productId}` : ''}`,
      body,
    ),
  evaluateRule: (ruleId: string, body: { inputs: Record<string, unknown>; valid_at?: string }) =>
    apiPost(`/rules/${ruleId}:evaluate`, body),
  previewRule: (ruleId: string, body: { inputs: Record<string, unknown>; valid_at?: string }) =>
    apiPost(`/rules/${ruleId}:preview`, body),
  ruleEvaluations: (ruleId: string) => apiGet(`/rules/${ruleId}/evaluations`),

  // -- RDF and shapes ----------------------------------------------------
  /**
   * All four take an optional `productId`. Without it they project the lake's
   * SHARED layer only — an export that carried every product's private overlay
   * is a disclosure, not a convenience.
   */
  exportFidelity: (lakeId: string, productId?: string) =>
    apiGet(`/lakes/${lakeId}/export/fidelity`, productId ? { product_id: productId } : {}),
  sparql: (lakeId: string, body: { query: string; limit?: number }, productId?: string) =>
    apiPost(
      `/lakes/${lakeId}/sparql${productId ? `?product_id=${productId}` : ''}`,
      body,
    ),
  validateShapes: (lakeId: string, reference = false, productId?: string) =>
    apiGet(`/lakes/${lakeId}/shapes/validate`, {
      ...(reference ? { reference: true } : {}),
      ...(productId ? { product_id: productId } : {}),
    }),

  // -- OKF ---------------------------------------------------------------
  // Conformance and health arrive in one response but stay separate fields:
  // §11 legality, and everything §11 forbids rejecting a bundle for.
  okfHealth: (lakeId: string, asOf?: string, productId?: string) =>
    apiGet(`/lakes/${lakeId}/okf/health`, {
      ...(asOf ? { as_of: asOf } : {}),
      ...(productId ? { product_id: productId } : {}),
    }),
  okfSchemas: () => apiGet('/okf/schemas'),

  // -- Consumption: the estate of robots ---------------------------------
  // Publishing puts a product on the shelf; a GRANT decides who may read it.
  // The two are separate calls because they are separate approvals.
  consumers: () => apiGet('/consumers'),
  consumerScopes: () => apiGet('/consumers/scopes'),
  registerConsumer: (body: { name: string; kind: string; description?: string }) =>
    apiPost('/consumers', body),
  approveConsumer: (id: string) => apiPost(`/consumers/${id}:approve`, {}),
  revokeConsumer: (id: string, body: { reason: string }) =>
    apiPost(`/consumers/${id}:revoke`, body),
  rotateConsumerSecret: (id: string) => apiPost(`/consumers/${id}:rotate`, {}),
  consumerGrants: (id: string) => apiGet(`/consumers/${id}/grants`),
  consumerUsage: (id: string, days = 7) => apiGet(`/consumers/${id}/usage`, { days }),
  requestGrant: (id: string, body: Record<string, unknown>) =>
    apiPost(`/consumers/${id}/grants`, body),
  approveGrant: (grantId: string) => apiPost(`/grants/${grantId}:approve`, {}),
  revokeGrant: (grantId: string, body: { reason: string }) =>
    apiPost(`/grants/${grantId}:revoke`, body),
  /**
   * Both are BULK WRITES, and the 30-second default is a ceiling meant for
   * ordinary requests.
   *
   * Accepting fifteen concepts and their edges runs ~90 statements, and a
   * remote Postgres answers each in ~270 ms — so the work is inherently tens of
   * seconds and no amount of tuning makes it a normal request. Timing out here
   * was the worst available shape: the write **completed** server-side while
   * the UI reported failure, so the obvious next move was to retry an action
   * that had already happened.
   */
  proposeOntologyImport: (lakeId: string, body: { pack_key: string; product_id?: string }) =>
    apiPost(`/lakes/${lakeId}/ontology/imports`, body, { timeoutMs: BULK_WRITE_TIMEOUT_MS }),
  acceptOntologyImport: (importId: string, body: { skip_paths: string[] }) =>
    apiPost(`/ontology/imports/${importId}:accept`, body, {
      timeoutMs: BULK_WRITE_TIMEOUT_MS,
    }),
  updateLake: (id: string, body: Partial<Lake>) => apiPatch<Lake>(`/lakes/${id}`, body),

  concepts: (
    id: string,
    p: {
      q?: string
      node_type?: string
      certification?: string
      sensitivity?: string
      owner?: string
      cursor?: string
      limit?: number
    } = {},
  ) => apiGet(`/lakes/${id}/concepts`, p),
  conceptDetail: (id: string, path: string) => apiGet(`/lakes/${id}/concepts/detail`, { path }),
  facets: (id: string) => apiGet(`/lakes/${id}/atlas/facets`),
  putConcept: (
    id: string,
    body: { path: string; frontmatter: Record<string, unknown>; body_md?: string; reason?: string },
  ) => apiPut(`/lakes/${id}/concepts`, body),
  verifyConcepts: (id: string, paths: string[], reason: string) =>
    apiPost(`/lakes/${id}/concepts:verify`, { paths, reason }),
  certifyConcepts: (id: string, body: { paths: string[]; level: string; reason: string; expires_at?: string }) =>
    apiPost(`/lakes/${id}/concepts:certify`, body),
  bulkAtlas: (id: string, body: { operation: string; concept_ids: string[]; params?: Record<string, unknown>; dry_run?: boolean }) =>
    apiPost(`/lakes/${id}/atlas/bulk`, body),

  documents: (id: string, p: { connection_id?: string; cursor?: string } = {}) =>
    apiGet(`/lakes/${id}/documents`, p),
  document: (id: string, documentId: string) => apiGet(`/lakes/${id}/documents/${documentId}`),
  decideExtraction: (
    id: string,
    documentId: string,
    extractionId: string,
    body: { decision: string; reason: string },
  ) => apiPost(`/lakes/${id}/documents/${documentId}/extractions/${extractionId}:decide`, body),

  // -- graph -------------------------------------------------------------
  graph: (id: string, p: { valid_at?: string; recorded_at?: string; limit?: number } = {}) =>
    apiGet(`/lakes/${id}/graph`, p),
  neighborhood: (id: string, p: { seeds?: string[]; depth?: number } = {}) =>
    apiGet(`/lakes/${id}/graph/neighborhood`, p),
  impact: (id: string, conceptIds: string[]) =>
    apiGet(`/lakes/${id}/graph/impact`, { concept_ids: conceptIds }),
  paths: (id: string, p: { from: string; to: string; max_depth?: number }) =>
    apiGet(`/lakes/${id}/graph/paths`, p),
  constraints: (id: string) => apiGet(`/lakes/${id}/constraints`),
  /** Propose-only, permanently. `auto_applied` is always 0 and the UI must not imply otherwise. */
  runInference: (id: string) => apiPost(`/lakes/${id}/inference:run`),
  retrieve: (id: string, question: string, depth = 2) =>
    apiPost(`/lakes/${id}/retrieve`, { question, depth }),
  loadBearing: (id: string, path: string) => apiGet(`/atlas/concepts/${id}/load-bearing`, { path }),

  // -- autopilot ---------------------------------------------------------
  openThread: (lakeId: string, workspaceId: string, ifAbsent = true) =>
    apiPost<Thread>(`/lakes/${lakeId}/autopilot/thread`, {
      workspace_id: workspaceId,
      if_absent: ifAbsent,
    }),
  threads: (lakeId: string) => apiGet<{ threads: Thread[] }>(`/lakes/${lakeId}/autopilot/threads`),
  postBrief: (
    lakeId: string,
    threadId: string,
    prose: string,
    // The server stores these as objects (name, size, stored path), not
    // strings — the old `string[]` type would have silently stringified
    // each one into "[object Object]".
    extra: { uploaded_file_refs?: Record<string, unknown>[]; connection_ids?: string[] } = {},
  ) => apiPost(`/lakes/${lakeId}/autopilot/thread/${threadId}/brief`, { prose, ...extra }),
  /**
   * Say something in the thread and get a reply.
   *
   * `answersQuestion` carries the open question being answered, so the reply
   * lands ON that question instead of floating in a transcript somebody has to
   * correlate by hand.
   */
  postMessage: (lakeId: string, threadId: string, prose: string, answersQuestion?: string) =>
    apiPost(`/lakes/${lakeId}/autopilot/thread/${threadId}/message`, {
      prose,
      answers_question: answersQuestion,
    }),
  messages: (lakeId: string, threadId: string, afterSeq = 0) =>
    apiGet(`/lakes/${lakeId}/autopilot/thread/${threadId}/messages`, { after_seq: afterSeq }),
  memory: (lakeId: string, threadId: string, p: { kind?: string; as_of?: string } = {}) =>
    apiGet(`/lakes/${lakeId}/autopilot/thread/${threadId}/memory`, p),
  pinMemory: (
    lakeId: string,
    threadId: string,
    body: { kind: string; key: string; value: Record<string, unknown> },
  ) => apiPost(`/lakes/${lakeId}/autopilot/thread/${threadId}/memory`, body),

  /**
   * Draft a Composition Plan.
   *
   * `compile_scope` matters and was missing: `runCompile` has always sent
   * `product_id`, so a product compile EXECUTED against the product layer while
   * the plan it executed had been drafted against the lake. The two halves
   * disagreed about what was being built — the plan reconciled across the whole
   * shared layer, then the run wrote somewhere else.
   */
  draftPlan: (
    lakeId: string,
    body: {
      thread_id: string
      brief_id?: string
      connection_ids?: string[]
      compile_scope?: 'lake' | 'product'
      target_product_id?: string
    },
  ) => apiPost<Plan>(`/lakes/${lakeId}/autopilot/plan:draft`, body),
  plan: (lakeId: string, planId: string) =>
    apiGet<Plan>(`/lakes/${lakeId}/autopilot/plan/${planId}`),
  planDiff: (lakeId: string, planId: string, against: number) =>
    apiGet<PlanDiff>(`/lakes/${lakeId}/autopilot/plan/${planId}/diff`, { against }),
  updatePlanItem: (
    lakeId: string,
    planId: string,
    itemId: string,
    body: { state?: string; spec?: Record<string, unknown> },
  ) => apiPatch<PlanItem>(`/lakes/${lakeId}/autopilot/plan/${planId}/items/${itemId}`, body),
  /** Sends `expected_version`: approving a plan someone revised under you must fail. */
  approvePlan: (lakeId: string, planId: string, expectedVersion: number) =>
    apiPost<Plan>(`/lakes/${lakeId}/autopilot/plan/${planId}:approve`, {
      expected_version: expectedVersion,
    }),
  /**
   * Strike items before approving. Returns the NEW plan version — the struck
   * items stay readable on the superseded one, and the reason lands in the new
   * version's `will_not_do`.
   */
  strikePlanItems: (
    lakeId: string,
    planId: string,
    body: { item_ids: string[]; reason: string; expected_version: number },
  ) => apiPost<Plan>(`/lakes/${lakeId}/autopilot/plan/${planId}:strike`, body),

  // -- compile and jobs --------------------------------------------------
  compile: (lakeId: string, body: { plan_id: string; connection_ids?: string[] }) =>
    apiPost<CompileRunHandle>(`/lakes/${lakeId}/compile`, body),
  checkpoint: (lakeId: string, runId: string) =>
    apiGet<MediationCheckpoint>(`/lakes/${lakeId}/compile/${runId}/checkpoint`),
  /** Refused with a typed envelope while unresolved > 0. Nothing unresolved is guessed. */
  resumeCompile: (lakeId: string, runId: string) =>
    apiPost<CompileRunHandle>(`/lakes/${lakeId}/compile/${runId}:resume`),

  jobs: (p: { kind?: string; lake_id?: string; product_id?: string; state?: string; limit?: number } = {}) =>
    apiGet<{ jobs: Job[] }>('/jobs', p),
  job: (id: string) => apiGet<Job>(`/jobs/${id}`),
  jobEvents: (id: string, afterSeq = 0) =>
    apiGet<{ events: JobEvent[] }>(`/jobs/${id}/events`, { after_seq: afterSeq }),
  retryJob: (id: string) => apiPost<Job>(`/jobs/${id}:retry`),
  /** The SSE path. Open it through `useJobStream`, which resumes on `Last-Event-ID`. */
  /** Run an approved plan. Returns when the run finishes OR blocks at MEDIATE. */
  /**
   * Start a compile. **Detached by default, and that is not an optimisation.**
   *
   * A compile reads every bound source and writes a graph — minutes of round
   * trips against a remote database. Run inline, the browser gave up at 30s
   * while the work carried on server-side, so the screen reported failure for a
   * compile that was running fine and the obvious next move was to start a
   * second one.
   *
   * Detached, this returns a `job_id` immediately and the caller narrates from
   * `/jobs/{id}/stream`.
   */
  runCompile: (
    lakeId: string,
    body: { plan_id: string; thread_id?: string; connection_ids?: string[]; product_id?: string },
    detach = true,
  ) => apiPost<any>(`/lakes/${lakeId}/compile${detach ? '?detach=true' : ''}`, body),
  /** The persisted narration — replayable from any seq, which is what makes
   *  a mid-run refresh resume rather than lose the story. */
  jobEventsPolled: (jobId: string, afterSeq = 0) =>
    apiGet<any>(`/jobs/${jobId}/events`, { after_seq: afterSeq }),
  resumeCompileRun: (jobId: string) => apiPost<any>(`/jobs/${jobId}:resume`),
  openConflicts: (lakeId: string) => apiGet<any>(`/lakes/${lakeId}/reconciliation`),
  decideConflict: (proposalId: string, body: { action: string; reason?: string }) =>
    apiPost<any>(`/reconciliation/${proposalId}:decide`, body),

  // ---- gate 3: Atlas verification ---------------------------------------
  /** Self-verification is refused server-side; the response names each refusal. */
  verifyInLake: (
    lakeId: string,
    body: { concept_ids: string[]; level?: 'steward_verified' | 'certified'; note?: string },
  ) => apiPost<any>(`/lakes/${lakeId}/concepts:verify`, body),
  /** Editing CONTENT resets certification — the response says whether it did. */
  editConcept: (
    lakeId: string,
    conceptId: string,
    body: { title?: string; description?: string; body_md?: string },
  ) => apiPatch<any>(`/lakes/${lakeId}/concepts/${conceptId}`, body),

  /**
   * Which sources this product compiles its own meaning layer from.
   *
   * The complete set, not a delta — sending `[]` is a deliberate reset to
   * "no opinion, read everything", which is what a product with no bindings
   * already does.
   */
  setProductSources: (productId: string, body: { connection_ids: string[]; reason?: string }) =>
    apiPut<any>(`/products/${productId}/sources`, body),

  /**
   * The same choice at LAKE scope. Products inside the lake inherit it unless
   * they have chosen for themselves; resolution is product → lake → workspace.
   */
  setLakeSources: (lakeId: string, body: { connection_ids: string[]; reason?: string }) =>
    apiPut<any>(`/lakes/${lakeId}/sources`, body),

  // ---- gate 4: the Dev release ------------------------------------------
  compileDevPackFor: (productId: string) =>
    apiPost<any>(`/products/${productId}/dev-pack:compile`),
  readinessFor: (productId: string) => apiGet<any>(`/products/${productId}/readiness`),
  /** Blocking checks cannot be acknowledged away — only advisories appear here. */
  devPublishProduct: (productId: string, body: { reason: string; acknowledged?: string[] }) =>
    apiPost<any>(`/products/${productId}:dev-publish`, body),

  // ---- Dev -> Test -> Prod ----------------------------------------------
  /** Cuts the FIRST version row. Dev has none, by design. */
  freezeCandidate: (productId: string, body: { reason: string }) =>
    apiPost<any>(`/products/${productId}/versions:freeze`, body),
  /** Refused when the promoter froze the candidate — two identities, compared. */
  promoteVersion: (versionId: string, body: { reason: string }) =>
    apiPost<any>(`/versions/${versionId}:promote`, body),
  rollbackProduct: (productId: string, body: { to_version_id: string; reason: string }) =>
    apiPost<any>(`/products/${productId}:rollback`, body),
  versionsFor: (productId: string) => apiGet<any>(`/products/${productId}/versions`),

  // ---- share + playground ------------------------------------------------
  consumersFor: (productId: string) => apiGet<any>(`/products/${productId}/consumers`),
  issueGrant: (
    productId: string,
    body: {
      consumer_name: string
      kind?: string
      masked_fields?: string[]
      stage?: string
      expires_in_days?: number
    },
  ) => apiPost<any>(`/products/${productId}/grants`, body),
  /** `as_consumer_id` is REQUIRED — the schema refuses a run with no grant. */
  askAsConsumer: (
    productId: string,
    body: { question: string; as_consumer_id: string; depth?: number },
  ) => apiPost<any>(`/products/${productId}/playground:ask`, body),
  playgroundRuns: (productId: string) => apiGet<any>(`/products/${productId}/playground/runs`),

  // ---- My Work: the verbs the queue was missing ---------------------------
  /** Claim, don't assign. The first eligible reviewer to claim owns it. */
  claimItem: (itemId: string) => apiPost<any>(`/work/items/${itemId}:claim`),
  /** Put it back. Without this, people resolve items they should not. */
  releaseItem: (itemId: string) => apiPost<any>(`/work/items/${itemId}:release`),
  /** Settle it, recording WHAT was decided — into the ledger, not just the row. */
  resolveItem: (itemId: string, resolution: string) =>
    apiPost<any>(`/work/items/${itemId}:resolve`, { resolution }),
  /** What I may do, where, and why a control is unavailable. */
  myAccess: () => apiGet<any>('/work/my-access'),
  /** Assets with no accountable human. */
  handover: () => apiGet<any>('/work/handover'),

  /**
   * Lineage (`mode: 'lineage'`) or the ER view (`mode: 'er'`).
   *
   * Derived on read. There is no stored lineage table, because a second copy
   * of the truth goes stale the first time somebody re-runs EXTRACT — and it
   * goes stale silently.
   */
  lineage: (
    lakeId: string,
    p: { mode?: 'lineage' | 'er'; root_id?: string; product_id?: string; depth?: number } = {},
  ) => apiGet<any>(`/lakes/${lakeId}/lineage`, p as any),

  // ---- AI-assisted authoring: drafted by a machine, decided by a human ----
  /**
   * Draft descriptions, leads, tags and query patterns for source tables.
   * Capped server-side at 40 per run because drafting costs tokens. Pass
   * `use_model: false` for a pass that is free, deterministic and still
   * produces every field except the sentence.
   */
  draftDescriptions: (
    lakeId: string,
    body: {
      limit?: number
      use_model?: boolean
      only_missing?: boolean
      /** House context — what business this is, and what its words mean. */
      instruction?: string
    } = {},
  ) => apiPost<any>(`/lakes/${lakeId}/authoring/draft`, body),
  /** How many assets a scope matches and what it costs — BEFORE spending it. */
  enrichPreview: (
    lakeId: string,
    body: { scope?: 'all' | 'top_25' | 'top_50'; only_missing?: boolean; product_id?: string } = {},
  ) => apiPost<any>(`/lakes/${lakeId}/authoring/preview`, body),
  /** The queue, plus the accept rate that governs the 50% kill switch. */
  authoringAssists: (lakeId: string, undecidedOnly = true) =>
    apiGet<any>(`/lakes/${lakeId}/authoring/assists`, { undecided_only: undecidedOnly }),
  /** Accept, edit or reject. Accept and edit write a new concept revision. */
  decideAssist: (
    eventId: string,
    body: { outcome: 'accepted' | 'edited' | 'rejected'; description?: string },
  ) => apiPost<any>(`/authoring/assists/${eventId}`, body),

  // ---- the four steward surfaces inside a lake ----------------------------
  certification: (lakeId: string, productId?: string) =>
    apiGet<any>(`/lakes/${lakeId}/certification`, productId ? { product_id: productId } : {}),
  /** Seven metrics, each drilling through to the concepts that failed it. */
  scorecards: (lakeId: string, productId?: string) =>
    apiGet<any>(`/lakes/${lakeId}/scorecards`, productId ? { product_id: productId } : {}),
  bulkHistory: (lakeId: string) => apiGet<any>(`/lakes/${lakeId}/bulk`),
  /** Mandatory. The database itself refuses an apply with no preview. */
  bulkPreview: (
    lakeId: string,
    body: {
      op: string
      selector: Record<string, any>
      params: Record<string, any>
      /** Which layer to sweep. Stamped into the stored selector so apply
       *  reproduces exactly what preview displayed. */
      product_id?: string
    },
  ) => apiPost<any>(`/lakes/${lakeId}/bulk:preview`, body),
  /** Refused if the preview is older than 10 minutes — the lake moves. */
  bulkApply: (lakeId: string, body: { operation_id: string; reason: string }) =>
    apiPost<any>(`/lakes/${lakeId}/bulk:apply`, body, { timeoutMs: BULK_WRITE_TIMEOUT_MS }),
  /** Two clocks, genuinely independent. Read-only, and the server says so. */
  timeTravel: (lakeId: string, p: { recorded_at?: string; valid_at?: string } = {}) =>
    apiGet<any>(`/lakes/${lakeId}/time-travel`, p as any),

  // ---- document upload -----------------------------------------------------
  /** The caps, so the panel can state them BEFORE somebody hits one. */
  uploadLimits: () => apiGet<any>('/connections/upload-limits'),
  /**
   * Send documents; the server names the folder and returns it. The client
   * never supplies any part of the destination — an endpoint taking a file
   * AND a path is an arbitrary write primitive.
   */
  /**
   * Upload documents to the staging folder a Files connection reads.
   *
   * `batch` ADDS to the folder a previous call created. Without it every call
   * minted a new folder and the connection was repointed at the newest — so
   * uploading three files one at a time produced a connection that could see
   * one of them.
   */
  uploadDocuments: async (files: File[], batch?: string) => {
    const form = new FormData()
    for (const f of files) form.append('files', f, f.name)
    if (batch) form.append('batch', batch)
    // `request` already detects FormData and leaves Content-Type unset so the
    // browser can own the multipart boundary — setting it by hand omits the
    // boundary and the server cannot parse the body at all.
    return request<any>('POST', '/connections/uploads', {
      body: form,
      // Uploads are not a 30-second operation on a slow link.
      timeoutMs: 120_000,
    })
  },

  // ---- the catalogue shelves ----------------------------------------------
  /** Counts for every shelf, so the hub can be a real index rather than a table. */
  catalogueHub: () => apiGet<any>('/catalogue/hub'),
  /** The MCP endpoints this org exposes, and the grants that actually reach them. */
  catalogueMcp: () => apiGet<any>('/catalogue/mcp'),
  /** The config block a consuming team pastes in. Never returns a token. */
  mcpClientConfig: (productId: string) =>
    apiGet<any>(`/catalogue/mcp/${productId}/client-config`),
  /** The deterministic arithmetic a model is never allowed to perform itself. */
  referenceTools: () => apiGet<any>('/catalogue/reference-tools'),
  /** Expertise as a governed asset, across every lake. */
  catalogueSkills: () => apiGet<any>('/catalogue/skills'),
  /** Finished products other teams published. Nobody joins anybody's workspace. */
  catalogueExchange: () => apiGet<any>('/catalogue/exchange'),

  // ---- the structured editors --------------------------------------------
  /**
   * The form definition AND the current values, in one call. Two calls would
   * flash an empty form before the values land, which on a governance surface
   * reads as "there was nothing here".
   */
  conceptEditor: (lakeId: string, conceptId: string) =>
    apiGet<any>(`/lakes/${lakeId}/concepts/${conceptId}/editor`),
  /**
   * A document's passages — the evidence layer, in reading order.
   *
   * Separate from `conceptEditor` on purpose: a 400-page policy has hundreds of
   * passages, and making the editor wait for them would delay the form for a
   * panel most people never scroll to.
   */
  conceptPassages: (lakeId: string, conceptId: string) =>
    apiGet<any>(`/lakes/${lakeId}/concepts/${conceptId}/passages`),
  /**
   * How much of a lake can be found by meaning rather than keyword.
   *
   * Surfaced because an empty vector index is otherwise invisible: retrieval
   * keeps working and keeps citing while quietly answering from keyword
   * matching alone.
   */
  indexCoverage: (lakeId: string) => apiGet<any>(`/lakes/${lakeId}/index/coverage`),
  /** Embed everything in the lake that has no vector yet. Re-running is free. */
  runIndexEmbed: (lakeId: string) =>
    apiPost<any>(`/lakes/${lakeId}/index:embed`, {}),
  /**
   * The one write path for every editor, so "changing meaning resets
   * certification" holds for a formula exactly as it holds for a definition.
   */
  saveConcept: (
    lakeId: string,
    conceptId: string,
    body: { title?: string; values?: Record<string, any>; body_md?: string },
  ) => apiPatch<any>(`/lakes/${lakeId}/concepts/${conceptId}/editor`, body),
  /** Author a concept the sources cannot produce — a rule, a metric, a term. */
  createConcept: (
    lakeId: string,
    body: {
      node_type: string
      title: string
      description?: string
      namespace?: string
      product_id?: string
      values?: Record<string, any>
    },
  ) => apiPost<any>(`/lakes/${lakeId}/concepts`, body),
  /** What the formula builder autocompletes over. A column not here cannot be typed. */
  groundedColumns: (lakeId: string, conceptId: string) =>
    apiGet<any>(`/lakes/${lakeId}/concepts/${conceptId}/grounded-columns`),
  /** Run the formula against the source BEFORE saving. Read-only, bounded, ledgered. */
  previewMetric: (
    lakeId: string,
    body: { connection_id: string; table: string; expression: string; where?: string },
  ) => apiPost<any>(`/lakes/${lakeId}/metrics:preview`, body),

  // ---- the product layer -------------------------------------------------
  /**
   * A product's own cockpit data. Distinct from `lakeOverview` in the one way
   * that matters: counts split into **owned** and **inherited**, because a
   * product is an overlay on the lake and not a copy of it.
   */
  productOverview: (productId: string) => apiGet<any>(`/products/${productId}/overview`),
  /**
   * The resolved Atlas — the product's own concepts laid over the lake-shared
   * ones, product winning on the same path. Each row carries `layer` and
   * `overrides_lake` so the UI can show WHERE a definition came from rather
   * than presenting one flat list that hides the inheritance.
   */
  productConcepts: (productId: string, p?: Record<string, any>) =>
    apiGet<any>(`/products/${productId}/concepts`, p),
  productGraph: (productId: string, p?: Record<string, any>) =>
    apiGet<any>(`/products/${productId}/graph`, p),
  /**
   * Copy an inherited concept down into this product so it can diverge.
   * The fork starts `uncertified` — a definition nobody has read yet does not
   * inherit the certificate of the one it was copied from.
   */
  forkConcept: (productId: string, conceptId: string, body?: { reason?: string }) =>
    apiPost<any>(`/products/${productId}/concepts/${conceptId}:fork`, body ?? {}),

  // ---- model catalogue ---------------------------------------------------
  catalogueProviders: () => apiGet<any>('/catalogue/providers'),
  catalogueModels: () => apiGet<any>('/catalogue/models'),
  /** The key goes to the vault and is never returned by any endpoint. */
  registerModel: (body: {
    name: string
    provider: string
    model_name: string
    base_url?: string
    api_key?: string
  }) => apiPost<any>('/catalogue/models', body),
  /**
   * Remove a registration and its stored key.
   *
   * Refused with `400` while any task slot points at it — a binding whose
   * model is gone still reads as bound while resolving to nothing.
   */
  deleteModel: (id: string) => apiDelete<any>(`/catalogue/models/${id}`),
  testModel: (id: string) => apiPost<any>(`/catalogue/models/${id}:test`),
  bindSlot: (slotKey: string, body: { model_key: string; fallback_order?: number }) =>
    apiPut<any>(`/catalogue/slots/${slotKey}`, body),
  /** Grounded in real platform state — never an imagined one. */
  autopilotChat: (body: { question: string; lake_id?: string; thread_id?: string }) =>
    apiPost<any>('/autopilot/chat', body),

  jobStreamPath: (id: string) => `/jobs/${id}/stream`,

  // -- reconciliation ----------------------------------------------------
  proposals: (lakeId: string, p: { state?: string; run_id?: string } = {}) =>
    apiGet<{ proposals: ReconcileProposal[] }>(`/lakes/${lakeId}/reconcile/proposals`, p),
  /** map · keep_distinct · reject · park. A reason is mandatory on every one. */
  decideProposal: (
    lakeId: string,
    proposalId: string,
    body: { action: MediationAction; reason: string; canonical_name?: string },
  ) => apiPost<ReconcileProposal>(`/lakes/${lakeId}/reconcile/proposals/${proposalId}:decide`, body),
  setAuthoritative: (lakeId: string, proposalId: string, connectionId: string) =>
    apiPost(`/lakes/${lakeId}/reconcile/proposals/${proposalId}:set-authoritative`, {
      connection_id: connectionId,
    }),
  unmatched: (lakeId: string) => apiGet(`/lakes/${lakeId}/reconcile/unmatched`),

  // -- work --------------------------------------------------------------
  inbox: (p: { lake_id?: string; state?: string } = {}) => apiGet('/work/inbox', p),
  claim: (itemId: string) => apiPost(`/work/inbox/${itemId}:claim`),
  atlasQueue: (p: { lake_id?: string; state?: string } = {}) => apiGet('/atlas/queue', p),
  atlasProposals: (p: { lake_id?: string; state?: string } = {}) => apiGet('/atlas/proposals', p),
  atlasProposal: (id: string) => apiGet(`/atlas/proposals/${id}`),
  createProposal: (body: { lake_id: string; changes: unknown[]; reason?: string }) =>
    apiPost('/atlas/proposals', body),
  approveProposal: (id: string, reason: string) =>
    apiPost(`/atlas/proposals/${id}:approve`, { reason }),
  rejectProposal: (id: string, reason: string) =>
    apiPost(`/atlas/proposals/${id}:reject`, { reason }),

  // -- products ----------------------------------------------------------
  /** The Operations list view. `productList` is the lifecycle collection. */
  products: () => apiGet('/operations/products'),
  productList: (p: { lake_id?: string; listing_state?: string } = {}) =>
    apiGet<{ products: Product[] }>('/products', p),
  product: (id: string) => apiGet<Product>(`/products/${id}`),
  // A product is created INSIDE a lake, so the lake is in the path rather than
  // the body — the hierarchy is the route, not a foreign key the caller supplies.
  createProduct: (body: Partial<Product> & { lake_id: string; name: string }) => {
    const { lake_id, ...rest } = body
    return apiPost<Product>(`/lakes/${lake_id}/products`, rest)
  },
  updateProduct: (id: string, body: Partial<Product>) => apiPatch<Product>(`/products/${id}`, body),
  previewSelector: (id: string, selector?: Product['concept_selector']) =>
    apiPost<SelectorPreview>(`/products/${id}/selector:preview`, selector ? { concept_selector: selector } : undefined),
  compileDevPack: (id: string) => apiPost<{ job_id: string }>(`/products/${id}/dev:compile`),
  devPack: (id: string) => apiGet<DevPack>(`/products/${id}/dev/pack`),
  devReadiness: (id: string) => apiGet<ReadinessReport>(`/products/${id}/dev/readiness`),
  /** Blocking checks cannot be acknowledged away; advisory ones need a reason. */
  devPublish: (id: string, body: { reason: string; acknowledged_advisories?: string[] }) =>
    apiPost<{ listing_state: string; dev_manifest_digest: string; ledger_id: string }>(
      `/products/${id}/dev:publish`,
      body,
    ),
  productVersions: (id: string) =>
    apiGet<{ versions: ProductVersion[] }>(`/products/${id}/versions`),
  sourceBindings: (id: string) => apiGet(`/products/${id}/source-bindings`),

  // -- playground and copilot -------------------------------------------
  grants: (productId: string) =>
    apiGet<{ grants: ConsumptionGrant[] }>(`/products/${productId}/grants`),
  /** Acting-as, always: answering as yourself proves nothing about the grant. */
  playgroundAsk: (
    productId: string,
    body: { question: string; acting_grant_id: string; depth?: number; valid_at?: string },
  ) => apiPost<AnswerResult>(`/products/${productId}/playground/ask`, body),
  feedback: (body: { ledger_id: string; verdict: 'up' | 'down'; note?: string }) =>
    apiPost('/feedback', body),

  // -- governance and observability --------------------------------------
  ledger: (p: { limit?: number; event_type?: string; subject_id?: string; subject_kind?: string } = {}) =>
    apiGet('/ledger/entries', p),
  ledgerEntry: (id: string) => apiGet(`/ledger/entries/${id}`),
  /** Reports **where** the chain broke, not merely that it did. */
  verifyLedger: () => apiGet<LedgerVerification>('/ledger/verify'),
  classificationRules: (p: { scope_path?: string } = {}) =>
    apiGet<{ rules: ClassificationRule[] }>('/governance/classification-rules', p),
  observability: (lakeId?: string) => apiGet('/observability/summary', { lake_id: lakeId }),
  learnHealth: (lakeId?: string) => apiGet('/learn/health', { lake_id: lakeId }),
}

export type Api = typeof api

// --------------------------------------------------------------------------
//  Data hooks
// --------------------------------------------------------------------------

export interface UseApiResult<T> {
  data: T | null
  error: HelixError | null
  loading: boolean
  reload: () => void
}

export interface UseApiOptions {
  /** Skip the call entirely — an id the route has not resolved yet. */
  enabled?: boolean
  /** Keep the last good data on screen while a refetch fails. */
  keepPreviousData?: boolean
}

/**
 * Load once, and on demand.
 *
 * The envelope survives: `error` is a `HelixError` with `code`, `reason_code`,
 * `remediation` and `required_binding` intact, because a screen that renders
 * only `message` throws away everything that makes a refusal actionable.
 */
export function useApi<T>(
  fn: () => Promise<T>,
  deps: unknown[] = [],
  options: UseApiOptions = {},
): UseApiResult<T> {
  const { enabled = true, keepPreviousData = false } = options
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<HelixError | null>(null)
  const [loading, setLoading] = useState(enabled)
  const [nonce, setNonce] = useState(0)

  const fnRef = useRef(fn)
  fnRef.current = fn

  useEffect(() => {
    if (!enabled) {
      setLoading(false)
      return
    }
    let live = true
    setLoading(true)
    fnRef
      .current()
      .then((result) => {
        if (!live) return
        setData(result)
        setError(null)
      })
      .catch((cause: unknown) => {
        if (!live) return
        setError(HelixError.from(cause))
        if (!keepPreviousData) setData(null)
      })
      .finally(() => {
        if (live) setLoading(false)
      })
    return () => {
      // Late results must not land on an unmounted screen, and a stale response
      // must not overwrite a newer one.
      live = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, nonce, enabled, keepPreviousData])

  const reload = useCallback(() => setNonce((n) => n + 1), [])

  return { data, error, loading, reload }
}

export interface UseAsyncResult<A extends unknown[], T> {
  run: (...args: A) => Promise<T | null>
  data: T | null
  error: HelixError | null
  loading: boolean
  reset: () => void
}

/**
 * The imperative counterpart: a write the user triggers.
 *
 * `run` resolves `null` on failure and records the `HelixError` in `error` for
 * the screen to render — the refusal is *displayed*, never dropped. Pass
 * `onError` when the caller must also branch on it.
 */
export function useAsync<A extends unknown[], T>(
  fn: (...args: A) => Promise<T>,
  options: { onSuccess?: (result: T) => void; onError?: (error: HelixError) => void } = {},
): UseAsyncResult<A, T> {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<HelixError | null>(null)
  const [loading, setLoading] = useState(false)

  const live = useRef(true)
  useEffect(() => {
    live.current = true
    return () => {
      live.current = false
    }
  }, [])

  const fnRef = useRef(fn)
  fnRef.current = fn
  const optionsRef = useRef(options)
  optionsRef.current = options

  const run = useCallback(async (...args: A): Promise<T | null> => {
    setLoading(true)
    setError(null)
    try {
      const result = await fnRef.current(...args)
      if (live.current) {
        setData(result)
        setLoading(false)
      }
      optionsRef.current.onSuccess?.(result)
      return result
    } catch (cause) {
      const failure = HelixError.from(cause)
      if (live.current) {
        setError(failure)
        setLoading(false)
      }
      optionsRef.current.onError?.(failure)
      return null
    }
  }, [])

  const reset = useCallback(() => {
    setData(null)
    setError(null)
    setLoading(false)
  }, [])

  return { run, data, error, loading, reset }
}
