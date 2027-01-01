const API_BASE = '/api/v1'

interface ErrorBody {
  code: string
  message: string
}

export class ApiError extends Error {
  readonly code: string

  constructor(code: string, message: string) {
    super(message)
    this.name = 'ApiError'
    this.code = code
  }
}

let csrfToken = ''
let sessionEndedListener: (() => void) | undefined

export function setCsrfToken(token: string) {
  csrfToken = token
}

/** 登入逾時或在其他裝置被登出時通知，回傳取消通知的函式。 */
export function onSessionEnded(listener: () => void): () => void {
  sessionEndedListener = listener
  return () => {
    sessionEndedListener = undefined
  }
}

type Method = 'GET' | 'POST' | 'PATCH' | 'DELETE'

export async function request(path: string, method: Method, body?: object) {
  const response = await send(path, method, body)
  if (response.ok) return response

  const error = await readError(response)
  if (error.code === 'not_logged_in') sessionEndedListener?.()
  throw error
}

async function send(path: string, method: string, body?: object): Promise<Response> {
  const headers: Record<string, string> = {}
  if (body) headers['Content-Type'] = 'application/json'
  if (method !== 'GET') headers['X-CSRF-Token'] = csrfToken
  try {
    return await fetch(API_BASE + path, { method, headers, body: body && JSON.stringify(body) })
  } catch {
    throw new ApiError('network_error', '無法連線，請確認網路後再試')
  }
}

async function readError(response: Response): Promise<ApiError> {
  const body: unknown = await response.json().catch(() => null)
  return isErrorBody(body)
    ? new ApiError(body.code, body.message)
    : new ApiError('server_error', '系統發生錯誤，請稍後再試')
}

function isErrorBody(body: unknown): body is ErrorBody {
  return (
    typeof body === 'object' &&
    body !== null &&
    'code' in body &&
    typeof body.code === 'string' &&
    'message' in body &&
    typeof body.message === 'string'
  )
}
