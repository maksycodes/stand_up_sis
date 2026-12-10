"""Web-facing adapter around the ORIGINAL deterministic policy (backend/policy.py).

The final recommendation always comes from the original, unmodified
``policy.route()``. This module only:

1. validates raw upstream outputs (the simulated AI reviewer JSON and the
   supplied provisional risk index) and maps them onto the original
   ``policy.Assessment`` fields;
2. adds explanation data for the dashboard: the score-based route, the
   status of each independent safety check, conflicting-signal notes and
   human-readable reasons.

It never overrides or re-implements the routing decision. A test
(test_routing_engine.EquivalenceTests) checks that the final route always
equals the original route() result.

Original precedence (from policy.route):
  1. CI failed                                   -> BLOCK_UNDER_EXISTING_CI
  2. sensitive OR critical OR 'do not ship'       -> MANDATORY_ESCALATION
  3. CI status missing OR verdict missing/invalid -> EXISTING_POLICY_FALLBACK
  4. 'needs clarification'                        -> MANDATORY_ESCALATION
  5. risk index invalid / missing                 -> EXISTING_POLICY_FALLBACK
  6. < 50 reduced-review candidate; 50-70 one reviewer; > 70 two reviewers
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping

import policy as original  # the supplied prototype, used unchanged

POLICY_VERSION = "policy.route (original) + adapter 1.1"

REDUCED_REVIEW_UPPER_EXCLUSIVE = 50.0
ONE_REVIEWER_UPPER_INCLUSIVE = 70.0

# Synthetic description of the baseline approval rule. Read-only; shadow-mode
# isolation tests assert that evaluations never modify it.
EXISTING_APPROVAL_POLICY: Mapping[str, Any] = {
    "name": "Synthetic baseline approval policy",
    "required_approvals": 1,
    "mandatory_ci_checks": True,
    "description": (
        "Every change needs one approving human reviewer and passing mandatory "
        "CI checks. Synthetic placeholder, not a real organisation's policy."
    ),
}


class Route(str, Enum):
    REDUCED_REVIEW_CANDIDATE = "REDUCED_REVIEW_CANDIDATE"
    ONE_REVIEWER = "ONE_REVIEWER"
    TWO_REVIEWERS = "TWO_REVIEWERS"
    MANDATORY_ESCALATION = "MANDATORY_ESCALATION"
    EXISTING_POLICY_FALLBACK = "EXISTING_POLICY_FALLBACK"
    BLOCK_UNDER_EXISTING_CI = "BLOCK_UNDER_EXISTING_CI"


ROUTE_LABELS = {
    Route.REDUCED_REVIEW_CANDIDATE: "Reduced-review candidate",
    Route.ONE_REVIEWER: "One reviewer",
    Route.TWO_REVIEWERS: "Two reviewers",
    Route.MANDATORY_ESCALATION: "Mandatory escalation",
    Route.EXISTING_POLICY_FALLBACK: "Retain existing approval policy",
    Route.BLOCK_UNDER_EXISTING_CI: "Blocked under existing CI policy",
}

ROUTE_DETAILS = {
    Route.REDUCED_REVIEW_CANDIDATE: "Candidate for a lighter review path, subject to human confirmation.",
    Route.ONE_REVIEWER: "One approving human reviewer.",
    Route.TWO_REVIEWERS: "Two approving human reviewers.",
    Route.MANDATORY_ESCALATION: "Escalated review required, whatever the numerical score.",
    Route.EXISTING_POLICY_FALLBACK: "No recommendation; the current approval rule applies.",
    Route.BLOCK_UNDER_EXISTING_CI: "Merge blocked until mandatory checks pass.",
}

# Verdict vocabulary of the original prototype.
VERDICTS = ("approve", "needs clarification", "do not ship")
SEVERITIES = ("info", "low", "medium", "high", "critical")
CI_STATUSES = {"passed": True, "failed": False, "not_reported": None}


# --------------------------------------------------------------------------- #
# Validation of raw upstream outputs
# --------------------------------------------------------------------------- #

@dataclass(frozen=True)
class RiskIndexCheck:
    value: float | None
    valid: bool
    problem: str | None = None


def check_risk_index(raw: Any) -> RiskIndexCheck:
    """Mirror of the original validity rule (type int/float, finite, 0-100),
    used only to explain the decision. The decision itself is route()'s."""
    if raw is None:
        return RiskIndexCheck(None, False, "Risk index is missing.")
    if type(raw) not in (int, float):
        return RiskIndexCheck(None, False, f"Risk index is not numeric ({type(raw).__name__}).")
    if not math.isfinite(raw):
        return RiskIndexCheck(None, False, "Risk index is not a finite number.")
    if not 0 <= raw <= 100:
        return RiskIndexCheck(None, False, f"Risk index {raw:g} is outside the valid range 0-100.")
    return RiskIndexCheck(float(raw), True)


@dataclass(frozen=True)
class AIOutputCheck:
    valid: bool
    verdict: str | None = None
    severities: tuple[str, ...] = ()
    problem: str | None = None


def check_ai_output(raw: Any) -> AIOutputCheck:
    """Expected: {"verdict": one of VERDICTS, "findings": [{"severity": ..., "summary": ...}]}."""
    if raw is None:
        return AIOutputCheck(False, problem="AI reviewer output is missing.")
    if not isinstance(raw, Mapping):
        return AIOutputCheck(False, problem="AI reviewer output is not a structured object.")
    verdict = raw.get("verdict")
    if verdict not in VERDICTS:
        return AIOutputCheck(False, problem=f"AI verdict {verdict!r} is not a recognised value.")
    findings = raw.get("findings")
    if not isinstance(findings, list):
        return AIOutputCheck(False, problem="AI findings are not a list.")
    severities = []
    for i, f in enumerate(findings):
        sev = f.get("severity") if isinstance(f, Mapping) else None
        if sev not in SEVERITIES:
            return AIOutputCheck(False, problem=f"AI finding {i + 1} has an unrecognised severity {sev!r}.")
        severities.append(sev)
    return AIOutputCheck(True, verdict=verdict, severities=tuple(severities))


def score_route(index: float) -> Route:
    """Score-only route, for display. Same thresholds as the original."""
    if index < REDUCED_REVIEW_UPPER_EXCLUSIVE:
        return Route.REDUCED_REVIEW_CANDIDATE
    if index <= ONE_REVIEWER_UPPER_INCLUSIVE:
        return Route.ONE_REVIEWER
    return Route.TWO_REVIEWERS


def to_assessment(*, risk_index: Any, ai_output: Any, sensitive_component: bool, ci_status: str) -> tuple[original.Assessment, AIOutputCheck]:
    """Map raw inputs onto the original Assessment. Invalid AI output becomes
    verdict=None (the original's 'missing AI' representation)."""
    if ci_status not in CI_STATUSES:
        raise ValueError(f"ci_status must be one of {tuple(CI_STATUSES)}")
    ai = check_ai_output(ai_output)
    a = original.Assessment(
        score=risk_index,
        sensitive=bool(sensitive_component),
        critical=ai.valid and "critical" in ai.severities,
        verdict=ai.verdict if ai.valid else None,
        ci_passed=CI_STATUSES[ci_status],
    )
    return a, ai


# --------------------------------------------------------------------------- #
# Explained decision
# --------------------------------------------------------------------------- #

@dataclass(frozen=True)
class SafetyCheck:
    code: str
    label: str
    triggered: bool
    evaluated: bool
    detail: str


@dataclass(frozen=True)
class Decision:
    score_route: Route | None
    final_route: Route
    original_reason: str
    effective_policy: str
    override_triggered: bool
    fallback_triggered: bool
    ci_blocked: bool
    safety_checks: tuple[SafetyCheck, ...]
    reasons: tuple[str, ...]
    conflicts: tuple[str, ...]
    risk_index: RiskIndexCheck
    ai_output: AIOutputCheck
    summary: str
    policy_version: str = POLICY_VERSION
    shadow_mode: bool = True
    enforced: bool = False
    existing_policy: Mapping[str, Any] = field(default_factory=lambda: dict(EXISTING_APPROVAL_POLICY))


def evaluate(*, risk_index: Any, ai_output: Any, sensitive_component: bool, ci_status: str) -> Decision:
    assessment, ai = to_assessment(
        risk_index=risk_index, ai_output=ai_output, sensitive_component=sensitive_component, ci_status=ci_status
    )
    core = original.route(assessment)  # <- the only source of the recommendation
    final = Route(core.recommendation)

    risk = check_risk_index(risk_index)
    base = score_route(risk.value) if risk.valid else None

    def ai_check(code: str, label: str, hit: bool, yes: str, no: str) -> SafetyCheck:
        if not ai.valid:
            return SafetyCheck(code, label, False, False, "Not evaluable: AI reviewer output unavailable or invalid.")
        return SafetyCheck(code, label, hit, True, yes if hit else no)

    n_crit = ai.severities.count("critical")
    checks = (
        SafetyCheck("sensitive_component", "Sensitive component", assessment.sensitive, True,
                    "Change touches a component designated as sensitive (independent feature extraction)."
                    if assessment.sensitive else "No sensitive component designated."),
        ai_check("critical_finding", "Critical AI finding", n_crit > 0,
                 f"{n_crit} critical finding(s) reported by the AI reviewer.", "No critical findings reported."),
        ai_check("do_not_ship", "Do-not-ship verdict", ai.verdict == "do not ship",
                 "AI reviewer returned a 'do not ship' verdict.", "AI verdict is not 'do not ship'."),
        ai_check("unresolved_uncertainty", "Unresolved AI uncertainty", ai.verdict == "needs clarification",
                 "AI reviewer returned 'needs clarification'.", "No unresolved reviewer uncertainty."),
    )
    triggered = [c for c in checks if c.triggered]

    conflicts: list[str] = []
    if ai.valid:
        serious = sum(s in ("high", "critical") for s in ai.severities)
        if ai.verdict == "approve" and serious:
            conflicts.append(f"AI verdict is 'approve' but {serious} high/critical finding(s) were reported.")
        if ai.verdict == "do not ship" and not ai.severities:
            conflicts.append("AI verdict is 'do not ship' but no findings were reported.")
    if base == Route.REDUCED_REVIEW_CANDIDATE and final == Route.MANDATORY_ESCALATION:
        conflicts.append("Low numerical risk index conflicts with an independent safety signal; the safety rule takes precedence.")

    reasons: list[str] = []
    if base is not None:
        reasons.append(f"Risk index {risk.value:g} maps to score-based route: {ROUTE_LABELS[base]}.")
    elif risk.problem:
        reasons.append(risk.problem)
    if not ai.valid and ai.problem:
        reasons.append(ai.problem)
    if assessment.ci_passed is None:
        reasons.append("Mandatory CI-check status was not reported.")

    if final == Route.BLOCK_UNDER_EXISTING_CI:
        reasons.append("Mandatory CI checks failed: the merge remains blocked under the existing CI policy.")
        if triggered:
            reasons.append("Safety signals also present (" + ", ".join(c.label for c in triggered) + "); escalation would apply once CI passes.")
        summary = "Blocked by the existing CI policy. No review-routing recommendation is made until mandatory checks pass."
    elif final == Route.MANDATORY_ESCALATION:
        for c in triggered:
            reasons.append(f"Safety override - {c.label}: {c.detail}")
        summary = (f"Mandatory escalation triggered by: {', '.join(c.label for c in triggered)}. "
                   "Safety constraints override the numerical score"
                   + (f" (score-based route was '{ROUTE_LABELS[base]}')." if base else "."))
    elif final == Route.EXISTING_POLICY_FALLBACK:
        if triggered:  # only 'needs clarification' can reach here, when CI status is missing
            reasons.append("Reviewer uncertainty is only evaluated once CI status and AI output are valid, so it cannot escalate here.")
        reasons.append("Required assessment data is missing or invalid, so the existing approval policy is retained unchanged.")
        summary = "Insufficient trustworthy input. The existing approval policy applies; no reduced-review recommendation is possible."
    else:
        reasons.append("No independent safety constraint was triggered, so the score-based route stands.")
        summary = f"Score-based recommendation stands: {ROUTE_LABELS[final]}."
    reasons.append(f"Original policy.route() reason: \"{core.reason}\".")

    return Decision(
        score_route=base,
        final_route=final,
        original_reason=core.reason,
        effective_policy=core.effective_policy,
        override_triggered=final == Route.MANDATORY_ESCALATION,
        fallback_triggered=final == Route.EXISTING_POLICY_FALLBACK,
        ci_blocked=final == Route.BLOCK_UNDER_EXISTING_CI,
        safety_checks=checks,
        reasons=tuple(reasons),
        conflicts=tuple(conflicts),
        risk_index=risk,
        ai_output=ai,
        summary=summary,
    )
