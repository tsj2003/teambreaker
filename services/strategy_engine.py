"""Business scoring and prioritization logic for FlagRot."""

from __future__ import annotations

from typing import Any, Dict


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def compute_execution_drag(company: Dict[str, Any], stale_flag_count: int = 0) -> Dict[str, Any]:
    """Turn CrustData company context into a cleanup priority signal."""
    headcount_engineering = int(company.get("headcount_engineering") or 0)
    headcount_total = int(company.get("headcount") or 0)
    headcount_qoq_pct = float(company.get("headcount_qoq_pct") or 0.0)
    job_openings_count = int(company.get("job_openings_count") or 0)
    job_openings_engineering_qoq_pct = float(company.get("job_openings_engineering_qoq_pct") or 0.0)
    monthly_organic_value = float(company.get("monthly_organic_value") or 0.0)

    scale_factor = _clamp(headcount_engineering / 4, 0, 30)
    growth_factor = _clamp(max(headcount_qoq_pct, 0) * 1.1, 0, 20)
    hiring_factor = _clamp(job_openings_count * 0.8, 0, 18)
    engineering_hiring_factor = _clamp(max(job_openings_engineering_qoq_pct, 0) * 0.5, 0, 12)
    visibility_factor = _clamp(monthly_organic_value / 50000, 0, 10)
    stale_flag_factor = _clamp(stale_flag_count * 12, 0, 30)

    execution_drag_score = int(round(_clamp(
        scale_factor + growth_factor + hiring_factor + engineering_hiring_factor + visibility_factor + stale_flag_factor,
        0,
        100,
    )))

    if execution_drag_score >= 80:
        priority = "CRITICAL"
    elif execution_drag_score >= 60:
        priority = "HIGH"
    elif execution_drag_score >= 35:
        priority = "MEDIUM"
    else:
        priority = "LOW"

    annual_eng_waste_usd = int(round(
        headcount_engineering * 1800
        + max(headcount_qoq_pct, 0) * 3500
        + stale_flag_count * 22000
        + job_openings_count * 900
    ))

    if headcount_engineering >= 100 and headcount_qoq_pct >= 10:
        reason = (
            "Fast engineering headcount growth raises the cost of stale flags because more developers "
            "must onboard, debug, and maintain dead branches."
        )
    elif stale_flag_count >= 2:
        reason = (
            "Multiple stale flags now create visible execution drag, making cleanup a high-confidence "
            "way to recover engineering capacity."
        )
    else:
        reason = (
            "Current team scale and hiring momentum make dead flag logic an avoidable tax on engineering velocity."
        )

    return {
        "execution_drag_score": execution_drag_score,
        "cleanup_priority": priority,
        "annual_eng_waste_usd": annual_eng_waste_usd,
        "cleanup_priority_reason": reason,
        "stale_flag_count": stale_flag_count,
        "headcount_total": headcount_total,
        "headcount_engineering": headcount_engineering,
    }
