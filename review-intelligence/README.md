# Review Intelligence: risk-adaptive code-review routing (feasibility prototype)

A locally run web application that demonstrates **shadow-mode, risk-adaptive code-review routing** using **synthetic data only**.
Built as a technical feasibility demonstration for QMUL IOT6000U (Digital Innovation and Product Development), Assessment 001.

> **This is a feasibility prototype, not a deployed enterprise AI system.** Every recommendation is hypothetical. It is not
> connected to any CI/CD platform, repository, LLM or approval system. No approval rule, reviewer assignment or deployment
> permission is ever changed.

![Key scenario: sensitive authentication change escalated despite index 12 and zero AI findings](docs/screenshots/01-routing-key-scenario-auth-escalation.png)

## How this extends the original prototype

The original Python prototype is included **unchanged** and remains the authoritative decision logic:

| Original file | Location | Status |
|---|---|---|
| `policy.py` | `backend/policy.py` | Verbatim. **Every recommendation in the web app is produced by its `route()` function.** |
| `test_policy.py` | `backend/tests/test_policy.py` | Verbatim. 15 tests, still pass |
| `model_demo.py` | `backend/model_demo.py` | Verbatim. Still runnable as a script |
| `README.md` | `backend/README_original_prototype.md` | Verbatim |
| `scenarios.txt` | `docs/evidence/original_supplied_scenarios.txt` | Verbatim. `python policy.py` still reproduces it byte for byte |

New code wraps the original without changing it:

- `backend/app/engine.py` is a **web adapter**. It validates the raw simulated AI output (JSON) and maps it onto the original
  `Assessment` fields (`critical` = any finding with severity `critical`; malformed or missing output becomes `verdict=None`). It
  maps CI status to `ci_passed` (`passed`→True, `failed`→False, `not_reported`→None). It then calls `policy.route()`. It only
  **adds explanation** (score-only route, per-check status, conflict notes, readable reasons). A test checks that its final route
  equals `route()` for 810 input combinations.
- `backend/app/experiment.py` is a function-based refactor of `model_demo.py` that the API can call. A test runs the original
  script and checks that the refactor's output is **identical**. It adds class counts, baselines and reliability-diagram bins
  without changing any original number.
- FastAPI service, React dashboard, local audit log, business-case calculator, extra tests and documentation.

The new code was written with an AI coding assistant (Claude Code). Review it, understand it and disclose that assistance in
line with your module's academic-integrity rules.

## Architecture: implemented vs proposed

```
Proposed production:  CI/CD submission → multi-agent LLM reviewer + independent feature extraction
                      → candidate logistic regression risk assessment → deterministic policy engine
                      → shadow-mode recommendation → audit and evaluation

This prototype:       synthetic scenario / manual input (stands in for CI/CD, LLM, extractor and scorer)
                      → original policy.route() via web adapter (implemented)  → shadow-mode recommendation
                      → local JSON Lines audit log (implemented; stands in for PostgreSQL)
                      Separate: original synthetic logistic regression experiment (NOT wired into routing)
```

See [`docs/IMPLEMENTATION_SUMMARY.md`](docs/IMPLEMENTATION_SUMMARY.md) for the full implemented/proposed breakdown.

## Repository layout

```
review-intelligence/
├── backend/
│   ├── policy.py · model_demo.py · README_original_prototype.md   ← original prototype (unchanged)
│   ├── app/
│   │   ├── engine.py        Web adapter around policy.route(): validation + explanation
│   │   ├── experiment.py    Refactor of model_demo.py for the API (output verified identical)
│   │   ├── schemas.py       Pydantic request/response models
│   │   ├── main.py          FastAPI endpoints
│   │   ├── scenarios.py     13 synthetic scenarios (SYN-01..07 = the original seven cases)
│   │   ├── audit.py         Local JSON Lines audit log
│   │   └── business_case.py Indicative business-case arithmetic
│   ├── data/                model_results.json (generated); audit_log.jsonl (runtime, git-ignored)
│   ├── tests/               test_policy.py (original) + engine, API, business-case, experiment tests
│   └── requirements.txt
├── frontend/                React 19 · TypeScript · Vite · Vitest
└── docs/                    evidence/, screenshots/, summary, synthetic data, limitations, demo script
```

## Setup

Prerequisites: Python 3.10 or later (tested on 3.13) and Node.js 20 or later (tested on 22). From `review-intelligence/`:

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install -r backend/requirements.txt
```

```bash
cd frontend && npm install
```

On Windows, use `.venv\Scripts\pip` and `.venv\Scripts\python` instead.

## Run

Terminal 1, the API on port 8000:

```bash
cd backend && ../.venv/bin/uvicorn app.main:app --port 8000
```

Terminal 2, the dashboard on port 5173 (proxies `/api` to the backend):

```bash
cd frontend && npm run dev
```

Open <http://localhost:5173>. For the 1920×1080 recording, use a browser window of that size at 100% zoom. The interactive API
documentation is at <http://localhost:8000/docs>.

The original prototype commands still work from `backend/`:

```bash
cd backend && ../.venv/bin/python policy.py
```

```bash
cd backend && ../.venv/bin/python model_demo.py
```

## Test

The original 15 tests:

```bash
cd backend && ../.venv/bin/python -m unittest tests.test_policy -v
```

The full backend suite (76 tests, original tests included):

```bash
cd backend && ../.venv/bin/python -m unittest discover -s tests -t . -v
```

```bash
cd frontend && npm test
```

```bash
cd frontend && npx tsc -b && npx oxlint && npm run build
```

Recorded runs are in [`docs/evidence/`](docs/evidence/):

| File | Contents |
|---|---|
| `original_test_results.txt` | The original `test_policy.py`, 15 tests |
| `original_scenarios_output.txt` | Output of `python policy.py` and its diff against the supplied `scenarios.txt` (identical) |
| `original_model_demo_output.txt` | The original `model_demo.py` run |
| `test_log_backend.txt` | All 76 backend tests |
| `test_log_frontend.txt` | 12 frontend tests, plus typecheck, lint and build |

Your `test_results.txt` and `model_results.txt` were not provided to this session. These are fresh runs and should be compared
with your copies.

## Routing policy (from the original `policy.route()`)

| Order | Condition | Recommendation |
|---|---|---|
| 1 | Mandatory CI checks failed | `BLOCK_UNDER_EXISTING_CI` |
| 2 | Sensitive component, critical finding, or verdict `do not ship` | `MANDATORY_ESCALATION` |
| 3 | CI status missing, or AI verdict missing/invalid | `EXISTING_POLICY_FALLBACK` |
| 4 | Verdict `needs clarification` (unresolved uncertainty) | `MANDATORY_ESCALATION` |
| 5 | Risk index not int/float, not finite, or outside 0–100 | `EXISTING_POLICY_FALLBACK` |
| 6 | < 50 / 50–70 inclusive / > 70 | `REDUCED_REVIEW_CANDIDATE` / `ONE_REVIEWER` / `TWO_REVIEWERS` |

`effective_policy` is always `EXISTING_POLICY_UNCHANGED`. This is a constant output field. Tests check that field, not real
branch protection.

Incomplete or untrustworthy inputs can only add scrutiny or fall back to the existing policy. They can never produce a
reduced-review recommendation. The web layer adds one distinction: malformed *change characteristics* (negative counts, wrong
types, unknown fields) are rejected with HTTP 422, while missing or invalid *upstream outputs* (risk index, AI output, CI status)
are passed to `route()` and fall back.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Status and policy version |
| GET | `/api/scenarios` | Synthetic scenarios |
| POST | `/api/evaluate` | Pure preview: recommendation and explanation, writes nothing |
| POST | `/api/audit` | Re-evaluates server-side and appends a code-free audit record |
| GET / DELETE | `/api/audit` | List / clear the local demonstration log |
| GET | `/api/model-results` | Original synthetic experiment results |
| GET | `/api/business-case/defaults` · POST `/api/business-case` | Hypothetical business case |

## Design choices (summary)

- **The original rule engine is the single source of truth.** The adapter explains the decision but never makes it. The browser
  holds no routing logic, and the audit endpoint re-computes decisions rather than trusting the client.
- **No code storage.** Request models reject unknown fields (`extra="forbid"`), so a `diff` or `source_code` field cannot reach
  the audit log. Audit records store counts and labels, not finding text.
- **Experimental model kept separate**, as in the original README: a synthetic defect probability is not a validated routing
  score.
- **Minimal dependencies.** No UI, router, chart or state library. Charts are hand-written SVG using a colourblind-safe pair
  (burgundy `#9B2C3B` / blue `#2F6FA8`, validated), with marker shape and dash as secondary encodings, tooltips and a table view.

## Further documentation

- [Implementation summary: implemented vs proposed](docs/IMPLEMENTATION_SUMMARY.md)
- [Synthetic data generation](docs/SYNTHETIC_DATA.md)
- [Technical limitations](docs/LIMITATIONS.md)
- [45–60 second demonstration sequence](docs/DEMO_SCRIPT.md)
