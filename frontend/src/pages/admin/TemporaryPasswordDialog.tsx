import type { NewTemporaryPassword } from '../../api/users'
import { Dialog } from '../../components/Dialog'

interface TemporaryPasswordDialogProps {
  created: NewTemporaryPassword
  onClose: () => void
}

export function TemporaryPasswordDialog({ created, onClose }: TemporaryPasswordDialogProps) {
  const { user, temporary_password: password } = created

  return (
    <Dialog title="臨時密碼">
      <p>
        請交給 {user.display_name}（{user.username}）。
        <strong>這組密碼只顯示這一次</strong>，關閉後無法再查看。
      </p>
      <p className="temporary-password">{password}</p>
      <p className="hint">
        連同中間的「-」一起輸入，7 天內有效。對方第一次登入時必須自行修改密碼。
      </p>
      <div className="dialog-actions">
        <button type="button" className="button button-primary" onClick={onClose}>
          我已記下
        </button>
      </div>
    </Dialog>
  )
}
