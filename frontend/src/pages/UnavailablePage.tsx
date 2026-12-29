import { useLocation } from 'react-router'
import { findPageName } from '../menu'

export function UnavailablePage() {
  const pageName = findPageName(useLocation().pathname)

  return <p className="card">{pageName ? `「${pageName}」尚未完成` : '找不到這一頁'}</p>
}
