import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { PageHeader } from '../components/PageHeader'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { EmptyState } from '../components/EmptyState'
import { useStore } from '../hooks/store-context'
import { useToast } from '../hooks/toast-context'
import { APPLICATION_STATUSES, MAX_LABEL_CHARS, MAX_NOTES_CHARS, PRIORITIES, STATUS_LABELS } from '../utils/constants'
import { formatDay, todayInputValue } from '../utils/format'
import { cleanUrl } from '../utils/validation'
import { buttonClass } from '../utils/styles'
import { ScoreBar, StatusPill } from '../components/DataMarks'

const EMPTY = {
  company: '',
  position: '',
  appliedAt: '',
  interviewAt: '',
  jobUrl: '',
  matchScore: '',
  status: 'planned',
  priority: 'normal',
  notes: '',
}

export function ApplicationsPage() {
  const { applications, addApplication, updateApplication, deleteApplication } = useStore()
  const { push } = useToast()
  const [query, setQuery] = useState('')
  const [status, setStatus] = useState('all')
  const [sort, setSort] = useState('updated')
  const [view, setView] = useState('board')
  const [draft, setDraft] = useState({ ...EMPTY, appliedAt: todayInputValue() })
  const [editing, setEditing] = useState(null)
  const [pendingDelete, setPendingDelete] = useState(null)
  const [formError, setFormError] = useState('')

  const visible = useMemo(() => {
    const text = query.trim().toLocaleLowerCase('tr')
    const filtered = applications.filter((item) => {
      const haystack = `${item.company} ${item.position} ${item.notes}`.toLocaleLowerCase('tr')
      return (status === 'all' || item.status === status) && (!text || haystack.includes(text))
    })
    const priorityRank = { high: 0, normal: 1, low: 2 }
    return filtered.sort((left, right) => {
      if (sort === 'company') return left.company.localeCompare(right.company, 'tr')
      if (sort === 'score') return (right.matchScore ?? -1) - (left.matchScore ?? -1)
      if (sort === 'priority') return (priorityRank[left.priority] ?? 9) - (priorityRank[right.priority] ?? 9)
      if (sort === 'interview') return (left.interviewAt || '9999').localeCompare(right.interviewAt || '9999')
      return (right.updatedAt || '').localeCompare(left.updatedAt || '')
    })
  }, [applications, query, status, sort])

  function readForm(source) {
    const company = source.company.trim()
    const position = source.position.trim()
    if (!company || !position) return 'Şirket ve pozisyon zorunludur.'
    const url = cleanUrl(source.jobUrl || '')
    if (url === null) return 'İş ilanı bağlantısı http veya https ile başlamalıdır.'
    let matchScore = null
    const rawScore = source.matchScore
    if (rawScore !== null && rawScore !== undefined && String(rawScore).trim() !== '') {
      const numeric = Number(String(rawScore).replace(',', '.'))
      if (!Number.isFinite(numeric) || numeric < 0 || numeric > 100) return 'Skor 0 ile 100 arasında olmalıdır.'
      matchScore = numeric
    }
    return {
      company,
      position,
      appliedAt: source.appliedAt || todayInputValue(),
      interviewAt: source.interviewAt || '',
      jobUrl: url,
      matchScore,
      status: source.status,
      priority: source.priority,
      notes: source.notes.trim(),
    }
  }

  function create(event) {
    event.preventDefault()
    const parsed = readForm(draft)
    if (typeof parsed === 'string') {
      setFormError(parsed)
      return
    }
    setFormError('')
    addApplication(parsed)
    setDraft({ ...EMPTY, appliedAt: todayInputValue() })
    push('Başvuru eklendi.', 'success')
  }

  function saveEdit(event) {
    event.preventDefault()
    const parsed = readForm(editing)
    if (typeof parsed === 'string') {
      setFormError(parsed)
      return
    }
    updateApplication(editing.id, parsed)
    setEditing(null)
    setFormError('')
    push('Başvuru güncellendi.', 'success')
  }

  function onDrop(event, nextStatus) {
    event.preventDefault()
    const id = event.dataTransfer.getData('text/plain')
    if (id) updateApplication(id, { status: nextStatus })
  }

  return (
    <div className="space-y-4">
      <PageHeader
        eyebrow="Başvuru yönetimi"
        title="Başvurular"
        description="Kayıtlar bu tarayıcıda durur. İlan metni ve özgeçmiş dosyası istenmez."
        actions={
          <>
            <button type="button" className={buttonClass(view === 'board' ? 'primary' : 'secondary')} onClick={() => setView('board')}>Pano</button>
            <button type="button" className={buttonClass(view === 'table' ? 'primary' : 'secondary')} onClick={() => setView('table')}>Tablo</button>
          </>
        }
      />
      <form className="surface grid gap-3 p-4 md:grid-cols-2" onSubmit={create}>
        <label className="text-sm font-medium">Şirket
          <input className="field mt-1" required maxLength={MAX_LABEL_CHARS} value={draft.company} onChange={(event) => setDraft({ ...draft, company: event.target.value })} onInvalid={(event) => event.target.setCustomValidity('Şirket adı zorunludur.')} onInput={(event) => event.target.setCustomValidity('')} />
        </label>
        <label className="text-sm font-medium">Pozisyon
          <input className="field mt-1" required maxLength={MAX_LABEL_CHARS} value={draft.position} onChange={(event) => setDraft({ ...draft, position: event.target.value })} onInvalid={(event) => event.target.setCustomValidity('Pozisyon zorunludur.')} onInput={(event) => event.target.setCustomValidity('')} />
        </label>
        <label className="text-sm font-medium">Başvuru tarihi
          <input className="field mt-1" type="date" value={draft.appliedAt} onChange={(event) => setDraft({ ...draft, appliedAt: event.target.value })} />
        </label>
        <label className="text-sm font-medium">Mülakat tarihi
          <input className="field mt-1" type="date" value={draft.interviewAt} onChange={(event) => setDraft({ ...draft, interviewAt: event.target.value })} />
        </label>
        <label className="text-sm font-medium">İlan bağlantısı
          <input className="field mt-1" type="url" inputMode="url" maxLength={300} value={draft.jobUrl} onChange={(event) => setDraft({ ...draft, jobUrl: event.target.value })} />
        </label>
        <label className="text-sm font-medium">Örtüşme skoru
          <input className="field mt-1" inputMode="decimal" value={draft.matchScore} onChange={(event) => setDraft({ ...draft, matchScore: event.target.value })} />
        </label>
        <label className="text-sm font-medium">Durum
          <select className="field mt-1" value={draft.status} onChange={(event) => setDraft({ ...draft, status: event.target.value })}>
            {APPLICATION_STATUSES.map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}
          </select>
        </label>
        <label className="text-sm font-medium">Öncelik
          <select className="field mt-1" value={draft.priority} onChange={(event) => setDraft({ ...draft, priority: event.target.value })}>
            {PRIORITIES.map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}
          </select>
        </label>
        <label className="text-sm font-medium md:col-span-2">Not
          <textarea className="field mt-1 min-h-20" maxLength={MAX_NOTES_CHARS} value={draft.notes} onChange={(event) => setDraft({ ...draft, notes: event.target.value })} />
        </label>
        {formError && !editing ? <p className="text-sm text-pink-600 md:col-span-2" role="alert">{formError}</p> : null}
        <button type="submit" className={buttonClass('primary')}>Başvuru ekle</button>
      </form>

      <div className="grid gap-3 md:grid-cols-3">
        <input className="field" placeholder="Şirket, pozisyon veya not ara" aria-label="Başvuru ara" value={query} onChange={(event) => setQuery(event.target.value)} />
        <select className="field" aria-label="Durum süzgeci" value={status} onChange={(event) => setStatus(event.target.value)}>
          <option value="all">Tüm durumlar</option>
          {APPLICATION_STATUSES.map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}
        </select>
        <select className="field" aria-label="Sıralama" value={sort} onChange={(event) => setSort(event.target.value)}>
          <option value="updated">Güncellemeye göre</option>
          <option value="company">Şirkete göre</option>
          <option value="score">Skora göre</option>
          <option value="priority">Önceliğe göre</option>
          <option value="interview">Mülakat tarihine göre</option>
        </select>
      </div>

      {visible.length === 0 ? (
        <EmptyState title="Gösterilecek başvuru yok" description="Filtreyi temizleyin veya yeni bir başvuru ekleyin." />
      ) : null}

      {view === 'board' && visible.length > 0 ? (
        <div className="flex gap-3 overflow-x-auto pb-2">
          {APPLICATION_STATUSES.map((column) => {
            const cards = visible.filter((item) => item.status === column.id)
            return (
              <section
                key={column.id}
                className="kanban-col"
                onDragOver={(event) => event.preventDefault()}
                onDrop={(event) => onDrop(event, column.id)}
              >
                <h2 className="mb-2 text-sm font-semibold" style={{ color: column.tone }}>{column.label}</h2>
                <div className="space-y-2">
                  {cards.length === 0 ? <p className="text-xs muted">Bu aşamada kayıt yok.</p> : null}
                  {cards.map((item) => (
                    <article key={item.id} draggable onDragStart={(event) => event.dataTransfer.setData('text/plain', item.id)} className="rounded-xl bg-[#faf7f2] p-3 text-sm dark:bg-[#1c1814]">
                      <p className="font-semibold">{item.position}</p>
                      <p className="muted">{item.company}</p>
                      <div className="mt-2"><ScoreBar value={item.matchScore} /></div>
                      <p className="mt-1 text-xs muted">{PRIORITIES.find((entry) => entry.id === item.priority)?.label}</p>
                      <label className="mt-2 block text-xs">Durum
                        <select className="field mt-1" aria-label={`${item.position} durumu`} value={item.status} onChange={(event) => updateApplication(item.id, { status: event.target.value })}>
                          {APPLICATION_STATUSES.map((option) => <option key={option.id} value={option.id}>{option.label}</option>)}
                        </select>
                      </label>
                      <div className="mt-2 flex gap-2">
                        <button type="button" className={buttonClass('ghost')} onClick={() => { setEditing(item); setFormError('') }}>Düzenle</button>
                        <button type="button" className={buttonClass('ghost')} onClick={() => setPendingDelete(item)}>Sil</button>
                      </div>
                    </article>
                  ))}
                </div>
              </section>
            )
          })}
        </div>
      ) : null}

      {view === 'table' && visible.length > 0 ? (
        <div className="overflow-x-auto surface">
          <table className="data-table min-w-[52rem]">
            <thead>
              <tr>
                <th><button type="button" onClick={() => setSort('company')}>Şirket</button></th>
                <th>Pozisyon</th>
                <th>Durum</th>
                <th>Tarih</th>
                <th><button type="button" onClick={() => setSort('interview')}>Mülakat</button></th>
                <th><button type="button" onClick={() => setSort('score')}>Skor</button></th>
                <th>Bağlantı</th>
              </tr>
            </thead>
            <tbody>
              {visible.map((item) => (
                <tr key={item.id}>
                  <td>{item.company}</td>
                  <td>{item.position}</td>
                  <td><StatusPill status={item.status} /></td>
                  <td>{formatDay(item.appliedAt)}</td>
                  <td>{formatDay(item.interviewAt)}</td>
                  <td><ScoreBar value={item.matchScore} /></td>
                  <td>
                    {item.analysisId ? <Link className="text-primary" to={`/gecmis/${item.analysisId}`}>Analiz</Link> : '—'}
                    {item.jobUrl ? <a className="ml-2 text-primary" href={item.jobUrl} target="_blank" rel="noreferrer">İlan</a> : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}

      {editing ? (
        <form className="surface space-y-3 p-4" onSubmit={saveEdit}>
          <h2 className="font-semibold">Başvuruyu düzenle</h2>
          <div className="grid gap-3 md:grid-cols-2">
            <input className="field" aria-label="Şirket" value={editing.company} onChange={(event) => setEditing({ ...editing, company: event.target.value })} />
            <input className="field" aria-label="Pozisyon" value={editing.position} onChange={(event) => setEditing({ ...editing, position: event.target.value })} />
            <input className="field" aria-label="Başvuru tarihi" type="date" value={editing.appliedAt || ''} onChange={(event) => setEditing({ ...editing, appliedAt: event.target.value })} />
            <input className="field" aria-label="Mülakat tarihi" type="date" value={editing.interviewAt || ''} onChange={(event) => setEditing({ ...editing, interviewAt: event.target.value })} />
            <input className="field" aria-label="İlan bağlantısı" value={editing.jobUrl || ''} onChange={(event) => setEditing({ ...editing, jobUrl: event.target.value })} />
            <input className="field" aria-label="Skor" value={editing.matchScore ?? ''} onChange={(event) => setEditing({ ...editing, matchScore: event.target.value })} />
            <select className="field" aria-label="Durum" value={editing.status} onChange={(event) => setEditing({ ...editing, status: event.target.value })}>
              {APPLICATION_STATUSES.map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}
            </select>
            <select className="field" aria-label="Öncelik" value={editing.priority || 'normal'} onChange={(event) => setEditing({ ...editing, priority: event.target.value })}>
              {PRIORITIES.map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}
            </select>
          </div>
          <textarea className="field min-h-20" aria-label="Not" maxLength={MAX_NOTES_CHARS} value={editing.notes} onChange={(event) => setEditing({ ...editing, notes: event.target.value })} />
          {formError ? <p className="text-sm text-pink-600" role="alert">{formError}</p> : null}
          <div className="flex gap-2">
            <button type="submit" className={buttonClass('primary')}>Kaydet</button>
            <button type="button" className={buttonClass('secondary')} onClick={() => { setEditing(null); setFormError('') }}>Vazgeç</button>
          </div>
        </form>
      ) : null}

      {pendingDelete ? (
        <ConfirmDialog
          title="Başvuru silinsin mi?"
          message={`${pendingDelete.company} / ${pendingDelete.position} kaydı bu tarayıcıdan kaldırılacak.`}
          confirmLabel="Sil"
          onClose={() => setPendingDelete(null)}
          onConfirm={() => {
            deleteApplication(pendingDelete.id)
            setPendingDelete(null)
            push('Başvuru silindi.', 'success')
          }}
        />
      ) : null}
    </div>
  )
}
