export function formatScore(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—'
  return new Intl.NumberFormat('tr-TR', {
    minimumFractionDigits: 0,
    maximumFractionDigits: 1,
  }).format(Number(value))
}

export function formatPercentRatio(value) {
  if (typeof value !== 'number' || !Number.isFinite(value)) return '—'
  return new Intl.NumberFormat('tr-TR', {
    style: 'percent',
    maximumFractionDigits: 1,
  }).format(value)
}

export function formatFileSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export function formatDateTime(iso) {
  if (!iso) return '—'
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return '—'
  return new Intl.DateTimeFormat('tr-TR', { dateStyle: 'medium', timeStyle: 'short' }).format(date)
}

export function formatDay(day) {
  if (!day || typeof day !== 'string') return '—'
  const [year, month, date] = day.split('-').map(Number)
  if (!year || !month || !date) return '—'
  return new Intl.DateTimeFormat('tr-TR', { dateStyle: 'medium' }).format(new Date(year, month - 1, date))
}

export function todayInputValue() {
  const now = new Date()
  const local = new Date(now.getTime() - now.getTimezoneOffset() * 60000)
  return local.toISOString().slice(0, 10)
}

export function averageScore(analyses) {
  const scored = analyses.filter((item) => typeof item.overall_score === 'number')
  if (!scored.length) return null
  return scored.reduce((sum, item) => sum + item.overall_score, 0) / scored.length
}

export function bestScore(analyses) {
  const scored = analyses.filter((item) => typeof item.overall_score === 'number')
  if (!scored.length) return null
  return Math.max(...scored.map((item) => item.overall_score))
}

export function sanitizeSpreadsheetCell(value) {
  const text = value == null ? '' : String(value)
  return /^[=+\-@\t\r]/.test(text) ? `'${text}` : text
}

export function csvEscape(value) {
  const safe = sanitizeSpreadsheetCell(value)
  return `"${safe.replaceAll('"', '""')}"`
}
