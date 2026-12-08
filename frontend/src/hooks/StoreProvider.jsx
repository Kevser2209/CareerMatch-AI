import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { fingerprintAnalysis, toStoredJobMatch } from '../utils/analysis'
import { todayInputValue } from '../utils/format'
import {
  clearStoredRecords,
  loadAnalyses,
  loadApplications,
  loadComparisons,
  loadInterviews,
  loadLearning,
  loadResumes,
  loadSettings,
  saveAnalyses,
  saveApplications,
  saveComparisons,
  saveInterviews,
  saveLearning,
  saveResumes,
  saveSettings,
} from '../services/storage'
import { StoreContext } from './store-context'

function remember(setter, ref, next) {
  ref.current = next
  setter(next)
}

export function StoreProvider({ children }) {
  const [analyses, setAnalyses] = useState(loadAnalyses)
  const [applications, setApplications] = useState(loadApplications)
  const [resumes, setResumes] = useState(loadResumes)
  const [comparisons, setComparisons] = useState(loadComparisons)
  const [interviews, setInterviews] = useState(loadInterviews)
  const [learning, setLearning] = useState(loadLearning)
  const [settings, setSettings] = useState(loadSettings)
  const [storageError, setStorageError] = useState('')
  const analysesRef = useRef(analyses)
  const applicationsRef = useRef(applications)
  const resumesRef = useRef(resumes)
  const comparisonsRef = useRef(comparisons)
  const interviewsRef = useRef(interviews)

  useEffect(() => {
    const error =
      saveAnalyses(analyses) ||
      saveApplications(applications) ||
      saveResumes(resumes) ||
      saveComparisons(comparisons) ||
      saveInterviews(interviews) ||
      saveLearning(learning) ||
      saveSettings(settings)
    setStorageError(error ?? '')
  }, [analyses, applications, resumes, comparisons, interviews, learning, settings])

  const updateSettings = useCallback((changes) => {
    setSettings((current) => ({ ...current, ...changes }))
  }, [])

  const saveAnalysis = useCallback((payload) => {
    const stored = toStoredJobMatch(payload)
    const fingerprint = stored.fingerprint || fingerprintAnalysis(stored)
    const existing = analysesRef.current.find((item) => item.fingerprint === fingerprint)
    if (existing) return { created: false, record: existing }
    const record = { ...stored, id: crypto.randomUUID(), createdAt: new Date().toISOString(), fingerprint }
    remember(setAnalyses, analysesRef, [record, ...analysesRef.current])
    return { created: true, record }
  }, [])

  const deleteAnalysis = useCallback((id) => {
    remember(setAnalyses, analysesRef, analysesRef.current.filter((item) => item.id !== id))
  }, [])

  const saveResume = useCallback((profile) => {
    const fingerprint = JSON.stringify({
      score: profile.ats?.formatting_score ?? null,
      skills: profile.technical_skills ?? [],
      sections: profile.completeness ?? null,
    })
    const existing = resumesRef.current.find((item) => item.fingerprint === fingerprint)
    if (existing) return { created: false, record: existing }
    const record = {
      ...profile,
      id: crypto.randomUUID(),
      createdAt: new Date().toISOString(),
      fingerprint,
      kind: 'resume',
    }
    remember(setResumes, resumesRef, [record, ...resumesRef.current])
    return { created: true, record }
  }, [])

  const deleteResume = useCallback((id) => {
    remember(setResumes, resumesRef, resumesRef.current.filter((item) => item.id !== id))
  }, [])

  const saveComparison = useCallback((comparison) => {
    const fingerprint = JSON.stringify({
      metrics: comparison.metrics,
      ranks: comparison.results.map((item) => ({
        rank: item.rank,
        score: item.match.analysis.overall_score,
        company: item.match.analysis.company,
        position: item.match.analysis.position,
      })),
    })
    const existing = comparisonsRef.current.find((item) => item.fingerprint === fingerprint)
    if (existing) return { created: false, record: existing }
    const record = {
      ...comparison,
      id: crypto.randomUUID(),
      createdAt: new Date().toISOString(),
      fingerprint,
      kind: 'comparison',
    }
    remember(setComparisons, comparisonsRef, [record, ...comparisonsRef.current])
    return { created: true, record }
  }, [])

  const deleteComparison = useCallback((id) => {
    remember(setComparisons, comparisonsRef, comparisonsRef.current.filter((item) => item.id !== id))
  }, [])

  const addApplication = useCallback((draft) => {
    if (draft.sourceKey) {
      const existing = applicationsRef.current.find((item) => item.sourceKey === draft.sourceKey)
      if (existing) return { created: false, record: existing }
    }
    const now = new Date().toISOString()
    const record = {
      id: crypto.randomUUID(),
      company: draft.company.trim(),
      position: draft.position.trim(),
      appliedAt: draft.appliedAt || todayInputValue(),
      interviewAt: draft.interviewAt || '',
      jobUrl: draft.jobUrl || '',
      matchScore: draft.matchScore ?? null,
      status: draft.status,
      priority: draft.priority || 'normal',
      notes: draft.notes?.trim() ?? '',
      sourceKey: draft.sourceKey ?? null,
      analysisId: draft.analysisId ?? null,
      createdAt: now,
      updatedAt: now,
    }
    remember(setApplications, applicationsRef, [record, ...applicationsRef.current])
    return { created: true, record }
  }, [])

  const updateApplication = useCallback((id, changes) => {
    remember(
      setApplications,
      applicationsRef,
      applicationsRef.current.map((item) =>
        item.id === id ? { ...item, ...changes, updatedAt: new Date().toISOString() } : item,
      ),
    )
  }, [])

  const deleteApplication = useCallback((id) => {
    remember(setApplications, applicationsRef, applicationsRef.current.filter((item) => item.id !== id))
  }, [])

  const addApplicationFromAnalysis = useCallback(
    (analysis, analysisId = null) =>
      addApplication({
        company: analysis.company || 'Belirtilmedi',
        position: analysis.position || 'Belirtilmedi',
        appliedAt: todayInputValue(),
        matchScore: analysis.overall_score,
        status: 'planned',
        priority: 'normal',
        notes: '',
        sourceKey: analysis.fingerprint || fingerprintAnalysis(analysis),
        analysisId,
      }),
    [addApplication],
  )

  const saveInterview = useCallback((session) => {
    const record = {
      ...session,
      id: crypto.randomUUID(),
      createdAt: new Date().toISOString(),
    }
    remember(setInterviews, interviewsRef, [record, ...interviewsRef.current])
    return record
  }, [])

  const updateInterview = useCallback((id, questions) => {
    remember(
      setInterviews,
      interviewsRef,
      interviewsRef.current.map((item) => (item.id === id ? { ...item, questions } : item)),
    )
  }, [])

  const deleteInterview = useCallback((id) => {
    remember(setInterviews, interviewsRef, interviewsRef.current.filter((item) => item.id !== id))
  }, [])

  const toggleLearning = useCallback((topic) => {
    setLearning((current) => ({ ...current, [topic]: !current[topic] }))
  }, [])

  const clearRecords = useCallback(() => {
    clearStoredRecords()
    remember(setAnalyses, analysesRef, [])
    remember(setApplications, applicationsRef, [])
    remember(setResumes, resumesRef, [])
    remember(setComparisons, comparisonsRef, [])
    remember(setInterviews, interviewsRef, [])
    setLearning({})
    setSettings((current) => ({ ...current, displayName: '' }))
  }, [])

  const value = useMemo(
    () => ({
      analyses,
      applications,
      resumes,
      comparisons,
      interviews,
      learning,
      settings,
      storageError,
      updateSettings,
      saveAnalysis,
      deleteAnalysis,
      saveResume,
      deleteResume,
      saveComparison,
      deleteComparison,
      addApplication,
      updateApplication,
      deleteApplication,
      addApplicationFromAnalysis,
      saveInterview,
      updateInterview,
      deleteInterview,
      toggleLearning,
      clearRecords,
    }),
    [
      analyses,
      applications,
      resumes,
      comparisons,
      interviews,
      learning,
      settings,
      storageError,
      updateSettings,
      saveAnalysis,
      deleteAnalysis,
      saveResume,
      deleteResume,
      saveComparison,
      deleteComparison,
      addApplication,
      updateApplication,
      deleteApplication,
      addApplicationFromAnalysis,
      saveInterview,
      updateInterview,
      deleteInterview,
      toggleLearning,
      clearRecords,
    ],
  )

  return <StoreContext.Provider value={value}>{children}</StoreContext.Provider>
}
