import { formatScore } from '../utils/format'

export function ChartTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  const full = payload[0]?.payload?.label
  const title = full && full !== label ? full : label
  return (
    <div className="chart-tip">
      {title ? <p className="font-semibold">{title}</p> : null}
      {payload.map((item) => (
        <p key={item.name} style={{ color: item.color || item.fill }}>
          {item.name}: {typeof item.value === 'number' ? formatScore(item.value) : item.value}
        </p>
      ))}
    </div>
  )
}
