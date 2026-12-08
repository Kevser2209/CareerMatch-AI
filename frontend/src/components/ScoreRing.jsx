import { formatScore } from '../utils/format'

export function ScoreRing({ value, label, note, color = '#FF783E' }) {
  const numeric = typeof value === 'number' ? Math.max(0, Math.min(100, value)) : 0
  const shown = typeof value === 'number'
  return (
    <div className="flex items-center gap-3">
      <svg viewBox="0 0 72 72" className="h-16 w-16 shrink-0" role="img" aria-label={label}>
        <circle cx="36" cy="36" r="28" fill="none" stroke="var(--app-line)" strokeWidth="7" />
        {shown ? (
          <circle
            cx="36"
            cy="36"
            r="28"
            fill="none"
            stroke={color}
            strokeWidth="7"
            strokeLinecap="round"
            strokeDasharray={`${(numeric / 100) * 176} 176`}
            transform="rotate(-90 36 36)"
          />
        ) : null}
        <text x="36" y="40" textAnchor="middle" fontSize="13" fontWeight="700" fill="var(--app-ink)">
          {formatScore(value)}
        </text>
      </svg>
      <div>
        <p className="text-sm font-semibold">{label}</p>
        {note ? <p className="text-xs muted">{note}</p> : null}
      </div>
    </div>
  )
}
