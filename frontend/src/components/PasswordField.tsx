import { useId, useState } from 'react'

interface PasswordFieldProps {
  label: string
  value: string
  autoComplete: 'current-password' | 'new-password'
  onChange: (value: string) => void
}

export function PasswordField({ label, value, autoComplete, onChange }: PasswordFieldProps) {
  const inputId = useId()
  const [visible, setVisible] = useState(false)

  return (
    <div className="field">
      <label htmlFor={inputId}>{label}</label>
      <div className="field-row">
        <input
          id={inputId}
          type={visible ? 'text' : 'password'}
          value={value}
          autoComplete={autoComplete}
          autoCapitalize="none"
          spellCheck={false}
          required
          onChange={(event) => onChange(event.target.value)}
        />
        <button
          type="button"
          className="button"
          aria-label={`顯示${label}`}
          aria-pressed={visible}
          onClick={() => setVisible(!visible)}
        >
          {visible ? '隱藏' : '顯示'}
        </button>
      </div>
    </div>
  )
}
