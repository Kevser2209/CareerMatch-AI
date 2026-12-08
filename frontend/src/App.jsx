import { lazy } from 'react'
import { Link, Navigate, Route, Routes } from 'react-router-dom'
import { AppLayout } from './layouts/AppLayout'
import { buttonClass } from './utils/styles'

function page(importer, name) {
  return lazy(() => importer().then((module) => ({ default: module[name] })))
}

const DashboardPage = page(() => import('./pages/DashboardPage'), 'DashboardPage')
const ResumePage = page(() => import('./pages/ResumePage'), 'ResumePage')
const JobMatchPage = page(() => import('./pages/JobMatchPage'), 'JobMatchPage')
const ComparePage = page(() => import('./pages/ComparePage'), 'ComparePage')
const ApplicationsPage = page(() => import('./pages/ApplicationsPage'), 'ApplicationsPage')
const SkillsPage = page(() => import('./pages/SkillsPage'), 'SkillsPage')
const InterviewPage = page(() => import('./pages/InterviewPage'), 'InterviewPage')
const ReportsPage = page(() => import('./pages/ReportsPage'), 'ReportsPage')
const HistoryPage = page(() => import('./pages/HistoryPage'), 'HistoryPage')
const SettingsPage = page(() => import('./pages/SettingsPage'), 'SettingsPage')
const detail = () => import('./pages/DetailPage')
const MatchDetailPage = page(detail, 'MatchDetailPage')
const ResumeDetailPage = page(detail, 'ResumeDetailPage')
const ComparisonDetailPage = page(detail, 'ComparisonDetailPage')

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<DashboardPage />} />
        <Route path="cv" element={<ResumePage />} />
        <Route path="eslesme" element={<JobMatchPage />} />
        <Route path="analiz" element={<Navigate to="/eslesme" replace />} />
        <Route path="analiz/sonuc" element={<Navigate to="/eslesme" replace />} />
        <Route path="karsilastirma" element={<ComparePage />} />
        <Route path="basvurular" element={<ApplicationsPage />} />
        <Route path="yetenekler" element={<SkillsPage />} />
        <Route path="mulakat" element={<InterviewPage />} />
        <Route path="raporlar" element={<ReportsPage />} />
        <Route path="gecmis" element={<HistoryPage />} />
        <Route path="gecmis/cv/:id" element={<ResumeDetailPage />} />
        <Route path="gecmis/karsilastirma/:id" element={<ComparisonDetailPage />} />
        <Route path="gecmis/:id" element={<MatchDetailPage />} />
        <Route path="ayarlar" element={<SettingsPage />} />
        <Route
          path="*"
          element={
            <div className="surface px-6 py-12 text-center">
              <h1 className="text-xl font-semibold">Sayfa bulunamadı</h1>
              <p className="mt-2 text-sm muted">Aradığınız sayfa bu uygulamada yok.</p>
              <Link to="/" className={`${buttonClass('primary')} mt-5`}>Genel Bakış</Link>
            </div>
          }
        />
      </Route>
    </Routes>
  )
}
