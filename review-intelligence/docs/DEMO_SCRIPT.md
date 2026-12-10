# Recommended 45–60 second demonstration sequence

**Before recording:** start both servers, open <http://localhost:5173> at 1920×1080 and 100% zoom, and clear the audit log
(Audit trail → *Clear demonstration log*). Then return to *Routing decision*. The page opens on **SYN-04** (the original
"Authentication" case).

| Time | Action on screen | Suggested narration (adapt in your own words) |
|---|---|---|
| 0–8 s | SYN-04 loaded. Point to the shadow-mode banner. | "This is a local feasibility prototype using synthetic data. It runs in shadow mode, so no approval or deployment permission changes." |
| 8–22 s | Point to index **12**, then step 1 *Reduced-review candidate*, then the AI panel: verdict *Approve*, **0 findings**. | "This authentication change scores 12, and the simulated AI reviewer approves it with no findings. On the score alone it would be a reduced-review candidate." |
| 22–34 s | Point to step 2 *Sensitive component: Triggered*, step 3 *Mandatory escalation*, and `route() output` in the right panel. | "But an independent safety rule (a sensitive component) overrides the score. The decision comes from the original deterministic policy, and the existing approval policy stays unchanged." |
| 34–42 s | Untick *Sensitive component*: the route changes live to *Reduced-review candidate*. Tick it again. | "Every change in the inputs is re-evaluated by the backend policy engine." |
| 42–50 s | Select **SYN-10** (malformed AI output): *Retain existing approval policy*. Optionally **SYN-06** (failed CI): *Blocked*. | "If the AI output is malformed, the system never relaxes review. It falls back to the existing policy." |
| 50–60 s | Return to SYN-04, click **Record to audit trail**, open *Audit trail*. | "Each decision is recorded locally with a timestamp, input summary and reasons, but no code. Production would use PostgreSQL." |

**Optional, outside the 60 seconds:** open *Model evaluation* and say: "Separately, the synthetic logistic regression experiment
shows the modelling pipeline works end to end. These are synthetic results with only 52 positive test cases, and recalibration did
not consistently improve the Brier score."

**Points to avoid saying:** that the model predicts real defects, that the tests prove enterprise safeguards are enforced, that the
simulated severity is an LLM output, or that the business case represents realised savings.
