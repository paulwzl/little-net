import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { HomePage } from './HomePage'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('後端正常時顯示正常', async () => {
  const fetchMock = vi.fn().mockResolvedValue(new Response('{"status":"ok"}', { status: 200 }))
  vi.stubGlobal('fetch', fetchMock)

  render(<HomePage />)

  expect(await screen.findByText('系統狀態：正常')).toBeTruthy()
  expect(fetchMock).toHaveBeenCalledWith('/api/v1/health')
})

test('資料庫無法使用時顯示無法連線', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn().mockResolvedValue(new Response('{"status":"error"}', { status: 503 })),
  )

  render(<HomePage />)

  expect(await screen.findByText(/無法連線/)).toBeTruthy()
})

test('後端沒有啟動時顯示無法連線', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))

  render(<HomePage />)

  expect(await screen.findByText(/無法連線/)).toBeTruthy()
})
