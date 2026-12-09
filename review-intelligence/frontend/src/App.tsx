import { useEffect, useState } from 'react'
import { api } from './api'
import RoutingPage from './pages/RoutingPage'
import AuditPage from './pages/AuditPage'
import ModelPage from './pages/ModelPage'
import BusinessPage from './pages/BusinessPage'

type PageId = 'routing' | 'audit' | 'model' | 'business'

const PAGES: { id: PageId; label: string; title: string; sub: string; optional?: boolean }[] = [
  { id: 'routing', label: 'Routing decision', title: 'Routing decision', sub: 'Risk-adaptive review recommendation for a synthetic code change' },
  { id: 'audit', label: 'Audit trail', title: 'Audit trail', sub: 'Locally recorded demonstration decisions' },
  { id: 'model', label: 'Model evaluation', title: 'Model evaluation', sub: 'Synthetic logistic regression experiment: separate from the routing demonstration' },
  { id: 'business', label: 'Business case', title: 'Business case', sub: 'Indicative economics under explicitly hypothetical assumptions', optional: true },
]

function initialPage(): PageId {
  const h = window.location.hash.replace('#', '') as PageId
  return PAGES.some((p) => p.id === h) ? h : 'routing'
}

export default function App() {
  const [page, setPage] = useState<PageId>(initialPage)
  const [health, setHealth] = useState<'checking' | 'ok' | 'down'>('checking')
  const [policyVersion, setPolicyVersion] = useState('')

  useEffect(() => {
    api
      .health()
      .then((h) => {
        setHealth('ok')
        setPolicyVersion(h.policy_version)
      })
      .catch(() => setHealth('down'))
  }, [])

  useEffect(() => {
    window.location.hash = page
  }, [page])

  const current = PAGES.find((p) => p.id === page)!

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark" aria-hidden>
            RI
          </div>
          <div>
            <div className="brand-name">Review Intelligence</div>
            <div className="brand-sub">Feasibility prototype</div>
          </div>
        </div>
        <nav className="nav" aria-label="Main">
          <div className="nav-label">Workspace</div>
          {PAGES.map((p) => (
            <button key={p.id} aria-current={page === p.id ? 'page' : undefined} onClick={() => setPage(p.id)}>
              {p.label}
              {p.optional && <span className="opt">Optional</span>}
            </button>
          ))}
        </nav>
        <div className="sidebar-foot">
          <div className="status-line">
            <span className={`dot ${health === 'ok' ? 'ok' : health === 'down' ? 'err' : ''}`} />
            {health === 'ok' ? 'Policy API connected' : health === 'down' ? 'Policy API unreachable' : 'Connecting to API…'}
          </div>
          {policyVersion && <div className="mono">{policyVersion}</div>}
          <div>Synthetic data only</div>
          <div>Local demonstration environment</div>
        </div>
      </aside>
      <div className="main">
        <header className="topbar">
          <div>
            <h1 className="page-title">{current.title}</h1>
            <p className="page-sub">{current.sub}</p>
          </div>
          <div className="shadow-banner" role="note">
            <strong>Shadow mode</strong>
            <span>
              Recommendations are hypothetical. No approval rule, reviewer assignment or deployment permission is changed.
            </span>
          </div>
        </header>
        <main className="content">
          {health === 'down' && (
            <div className="error-box" style={{ marginBottom: 18 }}>
              The backend API is not reachable at /api. Start it with <span className="mono">uvicorn app.main:app --port 8000</span> from
              the backend directory.
            </div>
          )}
          {page === 'routing' && <RoutingPage />}
          {page === 'audit' && <AuditPage />}
          {page === 'model' && <ModelPage />}
          {page === 'business' && <BusinessPage />}
        </main>
      </div>
    </div>
  )
}
