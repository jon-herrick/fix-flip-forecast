export function fmt(v: number | null | undefined, decimals = 1, suffix = ''): string {
  if (v == null || isNaN(v)) return '—'
  return v.toFixed(decimals) + suffix
}

export function fmtPct(v: number | null | undefined, decimals = 1): string {
  return fmt(v, decimals, '%')
}

export function fmtK(v: number | null | undefined): string {
  if (v == null || isNaN(v)) return '—'
  if (Math.abs(v) >= 1000) return (v / 1000).toFixed(1) + 'K'
  return v.toFixed(0)
}

export function fmtDate(iso: string): string {
  const d = new Date(iso)
  return d.toLocaleDateString('en-US', { month: 'short', year: 'numeric' })
}

export function yoyChange(now: number | null, then: number | null): string {
  if (now == null || then == null || then === 0) return '—'
  const pct = ((now - then) / Math.abs(then)) * 100
  const sign = pct >= 0 ? '+' : ''
  return `${sign}${pct.toFixed(1)}%`
}

export function absChange(now: number | null, then: number | null, decimals = 2): string {
  if (now == null || then == null) return '—'
  const diff = now - then
  const sign = diff >= 0 ? '+' : ''
  return `${sign}${diff.toFixed(decimals)}`
}
