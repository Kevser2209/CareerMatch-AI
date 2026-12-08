import { Suspense, useEffect, useState } from 'react'
import { Outlet } from 'react-router-dom'
import { X } from 'lucide-react'
import { Sidebar } from '../components/Sidebar'
import { AppHeader } from '../components/AppHeader'
import { useStore } from '../hooks/store-context'

export function AppLayout() {
  const [menuOpen, setMenuOpen] = useState(false)
  const { storageError, settings, updateSettings, applications } = useStore()
  const collapsed = settings.sidebarCollapsed

  useEffect(() => {
    document.documentElement.classList.toggle('dark', settings.theme === 'dark')
  }, [settings.theme])

  useEffect(() => {
    if (!menuOpen) return undefined
    function onKey(event) {
      if (event.key === 'Escape') setMenuOpen(false)
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [menuOpen])

  return (
    <div className={collapsed ? 'shell shell-collapsed' : 'shell'}>
      <a href="#icerik" className="sr-only focus:not-sr-only focus:absolute focus:left-3 focus:top-3 focus:z-50 focus:rounded-lg focus:bg-white focus:px-3 focus:py-2">
        İçeriğe geç
      </a>
      <aside className="sidebar sidebar-desktop fixed inset-y-0 left-0 z-30 hidden md:block">
        <Sidebar
          collapsed={collapsed}
          applicationCount={applications.length}
          onToggle={() => updateSettings({ sidebarCollapsed: !collapsed })}
        />
      </aside>
      {menuOpen ? (
        <div className="fixed inset-0 z-40 md:hidden">
          <button type="button" className="absolute inset-0 bg-slate-950/40" aria-label="Menüyü kapat" onClick={() => setMenuOpen(false)} />
          <div className="sidebar relative h-full w-72 max-w-[86vw] shadow-xl">
            <Sidebar applicationCount={applications.length} onNavigate={() => setMenuOpen(false)} />
            <button type="button" className="absolute right-3 top-4 rounded-lg p-2 text-[var(--app-ink)]" aria-label="Menüyü kapat" onClick={() => setMenuOpen(false)}>
              <X className="h-5 w-5" />
            </button>
          </div>
        </div>
      ) : null}
      <div className="shell-main">
        <AppHeader onMenu={() => setMenuOpen(true)} />
        {storageError ? <p role="alert" className="mx-5 mb-3 rounded-xl bg-amber-50 px-4 py-3 text-sm text-amber-800">{storageError}</p> : null}
        <main id="icerik" className="px-4 pb-8 pt-3 md:px-6">
          <Suspense fallback={<p className="text-sm muted">Sayfa yükleniyor</p>}>
            <Outlet />
          </Suspense>
        </main>
      </div>
    </div>
  )
}
