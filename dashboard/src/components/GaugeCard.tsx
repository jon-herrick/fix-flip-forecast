import type { GaugeScore } from '../lib/types'

const COLORS: Record<GaugeScore['level'], { ring: string; fill: string; badge: string; text: string }> = {
  green:  { ring: 'stroke-emerald-500', fill: 'fill-emerald-500/10', badge: 'bg-emerald-500/20 text-emerald-400', text: 'text-emerald-400' },
  yellow: { ring: 'stroke-amber-400',   fill: 'fill-amber-400/10',   badge: 'bg-amber-400/20 text-amber-300',   text: 'text-amber-300'   },
  red:    { ring: 'stroke-red-500',     fill: 'fill-red-500/10',     badge: 'bg-red-500/20 text-red-400',       text: 'text-red-400'     },
}

interface Props {
  title: string
  subtitle: string
  gauge: GaugeScore
  flipLabel?: { low: string; high: string }
}

export default function GaugeCard({ title, subtitle, gauge, flipLabel }: Props) {
  const c = COLORS[gauge.level]

  // SVG arc gauge: 180° sweep
  const R = 56
  const cx = 80, cy = 75
  const circumference = Math.PI * R   // half circle
  const progress = (gauge.score / 100) * circumference
  const gap = circumference - progress

  return (
    <div className="bg-gray-900 border border-gray-800 rounded-2xl p-6 flex flex-col gap-4">
      <div>
        <h3 className="text-sm font-semibold text-gray-400 uppercase tracking-wider">{title}</h3>
        <p className="text-xs text-gray-600 mt-0.5">{subtitle}</p>
      </div>

      {/* Arc gauge */}
      <div className="flex flex-col items-center">
        <svg width="160" height="90" viewBox="0 0 160 90">
          {/* Track */}
          <path
            d={`M ${cx - R} ${cy} A ${R} ${R} 0 0 1 ${cx + R} ${cy}`}
            fill="none"
            stroke="#1f2937"
            strokeWidth="10"
            strokeLinecap="round"
          />
          {/* Fill */}
          <path
            d={`M ${cx - R} ${cy} A ${R} ${R} 0 0 1 ${cx + R} ${cy}`}
            fill="none"
            className={c.ring}
            strokeWidth="10"
            strokeLinecap="round"
            strokeDasharray={`${progress} ${gap}`}
          />
          {/* Score */}
          <text x={cx} y={cy - 4} textAnchor="middle" className="text-3xl font-bold" fill="white" fontSize="28" fontWeight="700">
            {gauge.score}
          </text>
          <text x={cx} y={cy + 14} textAnchor="middle" fill="#6b7280" fontSize="10">
            out of 100
          </text>
          {flipLabel && (
            <>
              <text x={cx - R - 2} y={cy + 16} textAnchor="end" fill="#4b5563" fontSize="9">{flipLabel.low}</text>
              <text x={cx + R + 2} y={cy + 16} textAnchor="start" fill="#4b5563" fontSize="9">{flipLabel.high}</text>
            </>
          )}
        </svg>

        <span className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-semibold ${c.badge}`}>
          {gauge.label}
        </span>
      </div>

      {/* Component breakdown */}
      <div className="space-y-2">
        {gauge.components.map((comp) => (
          <div key={comp.name} className="flex items-center gap-2">
            <div className="flex-1 min-w-0">
              <div className="flex justify-between items-baseline mb-0.5">
                <span className="text-xs text-gray-400 truncate">{comp.name}</span>
                <span className="text-xs text-gray-500 shrink-0 ml-2">{comp.note}</span>
              </div>
              <div className="h-1 bg-gray-800 rounded-full">
                <div
                  className={`h-1 rounded-full ${
                    comp.contribution >= 60 ? 'bg-emerald-500' :
                    comp.contribution >= 40 ? 'bg-amber-400' : 'bg-red-500'
                  }`}
                  style={{ width: `${comp.contribution}%` }}
                />
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
