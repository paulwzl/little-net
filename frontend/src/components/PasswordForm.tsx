import { type FormEvent, useState } from 'react'
import { changePassword } from '../api/auth'
import { ApiError } from '../api/client'
import { PasswordField } from './PasswordField'
import './PasswordForm.css'

const PASSWORD_MIN_LENGTH = 15

interface PasswordFormProps {
  username: string
  currentPasswordLabel: string
  onChanged?: () => void
}

export function PasswordForm({ username, currentPasswordLabel, onChanged }: PasswordFormProps) {
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [repeatedPassword, setRepeatedPassword] = useState('')
  const [errorMessage, setErrorMessage] = useState('')
  const [changed, setChanged] = useState(false)
  const [submitting, setSubmitting] = useState(false)

  const rules = [
    {
      label: `至少 ${PASSWORD_MIN_LENGTH} 個字`,
      met: [...newPassword].length >= PASSWORD_MIN_LENGTH,
    },
    {
      label: '不可包含帳號',
      met: newPassword !== '' && !newPassword.toLowerCase().includes(username.toLowerCase()),
    },
    { label: '兩次輸入相同', met: newPassword !== '' && newPassword === repeatedPassword },
  ]
  const ready = currentPassword !== '' && rules.every((rule) => rule.met)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setErrorMessage('')
    setChanged(false)
    setSubmitting(true)
    try {
      await changePassword(currentPassword, newPassword)
      setCurrentPassword('')
      setNewPassword('')
      setRepeatedPassword('')
      setChanged(true)
      onChanged?.()
    } catch (error) {
      if (!(error instanceof ApiError)) throw error
      setErrorMessage(error.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <form onSubmit={submit}>
      <PasswordField
        label={currentPasswordLabel}
        value={currentPassword}
        autoComplete="current-password"
        onChange={setCurrentPassword}
      />
      <PasswordField
        label="新密碼"
        value={newPassword}
        autoComplete="new-password"
        onChange={setNewPassword}
      />
      <PasswordField
        label="再輸入一次新密碼"
        value={repeatedPassword}
        autoComplete="new-password"
        onChange={setRepeatedPassword}
      />
      <ul className="password-rules">
        {rules.map((rule) => (
          <li key={rule.label} className={rule.met ? 'password-rule-met' : undefined}>
            <span aria-hidden="true">{rule.met ? '✓' : '○'}</span> {rule.label}
            <span className="visually-hidden">{rule.met ? '（符合）' : '（尚未符合）'}</span>
          </li>
        ))}
      </ul>
      <p className="hint">可以使用好記的一句話當密碼，不強制大小寫或符號。</p>
      <p className="form-error" role="alert">
        {errorMessage}
      </p>
      <button
        type="submit"
        className="button button-primary form-submit"
        disabled={!ready || submitting}
      >
        儲存新密碼
      </button>
      <p className="hint" role="status">
        {changed && '密碼已修改，其他裝置已登出。'}
      </p>
    </form>
  )
}
