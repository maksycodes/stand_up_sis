# Recommended 45–60 second demonstration sequence

**Before recording:** start both servers, open <http://localhost:5173> at 1920×1080 and 100% zoom, and clear the audit log
(Audit trail → *Clear demonstration log*). Then return to *Routing decision*. The page opens on **SYN-004**.

| Time | Action on screen | Suggested narration (adapt in your own words) |
|---|---|---|
| 0–8 s | Routing decision page, SYN-004 loaded. Point to the shadow-mode banner. | "This is a local feasibility prototype using synthetic data. Everything runs in shadow mode, so no approval or deployment permission changes." |
| 8–22 s | Point to the index **22**, then step 1 *Reduced-review candidate*, then the AI review panel showing **0 findings**. | "This authentication change is small, the simulated AI reviewer found nothing, and the risk index of 22 would normally make it a reduced-review candidate." |
| 22–34 s | Point to step 2 *Sensitive component: Triggered* and step 3 *Mandatory escalation*, then the conflict note. | "But an independent safety rule (a sensitive component) overrides the score. The policy engine escalates to two reviewers including the domain owner and explains why." |
| 34–42 s | Untick *Sensitive component*: the route changes live to *Reduced-review candidate*. Tick it again. | "The decision comes from the FastAPI policy engine, not the browser. Changing one input re-evaluates it." |
| 42–50 s | Select **SYN-009** (malformed AI output): *Retain existing approval policy*. Optionally SYN-008 (CI failed): *Blocked*. | "If the AI output is malformed, the system never relaxes review. It falls back to the existing policy." |
| 50–60 s | Return to SYN-004, click **Record to audit trail**, open *Audit trail*. | "Each demonstration decision is recorded locally with a timestamp, input summary and reasons, but no code. Production would use PostgreSQL." |

**Optional, if time allows (outside the 60 s):** open *Model evaluation* and say: "Separately, a synthetic logistic regression
experiment shows the modelling pipeline works. Combined features reach the highest average precision, but these are synthetic
results, and recalibration did not improve the Brier score."

**Points to avoid saying:** that the model predicts real defects, that the tests prove enterprise safeguards are enforced, or that
the business case represents realised savings.
