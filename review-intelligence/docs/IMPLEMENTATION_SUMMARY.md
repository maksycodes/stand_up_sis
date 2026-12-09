# Implementation summary

## Status by architectural component

| Production component (agreed architecture) | Status in prototype | How it is represented |
|---|---|---|
| CI/CD submission | **Simulated** | A predefined synthetic scenario or manual form input. No repository, webhook or CI platform is connected. |
| Multi-agent LLM reviewer | **Simulated** | A structured JSON object `{verdict, findings[{severity, summary}]}` that represents the aggregated reviewer output. It can be set to *Structured*, *Missing* or *Malformed*. No LLM is called. |
| Independent feature extraction | **Simulated** | Manually supplied lines changed, files affected, static-analysis warnings and a sensitive-component flag. |
| Candidate logistic regression risk assessment | **Simulated for routing; prototyped separately** | Routing uses a manually *supplied* provisional risk index (0–100). A separate logistic regression experiment on synthetic data is implemented (`model_demo.py`) but is **not** connected to routing. |
| Deterministic policy engine | **Implemented** | `backend/app/policy.py`: thresholds, four safety overrides, CI block and existing-policy fallbacks. |
| Shadow-mode recommendation | **Implemented (prototype scope)** | Every response carries `shadow_mode: true`, `enforced: false` and an unchanged copy of a synthetic baseline approval policy. No endpoint can change approval rules. |
| Audit | **Implemented locally** | Append-only JSON Lines file `backend/data/audit_log.jsonl`. It stores input summaries, routes, reasons, timestamps and policy version. No code. |
| Audit store: PostgreSQL | **Proposed only** | Not implemented. |
| Evaluation | **Partly implemented** | Synthetic model evaluation page (AP, Brier, recalibration, reliability). Shadow-mode outcome evaluation against real review outcomes is proposed only. |
| Business case | **Implemented (illustrative)** | Editable hypothetical assumptions, calculated by the API. |
| Authentication, RBAC, multi-tenancy, hosting, monitoring | **Proposed only** | Not implemented. |

## What the tests do and do not show

- **66 backend tests** (`unittest`) cover routing boundaries (49.999 / 50 / 70 / 70.0001), invalid numeric values, missing
  assessment data, negative AI verdicts, sensitive components, critical findings, failed CI checks, conflicting signals,
  existing-policy fallback, request validation (HTTP 422), audit behaviour (newest-first, no code stored, server-side
  re-evaluation), all 11 scenarios, business-case arithmetic and model-experiment reproducibility.
- **12 frontend tests** (Vitest and Testing Library) check that the UI sends the right request and renders the *API's* labels and
  reasons, and that validation errors are shown instead of a recommendation.
- **Shadow-mode isolation tests** show only that the prototype does not mutate its own in-memory baseline policy object or its
  inputs, and that no mutating policy endpoint exists. **They are not evidence that any real enterprise CI/CD safeguard has been
  enforced.** An unchanged `enforced: false` flag proves nothing about a real system.

## Key files to review

| File | What to look at |
|---|---|
| `backend/app/policy.py` | Module docstring (rule order), `check_risk_index`, `check_ai_output`, `evaluate` |
| `backend/app/schemas.py` | Why change characteristics are rejected (422) but upstream outputs fall back |
| `backend/app/model_demo.py` | Data-generating process, splits, Platt recalibration |
| `frontend/src/components/DecisionView.tsx` | How the three-stage explanation is rendered from the API response |
| `frontend/src/form.ts` | How form state becomes an API request (no routing logic) |

## Design choices worth defending in a presentation

1. **Order of precedence.** CI block → safety escalation → data-quality fallback → score. A failed mandatory check is already a hard
   stop under existing policy, so the prototype defers to it. Safety rules come before the data-quality fallback so that an
   available independent safety signal (sensitive component) is never hidden by a missing AI output.
2. **Asymmetric failure handling.** The system may only ever *add* review effort when it is unsure. This is the main argument for
   why shadow-mode trials are low-risk.
3. **Reject versus degrade.** A malformed request (a client bug) is rejected. A malformed component output (an expected
   operational failure of an LLM or scorer) degrades to the existing policy.
4. **Separation of the experiment.** A synthetic defect probability is not a validated routing score. Joining them would need
   calibration against real outcomes and an explicit threshold-setting decision, so the two are shown on separate pages.
