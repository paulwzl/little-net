import { vi } from 'vitest'

type Reply = [status: number, body?: object]

export const TEST_USER = {
  id: 1,
  username: 'tester',
  display_name: '測試人員',
  role_code: 'warehouse',
  role_name: '倉管',
  permissions: [],
  must_change_password: false,
  csrf_token: 'csrf-from-server',
}

export const NOT_LOGGED_IN: Reply = [401, { code: 'not_logged_in', message: '尚未登入' }]

/** 依「方法 路徑」指定後端的回應；測試中修改 replies，下一次呼叫就使用新的回應。 */
export function respondWith(replies: Record<string, Reply>) {
  const fetchMock = vi.fn((url: string, options?: RequestInit) => {
    const name = `${options?.method ?? 'GET'} ${url.replace('/api/v1', '')}`
    const reply = replies[name]
    if (!reply) return Promise.reject(new TypeError(`沒有設定 ${name} 的回應`))
    const [status, body] = reply
    return Promise.resolve(new Response(body ? JSON.stringify(body) : null, { status }))
  })
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}
