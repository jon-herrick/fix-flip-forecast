import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine, Legend,
} from 'recharts'
import type { MacroHistoryPoint } from '../lib/types'
import { fmtDate } from '../lib/format'

interface Series {
  key: keyof MacroHistoryPoint
  label: string
  color: string
  dashed?: boolean
}

interface Props {
  data: MacroHistoryPoint[]
  series: Series[]
  title: string
  unit?: string
  referenceLines?: { y: number; label: string; color?: string }[]
  domain?: [number | 'auto', number | 'auto']
  tickCount?: number
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
function CustomTooltip({ active, payload, label, unit }: any) {
  if (!active || !payload?.length) return null
  return (
    <div className="bg-gray-900 border border-gray-700 rounded-lg p-3 shadow-xl text-xs">
      <p className="text-gray-400 mb-1">{fmtDate(label)}</p>
      {payload.map((p: { name: string; value: number; color: string }) => (
        <p key={p.name} style={{ color: p.color }}>
          {p.name}: <span className="font-semibold">{p.value != null ? `${p.value.toFixed(2)}${unit ?? ''}` : '—'}</span>
        </p>
      ))}
    </div>
  )
}

export default function MacroChart({ data, series, title, unit, referenceLines, domain, tickCount }: Props) {
  const thinned = data.filter((_, i) => i % 3 === 0 || i === data.length - 1)

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-2xl p-5">
      <h3 className="text-sm font-semibold text-gray-300 mb-4">{title}</h3>
      <ResponsiveContainer width="100%" height={200}>
        <LineChart data={data} margin={{ top: 4, right: 8, bottom: 0, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
          <XAxis
            dataKey="date"
            ticks={thinned.map((d) => d.date)}
            tickFormatter={fmtDate}
            tick={{ fill: '#4b5563', fontSize: 10 }}
            axisLine={false}
            tickLine={false}
          />
          <YAxis
            domain={domain ?? ['auto', 'auto']}
            tickCount={tickCount ?? 5}
            tick={{ fill: '#4b5563', fontSize: 10 }}
            axisLine={false}
            tickLine={false}
            tickFormatter={(v) => `${v}${unit ?? ''}`}
            width={40}
          />
          <Tooltip content={<CustomTooltip unit={unit} />} />
          {series.length > 1 && <Legend wrapperStyle={{ fontSize: 11, color: '#9ca3af' }} />}
          {referenceLines?.map((rl) => (
            <ReferenceLine
              key={rl.y}
              y={rl.y}
              stroke={rl.color ?? '#4b5563'}
              strokeDasharray="4 4"
              label={{ value: rl.label, fill: '#6b7280', fontSize: 10, position: 'insideTopRight' }}
            />
          ))}
          {series.map((s) => (
            <Line
              key={s.key}
              type="monotone"
              dataKey={s.key}
              name={s.label}
              stroke={s.color}
              strokeWidth={s.dashed ? 1 : 2}
              strokeDasharray={s.dashed ? '4 4' : undefined}
              dot={false}
              connectNulls
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
