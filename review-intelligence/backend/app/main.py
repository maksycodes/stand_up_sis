"""FastAPI service for the Review Intelligence feasibility prototype.

Every recommendation is produced by the original policy.route() via
app/engine.py. Endpoints are read-only with respect to any approval or deployment system:
there is no endpoint that changes approval rules, and none is integrated with
a real CI/CD platform. Evaluation is pure; only POST /api/audit writes, and it
writes to a local demonstration file.
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import audit, business_case, engine, experiment
from .scenarios import SCENARIOS
from .schemas import AuditRecord, BusinessCaseRequest, DecisionResponse, EvaluationRequest

DISCLAIMER = (
    "Hypothetical shadow-mode recommendation generated from synthetic inputs. "
    "No approval rule, reviewer assignment or deployment permission has been changed."
)

app = FastAPI(
    title="Review Intelligence API (feasibility prototype)",
    version="1.0.0",
    description="Risk-adaptive code-review routing demonstration. Synthetic data only; shadow mode only.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)


def _decide(req: EvaluationRequest) -> DecisionResponse:
    d = engine.evaluate(
        risk_index=req.risk_index,
        ai_output=req.ai_output,
        sensitive_component=req.sensitive_component,
        ci_status=req.ci_status,
    )
    counts = {s: d.ai_output.severities.count(s) for s in engine.SEVERITIES}
    return DecisionResponse(
        policy_version=d.policy_version,
        shadow_mode=True,
        enforced=False,
        disclaimer=DISCLAIMER,
        score_route=d.score_route.value if d.score_route else None,
        score_route_label=engine.ROUTE_LABELS[d.score_route] if d.score_route else None,
        final_route=d.final_route.value,
        final_route_label=engine.ROUTE_LABELS[d.final_route],
        final_route_detail=engine.ROUTE_DETAILS[d.final_route],
        original_reason=d.original_reason,
        effective_policy=d.effective_policy,
        override_triggered=d.override_triggered,
        fallback_triggered=d.fallback_triggered,
        ci_blocked=d.ci_blocked,
        risk_index=d.risk_index.value,
        risk_index_valid=d.risk_index.valid,
        risk_index_problem=d.risk_index.problem,
        ai_output_valid=d.ai_output.valid,
        ai_output_problem=d.ai_output.problem,
        ai_verdict=d.ai_output.verdict,
        ai_severity_counts=counts,
        safety_checks=[c.__dict__ for c in d.safety_checks],
        reasons=list(d.reasons),
        conflicts=list(d.conflicts),
        summary=d.summary,
        existing_policy={**d.existing_policy, "status": "unchanged"},
        thresholds={
            "reduced_review_below": engine.REDUCED_REVIEW_UPPER_EXCLUSIVE,
            "one_reviewer_up_to_inclusive": engine.ONE_REVIEWER_UPPER_INCLUSIVE,
        },
    )


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "policy_version": engine.POLICY_VERSION, "shadow_mode": True, "synthetic_data_only": True}


@app.get("/api/scenarios")
def list_scenarios() -> list[dict[str, Any]]:
    return SCENARIOS


@app.post("/api/evaluate", response_model=DecisionResponse)
def evaluate(req: EvaluationRequest) -> DecisionResponse:
    """Pure preview: computes the recommendation without recording it."""
    return _decide(req)


@app.post("/api/audit", response_model=AuditRecord, status_code=201)
def record(req: EvaluationRequest) -> dict[str, Any]:
    """Re-evaluates server-side (client decisions are never trusted) and appends a code-free record."""
    decision = _decide(req).model_dump()
    return audit.append({
        "scenario_id": req.scenario_id,
        "input_summary": audit.summarise_input(req.model_dump(), decision),
        "score_route": decision["score_route"],
        "final_route": decision["final_route"],
        "override_triggered": decision["override_triggered"],
        "fallback_triggered": decision["fallback_triggered"],
        "reasons": decision["reasons"],
        "effective_policy": decision["effective_policy"],
        "policy_version": decision["policy_version"],
        "shadow_mode": True,
        "enforced": False,
    })


@app.get("/api/audit")
def list_audit(limit: int = 200) -> dict[str, Any]:
    limit = max(1, min(limit, 1000))
    return {"store": audit.STORE_DESCRIPTION, "records": audit.read(limit)}


@app.delete("/api/audit", status_code=204)
def clear_audit() -> None:
    audit.clear()


@app.get("/api/model-results")
def model_results() -> dict[str, Any]:
    return experiment.load_or_run()


@app.get("/api/business-case/defaults")
def business_defaults() -> dict[str, Any]:
    return business_case.DEFAULT_SCENARIOS


@app.post("/api/business-case")
def business(req: BusinessCaseRequest) -> dict[str, Any]:
    return business_case.compute_all({k: v.model_dump() for k, v in (("conservative", req.conservative), ("base", req.base), ("optimistic", req.optimistic))})
