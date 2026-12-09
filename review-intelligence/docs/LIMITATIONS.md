# Technical limitations statement

This prototype demonstrates the **technical feasibility of deterministic, shadow-mode, risk-adaptive review routing** on synthetic
inputs. It does not demonstrate operational effectiveness, safety in production or economic benefit.

1. **Synthetic data only.** Scenarios, risk indices, AI outputs and model data are all invented. No claim about real-world defect
   prediction accuracy, review quality or time saved can be drawn from them.
2. **No live components.** There is no CI/CD integration, no LLM, no feature extractor and no live risk model. Their outputs are
   represented by labelled synthetic inputs.
3. **Supplied risk index.** The routing score is entered by hand. The thresholds (50 / 70) are design parameters, not values
   derived from data. Setting them in production would need calibration against real review and incident outcomes.
4. **Model experiment is separate and favourable by construction.** The logistic regression is evaluated on data from the same
   process that generated it, and the simulated LLM features have partial access to the label. Its metrics show that the pipeline
   works. They are not a performance estimate. Its probabilities are not used for routing.
5. **Recalibration not shown to help.** Platt scaling produced no material Brier improvement in this run. Whether calibration
   helps on real data is an open question.
6. **Shadow-mode guarantees are local.** The prototype has no write access to any approval system, and the tests confirm that it
   does not mutate its own baseline. This says nothing about enforcing safeguards in a real enterprise pipeline. That would need
   platform-level controls (branch protection, required reviewers, separation of duties) outside this system.
7. **Sensitive-component flag is assumed correct.** In production it would depend on an ownership map (for example CODEOWNERS)
   whose completeness is itself a risk.
8. **Simplified AI output.** A single aggregated verdict stands in for multi-agent disagreement. Prompt injection, hallucinated
   findings and model drift are not modelled.
9. **Local audit only.** JSON Lines on one machine, with no authentication, integrity protection, retention policy or concurrency
   guarantees beyond a process lock. The proposed PostgreSQL store is not implemented.
10. **Business case is illustrative.** Figures rest entirely on hypothetical assumptions. Released capacity is not cash saved, and
    shadow mode releases no capacity.
11. **Not hardened.** There is no authentication, rate limiting or deployment configuration. It is intended for local use on
    localhost only.
