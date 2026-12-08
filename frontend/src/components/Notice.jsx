import { buttonClass } from '../utils/styles'

export function ErrorNotice({ message, onRetry }) {
  if (!message) return null
  return (
    <div role="alert" className="rounded-xl border border-pink-300 px-4 py-3 text-sm">
      <p>{message}</p>
      {onRetry ? (
        <button type="button" className={`${buttonClass('secondary')} mt-3`} onClick={onRetry}>
          Yeniden dene
        </button>
      ) : null}
    </div>
  )
}

export function LoadingBlock({ label = 'Analiz hazırlanıyor' }) {
  return (
    <div aria-live="polite">
      <p className="mb-3 text-sm font-medium">{label}</p>
      <div className="grid gap-3 md:grid-cols-3">
        <div className="skeleton h-24" />
        <div className="skeleton h-24" />
        <div className="skeleton h-24" />
      </div>
    </div>
  )
}
