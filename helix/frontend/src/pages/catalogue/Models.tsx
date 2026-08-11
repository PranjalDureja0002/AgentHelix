import { useState } from 'react'
import {
  AlertTriangle,
  Check,
  Cpu,
  KeyRound,
  Loader2,
  Plug,
  Plus,
  Trash2,
  Zap,
} from 'lucide-react'
import { BrandMark } from '../../components/BrandMark'
import { api, useApi, type HelixError } from '../../lib/api'
import { Badge, Chip, Empty, ErrorNote, Loading, PageHeader, Section, cx } from '../../components/ui'

/**
 * The Model Catalogue.
 *
 * **Registering a model is a vendor and data-exposure decision**, not a config
 * edit: it says our context may be sent to this provider, under this key, for
 * these jobs. That is why it sits in the Catalogue beside data sources, and why
 * the key goes to the same vault a database password does — written once, never
 * displayed, no reveal endpoint.
 *
 * Task slots are the second half. A job binds to a slot and a slot resolves to
 * a model, so swapping models is a catalogue change rather than a code change.
 * **Every slot names what it degrades to**, because nothing in the platform
 * hard-requires a model: a flow that stops being demonstrable when a key
 * expires is not a product.
 */
export function Models() {
  const { data: cat } = useApi<any>(() => api.catalogueProviders(), [])
  const { data, error, loading, reload } = useApi<any>(() => api.catalogueModels(), [])
  const [adding, setAdding] = useState(false)
  const [busy, setBusy] = useState<string | null>(null)
  const [confirming, setConfirming] = useState<any>(null)
  const [deleteError, setDeleteError] = useState<HelixError | null>(null)
  const [testResult, setTestResult] = useState<Record<string, any>>({})

  const models: any[] = data?.models ?? []
  const slots: any[] = data?.slots ?? []

  async function test(id: string) {
    setBusy(id)
    try {
      const r: any = await api.testModel(id)
      setTestResult((prev) => ({ ...prev, [id]: r }))
      reload()
    } finally {
      setBusy(null)
    }
  }

  /**
   * Delete, with the binding guard surfaced rather than swallowed.
   *
   * The server refuses a model that a task slot points at, and names the slots.
   * Showing that refusal verbatim is the whole value of it — a generic
   * "could not delete" would leave somebody hunting for which slot, on a
   * different screen.
   */
  async function remove(id: string) {
    setBusy(id)
    setDeleteError(null)
    try {
      await api.deleteModel(id)
      setConfirming(null)
      reload()
    } catch (e) {
      setDeleteError(e as HelixError)
    } finally {
      setBusy(null)
    }
  }

  const confirmDialog = confirming && (
    <div className="fixed inset-0 z-50 grid place-items-center p-4">
      <div
        className="absolute inset-0 bg-ink-900/25 backdrop-blur-[2px]"
        onClick={() => {
          setConfirming(null)
          setDeleteError(null)
        }}
      />
      <div
        role="dialog"
        aria-modal="true"
        aria-label="Delete model registration"
        className="relative w-full max-w-[460px] overflow-hidden rounded-2xl border border-ink-900/10 bg-white shadow-overlay"
      >
        <div className="px-5 py-4">
          <h3 className="font-serif text-[18px] text-ink-900">
            Delete {confirming.name}?
          </h3>
          <p className="mt-2 text-[12.5px] leading-relaxed text-ink-600">
            The registration and its stored key are removed. The ledger keeps a
            record of what was registered and when it went — deleting the row does
            not delete the history.
          </p>
          <div className="mt-3 rounded-lg border border-ink-900/[0.08] bg-paper-50 px-3 py-2 text-[11.5px] text-ink-600">
            <div className="font-mono">{confirming.model_name}</div>
            <div className="text-ink-400">{confirming.provider}</div>
          </div>
          {deleteError && (
            <div className="mt-3">
              <ErrorNote error={deleteError} />
            </div>
          )}
        </div>
        <div className="flex items-center justify-end gap-2 border-t border-ink-900/[0.07] bg-paper-50 px-5 py-3">
          <button
            className="btn btn-light"
            onClick={() => {
              setConfirming(null)
              setDeleteError(null)
            }}
          >
            Cancel
          </button>
          <button
            className="btn btn-brand"
            disabled={busy === confirming.id}
            onClick={() => remove(confirming.id)}
          >
            {busy === confirming.id ? (
              <Loader2 size={14} className="animate-spin" />
            ) : (
              <Trash2 size={14} />
            )}
            Delete
          </button>
        </div>
      </div>
    </div>
  )

  return (
    <div className="space-y-5 animate-fade-up">
      {confirmDialog}
      <PageHeader
        eyebrow="Catalogue"
        title="Models"
        sub="Which models this organisation allows, and under whose key. Registering one is a vendor decision — your context may be sent to that provider."
        right={
          <button className="btn btn-brand" onClick={() => setAdding((v) => !v)}>
            <Plus size={14} /> {adding ? 'Cancel' : 'Register a model'}
          </button>
        }
      />

      {adding && (
        <AddModel
          providers={cat?.providers ?? []}
          onDone={() => {
            setAdding(false)
            reload()
          }}
        />
      )}

      <Section
        title="Registered models"
        icon={<Cpu size={15} />}
        sub="The API key is never returned by any endpoint — only whether one is present."
        bodyClass="p-0"
      >
        {loading && <Loading rows={3} />}
        {error && (
          <div className="p-5">
            <ErrorNote error={error} />
          </div>
        )}

        {data && models.length === 0 && (
          <Empty
            icon={<Cpu size={19} />}
            title="No model registered."
            detail="The platform runs without one — plans are derived deterministically from the discovered schema, and every model-assisted step names what it falls back to. Register one to enable open-ended Autopilot conversation and drafted descriptions."
            action={
              <button className="btn btn-brand" onClick={() => setAdding(true)}>
                <Plus size={14} /> Register a model
              </button>
            }
          />
        )}

        {models.length > 0 && (
          <ul className="stagger divide-y divide-ink-900/[0.05]">
            {models.map((m) => {
              const t = testResult[m.id]
              return (
                <li key={m.id} className="px-5 py-4">
                  <div className="flex flex-wrap items-center gap-2">
                    <BrandMark kind={m.provider} size={26} label="" />
                    <span className="text-[14px] font-semibold text-ink-900">{m.name}</span>
                    <Chip>{m.provider}</Chip>
                    <Chip variant="light">{m.model_name}</Chip>
                    <Badge
                      tone={
                        m.status === 'active' ? 'ok' : m.status === 'unreachable' ? 'danger' : 'muted'
                      }
                    >
                      {m.status}
                    </Badge>
                    {m.has_key ? (
                      <Badge tone="muted" title="Stored in the vault. There is no endpoint that returns it.">
                        <KeyRound size={10} /> key stored
                      </Badge>
                    ) : (
                      <Badge tone="warn">no key</Badge>
                    )}
                    <button
                      className="btn btn-light ml-auto !px-2.5 !py-1 !text-[11.5px]"
                      onClick={() => test(m.id)}
                      disabled={busy === m.id}
                    >
                      {busy === m.id ? <Loader2 size={12} className="animate-spin" /> : <Plug size={12} />}
                      Test
                    </button>
                    <button
                      className="btn btn-light !px-2 !py-1 !text-[11.5px] hover:!border-danger hover:!text-danger"
                      onClick={() => setConfirming(m)}
                      disabled={busy === m.id}
                      title="Remove this registration and its stored key"
                      aria-label={`Delete ${m.name}`}
                    >
                      <Trash2 size={12} />
                    </button>
                  </div>
                  <div className="mt-1 font-mono text-[10.5px] text-ink-400">{m.base_url}</div>

                  {(t || m.last_test_detail) && (
                    <div
                      className={cx(
                        'mt-2 rounded-lg border px-3 py-2 text-[11.5px] leading-relaxed',
                        (t?.ok ?? m.last_test_ok)
                          ? 'border-ok/25 bg-ok/[0.05] text-ink-700'
                          : 'border-danger/25 bg-danger/[0.05] text-ink-700',
                      )}
                    >
                      <div className="font-mono">{t?.detail ?? m.last_test_detail}</div>
                      {t?.remediation && <div className="mt-1">{t.remediation}</div>}
                    </div>
                  )}
                </li>
              )
            })}
          </ul>
        )}
      </Section>

      <Section
        title="Task slots"
        icon={<Zap size={15} />}
        sub="Jobs bind to a slot; a slot resolves to a model. Swapping a model is a catalogue change, never a code change."
        bodyClass="p-0"
      >
        <ul className="divide-y divide-ink-900/[0.05]">
          {slots.map((s) => (
            <SlotRow key={s.key} slot={s} models={models} onBound={reload} />
          ))}
        </ul>
      </Section>
    </div>
  )
}

function SlotRow({
  slot,
  models,
  onBound,
}: {
  slot: any
  models: any[]
  onBound: () => void
}) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<HelixError | null>(null)
  const bound = (slot.bindings ?? [])[0]

  async function bind(modelKey: string) {
    if (!modelKey) return
    setBusy(true)
    setError(null)
    try {
      await api.bindSlot(slot.key, { model_key: modelKey })
      onBound()
    } catch (e) {
      setError(e as HelixError)
    } finally {
      setBusy(false)
    }
  }

  return (
    <li className="px-5 py-3.5">
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-mono text-[12px] text-ink-800">{slot.key}</span>
        {slot.carve_out && (
          <Badge
            tone="danger"
            title="Refused to anyone who can also request a promotion — including on fallbacks, which are what run when the primary is down."
          >
            carved out
          </Badge>
        )}
        {bound ? (
          <Badge tone="ok">{bound.model}</Badge>
        ) : (
          <Badge tone="muted">unbound</Badge>
        )}
        <select
          value={bound?.model ?? ''}
          onChange={(e) => bind(e.target.value)}
          disabled={busy || models.length === 0}
          className="field-input ml-auto !w-auto !py-1 text-[12px]"
        >
          <option value="">{models.length ? 'bind a model…' : 'no models registered'}</option>
          {models.map((m) => (
            <option key={m.key} value={m.key}>
              {m.name}
            </option>
          ))}
        </select>
      </div>
      <div className="mt-1 text-[11.5px] text-ink-500">{slot.label}</div>
      <div className="mt-0.5 flex items-start gap-1.5 text-[11px] leading-snug text-ink-400">
        <AlertTriangle size={11} className="mt-0.5 shrink-0" />
        Without a model: {slot.degrades_to}
      </div>
      {error && (
        <div className="mt-2">
          <ErrorNote error={error} />
        </div>
      )}
    </li>
  )
}

function AddModel({ providers, onDone }: { providers: any[]; onDone: () => void }) {
  const [provider, setProvider] = useState('openai')
  const [name, setName] = useState('')
  const [modelName, setModelName] = useState('')
  const [baseUrl, setBaseUrl] = useState('')
  const [apiKey, setApiKey] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<HelixError | null>(null)

  const p = providers.find((x) => x.id === provider)

  async function submit() {
    setBusy(true)
    setError(null)
    try {
      await api.registerModel({
        name,
        provider,
        model_name: modelName,
        base_url: baseUrl || undefined,
        api_key: apiKey || undefined,
      })
      onDone()
    } catch (e) {
      setError(e as HelixError)
    } finally {
      setBusy(false)
    }
  }

  return (
    <Section title="Register a model" icon={<Plus size={15} />}>
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="block">
          <span className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
            Provider
            <BrandMark kind={provider} size={18} label="" />
          </span>
          <select
            value={provider}
            onChange={(e) => {
              setProvider(e.target.value)
              setBaseUrl('')
              setModelName('')
            }}
            className="field-input mt-1.5 w-full text-[13px]"
          >
            {providers.map((x) => (
              <option key={x.id} value={x.id}>
                {x.label}
              </option>
            ))}
          </select>
          {p?.note && (
            <span className="mt-1 block text-[10.5px] leading-snug text-ink-400">{p.note}</span>
          )}
        </label>

        <label className="block">
          <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
            Display name
          </span>
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. Primary reasoning model"
            className="field-input mt-1.5 w-full text-[13px]"
          />
        </label>

        <label className="block">
          <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
            Model
          </span>
          <input
            value={modelName}
            onChange={(e) => setModelName(e.target.value)}
            placeholder={p?.suggested?.[0] ?? 'the provider’s model identifier'}
            className="field-input mt-1.5 w-full font-mono text-[12.5px]"
            list="suggested-models"
          />
          <datalist id="suggested-models">
            {(p?.suggested ?? []).map((sm: string) => (
              <option key={sm} value={sm} />
            ))}
          </datalist>
        </label>

        <label className="block">
          <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
            Base URL {p?.base_url ? '(optional)' : '(required)'}
          </span>
          <input
            value={baseUrl}
            onChange={(e) => setBaseUrl(e.target.value)}
            placeholder={p?.base_url ?? 'https://your-endpoint/v1'}
            className="field-input mt-1.5 w-full font-mono text-[12.5px]"
          />
        </label>
      </div>

      <label className="mt-4 block">
        <span className="text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-500">
          API key
        </span>
        <input
          type="password"
          value={apiKey}
          onChange={(e) => setApiKey(e.target.value)}
          placeholder={p?.key_hint ?? 'provider key'}
          className="field-input mt-1.5 w-full font-mono text-[12.5px]"
        />
        <span className="mt-1 block text-[10.5px] leading-snug text-ink-400">
          Written straight to the vault. It is never stored on the model row and no endpoint
          returns it — to change it, re-enter it rather than reading it back.
        </span>
      </label>

      {error && (
        <div className="mt-3">
          <ErrorNote error={error} />
        </div>
      )}

      <div className="mt-4 flex items-center gap-3">
        <button
          className="btn btn-brand"
          onClick={submit}
          disabled={busy || name.trim().length < 2 || !modelName.trim()}
        >
          {busy ? <Loader2 size={14} className="animate-spin" /> : <Check size={14} />}
          Register
        </button>
        <span className="text-[11.5px] text-ink-400">
          Registering does not imply it works — test it next.
        </span>
      </div>
    </Section>
  )
}
