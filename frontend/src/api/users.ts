import { request } from './client'

export type UserStatus =
  'active' | 'disabled' | 'locked' | 'password_change_required' | 'temporary_password_expired'

export interface User {
  id: number
  username: string
  display_name: string
  role_name: string
  is_active: boolean
  status: UserStatus
  last_login_at: string | null
}

export interface UserFilters {
  search: string
  isActive: '' | 'true' | 'false'
  page: number
}

export interface NewTemporaryPassword {
  user: User
  temporary_password: string
}

export async function listUsers(filters: UserFilters): Promise<{ items: User[]; total: number }> {
  const query = new URLSearchParams({ page: String(filters.page) })
  if (filters.search) query.set('search', filters.search)
  if (filters.isActive) query.set('is_active', filters.isActive)
  const response = await request(`/users?${query}`, 'GET')
  return (await response.json()) as { items: User[]; total: number }
}

export async function createUser(
  username: string,
  displayName: string,
): Promise<NewTemporaryPassword> {
  const response = await request('/users', 'POST', { username, display_name: displayName })
  return (await response.json()) as NewTemporaryPassword
}

export async function updateUser(
  id: number,
  changes: { display_name?: string; is_active?: boolean },
): Promise<void> {
  await request(`/users/${id}`, 'PATCH', changes)
}

export async function resetPassword(id: number): Promise<NewTemporaryPassword> {
  const response = await request(`/users/${id}/reset-password`, 'POST')
  return (await response.json()) as NewTemporaryPassword
}

export async function unlockUser(id: number): Promise<void> {
  await request(`/users/${id}/unlock`, 'POST')
}
