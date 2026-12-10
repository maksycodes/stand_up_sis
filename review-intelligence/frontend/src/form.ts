// Form state and its conversion into an API request. Kept free of routing
// logic: the backend alone decides validity and the recommendation.
import { parseRiskIndex, SEVERITIES, VERDICTS, type EvaluationRequest, type Finding, type Scenario, type Verdict, type CiStatus } from './api'

export type AiMode = 'valid' | 'missing' | 'malformed'

export interface FormState {
  scenarioId: string | null
  modified: boolean
  title: string
  component_area: string
  lines_changed: string
  files_affected: string
  static_analysis_warnings: string
  sensitive_component: boolean
  ci_status: CiStatus
  riskText: string
  aiMode: AiMode
  verdict: Verdict
  findings: Finding[]
  malformedRaw: unknown
}

const DEFAULT_MALFORMED = { verdict: 'LGTM!!', findings: 'none found' }
const VERDICT_VALUES = VERDICTS.map((v) => v.value) as string[]

/** Populate the form from a scenario. This only decides which form controls to
 *  show; whether the AI output is valid is decided by the backend. */
export function fromScenario(s: Scenario): FormState {
  const ai = s.ai_output as { verdict?: unknown; findings?: unknown } | null
  const looksStructured =
    ai !== null &&
    typeof ai === 'object' &&
    VERDICT_VALUES.includes(String(ai.verdict)) &&
    Array.isArray(ai.findings) &&
    ai.findings.every((f) => SEVERITIES.includes((f as Finding)?.severity))
  return {
    scenarioId: s.id,
    modified: false,
    title: s.title,
    component_area: s.component_area,
    lines_changed: String(s.lines_changed),
    files_affected: String(s.files_affected),
    static_analysis_warnings: String(s.static_analysis_warnings),
    sensitive_component: s.sensitive_component,
    ci_status: s.ci_status,
    riskText: s.risk_index === null ? '' : String(s.risk_index),
    aiMode: ai === null ? 'missing' : looksStructured ? 'valid' : 'malformed',
    verdict: looksStructured ? (ai!.verdict as Verdict) : 'approve',
    findings: looksStructured ? (ai!.findings as Finding[]) : [],
    malformedRaw: looksStructured || ai === null ? DEFAULT_MALFORMED : ai,
  }
}

const intOrNull = (t: string) => (t.trim() === '' ? null : Number(t))

export function toRequest(f: FormState): EvaluationRequest {
  return {
    scenario_id: f.scenarioId ? (f.modified ? `${f.scenarioId}-MOD` : f.scenarioId) : 'CUSTOM',
    title: f.title,
    component_area: f.component_area,
    lines_changed: intOrNull(f.lines_changed) as number,
    files_affected: intOrNull(f.files_affected) as number,
    static_analysis_warnings: intOrNull(f.static_analysis_warnings) as number,
    sensitive_component: f.sensitive_component,
    ci_status: f.ci_status,
    risk_index: parseRiskIndex(f.riskText),
    ai_output:
      f.aiMode === 'missing' ? null : f.aiMode === 'malformed' ? f.malformedRaw : { verdict: f.verdict, findings: f.findings },
  }
}

