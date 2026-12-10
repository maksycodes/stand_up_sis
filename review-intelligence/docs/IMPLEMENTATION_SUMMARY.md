# Implementation summary

The original prototype (`policy.py`, `test_policy.py`, `model_demo.py`) is included unchanged in `backend/`. Its `route()`
function makes every routing decision. The web application adds an adapter, an API, a dashboard, an audit log and documentation
around it.

## Status by architectural component

| Production component (agreed architecture) | Status in prototype | How it is represented |
|---|---|---|
| CI/CD submission | **Simulated** | A predefined synthetic scenario or manual form input. No repository, webhook or CI platform is connected. |
| Multi-agent LLM reviewer | **Simulated** | A structured JSON object `{verdict: approve / needs clarification / do not ship, findings[{severity, summary}]}`. It can be set to *Structured*, *Missing* or *Malformed*. The adapter derives the original `critical` flag from the severities. No LLM is called. |
| Independent feature extraction | **Simulated** | Manually supplied lines changed, files affected, static-analysis warnings and a sensitive-component flag. |
| Candidate logistic regression risk assessment | **Simulated for routing; prototyped separately** | Routing uses a manually *supplied* provisional risk index (0–100). The original synthetic experiment (`model_demo.py`, refactored for the API in `app/experiment.py` with identical output) is **not** connected to routing. |
| Deterministic policy engine | **Implemented (original)** | `backend/policy.py` `route()`, unchanged. `backend/app/engine.py` validates raw inputs, calls `route()` and adds explanation only. |
| Shadow-mode recommendation | **Implemented (prototype scope)** | Every response carries the original `effective_policy: EXISTING_POLICY_UNCHANGED`, plus `shadow_mode: true` and `enforced: false`. No endpoint can change approval rules. |
| Audit | **Implemented locally** | Append-only JSON Lines file `backend/data/audit_log.jsonl`. It stores input summaries, routes, reasons, timestamps and policy version. No code. |
| Audit store: PostgreSQL | **Proposed only** | Not implemented. |
| Evaluation | **Partly implemented** | Synthetic model evaluation page (AP, Brier, recalibration, reliability). Shadow-mode outcome evaluation against real review outcomes is proposed only. |
| Business case | **Implemented (illustrative)** | Editable hypothetical assumptions, calculated by the API. |
| Authentication, RBAC, multi-tenancy, hosting, monitoring | **Proposed only** | Not implemented. |

## What the tests do and do not show

- **76 backend tests** (`unittest`), made up of:
  - the **original 15** (`tests/test_policy.py`, unchanged);
  - an **equivalence test** showing that the adapter's final route equals `policy.route()` for 810 input combinations;
  - routing boundaries (49.999 / 50 / 70 / 70.0001), invalid numeric values, missing assessment data (AI output, index, CI
    status), negative AI verdicts, sensitive components, critical findings, failed CI checks, conflicting signals,
    existing-policy fallback;
  - request validation (HTTP 422) and audit behaviour (newest-first, no code stored, server-side re-evaluation);
  - all 13 scenarios, with the original seven checked against `scenarios.txt`;
  - business-case arithmetic;
  - a check that `app/experiment.py` reproduces the original `model_demo.py` output exactly.
- **12 frontend tests** (Vitest and Testing Library) check that the UI sends the right request and renders the *API's* labels and
  reasons, and that validation errors are shown instead of a recommendation.
- **Shadow-mode isolation tests** show only that the prototype does not mutate its own in-memory baseline policy object or its
  inputs, and that no mutating policy endpoint exists. **They are not evidence that any real enterprise CI/CD safeguard has been
  enforced.** An unchanged `enforced: false` flag proves nothing about a real system.

## Key files to review

| File | What to look at |
|---|---|
| `backend/policy.py` | The original rule order (unchanged) |
| `backend/app/engine.py` | `to_assessment` (raw JSON → original `Assessment`), then `evaluate` (calls `route()`, adds explanation) |
| `backend/app/schemas.py` | Why change characteristics are rejected (422) but upstream outputs fall back |
| `backend/app/experiment.py` | Original experiment as functions, plus reliability bins |
| `frontend/src/components/DecisionView.tsx` | How the three-stage explanation is rendered from the API response |
| `frontend/src/form.ts` | How form state becomes an API request (no routing logic) |

## Design choices worth defending in a presentation

1. **Order of precedence (original design).** CI block → sensitive/critical/do-not-ship escalation → missing-data fallback →
   uncertainty escalation → invalid-score fallback → thresholds. A failed mandatory check is already a hard stop under existing
   policy. Strong safety signals come before the data-quality fallback, so a sensitive component is never hidden by missing AI
   output. Reviewer uncertainty is acted on only when CI status and AI output are both valid; otherwise the existing policy
   applies (see `test_uncertainty_with_missing_ci_follows_original_precedence`).
2. **Asymmetric failure handling.** The system may only ever *add* review effort when it is unsure. This is the main argument for
   why shadow-mode trials are low-risk.
3. **Reject versus degrade.** A malformed request (a client bug) is rejected. A malformed component output (an expected
   operational failure of an LLM or scorer) degrades to the existing policy.
4. **Adapter, not rewrite.** The original rule engine stays the single source of truth. The web layer translates inputs and
   explains outputs, and a test proves it cannot diverge.
5. **Separation of the experiment.** A synthetic defect probability is not a validated routing score. Joining them would need
   calibration against real outcomes and an explicit threshold-setting decision, so the two are shown on separate pages.
