import { useEffect, useState } from 'react'
import type { DashboardData } from './lib/types'
import { buySignalScore, rehabRiskScore, exitRiskScore } from './lib/scores'
import { fmtDate } from './lib/format'
import GaugeCard from './components/GaugeCard'
import MacroChart from './components/MacroChart'
import IndicatorGrid from './components/IndicatorGrid'

const TABS = ['Overview', 'Indicators', 'Charts'] as const
type Tab = typeof TABS[number]

export default function App() {
  const [data, setData]   = useState<DashboardData | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [tab, setTab]     = useState<Tab>('Overview')

  useEffect(() => {
    fetch('/data/dashboard.json')
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`)
        return r.json()
      })
      .then(setData)
      .catch((e) => setError(e.message))
  }, [])

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center text-red-400 text-sm">
        <div className="text-center">
          <p>Failed to load data: {error}</p>
          <p className="mt-2 text-gray-500">
            Run <code className="text-gray-300 bg-gray-800 px-1 rounded mx-1">python export_json.py</code> first.
          </p>
        </div>
      </div>
    )
  }

  if (!data) {
    return (
      <div className="min-h-screen flex items-center justify-center text-gray-500 text-sm">
        Loading…
      </div>
    )
  }

  const { snapshot, history } = data
  const buy   = buySignalScore(snapshot)
  const rehab = rehabRiskScore(snapshot, history)
  const exit  = exitRiskScore(snapshot, history)

  return (
    <div className="max-w-6xl mx-auto px-4 py-6">
      {/* Header */}
      <div className="flex items-start justify-between mb-6">
        <div>
          <h1 className="text-xl font-bold text-white">Fix &amp; Flip Forecast</h1>
          <p className="text-xs text-gray-500 mt-0.5">
            Orange County, CA · Data through {fmtDate(data.data_through)} · Updated {fmtDate(data.generated_at)}
          </p>
        </div>
        <span className="text-xs text-gray-600 bg-gray-900 border border-gray-800 rounded-full px-3 py-1">
          Macro Dashboard
        </span>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 bg-gray-900 rounded-xl p-1 mb-6 w-fit border border-gray-800">
        {TABS.map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-colors ${
              tab === t ? 'bg-gray-700 text-white' : 'text-gray-500 hover:text-gray-300'
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      {/* Overview Tab */}
      {tab === 'Overview' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <GaugeCard
              title="Buy Signal"
              subtitle="Current macro conditions for acquiring deals"
              gauge={buy}
              flipLabel={{ low: 'Avoid', high: 'Buy' }}
            />
            <GaugeCard
              title="Rehab Cost Pressure"
              subtitle="Materials & labor cost risk to your budget"
              gauge={rehab}
              flipLabel={{ low: 'High risk', high: 'Low risk' }}
            />
            <GaugeCard
              title="Exit Risk"
              subtitle="Risk of slow sale or price cut after rehab"
              gauge={exit}
              flipLabel={{ low: 'High risk', high: 'Low risk' }}
            />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <MacroChart
              data={history}
              title="30yr Mortgage Rate"
              unit="%"
              series={[
                { key: 'mortgage_rate_30yr', label: 'Rate', color: '#f59e0b' },
                { key: 'mortgage_rate_30yr_ma3', label: '3mo avg', color: '#6366f1', dashed: true },
                { key: 'mortgage_rate_30yr_ma12', label: '12mo avg', color: '#8b5cf6', dashed: true },
              ]}
              referenceLines={[{ y: 6, label: '6%', color: '#374151' }]}
            />
            <MacroChart
              data={history}
              title="Months' Supply of Homes"
              unit=" mo"
              series={[{ key: 'months_supply_homes', label: 'Supply', color: '#10b981' }]}
              referenceLines={[
                { y: 4, label: "Balanced (4 mo)", color: '#374151' },
                { y: 6, label: "Buyer's market (6 mo)", color: '#4b5563' },
              ]}
            />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <MacroChart
              data={history}
              title="Consumer Sentiment (leading demand indicator)"
              series={[{ key: 'consumer_sentiment', label: 'Sentiment', color: '#06b6d4' }]}
              referenceLines={[{ y: 80, label: 'Neutral', color: '#374151' }]}
            />
            <MacroChart
              data={history}
              title="Lumber PPI vs Construction PPI"
              series={[
                { key: 'lumber_ppi', label: 'Lumber', color: '#f97316' },
                { key: 'ppi_construction', label: 'Construction', color: '#a78bfa' },
              ]}
            />
          </div>
        </div>
      )}

      {/* Indicators Tab */}
      {tab === 'Indicators' && (
        <IndicatorGrid snapshot={snapshot} history={history} />
      )}

      {/* Charts Tab */}
      {tab === 'Charts' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <MacroChart
            data={history}
            title="30yr Mortgage Rate"
            unit="%"
            series={[
              { key: 'mortgage_rate_30yr', label: 'Rate', color: '#f59e0b' },
              { key: 'mortgage_rate_30yr_ma3', label: '3mo avg', color: '#6366f1', dashed: true },
              { key: 'mortgage_rate_30yr_ma12', label: '12mo avg', color: '#8b5cf6', dashed: true },
            ]}
          />
          <MacroChart
            data={history}
            title="Months' Supply of Homes"
            unit=" mo"
            series={[{ key: 'months_supply_homes', label: 'Supply', color: '#10b981' }]}
            referenceLines={[{ y: 4, label: '4 mo', color: '#374151' }]}
          />
          <MacroChart
            data={history}
            title="Consumer Sentiment"
            series={[{ key: 'consumer_sentiment', label: 'Sentiment', color: '#06b6d4' }]}
          />
          <MacroChart
            data={history}
            title="Federal Funds Rate"
            unit="%"
            series={[{ key: 'fed_funds_rate', label: 'Fed Funds', color: '#ec4899' }]}
          />
          <MacroChart
            data={history}
            title="Lumber PPI vs Construction PPI"
            series={[
              { key: 'lumber_ppi', label: 'Lumber', color: '#f97316' },
              { key: 'ppi_construction', label: 'Construction', color: '#a78bfa' },
            ]}
          />
          <MacroChart
            data={history}
            title="Home Price Index (S&P / Case-Shiller)"
            series={[{ key: 'home_price_index_sp', label: 'HPI', color: '#22d3ee' }]}
          />
          <MacroChart
            data={history}
            title="Unemployment Rate"
            unit="%"
            series={[{ key: 'unemployment_rate', label: 'Unemployment', color: '#f87171' }]}
            referenceLines={[{ y: 5, label: '5%', color: '#374151' }]}
          />
          <MacroChart
            data={history}
            title="Real Mortgage Rate (Rate − YoY CPI)"
            unit="%"
            series={[{ key: 'real_mortgage_rate', label: 'Real Rate', color: '#facc15' }]}
            referenceLines={[{ y: 0, label: '0%', color: '#374151' }]}
          />
          <MacroChart
            data={history}
            title="Delinquency Rate"
            unit="%"
            series={[{ key: 'delinquency_rate', label: 'Delinquency', color: '#fb923c' }]}
          />
          <MacroChart
            data={history}
            title="Credit Tightening (% Banks)"
            unit="%"
            series={[{ key: 'credit_tightening', label: 'Tightening', color: '#c084fc' }]}
            referenceLines={[{ y: 0, label: 'Neutral', color: '#374151' }]}
          />
          <MacroChart
            data={history}
            title="Housing Starts & Permits (thousands)"
            series={[
              { key: 'housing_starts', label: 'Starts', color: '#4ade80' },
              { key: 'building_permits', label: 'Permits', color: '#86efac', dashed: true },
            ]}
          />
          <MacroChart
            data={history}
            title="Mortgage Rate Volatility (3mo rolling σ)"
            unit="%"
            series={[{ key: 'mortgage_rate_volatility', label: 'Volatility', color: '#fbbf24' }]}
          />
        </div>
      )}

      <p className="text-xs text-gray-700 text-center mt-8">
        Sources: FRED (Federal Reserve) · Yahoo Finance · Zillow Research · Refreshed daily via Mac Mini cron
      </p>
    </div>
  )
}
