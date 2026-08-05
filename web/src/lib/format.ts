/** Shared display helpers. */

export function formatContextWindow(tokens: number | null): string {
  if (tokens == null) return 'unknown'
  if (tokens >= 1_000_000) return `${(tokens / 1_000_000).toFixed(tokens % 1_000_000 ? 1 : 0)}M tokens`
  return `${Math.round(tokens / 1024)}K tokens`
}

export function formatPricePerMtok(usd: number | null): string {
  if (usd == null) return 'n/a'
  return `$${usd.toFixed(2)}`
}

export function formatCost(usd: number | null): string {
  if (usd == null) return 'n/a'
  if (usd < 0.0001) return '<$0.0001'
  return `$${usd.toFixed(4)}`
}

export function formatLatency(s: number | null): string {
  if (s == null) return 'n/a'
  return `${s.toFixed(2)}s`
}

export function shortModelId(id: string): string {
  return id.split('/').pop() ?? id
}
