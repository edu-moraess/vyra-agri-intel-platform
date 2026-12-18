export class ApiError extends Error {
  status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export async function requestJson<T>(
  path: string,
  signal?: AbortSignal,
): Promise<T> {
  const response = await fetch(path, {
    method: 'GET',
    headers: { Accept: 'application/json' },
    signal,
  })

  let body: unknown
  try {
    body = await response.json()
  } catch {
    if (!response.ok) {
      throw new ApiError(`API request failed with status ${response.status}`, response.status)
    }
    throw new ApiError('API returned an invalid JSON response.', response.status)
  }

  if (!response.ok) {
    const payload = body as {
      detail?: string | { message?: string }
      message?: string
    }
    const detail = payload?.detail
    const message =
      (typeof detail === 'object' ? detail?.message : detail) ||
      payload?.message ||
      'API request failed.'
    throw new ApiError(String(message), response.status)
  }

  return body as T
}
