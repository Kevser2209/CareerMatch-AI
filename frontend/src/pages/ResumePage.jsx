import { useEffect, useRef, useState } from 'react'
import { PageHeader } from '../components/PageHeader'
import { FileDrop } from '../components/FileDrop'
import { CategoryChart } from '../components/Charts'
import { ChipList, TextList } from '../components/InsightList'
import { ScoreRing } from '../components/ScoreRing'
import { ErrorNotice, LoadingBlock } from '../components/Notice'
import { useStore } from '../hooks/store-context'
import { useToast } from '../hooks/toast-context'
import { analyzeResumeProfile, downloadResumeReport, resolveErrorMessage } from '../services/api'
import { SECTION_LABELS } from '../utils/constants'

function sectionName(key) {
  return SECTION_LABELS[key] || key
}
import { formatPercentRatio, formatScore } from '../utils/format'
import { buttonClass } from '../utils/styles'

export function ResumePage() {
  const { saveResume } = useStore()
  const { push } = useToast()
  const [file, setFile] = useState(null)
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const abortRef = useRef(null)

  useEffect(() => () => abortRef.current?.abort(), [])

  async function run() {
    if (!file) {
      setError('Devam etmek için bir PDF seçin.')
      return
    }
    abortRef.current?.abort()
    const controller = new AbortController()
    abortRef.current = controller
    setLoading(true)
    setError('')
    try {
      setResult(await analyzeResumeProfile(file, { signal: controller.signal }))
    } catch (caught) {
      const message = await resolveErrorMessage(caught)
      if (message) setError(message)
    } finally {
      setLoading(false)
    }
  }

  async function report() {
    if (!file) {
      push('PDF raporu için özgeçmişi yeniden seçin. Önceki dosya saklanmıyor.', 'error')
      return
    }
    try {
      await downloadResumeReport(file)
      push('PDF rapor indirildi.', 'success')
    } catch (caught) {
      push(await resolveErrorMessage(caught), 'error')
    }
  }

  function save() {
    if (!result) return
    const outcome = saveResume(result)
    push(outcome.created ? 'CV analizi kaydedildi.' : 'Bu analiz zaten geçmişte kayıtlı.', outcome.created ? 'success' : 'info')
  }

  const categories = (result?.skill_categories ?? []).map((item) => ({ category: item.category, count: item.skills?.length ?? 0 }))

  return (
    <div className="space-y-4">
      <PageHeader
        eyebrow="Akıllı CV"
        title="Özgeçmiş analizi"
        description="Bölümler, biçim kontrolleri ve yetenekler belgedeki ifadelere dayanır. Dosya diske yazılmaz."
      />
      <section className="surface space-y-4 p-4">
        <FileDrop file={file} onFile={setFile} disabled={loading} />
        <button type="button" className={buttonClass('primary')} onClick={run} disabled={loading}>
          {loading ? 'Analiz ediliyor' : 'CV’yi analiz et'}
        </button>
        <ErrorNotice message={error} onRetry={file ? run : undefined} />
      </section>
      {loading ? <LoadingBlock label="Özgeçmiş okunuyor" /> : null}
      {result ? (
        <div className="space-y-4">
          <section className="surface grid gap-4 p-4 md:grid-cols-3">
            <ScoreRing value={result.ats.formatting_score} label="Biçim skoru" note="ATS ürün sertifikası değildir" color="#FF783E" />
            <p className="text-sm md:col-span-2">{result.ats.disclaimer}</p>
          </section>
          <section className="grid gap-4 lg:grid-cols-2">
            <article className="surface p-4">
              <h2 className="mb-3 font-semibold">Bölümler</h2>
              <ul className="grid gap-2 sm:grid-cols-2">
                {Object.entries(result.sections ?? {}).map(([key, section]) => (
                  <li key={key} className="rounded-lg border border-[var(--app-line)] px-3 py-2 text-sm">
                    <span className="font-semibold">{sectionName(key)}</span>
                    <span className="mt-1 block muted">{section?.detected ? `Başlık var${section.heading ? `: ${section.heading}` : ''}` : 'Başlık tespit edilmedi'}</span>
                  </li>
                ))}
              </ul>
            </article>
            <article className="surface p-4">
              <h2 className="mb-3 font-semibold">Bütünlük</h2>
              <p className="text-sm">Bulunan: {(result.completeness?.present_sections ?? []).map(sectionName).join(', ') || '—'}</p>
              <p className="mt-2 text-sm">Eksik başlık: {(result.completeness?.missing_sections ?? []).map(sectionName).join(', ') || '—'}</p>
              <p className="mt-3 text-xs muted">Eksik başlık, bilginin özgeçmişte olmadığı anlamına gelmez.</p>
            </article>
          </section>
          <section className="grid gap-4 lg:grid-cols-3">
            <article className="surface p-4">
              <h2 className="mb-2 font-semibold">Eğitim</h2>
              <p className="text-sm">Bölüm: {result.education?.section_detected ? 'Var' : 'Tespit edilmedi'}</p>
              <p className="text-sm">Açık düzey: {result.education?.highest_level || 'Belirlenemedi'}</p>
              <ChipList items={result.education?.explicit_levels} empty="Açık derece ifadesi yok." />
            </article>
            <article className="surface p-4">
              <h2 className="mb-2 font-semibold">Deneyim</h2>
              <p className="text-sm">Bölüm: {result.experience?.section_detected ? 'Var' : 'Tespit edilmedi'}</p>
              <p className="text-sm">Yıl: {result.experience?.years ?? 'Belirlenemedi'}</p>
              <TextList items={result.experience?.explicit_phrases} empty="Sayılı deneyim ifadesi yok." />
            </article>
            <article className="surface p-4">
              <h2 className="mb-2 font-semibold">İletişim varlığı</h2>
              <ul className="space-y-1 text-sm">
                <li>E-posta: {result.contact?.email_present ? 'Var' : 'Yok'}</li>
                <li>Telefon: {result.contact?.phone_present ? 'Var' : 'Yok'}</li>
                <li>LinkedIn: {result.contact?.linkedin_present ? 'Var' : 'Yok'}</li>
              </ul>
              <p className="mt-2 text-xs muted">Değerler gösterilmez ve saklanmaz.</p>
            </article>
          </section>
          <section className="grid gap-4 lg:grid-cols-2">
            <article className="surface p-4">
              <h2 className="mb-2 font-semibold">Okunabilirlik</h2>
              <ul className="grid grid-cols-2 gap-2 text-sm">
                <li>Karakter: {result.readability?.character_count ?? '—'}</li>
                <li>Kelime: {result.readability?.word_count ?? '—'}</li>
                <li>Satır: {result.readability?.line_count ?? '—'}</li>
                <li>Uzun satır: {result.readability?.long_line_count ?? '—'}</li>
                <li>Harf oranı: {formatPercentRatio(result.readability?.letter_ratio)}</li>
                <li>Özel karakter: {formatPercentRatio(result.readability?.special_character_ratio)}</li>
              </ul>
              <p className="mt-3 text-sm">Sayfa: {result.page_count ?? '—'}</p>
              <p className="text-sm">Proje bölümü: {result.projects_detected ? 'Tespit edildi' : 'Tespit edilmedi'}</p>
              <p className="text-sm">Dil bölümü: {result.languages_detected ? 'Tespit edildi' : 'Tespit edilmedi'}</p>
              <p className="text-sm">Sertifika bölümü: {result.certifications_detected ? 'Tespit edildi' : 'Tespit edilmedi'}</p>
            </article>
            <article className="surface p-4">
              <h2 className="mb-2 font-semibold">Teknik yetenekler</h2>
              <ChipList items={result.technical_skills} empty="Katalog yeteneği tespit edilmedi." />
              <h3 className="mb-2 mt-4 text-sm font-semibold">Açık sertifikalar</h3>
              <ChipList items={result.explicit_certifications} empty="Açık sertifika adı yok." />
            </article>
          </section>
          <article className="surface p-4">
            <h2 className="mb-3 font-semibold">Yetenek kategorileri</h2>
            <CategoryChart data={categories} />
          </article>
          <section className="grid gap-4 lg:grid-cols-2">
            <article className="surface p-4">
              <h2 className="mb-2 font-semibold">Biçim kontrolleri</h2>
              <ul className="space-y-2 text-sm">
                {(result.ats.checks ?? []).map((check) => (
                  <li key={check.id}>
                    <span className="font-semibold">{check.passed ? 'Geçti' : 'Uyarı'}: {check.label}</span>
                    <span className="block muted">{check.detail}</span>
                  </li>
                ))}
              </ul>
            </article>
            <article className="surface p-4">
              <h2 className="mb-2 font-semibold">Öneriler ve uyarılar</h2>
              <TextList items={result.recommendations} empty="Öneri yok." />
              <div className="mt-3"><TextList items={result.warnings} empty="Uyarı yok." /></div>
              <p className="mt-3 text-xs muted">Yöntem: {result.method}. Biçim skoru {formatScore(result.ats.formatting_score)}.</p>
            </article>
          </section>
          <div className="flex flex-wrap gap-2">
            <button type="button" className={buttonClass('primary')} onClick={save}>Analizi kaydet</button>
            <button type="button" className={buttonClass('secondary')} onClick={report}>PDF rapor indir</button>
          </div>
        </div>
      ) : null}
    </div>
  )
}
