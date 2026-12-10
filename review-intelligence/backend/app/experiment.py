"""Function-based refactor of the ORIGINAL backend/model_demo.py for the web API.

The data generation, splits, models and recalibration are copied line for
line from the original script (seed 42, n=3000, stratified 60/20/20 split).
``format_text()`` reproduces the original script's printed output, and
tests/test_model_demo.py runs the original script in a subprocess and checks
that the output is identical, so the dashboard shows the same experiment.

Additions for the dashboard only (they do not change any original number):
class prevalence, simple baselines and reliability-diagram bins for the
held-out test set.

The experiment is separate from routing: its probabilities are never used as
the routing score.
"""

from __future__ import annotations

import json
import platform
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

RESULTS_PATH = Path(__file__).resolve().parent.parent / "data" / "model_results.json"
N_BINS = 10
FEATURE_SETS = [
    ("change_static", "Change and static signals", [0, 1, 2]),
    ("llm_severity", "Simulated LLM severity only", [3]),
    ("combined", "Combined", [0, 1, 2, 3]),
]
FEATURE_NAMES = ["log1p(lines of code)", "files", "static warnings", "simulated LLM severity"]


def reliability_bins(y: np.ndarray, p: np.ndarray, n_bins: int = N_BINS) -> list[dict[str, Any]]:
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1]), 0, n_bins - 1)
    out = []
    for b in range(n_bins):
        m = idx == b
        out.append({
            "bin_lower": float(edges[b]), "bin_upper": float(edges[b + 1]), "count": int(m.sum()),
            "positives": int(y[m].sum()),
            "mean_predicted": float(p[m].mean()) if m.any() else None,
            "observed_rate": float(y[m].mean()) if m.any() else None,
        })
    return out


def run_experiment() -> dict[str, Any]:
    # ---- copied from original model_demo.py --------------------------------
    rng = np.random.default_rng(42)
    n = 3000
    loc = rng.lognormal(4, 1, n)
    files = rng.poisson(3, n) + 1
    warnings_ = rng.poisson(1, n)
    severity = rng.integers(0, 4, n)
    X = np.column_stack([np.log1p(loc), files, warnings_, severity])
    logits = -5.5 + .30 * X[:, 0] + .16 * files + .40 * warnings_ + .45 * severity
    p = 1 / (1 + np.exp(-logits))
    y = rng.binomial(1, p)
    train, rest = train_test_split(np.arange(n), test_size=.4, random_state=42, stratify=y)
    cal, test = train_test_split(rest, test_size=.5, random_state=42, stratify=y[rest])
    # ------------------------------------------------------------------------

    models: dict[str, Any] = {}
    reliability: dict[str, Any] = {}
    for key, label, cols in FEATURE_SETS:
        Z = X[:, cols]
        model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
        model.fit(Z[train], y[train])
        with warnings.catch_warnings():
            # The original uses C=1e6, deprecated (not changed) in scikit-learn 1.10.
            warnings.simplefilter("ignore", FutureWarning)
            calibrator = LogisticRegression(C=1e6, max_iter=1000)
            calibrator.fit(model.decision_function(Z[cal]).reshape(-1, 1), y[cal])
        raw = model.predict_proba(Z[test])[:, 1]
        calibrated = calibrator.predict_proba(model.decision_function(Z[test]).reshape(-1, 1))[:, 1]
        b_raw = float(brier_score_loss(y[test], raw))
        b_cal = float(brier_score_loss(y[test], calibrated))
        models[key] = {
            "label": label,
            "features": [FEATURE_NAMES[c] for c in cols],
            "average_precision": float(average_precision_score(y[test], raw)),
            "brier_original": b_raw,
            "brier_recalibrated": b_cal,
            "brier_change": b_cal - b_raw,
            "recalibration_improved_brier": b_cal < b_raw,
        }
        reliability[key] = {"original": reliability_bins(y[test], raw), "recalibrated": reliability_bins(y[test], calibrated)}

    prev_train = float(y[train].mean())
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "seed": 42,
        "source": "backend/model_demo.py (original), refactored in backend/app/experiment.py",
        "environment": {"python": platform.python_version(), "numpy": np.__version__, "scikit_learn": sklearn.__version__},
        "dataset_sizes": {"training": int(len(train)), "calibration": int(len(cal)), "held_out_test": int(len(test))},
        "positives": {"training": int(y[train].sum()), "calibration": int(y[cal].sum()), "held_out_test": int(y[test].sum())},
        "defect_prevalence": {"training": prev_train, "calibration": float(y[cal].mean()), "held_out_test": float(y[test].mean())},
        "baselines": {
            "average_precision_random": float(y[test].mean()),
            "brier_constant_training_prevalence": float(brier_score_loss(y[test], np.full(len(test), prev_train))),
        },
        "models": models,
        "reliability": reliability,
        "recalibration_method": "Logistic recalibration of the model's decision function (log-odds), fitted on the calibration split only, as in the original script.",
        "disclaimers": [
            "SYNTHETIC DATA ONLY: assumed relationships; no real code or LLM outputs.",
            "The simulated severity is a random integer that the assumed label mechanism depends on. It is not an actual LLM finding.",
            "Calibration is not guaranteed to improve held-out performance; results are reported as measured.",
            "No routing threshold is validated. Model probabilities are not used by the routing policy, which takes a separately supplied index.",
            "The test set contains few positive cases, so metrics and reliability bins are noisy.",
        ],
    }


def format_text(r: dict[str, Any]) -> str:
    """Reproduce the original model_demo.py stdout exactly."""
    s, pos = r["dataset_sizes"], r["positives"]
    lines = [
        "SYNTHETIC DATA ONLY — assumed relationships; no real code or LLM outputs",
        f"Train/calibration/test: {s['training']}/{s['calibration']}/{s['held_out_test']}; test positives: {pos['held_out_test']}/{s['held_out_test']}",
        "Average precision is the chosen precision-recall summary (higher is better); Brier lower is better.",
    ]
    for key, label, _ in FEATURE_SETS:
        m = r["models"][key]
        lines.append(f"{label:26} AP={m['average_precision']:.4f}; Brier raw={m['brier_original']:.4f}; calibrated={m['brier_recalibrated']:.4f}")
    lines.append("Calibration is not guaranteed to improve held-out performance. No routing threshold validated.")
    return "\n".join(lines)


def save(results: dict[str, Any]) -> dict[str, Any]:
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


def load_or_run() -> dict[str, Any]:
    if RESULTS_PATH.exists():
        return json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    return save(run_experiment())


if __name__ == "__main__":
    print(format_text(save(run_experiment())))
