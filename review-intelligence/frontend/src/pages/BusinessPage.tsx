import { Fragment, useEffect, useState, type ReactNode } from 'react'
import { api, type AssumptionSet, type Assumptions, type BusinessResult, type ScenarioName } from '../api'
import { gbp, num, pct } from '../format'

const SCEN: { id: ScenarioName; label: string }[] = [
  { id: 'conservative', label: 'Conservative' },
  { id: 'base', label: 'Base case' },
  { id: 'optimistic', label: 'Optimistic' },
]

const FIELDS: { key: keyof Assumptions; label: string; unit: string; pctField?: boolean; step: number }[] = [
  { key: 'monthly_changes', label: 'Monthly code changes', unit: '/mo', step: 100 },
  { key: 'eligible_share', label: 'Eligible for reduced review', unit: '%', pctField: true, step: 1 },
  { key: 'minutes_released_per_change', label: 'Reviewer minutes released per eligible change', unit: 'min', step: 1 },
  { key: 'loaded_cost_per_hour', label: 'Loaded engineering cost', unit: '£/h', step: 1 },
  { key: 'ai_cost_per_change', label: 'AI processing cost per change', unit: '£', step: 0.05 },
  { key: 'monthly_overhead', label: 'Monthly operating overhead', unit: '£/mo', step: 100 },
  { key: 'implementation_cost', label: 'Initial implementation allowance', unit: '£', step: 1000 },
]

type Row = { label: string; render: (r: BusinessResult) => ReactNode; strong?: boolean }

const ROWS: Row[] = [
  { label: 'Eligible changes per month', render: (r) => num(r.eligible_changes_per_month) },
  { label: 'Engineering capacity released (hours / month)', render: (r) => `${num(r.reviewer_hours_released_per_month, 1)} h` },
  { label: 'Indicative FTE equivalent', render: (r) => num(r.fte_equivalent, 2) },
  { label: 'Gross capacity value (per month)', render: (r) => gbp(r.gross_capacity_value_per_month) },
  { label: 'AI processing cost (per month)', render: (r) => gbp(r.ai_processing_cost_per_month) },
  { label: 'Total operating cost (per month)', render: (r) => gbp(r.operating_cost_per_month) },
  {
    label: 'Net indicative economic value (per month)',
    strong: true,
    render: (r) => <span className={r.net_indicative_value_per_month >= 0 ? 'pos' : 'neg'}>{gbp(r.net_indicative_value_per_month)}</span>,
  },
  { label: 'Net indicative economic value (per year)', render: (r) => gbp(r.net_indicative_value_per_year) },
  {
    label: 'Operating break-even eligibility',
    render: (r) =>
      r.operating_break_even_eligible_share === null
        ? 'Not reachable'
        : `${pct(r.operating_break_even_eligible_share)}${r.break_even_achievable ? '' : ' (above 100%)'}`,
  },
  {
    label: 'Indicative payback after full adoption',
    strong: true,
    render: (r) => (r.payback_months_after_full_adoption === null ? 'Not reached' : `${num(r.payback_months_after_full_adoption, 1)} months`),
  },
]

export default function BusinessPage() {
  const [defaults, setDefaults] = useState<AssumptionSet | null>(null)
  const [assumptions, setAssumptions] = useState<AssumptionSet | null>(null)
  const [results, setResults] = useState<Record<ScenarioName, BusinessResult> | null>(null)
  const [notes, setNotes] = useState<string[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api
      .businessDefaults()
      .then((d) => {
        setDefaults(d)
        setAssumptions(d)
      })
      .catch((e) => setError(e.message))
  }, [])

  useEffect(() => {
    if (!assumptions) return
    const t = window.setTimeout(() => {
      api
        .businessCase(assumptions)
        .then((r) => {
          setResults(r.scenarios)
          setNotes(r.notes)
          setError(null)
        })
        .catch((e) => setError(`Assumptions rejected by API validation: ${e.message}`))
    }, 200)
    return () => window.clearTimeout(t)
  }, [assumptions])

  if (!assumptions) return error ? <div className="error-box">{error}</div> : <p className="hint">Loading assumptions…</p>

  const set = (s: ScenarioName, key: keyof Assumptions, raw: string, pctField?: boolean) => {
    const v = raw === '' ? 0 : Number(raw)
    setAssumptions({ ...assumptions, [s]: { ...assumptions[s], [key]: pctField ? v / 100 : v } })
  }

  return (
    <div className="stack">
      <div className="notice">
        <strong>Hypothetical assumptions, not measured data.</strong> Released capacity is reviewer time made available for other work;
        it is not a realised cash saving unless spending actually falls. <strong>Shadow-mode deployment releases no capacity</strong>,
        because every change continues to be reviewed under the existing policy. Figures describe a hypothetical state after full
        adoption.
      </div>

      <div className="two-col" style={{ gridTemplateColumns: '1.05fr 1fr' }}>
        <section className="panel">
          <div className="panel-head" style={{ paddingBottom: 12 }}>
            <h2 className="panel-title">Editable assumptions</h2>
            <button className="btn btn-quiet" onClick={() => defaults && setAssumptions(defaults)}>
              Reset to defaults
            </button>
          </div>
          <div className="assump-grid">
            <div className="head">Assumption</div>
            {SCEN.map((s) => (
              <div key={s.id} className={`head ${s.id === 'base' ? 'base-col' : ''}`}>
                {s.label}
              </div>
            ))}
            {FIELDS.map((f) => (
              <Fragment key={f.key}>
                <div>{f.label}</div>
                {SCEN.map((s) => {
                  const v = assumptions[s.id][f.key]
                  return (
                    <div key={s.id} className={s.id === 'base' ? 'base-col' : ''}>
                      <label className="unit-input">
                        <input
                          className="input"
                          type="number"
                          step={f.step}
                          aria-label={`${s.label}: ${f.label}`}
                          value={f.pctField ? Math.round(v * 1000) / 10 : v}
                          onChange={(e) => set(s.id, f.key, e.target.value, f.pctField)}
                        />
                        <span>{f.unit}</span>
                      </label>
                    </div>
                  )
                })}
              </Fragment>
            ))}
          </div>
          <p className="hint" style={{ padding: '12px 20px 16px' }}>
            Base case uses the assumptions specified for the study. Conservative and optimistic cases vary eligibility and minutes
            released; all values can be edited.
          </p>
        </section>

        <section className="panel">
          <div className="panel-head" style={{ paddingBottom: 12 }}>
            <h2 className="panel-title">Indicative results</h2>
            <span className="hint">Calculated by the API</span>
          </div>
          {error && <div className="error-box" style={{ margin: '0 20px 12px' }}>{error}</div>}
          {results && (
            <table className="table">
              <thead>
                <tr>
                  <th>Measure</th>
                  {SCEN.map((s) => (
                    <th key={s.id} className="r">
                      {s.label}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {ROWS.map((row) => (
                  <tr key={row.label} style={row.strong ? { fontWeight: 650 } : undefined}>
                    <td>{row.label}</td>
                    {SCEN.map((s) => (
                      <td key={s.id} className="r" style={s.id === 'base' ? { background: '#fdf9f8' } : undefined}>
                        {row.render(results[s.id])}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      </div>

      {notes.length > 0 && (
        <div className="notice">
          <strong>Notes on interpretation</strong>
          <ul>
            {notes.map((n) => (
              <li key={n}>{n}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
