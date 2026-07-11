// Fetch wrapper for the Context Helix backend. Injects the current persona as the
// X-User-Email header (dev auth), so RBAC + sensitivity gates are exercised.
import { currentEmail } from './session'

export const API_BASE: string = (import.meta.env.VITE_API_BASE as string) || 'http://localhost:8000'

function buildHeaders(json = false): Record<string, string> {
  const h: Record<string, string> = { Accept: 'application/json', 'X-User-Email': currentEmail() }
  if (json) h['Content-Type'] = 'application/json'
  return h
}

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = ''
    try {
      const j = await res.json()
      detail = (j && (j.detail ?? j.message)) || JSON.stringify(j)
    } catch {
      detail = await res.text().catch(() => '')
    }
    throw new Error(detail || `${res.status} ${res.statusText}`)
  }
  const ct = res.headers.get('content-type') || ''
  return (ct.includes('application/json') ? await res.json() : await res.text()) as T
}

export function apiGet<T = unknown>(path: string): Promise<T> {
  return fetch(`${API_BASE}${path}`, { headers: buildHeaders() }).then(handle<T>)
}

export function apiPost<T = unknown>(path: string, body?: unknown): Promise<T> {
  return fetch(`${API_BASE}${path}`, {
    method: 'POST',
    headers: buildHeaders(true),
    body: body !== undefined ? JSON.stringify(body) : undefined,
  }).then(handle<T>)
}

export function apiPatch<T = unknown>(path: string, body?: unknown): Promise<T> {
  return fetch(`${API_BASE}${path}`, {
    method: 'PATCH',
    headers: buildHeaders(true),
    body: body !== undefined ? JSON.stringify(body) : undefined,
  }).then(handle<T>)
}

export function apiDelete<T = unknown>(path: string): Promise<T> {
  return fetch(`${API_BASE}${path}`, { method: 'DELETE', headers: buildHeaders() }).then(handle<T>)
}

export function apiText(path: string): Promise<string> {
  return fetch(`${API_BASE}${path}`, { headers: buildHeaders() }).then((r) => r.text())
}

// multipart upload (browser sets the multipart boundary; don't set Content-Type)
export function apiUpload<T = unknown>(path: string, form: FormData): Promise<T> {
  return fetch(`${API_BASE}${path}`, {
    method: 'POST',
    headers: { Accept: 'application/json', 'X-User-Email': currentEmail() },
    body: form,
  }).then(handle<T>)
}

// Consume a Server-Sent-Events stream from a POST endpoint (with auth header).
export async function streamSSE(path: string, body: unknown, onEvent: (e: any) => void): Promise<void> {
  const res = await fetch(`${API_BASE}${path}`, { method: 'POST', headers: buildHeaders(true), body: JSON.stringify(body) })
  if (!res.ok || !res.body) throw new Error(`stream failed: ${res.status}`)
  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    let idx: number
    while ((idx = buffer.indexOf('\n\n')) >= 0) {
      const chunk = buffer.slice(0, idx)
      buffer = buffer.slice(idx + 2)
      const line = chunk.split('\n').find((l) => l.startsWith('data:'))
      if (line) {
        try { onEvent(JSON.parse(line.slice(5).trim())) } catch { /* ignore */ }
      }
    }
  }
}
