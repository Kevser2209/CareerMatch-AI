import { APPLICATION_STATUSES } from './constants'
import { countSkillFrequency } from './analysis'
import { todayInputValue } from './format'

export function statusCounts(applications) {
  return APPLICATION_STATUSES.map((status) => ({
    id: status.id,
    name: status.label,
    value: applications.filter((item) => item.status === status.id).length,
    fill: status.tone,
  })).filter((item) => item.value > 0)
}

export function scoreHistory(analyses) {
  return [...analyses]
    .filter((item) => item.createdAt && typeof item.overall_score === 'number')
    .sort((left, right) => left.createdAt.localeCompare(right.createdAt))
    .map((item) => ({
      id: item.id,
      label: item.position || item.company || 'Analiz',
      at: item.createdAt,
      genel: item.overall_score,
      metin: item.textual_similarity,
      kapsam: item.skill_match_score,
    }))
}

export function activityFeed({ analyses, applications, resumes, comparisons }) {
  const items = [
    ...analyses.map((item) => ({
      id: `match-${item.id}`,
      at: item.createdAt,
      kind: 'İlan analizi',
      title: item.position || 'İlan analizi',
      detail: item.company || 'Şirket belirtilmedi',
      href: `/gecmis/${item.id}`,
    })),
    ...resumes.map((item) => ({
      id: `resume-${item.id}`,
      at: item.createdAt,
      kind: 'CV analizi',
      title: 'Özgeçmiş profili',
      detail: `${item.technical_skills?.length ?? 0} teknik yetenek`,
      href: `/gecmis/cv/${item.id}`,
    })),
    ...comparisons.map((item) => ({
      id: `compare-${item.id}`,
      at: item.createdAt,
      kind: 'Karşılaştırma',
      title: `${item.metrics?.job_count ?? item.results?.length ?? 0} ilan`,
      detail: 'Sıralı örtüşme karşılaştırması',
      href: `/gecmis/karsilastirma/${item.id}`,
    })),
    ...applications.map((item) => ({
      id: `app-${item.id}`,
      at: item.updatedAt || item.createdAt,
      kind: 'Başvuru',
      title: item.position,
      detail: item.company,
      href: '/basvurular',
    })),
  ]
  return items.filter((item) => item.at).sort((left, right) => right.at.localeCompare(left.at)).slice(0, 8)
}

export function upcomingInterviews(applications) {
  const today = todayInputValue()
  return applications
    .filter((item) => item.status === 'interview' || (item.interviewAt && item.interviewAt >= today))
    .sort((left, right) => (left.interviewAt || '9999').localeCompare(right.interviewAt || '9999'))
}

export function developmentTopics(analyses) {
  const fromPlans = []
  for (const analysis of analyses) {
    for (const item of analysis.learning_plan ?? []) {
      if (item?.topic) fromPlans.push(item)
    }
  }
  if (fromPlans.length) {
    const seen = new Set()
    return fromPlans.filter((item) => {
      if (seen.has(item.topic)) return false
      seen.add(item.topic)
      return true
    }).slice(0, 6)
  }
  return countSkillFrequency(analyses, 'missing_skills').slice(0, 6).map((item, index) => ({
    sequence: index + 1,
    topic: item.skill,
    reason: 'Kayıtlı analizlerde özgeçmişte tespit edilemeyen istekler arasında sık geçiyor.',
    objectives: [],
    activities: [],
    portfolio_project: '',
    method: 'rule-based',
  }))
}

export function categoryTotals(records) {
  const counts = new Map()
  for (const record of records) {
    for (const group of record.skill_categories ?? []) {
      const size = group.skills?.length ?? 0
      if (!group.category || size === 0) continue
      counts.set(group.category, (counts.get(group.category) ?? 0) + size)
    }
  }
  return [...counts.entries()]
    .map(([category, count]) => ({ category, count }))
    .sort((left, right) => right.count - left.count || left.category.localeCompare(right.category, 'tr'))
}
