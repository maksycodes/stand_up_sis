"""Predefined SYNTHETIC code-change scenarios.

All titles, components and findings are invented for demonstration. No real
repository, employer, codebase or metric is represented. No source code is
included; only summary characteristics that an upstream extractor would emit.
"""

from __future__ import annotations

from typing import Any


def _f(severity: str, summary: str) -> dict[str, str]:
    return {"severity": severity, "summary": summary}


SCENARIOS: list[dict[str, Any]] = [
    {
        "id": "SYN-004",
        "title": "Session token refresh logic in authentication service",
        "narrative": "Key demonstration: a small, clean-looking change to a sensitive authentication path. "
                     "The AI reviewer reports nothing and the risk index is low, yet escalation is mandatory.",
        "component_area": "Authentication / session management",
        "lines_changed": 38,
        "files_affected": 2,
        "static_analysis_warnings": 0,
        "sensitive_component": True,
        "ci_status": "passed",
        "risk_index": 22,
        "ai_output": {"verdict": "ship", "findings": []},
        "featured": True,
    },
    {
        "id": "SYN-001",
        "title": "Copy update on account settings help text",
        "narrative": "Low-risk text-only change with clean signals.",
        "component_area": "Web UI / static content",
        "lines_changed": 12,
        "files_affected": 1,
        "static_analysis_warnings": 0,
        "sensitive_component": False,
        "ci_status": "passed",
        "risk_index": 18,
        "ai_output": {"verdict": "ship", "findings": [_f("info", "Consider sentence case for the heading.")]},
    },
    {
        "id": "SYN-002",
        "title": "Refactor pagination helper in reporting module",
        "narrative": "Moderate refactor with minor findings; index inside the one-reviewer band.",
        "component_area": "Reporting / shared utilities",
        "lines_changed": 146,
        "files_affected": 4,
        "static_analysis_warnings": 2,
        "sensitive_component": False,
        "ci_status": "passed",
        "risk_index": 56,
        "ai_output": {"verdict": "ship_with_changes", "findings": [
            _f("low", "Off-by-one risk when page size equals total count."),
            _f("medium", "Helper no longer validates negative offsets."),
        ]},
    },
    {
        "id": "SYN-003",
        "title": "Schema migration for order history table",
        "narrative": "Large, multi-file change with a high numerical index.",
        "component_area": "Data layer / migrations",
        "lines_changed": 620,
        "files_affected": 11,
        "static_analysis_warnings": 7,
        "sensitive_component": False,
        "ci_status": "passed",
        "risk_index": 82,
        "ai_output": {"verdict": "ship_with_changes", "findings": [
            _f("medium", "Migration is not wrapped in a transaction."),
            _f("high", "Backfill query may lock the table under load."),
        ]},
    },
    {
        "id": "SYN-005",
        "title": "Structured logging for payment webhook handler",
        "narrative": "Conflicting signals: the AI verdict is 'ship' but it also reports a critical finding.",
        "component_area": "Integrations / webhook handling",
        "lines_changed": 64,
        "files_affected": 3,
        "static_analysis_warnings": 1,
        "sensitive_component": False,
        "ci_status": "passed",
        "risk_index": 34,
        "ai_output": {"verdict": "ship", "findings": [
            _f("low", "Log field names are inconsistent with the logging guide."),
            _f("critical", "Full request payload, including a credential field, is written to logs."),
        ]},
    },
    {
        "id": "SYN-006",
        "title": "Cache invalidation change for product catalogue",
        "narrative": "AI reviewer returns a do-not-ship verdict despite a moderate index.",
        "component_area": "Catalogue / caching",
        "lines_changed": 88,
        "files_affected": 3,
        "static_analysis_warnings": 0,
        "sensitive_component": False,
        "ci_status": "passed",
        "risk_index": 41,
        "ai_output": {"verdict": "do_not_ship", "findings": [
            _f("medium", "Invalidation race can serve stale prices after update."),
        ]},
    },
    {
        "id": "SYN-007",
        "title": "Concurrency change in background job scheduler",
        "narrative": "The simulated reviewer agents disagree and the uncertainty remains unresolved.",
        "component_area": "Platform / job scheduling",
        "lines_changed": 112,
        "files_affected": 2,
        "static_analysis_warnings": 3,
        "sensitive_component": False,
        "ci_status": "passed",
        "risk_index": 45,
        "ai_output": {"verdict": "uncertain", "findings": [
            _f("medium", "Lock ordering may differ between the two worker paths."),
        ]},
    },
    {
        "id": "SYN-008",
        "title": "Dependency version bump for date-handling library",
        "narrative": "Mandatory CI checks fail; the existing CI policy blocks the merge.",
        "component_area": "Build / dependencies",
        "lines_changed": 6,
        "files_affected": 2,
        "static_analysis_warnings": 0,
        "sensitive_component": False,
        "ci_status": "failed",
        "risk_index": 15,
        "ai_output": {"verdict": "ship", "findings": []},
    },
    {
        "id": "SYN-009",
        "title": "Feature flag clean-up in onboarding flow",
        "narrative": "The AI reviewer returned malformed output; the existing policy is retained.",
        "component_area": "Web UI / onboarding",
        "lines_changed": 54,
        "files_affected": 5,
        "static_analysis_warnings": 1,
        "sensitive_component": False,
        "ci_status": "passed",
        "risk_index": 25,
        "ai_output": {"verdict": "LGTM!!", "findings": "none found"},
    },
    {
        "id": "SYN-010",
        "title": "Internal admin dashboard filter options",
        "narrative": "The risk scorer produced no index; the existing policy is retained.",
        "component_area": "Internal tools",
        "lines_changed": 73,
        "files_affected": 3,
        "static_analysis_warnings": 0,
        "sensitive_component": False,
        "ci_status": "passed",
        "risk_index": None,
        "ai_output": {"verdict": "ship", "findings": [_f("low", "Unused import left in filter module.")]},
    },
    {
        "id": "SYN-011",
        "title": "Boundary case: retry back-off tuning (index exactly 70)",
        "narrative": "Threshold check: an index of exactly 70 remains in the one-reviewer band.",
        "component_area": "Platform / HTTP client",
        "lines_changed": 21,
        "files_affected": 1,
        "static_analysis_warnings": 0,
        "sensitive_component": False,
        "ci_status": "passed",
        "risk_index": 70,
        "ai_output": {"verdict": "ship_with_changes", "findings": [_f("low", "Back-off ceiling is not configurable.")]},
    },
]


def get_scenario(scenario_id: str) -> dict[str, Any] | None:
    return next((s for s in SCENARIOS if s["id"] == scenario_id), None)
