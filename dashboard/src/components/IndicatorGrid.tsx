import type { MacroSnapshot, MacroHistoryPoint } from '../lib/types'
import { fmt, fmtPct, absChange, yoyChange } from '../lib/format'

interface IndicatorDef {
  label: string
  key: keyof MacroSnapshot
  histKey: keyof MacroHistoryPoint
  format: (v: number | null) => string
  diffFn: (now: number | null, then: number | null) => string
  goodDir: 'up' | 'down' | 'neutral'
  description: string
}

const INDICATORS: IndicatorDef[] = [
  {
    label: '30yr Mortgage Rate',
    key: 'mortgage_rate_30yr',
    histKey: 'mortgage_rate_30yr',
    format: (v) => fmtPct(v, 2),
    diffFn: (n, t) => absChange(n, t),
    goodDir: 'down',
    description: 'Lower = more buyers qualify',
  },
  {
    label: "Months' Supply",
    key: 'months_supply_homes',
    histKey: 'months_supply_homes',
    format: (v) => fmt(v, 1, ' mo'),
    diffFn: (n, t) => absChange(n, t, 1),
    goodDir: 'down',
    description: '<4 = seller\'s market',
  },
  {
    label: 'Consumer Sentiment',
    key: 'consumer_sentiment',
    histKey: 'consumer_sentiment',
    format: (v) => fmt(v, 1),
    diffFn: (n, t) => absChange(n, t, 1),
    goodDir: 'up',
    description: 'U of Michigan index',
  },
  {
    label: 'Fed Funds Rate',
    key: 'fed_funds_rate',
    histKey: 'fed_funds_rate',
    format: (v) => fmtPct(v, 2),
    diffFn: (n, t) => absChange(n, t),
    goodDir: 'down',
    description: 'Drives all credit costs',
  },
  {
    label: 'Unemployment',
    key: 'unemployment_rate',
    histKey: 'unemployment_rate',
    format: (v) => fmtPct(v, 1),
    diffFn: (n, t) => absChange(n, t, 1),
    goodDir: 'down',
    description: 'Local labor market health',
  },
  {
    label: 'Home Price Index',
    key: 'home_price_index_sp',
    histKey: 'home_price_index_sp',
    format: (v) => fmt(v, 1),
    diffFn: yoyChange,
    goodDir: 'up',
    description: 'S&P/Case-Shiller HPI',
  },
  {
    label: 'Lumber PPI',
    key: 'lumber_ppi',
    histKey: 'lumber_ppi',
    format: (v) => fmt(v, 0),
    diffFn: yoyChange,
    goodDir: 'down',
    description: 'Rehab materials bellwether',
  },
  {
    label: 'Construction PPI',
    key: 'ppi_construction',
    histKey: 'ppi_construction',
    format: (v) => fmt(v, 0),
    diffFn: yoyChange,
    goodDir: 'down',
    description: 'Contractor cost benchmark',
  },
  {
    label: 'Delinquency Rate',
    key: 'delinquency_rate',
    histKey: 'delinquency_rate',
    format: (v) => fmtPct(v, 2),
    diffFn: (n, t) => absChange(n, t),
    goodDir: 'down',
    description: 'Rising = distress ahead',
  },
  {
    label: 'Rate Volatility',
    key: 'mortgage_rate_volatility',
    histKey: 'mortgage_rate_volatility',
    format: (v) => fmt(v, 3, ' σ'),
    diffFn: (n, t) => absChange(n, t, 3),
    goodDir: 'down',
    description: '3mo rolling std — buyers freeze when high',
  },
  {
    label: 'Credit Tightening',
    key: 'credit_tightening',
    histKey: 'credit_tightening',
    format: (v) => fmt(v, 1, '%'),
    diffFn: (n, t) => absChange(n, t, 1),
    goodDir: 'down',
    description: '% banks tightening loans',
  },
  {
    label: 'Real Mortgage Rate',
    key: 'real_mortgage_rate',
    histKey: 'real_mortgage_rate',
    format: (v) => fmtPct(v, 2),
    diffFn: (n, t) => absChange(n, t),
    goodDir: 'down',
    description: 'Nominal rate − YoY inflation',
  },
]

interface Props {
  snapshot: MacroSnapshot
  history: MacroHistoryPoint[]
}

function dirColor(diff: string, goodDir: 'up' | 'down' | 'neutral'): string {
  if (diff === '—' || goodDir === 'neutral') return 'text-gray-500'
  const isPositive = diff.startsWith('+')
  if (goodDir === 'up') return isPositive ? 'text-emerald-400' : 'text-red-400'
  return isPositive ? 'text-red-400' : 'text-emerald-400'
}

export default function IndicatorGrid({ snapshot, history }: Props) {
  const yearAgo = history.length >= 12 ? history[history.length - 12] : null

  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3">
      {INDICATORS.map((ind) => {
        const now  = snapshot[ind.key] as number | null
        const then = yearAgo ? yearAgo[ind.histKey] as number | null : null
        const diff = ind.diffFn(now, then)
        const dc   = dirColor(diff, ind.goodDir)

        return (
          <div key={ind.key} className="bg-gray-900 border border-gray-800 rounded-xl p-4">
            <p className="text-xs text-gray-500 mb-1">{ind.label}</p>
            <p className="text-2xl font-bold text-white">{ind.format(now)}</p>
            <div className="flex items-baseline gap-1 mt-1">
              <span className={`text-xs font-medium ${dc}`}>{diff}</span>
              <span className="text-xs text-gray-600">1yr</span>
            </div>
            <p className="text-xs text-gray-600 mt-2 leading-tight">{ind.description}</p>
          </div>
        )
      })}
    </div>
  )
}
