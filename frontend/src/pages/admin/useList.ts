import { useEffect, useState } from 'react'
import { ApiError } from '../../api/client'

/** 載入清單。load 改變時重新載入，須以 useCallback 建立；連續輸入時以 delayMs 減少查詢次數。 */
export function useList<Item>(
  load: () => Promise<{ items: Item[]; total: number }>,
  delayMs: number,
) {
  const [reloadCount, setReloadCount] = useState(0)
  const [items, setItems] = useState<Item[]>()
  const [total, setTotal] = useState(0)
  const [errorMessage, setErrorMessage] = useState('')

  useEffect(() => {
    let active = true
    const timer = setTimeout(() => {
      load()
        .then((result) => {
          if (!active) return
          setItems(result.items)
          setTotal(result.total)
          setErrorMessage('')
        })
        .catch((error: unknown) => {
          if (!(error instanceof ApiError)) throw error
          if (active) setErrorMessage(error.message)
        })
    }, delayMs)
    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [load, delayMs, reloadCount])

  return { items, total, errorMessage, reload: () => setReloadCount((count) => count + 1) }
}
