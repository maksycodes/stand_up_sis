# Synthetic data generation

All data in this prototype is invented. No employer, repository, codebase, person or metric is represented.

## 1. Routing scenarios (`backend/app/scenarios.py`)

Eleven scenarios were written by hand. Each targets one policy behaviour:

| ID | Purpose | Expected final route |
|---|---|---|
| SYN-004 | **Key scenario.** Authentication change, 0 AI findings, index 22 | Mandatory escalation |
| SYN-001 | Clean, low-risk text change, index 18 | Reduced-review candidate |
| SYN-002 | Moderate refactor, index 56 | One reviewer |
| SYN-003 | Large migration, index 82 | Two reviewers |
| SYN-005 | Conflicting: "ship" verdict with a critical finding | Mandatory escalation |
| SYN-006 | Do-not-ship verdict, index 41 | Mandatory escalation |
| SYN-007 | Unresolved AI uncertainty, index 45 | Mandatory escalation |
| SYN-008 | Failed mandatory CI, index 15 | Blocked under existing CI policy |
| SYN-009 | Malformed AI output (`"LGTM!!"`, findings as a string) | Retain existing policy |
| SYN-010 | Missing risk index | Retain existing policy |
| SYN-011 | Boundary: index exactly 70 | One reviewer |

Each scenario holds summary characteristics only (counts, flags, a short invented finding summary). It contains no source code.
The test `ScenarioTests.test_all_predefined_scenarios_route_as_documented` checks this table against the API.

The **provisional risk index** in each scenario is a hand-chosen value that places the scenario in the intended band. It is not
produced by the logistic regression experiment.

## 2. Model experiment data (`backend/app/model_demo.py`)

Generated with `numpy.random.default_rng(seed=20240611)`. There are 10,000 synthetic changes, split in order into **6,000
training, 2,000 calibration and 2,000 held-out test**.

### Change-level variables

| Variable | Generation |
|---|---|
| Lines changed | `round(lognormal(mean=4.0, sigma=1.1))`, clipped to 1–5000 (median ≈ 55) |
| Files affected | `1 + Poisson(lines / 80)` |
| Static-analysis warnings | `Poisson(0.3 + lines / 250)` |
| Sensitive component | `Bernoulli(0.12)` |
| Hidden quality factor | `Normal(0, 1)`. **Not observed** by any change-level feature |

### Defect label

```
z = -3.6 + 0.42·log1p(lines) + 0.18·log1p(files) + 0.12·warnings + 0.55·sensitive
    + 0.85·hidden_quality + 0.35·sensitive·[log1p(lines) > 4.5]
defect ~ Bernoulli(sigmoid(z))
```

This gives a defect prevalence of about 21%. The interaction term is non-linear, so the logistic model is deliberately slightly
misspecified.

### Simulated LLM reviewer features

```
signal           = 0.7·hidden_quality + 0.9·defect + Normal(0, 1)
max_severity     = digitize(signal, [-0.5, 0.4, 1.2, 2.2])   # 0 = none … 4 = critical
finding_count    = Poisson(exp(-0.6 + 0.45·signal))
negative_verdict = [signal + Normal(0, 0.5) > 1.7]
uncertain        = Bernoulli(0.06 + 0.06·[|signal − 1| < 0.4])
```

**Important caveat.** The LLM features are generated with direct, noisy access to the synthetic defect label and to the hidden
factor. Their better apparent performance is therefore *built into the simulation*. It is not evidence that real LLM reviewers
predict defects.

### Modelling and evaluation

- Three `StandardScaler → LogisticRegression` pipelines: change signals only, simulated LLM features only, and combined.
- Fitted on the training split only.
- **Recalibration:** Platt scaling (a logistic regression on the log-odds of the original probability), fitted on the
  calibration split only.
- **Metrics on the held-out test split:** average precision, ROC AUC, Brier score (original and recalibrated), expected
  calibration error, and 10-bin reliability data.
- **Baselines:** AP of a random ranker (= test prevalence) and the Brier score of a constant prediction equal to the training
  prevalence.

Results are in `docs/evidence/model_results.txt`. In this run recalibration made **no material difference** (Brier changes of
+0.00001 to +0.00012, marginally worse). This is expected when a logistic model is evaluated on data drawn from the same
distribution it was trained on, and it is reported as measured.

## 3. Business-case inputs

Hypothetical assumptions supplied in the brief (base case). The conservative and optimistic cases change only eligibility
(15% / 35%) and minutes released (10 / 20). All values can be edited in the UI.
