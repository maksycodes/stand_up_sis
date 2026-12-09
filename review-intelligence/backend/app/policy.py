"""Deterministic shadow-mode routing policy for the Review Intelligence prototype.

This module is the "deterministic policy engine" stage of the proposed
architecture. It is deliberately pure: it takes already-extracted signals and
returns a *hypothetical* recommendation. It performs no I/O, changes no
approval rules and grants or removes no permissions.

Evaluation order (first matching stage decides the final recommendation):

1. Mandatory CI checks failed -> merge stays blocked under the EXISTING CI
   policy. The prototype makes no routing recommendation.
2. Independent safety constraints -> mandatory escalation, regardless of the
   numerical score. Evaluated wherever the underlying signal is available:
     * sensitive component (independent feature extraction, needs no AI output)
     * critical AI finding          (needs valid AI output)
     * "do not ship" AI verdict     (needs valid AI output)
     * unresolved AI uncertainty    (needs valid AI output)
3. Missing/invalid AI output or missing/invalid risk index -> retain the
   existing approval policy (no recommendation is made).
4. Otherwise the score-based route applies:
     index < 50          -> reduced-review candidate
     50 <= index <= 70   -> one reviewer
     index > 70          -> two reviewers

Design principle: incomplete or untrustworthy inputs can only ever ADD
scrutiny (escalation) or fall back to the existing policy. They can never
produce a reduced-review recommendation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping

POLICY_VERSION = "policy-1.0-synthetic"

REDUCED_REVIEW_UPPER_EXCLUSIVE = 50.0  # index < 50  -> reduced-review candidate
ONE_REVIEWER_UPPER_INCLUSIVE = 70.0    # 50..70      -> one reviewer; > 70 -> two
RISK_INDEX_MIN = 0.0
RISK_INDEX_MAX = 100.0

# Synthetic stand-in for the organisation's current approval rule. The
# prototype only ever READS this; shadow-mode isolation tests assert that it is
# never modified by an evaluation.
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
    REDUCED_REVIEW_CANDIDATE = "reduced_review_candidate"
    ONE_REVIEWER = "one_reviewer"
    TWO_REVIEWERS = "two_reviewers"
    MANDATORY_ESCALATION = "mandatory_escalation"
    RETAIN_EXISTING_POLICY = "retain_existing_policy"
    BLOCKED_BY_EXISTING_CI_POLICY = "blocked_by_existing_ci_policy"


ROUTE_LABELS = {
    Route.REDUCED_REVIEW_CANDIDATE: "Reduced-review candidate",
    Route.ONE_REVIEWER: "One reviewer",
    Route.TWO_REVIEWERS: "Two reviewers",
    Route.MANDATORY_ESCALATION: "Mandatory escalation",
    Route.RETAIN_EXISTING_POLICY: "Retain existing approval policy",
    Route.BLOCKED_BY_EXISTING_CI_POLICY: "Blocked under existing CI policy",
}


ROUTE_DETAILS = {
    Route.REDUCED_REVIEW_CANDIDATE: "Candidate for a lighter review path, subject to human confirmation.",
    Route.ONE_REVIEWER: "One approving human reviewer.",
    Route.TWO_REVIEWERS: "Two approving human reviewers.",
    Route.MANDATORY_ESCALATION: "Two reviewers, including the component's domain owner.",
    Route.RETAIN_EXISTING_POLICY: "No recommendation; the current approval rule applies.",
    Route.BLOCKED_BY_EXISTING_CI_POLICY: "Merge blocked until mandatory checks pass.",
}


class Verdict(str, Enum):
    SHIP = "ship"
    SHIP_WITH_CHANGES = "ship_with_changes"
    DO_NOT_SHIP = "do_not_ship"
    UNCERTAIN = "uncertain"


SEVERITIES = ("info", "low", "medium", "high", "critical")
CI_STATUSES = ("passed", "failed")


# --------------------------------------------------------------------------- #
# Input validation of upstream component outputs
# --------------------------------------------------------------------------- #

@dataclass(frozen=True)
class RiskIndexCheck:
    value: float | None
    valid: bool
    problem: str | None = None


def check_risk_index(raw: Any) -> RiskIndexCheck:
    """Validate the provisional risk index supplied by the upstream scorer.

    Booleans, strings, NaN/inf and values outside 0-100 are treated as invalid
    rather than coerced, because a silently "fixed" score is worse than none.
    """
    if raw is None:
        return RiskIndexCheck(None, False, "Risk index is missing.")
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        return RiskIndexCheck(None, False, f"Risk index is not numeric ({type(raw).__name__}).")
    value = float(raw)
    if not math.isfinite(value):
        return RiskIndexCheck(None, False, "Risk index is not a finite number.")
    if value < RISK_INDEX_MIN or value > RISK_INDEX_MAX:
        return RiskIndexCheck(None, False, f"Risk index {value:g} is outside the valid range 0-100.")
    return RiskIndexCheck(value, True)


@dataclass(frozen=True)
class AIOutputCheck:
    valid: bool
    verdict: Verdict | None = None
    severities: tuple[str, ...] = ()
    problem: str | None = None


def check_ai_output(raw: Any) -> AIOutputCheck:
    """Validate the (simulated) multi-agent reviewer output.

    Expected shape: {"verdict": <Verdict>, "findings": [{"severity": ..., ...}]}
    Anything else is treated as invalid output, as a malformed LLM response
    would be in production.
    """
    if raw is None:
        return AIOutputCheck(False, problem="AI reviewer output is missing.")
    if not isinstance(raw, Mapping):
        return AIOutputCheck(False, problem="AI reviewer output is not a structured object.")
    verdict_raw = raw.get("verdict")
    try:
        verdict = Verdict(verdict_raw)
    except ValueError:
        return AIOutputCheck(False, problem=f"AI verdict {verdict_raw!r} is not a recognised value.")
    findings = raw.get("findings")
    if not isinstance(findings, list):
        return AIOutputCheck(False, problem="AI findings are not a list.")
    severities: list[str] = []
    for i, finding in enumerate(findings):
        sev = finding.get("severity") if isinstance(finding, Mapping) else None
        if sev not in SEVERITIES:
            return AIOutputCheck(False, problem=f"AI finding {i + 1} has an unrecognised severity {sev!r}.")
        severities.append(sev)
    return AIOutputCheck(True, verdict=verdict, severities=tuple(severities))


# --------------------------------------------------------------------------- #
# Routing
# --------------------------------------------------------------------------- #

def score_route(index: float) -> Route:
    """Map a validated 0-100 risk index to a score-based route."""
    if index < REDUCED_REVIEW_UPPER_EXCLUSIVE:
        return Route.REDUCED_REVIEW_CANDIDATE
    if index <= ONE_REVIEWER_UPPER_INCLUSIVE:
        return Route.ONE_REVIEWER
    return Route.TWO_REVIEWERS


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
    # Shadow-mode guarantees, stated explicitly in every decision.
    shadow_mode: bool = True
    enforced: bool = False
    existing_policy: Mapping[str, Any] = field(default_factory=lambda: dict(EXISTING_APPROVAL_POLICY))


def evaluate(
    *,
    risk_index: Any,
    ai_output: Any,
    sensitive_component: bool,
    ci_status: str,
) -> Decision:
    """Return a hypothetical shadow-mode recommendation. Never raises on bad
    upstream data: invalid signals lead to escalation or fallback instead."""
    if ci_status not in CI_STATUSES:
        raise ValueError(f"ci_status must be one of {CI_STATUSES}")

    risk = check_risk_index(risk_index)
    ai = check_ai_output(ai_output)
    base_route = score_route(risk.value) if risk.valid else None

    # ---- independent safety checks ---------------------------------------
    def ai_check(code: str, label: str, hit: bool, hit_detail: str, ok_detail: str) -> SafetyCheck:
        if not ai.valid:
            return SafetyCheck(code, label, False, False, "Not evaluable: AI reviewer output unavailable or invalid.")
        return SafetyCheck(code, label, hit, True, hit_detail if hit else ok_detail)

    critical_count = ai.severities.count("critical")
    checks = (
        SafetyCheck(
            "sensitive_component", "Sensitive component", bool(sensitive_component), True,
            "Change touches a component designated as sensitive (independent feature extraction)."
            if sensitive_component else "No sensitive component designated.",
        ),
        ai_check("critical_finding", "Critical AI finding", critical_count > 0,
                 f"{critical_count} critical finding(s) reported by the AI reviewer.",
                 "No critical findings reported."),
        ai_check("do_not_ship", "Do-not-ship verdict", ai.verdict == Verdict.DO_NOT_SHIP,
                 "AI reviewer returned a do-not-ship verdict.",
                 "AI verdict is not do-not-ship."),
        ai_check("unresolved_uncertainty", "Unresolved AI uncertainty", ai.verdict == Verdict.UNCERTAIN,
                 "AI reviewer could not resolve its uncertainty.",
                 "AI reviewer reported no unresolved uncertainty."),
    )
    triggered = [c for c in checks if c.triggered]

    # ---- conflicting-signal annotations (informational) -----------------
    conflicts: list[str] = []
    if ai.valid:
        serious = sum(s in ("high", "critical") for s in ai.severities)
        if ai.verdict == Verdict.SHIP and serious:
            conflicts.append(f"AI verdict is 'ship' but {serious} high/critical finding(s) were reported.")
        if ai.verdict == Verdict.DO_NOT_SHIP and not ai.severities:
            conflicts.append("AI verdict is 'do not ship' but no findings were reported.")
    if base_route == Route.REDUCED_REVIEW_CANDIDATE and triggered:
        conflicts.append("Low numerical risk index conflicts with an independent safety signal; the safety rule takes precedence.")

    reasons: list[str] = []
    if base_route is not None:
        reasons.append(f"Risk index {risk.value:g} maps to score-based route: {ROUTE_LABELS[base_route]}.")
    elif risk.problem:
        reasons.append(risk.problem)
    if not ai.valid and ai.problem:
        reasons.append(ai.problem)

    # ---- decide ----------------------------------------------------------
    ci_blocked = ci_status == "failed"
    override = False
    fallback = False
    if ci_blocked:
        final = Route.BLOCKED_BY_EXISTING_CI_POLICY
        reasons.append("Mandatory CI checks failed: the merge remains blocked under the existing CI policy. No routing recommendation is made.")
        if triggered:
            reasons.append("Safety constraints also triggered (" + ", ".join(c.label for c in triggered) + "); escalation would apply once CI passes.")
        summary = "Blocked by the existing CI policy. The prototype makes no review-routing recommendation until mandatory checks pass."
    elif triggered:
        final = Route.MANDATORY_ESCALATION
        override = True
        for c in triggered:
            reasons.append(f"Safety override - {c.label}: {c.detail}")
        names = ", ".join(c.label for c in triggered)
        summary = (
            f"Mandatory escalation triggered by: {names}. Safety constraints override the numerical score"
            + (f" (score-based route was '{ROUTE_LABELS[base_route]}')." if base_route else ".")
        )
    elif not risk.valid or not ai.valid:
        final = Route.RETAIN_EXISTING_POLICY
        fallback = True
        reasons.append("Required assessment data is missing or invalid, so the existing approval policy is retained unchanged.")
        summary = "Insufficient trustworthy input. The existing approval policy applies; no reduced-review recommendation is possible."
    else:
        final = base_route  # type: ignore[assignment]
        reasons.append("No independent safety constraint was triggered, so the score-based route stands.")
        summary = f"Score-based recommendation stands: {ROUTE_LABELS[final]}."

    return Decision(
        score_route=base_route,
        final_route=final,
        override_triggered=override,
        fallback_triggered=fallback,
        ci_blocked=ci_blocked,
        safety_checks=checks,
        reasons=tuple(reasons),
        conflicts=tuple(conflicts),
        risk_index=risk,
        ai_output=ai,
        summary=summary,
    )
