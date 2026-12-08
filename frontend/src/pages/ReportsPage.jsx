import { Link } from 'react-router-dom'
import { PageHeader } from '../components/PageHeader'
import { ScoreHistoryChart, SkillBarChart, StatusChart } from '../components/Charts'
import { SkillDot } from '../components/DataMarks'
import { useStore } from '../hooks/store-context'
import { useToast } from '../hooks/toast-context'
import { developmentTopics, scoreHistory, statusCounts } from '../utils/analytics'
import { buildSkillChart } from '../utils/analysis'
import { csvEscape, formatScore } from '../utils/format'
import { STATUS_LABELS } from '../utils/constants'
import { buttonClass } from '../utils/styles'

function downloadText(filename, content) {
  const blob = new Blob([content], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

export function ReportsPage() {
  const { analyses, applications } = useStore()
  const { push } = useToast()
  const priorities = developmentTopics(analyses)

  function exportLocal() {
    const header = ['kayit', 'tarih', 'sirket', 'pozisyon', 'durum', 'genel_skor', 'tfidf', 'kapsam', 'anlamsal']
    const rows = [
      header.map(csvEscape).join(','),
      ...analyses.map((item) => [
        'ilan',
        item.createdAt || '',
        item.company || '',
        item.position || '',
        '',
        formatScore(item.overall_score),
        formatScore(item.textual_similarity),
        formatScore(item.skill_match_score),
        formatScore(item.semantic_similarity),
      ].map(csvEscape).join(',')),
      ...applications.map((item) => [
        'basvuru',
        item.appliedAt || '',
        item.company,
        item.position,
        STATUS_LABELS[item.status] || item.status,
        formatScore(item.matchScore),
        '',
        '',
        '',
      ].map(csvEscape).join(',')),
    ]
    downloadText('careermatch-yerel-veri.csv', `\uFEFF${rows.join('\n')}`)
    push('Yerel CSV indirildi.', 'success')
  }

  return (
    <div className="space-y-4">
      <PageHeader
        eyebrow="Raporlar"
        title="Analitik"
        description="Grafikler kayıtlı veriden gelir. Backend PDF’i, özgeçmiş dosyası hâlâ bellekteyken ilgili analiz ekranından indirilir."
        actions={<button type="button" className={buttonClass('primary')} onClick={exportLocal}>Yerel CSV indir</button>}
      />
      <section className="grid gap-4 lg:grid-cols-2">
        <article className="surface p-4"><h2 className="mb-3 font-semibold">Örtüşme eğilimi</h2><ScoreHistoryChart data={scoreHistory(analyses)} /></article>
        <article className="surface p-4"><h2 className="mb-3 font-semibold">Başvuru durumları</h2><StatusChart data={statusCounts(applications)} /></article>
      </section>
      <article className="surface p-4">
        <h2 className="mb-3 font-semibold">Yetenek sıklığı</h2>
        <SkillBarChart data={buildSkillChart(analyses)} />
      </article>
      <article className="surface p-4">
        <h2 className="mb-3 font-semibold">Gelişim öncelikleri</h2>
        {priorities.length ? (
          <ol className="space-y-2 text-sm">
            {priorities.map((item, index) => <li key={item.topic}><SkillDot name={`${item.topic}.`} index={index} /> {item.reason}</li>)}
          </ol>
        ) : <p className="text-sm muted">Kayıtlı öncelik yok.</p>}
      </article>
      <section className="grid gap-3 md:grid-cols-3">
        <Link className="surface lift p-4" to="/cv"><h2 className="font-semibold">CV PDF raporu</h2><p className="mt-1 text-sm muted">Dosyayı yeniden seçmeniz gerekir.</p></Link>
        <Link className="surface lift p-4" to="/eslesme"><h2 className="font-semibold">İlan PDF raporu</h2><p className="mt-1 text-sm muted">PDF ve ilan metni bellekte olmalıdır.</p></Link>
        <Link className="surface lift p-4" to="/karsilastirma"><h2 className="font-semibold">Karşılaştırma PDF ve CSV</h2><p className="mt-1 text-sm muted">Kaynak dosya geri getirilemez.</p></Link>
      </section>
    </div>
  )
}
