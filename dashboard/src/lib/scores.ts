import type { MacroSnapshot, GaugeScore } from './types'

function clamp(v: number, lo: number, hi: number) {
  return Math.max(lo, Math.min(hi, v))
}

function scale(v: number, bad: number, good: number): number {
  // Returns 0–100 where 100 = best for flipping
  const range = good - bad
  if (range === 0) return 50
  return clamp(((v - bad) / range) * 100, 0, 100)
}

// ── Buy Signal ────────────────────────────────────────────────────────────────
// High score = good conditions to buy and hold.
// Driven by: low/falling mortgage rates, tight supply, strong sentiment, low unemployment.
export function buySignalScore(s: MacroSnapshot): GaugeScore {
  const components: GaugeScore['components'] = []
  const weights: number[] = []
  const scores: number[] = []

  // Mortgage rate level (inverted: lower rate = better)
  if (s.mortgage_rate_30yr != null) {
    const sc = scale(s.mortgage_rate_30yr, 8.5, 3.0) // 3% = great, 8.5%+ = bad
    components.push({ name: '30yr Mortgage Rate', contribution: sc, note: `${s.mortgage_rate_30yr.toFixed(2)}%` })
    scores.push(sc); weights.push(2.5)
  }

  // Mortgage rate trend: ma3 vs ma12 (falling = good)
  if (s.mortgage_rate_30yr_ma3 != null && s.mortgage_rate_30yr_ma12 != null) {
    const diff = s.mortgage_rate_30yr_ma3 - s.mortgage_rate_30yr_ma12
    const sc = scale(diff, 1.5, -1.5) // falling = positive
    const dir = diff < -0.1 ? 'Falling ↓' : diff > 0.1 ? 'Rising ↑' : 'Flat →'
    components.push({ name: 'Rate Trend (3m vs 12m)', contribution: sc, note: dir })
    scores.push(sc); weights.push(1.5)
  }

  // Months supply (inverted: <4 = seller's market = good for flips)
  if (s.months_supply_homes != null) {
    const sc = scale(s.months_supply_homes, 8, 1.5)
    components.push({ name: "Months' Supply", contribution: sc, note: `${s.months_supply_homes.toFixed(1)} mo` })
    scores.push(sc); weights.push(2.0)
  }

  // Consumer sentiment lag-12 (forward-looking demand)
  const sentiment = s.consumer_sentiment_lag12 ?? s.consumer_sentiment
  if (sentiment != null) {
    const sc = scale(sentiment, 50, 110)
    components.push({ name: 'Consumer Sentiment (12m ago)', contribution: sc, note: sentiment.toFixed(1) })
    scores.push(sc); weights.push(1.5)
  }

  // Unemployment (inverted: lower = better)
  if (s.unemployment_rate != null) {
    const sc = scale(s.unemployment_rate, 10, 3)
    components.push({ name: 'Unemployment Rate', contribution: sc, note: `${s.unemployment_rate.toFixed(1)}%` })
    scores.push(sc); weights.push(1.0)
  }

  // Real mortgage rate (inflation-adjusted; negative real rates = great for hard assets)
  if (s.real_mortgage_rate != null) {
    const sc = scale(s.real_mortgage_rate, 5, -1)
    components.push({ name: 'Real Mortgage Rate', contribution: sc, note: `${s.real_mortgage_rate.toFixed(2)}%` })
    scores.push(sc); weights.push(1.0)
  }

  const totalWeight = weights.reduce((a, b) => a + b, 0)
  const weighted = scores.reduce((sum, sc, i) => sum + sc * weights[i], 0)
  const score = totalWeight > 0 ? Math.round(weighted / totalWeight) : 50

  return {
    score,
    level: score >= 60 ? 'green' : score >= 40 ? 'yellow' : 'red',
    label: score >= 60 ? 'Favorable' : score >= 40 ? 'Neutral' : 'Caution',
    components,
  }
}

// ── Rehab Cost Pressure ───────────────────────────────────────────────────────
// Low score = high pressure = budget blowout risk.
// Driven by: lumber PPI YoY, construction PPI YoY, lumber/construction ratio.
export function rehabRiskScore(s: MacroSnapshot, history: { lumber_ppi: number | null; ppi_construction: number | null }[]): GaugeScore {
  const components: GaugeScore['components'] = []
  const weights: number[] = []
  const scores: number[] = []

  // Lumber PPI YoY change (higher = worse)
  const lumberNow = s.lumber_ppi
  const lumber12  = history.length >= 12 ? history[history.length - 12]?.lumber_ppi : null
  if (lumberNow != null && lumber12 != null && lumber12 !== 0) {
    const yoy = ((lumberNow - lumber12) / lumber12) * 100
    const sc = scale(yoy, 40, -10) // -10% YoY = great, +40% = terrible
    components.push({ name: 'Lumber PPI YoY', contribution: sc, note: `${yoy > 0 ? '+' : ''}${yoy.toFixed(1)}%` })
    scores.push(sc); weights.push(2.5)
  } else if (lumberNow != null) {
    const sc = scale(lumberNow, 500, 200)
    components.push({ name: 'Lumber PPI Level', contribution: sc, note: lumberNow.toFixed(0) })
    scores.push(sc); weights.push(1.5)
  }

  // Construction PPI YoY
  const constNow = s.ppi_construction
  const const12  = history.length >= 12 ? history[history.length - 12]?.ppi_construction : null
  if (constNow != null && const12 != null && const12 !== 0) {
    const yoy = ((constNow - const12) / const12) * 100
    const sc = scale(yoy, 20, -5)
    components.push({ name: 'Construction PPI YoY', contribution: sc, note: `${yoy > 0 ? '+' : ''}${yoy.toFixed(1)}%` })
    scores.push(sc); weights.push(2.0)
  }

  // Lumber vs construction ratio (when lumber outpaces construction → rehab blowout risk)
  if (lumberNow != null && constNow != null && constNow !== 0) {
    const ratio = lumberNow / constNow
    const sc = scale(ratio, 2.8, 1.2)
    components.push({ name: 'Lumber / Construction Ratio', contribution: sc, note: ratio.toFixed(2) })
    scores.push(sc); weights.push(1.5)
  }

  const totalWeight = weights.reduce((a, b) => a + b, 0)
  const weighted = scores.reduce((sum, sc, i) => sum + sc * weights[i], 0)
  const score = totalWeight > 0 ? Math.round(weighted / totalWeight) : 50

  // Invert so high score = low risk (consistent with buy signal gauge)
  return {
    score,
    level: score >= 60 ? 'green' : score >= 40 ? 'yellow' : 'red',
    label: score >= 60 ? 'Low Pressure' : score >= 40 ? 'Moderate' : 'High Pressure',
    components,
  }
}

// ── Exit Risk ─────────────────────────────────────────────────────────────────
// High score = easy exit. Low score = risk of sitting on an unsold property.
// Driven by: mortgage rate volatility, credit tightening, delinquency trend.
export function exitRiskScore(
  s: MacroSnapshot,
  history: { delinquency_rate: number | null; credit_tightening: number | null }[]
): GaugeScore {
  const components: GaugeScore['components'] = []
  const weights: number[] = []
  const scores: number[] = []

  // Mortgage rate volatility (high vol = buyers freeze)
  if (s.mortgage_rate_volatility != null) {
    const sc = scale(s.mortgage_rate_volatility, 0.8, 0.05)
    components.push({ name: 'Mortgage Rate Volatility', contribution: sc, note: `±${s.mortgage_rate_volatility.toFixed(2)}%` })
    scores.push(sc); weights.push(2.0)
  }

  // Credit tightening (positive = banks tightening = buyers lose financing)
  if (s.credit_tightening != null) {
    const sc = scale(s.credit_tightening, 50, -20)
    components.push({ name: 'Bank Lending Standards', contribution: sc, note: s.credit_tightening > 0 ? 'Tightening' : 'Easing' })
    scores.push(sc); weights.push(2.0)
  }

  // Delinquency rate trend (rising = distress ahead = demand softening)
  const delinqNow = s.delinquency_rate
  const delinq6 = history.length >= 6 ? history[history.length - 6]?.delinquency_rate : null
  if (delinqNow != null && delinq6 != null) {
    const change = delinqNow - delinq6
    const sc = scale(change, 1.5, -0.5) // falling = better
    components.push({ name: 'Delinquency Rate (6m trend)', contribution: sc, note: `${change > 0 ? '+' : ''}${change.toFixed(2)}% 6mo` })
    scores.push(sc); weights.push(1.5)
  } else if (delinqNow != null) {
    const sc = scale(delinqNow, 8, 1)
    components.push({ name: 'Delinquency Rate', contribution: sc, note: `${delinqNow.toFixed(2)}%` })
    scores.push(sc); weights.push(1.0)
  }

  // Months supply trend (rising supply = harder exit)
  const supplyNow = s.months_supply_homes
  const supply6 = history.length >= 6 ? (history[history.length - 6] as MacroSnapshot | undefined) : null
  if (supplyNow != null) {
    const sc = scale(supplyNow, 8, 1.5)
    components.push({ name: "Months' Supply Level", contribution: sc, note: `${supplyNow.toFixed(1)} mo` })
    scores.push(sc); weights.push(1.0)
  }
  // suppress unused warning
  void supply6

  const totalWeight = weights.reduce((a, b) => a + b, 0)
  const weighted = scores.reduce((sum, sc, i) => sum + sc * weights[i], 0)
  const score = totalWeight > 0 ? Math.round(weighted / totalWeight) : 50

  return {
    score,
    level: score >= 60 ? 'green' : score >= 40 ? 'yellow' : 'red',
    label: score >= 60 ? 'Low Risk' : score >= 40 ? 'Moderate' : 'High Risk',
    components,
  }
}
