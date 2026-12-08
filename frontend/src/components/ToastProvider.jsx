import { useCallback, useMemo, useState } from 'react'
import { ToastContext } from '../hooks/toast-context'

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([])

  const push = useCallback((message, tone = 'info') => {
    if (!message) return
    const id = crypto.randomUUID()
    setToasts((current) => [...current.slice(-3), { id, message, tone }])
    window.setTimeout(() => {
      setToasts((current) => current.filter((item) => item.id !== id))
    }, 4200)
  }, [])

  const value = useMemo(() => ({ push }), [push])

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="pointer-events-none fixed bottom-4 right-4 z-50 flex w-[min(22rem,calc(100%-2rem))] flex-col gap-2" aria-live="polite">
        {toasts.map((toast) => (
          <p
            key={toast.id}
            className="pointer-events-auto rounded-xl px-4 py-3 text-sm font-medium text-white shadow-lg"
            style={{ background: toast.tone === 'error' ? '#e11d48' : toast.tone === 'success' ? '#059669' : '#4338ca' }}
          >
            {toast.message}
          </p>
        ))}
      </div>
    </ToastContext.Provider>
  )
}
