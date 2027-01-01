import { type FormEvent, useState } from 'react'
import { ApiError } from '../../api/client'
import { updateUser, type User } from '../../api/users'
import { Dialog } from '../../components/Dialog'

interface EditUserDialogProps {
  user: User
  isOwnAccount: boolean
  onAction: (action: 'reset' | 'disable' | 'enable' | 'unlock') => void
  onSaved: (name: string) => void
  onClose: () => void
}

export function EditUserDialog({
  user,
  isOwnAccount,
  onAction,
  onSaved,
  onClose,
}: EditUserDialogProps) {
  const [displayName, setDisplayName] = useState(user.display_name)
  const [errorMessage, setErrorMessage] = useState('')
  const [submitting, setSubmitting] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setErrorMessage('')
    setSubmitting(true)
    const name = displayName.trim()
    try {
      await updateUser(user.id, { display_name: name })
      onSaved(name)
    } catch (error) {
      if (!(error instanceof ApiError)) throw error
      setErrorMessage(error.message)
      setSubmitting(false)
    }
  }

  return (
    <Dialog title={`編輯使用者 ${user.username}`} onClose={submitting ? undefined : onClose}>
      <form onSubmit={submit}>
        <div className="field">
          <label htmlFor="edit-display-name">姓名</label>
          <input
            id="edit-display-name"
            value={displayName}
            autoComplete="off"
            maxLength={50}
            pattern=".*\S.*"
            title="請填寫姓名"
            required
            onChange={(event) => setDisplayName(event.target.value)}
          />
        </div>
        {isOwnAccount ? (
          <p className="hint">這是您自己的帳號，不能停用。修改密碼請到「設定」。</p>
        ) : (
          <div className="admin-account-actions">
            {user.status === 'locked' && (
              <button
                type="button"
                className="button"
                disabled={submitting}
                onClick={() => onAction('unlock')}
              >
                解除鎖定
              </button>
            )}
            <button
              type="button"
              className="button"
              disabled={submitting}
              onClick={() => onAction('reset')}
            >
              重設密碼
            </button>
            <button
              type="button"
              className="button"
              disabled={submitting}
              onClick={() => onAction(user.is_active ? 'disable' : 'enable')}
            >
              {user.is_active ? '停用帳號' : '重新啟用'}
            </button>
          </div>
        )}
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
