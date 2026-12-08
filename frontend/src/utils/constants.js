import {
  BarChart3,
  FileBarChart,
  FileText,
  History,
  Home,
  Mic,
  Scale,
  Search,
  Settings,
  SlidersHorizontal,
} from 'lucide-react'

export const MAX_PDF_BYTES = 5 * 1024 * 1024
export const MAX_JOB_CHARS = 50000
export const MAX_LABEL_CHARS = 120
export const MAX_NOTES_CHARS = 2000
export const MAX_URL_CHARS = 300
export const APP_VERSION = '2.0.0'
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'

export const APPLICATION_STATUSES = [
  { id: 'planned', label: 'Planlanıyor', tone: '#FF783E' },
  { id: 'applied', label: 'Başvuruldu', tone: '#2855FF' },
  { id: 'reviewing', label: 'Değerlendirmede', tone: '#7C93FF' },
  { id: 'interview', label: 'Mülakat', tone: '#65B86A' },
  { id: 'offer', label: 'Teklif', tone: '#FFBF36' },
  { id: 'rejected', label: 'Reddedildi', tone: '#F08AA0' },
]

export const STATUS_LABELS = Object.fromEntries(
  APPLICATION_STATUSES.map((status) => [status.id, status.label]),
)

export const PRIORITIES = [
  { id: 'low', label: 'Düşük' },
  { id: 'normal', label: 'Normal' },
  { id: 'high', label: 'Yüksek' },
]

export const PRIORITY_LABELS = Object.fromEntries(PRIORITIES.map((item) => [item.id, item.label]))

export const NAV_ITEMS = [
  { to: '/', label: 'Genel Bakış', icon: Home, end: true },
  { to: '/cv', label: 'CV Analizi', icon: FileText },
  { to: '/eslesme', label: 'İş İlanı Analizi', icon: Search },
  { to: '/karsilastirma', label: 'İlan Karşılaştırma', icon: Scale },
  { to: '/basvurular', label: 'Başvuru Yönetimi', icon: BarChart3 },
  { to: '/yetenekler', label: 'Yetenek Merkezi', icon: SlidersHorizontal },
  { to: '/mulakat', label: 'Mülakat Hazırlığı', icon: Mic },
  { to: '/raporlar', label: 'Raporlar', icon: FileBarChart },
  { to: '/gecmis', label: 'Geçmiş', icon: History, quiet: true },
  { to: '/ayarlar', label: 'Ayarlar', icon: Settings, quiet: true },
]

export const SECTION_LABELS = {
  education: 'Eğitim',
  experience: 'Deneyim',
  skills: 'Teknik beceriler',
  projects: 'Projeler',
  certifications: 'Sertifikalar',
  languages: 'Diller',
  contact: 'İletişim',
}

export const CHART_COLORS = ['#2855FF', '#FF783E', '#65B86A', '#FFBF36', '#7C93FF', '#F08AA0', '#111827']

export const QUESTION_TYPE_LABELS = {
  technical: 'Teknik',
  behavioral: 'Davranışsal',
  scenario: 'Senaryo',
}

export const DIFFICULTY_LABELS = {
  easy: 'Kolay',
  medium: 'Orta',
  hard: 'Zor',
  all: 'Tümü',
}
