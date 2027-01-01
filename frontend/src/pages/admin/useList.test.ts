import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { ApiError } from '../../api/client'
import { useList } from './useList'

type Load = Parameters<typeof useList<string>>[0]

beforeEach(() => vi.useFakeTimers())

afterEach(() => {
  cleanup()
  vi.useRealTimers()
})

const listOf = (item: string) => ({ items: [item], total: 1 })
const wait = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms))

function renderList(load: Load, delayMs = 0) {
  return renderHook((current: Load) => useList(current, delayMs), { initialProps: load })
}

test('較晚回來的舊結果不會蓋過新結果', async () => {
  const slow: Load = () => new Promise((resolve) => setTimeout(() => resolve(listOf('舊')), 500))
  const { result, rerender } = renderList(slow)
  await wait(10)

  rerender(() => Promise.resolve(listOf('新')))
  await wait(1000)

  expect(result.current.items).toEqual(['新'])
})

test('連續輸入時只查詢最後一次', async () => {
  const first = vi.fn<Load>(() => Promise.resolve(listOf('第一次')))
  const last = vi.fn<Load>(() => Promise.resolve(listOf('最後一次')))
  const { result, rerender } = renderList(first, 300)
  await wait(200)

  rerender(last)
  await wait(300)

  expect(first).not.toHaveBeenCalled()
  expect(result.current.items).toEqual(['最後一次'])
})

test('重新載入成功後清除錯誤訊息', async () => {
  const load = vi
    .fn<Load>(() => Promise.resolve(listOf('結果')))
    .mockRejectedValueOnce(new ApiError('unavailable', '無法連線'))
  const { result } = renderList(load)
  await wait(0)
  expect(result.current.errorMessage).toBe('無法連線')

  act(() => result.current.reload())
  await wait(0)

  expect(result.current.errorMessage).toBe('')
  expect(result.current.items).toEqual(['結果'])
})
