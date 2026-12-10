# Synthetic data generation

All data in this prototype is invented. No employer, repository, codebase, person or metric is represented.

## 1. Routing scenarios (`backend/app/scenarios.py`)

SYN-01 to SYN-07 reproduce the seven cases in the original `policy.py` `__main__` block and `scenarios.txt`, with the same
scores and flags. Synthetic titles and finding text were added so the dashboard has something to display. SYN-08 to SYN-13
are added edge cases.

| ID | Original case | Score | Key signals | Final route |
|---|---|---|---|---|
| SYN-04 | Authentication | 12 | **sensitive**, verdict approve, 0 findings | MANDATORY_ESCALATION (key scenario) |
| SYN-01 | Documentation | 12 | clean | REDUCED_REVIEW_CANDIDATE |
| SYN-02 | Feature | 58 | low and medium findings | ONE_REVIEWER |
| SYN-03 | Complex change | 81 | medium and high findings | TWO_REVIEWERS |
| SYN-05 | Critical finding | 5 | verdict approve **plus** a critical finding (conflicting signals) | MANDATORY_ESCALATION |
| SYN-06 | Failed CI | 8 | CI failed | BLOCK_UNDER_EXISTING_CI |
| SYN-07 | Missing AI | 8 | no AI output | EXISTING_POLICY_FALLBACK |
| SYN-08 | — | 41 | verdict `do not ship` | MANDATORY_ESCALATION |
| SYN-09 | — | 45 | verdict `needs clarification` | MANDATORY_ESCALATION |
| SYN-10 | — | 25 | malformed AI output (`"LGTM!!"`, findings given as a string) | EXISTING_POLICY_FALLBACK |
| SYN-11 | — | missing | no risk index | EXISTING_POLICY_FALLBACK |
| SYN-12 | — | 30 | CI status not reported | EXISTING_POLICY_FALLBACK |
| SYN-13 | — | 70 | boundary value | ONE_REVIEWER |

Scores are hand-chosen supplied values, not outputs of the experiment. The scenarios contain no source code. Tests check every
row of this table.

## 2. Model experiment (original `backend/model_demo.py`)

Taken as-is from the original script. `numpy.random.default_rng(42)` generates n = 3000 synthetic changes:

| Variable | Generation |
|---|---|
| Lines of code | `lognormal(4, 1)` (median ≈ 55); the model uses `log1p(loc)` |
| Files | `Poisson(3) + 1` |
| Static warnings | `Poisson(1)` |
| Simulated LLM severity | uniform integer 0–3. **A random number, not an actual LLM finding** |

The label comes from an explicitly assumed mechanism:

```
logit = -5.5 + 0.30·log1p(loc) + 0.16·files + 0.40·warnings + 0.45·severity
defect ~ Bernoulli(sigmoid(logit))
```

- **Splits:** stratified 60/20/20 (`random_state=42`), giving **1800 training / 600 calibration / 600 held-out test**. The test
  set has 52 positives (8.7%).
- **Models:** `StandardScaler → LogisticRegression`, fitted on training only, for three feature sets: change and static signals
  (log loc, files, warnings), simulated LLM severity only, and combined.
- **Recalibration:** a logistic regression on the model's decision function (log-odds), fitted on the calibration split only
  (`C=1e6`, which scikit-learn 1.10 deprecates with a warning; the results are unaffected).
- **Metrics on the held-out split:** average precision; Brier score before and after recalibration.

Results from this environment (numpy 2.5.5, scikit-learn 1.10.0), in `docs/evidence/model_results.txt`:

| Feature set | AP | Brier raw | Brier recalibrated |
|---|---|---|---|
| Change and static signals | 0.2061 | 0.0759 | 0.0754 |
| Simulated LLM severity only | 0.1281 | 0.0775 | 0.0777 |
| Combined | 0.2173 | 0.0745 | 0.0746 |

Random-ranking AP baseline = 0.087. Recalibration slightly improved one feature set and slightly worsened two. With 52 test
positives, none of these differences should be over-interpreted. Because the label is generated from a logistic model of these
same features, good model fit is partly built in.

The dashboard additions (class counts, constant-prevalence Brier baseline, 10-bin reliability data) are computed from the same
predictions and change no original number.

## 3. Business-case inputs

Hypothetical assumptions supplied in the brief (base case). The conservative and optimistic cases change only eligibility
(15% / 35%) and minutes released (10 / 20). All values can be edited in the UI.
