export const THEME_MODES = ['auto', 'light', 'dark'] as const
export const LIGHT_PALETTES = ['beige', 'cool', 'peach'] as const

export type ThemeMode = (typeof THEME_MODES)[number]
export type LightPalette = (typeof LIGHT_PALETTES)[number]

export interface Theme {
  mode: ThemeMode
  lightPalette: LightPalette
}

const MODE_KEY = 'theme.mode'
const LIGHT_PALETTE_KEY = 'theme.lightPalette'
const SYSTEM_DARK = '(prefers-color-scheme: dark)'

function readChoice<T extends string>(key: string, choices: readonly [T, ...T[]]): T {
  const saved = localStorage.getItem(key)
  return choices.find((choice) => choice === saved) ?? choices[0]
}

export function loadTheme(): Theme {
  return {
    mode: readChoice(MODE_KEY, THEME_MODES),
    lightPalette: readChoice(LIGHT_PALETTE_KEY, LIGHT_PALETTES),
  }
}

export function applyTheme({ mode, lightPalette }: Theme): void {
  const isDark = mode === 'dark' || (mode === 'auto' && window.matchMedia(SYSTEM_DARK).matches)
  document.documentElement.dataset.palette = isDark ? 'dark' : lightPalette
}

export function saveTheme(theme: Theme): void {
  localStorage.setItem(MODE_KEY, theme.mode)
  localStorage.setItem(LIGHT_PALETTE_KEY, theme.lightPalette)
  applyTheme(theme)
}

export function startTheme(): void {
  applyTheme(loadTheme())
  window.matchMedia(SYSTEM_DARK).addEventListener('change', () => applyTheme(loadTheme()))
}
