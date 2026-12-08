import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Bell, ChevronDown, Menu, Search } from 'lucide-react'
import { useStore } from '../hooks/store-context'
import { activityFeed } from '../utils/analytics'
import { formatDateTime } from '../utils/format'
import { Logo } from './Logo'

function initials(name) {
  const parts = name.trim().split(/\s+/).filter(Boolean)
  if (!parts.length) return 'CM'
  const letters = parts.length === 1 ? parts[0].slice(0, 2) : `${parts[0][0]}${parts.at(-1)[0]}`
  return letters.toLocaleUpperCase('tr')
}

export function AppHeader({ onMenu }) {
  const navigate = useNavigate()
  const { analyses, applications, resumes, comparisons, settings, updateSettings } = useStore()
  const [query, setQuery] = useState('')
  const [searchOpen, setSearchOpen] = useState(false)
  const [bellOpen, setBellOpen] = useState(false)
  const [accountOpen, setAccountOpen] = useState(false)
  const searchRef = useRef(null)
  const bellRef = useRef(null)
  const accountRef = useRef(null)
  const inputRef = useRef(null)
  const name = settings.displayName.trim()

  const activity = useMemo(
    () => activityFeed({ analyses, applications, resumes, comparisons }),
    [analyses, applications, resumes, comparisons],
  )

  const results = useMemo(() => {
    const needle = query.trim().toLocaleLowerCase('tr')
    if (!needle) return []
    const rows = [
      ...analyses.map((item) => ({
        id: `match-${item.id}`,
        href: `/gecmis/${item.id}`,
        title: item.position || 'İlan analizi',
        detail: item.company || 'İlan kaydı',
        haystack: `${item.position || ''} ${item.company || ''} ${(item.resume_skills || []).join(' ')} ${(item.job_skills || []).join(' ')}`,
      })),
      ...resumes.map((item) => ({
        id: `resume-${item.id}`,
        href: `/gecmis/cv/${item.id}`,
        title: 'CV analizi',
        detail: `${item.technical_skills?.length ?? 0} teknik yetenek`,
        haystack: (item.technical_skills || []).join(' '),
      })),
      ...applications.map((item) => ({
        id: `app-${item.id}`,
        href: '/basvurular',
        title: item.position,
        detail: item.company,
        haystack: `${item.company} ${item.position} ${item.notes || ''}`,
      })),
      ...comparisons.map((item) => ({
        id: `compare-${item.id}`,
        href: `/gecmis/karsilastirma/${item.id}`,
        title: 'İlan karşılaştırması',
        detail: `${item.metrics?.job_count ?? item.results?.length ?? 0} ilan`,
        haystack: (item.results || []).map((result) => `${result.match?.analysis?.company || ''} ${result.match?.analysis?.position || ''}`).join(' '),
      })),
    ]
    return rows.filter((item) => item.haystack.toLocaleLowerCase('tr').includes(needle)).slice(0, 6)
  }, [analyses, applications, comparisons, query, resumes])

  useEffect(() => {
    function onKey(event) {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault()
        inputRef.current?.focus()
        setSearchOpen(true)
      }
      if (event.key === 'Escape') {
        setSearchOpen(false)
        setBellOpen(false)
        setAccountOpen(false)
      }
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [])

  useEffect(() => {
    function onPointer(event) {
      if (searchRef.current && !searchRef.current.contains(event.target)) setSearchOpen(false)
      if (bellRef.current && !bellRef.current.contains(event.target)) setBellOpen(false)
      if (accountRef.current && !accountRef.current.contains(event.target)) setAccountOpen(false)
    }
    document.addEventListener('pointerdown', onPointer)
    return () => document.removeEventListener('pointerdown', onPointer)
  }, [])

  return (
    <header className="app-header">
      <div className="flex min-w-0 items-center gap-2 md:hidden">
        <button type="button" className="icon-btn" aria-label="Menüyü aç" onClick={onMenu}>
          <Menu className="h-4 w-4" />
        </button>
        <Logo />
      </div>
      <div className="ml-auto flex min-w-0 items-center gap-2 sm:gap-3">
        <div className="search-wrap" ref={searchRef}>
          <Search aria-hidden="true" />
          <input
            ref={inputRef}
            className="search-input"
            placeholder="Pozisyon, şirket veya yetenek ara..."
            aria-label="Kayıtlarda ara"
            aria-expanded={searchOpen}
            value={query}
            onChange={(event) => {
              setQuery(event.target.value)
              setSearchOpen(true)
            }}
            onFocus={() => setSearchOpen(true)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && results[0]) {
                navigate(results[0].href)
                setSearchOpen(false)
              }
            }}
          />
          <kbd>⌘K</kbd>
          {searchOpen && query.trim() ? (
            <div className="pop" role="listbox">
              {results.length ? results.map((item) => (
                <Link key={item.id} to={item.href} onClick={() => setSearchOpen(false)}>
                  <span className="block text-sm font-semibold">{item.title}</span>
                  <span className="block text-xs muted">{item.detail}</span>
                </Link>
              )) : <p className="px-2 py-2 text-sm muted">Eşleşen kayıt yok.</p>}
            </div>
          ) : null}
        </div>
        <div className="relative" ref={bellRef}>
          <button type="button" className="icon-btn" aria-label="Son hareketler" aria-expanded={bellOpen} onClick={() => setBellOpen((open) => !open)}>
            <Bell className="h-4 w-4" />
          </button>
          {bellOpen ? (
            <div className="pop">
              <p className="px-2 py-1 text-xs font-semibold uppercase tracking-wide muted">Son hareketler</p>
              {activity.length ? activity.slice(0, 6).map((item) => (
                <Link key={item.id} to={item.href} onClick={() => setBellOpen(false)}>
                  <span className="block text-sm font-semibold">{item.title}</span>
                  <span className="block text-xs muted">{item.kind} · {item.detail} · {formatDateTime(item.at)}</span>
                </Link>
              )) : <p className="px-2 py-2 text-sm muted">Henüz kaydedilmiş hareket yok.</p>}
            </div>
          ) : null}
        </div>
        <div className="relative" ref={accountRef}>
          <button type="button" className="avatar-btn" aria-label="Hesap menüsü" aria-expanded={accountOpen} onClick={() => setAccountOpen((open) => !open)}>
            <span className="avatar">{initials(name)}</span>
            <ChevronDown className="h-4 w-4" aria-hidden="true" />
          </button>
          {accountOpen ? (
            <div className="pop w-56">
              <p className="px-2 py-1 text-sm font-semibold">{name || 'Yerel profil'}</p>
              <Link to="/gecmis" onClick={() => setAccountOpen(false)}>Geçmiş</Link>
              <Link to="/ayarlar" onClick={() => setAccountOpen(false)}>Ayarlar</Link>
              <button
                type="button"
                className="menu-item"
                onClick={() => updateSettings({ theme: settings.theme === 'dark' ? 'light' : 'dark' })}
              >
                {settings.theme === 'dark' ? 'Açık tema' : 'Koyu tema'}
              </button>
            </div>
          ) : null}
        </div>
      </div>
    </header>
  )
}
