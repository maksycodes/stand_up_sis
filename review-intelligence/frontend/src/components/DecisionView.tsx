import type { Decision, EvaluationRequest, Finding } from '../api'
import { routeTone, VERDICT_LABELS } from '../format'

interface Props {
  decision: Decision
  request: EvaluationRequest
  latencyMs: number | null
  onRecord: () => void
  recording: boolean
  toast: string | null
}

function RiskScale({ value, valid, t }: { value: number | null; valid: boolean; t: Decision['thresholds'] }) {
  return (
    <div className="scale" aria-hidden>
      <div className="scale-track">
        <span />
        <span />
        <span />
        {valid && value !== null && <div className="scale-marker" style={{ left: `${value}%` }} />}
      </div>
      <div className="scale-ticks">
        <span style={{ left: '0%', transform: 'none' }}>0</span>
        <span style={{ left: `${t.reduced_review_below}%` }}>{t.reduced_review_below}</span>
        <span style={{ left: `${t.one_reviewer_up_to_inclusive}%` }}>{t.one_reviewer_up_to_inclusive}</span>
        <span style={{ left: '100%', transform: 'translateX(-100%)' }}>100</span>
      </div>
    </div>
  )
}

function checkTag(c: Decision['safety_checks'][number]) {
  if (!c.evaluated) return <span className="tag tone-neutral">Not evaluable</span>
  return c.triggered ? <span className="tag tone-high">Triggered</span> : <span className="tag tone-low">Clear</span>
}

export default function DecisionView({ decision: d, request: r, latencyMs, onRecord, recording, toast }: Props) {
  const finalTone = routeTone(d.final_route)
  const scoreTone = routeTone(d.score_route)
  const aiFindings: Finding[] =
    d.ai_output_valid && r.ai_output && typeof r.ai_output === 'object'
      ? ((r.ai_output as { findings: Finding[] }).findings ?? [])
      : []
  const order = ['critical', 'high', 'medium', 'low', 'info']
  const sortedFindings = [...aiFindings].sort((a, b) => order.indexOf(a.severity) - order.indexOf(b.severity))
  const triggered = d.safety_checks.filter((c) => c.triggered)

  return (
    <>
      {/* ------------------------------------------------ Overview */}
      <section className="panel" aria-label="Overview">
        <div className="overview">
          <div>
            <div className="label">
              Code change · <span className="mono">{r.scenario_id}</span>
            </div>
            <div className="ov-title">{r.title}</div>
            <div className="ov-meta">{r.component_area || 'Component area not specified'}</div>
          </div>
          <div>
            <div className="label">Provisional risk index</div>
            {d.risk_index_valid ? (
              <div className="ov-index">
                {d.risk_index}
                <small> / 100</small>
              </div>
            ) : (
              <div className="ov-route" style={{ color: 'var(--neutral)' }}>
                Unavailable
                <div className="hint" style={{ fontWeight: 400 }}>{d.risk_index_problem}</div>
              </div>
            )}
            <RiskScale value={d.risk_index} valid={d.risk_index_valid} t={d.thresholds} />
          </div>
          <div className={`final-cell tone-${finalTone}`}>
            <div className="label">Recommended review route</div>
            <div className="ov-route" data-testid="final-route">
              {d.final_route_label}
            </div>
            <div className="ov-detail">{d.final_route_detail}</div>
            <div style={{ marginTop: 10 }}>
              <span className={`tag tone-${finalTone}`}>
                {d.override_triggered ? 'Safety override' : d.fallback_triggered ? 'Fallback' : d.ci_blocked ? 'CI gate' : 'Score-based'}
              </span>
            </div>
          </div>
          <div>
            <div className="label">Deployment status</div>
            <div className="ov-route">Shadow mode</div>
            <div className="hint" style={{ marginTop: 4 }}>
              Recommendation logged for evaluation only. Not enforced.
            </div>
            <div style={{ marginTop: 10 }}>
              <span className="tag tone-accent">Enforced: {String(d.enforced)}</span>
            </div>
          </div>
        </div>
      </section>

      {/* ------------------------------------------------ Assessment inputs */}
      <section className="panel" aria-label="Assessment inputs">
        <div className="panel-head">
          <h2 className="panel-title">Assessment inputs</h2>
          <span className="hint">As received by the policy engine</span>
        </div>
        <div className="signals">
          <div>
            <h4>
              Simulated AI review <span className="hint">multi-agent, aggregated</span>
            </h4>
            {d.ai_output_valid ? (
              <>
                <dl className="kv">
                  <dt>Verdict</dt>
                  <dd>{VERDICT_LABELS[d.ai_verdict ?? ''] ?? d.ai_verdict}</dd>
                  <dt>Findings</dt>
                  <dd>{aiFindings.length}</dd>
                </dl>
                {sortedFindings.length === 0 ? (
                  <p className="empty-note">No findings reported.</p>
                ) : (
                  <ul className="finding-list">
                    {sortedFindings.slice(0, 4).map((f, i) => (
                      <li key={i}>
                        <span className={`tag sev-${f.severity}`}>{f.severity}</span>
                        <span>{f.summary}</span>
                      </li>
                    ))}
                    {sortedFindings.length > 4 && <li className="hint">+ {sortedFindings.length - 4} more</li>}
                  </ul>
                )}
              </>
            ) : (
              <>
                <span className="tag tone-neutral">Output unavailable</span>
                <p className="empty-note" style={{ fontStyle: 'normal' }}>{d.ai_output_problem}</p>
              </>
            )}
          </div>
          <div>
            <h4>
              Change characteristics <span className="hint">independent extraction</span>
            </h4>
            <dl className="kv">
              <dt>Lines changed</dt>
              <dd>{r.lines_changed}</dd>
              <dt>Files affected</dt>
              <dd>{r.files_affected}</dd>
              <dt>Static analysis warnings</dt>
              <dd>{r.static_analysis_warnings}</dd>
              <dt>Sensitive component</dt>
              <dd>
                {r.sensitive_component ? <span className="tag tone-high">Yes</span> : <span className="tag tone-neutral">No</span>}
              </dd>
            </dl>
            <p className="hint" style={{ marginTop: 8 }}>Size and warnings are context only; sensitivity feeds a safety rule.</p>
          </div>
          <div>
            <h4>CI signals</h4>
            <dl className="kv">
              <dt>Mandatory checks</dt>
              <dd>
                {r.ci_status === 'passed' ? (
                  <span className="tag tone-low">Passed</span>
                ) : r.ci_status === 'failed' ? (
                  <span className="tag tone-high">Failed</span>
                ) : (
                  <span className="tag tone-neutral">Not reported</span>
                )}
              </dd>
            </dl>
            <p className="hint" style={{ marginTop: 10 }}>
              Simulated status. No CI system is connected.
            </p>
          </div>
        </div>
      </section>

      {/* ------------------------------------------------ Decision explanation */}
      <section className="panel" aria-label="Decision explanation">
        <div className="panel-head">
          <h2 className="panel-title">Decision explanation</h2>
          <span className="hint mono">
            {d.policy_version}
            {latencyMs !== null && ` · API ${latencyMs} ms`}
          </span>
        </div>
        <div className="pipeline">
          <div className="pipe-step">
            <div className="step-no">1 · Score-based recommendation</div>
            <div className="step-val">{d.score_route_label ?? 'Not available'}</div>
            <div style={{ marginTop: 8 }}>
              {d.score_route ? (
                <span className={`tag tone-${scoreTone}`}>Index {d.risk_index}</span>
              ) : (
                <span className="tag tone-neutral">No valid index</span>
              )}
            </div>
          </div>
          <div className="pipe-arrow">→</div>
          <div className="pipe-step">
            <div className="step-no">
              2 · Independent safety checks{' '}
              {d.override_triggered ? (
                <span className="tag tone-high" style={{ marginLeft: 6 }}>Override triggered</span>
              ) : (
                <span className="tag tone-neutral" style={{ marginLeft: 6 }}>No override</span>
              )}
            </div>
            <ul className="check-list">
              {d.safety_checks.map((c) => (
                <li key={c.code} title={c.detail}>
                  <span>{c.label}</span>
                  {checkTag(c)}
                </li>
              ))}
            </ul>
          </div>
          <div className="pipe-arrow">→</div>
          <div className={`pipe-step emph`} style={{ borderColor: `var(--${finalTone === 'blocked' ? 'high' : finalTone === 'moderate' ? 'mod' : finalTone}-line, var(--border))` }}>
            <div className="step-no">3 · Final policy recommendation</div>
            <div className="step-val">{d.final_route_label}</div>
            <div className="hint" style={{ marginTop: 2 }}>{d.final_route_detail}</div>
            <div style={{ marginTop: 8 }}>
              <span className={`tag tone-${finalTone}`}>Hypothetical</span>
            </div>
          </div>
        </div>

        <div className="explain">
          <div>
            <div className="label" style={{ marginBottom: 6 }}>Explanation</div>
            <p className="summary-line">{d.summary}</p>
            <ol className="reasons">
              {d.reasons
                .filter((x) => !x.startsWith('Original policy.route() reason'))
                .map((x, i) => (
                  <li key={i}>{x}</li>
                ))}
            </ol>
            {d.conflicts.length > 0 && (
              <div className="conflict">
                <strong>Conflicting signals.</strong> {d.conflicts.join(' ')}
              </div>
            )}
            {triggered.length > 0 && d.ci_blocked && (
              <p className="hint" style={{ marginTop: 8 }}>Safety checks are shown for transparency; the CI block takes precedence.</p>
            )}
          </div>
          <div>
            <div className="label" style={{ marginBottom: 6 }}>Existing approval policy</div>
            <div className="value-lg">Unchanged</div>
            <dl className="kv" style={{ marginTop: 10 }}>
              <dt>Required approvals</dt>
              <dd>{d.existing_policy.required_approvals}</dd>
              <dt>Mandatory CI checks</dt>
              <dd>{d.existing_policy.mandatory_ci_checks ? 'Required' : 'Not required'}</dd>
              <dt>Recommendation enforced</dt>
              <dd>No</dd>
              <dt>effective_policy</dt>
              <dd className="mono">{d.effective_policy}</dd>
              <dt>route() output</dt>
              <dd className="mono">{d.final_route}</dd>
            </dl>
            <p className="hint" style={{ marginTop: 6 }}>route() reason: “{d.original_reason}”</p>

          </div>
        </div>
        <div className="record-bar">
          <span className="hint">{d.disclaimer}</span>
          <span style={{ display: 'flex', alignItems: 'center', gap: 14, flex: 'none' }}>
            {toast && <span className="toast" role="status">{toast}</span>}
            <button className="btn btn-primary" onClick={onRecord} disabled={recording}>
              {recording ? 'Recording…' : 'Record to audit trail'}
            </button>
          </span>
        </div>
      </section>
    </>
  )
}
