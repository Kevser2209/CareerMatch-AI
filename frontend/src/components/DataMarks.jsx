import { APPLICATION_STATUSES } from '../utils/constants'
import { formatScore } from '../utils/format'

const DOTS = ['#2855FF', '#FF783E', '#65B86A', '#FFBF36', '#7C93FF']

export function ScoreBar({ value }) {
  if (typeof value !== 'number' || Number.isNaN(value)) return <span className="muted">—</span>
  const width = Math.max(0, Math.min(100, value))
  return (
    <span className="score-bar" aria-label={`Skor ${formatScore(value)}`}>
      <span className="score-bar-fill" style={{ width: `${width}%` }} />
      <span className="score-bar-label">{formatScore(value)}</span>
    </span>
  )
}

export function StatusPill({ status }) {
  const item = APPLICATION_STATUSES.find((entry) => entry.id === status)
  if (!item) return <span>{status}</span>
  return <span className="status-pill" style={{ color: item.tone, background: `${item.tone}22` }}>{item.label}</span>
}

export function SkillDot({ name, index = 0 }) {
  return (
    <span className="skill-dot">
      <span style={{ background: DOTS[index % DOTS.length] }} />
      {name}
    </span>
  )
}
