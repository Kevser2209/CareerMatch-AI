import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { PageHeader } from '../components/PageHeader'
import { FileDrop } from '../components/FileDrop'
import { MatchView } from '../components/MatchView'
import { ErrorNotice, LoadingBlock } from '../components/Notice'
import { useStore } from '../hooks/store-context'
import { useToast } from '../hooks/toast-context'
import { analyzeJobMatch, downloadMatchReport, resolveErrorMessage } from '../services/api'
import { MAX_JOB_CHARS, MAX_LABEL_CHARS } from '../utils/constants'
import { buttonClass } from '../utils/styles'

const EMPTY = { company: '', position: '', job: '' }

export function JobMatchPage() {
  const navigate = useNavigate()
  const { saveAnalysis, addApplicationFromAnalysis } = useStore()
  const { push } = useToast()
  const [file, setFile] = useState(null)
  const [form, setForm] = useState(EMPTY)
  const [result, setResult] = useState(null)
  const [savedId, setSavedId] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const abortRef = useRef(null)

  useEffect(() => () => abortRef.current?.abort(), [])

  function update(key, value) {
    setForm((current) => ({ ...current, [key]: value }))
  }

  async function run(event) {
    event.preventDefault()
    if (!file) {
      setError('Devam etmek için bir PDF seçin.')
      return
    }
    if (!form.job.trim()) {
      setError('İş ilanı metni boş olamaz.')
      return
    }
    if (form.job.trim().length > MAX_JOB_CHARS) {
      setError(`İş ilanı metni en fazla ${MAX_JOB_CHARS} karakter olabilir.`)
      return
    }
    abortRef.current?.abort()
    const controller = new AbortController()
    abortRef.current = controller
    setLoading(true)
    setError('')
    setSavedId(null)
    try {
      const next = await analyzeJobMatch({
        file,
        jobDescription: form.job.trim(),
        company: form.company,
        position: form.position,
      }, { signal: controller.signal })
      setResult(next)
    } catch (caught) {
      const message = await resolveErrorMessage(caught)
      if (message) setError(message)
    } finally {
      setLoading(false)
    }
  }

  function save() {
    if (!result) return
    const outcome = saveAnalysis(result)
    setSavedId(outcome.record.id)
    push(outcome.created ? 'Analiz kaydedildi.' : 'Bu analiz zaten geçmişte kayıtlı.', outcome.created ? 'success' : 'info')
  }

  function track() {
    if (!result) return
    let id = savedId
    if (!id) {
      const outcome = saveAnalysis(result)
      id = outcome.record.id
      setSavedId(id)
    }
    const outcome = addApplicationFromAnalysis(result.analysis, id)
    push(outcome.created ? 'Başvurulara eklendi.' : 'Bu analiz zaten başvurularda kayıtlı.', outcome.created ? 'success' : 'info')
    if (outcome.created) navigate('/basvurular')
  }

  async function report() {
    if (!file || !form.job.trim()) {
      push('PDF raporu için özgeçmişi ve ilan metnini yeniden girin. Bunlar saklanmıyor.', 'error')
      return
    }
    try {
      await downloadMatchReport({
        file,
        jobDescription: form.job.trim(),
        company: form.company,
        position: form.position,
      })
      push('PDF rapor indirildi.', 'success')
    } catch (caught) {
      push(await resolveErrorMessage(caught), 'error')
    }
  }

  return (
    <div className="space-y-4">
      <PageHeader
        eyebrow="İlan analizi"
        title="İş ilanı eşleştirme"
        description="Genel skor sezgisel örtüşmedir. Anlamsal benzerlik ayrı gösterilir ve işe alım olasılığı değildir."
      />
      <form className="surface space-y-4 p-4" onSubmit={run}>
        <FileDrop file={file} onFile={setFile} disabled={loading} />
        <div className="grid gap-3 md:grid-cols-2">
          <label className="text-sm font-medium">Şirket
            <input className="field mt-1" maxLength={MAX_LABEL_CHARS} value={form.company} onChange={(event) => update('company', event.target.value)} />
          </label>
          <label className="text-sm font-medium">Pozisyon
            <input className="field mt-1" maxLength={MAX_LABEL_CHARS} value={form.position} onChange={(event) => update('position', event.target.value)} />
          </label>
        </div>
        <label className="block text-sm font-medium">İş ilanı
          <textarea className="field mt-1 min-h-36" required maxLength={MAX_JOB_CHARS} value={form.job} onChange={(event) => update('job', event.target.value)} onInvalid={(event) => event.target.setCustomValidity('İş ilanı metni boş olamaz.')} onInput={(event) => event.target.setCustomValidity('')} />
        </label>
        <button type="submit" className={buttonClass('primary')} disabled={loading}>{loading ? 'Analiz ediliyor' : 'Analiz et'}</button>
        <ErrorNotice message={error} onRetry={file && form.job.trim() ? () => run({ preventDefault() {} }) : undefined} />
      </form>
      {loading ? <LoadingBlock /> : null}
      {result ? (
        <>
          <div className="flex flex-wrap gap-2">
            <button type="button" className={buttonClass('primary')} onClick={save}>Analizi kaydet</button>
            <button type="button" className={buttonClass('secondary')} onClick={track}>Başvurularıma ekle</button>
          </div>
          <MatchView result={result} onReport={report} reportNote="Rapor, bellekteki PDF ve ilan metniyle üretilir." />
        </>
      ) : null}
    </div>
  )
}
