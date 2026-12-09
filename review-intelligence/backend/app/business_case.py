"""Indicative business-case arithmetic. Every input is a HYPOTHETICAL assumption.

Released reviewer capacity is NOT the same as a cash saving: capacity is only
converted to cash if headcount, contractor spend or overtime actually falls.
Shadow-mode operation releases no capacity at all, because humans still review
every change exactly as before; these figures describe a hypothetical
post-adoption state only.
"""

from __future__ import annotations

from typing import Any

DEFAULT_SCENARIOS: dict[str, dict[str, float]] = {
    "conservative": {
        "monthly_changes": 2000, "eligible_share": 0.15, "minutes_released_per_change": 10,
        "loaded_cost_per_hour": 50, "ai_cost_per_change": 0.20, "monthly_overhead": 1500,
        "implementation_cost": 25_000,
    },
    "base": {
        "monthly_changes": 2000, "eligible_share": 0.25, "minutes_released_per_change": 15,
        "loaded_cost_per_hour": 50, "ai_cost_per_change": 0.20, "monthly_overhead": 1500,
        "implementation_cost": 25_000,
    },
    "optimistic": {
        "monthly_changes": 2000, "eligible_share": 0.35, "minutes_released_per_change": 20,
        "loaded_cost_per_hour": 50, "ai_cost_per_change": 0.20, "monthly_overhead": 1500,
        "implementation_cost": 25_000,
    },
}


def compute(a: dict[str, float]) -> dict[str, Any]:
    changes = a["monthly_changes"]
    eligible_changes = changes * a["eligible_share"]
    hours_released = eligible_changes * a["minutes_released_per_change"] / 60
    gross_value = hours_released * a["loaded_cost_per_hour"]
    ai_cost = changes * a["ai_cost_per_change"]  # every change is assessed, not only eligible ones
    operating_cost = ai_cost + a["monthly_overhead"]
    net_monthly = gross_value - operating_cost

    # Eligible share at which gross capacity value exactly covers operating cost.
    value_per_unit_share = changes * a["minutes_released_per_change"] / 60 * a["loaded_cost_per_hour"]
    break_even_share = operating_cost / value_per_unit_share if value_per_unit_share > 0 else None

    payback_months = a["implementation_cost"] / net_monthly if net_monthly > 0 else None

    return {
        "assumptions": dict(a),
        "eligible_changes_per_month": eligible_changes,
        "reviewer_hours_released_per_month": hours_released,
        "fte_equivalent": hours_released / 140,  # indicative: ~140 productive hours per month
        "gross_capacity_value_per_month": gross_value,
        "ai_processing_cost_per_month": ai_cost,
        "operating_cost_per_month": operating_cost,
        "net_indicative_value_per_month": net_monthly,
        "net_indicative_value_per_year": net_monthly * 12,
        "operating_break_even_eligible_share": break_even_share,
        "break_even_achievable": break_even_share is not None and break_even_share <= 1,
        "payback_months_after_full_adoption": payback_months,
    }


def compute_all(scenarios: dict[str, dict[str, float]]) -> dict[str, Any]:
    return {
        "scenarios": {name: compute(vals) for name, vals in scenarios.items()},
        "notes": [
            "All inputs are hypothetical assumptions for an academic feasibility study, not measured data.",
            "Released capacity is reviewer time made available for other work. It becomes a cash saving only if spending actually falls.",
            "Shadow-mode deployment releases no capacity: every change is still reviewed under the existing policy.",
            "Payback is measured from the point of full adoption and excludes the shadow-mode evaluation period.",
            "FTE equivalent assumes approximately 140 productive hours per person per month (indicative).",
        ],
    }
