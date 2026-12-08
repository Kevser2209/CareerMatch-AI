import { useEffect, useRef, useState } from 'react'
import { PageHeader } from '../components/PageHeader'
import { FileDrop } from '../components/FileDrop'
import { GroupedScoreChart } from '../components/Charts'
import { ChipList, LearningCards } from '../components/InsightList'
import { ErrorNotice, LoadingBlock } from '../components/Notice'
import { MatchView } from '../components/MatchView'
import { useStore } from '../hooks/store-context'
import { useToast } from '../hooks/toast-context'
import {
  compareJobPostings,
  downloadComparisonCsv,
  downloadComparisonReport,
  resolveErrorMessage,
} from '../services/api'
import { MAX_JOB_CHARS, MAX_LABEL_CHARS } from '../utils/constants'
import { formatScore } from '../utils/format'
import { ScoreBar } from '../components/DataMarks'
import { buttonClass } from '../utils/styles'

function blankJob() {
  return { company: '', position: '', job_description: '' }
}

export function ComparePage() {
  const { saveComparison } = useStore()
  const { push } = useToast()
  const [file, setFile] = useState(null)
  const [jobs, setJobs] = useState([blankJob(), blankJob()])
  const [result, setResult] = useState(null)
  const [open, setOpen] = useState(0)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const abortRef = useRef(null)
  const payloadRef = useRef([])

  useEffect(() => () => abortRef.current?.abort(), [])

  function updateJob(index, key, value) {
    setJobs((current) => current.map((item, itemIndex) => (itemIndex === index ? { ...item, [key]: value } : item)))
  }

  async function run(event) {
    event.preventDefault()
    if (!file) {
      setError('Devam etmek için bir PDF seçin.')
      return
    }
    if (jobs.length < 2 || jobs.length > 5) {
      setError('Karşılaştırma için 2 ile 5 arasında iş ilanı gönderin.')
      return
    }
    if (jobs.some((item) => !item.job_description.trim())) {
      setError('Her ilan metni dolu olmalıdır.')
      return
    }
    const payload = jobs.map((item) => ({
      job_description: item.job_description.trim(),
      company: item.company.trim() || null,
      position: item.position.trim() || null,
    }))
    abortRef.current?.abort()
    const controller = new AbortController()
    abortRef.current = controller
    setLoading(true)
    setError('')
    try {
      const next = await compareJobPostings({ file, jobs: payload }, { signal: controller.signal })
      payloadRef.current = payload
      setResult(next)
      setOpen(0)
    } catch (caught) {
      const message = await resolveErrorMessage(caught)
      if (message) setError(message)
    } finally {
      setLoading(false)
    }
  }

  async function exportFile(kind) {
    if (!file || payloadRef.current.length < 2) {
      push('Dışa aktarma için özgeçmişi ve ilan metinlerini yeniden girin. Bunlar saklanmıyor.', 'error')
      return
    }
    try {
      if (kind === 'pdf') await downloadComparisonReport(file, payloadRef.current)
      else await downloadComparisonCsv(file, payloadRef.current)
      push(kind === 'pdf' ? 'PDF rapor indirildi.' : 'CSV indirildi.', 'success')
    } catch (caught) {
      push(await resolveErrorMessage(caught), 'error')
    }
  }

  const chart = (result?.results ?? []).map((item) => ({
    name: item.match.analysis.position || item.match.analysis.company || `İlan ${item.rank}`,
    genel: item.match.analysis.overall_score,
    metin: item.match.analysis.textual_similarity,
    kapsam: item.match.analysis.skill_match_score,
    anlamsal: typeof item.match.semantic_similarity === 'number' ? item.match.semantic_similarity : undefined,
  }))

  return (
    <div className="space-y-4">
      <PageHeader
        eyebrow="Karşılaştırma"
        title="Birden fazla ilan"
        description="Aynı özgeçmiş 2 ile 5 ilanla sıralanır. Sıra, işe alım olasılığı değil örtüşme skorudur."
      />
      <form className="surface space-y-4 p-4" onSubmit={run}>
        <FileDrop file={file} onFile={setFile} disabled={loading} />
        {jobs.map((job, index) => (
          <fieldset key={index} className="rounded-xl border border-[var(--app-line)] p-3">
            <legend className="px-1 text-sm font-semibold">İlan {index + 1}</legend>
            <div className="grid gap-3 md:grid-cols-2">
              <input className="field" placeholder="Şirket" maxLength={MAX_LABEL_CHARS} aria-label={`İlan ${index + 1} şirketi`} value={job.company} onChange={(event) => updateJob(index, 'company', event.target.value)} />
              <input className="field" placeholder="Pozisyon" maxLength={MAX_LABEL_CHARS} aria-label={`İlan ${index + 1} pozisyonu`} value={job.position} onChange={(event) => updateJob(index, 'position', event.target.value)} />
            </div>
            <textarea className="field mt-3 min-h-28" required maxLength={MAX_JOB_CHARS} aria-label={`İlan ${index + 1} metni`} placeholder="İş ilanı metni" value={job.job_description} onChange={(event) => updateJob(index, 'job_description', event.target.value)} />
          </fieldset>
        ))}
        <div className="flex flex-wrap gap-2">
          <button type="button" className={buttonClass('secondary')} disabled={jobs.length >= 5} onClick={() => setJobs((current) => [...current, blankJob()])}>İlan ekle</button>
          <button type="button" className={buttonClass('ghost')} disabled={jobs.length <= 2} onClick={() => setJobs((current) => current.slice(0, -1))}>Son ilanı çıkar</button>
          <button type="submit" className={buttonClass('primary')} disabled={loading}>{loading ? 'Karşılaştırılıyor' : 'Karşılaştır'}</button>
        </div>
        <ErrorNotice message={error} onRetry={undefined} />
      </form>
      {loading ? <LoadingBlock label="İlanlar karşılaştırılıyor" /> : null}
      {result ? (
        <div className="space-y-4">
          <div className="flex flex-wrap gap-2">
            <button type="button" className={buttonClass('primary')} onClick={() => {
              const outcome = saveComparison(result)
              push(outcome.created ? 'Karşılaştırma kaydedildi.' : 'Bu karşılaştırma zaten kayıtlı.', outcome.created ? 'success' : 'info')
            }}>Kaydet</button>
            <button type="button" className={buttonClass('secondary')} onClick={() => exportFile('pdf')}>PDF indir</button>
            <button type="button" className={buttonClass('secondary')} onClick={() => exportFile('csv')}>CSV indir</button>
          </div>
          <section className="grid gap-3 md:grid-cols-3">
            <article className="surface p-4"><p className="text-xs muted">En yüksek örtüşme</p><p className="text-2xl font-semibold">{formatScore(result.metrics.best_overall_score)}</p></article>
            <article className="surface p-4"><p className="text-xs muted">En düşük örtüşme</p><p className="text-2xl font-semibold">{formatScore(result.metrics.lowest_overall_score)}</p></article>
            <article className="surface p-4"><p className="text-xs muted">Skor aralığı</p><p className="text-2xl font-semibold">{formatScore(result.metrics.score_spread)}</p></article>
          </section>
          <section className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {result.results.map((item) => (
              <button key={item.rank} type="button" className="surface lift p-4 text-left" onClick={() => setOpen(item.rank - 1)}>
                <p className="text-xs font-semibold text-primary">Sıra {item.rank}</p>
                <p className="font-semibold">{item.match.analysis.position || 'Pozisyon yok'}</p>
                <p className="text-sm muted">{item.match.analysis.company || 'Şirket yok'}</p>
                <p className="mt-2 text-xl font-semibold">{formatScore(item.match.analysis.overall_score)}</p>
                <p className="text-xs muted">Anlamsal: {formatScore(item.match.semantic_similarity)}</p>
              </button>
            ))}
          </section>
          <article className="surface p-4">
            <h2 className="mb-3 font-semibold">Skor karşılaştırması</h2>
            <GroupedScoreChart data={chart} />
            <p className="mt-2 text-xs muted">Anlamsal skor null ise çubuk çizilmez. Bu bir işe alım olasılığı değildir.</p>
          </article>
          <section className="grid gap-4 lg:grid-cols-2">
            <article className="surface p-4">
              <h2 className="mb-2 font-semibold">Ortak istenen yetenekler</h2>
              <ChipList items={result.common_requested_skills} empty="Tüm ilanlarda ortak katalog yeteneği yok." />
            </article>
            <article className="surface p-4">
              <h2 className="mb-2 font-semibold">Sık görülmeyen gereksinimler</h2>
              <ChipList items={(result.frequent_undetected_skills ?? []).map((item) => `${item.skill} (${item.count})`)} empty="Sık tekrarlayan eksik gereksinim yok." />
            </article>
          </section>
          <article className="surface p-4">
            <h2 className="mb-3 font-semibold">Gelişim öncelikleri</h2>
            <LearningCards items={result.development_priorities} />
            <div className="mt-3"><ChipList items={result.notes} empty="" /></div>
          </article>
          <div className="overflow-x-auto surface">
            <table className="data-table min-w-[40rem]">
              <thead>
                <tr>
                  <th>Sıra</th>
                  <th>Pozisyon</th>
                  <th>Genel</th>
                  <th>TF-IDF</th>
                  <th>Kapsam</th>
                  <th>Anlamsal</th>
                </tr>
              </thead>
              <tbody>
                {result.results.map((item) => (
                  <tr key={item.rank}>
                    <td>{item.rank}</td>
                    <td>{item.match.analysis.position || item.match.analysis.company || '—'}</td>
                    <td><ScoreBar value={item.match.analysis.overall_score} /></td>
                    <td>{formatScore(item.match.analysis.textual_similarity)}</td>
                    <td>{formatScore(item.match.analysis.skill_match_score)}</td>
                    <td>{formatScore(item.match.semantic_similarity)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {result.results[open] ? <MatchView result={result.results[open].match} /> : null}
        </div>
      ) : null}
    </div>
  )
}
