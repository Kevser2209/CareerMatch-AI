import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { PageHeader } from '../components/PageHeader'
import { CategoryChart, SkillBarChart } from '../components/Charts'
import { SkillDot } from '../components/DataMarks'
import { EmptyState } from '../components/EmptyState'
import { useStore } from '../hooks/store-context'
import { categoryTotals, developmentTopics } from '../utils/analytics'
import { buildSkillChart, countSkillFrequency } from '../utils/analysis'
import { buttonClass } from '../utils/styles'

export function SkillsPage() {
  const { analyses, resumes, learning, toggleLearning } = useStore()
  const [category, setCategory] = useState('all')
  const categories = useMemo(() => categoryTotals([...analyses, ...resumes]), [analyses, resumes])
  const requested = countSkillFrequency(analyses, 'job_skills')
  const missing = countSkillFrequency(analyses, 'missing_skills')
  const resumeSkills = countSkillFrequency(
    [...analyses, ...resumes.map((item) => ({ resume_skills: item.technical_skills ?? [] }))],
    'resume_skills',
  )
  const chart = buildSkillChart(analyses)
  const topics = developmentTopics(analyses)
  const filteredCategories = category === 'all' ? categories : categories.filter((item) => item.category === category)

  return (
    <div className="space-y-4">
      <PageHeader
        eyebrow="Yetenek merkezi"
        title="Kaydedilen yetenekler"
        description="Listeler kayıtlı analizlerden gelir. Dış kurs veya sertifika uydurulmaz."
        actions={<Link className={buttonClass('secondary')} to="/eslesme">Yeni analiz</Link>}
      />
      <label className="block max-w-xs text-sm font-medium">Kategori
        <select className="field mt-1" value={category} onChange={(event) => setCategory(event.target.value)}>
          <option value="all">Tüm kategoriler</option>
          {categories.map((item) => <option key={item.category} value={item.category}>{item.category}</option>)}
        </select>
      </label>
      <section className="grid gap-4 lg:grid-cols-2">
        <article className="surface p-4">
          <h2 className="mb-3 font-semibold">Eşleşme dağılımı</h2>
          <SkillBarChart data={chart} />
        </article>
        <article className="surface p-4">
          <h2 className="mb-3 font-semibold">Kategoriler</h2>
          <CategoryChart data={filteredCategories} />
        </article>
      </section>
      <section className="grid gap-4 lg:grid-cols-3">
        <SkillColumn
          title="Özgeçmişte görülenler"
          note="Yeteneklerin kayıtlı CV ve ilan analizlerinde görülme sıklığını gösterir."
          items={resumeSkills}
          empty="Kayıtlı özgeçmiş yeteneği yok."
        />
        <SkillColumn title="Sık istenenler" items={requested} empty="Kayıtlı ilan yeteneği yok." />
        <SkillColumn title="Sık tespit edilemeyenler" items={missing} empty="Tespit edilemeyen yetenek kaydı yok." />
      </section>
      <article className="surface p-4">
        <h2 className="mb-1 font-semibold">Öğrenme sırası</h2>
        <p className="mb-3 text-sm muted">İşaretler bu tarayıcıda kalır. Bunlar kural tabanlı başlıklardır, hazır kurs değildir.</p>
        {topics.length ? (
          <ul className="space-y-3">
            {topics.map((item) => (
              <li key={item.topic} className="rounded-xl border border-[var(--app-line)] p-3">
                <label className="flex items-start gap-3 text-sm">
                  <input type="checkbox" className="mt-1" checked={learning[item.topic] === true} onChange={() => toggleLearning(item.topic)} />
                  <span>
                    <span className="font-semibold">{item.sequence}. {item.topic}</span>
                    <span className="mt-1 block muted">{item.reason}</span>
                    {item.activities?.length ? <span className="mt-2 block">{item.activities.join(' ')}</span> : null}
                  </span>
                </label>
              </li>
            ))}
          </ul>
        ) : (
          <EmptyState title="Yol haritası yok" description="Kayıtlı bir ilan analizi gelişim başlığı üretmedi." />
        )}
      </article>
    </div>
  )
}

function SkillColumn({ title, items, empty, note }) {
  return (
    <article className="surface p-4">
      <h2 className={note ? 'font-semibold' : 'mb-3 font-semibold'}>{title}</h2>
      {note ? <p className="mb-3 mt-1 text-sm muted">{note}</p> : null}
      {items.length ? (
        <ol className="space-y-2 text-sm">
          {items.slice(0, 8).map((item, index) => (
            <li key={item.skill} className="flex items-center justify-between gap-3">
              <SkillDot name={item.skill} index={index} />
              <span className="muted">{item.count}</span>
            </li>
          ))}
        </ol>
      ) : <p className="text-sm muted">{empty}</p>}
    </article>
  )
}
