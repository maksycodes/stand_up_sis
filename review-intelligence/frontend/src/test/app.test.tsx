import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { parseRiskIndex, type Decision, type EvaluationRequest, type Scenario } from '../api'
import { routeTone } from '../format'
import DecisionView from '../components/DecisionView'
import RoutingPage from '../pages/RoutingPage'
import { toRequest } from '../form'

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

const scenario: Scenario = {
  id: 'SYN-004',
  title: 'Session token refresh logic',
  narrative: 'Key demonstration.',
  component_area: 'Authentication',
  lines_changed: 38,
  files_affected: 2,
  static_analysis_warnings: 0,
  sensitive_component: true,
  ci_status: 'passed',
  risk_index: 22,
  ai_output: { verdict: 'ship', findings: [] },
  featured: true,
}

function decision(overrides: Partial<Decision> = {}): Decision {
  return {
    policy_version: 'policy-test',
    shadow_mode: true,
    enforced: false,
    disclaimer: 'Hypothetical shadow-mode recommendation.',
    score_route: 'reduced_review_candidate',
    score_route_label: 'Reduced-review candidate',
    final_route: 'mandatory_escalation',
    final_route_label: 'LABEL-FROM-API',
    final_route_detail: 'Detail from API',
    override_triggered: true,
    fallback_triggered: false,
    ci_blocked: false,
    risk_index: 22,
    risk_index_valid: true,
    risk_index_problem: null,
    ai_output_valid: true,
    ai_output_problem: null,
    ai_verdict: 'ship',
    ai_severity_counts: { critical: 0, high: 0, medium: 0, low: 0, info: 0 },
    safety_checks: [
      { code: 'sensitive_component', label: 'Sensitive component', triggered: true, evaluated: true, detail: 'x' },
      { code: 'critical_finding', label: 'Critical AI finding', triggered: false, evaluated: true, detail: 'x' },
    ],
    reasons: ['Reason one from API'],
    conflicts: [],
    summary: 'Summary from API',
    existing_policy: { name: 'n', required_approvals: 1, mandatory_ci_checks: true, description: 'd', status: 'unchanged' },
    thresholds: { reduced_review_below: 50, one_reviewer_up_to_inclusive: 70 },
    ...overrides,
  }
}

describe('parseRiskIndex', () => {
  it('treats empty input as missing', () => expect(parseRiskIndex('  ')).toBeNull())
  it('parses numbers', () => expect(parseRiskIndex('49.5')).toBe(49.5))
  it('passes non-numeric text through for the backend to judge', () => expect(parseRiskIndex('high')).toBe('high'))
})

describe('routeTone', () => {
  it('maps routes to risk tones', () => {
    expect(routeTone('reduced_review_candidate')).toBe('low')
    expect(routeTone('one_reviewer')).toBe('moderate')
    expect(routeTone('mandatory_escalation')).toBe('high')
    expect(routeTone('blocked_by_existing_ci_policy')).toBe('blocked')
    expect(routeTone('retain_existing_policy')).toBe('neutral')
  })
})

describe('toRequest', () => {
  const base = {
    scenarioId: 'SYN-001',
    modified: false,
    title: 't',
    component_area: '',
    lines_changed: '10',
    files_affected: '1',
    static_analysis_warnings: '0',
    sensitive_component: false,
    ci_status: 'passed' as const,
    riskText: '30',
    aiMode: 'valid' as const,
    verdict: 'ship' as const,
    findings: [],
    malformedRaw: { verdict: 'LGTM!!', findings: 'none found' },
  }
  it('builds structured AI output', () => {
    expect(toRequest(base).ai_output).toEqual({ verdict: 'ship', findings: [] })
  })
  it('sends null for missing AI output and missing index', () => {
    const r = toRequest({ ...base, aiMode: 'missing', riskText: '' })
    expect(r.ai_output).toBeNull()
    expect(r.risk_index).toBeNull()
  })
  it('sends malformed AI output unchanged', () => {
    expect(toRequest({ ...base, aiMode: 'malformed' }).ai_output).toEqual({ verdict: 'LGTM!!', findings: 'none found' })
  })
  it('marks modified scenarios in the audit identifier', () => {
    expect(toRequest({ ...base, modified: true }).scenario_id).toBe('SYN-001-MOD')
  })
})

describe('DecisionView', () => {
  const req: EvaluationRequest = {
    scenario_id: 'SYN-004',
    title: 'Session token refresh logic',
    component_area: 'Authentication',
    lines_changed: 38,
    files_affected: 2,
    static_analysis_warnings: 0,
    sensitive_component: true,
    ci_status: 'passed',
    risk_index: 22,
    ai_output: { verdict: 'ship', findings: [] },
  }

  it('renders the labels and explanation returned by the API', () => {
    render(<DecisionView decision={decision()} request={req} latencyMs={3} onRecord={() => {}} recording={false} toast={null} />)
    expect(screen.getByTestId('final-route')).toHaveTextContent('LABEL-FROM-API')
    expect(screen.getByText('Summary from API')).toBeInTheDocument()
    expect(screen.getByText('Reason one from API')).toBeInTheDocument()
    expect(screen.getByText('Override triggered')).toBeInTheDocument()
    expect(screen.getByText('Unchanged')).toBeInTheDocument()
  })

  it('marks AI-dependent checks as not evaluable when the API says so', () => {
    const d = decision({
      ai_output_valid: false,
      ai_output_problem: 'AI reviewer output is missing.',
      safety_checks: [{ code: 'critical_finding', label: 'Critical AI finding', triggered: false, evaluated: false, detail: '' }],
    })
    render(<DecisionView decision={d} request={req} latencyMs={null} onRecord={() => {}} recording={false} toast={null} />)
    expect(screen.getByText('Not evaluable')).toBeInTheDocument()
    expect(screen.getByText('AI reviewer output is missing.')).toBeInTheDocument()
  })
})

describe('RoutingPage (mocked API)', () => {
  it('loads scenarios, posts the inputs to /api/evaluate and renders the response', async () => {
    const calls: { url: string; body: unknown }[] = []
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input)
      calls.push({ url, body: init?.body ? JSON.parse(String(init.body)) : null })
      const json = url.endsWith('/api/scenarios') ? [scenario] : decision()
      return new Response(JSON.stringify(json), { status: 200, headers: { 'Content-Type': 'application/json' } })
    })
    render(<RoutingPage />)
    await waitFor(() => expect(screen.getByTestId('final-route')).toHaveTextContent('LABEL-FROM-API'))
    const evalCall = calls.find((c) => c.url.endsWith('/api/evaluate'))!
    expect(evalCall.body).toMatchObject({ scenario_id: 'SYN-004', sensitive_component: true, risk_index: 22 })

    fireEvent.click(screen.getByRole('button', { name: 'Record to audit trail' }))
    await waitFor(() => expect(calls.some((c) => c.url.endsWith('/api/audit'))).toBe(true))
  })

  it('shows API validation errors instead of a recommendation', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      if (String(input).endsWith('/api/scenarios'))
        return new Response(JSON.stringify([scenario]), { status: 200, headers: { 'Content-Type': 'application/json' } })
      return new Response(JSON.stringify({ detail: [{ loc: ['body', 'lines_changed'], msg: 'Input should be greater than or equal to 0' }] }), {
        status: 422,
        headers: { 'Content-Type': 'application/json' },
      })
    })
    render(<RoutingPage />)
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('422'))
    expect(screen.queryByTestId('final-route')).toBeNull()
  })
})
