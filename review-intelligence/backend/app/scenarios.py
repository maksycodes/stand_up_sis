"""Predefined SYNTHETIC code-change scenarios.

SYN-01 to SYN-07 reproduce the seven cases in the original policy.py
``__main__`` block / scenarios.txt with the same scores and flags; the
``original_case`` field names the matching row. SYN-08 onwards are added
edge cases. Titles, components and findings are invented. No source code.
"""

from __future__ import annotations

from typing import Any


def _f(severity: str, summary: str) -> dict[str, str]:
    return {"severity": severity, "summary": summary}


def _s(id_, original_case, title, narrative, area, lines, files, warns, sensitive, ci, risk, ai, **extra):
    return {"id": id_, "original_case": original_case, "title": title, "narrative": narrative, "component_area": area,
            "lines_changed": lines, "files_affected": files, "static_analysis_warnings": warns,
            "sensitive_component": sensitive, "ci_status": ci, "risk_index": risk, "ai_output": ai, **extra}


SCENARIOS: list[dict[str, Any]] = [
    _s("SYN-04", "Authentication", "Session token refresh logic in authentication service",
       "Key demonstration: a small, clean-looking change to a sensitive authentication path. The AI reviewer approves with "
       "no findings and the risk index is 12, yet escalation is mandatory.",
       "Authentication / session management", 38, 2, 0, True, "passed", 12,
       {"verdict": "approve", "findings": []}, featured=True),
    _s("SYN-01", "Documentation", "Update API usage documentation",
       "Low-risk documentation change with clean signals.", "Documentation", 24, 1, 0, False, "passed", 12,
       {"verdict": "approve", "findings": [_f("info", "Consider adding an example for pagination.")]}),
    _s("SYN-02", "Feature", "Add export option to reporting module",
       "Moderate feature change; index inside the one-reviewer band.", "Reporting", 146, 4, 2, False, "passed", 58,
       {"verdict": "approve", "findings": [_f("low", "Export filename is not sanitised for spaces."),
                                           _f("medium", "No limit on export size.")]}),
    _s("SYN-03", "Complex change", "Schema migration for order history table",
       "Large, multi-file change with a high numerical index.", "Data layer / migrations", 620, 11, 7, False, "passed", 81,
       {"verdict": "approve", "findings": [_f("medium", "Migration is not wrapped in a transaction."),
                                           _f("high", "Backfill query may lock the table under load.")]}),
    _s("SYN-05", "Critical finding", "Structured logging for payment webhook handler",
       "Conflicting signals: the AI verdict is 'approve' but it reports a critical finding.",
       "Integrations / webhook handling", 64, 3, 1, False, "passed", 5,
       {"verdict": "approve", "findings": [_f("low", "Log field names are inconsistent with the logging guide."),
                                           _f("critical", "Full request payload, including a credential field, is written to logs.")]}),
    _s("SYN-06", "Failed CI", "Dependency version bump for date-handling library",
       "Mandatory CI checks fail; the existing CI policy blocks the merge.", "Build / dependencies", 6, 2, 0, False, "failed", 8,
       {"verdict": "approve", "findings": []}),
    _s("SYN-07", "Missing AI", "Internal admin dashboard filter options",
       "No AI reviewer output was received; the existing policy is retained.", "Internal tools", 73, 3, 0, False, "passed", 8,
       None),
    _s("SYN-08", None, "Cache invalidation change for product catalogue",
       "AI reviewer returns 'do not ship' despite a moderate index.", "Catalogue / caching", 88, 3, 0, False, "passed", 41,
       {"verdict": "do not ship", "findings": [_f("medium", "Invalidation race can serve stale prices after update.")]}),
    _s("SYN-09", None, "Concurrency change in background job scheduler",
       "The simulated reviewer agents disagree and return 'needs clarification'.", "Platform / job scheduling", 112, 2, 3,
       False, "passed", 45,
       {"verdict": "needs clarification", "findings": [_f("medium", "Lock ordering may differ between the two worker paths.")]}),
    _s("SYN-10", None, "Feature flag clean-up in onboarding flow",
       "The AI reviewer returned malformed output; the existing policy is retained.", "Web UI / onboarding", 54, 5, 1,
       False, "passed", 25, {"verdict": "LGTM!!", "findings": "none found"}),
    _s("SYN-11", None, "Notification preference copy changes",
       "The risk scorer produced no index; the existing policy is retained.", "Web UI / settings", 31, 2, 0, False, "passed",
       None, {"verdict": "approve", "findings": [_f("low", "Unused import left in settings module.")]}),
    _s("SYN-12", None, "Retry wrapper for outbound HTTP client",
       "The CI system did not report the mandatory-check status; the existing policy is retained.", "Platform / HTTP client",
       42, 2, 0, False, "not_reported", 30, {"verdict": "approve", "findings": []}),
    _s("SYN-13", None, "Boundary case: back-off tuning (index exactly 70)",
       "Threshold check: an index of exactly 70 remains in the one-reviewer band.", "Platform / HTTP client", 21, 1, 0,
       False, "passed", 70, {"verdict": "approve", "findings": [_f("low", "Back-off ceiling is not configurable.")]}),
]


def get_scenario(scenario_id: str) -> dict[str, Any] | None:
    return next((s for s in SCENARIOS if s["id"] == scenario_id), None)
