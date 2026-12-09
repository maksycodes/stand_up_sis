# Review Intelligence: risk-adaptive code-review routing (feasibility prototype)

A locally run web application that demonstrates **shadow-mode, risk-adaptive code-review routing** using **synthetic data only**.
Built as a technical feasibility demonstration for QMUL IOT6000U (Digital Innovation and Product Development), Assessment 001.

> **This is a feasibility prototype, not a deployed enterprise AI system.** Every recommendation is hypothetical. The prototype is
> not connected to any CI/CD platform, repository, LLM or approval system. No approval rule, reviewer assignment or deployment
> permission is ever changed.

![Key scenario: sensitive authentication change escalated despite a low index and zero AI findings](docs/screenshots/01-routing-key-scenario-auth-escalation.png)

## Provenance: read this first

The brief refers to an existing Python prototype (`policy.py`, `test_policy.py`, `model_demo.py`, `test_results.txt`,
`scenarios.txt`, `model_results.txt`, `README.md`). **Those files were not present in the repository or environment where this
work was produced.** The modules in `backend/app/` were therefore **written from the written specification**, not by extending
the original code. Before submission you should:

1. Compare `backend/app/policy.py` and `backend/app/model_demo.py` with your original files and reconcile any differences in
   thresholds, rule order, feature definitions or random seed.
2. Port any original test cases from your `test_policy.py` into `backend/tests/test_policy.py` so that the original coverage is
   preserved. The tests here were written fresh.
3. Treat the numbers in `docs/evidence/model_results.txt` as results of **this** implementation. They will differ from your
   original `model_results.txt`.

The code in this folder was generated with an AI coding assistant (Claude Code) from your specification. Review it, understand it
and acknowledge that assistance in line with your module's academic-integrity rules.

## Architecture: implemented vs proposed

```
Proposed production:  CI/CD submission → multi-agent LLM reviewer + independent feature extraction
                      → candidate logistic regression risk assessment → deterministic policy engine
                      → shadow-mode recommendation → audit and evaluation

This prototype:       synthetic scenario / manual input (stands in for CI/CD, LLM, extractor and scorer)
                      → deterministic policy engine (implemented, FastAPI)  → shadow-mode recommendation (implemented)
                      → local JSON Lines audit log (implemented; stands in for PostgreSQL)
                      Separate: synthetic logistic regression experiment (implemented, NOT wired into routing)
```

See [`docs/IMPLEMENTATION_SUMMARY.md`](docs/IMPLEMENTATION_SUMMARY.md) for the full implemented/proposed breakdown.

## Repository layout

```
review-intelligence/
├── backend/                 Python 3.13 · FastAPI · Pydantic · NumPy · scikit-learn
│   ├── app/
│   │   ├── policy.py        Deterministic routing policy (pure functions, no I/O)
│   │   ├── schemas.py       Pydantic request/response models
│   │   ├── main.py          FastAPI endpoints
│   │   ├── scenarios.py     11 predefined synthetic scenarios
│   │   ├── audit.py         Local JSON Lines audit log
│   │   ├── business_case.py Indicative business-case arithmetic
│   │   └── model_demo.py    Synthetic logistic regression experiment
│   ├── data/                model_results.json/.txt (generated); audit_log.jsonl (runtime, git-ignored)
│   ├── tests/               unittest suites (policy, API, business case, model)
│   └── requirements.txt
├── frontend/                React 19 · TypeScript · Vite · Vitest
│   └── src/                 App shell, pages, DecisionView, SVG charts, API client, tests
└── docs/
    ├── evidence/            Actual test logs and model results
    ├── screenshots/         Screenshots captured from the running application
    ├── IMPLEMENTATION_SUMMARY.md
    ├── SYNTHETIC_DATA.md
    ├── LIMITATIONS.md
    └── DEMO_SCRIPT.md
```

## Setup

Prerequisites: Python 3.11 or later (tested on 3.13) and Node.js 20 or later (tested on 22).

From the `review-intelligence/` folder:

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install -r backend/requirements.txt
```

```bash
cd frontend && npm install
```

On Windows, use `.venv\Scripts\pip` and `.venv\Scripts\python` in place of `.venv/bin/...`.

## Run

Terminal 1, the API (port 8000):

```bash
cd backend && ../.venv/bin/uvicorn app.main:app --port 8000
```

Terminal 2, the dashboard (port 5173, proxies `/api` to the backend):

```bash
cd frontend && npm run dev
```

Open <http://localhost:5173>. For the 1920×1080 recording, use a browser window of that size at 100% zoom.
Interactive API documentation is at <http://localhost:8000/docs>.

To regenerate the synthetic model results (deterministic, fixed seed):

```bash
cd backend && ../.venv/bin/python -m app.model_demo
```

## Test

```bash
cd backend && ../.venv/bin/python -m unittest discover -s tests -t . -v
```

```bash
cd frontend && npm test
```

```bash
cd frontend && npx tsc -b && npx oxlint && npm run build
```

The most recent recorded runs are in [`docs/evidence/test_log_backend.txt`](docs/evidence/test_log_backend.txt) (66 tests) and
[`docs/evidence/test_log_frontend.txt`](docs/evidence/test_log_frontend.txt) (12 tests, typecheck, lint and build).

## Routing policy

| Stage | Condition | Final recommendation |
|---|---|---|
| 1 | Mandatory CI checks failed | **Blocked under existing CI policy** (no routing recommendation) |
| 2 | Sensitive component, critical AI finding, do-not-ship verdict, or unresolved AI uncertainty | **Mandatory escalation**: overrides any score |
| 3 | AI output missing/invalid, or risk index missing/invalid (non-numeric, NaN, outside 0–100) | **Retain existing approval policy** |
| 4 | Index < 50 | Reduced-review candidate |
| 4 | 50 ≤ index ≤ 70 | One reviewer |
| 4 | Index > 70 | Two reviewers |

Design principle: **incomplete or untrustworthy inputs can only add scrutiny or fall back to the existing policy. They can never
produce a reduced-review recommendation.** The sensitive-component rule comes from independent feature extraction, so it still
escalates when the AI output is missing. The three AI-dependent rules are shown as "Not evaluable" when the AI output is invalid.

Malformed *change characteristics* (negative counts, wrong types, unknown fields) are rejected with HTTP 422. Missing or invalid
*upstream component outputs* (risk index, AI output) are accepted and handled by the policy fallback. That models an LLM or scorer
returning bad output in production.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Status and policy version |
| GET | `/api/scenarios` | Predefined synthetic scenarios |
| POST | `/api/evaluate` | Pure preview: returns the recommendation, writes nothing |
| POST | `/api/audit` | Re-evaluates server-side and appends a code-free audit record |
| GET / DELETE | `/api/audit` | List / clear the local demonstration log |
| GET | `/api/model-results` | Synthetic experiment results |
| GET | `/api/business-case/defaults` · POST `/api/business-case` | Hypothetical business-case calculation |

## Design choices (summary)

- **Policy engine as pure functions.** `policy.evaluate()` has no I/O, so it is deterministic and directly unit-testable. Shadow
  mode is structural: there is no code path that writes to an approval system.
- **The server is the source of truth.** The frontend contains no routing logic. It sends inputs and renders the labels, reasons and
  check states that the API returns. The audit endpoint re-computes the decision rather than trusting the client.
- **No code storage.** Request models use `extra="forbid"`, so a `diff` or `source_code` field is rejected and cannot reach the
  audit log. Audit records store counts and labels, not AI finding text.
- **Experimental model kept separate.** The routing demonstration uses a *supplied* provisional index. The logistic regression
  experiment's probabilities are never used as a routing score (see `docs/LIMITATIONS.md`).
- **Minimal dependencies.** No UI framework, router, chart or state library. Charts are hand-written SVG with a colourblind-safe
  pair (validated burgundy `#9B2C3B` / blue `#2F6FA8`), plus marker shape and dash as secondary encodings, hover tooltips and a
  table view.

## Further documentation

- [Implementation summary: implemented vs proposed](docs/IMPLEMENTATION_SUMMARY.md)
- [Synthetic data generation](docs/SYNTHETIC_DATA.md)
- [Technical limitations](docs/LIMITATIONS.md)
- [45–60 second demonstration sequence](docs/DEMO_SCRIPT.md)
