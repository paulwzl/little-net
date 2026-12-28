import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { loadTheme, startTheme } from './theme'

const palette = () => document.documentElement.dataset.palette

function stubSystemDark(matches: boolean) {
  const system = Object.assign(new EventTarget(), { matches })
  vi.stubGlobal('matchMedia', () => system)
  return system
}

beforeEach(() => localStorage.clear())
afterEach(() => vi.unstubAllGlobals())

test('預設為自動模式與米灰', () => {
  stubSystemDark(false)

  startTheme()

  expect(loadTheme()).toEqual({ mode: 'auto', lightPalette: 'beige' })
  expect(palette()).toBe('beige')
})

test('自動模式跟著系統切換深色與淺色', () => {
  const system = stubSystemDark(true)
  startTheme()
  expect(palette()).toBe('dark')

  system.matches = false
  system.dispatchEvent(new Event('change'))

  expect(palette()).toBe('beige')
})

test('儲存的內容不是有效選項時使用預設值', () => {
  localStorage.setItem('theme.mode', 'unknown')
  localStorage.setItem('theme.lightPalette', 'unknown')

  expect(loadTheme()).toEqual({ mode: 'auto', lightPalette: 'beige' })
})
