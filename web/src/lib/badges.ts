/** Display metadata for server-computed response-profile badge keys.
 *  Every label is comparative within one run — the tooltip says why. */

export interface BadgeMeta {
  label: string
  icon: string
  explanation: string
}

export const BADGE_META: Record<string, BadgeMeta> = {
  fastest: {
    label: 'Fastest',
    icon: '⚡',
    explanation: 'Lowest total response time in this comparison.',
  },
  quickest_start: {
    label: 'Quickest start',
    icon: '🏁',
    explanation: 'First token arrived soonest (Fireworks-reported time-to-first-token).',
  },
  most_concise: {
    label: 'Most concise',
    icon: '✂️',
    explanation: 'Used the fewest output tokens — the shortest answer here.',
  },
  most_detailed: {
    label: 'Most detailed',
    icon: '📚',
    explanation: 'Wrote the longest answer in this comparison.',
  },
  lowest_cost: {
    label: 'Lowest cost',
    icon: '🪙',
    explanation: 'Cheapest estimated cost for this response, from token usage and configured pricing.',
  },
  best_quality: {
    label: 'Judge favorite',
    icon: '⚖️',
    explanation: 'Highest overall score from the anonymized LLM judge, if judging was run.',
  },
  best_checked: {
    label: 'Best checked',
    icon: '✅',
    explanation: 'Highest average on the deterministic checks (exact match, JSON validity, …).',
  },
  clean_finish: {
    label: 'Clean finish',
    icon: '🏁',
    explanation: 'Finished naturally instead of being cut off at the token limit.',
  },
}

export function badgeMeta(key: string): BadgeMeta {
  return BADGE_META[key] ?? { label: key, icon: '•', explanation: '' }
}
