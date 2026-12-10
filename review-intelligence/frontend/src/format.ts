export type Tone = 'low' | 'moderate' | 'high' | 'neutral' | 'blocked'

/** Visual tone for a route identifier returned by the API. */
export function routeTone(route: string | null | undefined): Tone {
  switch (route) {
    case 'REDUCED_REVIEW_CANDIDATE':
      return 'low'
    case 'ONE_REVIEWER':
      return 'moderate'
    case 'TWO_REVIEWERS':
    case 'MANDATORY_ESCALATION':
      return 'high'
    case 'BLOCK_UNDER_EXISTING_CI':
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
  change_static: 'Change and static signals',
  llm_severity: 'Simulated LLM severity only',
  combined: 'Combined',
}

export const VERDICT_LABELS: Record<string, string> = {
  approve: 'Approve',
  'needs clarification': 'Needs clarification',
  'do not ship': 'Do not ship',
}
