import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { App } from '../../App'
import { respondWith, TEST_USER } from '../../testing/fakeBackend'

const ADMIN = { ...TEST_USER, role_code: 'admin', role_name: '系統管理員' }
const OWN_ACCOUNT = {
  id: ADMIN.id,
  username: 'tester',
  display_name: '測試人員',
  role_name: '系統管理員',
  is_active: true,
  status: 'active',
  last_login_at: '2026-12-31T16:30:00Z',
}
const LOCKED_USER = {
  ...OWN_ACCOUNT,
  id: 2,
  username: 'helper',
  display_name: '範例同事',
  status: 'locked',
  last_login_at: null,
}
const USER_LIST = { items: [OWN_ACCOUNT, LOCKED_USER], total: 2 }
const TEMPORARY = 'abcd-efgh-jkmn-pqrs'

const REPLIES: Parameters<typeof respondWith>[0] = {
  'GET /auth/me': [200, ADMIN],
  'GET /users?page=1': [200, USER_LIST],
}

function openPage(path: string, replies: typeof REPLIES = {}) {
  const fetchMock = respondWith({ ...REPLIES, ...replies })
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  )
  return fetchMock
}

const click = (name: string) => fireEvent.click(screen.getByRole('button', { name }))
const clickInDialog = (name: string) =>
  fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name }))
const type = (label: string | RegExp, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } })
const waitForClosedDialog = () => waitFor(() => expect(screen.queryByRole('dialog')).toBeNull())

function calls(fetchMock: ReturnType<typeof respondWith>, method: string) {
  return fetchMock.mock.calls
    .filter(([, options]) => options?.method === method)
    .map(([url, options]) => [url, options?.body])
}

async function editUser(username: string) {
  fireEvent.click(await screen.findByRole('button', { name: `編輯 ${username}` }))
}

beforeEach(() => localStorage.clear())

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('不是系統管理員時看不到後台選單，也不能開啟後台', async () => {
  openPage('/admin/sessions', { 'GET /auth/me': [200, TEST_USER] })

  expect(await screen.findByText('只有系統管理員可以使用後台')).toBeTruthy()
  expect(screen.queryByRole('link', { name: '後台' })).toBeNull()
})

test('使用者清單顯示狀態與系統時區的最後登入時間', async () => {
  openPage('/admin')

  const row = (await screen.findByText('tester')).closest('tr')
  expect(row?.textContent).toMatch(/2027\/01\/01\s00:30/)
  expect(row?.textContent).toContain('啟用')
  const lockedRow = screen.getByText('helper').closest('tr')
  expect(lockedRow?.textContent).toContain('登入鎖定')
  expect(lockedRow?.textContent).toContain('從未登入')
})

test('搜尋與狀態條件會送到後端', async () => {
  openPage('/admin', {
    'GET /users?page=1&search=help&is_active=true': [200, { items: [LOCKED_USER], total: 1 }],
  })
  await screen.findByText('tester')

  type('搜尋姓名或帳號', 'help')
  type('狀態', 'true')

  await waitFor(() => expect(screen.queryByText('tester')).toBeNull())
  expect(screen.getByText('helper')).toBeTruthy()
})

test('超過一頁時可以換頁', async () => {
  openPage('/admin', {
    'GET /users?page=1': [200, { items: [OWN_ACCOUNT], total: 51 }],
    'GET /users?page=2': [200, { items: [LOCKED_USER], total: 51 }],
  })
  await screen.findByText('tester')

  click('下一頁')

  expect(await screen.findByText('helper')).toBeTruthy()
  expect(screen.getByText('第 2 頁，共 2 頁')).toBeTruthy()
})

test('新增使用者後只顯示一次臨時密碼', async () => {
  const fetchMock = openPage('/admin', {
    'POST /users': [201, { user: LOCKED_USER, temporary_password: TEMPORARY }],
  })
  await screen.findByText('tester')
  click('新增使用者')
  type('姓名', '範例同事')
  type(/^帳號/, 'helper')
  clickInDialog('儲存')

  expect(await screen.findByText(TEMPORARY)).toBeTruthy()
  expect(calls(fetchMock, 'POST')).toEqual([
    ['/api/v1/users', '{"username":"helper","display_name":"範例同事"}'],
  ])
  fireEvent.keyDown(screen.getByRole('dialog'), { key: 'Escape' })
  expect(screen.getByText(TEMPORARY)).toBeTruthy()

  clickInDialog('我已記下')
  await waitForClosedDialog()
  expect(screen.queryByText(TEMPORARY)).toBeNull()
})

test('帳號重複時顯示原因並保留輸入內容', async () => {
  openPage('/admin', {
    'POST /users': [409, { code: 'username_duplicated', message: '帳號 helper 已經有人使用' }],
  })
  await screen.findByText('tester')
  click('新增使用者')
  type('姓名', '範例同事')
  type(/^帳號/, 'helper')
  clickInDialog('儲存')

  expect(await screen.findByText('帳號 helper 已經有人使用')).toBeTruthy()
  expect(screen.getByLabelText<HTMLInputElement>('姓名').value).toBe('範例同事')
})

test('修改自己的姓名後，畫面上的姓名一併更新', async () => {
  openPage('/admin', { 'PATCH /users/1': [200, OWN_ACCOUNT] })
  await editUser('tester')
  expect(screen.queryByRole('button', { name: '停用帳號' })).toBeNull()
  expect(screen.queryByRole('button', { name: '重設密碼' })).toBeNull()

  type('姓名', ' 新的姓名 ')
  clickInDialog('儲存')

  await waitForClosedDialog()
  expect(screen.getByText('新的姓名')).toBeTruthy()
})

test.each([
  { button: '停用帳號', method: 'PATCH', path: '/users/2', body: '{"is_active":false}' },
  { button: '解除鎖定', method: 'POST', path: '/users/2/unlock', body: undefined },
])('$button 須先確認才送出', async ({ button, method, path, body }) => {
  const fetchMock = openPage('/admin', { [`${method} ${path}`]: [204] })
  await editUser('helper')
  clickInDialog(button)
  expect(calls(fetchMock, method)).toEqual([])

  clickInDialog(button)

  await waitForClosedDialog()
  expect(calls(fetchMock, method)).toEqual([[`/api/v1${path}`, body]])
})

test('已停用的使用者可以重新啟用', async () => {
  const disabledUser = { ...LOCKED_USER, is_active: false, status: 'disabled' }
  const fetchMock = openPage('/admin', {
    'GET /users?page=1': [200, { items: [disabledUser], total: 1 }],
    'PATCH /users/2': [200, LOCKED_USER],
  })
  await editUser('helper')
  clickInDialog('重新啟用')
  clickInDialog('重新啟用')

  await waitForClosedDialog()
  expect(calls(fetchMock, 'PATCH')).toEqual([['/api/v1/users/2', '{"is_active":true}']])
})

test('重設密碼後顯示臨時密碼，失敗時顯示原因', async () => {
  const fetchMock = openPage('/admin', {
    'POST /users/2/reset-password': [404, { code: 'user_not_found', message: '找不到這位使用者' }],
  })
  await editUser('helper')
  clickInDialog('重設密碼')
  clickInDialog('重設密碼')
  expect(await screen.findByText('找不到這位使用者')).toBeTruthy()

  fetchMock.mockImplementationOnce(() =>
    Promise.resolve(
      new Response(JSON.stringify({ user: LOCKED_USER, temporary_password: TEMPORARY })),
    ),
  )
  clickInDialog('重設密碼')

  expect(await screen.findByText(TEMPORARY)).toBeTruthy()
})

test('可以強制登出其他裝置，但不能登出目前裝置', async () => {
  const session = {
    id: 7,
    username: 'tester',
    display_name: '測試人員',
    device_label: 'Mozilla/5.0 (Windows NT 10.0) Chrome/140.0 Safari/537.36',
    ip_address: '192.0.2.10',
    created_at: '2026-12-31T15:00:00Z',
    last_seen_at: '2026-12-31T16:00:00Z',
    is_current: true,
  }
  const lost = { ...session, id: 8, username: 'helper', is_current: false }
  const replies: typeof REPLIES = {
    ...REPLIES,
    'GET /user-sessions?page=1': [200, { items: [session, lost], total: 2 }],
    'DELETE /user-sessions/8': [204],
  }
  const fetchMock = respondWith(replies)
  render(
    <MemoryRouter initialEntries={['/admin/sessions']}>
      <App />
    </MemoryRouter>,
  )
  expect(await screen.findByText('目前裝置')).toBeTruthy()
  expect(screen.getAllByRole('button', { name: /^強制登出/ })).toHaveLength(1)

  click('強制登出 helper 的 Windows・Chrome')
  replies['GET /user-sessions?page=1'] = [200, { items: [session], total: 1 }]
  clickInDialog('強制登出')

  await waitForClosedDialog()
  await waitFor(() => expect(screen.queryByRole('button', { name: /^強制登出/ })).toBeNull())
  expect(calls(fetchMock, 'DELETE')).toEqual([['/api/v1/user-sessions/8', undefined]])
})
