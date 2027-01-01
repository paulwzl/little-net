import { useEffect, useRef, useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router'
import { findPageName, MENU } from '../menu'
import './AppShell.css'

interface AppShellProps {
  userName: string
  isAdmin: boolean
  logOutError: string
  onLogOut: () => void
  onSelectPage: () => void
}

export function AppShell({
  userName,
  isAdmin,
  logOutError,
  onLogOut,
  onSelectPage,
}: AppShellProps) {
  const [menuOpen, setMenuOpen] = useState(false)
  const menuButton = useRef<HTMLButtonElement>(null)
  const menu = useRef<HTMLElement>(null)
  const { pathname } = useLocation()

  useEffect(() => {
    if (!menuOpen) return
    const links = Array.from(menu.current?.querySelectorAll('a') ?? [])
    const currentLink =
      links.find((link) => link.getAttribute('aria-current') === 'page') ?? links[0]
    currentLink?.focus()

    function closeOnEscape(event: KeyboardEvent) {
      if (event.key !== 'Escape') return
      setMenuOpen(false)
      menuButton.current?.focus()
    }
    document.addEventListener('keydown', closeOnEscape)
    return () => document.removeEventListener('keydown', closeOnEscape)
  }, [menuOpen])

  function selectPage() {
    setMenuOpen(false)
    onSelectPage()
  }

  function closeMenuAndLogOut() {
    setMenuOpen(false)
    onLogOut()
  }

  return (
    <>
      <header className="shell-header">
        <button
          ref={menuButton}
          type="button"
          className="button shell-menu-button"
          aria-expanded={menuOpen}
          aria-controls="main-menu"
          onClick={() => setMenuOpen(true)}
        >
          選單
        </button>
        <h1>出貨排程系統</h1>
        <span className="shell-page-name">{findPageName(pathname)}</span>
      </header>
      {menuOpen && <div className="shell-backdrop" onClick={() => setMenuOpen(false)} />}
      <nav
        ref={menu}
        id="main-menu"
        className={menuOpen ? 'shell-menu shell-menu-open' : 'shell-menu'}
        aria-label="主選單"
      >
        {MENU.map((group) => (
          <section key={group.label}>
            <h2>{group.label}</h2>
            {group.items
              .filter((item) => isAdmin || !item.adminOnly)
              .map((item) => (
                <NavLink key={item.path} to={item.path} onClick={selectPage}>
                  {item.label}
                </NavLink>
              ))}
          </section>
        ))}
        <div className="shell-account">
          <span className="shell-user-name">{userName}</span>
          <button type="button" className="button" onClick={closeMenuAndLogOut}>
            登出
          </button>
        </div>
      </nav>
      <main className="shell-content">
        {logOutError && (
          <p className="form-error shell-alert" role="alert">
            {logOutError}
          </p>
        )}
        <Outlet />
      </main>
    </>
  )
}
