import { useEffect, useMemo, useRef, useState } from 'react'
import { api, ApiError, SEVERITIES, VERDICTS, type Decision, type Scenario, type Severity, type Verdict } from '../api'
import { fromScenario, toRequest, type FormState } from '../form'
import DecisionView from '../components/DecisionView'
import { timeOf } from '../format'

export default function RoutingPage() {
  const [scenarios, setScenarios] = useState<Scenario[]>([])
  const [form, setForm] = useState<FormState | null>(null)
  const [decision, setDecision] = useState<Decision | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [latency, setLatency] = useState<number | null>(null)
  const [recording, setRecording] = useState(false)
  const [toast, setToast] = useState<string | null>(null)
  const seq = useRef(0)

  useEffect(() => {
    api
      .scenarios()
      .then((list) => {
        setScenarios(list)
        const featured = list.find((s) => s.featured) ?? list[0]
        if (featured) setForm(fromScenario(featured))
      })
      .catch((e) => setError(`Could not load scenarios: ${e.message}`))
  }, [])

  const request = useMemo(() => (form ? toRequest(form) : null), [form])

  // Evaluate against the backend whenever the inputs change (debounced).
  useEffect(() => {
    if (!request) return
    const id = ++seq.current
    const t = window.setTimeout(async () => {
      const started = performance.now()
      try {
        const d = await api.evaluate(request)
        if (id !== seq.current) return
        setDecision(d)
        setError(null)
        setLatency(Math.round(performance.now() - started))
      } catch (e) {
        if (id !== seq.current) return
        setDecision(null)
        setError(e instanceof ApiError && e.status === 422 ? `Request rejected by API validation (422): ${e.message}` : String((e as Error).message))
      }
    }, 180)
    return () => window.clearTimeout(t)
  }, [request])

  const update = (patch: Partial<FormState>) => {
    setToast(null)
    setForm((f) => (f ? { ...f, ...patch, modified: f.scenarioId ? true : false } : f))
  }

  const stepFinding = (sev: Severity, delta: 1 | -1) => {
    if (!form) return
    const findings = [...form.findings]
    if (delta === 1) findings.push({ severity: sev, summary: 'Custom synthetic finding (manual input).' })
    else {
      const idx = findings.map((f) => f.severity).lastIndexOf(sev)
      if (idx >= 0) findings.splice(idx, 1)
    }
    update({ findings })
  }

  const record = async () => {
    if (!request) return
    setRecording(true)
    try {
      const rec = await api.record(request)
      setToast(`Recorded ${rec.scenario_id ?? 'decision'} at ${timeOf(rec.timestamp)} · ID ${rec.id}`)
    } catch (e) {
      setToast(null)
      setError(`Audit write failed: ${(e as Error).message}`)
    } finally {
      setRecording(false)
    }
  }

  if (!form) return error ? <div className="error-box">{error}</div> : <p className="hint">Loading scenarios…</p>

  const current = scenarios.find((s) => s.id === form.scenarioId)
  const negative = (t: string) => t.trim() === '' || !Number.isInteger(Number(t)) || Number(t) < 0

  return (
    <div className="routing">
      <section className="panel inputs-panel" aria-label="Assessment inputs">
        <div className="panel-head">
          <h2 className="panel-title">Scenario and inputs</h2>
          <span className="tag tone-accent">Synthetic</span>
        </div>
        <div className="panel-body" style={{ display: 'grid', gap: 10 }}>
          <label className="field">
            <span>Predefined scenario</span>
            <select
              className="select"
              value={form.scenarioId ?? ''}
              onChange={(e) => {
                const s = scenarios.find((x) => x.id === e.target.value)
                setToast(null)
                if (s) setForm(fromScenario(s))
              }}
            >
              {scenarios.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.id} · {s.title}
                  {s.featured ? ' (key scenario)' : ''}
                  {s.original_case ? ` [original: ${s.original_case}]` : ''}
                </option>
              ))}
            </select>
          </label>
          {current && (
            <p className="scenario-narrative">
              {form.modified && <strong>Modified · </strong>}
              {current.narrative}
            </p>
          )}
        </div>

        <div className="form-section">
          <h3>Independent change characteristics</h3>
          <label className="field">
            <span>Change title</span>
            <input className="input" value={form.title} onChange={(e) => update({ title: e.target.value })} />
          </label>
          <label className="field">
            <span>Component area</span>
            <input className="input" value={form.component_area} onChange={(e) => update({ component_area: e.target.value })} />
          </label>
          <div className="grid-3">
            {(
              [
                ['lines_changed', 'Lines changed'],
                ['files_affected', 'Files affected'],
                ['static_analysis_warnings', 'Static warnings'],
              ] as const
            ).map(([k, label]) => (
              <label className="field" key={k}>
                <span>{label}</span>
                <input
                  className={`input num ${negative(form[k]) ? 'invalid' : ''}`}
                  inputMode="numeric"
                  value={form[k]}
                  onChange={(e) => update({ [k]: e.target.value } as Partial<FormState>)}
                />
              </label>
            ))}
          </div>
          <label className={`toggle ${form.sensitive_component ? 'on' : ''}`}>
            <span>
              <span style={{ fontWeight: 600, fontSize: 14 }}>Sensitive component</span>
              <br />
              <span className="hint">e.g. authentication, payments, cryptography</span>
            </span>
            <input
              type="checkbox"
              checked={form.sensitive_component}
              onChange={(e) => update({ sensitive_component: e.target.checked })}
            />
          </label>
        </div>

        <div className="form-section">
          <h3>CI signal</h3>
          <div className="field">
            <span>Mandatory CI checks</span>
            <div className="segmented" role="group" aria-label="Mandatory CI checks">
              {(
                [
                  ['passed', 'Passed'],
                  ['failed', 'Failed'],
                  ['not_reported', 'Not reported'],
                ] as const
              ).map(([s, label]) => (
                <button key={s} aria-pressed={form.ci_status === s} onClick={() => update({ ci_status: s })}>
                  {label}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="form-section">
          <h3>
            Provisional risk index <span className="hint" style={{ textTransform: 'none', letterSpacing: 0 }}>0–100 · supplied</span>
          </h3>
          <input
            className="input num"
            aria-label="Provisional risk index"
            placeholder="Leave empty to simulate a missing index"
            value={form.riskText}
            onChange={(e) => update({ riskText: e.target.value })}
          />
          <p className="hint">
            Synthetic stand-in for the candidate model's output. It is not taken from the experimental model on the Model
            evaluation page. Empty, out-of-range or non-numeric values are passed to the API unchanged.
          </p>
        </div>

        <div className="form-section">
          <h3>Simulated AI reviewer output</h3>
          <div className="segmented" role="group" aria-label="AI output state">
            {(
              [
                ['valid', 'Structured'],
                ['missing', 'Missing'],
                ['malformed', 'Malformed'],
              ] as const
            ).map(([m, label]) => (
              <button key={m} aria-pressed={form.aiMode === m} onClick={() => update({ aiMode: m })}>
                {label}
              </button>
            ))}
          </div>
          {form.aiMode === 'valid' && (
            <>
              <label className="field">
                <span>Aggregated verdict</span>
                <select className="select" value={form.verdict} onChange={(e) => update({ verdict: e.target.value as Verdict })}>
                  {VERDICTS.map((v) => (
                    <option key={v.value} value={v.value}>
                      {v.label}
                    </option>
                  ))}
                </select>
              </label>
              <div className="field">
                <span>Finding severities</span>
                <div className="stepper-row">
                  {SEVERITIES.map((sev) => (
                    <div className="stepper" key={sev}>
                      <div className="label">{sev}</div>
                      <div className="stepper-ctrl">
                        <button aria-label={`Remove ${sev} finding`} onClick={() => stepFinding(sev, -1)}>
                          −
                        </button>
                        <output aria-label={`${sev} findings`}>{form.findings.filter((f) => f.severity === sev).length}</output>
                        <button aria-label={`Add ${sev} finding`} onClick={() => stepFinding(sev, 1)}>
                          +
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </>
          )}
          <div className="field">
            <span>Payload sent to the policy engine</span>
            <pre className="payload">{JSON.stringify(request?.ai_output ?? null)}</pre>
          </div>
        </div>
      </section>

      <div className="results">
        {error && <div className="error-box" role="alert">{error}</div>}
        {decision && request && (
          <DecisionView
            decision={decision}
            request={request}
            latencyMs={latency}
            onRecord={record}
            recording={recording}
            toast={toast}
          />
        )}
      </div>
    </div>
  )
}
