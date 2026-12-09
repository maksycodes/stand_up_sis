"""Tests for the synthetic model experiment (reproducibility and integrity)."""

import unittest

import numpy as np

from app import model_demo


class ModelDemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r1 = model_demo.run_experiment()
        cls.r2 = model_demo.run_experiment()

    def test_reproducible_with_fixed_seed(self):
        for name in self.r1["models"]:
            self.assertEqual(self.r1["models"][name]["average_precision"], self.r2["models"][name]["average_precision"])
            self.assertEqual(self.r1["models"][name]["brier_recalibrated"], self.r2["models"][name]["brier_recalibrated"])

    def test_split_sizes(self):
        self.assertEqual(self.r1["dataset_sizes"], {"training": 6000, "calibration": 2000, "held_out_test": 2000})

    def test_metrics_in_valid_ranges(self):
        for m in self.r1["models"].values():
            self.assertTrue(0 <= m["average_precision"] <= 1)
            self.assertTrue(0 <= m["brier_original"] <= 1)
            self.assertTrue(0 <= m["brier_recalibrated"] <= 1)
            self.assertEqual(m["recalibration_improved_brier"], m["brier_recalibrated"] < m["brier_original"])

    def test_reliability_bins_cover_test_set(self):
        for curves in self.r1["reliability"].values():
            for bins in curves.values():
                self.assertEqual(len(bins), model_demo.N_BINS)
                self.assertEqual(sum(b["count"] for b in bins), 2000)

    def test_feature_sets_are_disjoint_then_combined(self):
        m = self.r1["models"]
        self.assertFalse(set(m["change_signals"]["features"]) & set(m["simulated_llm_features"]["features"]))
        self.assertEqual(set(m["combined"]["features"]),
                         set(m["change_signals"]["features"]) | set(m["simulated_llm_features"]["features"]))

    def test_generated_data_shapes(self):
        d = model_demo.generate_dataset(100, np.random.default_rng(0))
        self.assertTrue(all(len(v) == 100 for v in d.values()))
        self.assertTrue(set(np.unique(d["defect"])) <= {0, 1})

    def test_disclaimers_present(self):
        text = " ".join(self.r1["disclaimers"])
        self.assertIn("not real-world defect prediction accuracy", text)
        self.assertIn("not used by the routing policy", text)


if __name__ == "__main__":
    unittest.main()
