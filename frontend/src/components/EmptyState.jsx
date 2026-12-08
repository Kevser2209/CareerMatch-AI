export function EmptyState({ title, description, action }) {
  return (
    <div className="px-1 py-3 text-center">
      <h2 className="text-sm font-semibold">{title}</h2>
      {description ? <p className="mx-auto mt-1 max-w-md text-sm muted">{description}</p> : null}
      {action ? <div className="mt-3">{action}</div> : null}
    </div>
  )
}
