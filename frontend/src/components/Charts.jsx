import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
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
import { CHART_COLORS } from '../utils/constants'
import { ChartTooltip } from './ChartTooltip'
import { EmptyState } from './EmptyState'

const axis = { fontSize: 12, fill: 'var(--app-muted)' }
const barRadius = [8, 8, 0, 0]
const rowRadius = [0, 8, 8, 0]

function shortDate(value) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return new Intl.DateTimeFormat('tr-TR', { day: 'numeric', month: 'short' }).format(date)
}

function wrapLabel(value, size = 16) {
  const text = String(value ?? '')
  if (text.length <= size) return [text]
  const splitAt = text.lastIndexOf(' ', size)
  const cut = splitAt > 6 ? splitAt : size
  const rest = text.slice(cut).trim()
  return [text.slice(0, cut).trim(), rest.length > size ? `${rest.slice(0, size - 1)}…` : rest]
}

function CategoryTick({ x = 0, y = 0, payload }) {
  const lines = wrapLabel(payload?.value, 18)
  return (
    <text x={x - 6} y={y} textAnchor="end" fill="var(--app-muted)" fontSize={11}>
      {lines.map((line, index) => (
        <tspan key={line} x={x - 6} dy={index === 0 ? (lines.length > 1 ? -6 : 4) : 13}>{line}</tspan>
      ))}
    </text>
  )
}

function BottomTick({ x = 0, y = 0, payload }) {
  const lines = wrapLabel(payload?.value, 14)
  return (
    <g transform={`translate(${x},${y})`}>
      <text textAnchor="middle" fill="var(--app-muted)" fontSize={11}>
        {lines.map((line, index) => (
          <tspan key={line} x={0} dy={index === 0 ? 14 : 13}>{line}</tspan>
        ))}
      </text>
    </g>
  )
}

function PolarTick({ x = 0, y = 0, cx = 0, payload }) {
  const text = String(payload?.value ?? '')
  const shown = text.length > 16 ? `${text.slice(0, 15)}…` : text
  const anchor = x > cx + 8 ? 'start' : x < cx - 8 ? 'end' : 'middle'
  return (
    <text x={x} y={y} dy={4} textAnchor={anchor} fill="var(--app-muted)" fontSize={11}>
      {shown}
    </text>
  )
}

function WrapLegend({ payload }) {
  if (!payload?.length) return null
  return (
    <ul className="chart-legend">
      {payload.map((item) => (
        <li key={item.value}>
          <i style={{ background: item.color }} />
          <span>{item.value}</span>
        </li>
      ))}
    </ul>
  )
}

export function ScoreHistoryChart({ data }) {
  if (!data.length) return <EmptyState title="Skor geçmişi yok" description="Kaydedilmiş ilan analizi oldukça burada çizilir." />
  const points = data.map((item) => ({
    ...item,
    axis: item.at ? shortDate(item.at) : wrapLabel(item.label, 14).join(' '),
  }))
  return (
    <div className="chart-frame">
      <ResponsiveContainer>
        <AreaChart data={points} margin={{ top: 12, right: 18, left: 0, bottom: 4 }}>
          <defs>
            <linearGradient id="scoreFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#2855FF" stopOpacity="0.28" />
              <stop offset="100%" stopColor="#2855FF" stopOpacity="0.02" />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="var(--app-line)" vertical={false} />
          <XAxis dataKey="axis" tick={axis} interval={0} hide={points.length > 8} padding={{ left: 12, right: 12 }} />
          <YAxis domain={[0, 100]} tick={axis} width={32} />
          <Tooltip content={<ChartTooltip />} />
          <Area type="monotone" dataKey="genel" name="Genel örtüşme" stroke="#2855FF" strokeWidth={2.6} fill="url(#scoreFill)" isAnimationActive={false} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}

export function StatusChart({ data }) {
  if (!data.length) return <EmptyState title="Başvuru dağılımı yok" description="Başvuru eklediğinizde durumlar burada görünür." />
  return (
    <div className="chart-frame">
      <ResponsiveContainer>
        <PieChart margin={{ top: 4, bottom: 8 }}>
          <Pie data={data} dataKey="value" nameKey="name" innerRadius={48} outerRadius={70} paddingAngle={3} cx="50%" cy="46%" stroke="none" isAnimationActive={false}>
            {data.map((item) => <Cell key={item.id} fill={item.fill} />)}
          </Pie>
          <Legend content={<WrapLegend />} verticalAlign="bottom" />
          <Tooltip content={<ChartTooltip />} />
        </PieChart>
      </ResponsiveContainer>
    </div>
  )
}

export function SkillBarChart({ data }) {
  if (!data.length) return <EmptyState title="Yetenek dağılımı yok" description="Kayıtlı analizlerde katalog yeteneği yok." />
  const height = Math.min(560, Math.max(220, data.length * 42 + 56))
  return (
    <div className="w-full" style={{ height }}>
      <ResponsiveContainer>
        <BarChart data={data} layout="vertical" margin={{ top: 8, right: 16, left: 4, bottom: 4 }} barCategoryGap="28%">
          <CartesianGrid stroke="var(--app-line)" horizontal={false} />
          <XAxis type="number" allowDecimals={false} tick={axis} />
          <YAxis type="category" dataKey="skill" width={148} interval={0} tick={<CategoryTick />} />
          <Tooltip content={<ChartTooltip />} />
          <Legend content={<WrapLegend />} />
          <Bar dataKey="matched" name="Eşleşen" fill="#65B86A" radius={rowRadius} isAnimationActive={false} />
          <Bar dataKey="missing" name="CV'de tespit edilemeyen" fill="#FF783E" radius={rowRadius} isAnimationActive={false} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

export function CategoryChart({ data }) {
  if (!data.length) return <EmptyState title="Kategori verisi yok" description="Kategori dökümü içeren kayıtlı bir analiz yok." />
  if (data.length >= 3) {
    return (
      <div className="chart-frame">
        <ResponsiveContainer>
          <RadarChart data={data} cx="50%" cy="50%" outerRadius="62%" margin={{ top: 18, right: 32, bottom: 18, left: 32 }}>
            <PolarGrid stroke="var(--app-line)" />
            <PolarAngleAxis dataKey="category" tick={<PolarTick />} />
            <PolarRadiusAxis tick={false} axisLine={false} />
            <Radar dataKey="count" name="Kategori sayısı" stroke="#FF783E" fill="#2855FF" fillOpacity={0.32} isAnimationActive={false} />
            <Tooltip content={<ChartTooltip />} />
          </RadarChart>
        </ResponsiveContainer>
      </div>
    )
  }
  const height = Math.max(180, data.length * 48 + 40)
  return (
    <div className="w-full" style={{ height }}>
      <ResponsiveContainer>
        <BarChart data={data} layout="vertical" margin={{ top: 8, right: 16, left: 4, bottom: 4 }}>
          <CartesianGrid stroke="var(--app-line)" horizontal={false} />
          <XAxis type="number" allowDecimals={false} tick={axis} />
          <YAxis type="category" dataKey="category" width={148} interval={0} tick={<CategoryTick />} />
          <Tooltip content={<ChartTooltip />} />
          <Bar dataKey="count" name="Yetenek sayısı" radius={rowRadius} isAnimationActive={false}>
            {data.map((item, index) => <Cell key={item.category} fill={CHART_COLORS[index % CHART_COLORS.length]} />)}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

export function GroupedScoreChart({ data }) {
  if (!data.length) return <EmptyState title="Karşılaştırma grafiği yok" description="En az iki ilan sonucu geldiğinde grafik oluşur." />
  return (
    <div className="chart-frame chart-frame-tall">
      <ResponsiveContainer>
        <BarChart data={data} barCategoryGap="22%" margin={{ top: 8, right: 8, left: 0, bottom: 28 }}>
          <CartesianGrid stroke="var(--app-line)" vertical={false} />
          <XAxis dataKey="name" interval={0} tick={<BottomTick />} height={48} />
          <YAxis domain={[0, 100]} tick={axis} width={32} />
          <Tooltip content={<ChartTooltip />} />
          <Legend content={<WrapLegend />} />
          <Bar dataKey="genel" name="Genel örtüşme" fill="#2855FF" radius={barRadius} isAnimationActive={false} />
          <Bar dataKey="metin" name="TF-IDF" fill="#FF783E" radius={barRadius} isAnimationActive={false} />
          <Bar dataKey="kapsam" name="Yetenek kapsamı" fill="#65B86A" radius={barRadius} isAnimationActive={false} />
          <Bar dataKey="anlamsal" name="Anlamsal" fill="#FFBF36" radius={barRadius} isAnimationActive={false} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
