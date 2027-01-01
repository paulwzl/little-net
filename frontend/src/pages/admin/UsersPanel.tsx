import { useEffect, useState } from 'react'
import { ApiError } from '../../api/client'
import {
  listUsers,
  type NewTemporaryPassword,
  resetPassword,
  unlockUser,
  updateUser,
  type User,
  type UserFilters,
  type UserStatus,
} from '../../api/users'
import { ConfirmDialog } from '../../components/ConfirmDialog'
import { Pager } from '../../components/Pager'
import { formatDateTime } from '../../dateTime'
import { CreateUserDialog } from './CreateUserDialog'
import { EditUserDialog } from './EditUserDialog'
import { TemporaryPasswordDialog } from './TemporaryPasswordDialog'

const SEARCH_DELAY_MS = 300

const STATUS_TEXT: Record<UserStatus, { label: string; className?: string }> = {
  active: { label: '啟用' },
  disabled: { label: '已停用', className: 'admin-muted' },
  locked: { label: '登入鎖定', className: 'admin-warning' },
  password_change_required: { label: '待修改密碼' },
  temporary_password_expired: { label: '臨時密碼已過期', className: 'admin-warning' },
}

type OpenDialog =
  | { kind: 'create' }
  | { kind: 'edit' | 'reset' | 'disable' | 'enable' | 'unlock'; user: User }
  | { kind: 'temporaryPassword'; created: NewTemporaryPassword }

interface UsersPanelProps {
  currentUserId: number
  onOwnNameChanged: (name: string) => void
}

export function UsersPanel({ currentUserId, onOwnNameChanged }: UsersPanelProps) {
  const [filters, setFilters] = useState<UserFilters>({ search: '', isActive: '', page: 1 })
  const [reloadCount, setReloadCount] = useState(0)
  const [users, setUsers] = useState<User[]>()
  const [total, setTotal] = useState(0)
  const [errorMessage, setErrorMessage] = useState('')
  const [dialog, setDialog] = useState<OpenDialog>()

  useEffect(() => {
    let active = true
    const timer = setTimeout(
      () => {
        listUsers(filters)
          .then((result) => {
            if (!active) return
            setUsers(result.items)
            setTotal(result.total)
            setErrorMessage('')
          })
          .catch((error: unknown) => {
            if (!(error instanceof ApiError)) throw error
            if (active) setErrorMessage(error.message)
          })
      },
      filters.search ? SEARCH_DELAY_MS : 0,
    )
    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [filters, reloadCount])

  const closeDialog = () => setDialog(undefined)

  function finish(nextDialog?: OpenDialog) {
    setDialog(nextDialog)
    setReloadCount((count) => count + 1)
  }

  return (
    <>
      <div className="card admin-toolbar">
        <div className="field">
          <label htmlFor="user-search">搜尋姓名或帳號</label>
          <input
            id="user-search"
            type="search"
            maxLength={100}
            value={filters.search}
            onChange={(event) => setFilters({ ...filters, search: event.target.value, page: 1 })}
          />
        </div>
        <div className="field">
          <label htmlFor="user-active">狀態</label>
          <select
            id="user-active"
            value={filters.isActive}
            onChange={(event) =>
              setFilters({
                ...filters,
                isActive: event.target.value as UserFilters['isActive'],
                page: 1,
              })
            }
          >
            <option value="">全部</option>
            <option value="true">啟用</option>
            <option value="false">已停用</option>
          </select>
        </div>
        <button
          type="button"
          className="button button-primary"
          onClick={() => setDialog({ kind: 'create' })}
        >
          新增使用者
        </button>
      </div>
      <section className="card">
        <p className="form-error" role="alert">
          {errorMessage}
        </p>
        {!users && !errorMessage && <p>載入中…</p>}
        {users?.length === 0 && <p>沒有符合條件的使用者</p>}
        {users && users.length > 0 && (
          <table className="admin-table">
            <thead>
              <tr>
                <th>姓名</th>
                <th>帳號</th>
                <th>角色</th>
                <th>狀態</th>
                <th>最後登入</th>
                <th>
                  <span className="visually-hidden">操作</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {users.map((user) => (
                <tr key={user.id}>
                  <td data-label="姓名">{user.display_name}</td>
                  <td data-label="帳號">{user.username}</td>
                  <td data-label="角色">{user.role_name}</td>
                  <td data-label="狀態">
                    <span className={STATUS_TEXT[user.status].className}>
                      {STATUS_TEXT[user.status].label}
                    </span>
                  </td>
                  <td data-label="最後登入">
                    {user.last_login_at ? formatDateTime(user.last_login_at) : '從未登入'}
                  </td>
                  <td>
                    <button
                      type="button"
                      className="button"
                      aria-label={`編輯 ${user.username}`}
                      onClick={() => setDialog({ kind: 'edit', user })}
                    >
                      編輯
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <Pager
          page={filters.page}
          total={total}
          onChange={(page) => setFilters({ ...filters, page })}
        />
        <p className="hint">使用者只能停用，不能刪除，過去的操作紀錄才找得到人。</p>
      </section>
      {dialog?.kind === 'create' && (
        <CreateUserDialog
          onCreated={(created) => finish({ kind: 'temporaryPassword', created })}
          onClose={closeDialog}
        />
      )}
      {dialog?.kind === 'temporaryPassword' && (
        <TemporaryPasswordDialog created={dialog.created} onClose={closeDialog} />
      )}
      {dialog?.kind === 'edit' && (
        <EditUserDialog
          user={dialog.user}
          isOwnAccount={dialog.user.id === currentUserId}
          onAction={(kind) => setDialog({ kind, user: dialog.user })}
          onSaved={(name) => {
            if (dialog.user.id === currentUserId) onOwnNameChanged(name)
            finish()
          }}
          onClose={closeDialog}
        />
      )}
      {dialog?.kind === 'reset' && (
        <ConfirmDialog
          title="重設密碼"
          message={`${dialog.user.display_name}（${dialog.user.username}）目前的密碼會失效，並登出所有裝置。`}
          onConfirm={async () =>
            finish({ kind: 'temporaryPassword', created: await resetPassword(dialog.user.id) })
          }
          onClose={closeDialog}
        />
      )}
      {dialog?.kind === 'disable' && (
        <ConfirmDialog
          title="停用帳號"
          message={`${dialog.user.display_name}（${dialog.user.username}）會立即登出所有裝置，之後無法登入。需要時可以重新啟用。`}
          onConfirm={async () => {
            await updateUser(dialog.user.id, { is_active: false })
            finish()
          }}
          onClose={closeDialog}
        />
      )}
      {dialog?.kind === 'enable' && (
        <ConfirmDialog
          title="重新啟用"
          message={`${dialog.user.display_name}（${dialog.user.username}）可以再次登入。如果原本的臨時密碼已過期，須另外重設密碼。`}
          onConfirm={async () => {
            await updateUser(dialog.user.id, { is_active: true })
            finish()
          }}
          onClose={closeDialog}
        />
      )}
      {dialog?.kind === 'unlock' && (
        <ConfirmDialog
          title="解除鎖定"
          message={`${dialog.user.display_name}（${dialog.user.username}）可以立即再次嘗試登入。`}
          onConfirm={async () => {
            await unlockUser(dialog.user.id)
            finish()
          }}
          onClose={closeDialog}
        />
      )}
    </>
  )
}
