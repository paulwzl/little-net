import { NavLink, Outlet } from 'react-router'
import './AdminPage.css'

export function AdminPage() {
  return (
    <>
      <nav className="admin-tabs" aria-label="後台頁面">
        <NavLink to="/admin" end className="button">
          使用者
        </NavLink>
        <NavLink to="/admin/sessions" className="button">
          登入中的裝置
        </NavLink>
        <NavLink to="/admin/audit-logs" className="button">
          操作紀錄
        </NavLink>
      </nav>
      <Outlet />
    </>
  )
}
