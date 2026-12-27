import { useEffect, useState } from 'react'
import { isSystemHealthy } from '../api/health'

type Status = 'checking' | 'ok' | 'error'

const STATUS_TEXT: Record<Status, string> = {
  checking: '檢查中…',
  ok: '正常',
  error: '無法連線，請確認後端與資料庫已啟動',
}

export function HomePage() {
  const [status, setStatus] = useState<Status>('checking')

  useEffect(() => {
    let active = true
    void isSystemHealthy().then((healthy) => {
      if (active) setStatus(healthy ? 'ok' : 'error')
    })
    return () => {
      active = false
    }
  }, [])

  return (
    <main>
      <h1>Little net</h1>
      <p role="status">系統狀態：{STATUS_TEXT[status]}</p>
    </main>
  )
}
