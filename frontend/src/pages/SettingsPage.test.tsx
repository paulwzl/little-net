import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, test } from 'vitest'
import { SettingsPage } from './SettingsPage'

const palette = () => document.documentElement.dataset.palette
const click = (name: string) => fireEvent.click(screen.getByRole('button', { name }))
const isPressed = (name: string) =>
  screen.getByRole('button', { name }).getAttribute('aria-pressed') === 'true'

beforeEach(() => localStorage.clear())
afterEach(cleanup)

test('選擇後立刻套用，重新開啟仍保留', () => {
  render(<SettingsPage username="tester" />)
  click('淺色')
  click('蜜桃')
  expect(palette()).toBe('peach')

  cleanup()
  render(<SettingsPage username="tester" />)

  expect(isPressed('淺色')).toBe(true)
  expect(isPressed('蜜桃')).toBe(true)
})

test('深色時選擇淺色配色，切回淺色才套用', () => {
  render(<SettingsPage username="tester" />)
  click('深色')
  click('冷灰')
  expect(palette()).toBe('dark')

  click('淺色')

  expect(palette()).toBe('cool')
})
