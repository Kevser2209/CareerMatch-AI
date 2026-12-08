import { Link, useParams } from 'react-router-dom'
import { MatchView } from '../components/MatchView'
import { PageHeader } from '../components/PageHeader'
import { EmptyState } from '../components/EmptyState'
import { ChipList, LearningCards, TextList } from '../components/InsightList'
import { ScoreRing } from '../components/ScoreRing'
import { useStore } from '../hooks/store-context'
import { SECTION_LABELS } from '../utils/constants'
import { formatScore } from '../utils/format'
import { buttonClass } from '../utils/styles'

export function MatchDetailPage() {
  const { id } = useParams()
  const { analyses } = useStore()
  const record = analyses.find((item) => item.id === id)
  if (!record) return <EmptyState title="Analiz bulunamadı" description="Kayıt silinmiş veya bu tarayıcıda yok." action={<Link className={buttonClass('primary')} to="/gecmis">Geçmişe dön</Link>} />
  return (
    <div className="space-y-4">
      <PageHeader eyebrow="İlan kaydı" title={record.position || 'İlan analizi'} description="PDF raporu için özgeçmişi ve ilan metnini analiz ekranında yeniden girin. Kaynak dosya geri yüklenemez." />
      <MatchView result={record} />
    </div>
  )
}

export function ResumeDetailPage() {
  const { id } = useParams()
  const { resumes } = useStore()
  const record = resumes.find((item) => item.id === id)
  if (!record) return <EmptyState title="CV kaydı bulunamadı" action={<Link className={buttonClass('primary')} to="/gecmis">Geçmişe dön</Link>} />
  return (
    <div className="space-y-4">
      <PageHeader eyebrow="CV kaydı" title="Özgeçmiş analizi" description="Rapor için dosyayı Akıllı CV ekranında yeniden seçin." />
      <article className="surface p-4">
        <ScoreRing value={record.ats?.formatting_score} label="Biçim skoru" note={record.ats?.disclaimer} />
        <div className="mt-4"><ChipList items={record.technical_skills} empty="Yetenek yok." /></div>
        <ul className="mt-4 grid gap-2 sm:grid-cols-2 text-sm">
          {Object.entries(record.sections ?? {}).map(([key, section]) => (
            <li key={key}>{SECTION_LABELS[key] || key}: {section?.detected ? 'Var' : 'Yok'}</li>
          ))}
        </ul>
        <p className="mt-3 text-sm">Eğitim: {record.education?.highest_level || 'Belirlenemedi'} · Deneyim yılı: {record.experience?.years ?? 'Belirlenemedi'}</p>
        <div className="mt-3"><TextList items={record.recommendations} empty="Öneri yok." /></div>
      </article>
    </div>
  )
}

export function ComparisonDetailPage() {
  const { id } = useParams()
  const { comparisons } = useStore()
  const record = comparisons.find((item) => item.id === id)
  if (!record) return <EmptyState title="Karşılaştırma bulunamadı" action={<Link className={buttonClass('primary')} to="/gecmis">Geçmişe dön</Link>} />
  return (
    <div className="space-y-4">
      <PageHeader eyebrow="Karşılaştırma kaydı" title="İlan sıralaması" description={`En yüksek örtüşme ${formatScore(record.metrics?.best_overall_score)}. PDF için kaynakları yeniden girin.`} />
      <LearningCards items={record.development_priorities} />
      {(record.results ?? []).map((item) => (
        <section key={item.rank}>
          <h2 className="mb-2 font-semibold">Sıra {item.rank}</h2>
          <MatchView result={item.match} />
        </section>
      ))}
    </div>
  )
}
