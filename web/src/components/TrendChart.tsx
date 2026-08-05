import { useMemo } from 'react'
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { ModelSpec, TrendPoint } from '../types'
import { useTheme } from '../theme'

const COLORS = ['#ff6a3d', '#4c9aff', '#3fb950', '#d29922', '#bc8cff', '#39c5cf']

/** Reads the active theme's CSS variables so charts match both appearances. */
function useChartColors() {
  const { theme } = useTheme()
  return useMemo(() => {
    const s = getComputedStyle(document.documentElement)
    return {
      grid: theme === 'dark' ? 'rgba(255,255,255,0.10)' : 'rgba(20,30,55,0.12)',
      text: s.getPropertyValue('--muted').trim() || '#9aa3b2',
      tooltipBg: s.getPropertyValue('--glass-bg-strong').trim(),
      tooltipBorder: s.getPropertyValue('--glass-border').trim(),
      tooltipText: s.getPropertyValue('--text').trim(),
    }
  }, [theme])
}

interface Props {
  points: TrendPoint[]
  models: ModelSpec[]
  title: string
}

/** Pivots [{date, model_id, value}] into recharts rows: [{date, labelA: v, labelB: v}] */
export default function TrendChart({ points, models, title }: Props) {
  const colors = useChartColors()
  if (points.length === 0) {
    return <div className="info-box">No trend data for this metric yet.</div>
  }
  const labelOf = (id: string) =>
    models.find((m) => m.id === id)?.label ?? id.split('/').pop() ?? id
  const dates = [...new Set(points.map((p) => p.date))].sort()
  const series = [...new Set(points.map((p) => p.model_id))]
  const rows = dates.map((date) => {
    const row: Record<string, string | number> = { date }
    for (const p of points.filter((p) => p.date === date)) {
      row[labelOf(p.model_id)] = p.value
    }
    return row
  })

  return (
    <div>
      <h3>{title}</h3>
      <ResponsiveContainer width="100%" height={280}>
        <LineChart data={rows} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
          <CartesianGrid stroke={colors.grid} strokeDasharray="3 3" />
          <XAxis dataKey="date" stroke={colors.text} fontSize={12} />
          <YAxis stroke={colors.text} fontSize={12} />
          <Tooltip
            contentStyle={{
              background: colors.tooltipBg,
              border: `1px solid ${colors.tooltipBorder}`,
              borderRadius: 12,
              color: colors.tooltipText,
              backdropFilter: 'blur(12px)',
            }}
            labelStyle={{ color: colors.tooltipText }}
          />
          <Legend />
          {series.map((id, i) => (
            <Line
              key={id}
              type="monotone"
              dataKey={labelOf(id)}
              stroke={COLORS[i % COLORS.length]}
              strokeWidth={2}
              dot={{ r: 3 }}
              connectNulls
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
