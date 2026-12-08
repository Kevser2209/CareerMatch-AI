import axios from 'axios'
import { API_BASE_URL, MAX_PDF_BYTES } from '../utils/constants'

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120000,
})

const LIST_FIELDS = [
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

function isScore(value) {
  return typeof value === 'number' && Number.isFinite(value) && value >= 0 && value <= 100
}

function normalizeText(value) {
  if (typeof value !== 'string') return null
  const cleaned = value.trim()
  return cleaned || null
}

function expectObject(data) {
  if (!data || typeof data !== 'object') throw new Error('Sunucu beklenen analizi döndürmedi.')
  return data
}

function expectStringList(value) {
  if (!Array.isArray(value) || value.some((item) => typeof item !== 'string')) {
    throw new Error('Sunucu beklenen analizi döndürmedi.')
  }
  return value
}

function detailMessage(detail) {
  if (typeof detail === 'string' && detail.trim()) return detail.trim()
  if (!Array.isArray(detail)) return ''
  return detail
    .map((item) => {
      if (typeof item === 'string') return item.trim()
      if (item && typeof item.msg === 'string') return item.msg.trim()
      return ''
    })
    .filter(Boolean)
    .join(' ')
}

export function normalizeAnalysis(data) {
  expectObject(data)
  const lists = {}
  for (const field of LIST_FIELDS) lists[field] = expectStringList(data[field])
  if (!isScore(data.overall_score) || !isScore(data.textual_similarity)) {
    throw new Error('Sunucu beklenen analizi döndürmedi.')
  }
  let skillMatch = data.skill_match_score
  if (skillMatch === undefined || skillMatch === null) skillMatch = null
  else if (!isScore(skillMatch)) throw new Error('Sunucu beklenen analizi döndürmedi.')
  return {
    overall_score: data.overall_score,
    textual_similarity: data.textual_similarity,
    skill_match_score: skillMatch,
    ...lists,
    company: normalizeText(data.company),
    position: normalizeText(data.position),
  }
}

function normalizeLearning(items) {
  return expectStringList([]) && Array.isArray(items)
    ? items.filter((item) => item && typeof item.topic === 'string')
    : []
}

export function normalizeJobMatch(data) {
  const payload = expectObject(data)
  const analysis = normalizeAnalysis(payload.analysis)
  let semantic = payload.semantic_similarity
  if (semantic === undefined || semantic === null) semantic = null
  else if (!isScore(semantic)) throw new Error('Sunucu beklenen analizi döndürmedi.')
  if (typeof payload.similarity_method !== 'string') throw new Error('Sunucu beklenen analizi döndürmedi.')
  const lists = {}
  for (const field of JOB_LISTS) lists[field] = expectStringList(payload[field] ?? [])
  return {
    analysis,
    semantic_similarity: semantic,
    similarity_method: payload.similarity_method,
    semantic_warning: typeof payload.semantic_warning === 'string' ? payload.semantic_warning : null,
    skill_categories: Array.isArray(payload.skill_categories) ? payload.skill_categories : [],
    ...lists,
    learning_plan: Array.isArray(payload.learning_plan) ? payload.learning_plan.filter((item) => item && typeof item.topic === 'string') : normalizeLearning([]),
    method_notes: lists.method_notes,
  }
}

export function normalizeResume(data) {
  const payload = expectObject(data)
  if (typeof payload.method !== 'string' || !payload.ats || !isScore(payload.ats.formatting_score)) {
    throw new Error('Sunucu beklenen CV analizini döndürmedi.')
  }
  if (!payload.sections || typeof payload.sections !== 'object') {
    throw new Error('Sunucu beklenen CV analizini döndürmedi.')
  }
  return payload
}

export function normalizeComparison(data) {
  const payload = expectObject(data)
  if (!Array.isArray(payload.results) || payload.results.length < 2 || !payload.metrics) {
    throw new Error('Sunucu beklenen karşılaştırmayı döndürmedi.')
  }
  return {
    ...payload,
    results: payload.results.map((item) => ({
      rank: item.rank,
      match: normalizeJobMatch(item.match),
    })),
  }
}

export function normalizeInterview(data) {
  const payload = expectObject(data)
  if (typeof payload.method !== 'string' || !Array.isArray(payload.questions)) {
    throw new Error('Sunucu beklenen soru listesini döndürmedi.')
  }
  return payload
}

export async function resolveErrorMessage(error) {
  if (axios.isAxiosError(error)) {
    if (error.code === 'ERR_CANCELED') return ''
    let data = error.response?.data
    if (data instanceof Blob) {
      try {
        data = JSON.parse(await data.text())
      } catch {
        data = null
      }
    }
    const detail = detailMessage(data?.detail)
    if (detail) return detail
    if (!error.response) {
      return 'Sunucuya ulaşılamadı. Backend’in çalıştığını ve adresin doğru olduğunu kontrol edin.'
    }
    if (error.response.status === 413) return 'PDF dosyası 5 MB sınırını aşıyor.'
    if (error.response.status === 404) return 'İstenen servis bulunamadı. Backend adresini kontrol edin.'
    return 'İstek tamamlanamadı. Bilgileri kontrol edip yeniden deneyin.'
  }
  if (error instanceof Error && error.message) return error.message
  return 'Beklenmeyen bir hata oluştu.'
}

export async function readPdfHeader(file) {
  const buffer = await file.slice(0, 1024).arrayBuffer()
  return new TextDecoder('latin1').decode(buffer).includes('%PDF-')
}

export async function validatePdfFile(file) {
  if (!file) return 'Bir PDF dosyası seçin.'
  const name = file.name.toLowerCase()
  const typeOk = !file.type || file.type === 'application/pdf' || file.type === 'application/octet-stream'
  if (!name.endsWith('.pdf') || !typeOk) return 'Yalnızca PDF dosyaları kabul edilir.'
  if (file.size <= 0) return 'Seçilen dosya boş.'
  if (file.size > MAX_PDF_BYTES) return 'PDF dosyası 5 MB sınırını aşıyor.'
  if (!(await readPdfHeader(file))) return 'Yüklenen dosya geçerli bir PDF değil.'
  return ''
}

function pdfForm(file) {
  const form = new FormData()
  form.append('resume', file, file.name || 'ozgecmis.pdf')
  return form
}

export async function fetchHealth(signal) {
  const response = await api.get('/api/health', { signal })
  return response.data
}

export async function analyzeResumeProfile(file, { signal } = {}) {
  const response = await api.post('/api/resume/analyze', pdfForm(file), { signal })
  return normalizeResume(response.data)
}

export async function analyzeJobMatch({ file, jobDescription, company, position }, { signal } = {}) {
  const form = pdfForm(file)
  form.append('job_description', jobDescription)
  if (company?.trim()) form.append('company', company.trim())
  if (position?.trim()) form.append('position', position.trim())
  const response = await api.post('/api/jobs/analyze', form, { signal })
  return normalizeJobMatch(response.data)
}

export async function compareJobPostings({ file, jobs }, { signal } = {}) {
  const form = pdfForm(file)
  form.append('jobs', JSON.stringify(jobs))
  const response = await api.post('/api/jobs/compare', form, { signal })
  return normalizeComparison(response.data)
}

export async function requestInterview(body, { signal } = {}) {
  const response = await api.post('/api/interview/questions', body, { signal })
  return normalizeInterview(response.data)
}

async function saveBlob(response, filename) {
  const type = String(response.headers['content-type'] || '')
  if (type.includes('json')) {
    const text = await response.data.text()
    let message = 'Rapor oluşturulamadı.'
    try {
      message = detailMessage(JSON.parse(text).detail) || message
    } catch {
      message = 'Rapor oluşturulamadı.'
    }
    throw new Error(message)
  }
  const blob = response.data instanceof Blob ? response.data : new Blob([response.data])
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

export async function downloadResumeReport(file) {
  const response = await api.post('/api/reports/resume', pdfForm(file), { responseType: 'blob' })
  await saveBlob(response, 'ozgecmis-analizi.pdf')
}

export async function downloadMatchReport({ file, jobDescription, company, position }) {
  const form = pdfForm(file)
  form.append('job_description', jobDescription)
  if (company?.trim()) form.append('company', company.trim())
  if (position?.trim()) form.append('position', position.trim())
  const response = await api.post('/api/reports/match', form, { responseType: 'blob' })
  await saveBlob(response, 'is-eslestirme.pdf')
}

export async function downloadComparisonReport(file, jobs) {
  const form = pdfForm(file)
  form.append('jobs', JSON.stringify(jobs))
  const response = await api.post('/api/reports/comparison', form, { responseType: 'blob' })
  await saveBlob(response, 'ilan-karsilastirma.pdf')
}

export async function downloadComparisonCsv(file, jobs) {
  const form = pdfForm(file)
  form.append('jobs', JSON.stringify(jobs))
  const response = await api.post('/api/reports/comparison.csv', form, { responseType: 'blob' })
  await saveBlob(response, 'ilan-karsilastirma.csv')
}
