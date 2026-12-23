import { useAuthStore } from '@/app/store'

const BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1'

export class ApiError extends Error {
  code: string
  status: number
  constructor(code: string, message: string, status: number) {
    super(message)
    this.code = code
    this.status = status
  }
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = useAuthStore.getState().token
  const headers = new Headers(init.headers)

  if (!(init.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }
  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }

  const res = await fetch(`${BASE_URL}${path}`, { ...init, headers })

  if (res.status === 204) {
    return undefined as T
  }

  const payload = await res.json().catch(() => ({}))
  if (!res.ok) {
    if (res.status === 401) {
      useAuthStore.getState().logout()
    }
    const err = payload?.error
    throw new ApiError(
      err?.code || 'REQUEST_FAILED',
      err?.message || `Request failed (${res.status})`,
      res.status,
    )
  }

  return payload as T
}
