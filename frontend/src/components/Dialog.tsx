import { type ReactNode, useEffect, useId, useRef } from 'react'
import './Dialog.css'

interface DialogProps {
  title: string
  children: ReactNode
  /** 沒有提供時，不能按 Esc 關閉。 */
  onClose?: () => void
}

export function Dialog({ title, children, onClose }: DialogProps) {
  const titleId = useId()
  const dialog = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const element = dialog.current
    element?.showModal()
    return () => element?.close()
  }, [])

  return (
    <dialog
      ref={dialog}
      className="dialog"
      aria-labelledby={titleId}
      onCancel={(event) => {
        event.preventDefault()
        onClose?.()
      }}
      onKeyDown={(event) => {
        // 連按兩次 Esc 時，瀏覽器會略過 onCancel 直接關閉
        if (event.key === 'Escape') {
          event.preventDefault()
          onClose?.()
        }
      }}
    >
      <h2 id={titleId}>{title}</h2>
      {children}
    </dialog>
  )
}
