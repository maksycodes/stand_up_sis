"""Tests that the web experiment (app/experiment.py) faithfully reproduces the
ORIGINAL model_demo.py, plus integrity checks on the dashboard additions."""

import subprocess
import sys
import unittest
from pathlib import Path

from app import experiment

BACKEND = Path(__file__).resolve().parent.parent


class ExperimentFidelityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = experiment.run_experiment()

    def test_output_identical_to_original_script(self):
        proc = subprocess.run([sys.executable, "model_demo.py"], cwd=BACKEND, capture_output=True, text=True, check=True)
        self.assertEqual(experiment.format_text(self.r).strip(), proc.stdout.strip())

    def test_split_sizes_match_original(self):
        self.assertEqual(self.r["dataset_sizes"], {"training": 1800, "calibration": 600, "held_out_test": 600})

    def test_reproducible(self):
        r2 = experiment.run_experiment()
        for k in self.r["models"]:
            self.assertEqual(self.r["models"][k]["average_precision"], r2["models"][k]["average_precision"])

    def test_metrics_in_range_and_flags_consistent(self):
        for m in self.r["models"].values():
            for key in ("average_precision", "brier_original", "brier_recalibrated"):
                self.assertTrue(0 <= m[key] <= 1)
            self.assertEqual(m["recalibration_improved_brier"], m["brier_recalibrated"] < m["brier_original"])

    def test_reliability_bins_cover_test_set(self):
        n, pos = self.r["dataset_sizes"]["held_out_test"], self.r["positives"]["held_out_test"]
        for curves in self.r["reliability"].values():
            for bins in curves.values():
                self.assertEqual(sum(b["count"] for b in bins), n)
                self.assertEqual(sum(b["positives"] for b in bins), pos)

    def test_disclaimers(self):
        text = " ".join(self.r["disclaimers"])
        self.assertIn("not an actual LLM finding", text)
        self.assertIn("No routing threshold is validated", text)


if __name__ == "__main__":
    unittest.main()
