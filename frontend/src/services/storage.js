import { APPLICATION_STATUSES, PRIORITIES } from '../utils/constants'
import { scrubRecord } from '../utils/analysis'

const ANALYSES_KEY = 'careermatch.analyses.v1'
const APPLICATIONS_KEY = 'careermatch.applications.v1'
const ACTIVE_KEY = 'careermatch.active-analysis.v1'
const RESUMES_KEY = 'careermatch.resumes.v1'
const COMPARISONS_KEY = 'careermatch.comparisons.v1'
const INTERVIEWS_KEY = 'careermatch.interviews.v1'
const LEARNING_KEY = 'careermatch.learning.v1'
const SETTINGS_KEY = 'careermatch.settings.v1'

const STATUS_IDS = new Set(APPLICATION_STATUSES.map((status) => status.id))
const PRIORITY_IDS = new Set(PRIORITIES.map((item) => item.id))
const LOCAL_KEYS = [ANALYSES_KEY, APPLICATIONS_KEY, RESUMES_KEY, COMPARISONS_KEY, INTERVIEWS_KEY, LEARNING_KEY, SETTINGS_KEY]

function readJson(storage, key) {
  try {
    const raw = storage.getItem(key)
    if (!raw) return null
    return JSON.parse(raw)
  } catch {
    return null
  }
}

function writeJson(storage, key, value) {
  try {
    storage.setItem(key, JSON.stringify(scrubRecord(value)))
    return null
  } catch {
    return 'Kayıtlar tarayıcıya yazılamadı. Depolama alanı dolu olabilir.'
  }
}

function isStringList(value) {
  return Array.isArray(value) && value.every((item) => typeof item === 'string')
}

export function isAnalysisRecord(value, { requireId = false } = {}) {
  if (!value || typeof value !== 'object') return false
  const skillScore = value.skill_match_score
  const validSkill = skillScore === null || typeof skillScore === 'number'
  const validId = !requireId || typeof value.id === 'string'
  return (
    validId &&
    typeof value.fingerprint === 'string' &&
    typeof value.overall_score === 'number' &&
    typeof value.textual_similarity === 'number' &&
    validSkill &&
    isStringList(value.matched_skills) &&
    isStringList(value.missing_skills) &&
    isStringList(value.additional_skills) &&
    isStringList(value.resume_skills) &&
    isStringList(value.job_skills) &&
    isStringList(value.recommendations) &&
    isStringList(value.warnings) &&
    (value.company === null || typeof value.company === 'string') &&
    (value.position === null || typeof value.position === 'string')
  )
}

function isApplicationRecord(value) {
  if (!value || typeof value !== 'object') return false
  const score = value.matchScore
  return (
    typeof value.id === 'string' &&
    typeof value.company === 'string' &&
    typeof value.position === 'string' &&
    typeof value.appliedAt === 'string' &&
    STATUS_IDS.has(value.status) &&
    typeof value.notes === 'string' &&
    (score === null || typeof score === 'number') &&
    (value.sourceKey === null || typeof value.sourceKey === 'string')
  )
}

function normalizeApplication(value) {
  if (!isApplicationRecord(value)) return null
  return {
    ...value,
    jobUrl: typeof value.jobUrl === 'string' ? value.jobUrl : '',
    interviewAt: typeof value.interviewAt === 'string' ? value.interviewAt : '',
    priority: PRIORITY_IDS.has(value.priority) ? value.priority : 'normal',
    analysisId: typeof value.analysisId === 'string' ? value.analysisId : null,
    notes: value.notes ?? '',
  }
}

export function loadAnalyses() {
  const parsed = readJson(localStorage, ANALYSES_KEY)
  if (!Array.isArray(parsed)) return []
  return parsed.filter((item) => isAnalysisRecord(item, { requireId: true }))
}

export function saveAnalyses(analyses) {
  return writeJson(localStorage, ANALYSES_KEY, analyses)
}

export function loadApplications() {
  const parsed = readJson(localStorage, APPLICATIONS_KEY)
  if (!Array.isArray(parsed)) return []
  return parsed.map(normalizeApplication).filter(Boolean)
}

export function saveApplications(applications) {
  return writeJson(localStorage, APPLICATIONS_KEY, applications)
}

export function loadNamedList(key, guard) {
  const parsed = readJson(localStorage, key)
  if (!Array.isArray(parsed)) return []
  return parsed.filter(guard)
}

export function loadResumes() {
  return loadNamedList(RESUMES_KEY, (item) => item && typeof item.id === 'string' && item.ats && typeof item.ats.formatting_score === 'number')
}

export function saveResumes(records) {
  return writeJson(localStorage, RESUMES_KEY, records)
}

export function loadComparisons() {
  return loadNamedList(
    COMPARISONS_KEY,
    (item) => item && typeof item.id === 'string' && Array.isArray(item.results) && item.metrics,
  )
}

export function saveComparisons(records) {
  return writeJson(localStorage, COMPARISONS_KEY, records)
}

export function loadInterviews() {
  return loadNamedList(INTERVIEWS_KEY, (item) => item && typeof item.id === 'string' && Array.isArray(item.questions))
}

export function saveInterviews(records) {
  return writeJson(localStorage, INTERVIEWS_KEY, records)
}

export function loadLearning() {
  const parsed = readJson(localStorage, LEARNING_KEY)
  if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) return {}
  const next = {}
  for (const [key, value] of Object.entries(parsed)) {
    if (typeof key === 'string' && key.length > 0 && key.length <= 160 && value === true) next[key] = true
  }
  return next
}

export function saveLearning(value) {
  return writeJson(localStorage, LEARNING_KEY, value)
}

export function defaultSettings() {
  return { displayName: '', theme: 'light', sidebarCollapsed: false }
}

export function loadSettings() {
  const parsed = readJson(localStorage, SETTINGS_KEY)
  const base = defaultSettings()
  if (!parsed || typeof parsed !== 'object') return base
  return {
    displayName: typeof parsed.displayName === 'string' ? parsed.displayName.slice(0, 80) : '',
    theme: parsed.theme === 'dark' ? 'dark' : 'light',
    sidebarCollapsed: parsed.sidebarCollapsed === true,
  }
}

export function saveSettings(value) {
  return writeJson(localStorage, SETTINGS_KEY, value)
}

export function loadActiveAnalysis() {
  const parsed = readJson(sessionStorage, ACTIVE_KEY)
  return isAnalysisRecord(parsed) ? parsed : null
}

export function saveActiveAnalysis(analysis) {
  if (!analysis) {
    sessionStorage.removeItem(ACTIVE_KEY)
    return
  }
  writeJson(sessionStorage, ACTIVE_KEY, analysis)
}

export function clearStoredRecords() {
  for (const key of LOCAL_KEYS) {
    if (key === SETTINGS_KEY) continue
    localStorage.removeItem(key)
  }
  sessionStorage.removeItem(ACTIVE_KEY)
}
