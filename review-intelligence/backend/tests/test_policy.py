"""Unit tests for the deterministic policy engine (app/policy.py)."""

import copy
import math
import unittest

from app import policy
from app.policy import Route, evaluate

CLEAN_AI = {"verdict": "ship", "findings": []}


def run(risk=30, ai=CLEAN_AI, sensitive=False, ci="passed"):
    return evaluate(risk_index=risk, ai_output=ai, sensitive_component=sensitive, ci_status=ci)


class RoutingBoundaryTests(unittest.TestCase):
    def test_boundaries(self):
        cases = [
            (0, Route.REDUCED_REVIEW_CANDIDATE),
            (49, Route.REDUCED_REVIEW_CANDIDATE),
            (49.999, Route.REDUCED_REVIEW_CANDIDATE),
            (50, Route.ONE_REVIEWER),
            (50.0, Route.ONE_REVIEWER),
            (60, Route.ONE_REVIEWER),
            (70, Route.ONE_REVIEWER),
            (70.0001, Route.TWO_REVIEWERS),
            (71, Route.TWO_REVIEWERS),
            (100, Route.TWO_REVIEWERS),
        ]
        for index, expected in cases:
            with self.subTest(index=index):
                d = run(risk=index)
                self.assertEqual(d.score_route, expected)
                self.assertEqual(d.final_route, expected)
                self.assertFalse(d.override_triggered)
                self.assertFalse(d.fallback_triggered)

    def test_score_route_function_directly(self):
        self.assertEqual(policy.score_route(49.99), Route.REDUCED_REVIEW_CANDIDATE)
        self.assertEqual(policy.score_route(70), Route.ONE_REVIEWER)


class InvalidRiskIndexTests(unittest.TestCase):
    def test_invalid_and_missing_values_retain_existing_policy(self):
        for bad in [None, -0.01, -5, 100.01, 140, math.nan, math.inf, -math.inf, "45", "abc", True, False, [], {}]:
            with self.subTest(value=bad):
                d = run(risk=bad)
                self.assertFalse(d.risk_index.valid)
                self.assertIsNone(d.score_route)
                self.assertEqual(d.final_route, Route.RETAIN_EXISTING_POLICY)
                self.assertTrue(d.fallback_triggered)

    def test_integer_and_float_inputs_accepted(self):
        self.assertTrue(policy.check_risk_index(0).valid)
        self.assertTrue(policy.check_risk_index(100).valid)
        self.assertTrue(policy.check_risk_index(42.5).valid)


class MissingOrInvalidAIOutputTests(unittest.TestCase):
    def test_missing_ai_output_retains_existing_policy(self):
        d = run(risk=10, ai=None)
        self.assertEqual(d.final_route, Route.RETAIN_EXISTING_POLICY)
        self.assertTrue(d.fallback_triggered)
        self.assertFalse(d.ai_output.valid)

    def test_malformed_ai_outputs(self):
        malformed = [
            "LGTM",
            [],
            {"findings": []},
            {"verdict": "LGTM!!", "findings": []},
            {"verdict": "ship"},
            {"verdict": "ship", "findings": "none"},
            {"verdict": "ship", "findings": [{"severity": "catastrophic"}]},
            {"verdict": "ship", "findings": ["critical"]},
        ]
        for bad in malformed:
            with self.subTest(ai=bad):
                d = run(risk=10, ai=bad)
                self.assertEqual(d.final_route, Route.RETAIN_EXISTING_POLICY)
                self.assertNotEqual(d.final_route, Route.REDUCED_REVIEW_CANDIDATE)

    def test_ai_dependent_checks_marked_not_evaluated(self):
        d = run(ai=None)
        by_code = {c.code: c for c in d.safety_checks}
        self.assertTrue(by_code["sensitive_component"].evaluated)
        for code in ("critical_finding", "do_not_ship", "unresolved_uncertainty"):
            self.assertFalse(by_code[code].evaluated)
            self.assertFalse(by_code[code].triggered)


class SafetyOverrideTests(unittest.TestCase):
    def test_sensitive_auth_change_with_zero_findings_and_low_index_escalates(self):
        """Key demonstration scenario."""
        d = run(risk=22, ai={"verdict": "ship", "findings": []}, sensitive=True)
        self.assertEqual(d.score_route, Route.REDUCED_REVIEW_CANDIDATE)
        self.assertEqual(d.final_route, Route.MANDATORY_ESCALATION)
        self.assertTrue(d.override_triggered)
        self.assertTrue(any("Sensitive component" in r for r in d.reasons))

    def test_critical_finding_escalates(self):
        d = run(risk=10, ai={"verdict": "ship_with_changes", "findings": [{"severity": "critical"}]})
        self.assertEqual(d.final_route, Route.MANDATORY_ESCALATION)

    def test_high_finding_alone_does_not_escalate(self):
        d = run(risk=10, ai={"verdict": "ship_with_changes", "findings": [{"severity": "high"}]})
        self.assertEqual(d.final_route, Route.REDUCED_REVIEW_CANDIDATE)

    def test_do_not_ship_verdict_escalates(self):
        d = run(risk=5, ai={"verdict": "do_not_ship", "findings": [{"severity": "low"}]})
        self.assertEqual(d.final_route, Route.MANDATORY_ESCALATION)

    def test_unresolved_uncertainty_escalates(self):
        d = run(risk=5, ai={"verdict": "uncertain", "findings": []})
        self.assertEqual(d.final_route, Route.MANDATORY_ESCALATION)

    def test_override_applies_even_above_70(self):
        d = run(risk=95, sensitive=True)
        self.assertEqual(d.score_route, Route.TWO_REVIEWERS)
        self.assertEqual(d.final_route, Route.MANDATORY_ESCALATION)

    def test_sensitive_component_escalates_even_without_valid_inputs(self):
        """Incomplete data must never suppress an independent safety signal."""
        d = run(risk=None, ai=None, sensitive=True)
        self.assertEqual(d.final_route, Route.MANDATORY_ESCALATION)

    def test_multiple_triggers_all_reported(self):
        d = run(risk=10, sensitive=True, ai={"verdict": "do_not_ship", "findings": [{"severity": "critical"}]})
        triggered = {c.code for c in d.safety_checks if c.triggered}
        self.assertEqual(triggered, {"sensitive_component", "critical_finding", "do_not_ship"})


class FailedCITests(unittest.TestCase):
    def test_failed_ci_blocks_regardless_of_score(self):
        for risk in (0, 55, 99, None):
            with self.subTest(risk=risk):
                d = run(risk=risk, ci="failed")
                self.assertEqual(d.final_route, Route.BLOCKED_BY_EXISTING_CI_POLICY)
                self.assertTrue(d.ci_blocked)

    def test_failed_ci_takes_precedence_over_escalation(self):
        d = run(risk=10, sensitive=True, ci="failed")
        self.assertEqual(d.final_route, Route.BLOCKED_BY_EXISTING_CI_POLICY)
        self.assertTrue(any("also triggered" in r for r in d.reasons))

    def test_unknown_ci_status_raises(self):
        with self.assertRaises(ValueError):
            run(ci="green")


class ConflictingSignalTests(unittest.TestCase):
    def test_ship_verdict_with_critical_finding(self):
        d = run(risk=20, ai={"verdict": "ship", "findings": [{"severity": "critical"}]})
        self.assertEqual(d.final_route, Route.MANDATORY_ESCALATION)
        self.assertTrue(any("'ship'" in c for c in d.conflicts))

    def test_do_not_ship_without_findings(self):
        d = run(risk=20, ai={"verdict": "do_not_ship", "findings": []})
        self.assertTrue(any("no findings" in c for c in d.conflicts))

    def test_low_index_vs_safety_signal(self):
        d = run(risk=20, sensitive=True)
        self.assertTrue(any("safety rule takes precedence" in c for c in d.conflicts))

    def test_no_conflicts_for_clean_input(self):
        self.assertEqual(run().conflicts, ())


class NoReducedReviewWithoutTrustworthyInputs(unittest.TestCase):
    def test_reduced_review_never_recommended_on_bad_inputs(self):
        for risk in (None, -1, "x"):
            for ai in (None, "bad", CLEAN_AI):
                d = run(risk=risk, ai=ai)
                self.assertNotEqual(d.final_route, Route.REDUCED_REVIEW_CANDIDATE)
        self.assertNotEqual(run(risk=5, ai=None).final_route, Route.REDUCED_REVIEW_CANDIDATE)


class ShadowModeIsolationTests(unittest.TestCase):
    """These tests show that the PROTOTYPE does not mutate its own baseline
    policy object or inputs. They are not evidence that any real CI/CD
    safeguard has been enforced."""

    def test_existing_policy_object_never_mutated(self):
        before = copy.deepcopy(dict(policy.EXISTING_APPROVAL_POLICY))
        for risk in (0, 50, 70, 99, None, "bad"):
            for sensitive in (True, False):
                for ci in ("passed", "failed"):
                    d = run(risk=risk, sensitive=sensitive, ci=ci)
                    d.existing_policy["required_approvals"] = 0  # mutate the copy only
        self.assertEqual(dict(policy.EXISTING_APPROVAL_POLICY), before)

    def test_inputs_not_mutated(self):
        ai = {"verdict": "ship", "findings": [{"severity": "low", "summary": "x"}]}
        snapshot = copy.deepcopy(ai)
        run(ai=ai)
        self.assertEqual(ai, snapshot)

    def test_every_decision_is_shadow_and_not_enforced(self):
        for risk in (10, 60, 90, None):
            d = run(risk=risk)
            self.assertTrue(d.shadow_mode)
            self.assertFalse(d.enforced)

    def test_evaluation_is_deterministic(self):
        a = run(risk=55, sensitive=True)
        b = run(risk=55, sensitive=True)
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
