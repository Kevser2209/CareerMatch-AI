export function ChipList({ items, empty }) {
  if (!items?.length) return <p className="text-sm muted">{empty}</p>
  return (
    <ul className="flex flex-wrap gap-2">
      {items.map((item) => (
        <li key={item} className="chip">{item}</li>
      ))}
    </ul>
  )
}

export function TextList({ items, empty }) {
  if (!items?.length) return <p className="text-sm muted">{empty}</p>
  return (
    <ul className="space-y-2 text-sm">
      {items.map((item) => (
        <li key={item} className="rounded-lg border border-[var(--app-line)] px-3 py-2">{item}</li>
      ))}
    </ul>
  )
}

export function LearningCards({ items }) {
  if (!items?.length) return <p className="text-sm muted">Bu sonuç için kural tabanlı öğrenme adımı oluşmadı.</p>
  return (
    <ol className="space-y-3">
      {items.map((item) => (
        <li key={`${item.sequence}-${item.topic}`} className="rounded-xl border border-[var(--app-line)] p-3">
          <p className="text-sm font-semibold">{item.sequence}. {item.topic}</p>
          <p className="mt-1 text-sm muted">{item.reason}</p>
          {item.portfolio_project ? <p className="mt-2 text-sm">{item.portfolio_project}</p> : null}
          <p className="mt-2 text-xs font-semibold uppercase tracking-wide text-primary">Kural tabanlı öneri</p>
        </li>
      ))}
    </ol>
  )
}
