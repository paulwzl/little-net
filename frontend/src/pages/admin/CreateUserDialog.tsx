import { type FormEvent, useState } from 'react'
import { ApiError } from '../../api/client'
import { createUser, type NewTemporaryPassword } from '../../api/users'
import { Dialog } from '../../components/Dialog'

interface CreateUserDialogProps {
  onCreated: (created: NewTemporaryPassword) => void
  onClose: () => void
}

export function CreateUserDialog({ onCreated, onClose }: CreateUserDialogProps) {
  const [displayName, setDisplayName] = useState('')
  const [username, setUsername] = useState('')
  const [errorMessage, setErrorMessage] = useState('')
  const [submitting, setSubmitting] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setErrorMessage('')
    setSubmitting(true)
    try {
      onCreated(await createUser(username, displayName))
    } catch (error) {
      if (!(error instanceof ApiError)) throw error
      setErrorMessage(error.message)
      setSubmitting(false)
    }
  }

  return (
    <Dialog title="新增使用者" onClose={submitting ? undefined : onClose}>
      <form onSubmit={submit}>
        <div className="field">
          <label htmlFor="new-display-name">姓名</label>
          <input
            id="new-display-name"
            value={displayName}
            autoComplete="off"
            maxLength={50}
            pattern=".*\S.*"
            title="請填寫姓名"
            required
            onChange={(event) => setDisplayName(event.target.value)}
          />
        </div>
        <div className="field">
          <label htmlFor="new-username">帳號（3 到 30 個英文、數字或 . _ -，建立後不能修改）</label>
          <input
            id="new-username"
            value={username}
            autoComplete="off"
            autoCapitalize="none"
            spellCheck={false}
            minLength={3}
            maxLength={30}
            pattern="[A-Za-z0-9._\-]+"
            title="只能使用英文、數字或 . _ -"
            required
            onChange={(event) => setUsername(event.target.value)}
          />
        </div>
        <p className="hint">
          目前只能新增系統管理員，擁有全部權限。其他角色等權限設定完成後再開放。
        </p>
        <p className="hint">儲存後會產生一組臨時密碼，7 天內有效。</p>
        <p className="form-error" role="alert">
          {errorMessage}
        </p>
        <div className="dialog-actions">
          <button type="button" className="button" disabled={submitting} onClick={onClose}>
            取消
          </button>
          <button type="submit" className="button button-primary" disabled={submitting}>
            儲存
          </button>
        </div>
      </form>
    </Dialog>
  )
}
