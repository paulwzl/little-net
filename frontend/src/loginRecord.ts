const LOGIN_RECORD_KEY = 'login.active'

export function hasLoginRecord(): boolean {
  return localStorage.getItem(LOGIN_RECORD_KEY) !== null
}

export function saveLoginRecord(): void {
  localStorage.setItem(LOGIN_RECORD_KEY, 'true')
}

export function clearLoginRecord(): void {
  localStorage.removeItem(LOGIN_RECORD_KEY)
}
