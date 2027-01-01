import { request } from './client'

export interface UserSession {
  id: number
  display_name: string
  username: string
  device_label: string | null
  ip_address: string | null
  created_at: string
  last_seen_at: string
  is_current: boolean
}

export async function listSessions(page: number): Promise<{ items: UserSession[]; total: number }> {
  const response = await request(`/user-sessions?page=${page}`, 'GET')
  return (await response.json()) as { items: UserSession[]; total: number }
}

export async function endSession(id: number): Promise<void> {
  await request(`/user-sessions/${id}`, 'DELETE')
}
