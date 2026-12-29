import { type FormEvent, useState } from 'react'
import { type CurrentUser, logIn } from '../api/auth'
import { ApiError } from '../api/client'
import { PasswordField } from '../components/PasswordField'

interface LoginPageProps {
  notice: string
  onLoggedIn: (user: CurrentUser) => void
}

export function LoginPage({ notice, onLoggedIn }: LoginPageProps) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [errorMessage, setErrorMessage] = useState('')
  const [submitting, setSubmitting] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setErrorMessage('')
    setSubmitting(true)
    try {
      onLoggedIn(await logIn(username, password))
    } catch (error) {
      if (!(error instanceof ApiError)) throw error
      setErrorMessage(error.message)
      setSubmitting(false)
    }
  }

  return (
    <main className="entry-page">
      <form className="card" onSubmit={submit}>
        <h1>出貨排程系統</h1>
        {notice && (
          <p className="hint" role="status">
            {notice}
          </p>
        )}
        <div className="field">
          <label htmlFor="username">帳號</label>
          <input
            id="username"
            value={username}
            autoComplete="username"
            autoCapitalize="none"
            spellCheck={false}
            maxLength={100}
            required
            onChange={(event) => setUsername(event.target.value)}
          />
        </div>
        <PasswordField
          label="密碼"
          value={password}
          autoComplete="current-password"
          onChange={setPassword}
        />
        <p className="form-error" role="alert">
          {errorMessage}
        </p>
        <button type="submit" className="button button-primary form-submit" disabled={submitting}>
          登入
        </button>
        <p className="hint">忘記密碼請聯絡系統管理員重設。</p>
      </form>
    </main>
  )
}
