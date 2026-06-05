export interface MacroSnapshot {
  date: string
  mortgage_rate_30yr: number | null
  mortgage_rate_30yr_ma3: number | null
  mortgage_rate_30yr_ma12: number | null
  months_supply_homes: number | null
  consumer_sentiment: number | null
  consumer_sentiment_lag12: number | null
  unemployment_rate: number | null
  fed_funds_rate: number | null
  real_mortgage_rate: number | null
  lumber_ppi: number | null
  ppi_construction: number | null
  home_price_index_sp: number | null
  delinquency_rate: number | null
  credit_tightening: number | null
  housing_starts: number | null
  building_permits: number | null
  cpi: number | null
  mortgage_rate_volatility: number | null
}

export interface MacroHistoryPoint {
  date: string
  mortgage_rate_30yr: number | null
  mortgage_rate_30yr_ma3: number | null
  mortgage_rate_30yr_ma12: number | null
  months_supply_homes: number | null
  consumer_sentiment: number | null
  unemployment_rate: number | null
  fed_funds_rate: number | null
  real_mortgage_rate: number | null
  lumber_ppi: number | null
  ppi_construction: number | null
  home_price_index_sp: number | null
  delinquency_rate: number | null
  credit_tightening: number | null
  housing_starts: number | null
  building_permits: number | null
  mortgage_rate_volatility: number | null
}

export interface DashboardData {
  generated_at: string
  data_through: string
  snapshot: MacroSnapshot
  history: MacroHistoryPoint[]
}

export type GaugeLevel = 'green' | 'yellow' | 'red'

export interface GaugeScore {
  score: number       // 0–100
  level: GaugeLevel
  label: string
  components: { name: string; contribution: number; note: string }[]
}
