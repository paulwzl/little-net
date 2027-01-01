import { useEffect, useState } from 'react'
import { Route, Routes } from 'react-router'
import { type CurrentUser, getCurrentUser, isAdmin, logOut } from './api/auth'
import { ApiError, onSessionEnded } from './api/client'
import { AppShell } from './components/AppShell'
import { clearLoginRecord, hasLoginRecord, saveLoginRecord } from './loginRecord'
import { AdminPage } from './pages/admin/AdminPage'
import { AuditLogsPanel } from './pages/admin/AuditLogsPanel'
import { SessionsPanel } from './pages/admin/SessionsPanel'
import { UsersPanel } from './pages/admin/UsersPanel'
import { HomePage } from './pages/HomePage'
import { LoginPage } from './pages/LoginPage'
import { RequiredPasswordPage } from './pages/RequiredPasswordPage'
import { UnavailablePage } from './pages/UnavailablePage'
import { SettingsPage } from './pages/SettingsPage'

const SESSION_ENDED_NOTICE = '登入已逾時或已被登出，請重新登入。'

type Session =
  | { status: 'checking' }
  | { status: 'unavailable'; message: string }
  | { status: 'loggedOut'; notice: string }
  | { status: 'loggedIn'; user: CurrentUser }

export function App() {
  const [session, setSession] = useState<Session>({ status: 'checking' })
  const [logOutError, setLogOutError] = useState('')

  useEffect(() => {
    let active = true
    getCurrentUser()
      .then<Session>((user) =>
        user
          ? { status: 'loggedIn', user }
          : { status: 'loggedOut', notice: hasLoginRecord() ? SESSION_ENDED_NOTICE : '' },
      )
      .catch((error: unknown): Session => {
        if (!(error instanceof ApiError)) throw error
        return { status: 'unavailable', message: error.message }
      })
      .then((nextSession) => {
        if (active) setSession(nextSession)
      })
    return () => {
      active = false
    }
  }, [])

  useEffect(
    () =>
      onSessionEnded(() =>
        setSession((current) =>
          current.status === 'loggedIn'
            ? { status: 'loggedOut', notice: SESSION_ENDED_NOTICE }
            : current,
        ),
      ),
    [],
  )

  useEffect(() => {
    if (session.status === 'loggedIn') saveLoginRecord()
  }, [session.status])

  function startSession(user: CurrentUser) {
    setLogOutError('')
    setSession({ status: 'loggedIn', user })
  }

  async function endSession() {
    setLogOutError('')
    try {
      await logOut()
      clearLoginRecord()
      setSession({ status: 'loggedOut', notice: '已登出。' })
    } catch (error) {
      if (!(error instanceof ApiError)) throw error
      setLogOutError(`尚未登出：${error.message}`)
    }
  }

  if (session.status === 'checking') return <p className="entry-page">載入中…</p>
  if (session.status === 'unavailable') {
    return (
      <main className="entry-page">
        <div className="card">
          <p role="alert">{session.message}</p>
          <button type="button" className="button" onClick={() => window.location.reload()}>
            重新載入
          </button>
        </div>
      </main>
    )
  }
  if (session.status === 'loggedOut') {
    return <LoginPage notice={session.notice} onLoggedIn={startSession} />
  }

  const { user } = session
  if (user.must_change_password) {
    return (
      <RequiredPasswordPage
        username={user.username}
        logOutError={logOutError}
        onChanged={() => startSession({ ...user, must_change_password: false })}
        onLogOut={endSession}
      />
    )
  }
  return (
    <Routes>
      <Route
        element={
          <AppShell
            userName={user.display_name}
            isAdmin={isAdmin(user)}
            logOutError={logOutError}
            onLogOut={endSession}
            onSelectPage={() => setLogOutError('')}
          />
        }
      >
        <Route index element={<HomePage />} />
        <Route path="settings" element={<SettingsPage username={user.username} />} />
        {isAdmin(user) ? (
          <Route path="admin" element={<AdminPage />}>
            <Route
              index
              element={
                <UsersPanel
                  currentUserId={user.id}
                  onOwnNameChanged={(name) => startSession({ ...user, display_name: name })}
                />
              }
            />
            <Route path="sessions" element={<SessionsPanel />} />
            <Route path="audit-logs" element={<AuditLogsPanel />} />
          </Route>
        ) : (
          <Route path="admin/*" element={<p className="card">只有系統管理員可以使用後台</p>} />
        )}
        <Route path="*" element={<UnavailablePage />} />
      </Route>
    </Routes>
  )
}
