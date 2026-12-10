"""Pydantic request/response models for the Review Intelligence API.

Two kinds of invalid input are handled differently on purpose:

* Malformed *change characteristics* (e.g. negative line counts, strings where
  integers are expected, unknown fields) are rejected with HTTP 422, because
  the request itself is wrong.
* Missing or invalid *upstream component outputs* (the provisional risk index
  and the simulated AI reviewer output) are accepted and passed to the policy
  engine, which retains the existing approval policy. This models a
  production pipeline in which an LLM or scorer can return garbage and the
  system must degrade safely rather than fail.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, StrictBool

NonNegInt = Annotated[int, Field(strict=True, ge=0, le=1_000_000)]


class EvaluationRequest(BaseModel):
    # extra="forbid": the API refuses unexpected fields, so a client cannot
    # submit (and the audit log cannot accidentally persist) source code.
    model_config = ConfigDict(extra="forbid")

    scenario_id: Optional[str] = Field(default=None, max_length=40, pattern=r"^[A-Za-z0-9_\-]+$")
    title: str = Field(min_length=1, max_length=160)
    component_area: str = Field(default="", max_length=120)
    lines_changed: NonNegInt
    files_affected: NonNegInt
    static_analysis_warnings: NonNegInt
    sensitive_component: StrictBool
    ci_status: Literal["passed", "failed", "not_reported"]
    risk_index: Any = Field(
        default=None,
        description="Provisional risk index 0-100 from the upstream scorer. Missing or invalid values are accepted and cause the existing policy to be retained.",
    )
    ai_output: Any = Field(
        default=None,
        description="Simulated multi-agent reviewer output: {verdict: 'approve' | 'needs clarification' | 'do not ship', findings[{severity, summary}]}. Missing or malformed output is accepted and handled by the policy engine.",
    )


class SafetyCheckOut(BaseModel):
    code: str
    label: str
    triggered: bool
    evaluated: bool
    detail: str


class ExistingPolicyOut(BaseModel):
    name: str
    required_approvals: int
    mandatory_ci_checks: bool
    description: str
    status: Literal["unchanged"] = "unchanged"


class DecisionResponse(BaseModel):
    policy_version: str
    shadow_mode: Literal[True]
    enforced: Literal[False]
    disclaimer: str
    score_route: Optional[str]
    score_route_label: Optional[str]
    final_route: str
    final_route_label: str
    final_route_detail: str
    original_reason: str
    effective_policy: str
    override_triggered: bool
    fallback_triggered: bool
    ci_blocked: bool
    risk_index: Optional[float]
    risk_index_valid: bool
    risk_index_problem: Optional[str]
    ai_output_valid: bool
    ai_output_problem: Optional[str]
    ai_verdict: Optional[str]
    ai_severity_counts: dict[str, int]
    safety_checks: list[SafetyCheckOut]
    reasons: list[str]
    conflicts: list[str]
    summary: str
    existing_policy: ExistingPolicyOut
    thresholds: dict[str, float]


class AuditRecord(BaseModel):
    id: str
    timestamp: str
    scenario_id: Optional[str]
    input_summary: dict[str, Any]
    score_route: Optional[str]
    final_route: str
    override_triggered: bool
    fallback_triggered: bool
    reasons: list[str]
    effective_policy: str
    policy_version: str
    shadow_mode: bool
    enforced: bool


class BusinessAssumptions(BaseModel):
    model_config = ConfigDict(extra="forbid")

    monthly_changes: float = Field(default=2000, ge=0, le=10_000_000)
    eligible_share: float = Field(default=0.25, ge=0, le=1)
    minutes_released_per_change: float = Field(default=15, ge=0, le=600)
    loaded_cost_per_hour: float = Field(default=50, ge=0, le=10_000)
    ai_cost_per_change: float = Field(default=0.20, ge=0, le=1_000)
    monthly_overhead: float = Field(default=1500, ge=0, le=100_000_000)
    implementation_cost: float = Field(default=25_000, ge=0, le=1_000_000_000)


class BusinessCaseRequest(BaseModel):
    """Three editable assumption sets. All values are explicitly hypothetical."""
    model_config = ConfigDict(extra="forbid")

    conservative: BusinessAssumptions
    base: BusinessAssumptions
    optimistic: BusinessAssumptions
