import { useState } from 'react'
import { ApiError } from '../api/client'
import { Dialog } from './Dialog'

interface ConfirmDialogProps {
  title: string
  message: string
  onConfirm: () => Promise<void>
  onClose: () => void
}

export function ConfirmDialog({ title, message, onConfirm, onClose }: ConfirmDialogProps) {
  const [errorMessage, setErrorMessage] = useState('')
  const [submitting, setSubmitting] = useState(false)

  async function confirm() {
    setErrorMessage('')
    setSubmitting(true)
    try {
      await onConfirm()
    } catch (error) {
      if (!(error instanceof ApiError)) throw error
      setErrorMessage(error.message)
      setSubmitting(false)
    }
  }

  return (
    <Dialog title={title} onClose={submitting ? undefined : onClose}>
      <p>{message}</p>
      <p className="form-error" role="alert">
        {errorMessage}
      </p>
      <div className="dialog-actions">
        <button type="button" className="button" disabled={submitting} onClick={onClose}>
          取消
        </button>
        <button
          type="button"
          className="button button-danger"
          disabled={submitting}
          onClick={confirm}
        >
          {title}
        </button>
      </div>
    </Dialog>
  )
}
