import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { PageHeader } from '../components/PageHeader'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { EmptyState } from '../components/EmptyState'
import { useStore } from '../hooks/store-context'
import { formatDateTime } from '../utils/format'
import { buttonClass } from '../utils/styles'
import { ScoreBar, SkillDot } from '../components/DataMarks'

export function HistoryPage() {
  const { analyses, resumes, comparisons, deleteAnalysis, deleteResume, deleteComparison } = useStore()
  const [kind, setKind] = useState('all')
  const [query, setQuery] = useState('')
  const [sort, setSort] = useState('new')
  const [view, setView] = useState('cards')
  const [pending, setPending] = useState(null)

  const rows = useMemo(() => {
    const items = [
      ...analyses.map((item) => ({
        id: item.id,
        kind: 'match',
        label: 'İlan',
        title: item.position || 'İlan analizi',
        detail: item.company || 'Şirket yok',
        score: item.overall_score,
        at: item.createdAt,
        href: `/gecmis/${item.id}`,
        search: `${item.company || ''} ${item.position || ''} ${(item.resume_skills || []).join(' ')}`,
      })),
      ...resumes.map((item) => ({
        id: item.id,
        kind: 'resume',
        label: 'CV',
        title: 'Özgeçmiş analizi',
        detail: `${item.technical_skills?.length ?? 0} yetenek`,
        score: item.ats?.formatting_score ?? null,
        at: item.createdAt,
        href: `/gecmis/cv/${item.id}`,
        search: (item.technical_skills || []).join(' '),
      })),
      ...comparisons.map((item) => ({
        id: item.id,
        kind: 'comparison',
        label: 'Karşılaştırma',
        title: `${item.metrics?.job_count ?? item.results?.length ?? 0} ilan`,
        detail: 'Örtüşme sıralaması',
        score: item.metrics?.best_overall_score ?? null,
        at: item.createdAt,
        href: `/gecmis/karsilastirma/${item.id}`,
        search: (item.results || []).map((row) => `${row.match?.analysis?.company || ''} ${row.match?.analysis?.position || ''}`).join(' '),
      })),
    ]
    const text = query.trim().toLocaleLowerCase('tr')
    return items
      .filter((item) => (kind === 'all' || item.kind === kind) && (!text || item.search.toLocaleLowerCase('tr').includes(text)))
      .sort((left, right) => {
        if (sort === 'score') return (right.score ?? -1) - (left.score ?? -1)
        return (right.at || '').localeCompare(left.at || '')
      })
  }, [analyses, resumes, comparisons, kind, query, sort])

  function remove(item) {
    if (item.kind === 'resume') deleteResume(item.id)
    else if (item.kind === 'comparison') deleteComparison(item.id)
    else deleteAnalysis(item.id)
    setPending(null)
  }

  return (
    <div className="space-y-4">
      <PageHeader
        eyebrow="Geçmiş"
        title="Kayıtlı analizler"
        description="Yalnızca kaydettiğiniz yapılandırılmış sonuçlar listelenir."
        actions={
          <>
            <button type="button" className={buttonClass(view === 'cards' ? 'primary' : 'secondary')} onClick={() => setView('cards')}>Kart</button>
            <button type="button" className={buttonClass(view === 'table' ? 'primary' : 'secondary')} onClick={() => setView('table')}>Tablo</button>
          </>
        }
      />
      <div className="grid gap-3 md:grid-cols-3">
        <input className="field" aria-label="Analiz ara" placeholder="Şirket, pozisyon veya yetenek" value={query} onChange={(event) => setQuery(event.target.value)} />
        <select className="field" aria-label="Tür" value={kind} onChange={(event) => setKind(event.target.value)}>
          <option value="all">Tümü</option>
          <option value="match">İlan</option>
          <option value="resume">CV</option>
          <option value="comparison">Karşılaştırma</option>
        </select>
        <select className="field" aria-label="Sıralama" value={sort} onChange={(event) => setSort(event.target.value)}>
          <option value="new">En yeni</option>
          <option value="score">Skora göre</option>
        </select>
      </div>
      {rows.length === 0 ? <EmptyState title="Kayıt bulunamadı" description="Filtreyi değiştirin veya bir analizi kaydedin." /> : null}
      {view === 'cards' ? (
        <div className="grid gap-3 md:grid-cols-2">
          {rows.map((item) => (
            <article key={`${item.kind}-${item.id}`} className="surface lift p-4">
              <p className="chip">{item.label}</p>
              <h2 className="mt-2 font-semibold"><Link to={item.href}>{item.title}</Link></h2>
              <p className="text-sm muted"><SkillDot name={item.detail} index={item.kind === 'resume' ? 1 : item.kind === 'comparison' ? 2 : 0} /></p>
              <div className="mt-3 max-w-48"><ScoreBar value={item.score} /></div>
              <p className="mt-2 text-xs muted">{formatDateTime(item.at)}</p>
              <button type="button" className={`${buttonClass('ghost')} mt-2`} onClick={() => setPending(item)}>Sil</button>
            </article>
          ))}
        </div>
      ) : null}
      {view === 'table' && rows.length > 0 ? (
        <div className="overflow-x-auto surface">
          <table className="data-table min-w-[40rem]">
            <thead>
              <tr>
                <th>Tür</th>
                <th>Başlık</th>
                <th><button type="button" onClick={() => setSort('score')}>Skor</button></th>
                <th><button type="button" onClick={() => setSort('new')}>Tarih</button></th>
                <th>İşlem</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((item, index) => (
                <tr key={`${item.kind}-${item.id}`}>
                  <td><span className="chip">{item.label}</span></td>
                  <td><Link to={item.href}>{item.title}</Link><span className="mt-1 block"><SkillDot name={item.detail} index={index} /></span></td>
                  <td><ScoreBar value={item.score} /></td>
                  <td>{formatDateTime(item.at)}</td>
                  <td><button type="button" className={buttonClass('ghost')} onClick={() => setPending(item)}>Sil</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
      {pending ? (
        <ConfirmDialog
          title="Kayıt silinsin mi?"
          message="Bu analiz yalnızca bu tarayıcıdaki geçmişten kaldırılacak."
          confirmLabel="Sil"
          onClose={() => setPending(null)}
          onConfirm={() => remove(pending)}
        />
      ) : null}
    </div>
  )
}
