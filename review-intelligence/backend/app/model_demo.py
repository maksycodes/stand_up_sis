"""Synthetic logistic-regression experiment (separate from the routing policy).

Purpose: a FEASIBILITY check of the candidate risk model's pipeline:
feature sets -> logistic regression -> held-out evaluation -> recalibration.
The data are generated from an invented process, so the results say nothing
about real-world defect prediction accuracy. In particular, the simulated LLM
features are generated with partial access to the synthetic defect label,
which means their apparent value is a property of this simulation.

The predicted probabilities are NOT fed into the routing policy. The policy
demonstration uses a separately supplied provisional risk index.

Run:  python -m app.model_demo        (from the backend/ directory)
"""

from __future__ import annotations

import json
import platform
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEED = 20240611
N_TRAIN, N_CALIBRATION, N_TEST = 6000, 2000, 2000
N_BINS = 10
RESULTS_PATH = Path(__file__).resolve().parent.parent / "data" / "model_results.json"

CHANGE_FEATURES = ["log_lines_changed", "log_files_affected", "static_analysis_warnings", "sensitive_component"]
LLM_FEATURES = ["llm_max_severity", "llm_finding_count", "llm_negative_verdict", "llm_unresolved_uncertainty"]


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


def generate_dataset(n: int, rng: np.random.Generator) -> dict[str, np.ndarray]:
    """Generate n synthetic code changes. See docs/SYNTHETIC_DATA.md."""
    lines = np.clip(np.round(rng.lognormal(mean=4.0, sigma=1.1, size=n)), 1, 5000)
    files = 1 + rng.poisson(lines / 80.0)
    warnings = rng.poisson(0.3 + lines / 250.0)
    sensitive = rng.binomial(1, 0.12, size=n)
    hidden_quality = rng.normal(0.0, 1.0, size=n)  # unobserved by change-level features

    # Latent defect propensity: size, warnings, sensitivity, a hidden factor
    # and a non-linear interaction that a linear model cannot represent exactly.
    z = (-3.6 + 0.42 * np.log1p(lines) + 0.18 * np.log1p(files) + 0.12 * warnings
         + 0.55 * sensitive + 0.85 * hidden_quality + 0.35 * sensitive * (np.log1p(lines) > 4.5))
    defect = rng.binomial(1, _sigmoid(z))

    # Simulated LLM reviewer: sees the hidden factor noisily and detects some
    # real (synthetic) defects; produces false alarms through the noise term.
    signal = 0.7 * hidden_quality + 0.9 * defect + rng.normal(0.0, 1.0, size=n)
    max_severity = np.digitize(signal, [-0.5, 0.4, 1.2, 2.2])  # 0=none .. 4=critical
    finding_count = rng.poisson(np.exp(-0.6 + 0.45 * signal))
    negative_verdict = (signal + rng.normal(0, 0.5, size=n) > 1.7).astype(int)
    uncertain = rng.binomial(1, 0.06 + 0.06 * (np.abs(signal - 1.0) < 0.4))

    return {
        "log_lines_changed": np.log1p(lines),
        "log_files_affected": np.log1p(files),
        "static_analysis_warnings": warnings.astype(float),
        "sensitive_component": sensitive.astype(float),
        "llm_max_severity": max_severity.astype(float),
        "llm_finding_count": finding_count.astype(float),
        "llm_negative_verdict": negative_verdict.astype(float),
        "llm_unresolved_uncertainty": uncertain.astype(float),
        "defect": defect,
    }


def _matrix(data: dict[str, np.ndarray], cols: list[str]) -> np.ndarray:
    return np.column_stack([data[c] for c in cols])


def _logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def reliability_bins(y: np.ndarray, p: np.ndarray, n_bins: int = N_BINS) -> list[dict[str, Any]]:
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1]), 0, n_bins - 1)
    out = []
    for b in range(n_bins):
        mask = idx == b
        out.append({
            "bin_lower": float(edges[b]), "bin_upper": float(edges[b + 1]), "count": int(mask.sum()),
            "mean_predicted": float(p[mask].mean()) if mask.any() else None,
            "observed_rate": float(y[mask].mean()) if mask.any() else None,
        })
    return out


def expected_calibration_error(y: np.ndarray, p: np.ndarray, n_bins: int = N_BINS) -> float:
    bins = reliability_bins(y, p, n_bins)
    n = len(y)
    return float(sum(b["count"] / n * abs(b["mean_predicted"] - b["observed_rate"]) for b in bins if b["count"]))


def run_experiment(seed: int = SEED) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    data = generate_dataset(N_TRAIN + N_CALIBRATION + N_TEST, rng)
    y = data["defect"]
    sl_train = slice(0, N_TRAIN)
    sl_cal = slice(N_TRAIN, N_TRAIN + N_CALIBRATION)
    sl_test = slice(N_TRAIN + N_CALIBRATION, None)
    y_train, y_cal, y_test = y[sl_train], y[sl_cal], y[sl_test]

    feature_sets = {
        "change_signals": CHANGE_FEATURES,
        "simulated_llm_features": LLM_FEATURES,
        "combined": CHANGE_FEATURES + LLM_FEATURES,
    }
    models: dict[str, Any] = {}
    reliability: dict[str, Any] = {}
    for name, cols in feature_sets.items():
        X = _matrix(data, cols)
        clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))
        clf.fit(X[sl_train], y_train)
        p_cal_raw = clf.predict_proba(X[sl_cal])[:, 1]
        p_test_raw = clf.predict_proba(X[sl_test])[:, 1]

        # Platt-style recalibration fitted ONLY on the calibration split.
        platt = LogisticRegression(alpha=1e-6, max_iter=2000)  # ~unregularised
        platt.fit(_logit(p_cal_raw).reshape(-1, 1), y_cal)
        p_test_recal = platt.predict_proba(_logit(p_test_raw).reshape(-1, 1))[:, 1]

        brier_raw = float(brier_score_loss(y_test, p_test_raw))
        brier_recal = float(brier_score_loss(y_test, p_test_recal))
        models[name] = {
            "features": cols,
            "average_precision": float(average_precision_score(y_test, p_test_raw)),
            "roc_auc": float(roc_auc_score(y_test, p_test_raw)),
            "brier_original": brier_raw,
            "brier_recalibrated": brier_recal,
            "brier_change": brier_recal - brier_raw,
            "recalibration_improved_brier": brier_recal < brier_raw,
            "ece_original": expected_calibration_error(y_test, p_test_raw),
            "ece_recalibrated": expected_calibration_error(y_test, p_test_recal),
        }
        reliability[name] = {
            "original": reliability_bins(y_test, p_test_raw),
            "recalibrated": reliability_bins(y_test, p_test_recal),
        }

    prevalence_train = float(y_train.mean())
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "seed": seed,
        "environment": {"python": platform.python_version(), "numpy": np.__version__, "scikit_learn": sklearn.__version__},
        "dataset_sizes": {"training": N_TRAIN, "calibration": N_CALIBRATION, "held_out_test": N_TEST},
        "defect_prevalence": {
            "training": prevalence_train, "calibration": float(y_cal.mean()), "held_out_test": float(y_test.mean()),
        },
        "baselines": {
            "average_precision_random": float(y_test.mean()),
            "brier_constant_training_prevalence": float(brier_score_loss(y_test, np.full(len(y_test), prevalence_train))),
        },
        "models": models,
        "reliability": reliability,
        "recalibration_method": "Platt scaling (logistic regression on the log-odds of the original probability), fitted on the calibration split only.",
        "disclaimers": [
            "Synthetic data only: results demonstrate pipeline feasibility, not real-world defect prediction accuracy.",
            "Simulated LLM features are generated with partial access to the synthetic defect label; their apparent value is a property of the simulation.",
            "Model probabilities are not used by the routing policy demonstration, which uses a separately supplied provisional risk index.",
            "Recalibration is reported as measured; it is not assumed to improve calibration.",
        ],
    }


def format_text(r: dict[str, Any]) -> str:
    lines = [
        "Synthetic logistic regression experiment (SYNTHETIC DATA ONLY)",
        f"Generated: {r['generated_at']}  seed={r['seed']}  numpy={r['environment']['numpy']}  scikit-learn={r['environment']['scikit_learn']}",
        f"Sizes: train={r['dataset_sizes']['training']} calibration={r['dataset_sizes']['calibration']} test={r['dataset_sizes']['held_out_test']}",
        "Defect prevalence: " + ", ".join(f"{k}={v:.3f}" for k, v in r["defect_prevalence"].items()),
        f"Baselines: AP(random)={r['baselines']['average_precision_random']:.3f}  Brier(constant prevalence)={r['baselines']['brier_constant_training_prevalence']:.4f}",
        "",
        f"{'feature set':<26}{'AP':>8}{'ROC AUC':>9}{'Brier orig':>12}{'Brier recal':>13}{'change':>10}",
    ]
    for name, m in r["models"].items():
        lines.append(f"{name:<26}{m['average_precision']:>8.3f}{m['roc_auc']:>9.3f}{m['brier_original']:>12.4f}"
                     f"{m['brier_recalibrated']:>13.4f}{m['brier_change']:>+10.4f}")
    lines += ["", *("NOTE: " + d for d in r["disclaimers"])]
    return "\n".join(lines)


def load_or_run() -> dict[str, Any]:
    if RESULTS_PATH.exists():
        return json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
    return save(run_experiment())


def save(results: dict[str, Any]) -> dict[str, Any]:
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(json.dumps(results, indent=2), encoding="utf-8")
    RESULTS_PATH.with_suffix(".txt").write_text(format_text(results) + "\n", encoding="utf-8")
    return results


if __name__ == "__main__":
    print(format_text(save(run_experiment())))
