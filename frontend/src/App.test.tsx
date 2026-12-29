import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { App } from './App'
import { respondWith, TEST_USER } from './testing/fakeBackend'

function renderAt(path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  )
}

const menuButton = () => screen.getByRole('button', { name: '選單' })
const waitForMenu = () => screen.findByRole('button', { name: '選單' })

beforeEach(() => {
  localStorage.clear()
  respondWith({ 'GET /auth/me': [200, TEST_USER], 'GET /health': [200, { status: 'ok' }] })
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('首頁顯示系統狀態', async () => {
  renderAt('/')

  expect(await screen.findByText('系統狀態：正常')).toBeTruthy()
})

test('點選選單後切換頁面，並標示目前頁面', async () => {
  renderAt('/calendar')
  await waitForMenu()

  fireEvent.click(screen.getByRole('link', { name: '設定' }))

  expect(screen.getByRole('heading', { name: '外觀' })).toBeTruthy()
  expect(screen.getByRole('link', { name: '設定' }).getAttribute('aria-current')).toBe('page')
  expect(screen.getByRole('link', { name: '行事曆' }).getAttribute('aria-current')).toBeNull()
})

test('尚未開發的頁面與不存在的網址顯示不同說明', async () => {
  renderAt('/parts')
  expect(await screen.findByText('「料號維護」尚未完成')).toBeTruthy()

  cleanup()
  renderAt('/no-such-page')
  expect(await screen.findByText('找不到這一頁')).toBeTruthy()
})

test('開啟選單後焦點移到目前頁面，點選頁面後關閉', async () => {
  renderAt('/parts')
  await waitForMenu()

  fireEvent.click(menuButton())
  expect(menuButton().getAttribute('aria-expanded')).toBe('true')
  expect(document.activeElement).toBe(screen.getByRole('link', { name: '料號維護' }))

  fireEvent.click(screen.getByRole('link', { name: '設定' }))
  expect(menuButton().getAttribute('aria-expanded')).toBe('false')
})

test('按 Esc 關閉選單，焦點回到選單按鈕', async () => {
  renderAt('/parts')
  await waitForMenu()
  fireEvent.click(menuButton())

  fireEvent.keyDown(document, { key: 'Escape' })

  expect(menuButton().getAttribute('aria-expanded')).toBe('false')
  expect(document.activeElement).toBe(menuButton())
})
