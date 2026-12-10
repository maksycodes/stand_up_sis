"""Tests for the web adapter (app/engine.py) around the ORIGINAL policy.route().

The original unit tests are kept unchanged in tests/test_policy.py. These
tests add: equivalence with route(), validation of raw AI output, the extra
boundary/invalid cases from the brief, conflicting signals and shadow-mode
isolation of the adapter.
"""

import copy
import itertools
import math
import unittest

import policy as original
from app import engine
from app.engine import Route, evaluate

CLEAN_AI = {"verdict": "approve", "findings": []}


def run(risk=30, ai=CLEAN_AI, sensitive=False, ci="passed"):
    return evaluate(risk_index=risk, ai_output=ai, sensitive_component=sensitive, ci_status=ci)


class EquivalenceTests(unittest.TestCase):
    """The adapter must never change the original policy's recommendation."""

    def test_final_route_always_equals_original_route(self):
        risks = [None, -1, 0, 12, 49.99, 50, 70, 70.01, 100, 101, math.nan, math.inf, "50", True, [1]]
        ais = [None, "bad", {"verdict": "LGTM"}, {"verdict": "approve", "findings": "x"},
               {"verdict": "approve", "findings": []},
               {"verdict": "approve", "findings": [{"severity": "critical"}]},
               {"verdict": "approve", "findings": [{"severity": "high"}]},
               {"verdict": "needs clarification", "findings": []},
               {"verdict": "do not ship", "findings": []}]
        count = 0
        for risk, ai, sensitive, ci in itertools.product(risks, ais, (False, True), ("passed", "failed", "not_reported")):
            with self.subTest(risk=risk, ai=ai, sensitive=sensitive, ci=ci):
                a, _ = engine.to_assessment(risk_index=risk, ai_output=ai, sensitive_component=sensitive, ci_status=ci)
                expected = original.route(a)
                d = run(risk=risk, ai=ai, sensitive=sensitive, ci=ci)
                self.assertEqual(d.final_route.value, expected.recommendation)
                self.assertEqual(d.original_reason, expected.reason)
                self.assertEqual(d.effective_policy, "EXISTING_POLICY_UNCHANGED")
                count += 1
        self.assertEqual(count, 15 * 9 * 2 * 3)

    def test_original_scenarios_reproduced(self):
        """SYN-01..07 must route exactly as the supplied scenarios.txt."""
        from app.scenarios import SCENARIOS
        expected = {"Documentation": "REDUCED_REVIEW_CANDIDATE", "Feature": "ONE_REVIEWER",
                    "Complex change": "TWO_REVIEWERS", "Authentication": "MANDATORY_ESCALATION",
                    "Critical finding": "MANDATORY_ESCALATION", "Failed CI": "BLOCK_UNDER_EXISTING_CI",
                    "Missing AI": "EXISTING_POLICY_FALLBACK"}
        seen = set()
        for s in SCENARIOS:
            if s["original_case"]:
                d = run(risk=s["risk_index"], ai=s["ai_output"], sensitive=s["sensitive_component"], ci=s["ci_status"])
                self.assertEqual(d.final_route.value, expected[s["original_case"]], s["id"])
                seen.add(s["original_case"])
        self.assertEqual(seen, set(expected))


class RoutingBoundaryTests(unittest.TestCase):
    def test_boundaries(self):
        for index, expected in [(0, Route.REDUCED_REVIEW_CANDIDATE), (49.999, Route.REDUCED_REVIEW_CANDIDATE),
                                (50, Route.ONE_REVIEWER), (70, Route.ONE_REVIEWER),
                                (70.0001, Route.TWO_REVIEWERS), (100, Route.TWO_REVIEWERS)]:
            with self.subTest(index=index):
                d = run(risk=index)
                self.assertEqual(d.score_route, expected)
                self.assertEqual(d.final_route, expected)
                self.assertFalse(d.override_triggered or d.fallback_triggered)


class InvalidAndMissingDataTests(unittest.TestCase):
    def test_invalid_risk_index_falls_back(self):
        for bad in [None, -0.01, 100.01, math.nan, -math.inf, "45", True, [], {}]:
            with self.subTest(value=bad):
                d = run(risk=bad)
                self.assertFalse(d.risk_index.valid)
                self.assertEqual(d.final_route, Route.EXISTING_POLICY_FALLBACK)

    def test_malformed_ai_output_falls_back(self):
        for bad in ["LGTM", [], {"findings": []}, {"verdict": "ship", "findings": []}, {"verdict": "approve"},
                    {"verdict": "approve", "findings": "none"}, {"verdict": "approve", "findings": [{"severity": "huge"}]}]:
            with self.subTest(ai=bad):
                self.assertEqual(run(risk=10, ai=bad).final_route, Route.EXISTING_POLICY_FALLBACK)

    def test_missing_ci_status_falls_back(self):
        self.assertEqual(run(risk=10, ci="not_reported").final_route, Route.EXISTING_POLICY_FALLBACK)

    def test_ai_checks_not_evaluable_without_ai_output(self):
        checks = {c.code: c for c in run(ai=None).safety_checks}
        self.assertTrue(checks["sensitive_component"].evaluated)
        for code in ("critical_finding", "do_not_ship", "unresolved_uncertainty"):
            self.assertFalse(checks[code].evaluated)

    def test_unknown_ci_status_raises(self):
        with self.assertRaises(ValueError):
            run(ci="green")


class SafetyOverrideTests(unittest.TestCase):
    def test_key_scenario_sensitive_auth_low_index_zero_findings(self):
        d = run(risk=12, ai={"verdict": "approve", "findings": []}, sensitive=True)
        self.assertEqual(d.score_route, Route.REDUCED_REVIEW_CANDIDATE)
        self.assertEqual(d.final_route, Route.MANDATORY_ESCALATION)
        self.assertTrue(d.override_triggered)

    def test_critical_finding_derived_from_severities(self):
        self.assertEqual(run(risk=5, ai={"verdict": "approve", "findings": [{"severity": "critical"}]}).final_route,
                         Route.MANDATORY_ESCALATION)
        self.assertEqual(run(risk=5, ai={"verdict": "approve", "findings": [{"severity": "high"}]}).final_route,
                         Route.REDUCED_REVIEW_CANDIDATE)

    def test_negative_verdicts(self):
        self.assertEqual(run(risk=5, ai={"verdict": "do not ship", "findings": []}).final_route, Route.MANDATORY_ESCALATION)
        self.assertEqual(run(risk=5, ai={"verdict": "needs clarification", "findings": []}).final_route, Route.MANDATORY_ESCALATION)

    def test_sensitive_escalates_even_with_missing_data(self):
        self.assertEqual(run(risk=None, ai=None, sensitive=True, ci="not_reported").final_route, Route.MANDATORY_ESCALATION)

    def test_uncertainty_with_missing_ci_follows_original_precedence(self):
        """Original order: missing CI status is checked before 'needs clarification'."""
        d = run(risk=10, ai={"verdict": "needs clarification", "findings": []}, ci="not_reported")
        self.assertEqual(d.final_route, Route.EXISTING_POLICY_FALLBACK)
        self.assertTrue(any("only evaluated once" in r for r in d.reasons))

    def test_failed_ci_takes_precedence(self):
        d = run(risk=10, sensitive=True, ci="failed")
        self.assertEqual(d.final_route, Route.BLOCK_UNDER_EXISTING_CI)
        self.assertTrue(any("Safety signals also present" in r for r in d.reasons))


class ConflictingSignalTests(unittest.TestCase):
    def test_approve_with_critical(self):
        d = run(risk=20, ai={"verdict": "approve", "findings": [{"severity": "critical"}]})
        self.assertTrue(any("'approve'" in c for c in d.conflicts))

    def test_do_not_ship_without_findings(self):
        self.assertTrue(any("no findings" in c for c in run(ai={"verdict": "do not ship", "findings": []}).conflicts))

    def test_clean_input_has_no_conflicts(self):
        self.assertEqual(run().conflicts, ())


class ReducedReviewNeverOnBadInputs(unittest.TestCase):
    def test(self):
        for risk in (None, -1, "x"):
            for ai in (None, "bad", CLEAN_AI):
                for ci in ("passed", "not_reported"):
                    self.assertNotEqual(run(risk=risk, ai=ai, ci=ci).final_route, Route.REDUCED_REVIEW_CANDIDATE)
        self.assertNotEqual(run(risk=5, ai=None).final_route, Route.REDUCED_REVIEW_CANDIDATE)
        self.assertNotEqual(run(risk=5, ci="not_reported").final_route, Route.REDUCED_REVIEW_CANDIDATE)


class ShadowModeIsolationTests(unittest.TestCase):
    """Show only that the prototype does not mutate its own baseline or inputs.
    Not evidence that any real CI/CD safeguard is enforced."""

    def test_baseline_policy_never_mutated(self):
        before = copy.deepcopy(dict(engine.EXISTING_APPROVAL_POLICY))
        for risk in (0, 50, 99, None):
            for ci in ("passed", "failed", "not_reported"):
                run(risk=risk, ci=ci).existing_policy["required_approvals"] = 0  # mutate the copy only
        self.assertEqual(dict(engine.EXISTING_APPROVAL_POLICY), before)

    def test_inputs_not_mutated(self):
        ai = {"verdict": "approve", "findings": [{"severity": "low", "summary": "x"}]}
        snap = copy.deepcopy(ai)
        run(ai=ai)
        self.assertEqual(ai, snap)

    def test_shadow_flags_and_determinism(self):
        d = run(risk=55, sensitive=True)
        self.assertTrue(d.shadow_mode)
        self.assertFalse(d.enforced)
        self.assertEqual(d, run(risk=55, sensitive=True))


if __name__ == "__main__":
    unittest.main()
