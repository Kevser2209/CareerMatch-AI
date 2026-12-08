import { useState } from 'react'
import { PageHeader } from '../components/PageHeader'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { useStore } from '../hooks/store-context'
import { useToast } from '../hooks/toast-context'
import { fetchHealth, resolveErrorMessage } from '../services/api'
import { API_BASE_URL, APP_VERSION } from '../utils/constants'
import { buttonClass } from '../utils/styles'

export function SettingsPage() {
  const { settings, updateSettings, clearRecords } = useStore()
  const { push } = useToast()
  const [health, setHealth] = useState('')
  const [checking, setChecking] = useState(false)
  const [confirmClear, setConfirmClear] = useState(false)

  async function check() {
    setChecking(true)
    setHealth('')
    try {
      const data = await fetchHealth()
      setHealth(data?.status === 'ok' ? `Bağlantı kuruldu. Servis: ${data.service || 'careermatch-ai'}` : 'Sunucu beklenmeyen bir sağlık yanıtı verdi.')
    } catch (caught) {
      setHealth(await resolveErrorMessage(caught))
    } finally {
      setChecking(false)
    }
  }

  function exportJson() {
    const payload = {
      analyses: JSON.parse(localStorage.getItem('careermatch.analyses.v1') || '[]'),
      applications: JSON.parse(localStorage.getItem('careermatch.applications.v1') || '[]'),
      resumes: JSON.parse(localStorage.getItem('careermatch.resumes.v1') || '[]'),
      comparisons: JSON.parse(localStorage.getItem('careermatch.comparisons.v1') || '[]'),
      interviews: JSON.parse(localStorage.getItem('careermatch.interviews.v1') || '[]'),
      learning: JSON.parse(localStorage.getItem('careermatch.learning.v1') || '{}'),
    }
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = 'careermatch-yerel-veri.json'
    link.click()
    URL.revokeObjectURL(url)
    push('Yerel veri indirildi.', 'success')
  }

  return (
    <div className="space-y-4">
      <PageHeader eyebrow="Ayarlar" title="Tercihler ve gizlilik" description="Kişisel kayıtlar bu tarayıcıda kalır. Sunucuya özgeçmiş metni için harici bir yapay zekâ servisi kullanılmaz." />
      <form className="surface space-y-3 p-4" onSubmit={(event) => { event.preventDefault(); push('Profil adı kaydedildi.', 'success') }}>
        <label className="block text-sm font-medium">Profil adı
          <input className="field mt-1" maxLength={80} value={settings.displayName} onChange={(event) => updateSettings({ displayName: event.target.value.slice(0, 80) })} />
        </label>
        <button type="submit" className={buttonClass('primary')}>Kaydet</button>
      </form>
      <section className="surface space-y-3 p-4">
        <h2 className="font-semibold">Tema</h2>
        <div className="flex gap-2">
          <button type="button" className={buttonClass(settings.theme === 'light' ? 'primary' : 'secondary')} onClick={() => updateSettings({ theme: 'light' })}>Açık</button>
          <button type="button" className={buttonClass(settings.theme === 'dark' ? 'primary' : 'secondary')} onClick={() => updateSettings({ theme: 'dark' })}>Koyu</button>
        </div>
      </section>
      <section className="surface space-y-3 p-4">
        <h2 className="font-semibold">Backend</h2>
        <p className="text-sm">Adres: {API_BASE_URL}</p>
        <button type="button" className={buttonClass('secondary')} onClick={check} disabled={checking}>{checking ? 'Kontrol ediliyor' : 'Sağlık kontrolü'}</button>
        {health ? <p className="text-sm" role="status">{health}</p> : null}
      </section>
      <section className="surface space-y-3 p-4 text-sm">
        <h2 className="font-semibold">Gizlilik</h2>
        <ul className="list-disc space-y-1 pl-5 muted">
          <li>Yüklenen PDF ve ilan metni LocalStorage’a yazılmaz.</li>
          <li>Ham özgeçmiş metni ve iletişim değerleri yanıtta yoktur, saklanmaz.</li>
          <li>Rapor, dosya bellekte değilse yeniden yükleme ister. Kayıp dosya geri getirilmez.</li>
          <li>Veriler bu tarayıcıya aittir. Hesap veya ortak veritabanı yoktur.</li>
        </ul>
        <div className="flex flex-wrap gap-2">
          <button type="button" className={buttonClass('secondary')} onClick={exportJson}>Yerel veriyi indir</button>
          <button type="button" className={buttonClass('danger')} onClick={() => setConfirmClear(true)}>Verileri temizle</button>
        </div>
      </section>
      <section className="surface space-y-2 p-4 text-sm">
        <h2 className="font-semibold">Sürüm ve yöntem</h2>
        <p>CareerMatch AI {APP_VERSION}</p>
        <p className="muted">Genel skor, katalog kapsamının %70’i ile TF-IDF benzerliğinin %30’udur. Anlamsal benzerlik ayrıdır ve model yoksa null kalır. Biçim skoru sezgisel bir kontrol listesidir. Mülakat soruları şablon bankasından seçilir. Öğrenme adımları kural tabanlıdır. Hiçbiri işe alım olasılığı değildir.</p>
      </section>
      {confirmClear ? (
        <ConfirmDialog
          title="Yerel veriler silinsin mi?"
          message="Analizler, başvurular, mülakat oturumları ve öğrenme işaretleri silinir. Tema tercihi kalır."
          confirmLabel="Temizle"
          onClose={() => setConfirmClear(false)}
          onConfirm={() => {
            clearRecords()
            setConfirmClear(false)
            push('Yerel kayıtlar temizlendi.', 'success')
          }}
        />
      ) : null}
    </div>
  )
}
