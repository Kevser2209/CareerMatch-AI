const STORED_LISTS = [
  'matched_skills',
  'missing_skills',
  'additional_skills',
  'resume_skills',
  'job_skills',
  'recommendations',
  'warnings',
]

const JOB_LISTS = [
  'required_skills',
  'preferred_skills',
  'experience_requirements',
  'education_requirements',
  'certification_requirements',
  'matched_requirements',
  'undetected_requirements',
  'uncertain_requirements',
  'method_notes',
]

const BLOCKED_KEYS = new Set([
  'resume_text',
  'job_description',
  'email',
  'phone',
  'pdf',
  'file',
  'raw_text',
])

export function scrubRecord(value) {
  if (Array.isArray(value)) return value.map(scrubRecord)
  if (!value || typeof value !== 'object') return value
  const next = {}
  for (const [key, item] of Object.entries(value)) {
    if (BLOCKED_KEYS.has(key)) continue
    next[key] = scrubRecord(item)
  }
  return next
}

function stringList(value) {
  return Array.isArray(value) && value.every((item) => typeof item === 'string') ? value : []
}

function scoreOrNull(value) {
  if (value === null || value === undefined) return null
  return typeof value === 'number' && Number.isFinite(value) ? value : null
}

export function fingerprintAnalysis(analysis) {
  return JSON.stringify({
    company: analysis.company ?? null,
    position: analysis.position ?? null,
    overall_score: analysis.overall_score,
    textual_similarity: analysis.textual_similarity,
    skill_match_score: analysis.skill_match_score ?? null,
    matched_skills: analysis.matched_skills,
    missing_skills: analysis.missing_skills,
    additional_skills: analysis.additional_skills,
    resume_skills: analysis.resume_skills,
    job_skills: analysis.job_skills,
    recommendations: analysis.recommendations,
    warnings: analysis.warnings,
  })
}

export function toStoredAnalysis(analysis) {
  const record = {
    id: analysis.id ?? null,
    createdAt: analysis.createdAt ?? null,
    fingerprint: analysis.fingerprint || fingerprintAnalysis(analysis),
    kind: 'match',
    company: analysis.company ?? null,
    position: analysis.position ?? null,
    overall_score: analysis.overall_score,
    textual_similarity: analysis.textual_similarity,
    skill_match_score: analysis.skill_match_score ?? null,
  }
  for (const key of STORED_LISTS) record[key] = stringList(analysis[key])
  return record
}

function cleanLearning(items) {
  if (!Array.isArray(items)) return []
  return items
    .filter((item) => item && typeof item.topic === 'string')
    .map((item) => ({
      sequence: typeof item.sequence === 'number' ? item.sequence : 1,
      topic: item.topic,
      reason: typeof item.reason === 'string' ? item.reason : '',
      objectives: stringList(item.objectives),
      activities: stringList(item.activities),
      portfolio_project: typeof item.portfolio_project === 'string' ? item.portfolio_project : '',
      method: typeof item.method === 'string' ? item.method : 'rule-based',
    }))
}

function cleanCategories(items) {
  if (!Array.isArray(items)) return []
  return items
    .filter((item) => item && typeof item.category === 'string')
    .map((item) => ({ category: item.category, skills: stringList(item.skills) }))
}

export function toStoredJobMatch(payload) {
  const analysis = payload.analysis && typeof payload.analysis === 'object' ? payload.analysis : payload
  const record = toStoredAnalysis(analysis)
  record.semantic_similarity = scoreOrNull(payload.semantic_similarity)
  record.similarity_method = typeof payload.similarity_method === 'string' ? payload.similarity_method : null
  record.semantic_warning = typeof payload.semantic_warning === 'string' ? payload.semantic_warning : null
  for (const key of JOB_LISTS) record[key] = stringList(payload[key])
  record.learning_plan = cleanLearning(payload.learning_plan)
  record.skill_categories = cleanCategories(payload.skill_categories)
  return scrubRecord(record)
}

export function countSkillFrequency(analyses, field) {
  const counts = new Map()
  for (const analysis of analyses) {
    for (const skill of analysis[field] ?? []) {
      counts.set(skill, (counts.get(skill) ?? 0) + 1)
    }
  }
  return [...counts.entries()]
    .map(([skill, count]) => ({ skill, count }))
    .sort((left, right) => right.count - left.count || left.skill.localeCompare(right.skill, 'tr'))
}

export function buildSkillChart(analyses) {
  const matched = new Map(countSkillFrequency(analyses, 'matched_skills').map((item) => [item.skill, item.count]))
  const missing = new Map(countSkillFrequency(analyses, 'missing_skills').map((item) => [item.skill, item.count]))
  const skills = new Set([...matched.keys(), ...missing.keys()])
  return [...skills]
    .map((skill) => ({
      skill,
      matched: matched.get(skill) ?? 0,
      missing: missing.get(skill) ?? 0,
      total: (matched.get(skill) ?? 0) + (missing.get(skill) ?? 0),
    }))
    .sort((left, right) => right.total - left.total || left.skill.localeCompare(right.skill, 'tr'))
    .slice(0, 8)
}
