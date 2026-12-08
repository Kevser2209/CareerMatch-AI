import { NavLink } from 'react-router-dom'
import { Check, PanelLeftClose, PanelLeftOpen, Sparkles } from 'lucide-react'
import { NAV_ITEMS } from '../utils/constants'
import { Logo } from './Logo'

const FACTS = [
  'CV ve ilan metinleri örtüştürülür',
  'Katalogdaki teknik yetenekler taranır',
  'Türkçe ve İngilizce ifadeler okunur',
]

export function Sidebar({ collapsed = false, onNavigate, onToggle, applicationCount = 0 }) {
  const items = NAV_ITEMS.filter((item) => !item.quiet)

  return (
    <div className="sidebar-panel flex h-full flex-col px-3.5 py-4">
      <div className={`mb-7 ${collapsed ? 'px-1' : 'px-2'}`}>
        <Logo compact={collapsed} />
      </div>
      <nav className="flex flex-1 flex-col gap-1" aria-label="Ana menü">
        {items.map((item) => {
          const Icon = item.icon
          const badge = item.to === '/basvurular' && applicationCount > 0 ? applicationCount : 0
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              title={item.label}
              aria-label={item.label}
              className="nav-link"
              onClick={onNavigate}
            >
              <Icon className="h-[1.15rem] w-[1.15rem] shrink-0" strokeWidth={1.8} aria-hidden="true" />
              {collapsed ? null : <span className="truncate">{item.label}</span>}
              {badge && !collapsed ? <span className="nav-badge">{badge}</span> : null}
            </NavLink>
          )
        })}
      </nav>
      {collapsed ? null : (
        <div className="engine-card relative z-[1] mt-3">
          <div className="flex items-center gap-2">
            <span className="grid h-7 w-7 place-items-center rounded-lg bg-[#FF783E] text-white">
              <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
            </span>
            <p className="text-sm font-bold">AI Analiz Motoru</p>
          </div>
          <ul>
            {FACTS.map((fact) => (
              <li key={fact}>
                <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#65B86A]" aria-hidden="true" />
                <span>{fact}</span>
              </li>
            ))}
          </ul>
          <svg className="pointer-events-none absolute inset-x-0 bottom-0 h-12 w-full" viewBox="0 0 248 56" aria-hidden="true">
            <path d="M0 22c32 14 48-8 78-4s46 18 78 8 46-16 92-4v26H0Z" fill="#FF8A5C" />
            <path d="M0 36c40-12 62 8 104 4s58-14 144 4v16H0Z" fill="#7CC98A" />
          </svg>
        </div>
      )}
      {onToggle ? (
        <button type="button" className="nav-link sidebar-toggle" onClick={onToggle} aria-pressed={collapsed} aria-label={collapsed ? 'Menüyü genişlet' : 'Menüyü daralt'}>
          {collapsed ? <PanelLeftOpen className="h-5 w-5" aria-hidden="true" /> : <PanelLeftClose className="h-5 w-5" aria-hidden="true" />}
          {collapsed ? null : <span aria-hidden="true">Menüyü daralt</span>}
        </button>
      ) : null}
    </div>
  )
}
