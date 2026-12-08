import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Area,
  AreaChart,
  CartesianGrid,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  ArrowRight,
  BarChart3,
  BriefcaseBusiness,
  CalendarDays,
  ChevronRight,
  FileText,
  GitCompare,
  Mic,
  Plus,
  Sparkles,
  Target,
} from 'lucide-react'
import { ChartTooltip } from '../components/ChartTooltip'
import { useStore } from '../hooks/store-context'
import { categoryTotals, developmentTopics, scoreHistory, upcomingInterviews } from '../utils/analytics'
import { countSkillFrequency } from '../utils/analysis'
import { APPLICATION_STATUSES } from '../utils/constants'
import { averageScore, formatScore } from '../utils/format'

const WEEK = 7 * 24 * 60 * 60 * 1000
const BAR_COLORS = ['#65B86A', '#FF783E', '#FFBF36', '#2855FF']
const DATE_TONES = ['#FFF1EA', '#EEF2FF', '#EEF8EF', '#FFF8E6']

function mean(values) {
  const numbers = values.filter((value) => typeof value === 'number' && Number.isFinite(value))
  if (!numbers.length) return null
  return numbers.reduce((sum, value) => sum + value, 0) / numbers.length
}

function signed(value) {
  const text = formatScore(Math.abs(value))
  if (value > 0.05) return { text: `+${text} önceki analize göre`, up: true }
  if (value < -0.05) return { text: `${formatScore(value)} önceki analize göre`, up: false }
  return { text: 'Önceki analizle aynı', up: false }
}

function dayParts(day) {
  if (!day) return null
  const [year, month, date] = day.split('-').map(Number)
  if (!year || !month || !date) return null
  const value = new Date(year, month - 1, date)
  return {
    day: new Intl.DateTimeFormat('tr-TR', { day: 'numeric' }).format(value),
    month: new Intl.DateTimeFormat('tr-TR', { month: 'short' }).format(value),
  }
}

function RadarTick({ x = 0, y = 0, cx = 0, payload }) {
  const text = String(payload?.value ?? '')
  const shown = text.length > 12 ? `${text.slice(0, 11)}…` : text
  const anchor = x > cx + 6 ? 'start' : x < cx - 6 ? 'end' : 'middle'
  return (
    <text x={x} y={y} dy={3} textAnchor={anchor} fill="var(--app-muted)" fontSize={10}>
      <title>{text}</title>
      {shown}
    </text>
  )
}

function axisDate(iso) {
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return ''
  return new Intl.DateTimeFormat('tr-TR', { day: 'numeric', month: 'short' }).format(date)
}

function ScoreRing({ value }) {
  const ready = typeof value === 'number'
  const score = ready ? Math.max(0, Math.min(100, value)) : 0
  const radius = 52
  const circumference = 2 * Math.PI * radius
  return (
    <div className="relative mx-auto h-[8.6rem] w-[8.6rem]">
      <svg viewBox="0 0 148 148" className="h-full w-full -rotate-90" role="img" aria-label={ready ? `Genel uyum ${formatScore(value)}` : 'Genel uyum yok'}>
        <circle cx="74" cy="74" r={radius} fill="none" stroke="#f3efe9" strokeWidth="16" />
        {ready ? (
          <circle
            cx="74"
            cy="74"
            r={radius}
            fill="none"
            stroke="url(#matchRing)"
            strokeWidth="16"
            strokeLinecap="round"
            strokeDasharray={`${(score / 100) * circumference} ${circumference}`}
          />
        ) : null}
        <defs>
          <linearGradient id="matchRing" x1="0" y1="1" x2="1" y2="0">
            <stop offset="0" stopColor="#FF783E" />
            <stop offset="0.5" stopColor="#FFBF36" />
            <stop offset="1" stopColor="#65B86A" />
          </linearGradient>
        </defs>
      </svg>
      <div className="absolute inset-0 grid place-items-center text-center">
        <div>
          <p className="text-3xl font-bold tracking-tight">{ready ? `%${formatScore(value)}` : '—'}</p>
          <p className="text-xs muted">Genel uyum</p>
        </div>
      </div>
    </div>
  )
}

function LastDot({ cx, cy, index, payload, count }) {
  if (cx == null || cy == null) return null
  if (index !== count - 1) return <circle cx={cx} cy={cy} r={3.5} fill="#2855FF" />
  const label = formatScore(payload.genel)
  return (
    <g>
      <circle cx={cx} cy={cy} r={4} fill="#2855FF" />
      <rect x={cx - 16} y={cy - 26} width={32} height={16} rx={8} fill="#2855FF" />
      <text x={cx} y={cy - 15} textAnchor="middle" fill="#fff" fontSize="10">{label}</text>
    </g>
  )
}

function HeroArt() {
  return (
    <svg className="hidden h-36 w-56 shrink-0 lg:block" viewBox="0 0 240 160" aria-hidden="true">
      <path d="M78 28c22-24 78-30 104-6 28 26 22 62-2 82-20 16-18 28-42 34-34 8-70-6-78-34-8-26 2-36 10-52 6-12 4-14 8-24Z" fill="#FF7A45" />
      <path d="M168 42c14 2 22 10 20 18" fill="none" stroke="#2855FF" strokeWidth="5" strokeLinecap="round" />
      <path d="M186 58c8 6 10 8 8 14" fill="none" stroke="#2855FF" strokeWidth="5" strokeLinecap="round" />
      <path d="M52 118c16-18 34-16 46-6" fill="none" stroke="#2855FF" strokeWidth="5" strokeLinecap="round" />
      <ellipse cx="124" cy="78" rx="26" ry="30" fill="#F6C7AE" />
      <path d="M98 70c2-34 22-48 42-40 18 7 28 28 24 46-10-2-16-14-28-12-10 2-18 12-26 10-8-2-12-2-12-4Z" fill="#241C18" />
      <path d="M142 48c14 0 26 12 24 26-2-10-10-14-18-10 2-8-2-14-6-16Z" fill="#241C18" />
      <path d="M112 76c2 2 4 2 5 0M132 76c2 2 4 2 5 0" fill="none" stroke="#241C18" strokeWidth="1.7" strokeLinecap="round" />
      <path d="M118 90c5 5 12 5 16 1" fill="none" stroke="#C56B52" strokeWidth="1.8" strokeLinecap="round" />
      <path d="M96 112c10-18 22-26 34-26s26 10 38 30c-22 18-52 20-72-4Z" fill="#FBF8F4" />
      <path d="M112 112c8 10 22 12 32 4" fill="none" stroke="#E6DED4" strokeWidth="3" strokeLinecap="round" />
    </svg>
  )
}

export function DashboardPage() {
  const { analyses, applications, resumes, settings } = useStore()
  const [span, setSpan] = useState('6')
  const name = settings.displayName.trim()
  const history = scoreHistory(analyses)
  const points = span === '6' ? history.slice(-6) : history
  const chartPoints = points.map((item) => ({ ...item, axis: axisDate(item.at) }))
  const overall = averageScore(analyses)
  const coverage = mean(analyses.map((item) => item.skill_match_score))
  const textual = mean(analyses.map((item) => item.textual_similarity))
  const semantic = mean(analyses.map((item) => item.semantic_similarity))
  const categories = categoryTotals([...analyses, ...resumes]).slice(0, 6)
  const gaps = countSkillFrequency(analyses, 'missing_skills').slice(0, 4)
  const plans = developmentTopics(analyses).slice(0, 4)
  const upcoming = upcomingInterviews(applications)
  const interviews = upcoming.slice(0, 3)
  const active = applications.filter((item) => item.status !== 'rejected').length
  const weekCount = analyses.filter((item) => Date.now() - new Date(item.createdAt).getTime() <= WEEK).length
  const latestDelta = history.length >= 2 ? history.at(-1).genel - history.at(-2).genel : null
  const delta = latestDelta == null ? null : signed(latestDelta)
  const matchHint = overall == null
    ? 'Kayıtlı ilan skoru yok'
    : delta
      ? `${delta.up ? '↗ ' : ''}${delta.text}`
      : 'Önceki analiz yok'
  const latest = [...analyses].sort((a, b) => (b.createdAt || '').localeCompare(a.createdAt || '') )[0]
  const statuses = APPLICATION_STATUSES.map((status) => ({
    ...status,
    value: applications.filter((item) => item.status === status.id).length,
  }))
  const legend = [
    { label: 'Teknik yetenek uyumu', value: coverage, color: '#2855FF' },
    { label: 'Metinsel benzerlik', value: textual, color: '#65B86A' },
    { label: 'Anlamsal benzerlik', value: semantic, color: '#FFBF36' },
  ]

  const weekInterviews = upcoming.filter((item) => {
    if (!item.interviewAt) return false
    const when = new Date(`${item.interviewAt}T00:00:00`).getTime()
    return when >= Date.now() - 24 * 60 * 60 * 1000 && when - Date.now() <= WEEK
  }).length

  return (
    <div className="bento">
      <section className="bento-hero">
        <div>
          <h1 className="hero-title">
            Merhaba{name ? <> <span className="hero-name">{name}</span></> : null},
          </h1>
          {name ? null : (
            <svg className="scribble scribble-start" viewBox="0 0 120 16" aria-hidden="true">
              <path d="M4 10c18-8 28-8 40-2s24 6 40-2 24-4 32 2" fill="none" stroke="#FFBF36" strokeWidth="5" strokeLinecap="round" />
            </svg>
          )}
          <p className="hero-copy muted">Kariyer hedeflerine daha hızlı ulaşman için analizlerini, başvurularını ve gelişimini tek yerde yönet.</p>
        </div>
        <HeroArt />
      </section>

      <Link className="insight-card" to="/cv">
        <span className="grid h-11 w-11 shrink-0 place-items-center rounded-2xl bg-[#FFF1EA] text-[#FF783E]">
          <Sparkles className="h-5 w-5" />
        </span>
        <span>
          <span className="block font-bold">Kariyer Zekâsı</span>
          <span className="mt-1 block text-sm leading-snug muted">CV’ni ve ilanlarını analiz et, örtüşmeyi gör ve gelişim başlıklarını çıkar.</span>
        </span>
        <ArrowRight className="ml-auto h-4 w-4 shrink-0" />
      </Link>

      <article className="stat stat-blue">
        <span className="stat-icon text-[#2855FF]"><BarChart3 className="h-5 w-5" /></span>
        <div>
          <p className="stat-label">Toplam Analiz</p>
          <p className="stat-value">{analyses.length}</p>
          <p className={weekCount ? 'stat-hint hint-up' : 'stat-hint hint-flat'}>{weekCount ? `↗ +${weekCount} bu hafta` : 'Bu hafta yeni yok'}</p>
        </div>
      </article>
      <article className="stat stat-orange">
        <span className="stat-icon text-[#FF783E]"><Target className="h-5 w-5" /></span>
        <div>
          <p className="stat-label">Ortalama Uyum</p>
          <p className="stat-value">{overall == null ? '—' : `%${formatScore(overall)}`}</p>
          <p className={delta?.up ? 'stat-hint hint-up' : 'stat-hint hint-flat'}>{matchHint}</p>
        </div>
      </article>
      <article className="stat stat-green">
        <span className="stat-icon text-[#65B86A]"><BriefcaseBusiness className="h-5 w-5" /></span>
        <div>
          <p className="stat-label">Aktif Başvuru</p>
          <p className="stat-value">{active}</p>
          <p className="stat-hint hint-flat">{active ? 'Reddedilenler hariç' : 'Takip kaydı yok'}</p>
        </div>
      </article>
      <article className="stat stat-yellow">
        <span className="stat-icon text-[#D97706]"><CalendarDays className="h-5 w-5" /></span>
        <div>
          <p className="stat-label">Yaklaşan Mülakat</p>
          <p className="stat-value">{upcoming.length}</p>
          <p className="stat-hint hint-flat">{weekInterviews ? `Bu hafta ${weekInterviews} görüşme` : upcoming.some((item) => item.interviewAt) ? 'Tarihli görüşme var' : 'Tarihli görüşme yok'}</p>
        </div>
      </article>

      <article className="dash-card score-card">
        <h2 className="mb-1 flex items-center gap-1 text-[0.95rem] font-bold">
          Kariyer Uyum Puanın
          <span className="grid h-4 w-4 place-items-center rounded-full text-[10px] text-[#9ca3af]" title="Genel skor bir işe alım olasılığı değildir.">i</span>
        </h2>
        <div className="score-layout">
          <ScoreRing value={overall} />
          <div>
            {legend.map((item) => (
              <p key={item.label} className="legend-row py-0.5">
                <span className="dot" style={{ background: item.color }} />
                <span className="flex-1">{item.label}</span>
                <span className="font-semibold">{item.value == null ? '—' : `%${formatScore(item.value)}`}</span>
              </p>
            ))}
            <Link className="report-pill" to={latest ? `/gecmis/${latest.id}` : '/eslesme'}>
              {latest ? 'Detaylı Analiz Raporu' : 'İlan analizi başlat'} <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      </article>

      <article className="dash-card trend-card">
        <div className="mb-1 flex items-center justify-between gap-2">
          <h2 className="trend-heading">Uyum Puanı Trendi</h2>
          <select className="field w-[5.6rem] shrink-0 rounded-full px-2 py-1 text-xs" aria-label="Trend aralığı" value={span} disabled={!history.length} onChange={(event) => setSpan(event.target.value)}>
            <option value="6">6 analiz</option>
            <option value="all">Tümü</option>
          </select>
        </div>
        {chartPoints.length ? (
          <div className="h-40">
            <ResponsiveContainer>
              <AreaChart data={chartPoints} margin={{ top: 18, right: 8, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="trendFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#2855FF" stopOpacity="0.18" />
                    <stop offset="100%" stopColor="#2855FF" stopOpacity="0" />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="var(--app-line)" vertical={false} />
                <XAxis dataKey="axis" tick={{ fontSize: 11, fill: 'var(--app-muted)' }} axisLine={false} tickLine={false} />
                <YAxis domain={[0, 100]} width={28} tick={{ fontSize: 11, fill: 'var(--app-muted)' }} axisLine={false} tickLine={false} />
                <Tooltip content={<ChartTooltip />} />
                <Area type="monotone" dataKey="genel" name="Genel örtüşme" stroke="#2855FF" strokeWidth={2.5} fill="url(#trendFill)" dot={<LastDot count={chartPoints.length} />} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <div className="trend-frame">
            <p className="muted">Skor çizgisi kaydedilen analizlerden çizilir. Eksen boş bırakıldı.</p>
          </div>
        )}
      </article>

      <article className="action-card">
        <h2 className="mb-2 max-w-[11rem] text-[0.95rem] font-bold leading-tight">Bugün Ne Yapmak İstersin?</h2>
        <svg className="leaf h-8 w-8" viewBox="0 0 32 32" aria-hidden="true">
          <path d="M20 4c6 6 8 14 4 20M24 8c4 2 6 6 4 10" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" />
        </svg>
        <div className="grid gap-2">
          <Link className="action-link primary" to="/eslesme"><Plus className="h-4 w-4" /> Yeni Analiz Başlat</Link>
          <Link className="action-link" to="/cv"><FileText className="h-4 w-4 text-[#2855FF]" /> CV’mi Geliştir</Link>
          <Link className="action-link" to="/karsilastirma"><GitCompare className="h-4 w-4 text-[#65B86A]" /> İş İlanı Karşılaştır</Link>
          <Link className="action-link" to="/mulakat"><Mic className="h-4 w-4 text-[#FF783E]" /> Mülakat Provası Yap</Link>
        </div>
      </article>

      <article className="dash-card tile">
        <h2 className="mb-1 text-[0.95rem] font-bold">Yetenek Analizi</h2>
        {categories.length >= 3 ? (
          <>
            <div className="h-44">
              <ResponsiveContainer>
                <RadarChart data={categories} cx="50%" cy="50%" outerRadius="54%" margin={{ top: 16, right: 28, bottom: 16, left: 28 }}>
                  <PolarGrid stroke="var(--app-line)" />
                  <PolarAngleAxis dataKey="category" tick={<RadarTick />} />
                  <PolarRadiusAxis tick={false} axisLine={false} />
                  <Radar dataKey="count" name="Kategori sayısı" stroke="#FF783E" fill="#2855FF" fillOpacity={0.32} />
                  <Tooltip content={<ChartTooltip />} />
                </RadarChart>
              </ResponsiveContainer>
            </div>
            <p className="text-xs muted">Eksenler kayıt sayısını gösterir, yeterlilik yüzdesi değildir.</p>
          </>
        ) : (
          <div className="radar-frame">
            <svg className="mx-auto mt-2 h-28 w-28" viewBox="0 0 120 120" aria-hidden="true">
              <polygon points="60,12 104,38 104,82 60,108 16,82 16,38" fill="none" stroke="#2855FF" strokeOpacity="0.35" />
              <polygon points="60,32 86,48 86,76 60,90 34,76 34,48" fill="#2855FF" fillOpacity="0.08" stroke="#2855FF" strokeOpacity="0.45" />
            </svg>
            <p className="muted">En az üç kategori kaydı radarın içini doldurur.</p>
          </div>
        )}
      </article>

      <article className="dash-card tile">
        <h2 className="mb-2 text-[0.95rem] font-bold">Gelişim Alanları</h2>
        {gaps.length ? (
          <div className="space-y-3">
            {gaps.map((item, index) => (
              <div key={item.skill}>
                <div className="mb-1 flex justify-between text-sm">
                  <span className="font-medium">{item.skill}</span>
                  <span className="muted">{item.count} kayıt</span>
                </div>
                <div className="bar-track">
                  <div className="bar-fill" style={{ width: `${(item.count / gaps[0].count) * 100}%`, background: BAR_COLORS[index % BAR_COLORS.length] }} />
                </div>
              </div>
            ))}
          </div>
        ) : plans.length && plans[0].topic ? (
          <ul className="space-y-2">
            {plans.map((item) => (
              <li key={item.topic} className="text-sm">
                <span className="font-semibold">{item.topic}</span>
                {item.reason ? <span className="mt-0.5 block text-xs muted">{item.reason}</span> : null}
              </li>
            ))}
          </ul>
        ) : (
          <div className="space-y-3 py-2">
            {BAR_COLORS.slice(0, 3).map((color) => (
              <div key={color} className="bar-track"><div className="bar-fill" style={{ width: '0%', background: color }} /></div>
            ))}
            <p className="text-xs muted">Çubuklar, ilan analizinde özgeçmişte görülmeyen isteklerin sayısından dolar.</p>
          </div>
        )}
        <Link className="mt-4 inline-flex items-center gap-1 text-sm font-semibold text-[#FF783E]" to="/yetenekler">
          Kişisel gelişim planı <ArrowRight className="h-4 w-4" />
        </Link>
      </article>

      <article className="dash-card tile">
        <h2 className="mb-1 text-[0.95rem] font-bold">Başvuru Takibi</h2>
        <table className="plain-table">
          <tbody>
            {statuses.map((status) => (
              <tr key={status.id}>
                <td>
                  <Link className="flex items-center gap-2" to="/basvurular">
                    <span className="track-bar" style={{ background: status.tone }} />
                    {status.label}
                  </Link>
                </td>
                <td className="w-8 text-right font-semibold">{status.value}</td>
                <td className="w-5 text-right text-[#9ca3af]"><ChevronRight className="ml-auto h-4 w-4" /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </article>

      <article className="dash-card tile">
        <div className="mb-2 flex items-center justify-between">
          <h2 className="text-[0.95rem] font-bold">Mülakat Takvimi</h2>
          <Link className="text-xs font-semibold text-[#FF783E]" to="/basvurular">Tümünü Gör</Link>
        </div>
        {interviews.length ? (
          <table className="plain-table">
            <tbody>
              {interviews.map((item, index) => {
                const parts = dayParts(item.interviewAt)
                return (
                  <tr key={item.id}>
                    <td className="w-12">
                      <span className="date-badge" style={{ background: DATE_TONES[index % DATE_TONES.length] }}>
                        {parts ? <><b>{parts.day}</b><small>{parts.month}</small></> : <small>Tarih yok</small>}
                      </span>
                    </td>
                    <td>
                      <span className="block truncate text-sm font-semibold">{item.company || 'Şirket yok'}</span>
                      <span className="block truncate text-xs muted">{item.position}</span>
                    </td>
                    <td className="text-right"><span className="time-pill">—</span></td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        ) : (
          <div className="px-1 py-3 text-center">
            <p className="text-sm font-semibold">Planlı mülakat yok</p>
            <p className="mt-1 text-xs muted">Tarih eklenince satırlar ve saat sütunu burada durur. Saat kaydı yoktur.</p>
            <Link className="report-pill" to="/basvurular">Başvuru ekle <ArrowRight className="h-3.5 w-3.5" /></Link>
          </div>
        )}
      </article>
    </div>
  )
}
