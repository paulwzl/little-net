import { ApiError, request, setCsrfToken } from './client'

export interface CurrentUser {
  id: number
  username: string
  display_name: string
  role_code: string
  role_name: string
  permissions: string[]
  must_change_password: boolean
}

export function isAdmin(user: CurrentUser): boolean {
  return user.role_code === 'admin'
}

export async function getCurrentUser(): Promise<CurrentUser | null> {
  try {
    return await readCurrentUser(await request('/auth/me', 'GET'))
  } catch (error) {
    if (error instanceof ApiError && error.code === 'not_logged_in') return null
    throw error
  }
}

export async function logIn(username: string, password: string): Promise<CurrentUser> {
  return readCurrentUser(await request('/auth/login', 'POST', { username, password }))
}

export async function logOut(): Promise<void> {
  await request('/auth/logout', 'POST')
}

export async function changePassword(currentPassword: string, newPassword: string): Promise<void> {
  await request('/auth/change-password', 'POST', {
    current_password: currentPassword,
    new_password: newPassword,
  })
}

async function readCurrentUser(response: Response): Promise<CurrentUser> {
  const { csrf_token, ...user } = (await response.json()) as CurrentUser & { csrf_token: string }
  setCsrfToken(csrf_token)
  return user
}
