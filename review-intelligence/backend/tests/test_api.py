"""API validation and integration tests using FastAPI's TestClient."""

import json
import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app import audit, policy
from app.main import app
from app.scenarios import SCENARIOS


def payload(**overrides):
    base = {
        "scenario_id": "TEST-1",
        "title": "Synthetic test change",
        "component_area": "Test",
        "lines_changed": 20,
        "files_affected": 1,
        "static_analysis_warnings": 0,
        "sensitive_component": False,
        "ci_status": "passed",
        "risk_index": 30,
        "ai_output": {"verdict": "ship", "findings": []},
    }
    base.update(overrides)
    return base


class ApiTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["RI_AUDIT_PATH"] = str(Path(self.tmp.name) / "audit.jsonl")
        self.client = TestClient(app)

    def tearDown(self):
        os.environ.pop("RI_AUDIT_PATH", None)
        self.tmp.cleanup()


class EvaluateEndpointTests(ApiTestCase):
    def test_health(self):
        r = self.client.get("/api/health")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["shadow_mode"])

    def test_boundaries_via_api(self):
        for index, route in [(49.9, "reduced_review_candidate"), (50, "one_reviewer"), (70, "one_reviewer"), (70.1, "two_reviewers")]:
            with self.subTest(index=index):
                r = self.client.post("/api/evaluate", json=payload(risk_index=index))
                self.assertEqual(r.status_code, 200)
                self.assertEqual(r.json()["final_route"], route)

    def test_response_is_shadow_mode_with_unchanged_existing_policy(self):
        body = self.client.post("/api/evaluate", json=payload()).json()
        self.assertTrue(body["shadow_mode"])
        self.assertFalse(body["enforced"])
        self.assertEqual(body["existing_policy"]["status"], "unchanged")
        self.assertIn("No approval rule", body["disclaimer"])

    def test_key_scenario_escalates(self):
        r = self.client.post("/api/evaluate", json=payload(sensitive_component=True, risk_index=22))
        body = r.json()
        self.assertEqual(body["score_route"], "reduced_review_candidate")
        self.assertEqual(body["final_route"], "mandatory_escalation")
        self.assertTrue(body["override_triggered"])

    def test_negative_ai_verdicts(self):
        for verdict in ("do_not_ship", "uncertain"):
            with self.subTest(verdict=verdict):
                r = self.client.post("/api/evaluate", json=payload(ai_output={"verdict": verdict, "findings": []}))
                self.assertEqual(r.json()["final_route"], "mandatory_escalation")

    def test_critical_finding(self):
        r = self.client.post("/api/evaluate", json=payload(ai_output={"verdict": "ship", "findings": [{"severity": "critical", "summary": "x"}]}))
        body = r.json()
        self.assertEqual(body["final_route"], "mandatory_escalation")
        self.assertEqual(body["ai_severity_counts"]["critical"], 1)
        self.assertTrue(body["conflicts"])

    def test_failed_ci(self):
        r = self.client.post("/api/evaluate", json=payload(ci_status="failed"))
        self.assertEqual(r.json()["final_route"], "blocked_by_existing_ci_policy")

    def test_missing_assessment_data_falls_back(self):
        for field in ("risk_index", "ai_output"):
            with self.subTest(missing=field):
                p = payload()
                del p[field]
                r = self.client.post("/api/evaluate", json=p)
                self.assertEqual(r.status_code, 200)
                self.assertEqual(r.json()["final_route"], "retain_existing_policy")
                self.assertTrue(r.json()["fallback_triggered"])

    def test_invalid_risk_index_values_fall_back(self):
        for bad in (-1, 101, "high", True, [50]):
            with self.subTest(value=bad):
                r = self.client.post("/api/evaluate", json=payload(risk_index=bad))
                self.assertEqual(r.status_code, 200)
                self.assertEqual(r.json()["final_route"], "retain_existing_policy")

    def test_nan_risk_index_falls_back(self):
        r = self.client.post("/api/evaluate", content='{"title":"t","lines_changed":1,"files_affected":1,"static_analysis_warnings":0,'
                             '"sensitive_component":false,"ci_status":"passed","risk_index":NaN,"ai_output":{"verdict":"ship","findings":[]}}',
                             headers={"Content-Type": "application/json"})
        # Either the JSON layer rejects NaN (422) or the policy rejects it (fallback); never a routing recommendation.
        if r.status_code == 200:
            self.assertEqual(r.json()["final_route"], "retain_existing_policy")
        else:
            self.assertEqual(r.status_code, 422)

    def test_malformed_ai_output_falls_back(self):
        r = self.client.post("/api/evaluate", json=payload(ai_output={"verdict": "LGTM!!", "findings": "none"}))
        body = r.json()
        self.assertEqual(body["final_route"], "retain_existing_policy")
        self.assertFalse(body["ai_output_valid"])
        self.assertIsNotNone(body["ai_output_problem"])


class RequestValidationTests(ApiTestCase):
    def assert_422(self, **overrides):
        r = self.client.post("/api/evaluate", json=payload(**overrides))
        self.assertEqual(r.status_code, 422, r.text)

    def test_invalid_numeric_characteristics_rejected(self):
        self.assert_422(lines_changed=-1)
        self.assert_422(files_affected=-3)
        self.assert_422(static_analysis_warnings=-1)
        self.assert_422(lines_changed="twenty")
        self.assert_422(lines_changed=12.5)
        self.assert_422(lines_changed=True)
        self.assert_422(lines_changed=10_000_001)

    def test_invalid_enums_and_types_rejected(self):
        self.assert_422(ci_status="green")
        self.assert_422(sensitive_component="yes")
        self.assert_422(title="")
        self.assert_422(scenario_id="bad id with spaces")

    def test_missing_required_fields_rejected(self):
        for field in ("title", "lines_changed", "files_affected", "static_analysis_warnings", "sensitive_component", "ci_status"):
            with self.subTest(field=field):
                p = payload()
                del p[field]
                self.assertEqual(self.client.post("/api/evaluate", json=p).status_code, 422)

    def test_source_code_fields_are_rejected(self):
        """The API refuses extra fields so code can never reach the audit log."""
        for extra in ({"diff": "+ password = 'x'"}, {"source_code": "print(1)"}):
            r = self.client.post("/api/audit", json=payload(**extra))
            self.assertEqual(r.status_code, 422)
        self.assertEqual(self.client.get("/api/audit").json()["records"], [])


class AuditTests(ApiTestCase):
    def test_record_and_list(self):
        r = self.client.post("/api/audit", json=payload(sensitive_component=True, scenario_id="SYN-004"))
        self.assertEqual(r.status_code, 201)
        rec = r.json()
        self.assertEqual(rec["final_route"], "mandatory_escalation")
        self.assertEqual(rec["scenario_id"], "SYN-004")
        self.assertTrue(rec["timestamp"])
        self.assertFalse(rec["enforced"])
        listing = self.client.get("/api/audit").json()
        self.assertIn("PostgreSQL", listing["store"])
        self.assertEqual(len(listing["records"]), 1)
        self.assertEqual(listing["records"][0]["input_summary"]["lines_changed"], 20)

    def test_audit_stores_no_ai_finding_text(self):
        self.client.post("/api/audit", json=payload(ai_output={"verdict": "ship", "findings": [{"severity": "low", "summary": "SECRET-MARKER"}]}))
        raw = Path(os.environ["RI_AUDIT_PATH"]).read_text()
        self.assertNotIn("SECRET-MARKER", raw)

    def test_server_recomputes_decision(self):
        """A client cannot inject its own recommendation."""
        r = self.client.post("/api/audit", json=payload(final_route="reduced_review_candidate"))
        self.assertEqual(r.status_code, 422)

    def test_newest_first_and_clear(self):
        self.client.post("/api/audit", json=payload(scenario_id="A"))
        self.client.post("/api/audit", json=payload(scenario_id="B"))
        ids = [x["scenario_id"] for x in self.client.get("/api/audit").json()["records"]]
        self.assertEqual(ids, ["B", "A"])
        self.assertEqual(self.client.delete("/api/audit").status_code, 204)
        self.assertEqual(self.client.get("/api/audit").json()["records"], [])

    def test_evaluate_does_not_write_audit(self):
        self.client.post("/api/evaluate", json=payload())
        self.assertEqual(audit.read(), [])


class ScenarioTests(ApiTestCase):
    EXPECTED = {
        "SYN-004": "mandatory_escalation",
        "SYN-001": "reduced_review_candidate",
        "SYN-002": "one_reviewer",
        "SYN-003": "two_reviewers",
        "SYN-005": "mandatory_escalation",
        "SYN-006": "mandatory_escalation",
        "SYN-007": "mandatory_escalation",
        "SYN-008": "blocked_by_existing_ci_policy",
        "SYN-009": "retain_existing_policy",
        "SYN-010": "retain_existing_policy",
        "SYN-011": "one_reviewer",
    }

    def test_all_predefined_scenarios_route_as_documented(self):
        scenarios = self.client.get("/api/scenarios").json()
        self.assertEqual({s["id"] for s in scenarios}, set(self.EXPECTED))
        fields = set(payload()) - {"scenario_id"}
        for s in scenarios:
            with self.subTest(scenario=s["id"]):
                req = {k: s[k] for k in fields}
                req["scenario_id"] = s["id"]
                r = self.client.post("/api/evaluate", json=req)
                self.assertEqual(r.status_code, 200, r.text)
                self.assertEqual(r.json()["final_route"], self.EXPECTED[s["id"]])

    def test_scenarios_contain_no_code(self):
        text = json.dumps(SCENARIOS)
        for marker in ("def ", "\nimport ", "function(", "diff --git", "```"):
            self.assertNotIn(marker, text)


class ShadowIsolationApiTests(ApiTestCase):
    def test_existing_policy_unchanged_after_many_calls(self):
        before = dict(policy.EXISTING_APPROVAL_POLICY)
        for s in SCENARIOS:
            req = {k: s[k] for k in ("title", "lines_changed", "files_affected", "static_analysis_warnings",
                                    "sensitive_component", "ci_status", "risk_index", "ai_output")}
            self.client.post("/api/evaluate", json=req)
            self.client.post("/api/audit", json=req)
        self.assertEqual(dict(policy.EXISTING_APPROVAL_POLICY), before)

    def test_no_mutating_policy_endpoints_exist(self):
        mutating = [(r.path, m) for r in app.routes for m in getattr(r, "methods", set())
                    if m in {"POST", "PUT", "PATCH", "DELETE"}]
        allowed = {("/api/evaluate", "POST"), ("/api/audit", "POST"), ("/api/audit", "DELETE"), ("/api/business-case", "POST")}
        self.assertTrue(set(mutating) <= allowed, mutating)


class BusinessCaseApiTests(ApiTestCase):
    def test_defaults_and_compute(self):
        defaults = self.client.get("/api/business-case/defaults").json()
        r = self.client.post("/api/business-case", json=defaults)
        self.assertEqual(r.status_code, 200)
        base = r.json()["scenarios"]["base"]
        self.assertAlmostEqual(base["net_indicative_value_per_month"], 4350)

    def test_invalid_assumptions_rejected(self):
        defaults = self.client.get("/api/business-case/defaults").json()
        defaults["base"]["eligible_share"] = 1.5
        self.assertEqual(self.client.post("/api/business-case", json=defaults).status_code, 422)
        defaults["base"]["eligible_share"] = 0.25
        defaults["base"]["loaded_cost_per_hour"] = -1
        self.assertEqual(self.client.post("/api/business-case", json=defaults).status_code, 422)


class ModelResultsApiTests(ApiTestCase):
    def test_model_results_shape(self):
        body = self.client.get("/api/model-results").json()
        self.assertEqual(body["dataset_sizes"], {"training": 6000, "calibration": 2000, "held_out_test": 2000})
        self.assertEqual(set(body["models"]), {"change_signals", "simulated_llm_features", "combined"})


if __name__ == "__main__":
    unittest.main()
