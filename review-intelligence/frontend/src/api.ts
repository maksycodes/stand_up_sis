// Typed client for the FastAPI backend. Every value rendered by the dashboard
// comes from these calls; the frontend holds no routing logic of its own.

export type Severity = 'critical' | 'high' | 'medium' | 'low' | 'info'
export const SEVERITIES: Severity[] = ['critical', 'high', 'medium', 'low', 'info']
export type Verdict = 'approve' | 'needs clarification' | 'do not ship'
export const VERDICTS: { value: Verdict; label: string }[] = [
  { value: 'approve', label: 'Approve' },
  { value: 'needs clarification', label: 'Needs clarification (unresolved)' },
  { value: 'do not ship', label: 'Do not ship' },
]

export interface Finding {
  severity: Severity
  summary: string
}

export type CiStatus = 'passed' | 'failed' | 'not_reported'

export interface Scenario {
  id: string
  original_case: string | null
  title: string
  narrative: string
  component_area: string
  lines_changed: number
  files_affected: number
  static_analysis_warnings: number
  sensitive_component: boolean
  ci_status: CiStatus
  risk_index: number | null
  ai_output: unknown
  featured?: boolean
}

export interface EvaluationRequest {
  scenario_id: string | null
  title: string
  component_area: string
  lines_changed: number
  files_affected: number
  static_analysis_warnings: number
  sensitive_component: boolean
  ci_status: CiStatus
  risk_index: unknown
  ai_output: unknown
}

export interface SafetyCheck {
  code: string
  label: string
  triggered: boolean
  evaluated: boolean
  detail: string
}

export interface Decision {
  policy_version: string
  shadow_mode: true
  enforced: false
  disclaimer: string
  score_route: string | null
  score_route_label: string | null
  final_route: string
  final_route_label: string
  final_route_detail: string
  original_reason: string
  effective_policy: string
  override_triggered: boolean
  fallback_triggered: boolean
  ci_blocked: boolean
  risk_index: number | null
  risk_index_valid: boolean
  risk_index_problem: string | null
  ai_output_valid: boolean
  ai_output_problem: string | null
  ai_verdict: Verdict | null
  ai_severity_counts: Record<Severity, number>
  safety_checks: SafetyCheck[]
  reasons: string[]
  conflicts: string[]
  summary: string
  existing_policy: {
    name: string
    required_approvals: number
    mandatory_ci_checks: boolean
    description: string
    status: 'unchanged'
  }
  thresholds: { reduced_review_below: number; one_reviewer_up_to_inclusive: number }
}

export interface AuditRecord {
  id: string
  timestamp: string
  scenario_id: string | null
  input_summary: {
    title: string
    component_area: string
    lines_changed: number
    files_affected: number
    static_analysis_warnings: number
    sensitive_component: boolean
    ci_status: string
    risk_index: number | null
    risk_index_valid: boolean
    ai_output_valid: boolean
    ai_verdict: string | null
    ai_severity_counts: Record<Severity, number>
  }
  score_route: string | null
  final_route: string
  override_triggered: boolean
  fallback_triggered: boolean
  reasons: string[]
  policy_version: string
}

export interface ReliabilityBin {
  bin_lower: number
  bin_upper: number
  count: number
  positives: number
  mean_predicted: number | null
  observed_rate: number | null
}

export interface ModelMetrics {
  label: string
  features: string[]
  average_precision: number
  brier_original: number
  brier_recalibrated: number
  brier_change: number
  recalibration_improved_brier: boolean
}

export interface ModelResults {
  generated_at: string
  seed: number
  source: string
  environment: Record<string, string>
  dataset_sizes: { training: number; calibration: number; held_out_test: number }
  positives: { training: number; calibration: number; held_out_test: number }
  defect_prevalence: { training: number; calibration: number; held_out_test: number }
  baselines: { average_precision_random: number; brier_constant_training_prevalence: number }
  models: Record<string, ModelMetrics>
  reliability: Record<string, { original: ReliabilityBin[]; recalibrated: ReliabilityBin[] }>
  recalibration_method: string
  disclaimers: string[]
}

export interface Assumptions {
  monthly_changes: number
  eligible_share: number
  minutes_released_per_change: number
  loaded_cost_per_hour: number
  ai_cost_per_change: number
  monthly_overhead: number
  implementation_cost: number
}
export type ScenarioName = 'conservative' | 'base' | 'optimistic'
export type AssumptionSet = Record<ScenarioName, Assumptions>

export interface BusinessResult {
  assumptions: Assumptions
  eligible_changes_per_month: number
  reviewer_hours_released_per_month: number
  fte_equivalent: number
  gross_capacity_value_per_month: number
  ai_processing_cost_per_month: number
  operating_cost_per_month: number
  net_indicative_value_per_month: number
  net_indicative_value_per_year: number
  operating_break_even_eligible_share: number | null
  break_even_achievable: boolean
  payback_months_after_full_adoption: number | null
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    ...init,
    headers: init?.body ? { 'Content-Type': 'application/json' } : undefined,
  })
  if (!res.ok) {
    let detail = res.statusText
    try {
      const body = await res.json()
      if (Array.isArray(body.detail)) {
        detail = body.detail.map((d: { loc: string[]; msg: string }) => `${d.loc.slice(1).join('.')}: ${d.msg}`).join('; ')
      } else if (body.detail) detail = String(body.detail)
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(res.status, detail)
  }
  return res.status === 204 ? (undefined as T) : ((await res.json()) as T)
}

export const api = {
  health: () => request<{ status: string; policy_version: string }>('/api/health'),
  scenarios: () => request<Scenario[]>('/api/scenarios'),
  evaluate: (body: EvaluationRequest) =>
    request<Decision>('/api/evaluate', { method: 'POST', body: JSON.stringify(body) }),
  record: (body: EvaluationRequest) =>
    request<AuditRecord>('/api/audit', { method: 'POST', body: JSON.stringify(body) }),
  audit: () => request<{ store: string; records: AuditRecord[] }>('/api/audit'),
  clearAudit: () => request<void>('/api/audit', { method: 'DELETE' }),
  modelResults: () => request<ModelResults>('/api/model-results'),
  businessDefaults: () => request<AssumptionSet>('/api/business-case/defaults'),
  businessCase: (body: AssumptionSet) =>
    request<{ scenarios: Record<ScenarioName, BusinessResult>; notes: string[] }>('/api/business-case', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
}

/** Convert the free-text risk index field into what is sent to the API.
 *  Empty -> null (missing). Non-numeric text is sent as-is so the backend
 *  policy engine, not the UI, decides that it is invalid. */
export function parseRiskIndex(text: string): unknown {
  const t = text.trim()
  if (t === '') return null
  const n = Number(t)
  return Number.isFinite(n) ? n : t
}
