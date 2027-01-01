import { useEffect, useState } from 'react'
import { ApiError } from '../../api/client'
import { endSession, listSessions, type UserSession } from '../../api/userSessions'
import { ConfirmDialog } from '../../components/ConfirmDialog'
import { Pager } from '../../components/Pager'
import { formatDateTime } from '../../dateTime'
import { deviceName } from '../../deviceName'

export function SessionsPanel() {
  const [page, setPage] = useState(1)
  const [reloadCount, setReloadCount] = useState(0)
  const [sessions, setSessions] = useState<UserSession[]>()
  const [total, setTotal] = useState(0)
  const [errorMessage, setErrorMessage] = useState('')
  const [selected, setSelected] = useState<UserSession>()

  useEffect(() => {
    let active = true
    listSessions(page)
      .then((result) => {
        if (!active) return
        setSessions(result.items)
        setTotal(result.total)
        setErrorMessage('')
      })
      .catch((error: unknown) => {
        if (!(error instanceof ApiError)) throw error
        if (active) setErrorMessage(error.message)
      })
    return () => {
      active = false
    }
  }, [page, reloadCount])

  function closeAndReload() {
    setSelected(undefined)
    setReloadCount((count) => count + 1)
  }

  return (
    <section className="card">
      <p className="hint">
        手機遺失或同仁離職時，可以從這裡強制登出。登出後，該裝置下一次操作就會回到登入頁。
      </p>
      <p className="form-error" role="alert">
        {errorMessage}
      </p>
      {!sessions && !errorMessage && <p>載入中…</p>}
      {sessions && (
        <table className="admin-table">
          <thead>
            <tr>
              <th>使用者</th>
              <th>裝置</th>
              <th>IP 位址</th>
              <th>登入時間</th>
              <th>最後使用</th>
              <th>
                <span className="visually-hidden">操作</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {sessions.map((session) => (
              <tr key={session.id}>
                <td data-label="使用者">
                  {session.display_name}（{session.username}）
                </td>
                <td data-label="裝置">{deviceName(session.device_label)}</td>
                <td data-label="IP 位址">{session.ip_address ?? '未知'}</td>
                <td data-label="登入時間">{formatDateTime(session.created_at)}</td>
                <td data-label="最後使用">{formatDateTime(session.last_seen_at)}</td>
                <td>
                  {session.is_current ? (
                    <span className="admin-muted">目前裝置</span>
                  ) : (
                    <button
                      type="button"
                      className="button"
                      aria-label={`強制登出 ${session.username} 的 ${deviceName(session.device_label)}`}
                      onClick={() => setSelected(session)}
                    >
                      強制登出
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <Pager page={page} total={total} onChange={setPage} />
      {selected && (
        <ConfirmDialog
          title="強制登出"
          message={`${selected.display_name}（${selected.username}）在「${deviceName(selected.device_label)}」會被登出。`}
          onConfirm={async () => {
            await endSession(selected.id)
            closeAndReload()
          }}
          onClose={closeAndReload}
        />
      )}
    </section>
  )
}
