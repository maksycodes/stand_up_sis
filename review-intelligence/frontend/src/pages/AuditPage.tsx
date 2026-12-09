import { Fragment, useCallback, useEffect, useState } from 'react'
import { api, type AuditRecord } from '../api'
import { routeTone, timeOf, VERDICT_LABELS } from '../format'

const ROUTE_SHORT: Record<string, string> = {
  reduced_review_candidate: 'Reduced-review candidate',
  one_reviewer: 'One reviewer',
  two_reviewers: 'Two reviewers',
  mandatory_escalation: 'Mandatory escalation',
  retain_existing_policy: 'Retain existing policy',
  blocked_by_existing_ci_policy: 'Blocked (existing CI policy)',
}

const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? '' : 's'}`

function summary(r: AuditRecord) {
  const s = r.input_summary
  const findings = Object.values(s.ai_severity_counts ?? {}).reduce((a, b) => a + b, 0)
  const ai = s.ai_output_valid ? `AI ${VERDICT_LABELS[s.ai_verdict ?? ''] ?? s.ai_verdict} (${plural(findings, 'finding')})` : 'AI output invalid/missing'
  return [
    `${plural(s.lines_changed, 'line')} · ${plural(s.files_affected, 'file')} · ${plural(s.static_analysis_warnings, 'warning')}`,
    `${s.sensitive_component ? 'Sensitive' : 'Non-sensitive'} · CI ${s.ci_status} · index ${s.risk_index_valid ? s.risk_index : 'invalid/missing'} · ${ai}`,
  ]
}

export default function AuditPage() {
  const [records, setRecords] = useState<AuditRecord[]>([])
  const [store, setStore] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [open, setOpen] = useState<string | null>(null)

  const load = useCallback(() => {
    api
      .audit()
      .then((r) => {
        setRecords(r.records)
        setStore(r.store)
        setError(null)
      })
      .catch((e) => setError(e.message))
  }, [])

  useEffect(load, [load])

  const clear = async () => {
    if (!window.confirm('Clear the local demonstration audit log? This deletes the local JSON Lines file.')) return
    await api.clearAudit()
    load()
  }

  const overrides = records.filter((r) => r.override_triggered).length
  const fallbacks = records.filter((r) => r.fallback_triggered).length
  const reduced = records.filter((r) => r.final_route === 'reduced_review_candidate').length

  return (
    <div className="stack">
      <div className="notice">
        <strong>Local demonstration store.</strong> {store} Records hold input summaries, recommendations and reasons only: no source
        code, diffs or AI finding text are stored.
      </div>
      <section className="panel">
        <div className="stat-row">
          <div>
            <div className="label">Decisions recorded</div>
            <div className="stat-val">{records.length}</div>
          </div>
          <div>
            <div className="label">Safety overrides</div>
            <div className="stat-val">{overrides}</div>
          </div>
          <div>
            <div className="label">Existing-policy fallbacks</div>
            <div className="stat-val">{fallbacks}</div>
          </div>
          <div>
            <div className="label">Reduced-review candidates</div>
            <div className="stat-val">{reduced}</div>
          </div>
        </div>
      </section>
      <section className="panel">
        <div className="panel-head" style={{ paddingBottom: 14 }}>
          <h2 className="panel-title">Recorded decisions · newest first</h2>
          <span style={{ display: 'flex', gap: 8 }}>
            <button className="btn" onClick={load}>
              Refresh
            </button>
            <button className="btn btn-quiet" onClick={clear} disabled={!records.length}>
              Clear demonstration log
            </button>
          </span>
        </div>
        {error && <div className="error-box" style={{ margin: '0 20px 16px' }}>{error}</div>}
        {records.length === 0 ? (
          <p className="hint" style={{ padding: '6px 20px 22px' }}>
            No decisions recorded yet. Use “Record to audit trail” on the Routing decision page.
          </p>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>Timestamp (local)</th>
                <th>Scenario</th>
                <th>Input summary</th>
                <th>Score-based</th>
                <th>Final recommendation</th>
                <th>Reasons</th>
              </tr>
            </thead>
            <tbody>
              {records.map((r) => {
                const [l1, l2] = summary(r)
                return (
                  <Fragment key={r.id}>
                    <tr>
                      <td className="num" style={{ whiteSpace: 'nowrap' }}>
                        {timeOf(r.timestamp)}
                        <div className="muted mono">{r.id}</div>
                      </td>
                      <td>
                        <span className="mono">{r.scenario_id ?? '—'}</span>
                        <div className="muted" style={{ maxWidth: 260 }}>{r.input_summary.title}</div>
                      </td>
                      <td style={{ color: 'var(--text-2)' }}>
                        {l1}
                        <div>{l2}</div>
                      </td>
                      <td>{r.score_route ? ROUTE_SHORT[r.score_route] : <span className="muted">n/a</span>}</td>
                      <td>
                        <span className={`tag tone-${routeTone(r.final_route)}`}>{ROUTE_SHORT[r.final_route] ?? r.final_route}</span>
                      </td>
                      <td>
                        <button className="btn btn-quiet" style={{ padding: '2px 6px' }} onClick={() => setOpen(open === r.id ? null : r.id)}>
                          {open === r.id ? 'Hide' : `Show ${r.reasons.length}`}
                        </button>
                      </td>
                    </tr>
                    {open === r.id && (
                      <tr>
                        <td colSpan={6} style={{ background: 'var(--surface-2)' }}>
                          <ol className="reasons" style={{ marginTop: 0 }}>
                            {r.reasons.map((x, i) => (
                              <li key={i}>{x}</li>
                            ))}
                          </ol>
                          <div className="hint" style={{ marginTop: 6 }}>Policy {r.policy_version} · shadow mode · not enforced</div>
                        </td>
                      </tr>
                    )}
                  </Fragment>
                )
              })}
            </tbody>
          </table>
        )}
      </section>
    </div>
  )
}
