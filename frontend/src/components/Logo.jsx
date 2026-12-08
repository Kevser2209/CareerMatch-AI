export function Logo({ compact = false }) {
  return (
    <div className="flex items-center gap-2.5">
      <svg className="h-9 w-9 shrink-0" viewBox="0 0 36 36" aria-hidden="true">
        <rect x="2" y="7" width="16" height="22" rx="6" fill="#FF783E" transform="rotate(-18 10 18)" />
        <rect x="14" y="6" width="16" height="22" rx="6" fill="#2855FF" transform="rotate(16 22 17)" />
        <circle cx="18" cy="18" r="3.2" fill="#FAF7F2" />
      </svg>
      {compact ? null : (
        <span className="min-w-0 leading-tight">
          <span className="block text-[0.98rem] font-bold tracking-tight text-[var(--app-ink)]">
            CareerMatch <span className="text-[#FF783E]">AI</span>
          </span>
          <span className="block text-[0.68rem] font-medium tracking-wide text-[#9aa0ab]">Intelligent Career Analytics</span>
        </span>
      )}
    </div>
  )
}
