"""Tests for the indicative business-case arithmetic."""

import unittest

from app.business_case import DEFAULT_SCENARIOS, compute, compute_all


class BusinessCaseTests(unittest.TestCase):
    def test_base_case_values(self):
        r = compute(DEFAULT_SCENARIOS["base"])
        self.assertAlmostEqual(r["eligible_changes_per_month"], 500)
        self.assertAlmostEqual(r["reviewer_hours_released_per_month"], 125)
        self.assertAlmostEqual(r["gross_capacity_value_per_month"], 6250)
        self.assertAlmostEqual(r["ai_processing_cost_per_month"], 400)
        self.assertAlmostEqual(r["operating_cost_per_month"], 1900)
        self.assertAlmostEqual(r["net_indicative_value_per_month"], 4350)
        self.assertAlmostEqual(r["operating_break_even_eligible_share"], 0.076)
        self.assertAlmostEqual(r["payback_months_after_full_adoption"], 25000 / 4350)

    def test_scenarios_are_ordered(self):
        out = compute_all(DEFAULT_SCENARIOS)["scenarios"]
        self.assertLess(out["conservative"]["net_indicative_value_per_month"], out["base"]["net_indicative_value_per_month"])
        self.assertLess(out["base"]["net_indicative_value_per_month"], out["optimistic"]["net_indicative_value_per_month"])

    def test_no_payback_when_net_value_not_positive(self):
        a = dict(DEFAULT_SCENARIOS["base"], eligible_share=0.05)
        r = compute(a)
        self.assertLess(r["net_indicative_value_per_month"], 0)
        self.assertIsNone(r["payback_months_after_full_adoption"])

    def test_zero_minutes_released_has_no_break_even(self):
        r = compute(dict(DEFAULT_SCENARIOS["base"], minutes_released_per_change=0))
        self.assertIsNone(r["operating_break_even_eligible_share"])
        self.assertFalse(r["break_even_achievable"])

    def test_notes_distinguish_capacity_from_cash(self):
        notes = " ".join(compute_all(DEFAULT_SCENARIOS)["notes"])
        self.assertIn("cash saving", notes)
        self.assertIn("Shadow-mode deployment releases no capacity", notes)


if __name__ == "__main__":
    unittest.main()
