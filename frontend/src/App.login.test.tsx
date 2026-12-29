import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { App } from './App'
import { NOT_LOGGED_IN, respondWith, TEST_USER } from './testing/fakeBackend'

const NEW_PHRASE = '秋天出貨順利-another-phrase'

function renderAt(path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  )
}

const type = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
const click = (name: string) => fireEvent.click(screen.getByRole('button', { name }))
const isDisabled = (name: string) =>
  screen.getByRole<HTMLButtonElement>('button', { name }).disabled

async function submitLogin() {
  await screen.findByLabelText('帳號')
  type('帳號', 'tester')
  type('密碼', 'entered-phrase')
  click('登入')
}

function fillPasswordForm(currentLabel: string, newPassword = NEW_PHRASE) {
  type(currentLabel, 'entered-phrase')
  type('新密碼', newPassword)
  type('再輸入一次新密碼', newPassword)
}

beforeEach(() => localStorage.clear())

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('沒有登入時只看得到登入頁，登入後回到原本要看的頁面', async () => {
  const fetchMock = respondWith({
    'GET /auth/me': NOT_LOGGED_IN,
    'POST /auth/login': [200, TEST_USER],
  })
  renderAt('/parts')
  await screen.findByLabelText('帳號')
  expect(screen.queryByText('「料號維護」尚未完成')).toBeNull()

  await submitLogin()

  expect(await screen.findByText('「料號維護」尚未完成')).toBeTruthy()
  expect(screen.getByText('測試人員')).toBeTruthy()
  expect(fetchMock.mock.lastCall?.[1]?.body).toBe(
    '{"username":"tester","password":"entered-phrase"}',
  )
})

test('登入失敗時顯示後端的說明，可以再試一次', async () => {
  respondWith({
    'GET /auth/me': NOT_LOGGED_IN,
    'POST /auth/login': [429, { code: 'account_locked', message: '請於 15 分鐘後再試' }],
  })
  renderAt('/')

  await submitLogin()

  expect(await screen.findByText('請於 15 分鐘後再試')).toBeTruthy()
  expect(isDisabled('登入')).toBe(false)
})

test('後端回應不是預期格式時，顯示一般說明', async () => {
  respondWith({ 'GET /auth/me': NOT_LOGGED_IN, 'POST /auth/login': [502] })
  renderAt('/')

  await submitLogin()

  expect(await screen.findByText('系統發生錯誤，請稍後再試')).toBeTruthy()
})

test('無法連線時不顯示登入頁，改為提示重新載入', async () => {
  respondWith({})
  renderAt('/')

  expect(await screen.findByText('無法連線，請確認網路後再試')).toBeTruthy()
  expect(screen.getByRole('button', { name: '重新載入' })).toBeTruthy()
  expect(screen.queryByLabelText('帳號')).toBeNull()
})

test('密碼預設隱藏，可以切換顯示', async () => {
  respondWith({ 'GET /auth/me': NOT_LOGGED_IN })
  renderAt('/')
  const input = await screen.findByLabelText<HTMLInputElement>('密碼')
  expect(input.type).toBe('password')

  click('顯示密碼')

  expect(input.type).toBe('text')
})

test('逾時後重新開啟網頁，說明需要重新登入的原因', async () => {
  respondWith({ 'GET /auth/me': [200, TEST_USER] })
  renderAt('/parts')
  await screen.findByText('測試人員')
  cleanup()

  respondWith({ 'GET /auth/me': NOT_LOGGED_IN })
  renderAt('/parts')

  expect(await screen.findByText('登入已逾時或已被登出，請重新登入。')).toBeTruthy()
})

test('沒有登入過，或自行登出後重新開啟網頁，不顯示逾時', async () => {
  respondWith({ 'GET /auth/me': NOT_LOGGED_IN })
  renderAt('/')
  await screen.findByLabelText('帳號')
  expect(screen.queryByText(/登入已逾時/)).toBeNull()
  cleanup()

  respondWith({ 'GET /auth/me': [200, TEST_USER], 'POST /auth/logout': [204] })
  renderAt('/')
  await screen.findByText('測試人員')
  click('登出')
  await screen.findByText('已登出。')
  cleanup()

  respondWith({ 'GET /auth/me': NOT_LOGGED_IN })
  renderAt('/')
  await screen.findByLabelText('帳號')
  expect(screen.queryByText(/登入已逾時/)).toBeNull()
})

test('等待後端回應時，不能重複送出', async () => {
  const fetchMock = respondWith({ 'GET /auth/me': NOT_LOGGED_IN })
  renderAt('/')
  await screen.findByLabelText('帳號')
  fetchMock.mockReturnValue(new Promise(() => {}))
  await submitLogin()
  expect(isDisabled('登入')).toBe(true)
  cleanup()

  const settingsFetchMock = respondWith({ 'GET /auth/me': [200, TEST_USER] })
  renderAt('/settings')
  await screen.findByText('測試人員')
  settingsFetchMock.mockReturnValue(new Promise(() => {}))
  fillPasswordForm('目前的密碼')
  click('儲存新密碼')
  expect(isDisabled('儲存新密碼')).toBe(true)
})

test('登出時帶上 CSRF 權杖，並回到登入頁', async () => {
  const fetchMock = respondWith({ 'GET /auth/me': [200, TEST_USER], 'POST /auth/logout': [204] })
  renderAt('/parts')
  await screen.findByText('測試人員')

  click('登出')

  expect(await screen.findByText('已登出。')).toBeTruthy()
  expect(fetchMock.mock.lastCall?.[1]?.headers).toEqual({ 'X-CSRF-Token': 'csrf-from-server' })
})

test('登出失敗時說明尚未登出，不離開頁面', async () => {
  respondWith({ 'GET /auth/me': [200, TEST_USER] })
  renderAt('/parts')
  await screen.findByText('測試人員')
  click('選單')

  click('登出')

  expect(screen.getByRole('button', { name: '選單' }).getAttribute('aria-expanded')).toBe('false')
  expect(await screen.findByText('尚未登出：無法連線，請確認網路後再試')).toBeTruthy()
  expect(screen.getByText('「料號維護」尚未完成')).toBeTruthy()

  fireEvent.click(screen.getByRole('link', { name: '客戶維護' }))
  expect(screen.queryByText(/尚未登出/)).toBeNull()
})

test('登入逾時後操作，回到登入頁並說明原因', async () => {
  respondWith({ 'GET /auth/me': [200, TEST_USER], 'POST /auth/change-password': NOT_LOGGED_IN })
  renderAt('/settings')
  await screen.findByText('測試人員')

  fillPasswordForm('目前的密碼')
  click('儲存新密碼')

  expect(await screen.findByText('登入已逾時或已被登出，請重新登入。')).toBeTruthy()
  expect(screen.getByLabelText('帳號')).toBeTruthy()
})

test('使用臨時密碼時，修改前看不到其他頁面', async () => {
  const fetchMock = respondWith({
    'GET /auth/me': [200, { ...TEST_USER, must_change_password: true }],
    'POST /auth/change-password': [204],
  })
  renderAt('/parts')
  expect(await screen.findByText('設定新密碼')).toBeTruthy()
  expect(screen.queryByText('「料號維護」尚未完成')).toBeNull()

  fillPasswordForm('臨時密碼')
  click('儲存新密碼')

  expect(await screen.findByText('「料號維護」尚未完成')).toBeTruthy()
  expect(fetchMock.mock.lastCall?.[1]?.body).toBe(
    JSON.stringify({ current_password: 'entered-phrase', new_password: NEW_PHRASE }),
  )
})

test('在設定頁修改密碼後清空欄位並說明結果', async () => {
  respondWith({ 'GET /auth/me': [200, TEST_USER], 'POST /auth/change-password': [204] })
  renderAt('/settings')
  await screen.findByText('測試人員')

  fillPasswordForm('目前的密碼')
  click('儲存新密碼')

  expect(await screen.findByText('密碼已修改，其他裝置已登出。')).toBeTruthy()
  expect(screen.getByLabelText<HTMLInputElement>('新密碼').value).toBe('')
})

test('目前的密碼錯誤時顯示後端的說明', async () => {
  respondWith({
    'GET /auth/me': [200, TEST_USER],
    'POST /auth/change-password': [
      422,
      { code: 'current_password_incorrect', message: '目前的密碼不正確' },
    ],
  })
  renderAt('/settings')
  await screen.findByText('測試人員')

  fillPasswordForm('目前的密碼')
  click('儲存新密碼')

  expect(await screen.findByText('目前的密碼不正確')).toBeTruthy()
})

test.each([
  ['14 個字', '一二三四五六七八九十甲乙丙丁', true],
  ['15 個字', '一二三四五六七八九十甲乙丙丁戊', false],
  ['包含帳號', 'my-TESTER-phrase-2026', true],
])('新密碼為%s時，儲存按鈕是否停用', async (_name, newPassword, disabled) => {
  respondWith({ 'GET /auth/me': [200, TEST_USER] })
  renderAt('/settings')
  await screen.findByText('測試人員')

  fillPasswordForm('目前的密碼', newPassword)

  expect(isDisabled('儲存新密碼')).toBe(disabled)
})

test('兩次輸入不同時不能儲存', async () => {
  respondWith({ 'GET /auth/me': [200, TEST_USER] })
  renderAt('/settings')
  await screen.findByText('測試人員')

  fillPasswordForm('目前的密碼')
  type('再輸入一次新密碼', `${NEW_PHRASE}!`)

  expect(isDisabled('儲存新密碼')).toBe(true)
})
