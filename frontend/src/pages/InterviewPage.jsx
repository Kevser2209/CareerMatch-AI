import { useMemo, useState } from 'react'
import { PageHeader } from '../components/PageHeader'
import { ErrorNotice, LoadingBlock } from '../components/Notice'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { useStore } from '../hooks/store-context'
import { useToast } from '../hooks/toast-context'
import { requestInterview, resolveErrorMessage } from '../services/api'
import { DIFFICULTY_LABELS, QUESTION_TYPE_LABELS } from '../utils/constants'
import { formatDateTime } from '../utils/format'
import { buttonClass } from '../utils/styles'

export function InterviewPage() {
  const { analyses, resumes, interviews, saveInterview, updateInterview, deleteInterview } = useStore()
  const { push } = useToast()
  const suggestions = useMemo(() => {
    const names = new Set()
    for (const analysis of analyses) for (const skill of analysis.resume_skills ?? []) names.add(skill)
    for (const resume of resumes) for (const skill of resume.technical_skills ?? []) names.add(skill)
    return [...names].sort((left, right) => left.localeCompare(right, 'tr')).slice(0, 24)
  }, [analyses, resumes])
  const [position, setPosition] = useState('')
  const [skills, setSkills] = useState([])
  const [draftSkill, setDraftSkill] = useState('')
  const [difficulty, setDifficulty] = useState('all')
  const [limit, setLimit] = useState(8)
  const [result, setResult] = useState(null)
  const [questions, setQuestions] = useState([])
  const [revealed, setRevealed] = useState({})
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [pendingDelete, setPendingDelete] = useState(null)

  function addSkill(value) {
    const skill = value.trim()
    if (!skill || skill.length > 80 || skills.includes(skill) || skills.length >= 40) return
    setSkills((current) => [...current, skill])
    setDraftSkill('')
  }

  async function generate(event) {
    event.preventDefault()
    const count = Number(limit)
    if (!Number.isInteger(count) || count < 1 || count > 20) {
      setError('Soru sayısı 1 ile 20 arasında olmalıdır.')
      return
    }
    setLoading(true)
    setError('')
    try {
      const response = await requestInterview({
        position: position.trim() || null,
        skills,
        difficulty,
        limit: count,
      })
      setResult(response)
      setQuestions(response.questions.map((item) => ({ ...item, practiced: false })))
      setRevealed({})
    } catch (caught) {
      setError(await resolveErrorMessage(caught))
    } finally {
      setLoading(false)
    }
  }

  function save() {
    if (!result) return
    saveInterview({
      position: result.position,
      skills: result.skills,
      difficulty: result.difficulty,
      method: result.method,
      warning: result.warning,
      matched_categories: result.matched_categories,
      questions,
    })
    push('Mülakat oturumu kaydedildi.', 'success')
  }

  const practiced = questions.filter((item) => item.practiced).length

  return (
    <div className="space-y-4">
      <PageHeader
        eyebrow="Mülakat stüdyosu"
        title="Soru hazırlığı"
        description="Sorular yerel bir şablon bankasından seçilir. Bir dil modeli soru üretmez."
      />
      <form className="surface space-y-4 p-4" onSubmit={generate}>
        <label className="block text-sm font-medium">Hedef pozisyon
          <input className="field mt-1" maxLength={120} value={position} onChange={(event) => setPosition(event.target.value)} />
        </label>
        <div>
          <p className="text-sm font-medium">Yetenekler</p>
          <div className="mt-2 flex flex-wrap gap-2">
            {suggestions.map((skill) => (
              <button key={skill} type="button" className="chip" onClick={() => addSkill(skill)}>{skill}</button>
            ))}
          </div>
          <div className="mt-3 flex gap-2">
            <input className="field" maxLength={80} aria-label="Yetenek ekle" value={draftSkill} onChange={(event) => setDraftSkill(event.target.value)} />
            <button type="button" className={buttonClass('secondary')} onClick={() => addSkill(draftSkill)}>Ekle</button>
          </div>
          <div className="mt-2 flex flex-wrap gap-2">
            {skills.map((skill) => (
              <button key={skill} type="button" className="chip" onClick={() => setSkills((current) => current.filter((item) => item !== skill))}>{skill} ×</button>
            ))}
          </div>
        </div>
        <div className="grid gap-3 md:grid-cols-2">
          <label className="text-sm font-medium">Zorluk
            <select className="field mt-1" value={difficulty} onChange={(event) => setDifficulty(event.target.value)}>
              {Object.entries(DIFFICULTY_LABELS).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
            </select>
          </label>
          <label className="text-sm font-medium">Soru sayısı
            <input className="field mt-1" type="number" min={1} max={20} value={limit} onChange={(event) => setLimit(event.target.value)} />
          </label>
        </div>
        <button type="submit" className={buttonClass('primary')} disabled={loading}>{loading ? 'Seçiliyor' : 'Soruları getir'}</button>
        <ErrorNotice message={error} onRetry={undefined} />
      </form>
      {loading ? <LoadingBlock label="Soru bankası seçiliyor" /> : null}
      {result ? (
        <section className="space-y-3">
          <article className="surface p-4 text-sm">
            <p>Yöntem: {result.method === 'template-based' ? 'Şablon bankası' : result.method}</p>
            <p className="muted">Eşleşen kategoriler: {(result.matched_categories ?? []).join(', ') || '—'}</p>
            {result.warning ? <p className="mt-2">{result.warning}</p> : null}
            <p className="mt-2">Oturum ilerlemesi: {practiced}/{questions.length}</p>
            <button type="button" className={`${buttonClass('primary')} mt-3`} onClick={save}>Oturumu kaydet</button>
          </article>
          {questions.map((question) => (
            <article key={question.id} className="surface p-4">
              <p className="text-xs font-semibold uppercase tracking-wide text-primary">
                {QUESTION_TYPE_LABELS[question.type] || question.type} · {DIFFICULTY_LABELS[question.difficulty] || question.difficulty} · {question.category}
              </p>
              <h2 className="mt-2 text-base font-semibold">{question.prompt}</h2>
              <div className="mt-3 flex flex-wrap gap-2">
                <button type="button" className={buttonClass('secondary')} onClick={() => setRevealed((current) => ({ ...current, [question.id]: !current[question.id] }))}>
                  {revealed[question.id] ? 'Konuları gizle' : 'Beklenen konuları göster'}
                </button>
                <label className="inline-flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={question.practiced}
                    onChange={() => setQuestions((current) => current.map((item) => item.id === question.id ? { ...item, practiced: !item.practiced } : item))}
                  />
                  Çalışıldı
                </label>
              </div>
              {revealed[question.id] ? <p className="mt-3 text-sm muted">{(question.expected_topics ?? []).join(' · ') || 'Konu başlığı yok.'}</p> : null}
            </article>
          ))}
        </section>
      ) : null}
      <section className="space-y-3">
        <h2 className="text-lg font-semibold">Kayıtlı oturumlar</h2>
        {interviews.length === 0 ? <p className="text-sm muted">Kayıtlı oturum yok.</p> : null}
        {interviews.map((session) => {
          const done = session.questions.filter((item) => item.practiced).length
          return (
            <article key={session.id} className="surface p-4 text-sm">
              <p className="font-semibold">{session.position || 'Pozisyon belirtilmedi'}</p>
              <p className="muted">{formatDateTime(session.createdAt)} · {done}/{session.questions.length} çalışıldı · {session.method}</p>
              <ul className="mt-3 space-y-2">
                {session.questions.map((question) => (
                  <li key={question.id}>
                    <label className="flex gap-2">
                      <input
                        type="checkbox"
                        checked={question.practiced === true}
                        onChange={() => updateInterview(session.id, session.questions.map((item) => item.id === question.id ? { ...item, practiced: !item.practiced } : item))}
                      />
                      <span>{question.prompt}</span>
                    </label>
                  </li>
                ))}
              </ul>
              <button type="button" className={`${buttonClass('ghost')} mt-2`} onClick={() => setPendingDelete(session)}>Oturumu sil</button>
            </article>
          )
        })}
      </section>
      {pendingDelete ? (
        <ConfirmDialog
          title="Oturum silinsin mi?"
          message="Bu mülakat oturumu tarayıcıdan kaldırılacak."
          confirmLabel="Sil"
          onClose={() => setPendingDelete(null)}
          onConfirm={() => {
            deleteInterview(pendingDelete.id)
            setPendingDelete(null)
          }}
        />
      ) : null}
    </div>
  )
}
