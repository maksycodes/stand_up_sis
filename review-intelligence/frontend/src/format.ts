export type Tone = 'low' | 'moderate' | 'high' | 'neutral' | 'blocked'

/** Visual tone for a route identifier returned by the API. */
export function routeTone(route: string | null | undefined): Tone {
  switch (route) {
    case 'reduced_review_candidate':
      return 'low'
    case 'one_reviewer':
      return 'moderate'
    case 'two_reviewers':
    case 'mandatory_escalation':
      return 'high'
    case 'blocked_by_existing_ci_policy':
      return 'blocked'
    default:
      return 'neutral'
  }
}

export const gbp = (v: number, dp = 0) =>
  v.toLocaleString('en-GB', { style: 'currency', currency: 'GBP', minimumFractionDigits: dp, maximumFractionDigits: dp })

export const num = (v: number, dp = 0) =>
  v.toLocaleString('en-GB', { minimumFractionDigits: dp, maximumFractionDigits: dp })

export const pct = (v: number, dp = 1) => `${(v * 100).toFixed(dp)}%`

export const timeOf = (iso: string) =>
  new Date(iso).toLocaleString('en-GB', {
    day: '2-digit',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  })

export const FEATURE_SET_LABELS: Record<string, string> = {
  change_signals: 'Change-level signals',
  simulated_llm_features: 'Simulated LLM features',
  combined: 'Combined features',
}

export const VERDICT_LABELS: Record<string, string> = {
  ship: 'Ship',
  ship_with_changes: 'Ship with changes',
  do_not_ship: 'Do not ship',
  uncertain: 'Uncertain (unresolved)',
}
