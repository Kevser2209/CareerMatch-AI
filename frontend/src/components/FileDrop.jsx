import { useId, useState } from 'react'
import { FileUp } from 'lucide-react'
import { validatePdfFile } from '../services/api'
import { formatFileSize } from '../utils/format'

export function FileDrop({ file, onFile, disabled = false }) {
  const inputId = useId()
  const [message, setMessage] = useState('')
  const [active, setActive] = useState(false)

  async function accept(next) {
    const error = await validatePdfFile(next)
    if (error) {
      setMessage(error)
      onFile(null)
      return
    }
    setMessage('')
    onFile(next)
  }

  return (
    <div>
      <label
        htmlFor={inputId}
        onDragEnter={(event) => {
          event.preventDefault()
          setActive(true)
        }}
        onDragOver={(event) => event.preventDefault()}
        onDragLeave={() => setActive(false)}
        onDrop={(event) => {
          event.preventDefault()
          setActive(false)
          const next = event.dataTransfer.files?.[0]
          if (next) accept(next)
        }}
        className={`flex cursor-pointer flex-col items-center rounded-2xl border border-dashed px-4 py-6 text-center ${active ? 'border-primary' : 'border-[var(--app-line)]'}`}
      >
        <FileUp className="mb-2 h-6 w-6 text-primary" aria-hidden="true" />
        <span className="text-sm font-semibold">PDF özgeçmişi sürükleyin veya seçin</span>
        <span className="mt-1 text-xs muted">En fazla 5 MB. Dosya yalnızca bu oturumun belleğinde kalır.</span>
        {file ? <span className="mt-2 text-sm">{file.name} · {formatFileSize(file.size)}</span> : null}
      </label>
      <input
        id={inputId}
        className="sr-only"
        type="file"
        accept="application/pdf,.pdf"
        disabled={disabled}
        onChange={(event) => {
          const next = event.target.files?.[0]
          if (next) accept(next)
        }}
      />
      {message ? <p className="mt-2 text-sm text-pink-600" role="alert">{message}</p> : null}
    </div>
  )
}
