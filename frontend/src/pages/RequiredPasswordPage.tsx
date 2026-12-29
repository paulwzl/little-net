import { PasswordForm } from '../components/PasswordForm'

interface RequiredPasswordPageProps {
  username: string
  logOutError: string
  onChanged: () => void
  onLogOut: () => void
}

export function RequiredPasswordPage({
  username,
  logOutError,
  onChanged,
  onLogOut,
}: RequiredPasswordPageProps) {
  return (
    <main className="entry-page">
      <div className="card">
        <h1>設定新密碼</h1>
        <p className="hint">目前使用的是臨時密碼，請先修改才能繼續。</p>
        <PasswordForm username={username} currentPasswordLabel="臨時密碼" onChanged={onChanged} />
        <p className="form-error" role="alert">
          {logOutError}
        </p>
        <button type="button" className="button form-submit" onClick={onLogOut}>
          登出
        </button>
      </div>
    </main>
  )
}
