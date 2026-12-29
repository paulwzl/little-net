import { useState } from 'react'
import { PasswordForm } from '../components/PasswordForm'
import {
  LIGHT_PALETTES,
  type LightPalette,
  loadTheme,
  saveTheme,
  type Theme,
  THEME_MODES,
  type ThemeMode,
} from '../theme'
import './SettingsPage.css'

const MODE_LABELS: Record<ThemeMode, string> = { auto: '自動', light: '淺色', dark: '深色' }

const PALETTE_LABELS: Record<LightPalette, { name: string; swatch: string }> = {
  beige: { name: '米灰', swatch: '#f6f5f2' },
  cool: { name: '冷灰', swatch: '#e3f2fd' },
  peach: { name: '蜜桃', swatch: '#fa9a85' },
}

interface SettingsPageProps {
  username: string
}

export function SettingsPage({ username }: SettingsPageProps) {
  const [theme, setTheme] = useState(loadTheme)

  function changeTheme(change: Partial<Theme>) {
    const nextTheme = { ...theme, ...change }
    saveTheme(nextTheme)
    setTheme(nextTheme)
  }

  return (
    <>
      <section className="card">
        <h2>外觀</h2>
        <fieldset className="appearance-row">
          <legend>模式</legend>
          {THEME_MODES.map((mode) => (
            <button
              key={mode}
              type="button"
              className={mode === theme.mode ? 'button button-primary' : 'button'}
              aria-pressed={mode === theme.mode}
              onClick={() => changeTheme({ mode })}
            >
              {MODE_LABELS[mode]}
            </button>
          ))}
        </fieldset>
        <fieldset className="appearance-row">
          <legend>淺色配色</legend>
          {LIGHT_PALETTES.map((lightPalette) => {
            const selected = lightPalette === theme.lightPalette
            const { name, swatch } = PALETTE_LABELS[lightPalette]
            return (
              <button
                key={lightPalette}
                type="button"
                className={selected ? 'button palette-selected' : 'button'}
                aria-pressed={selected}
                onClick={() => changeTheme({ lightPalette })}
              >
                <span
                  className="palette-swatch"
                  style={{ background: swatch }}
                  aria-hidden="true"
                />
                {name}
                {selected && (
                  <span className="palette-check" aria-hidden="true">
                    ✓
                  </span>
                )}
              </button>
            )
          })}
        </fieldset>
        <p className="hint">選了立刻套用，只記在這台裝置。淺色配色只在淺色時套用，深色只有一種。</p>
      </section>
      <section className="card settings-password">
        <h2>修改密碼</h2>
        <PasswordForm username={username} currentPasswordLabel="目前的密碼" />
      </section>
    </>
  )
}
