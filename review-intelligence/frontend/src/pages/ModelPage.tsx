import { useEffect, useState } from 'react'
import { api, type ModelResults } from '../api'
import { APBarChart, ReliabilityChart } from '../components/Charts'
import { FEATURE_SET_LABELS, num, pct } from '../format'

const SHORT: Record<string, string> = { change_signals: 'Change', simulated_llm_features: 'LLM', combined: 'Combined' }

function brierVerdict(delta: number) {
  if (Math.abs(delta) < 0.0005) return <span className="tag tone-neutral">No material change</span>
  return delta < 0 ? <span className="tag tone-low">Improved</span> : <span className="tag tone-moderate">Worse</span>
}

export default function ModelPage() {
  const [r, setR] = useState<ModelResults | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [set, setSet] = useState('combined')

  useEffect(() => {
    api.modelResults().then(setR).catch((e) => setError(e.message))
  }, [])

  if (error) return <div className="error-box">{error}</div>
  if (!r) return <p className="hint">Loading experiment results…</p>

  const names = Object.keys(r.models)
  const rel = r.reliability[set]
  const material = names.filter((n) => Math.abs(r.models[n].brier_change) >= 0.0005)
  const recalSummary =
    material.length === 0
      ? 'In this run it produced no material Brier change for any feature set (all changes under 0.0005), which is expected when a logistic model is tested on data from the same distribution it was trained on.'
      : `Material Brier change in this run: ${material
          .map((n) => `${FEATURE_SET_LABELS[n] ?? n} ${r.models[n].brier_change < 0 ? 'improved' : 'worsened'} by ${Math.abs(r.models[n].brier_change).toFixed(4)}`)
          .join('; ')}.`

  return (
    <div className="stack">
      <div className="notice">
        <strong>Synthetic experiment, separate from routing.</strong> These results come from a logistic regression fitted to generated
        data (seed <span className="mono">{r.seed}</span>, generated {new Date(r.generated_at).toLocaleString('en-GB')}). They show
        that the modelling pipeline works end to end. They do not establish real-world defect prediction accuracy, and the model's
        probabilities are not used as the routing score.
      </div>

      <section className="panel">
        <div className="stat-row">
          <div>
            <div className="label">Training set</div>
            <div className="stat-val">{num(r.dataset_sizes.training)}</div>
            <div className="hint">Defect rate {pct(r.defect_prevalence.training)}</div>
          </div>
          <div>
            <div className="label">Calibration set</div>
            <div className="stat-val">{num(r.dataset_sizes.calibration)}</div>
            <div className="hint">Defect rate {pct(r.defect_prevalence.calibration)}</div>
          </div>
          <div>
            <div className="label">Held-out test set</div>
            <div className="stat-val">{num(r.dataset_sizes.held_out_test)}</div>
            <div className="hint">Defect rate {pct(r.defect_prevalence.held_out_test)}</div>
          </div>
          <div>
            <div className="label">Constant-prevalence Brier baseline</div>
            <div className="stat-val">{r.baselines.brier_constant_training_prevalence.toFixed(4)}</div>
            <div className="hint">Predicts the training defect rate for every change</div>
          </div>
        </div>
      </section>

      <section className="panel">
        <div className="panel-head" style={{ paddingBottom: 12 }}>
          <h2 className="panel-title">Feature-set comparison · held-out test set</h2>
          <span className="hint">Lower Brier is better · higher average precision is better</span>
        </div>
        <table className="table">
          <thead>
            <tr>
              <th>Feature set</th>
              <th>Features</th>
              <th className="r">Average precision</th>
              <th className="r">ROC AUC</th>
              <th className="r">Brier (original)</th>
              <th className="r">Brier (recalibrated)</th>
              <th className="r">Change</th>
              <th>Recalibration effect</th>
            </tr>
          </thead>
          <tbody>
            {names.map((n) => {
              const m = r.models[n]
              return (
                <tr key={n}>
                  <td style={{ fontWeight: 600, whiteSpace: 'nowrap' }}>{FEATURE_SET_LABELS[n] ?? n}</td>
                  <td className="mono muted" style={{ maxWidth: 360 }}>{m.features.join(', ')}</td>
                  <td className="r">{m.average_precision.toFixed(3)}</td>
                  <td className="r">{m.roc_auc.toFixed(3)}</td>
                  <td className="r">{m.brier_original.toFixed(4)}</td>
                  <td className="r">{m.brier_recalibrated.toFixed(4)}</td>
                  <td className="r">{m.brier_change >= 0 ? '+' : '−'}{Math.abs(m.brier_change).toFixed(5)}</td>
                  <td>{brierVerdict(m.brier_change)}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </section>

      <div className="two-col">
        <section className="panel">
          <div className="panel-head">
            <h2 className="panel-title">Average precision by feature set</h2>
            <span className="hint">Synthetic held-out test set</span>
          </div>
          <div className="panel-body">
            <APBarChart
              rows={names.map((n) => ({ label: FEATURE_SET_LABELS[n] ?? n, value: r.models[n].average_precision }))}
              baseline={r.baselines.average_precision_random}
            />
            <p className="hint" style={{ marginTop: 10 }}>
              The simulated LLM features were generated with partial access to the synthetic defect label, so their advantage here is
              a property of the simulation, not evidence about real LLM reviewers.
            </p>
            <div className="notice" style={{ marginTop: 16 }}>
              <strong>Recalibration method.</strong> {r.recalibration_method} Recalibration is reported as measured, not assumed to
              help. {recalSummary}
            </div>
          </div>
        </section>
        <section className="panel">
          <div className="panel-head">
            <h2 className="panel-title">Synthetic reliability diagram</h2>
            <div className="segmented" style={{ width: 'auto', whiteSpace: 'nowrap' }} role="group" aria-label="Feature set">
              {names.map((n) => (
                <button key={n} aria-pressed={set === n} onClick={() => setSet(n)}>
                  {SHORT[n] ?? n}
                </button>
              ))}
            </div>
          </div>
          <div className="panel-body">
            <p className="hint" style={{ marginBottom: 6 }}>
              {FEATURE_SET_LABELS[set]} · 10 equal-width bins · held-out synthetic test set (n = {num(r.dataset_sizes.held_out_test)}).
              ECE original {r.models[set].ece_original.toFixed(4)}, recalibrated {r.models[set].ece_recalibrated.toFixed(4)}.
            </p>
            <ReliabilityChart original={rel.original} recalibrated={rel.recalibrated} />
            <details style={{ marginTop: 12 }}>
              <summary className="hint" style={{ cursor: 'pointer' }}>Show bin table</summary>
              <table className="table" style={{ marginTop: 8 }}>
                <thead>
                  <tr>
                    <th>Bin</th>
                    <th className="r">n (orig)</th>
                    <th className="r">Predicted</th>
                    <th className="r">Observed</th>
                    <th className="r">n (recal)</th>
                    <th className="r">Predicted</th>
                    <th className="r">Observed</th>
                  </tr>
                </thead>
                <tbody>
                  {rel.original.map((b, i) => {
                    const c = rel.recalibrated[i]
                    const f = (v: number | null) => (v === null ? '—' : v.toFixed(3))
                    return (
                      <tr key={i}>
                        <td className="num">
                          {b.bin_lower.toFixed(1)}–{b.bin_upper.toFixed(1)}
                        </td>
                        <td className="r">{b.count}</td>
                        <td className="r">{f(b.mean_predicted)}</td>
                        <td className="r">{f(b.observed_rate)}</td>
                        <td className="r">{c.count}</td>
                        <td className="r">{f(c.mean_predicted)}</td>
                        <td className="r">{f(c.observed_rate)}</td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </details>
          </div>
        </section>
      </div>

      <div className="notice">
        <strong>Interpretation limits</strong>
        <ul>
          {r.disclaimers.map((d) => (
            <li key={d}>{d}</li>
          ))}
        </ul>
      </div>
    </div>
  )
}
