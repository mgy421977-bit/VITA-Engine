"""Deterministic post-calculation checks for engineering result dictionaries.

These checks are evidence-producing guardrails, not an autonomous AI agent. They
flag inconsistencies and do not silently alter engineering results.
"""
from __future__ import annotations

import math
from typing import Any


def validate_engineering_result(result: dict[str, Any], *, relative_tolerance: float = 0.01) -> dict[str, Any]:
    if not isinstance(result, dict):
        raise ValueError("result must be a dictionary")
    if isinstance(relative_tolerance, bool):
        raise ValueError("relative_tolerance must be between 0 and 1")
    try:
        tolerance = float(relative_tolerance)
    except (TypeError, ValueError) as exc:
        raise ValueError("relative_tolerance must be between 0 and 1") from exc
    if not math.isfinite(tolerance) or tolerance < 0 or tolerance > 1:
        raise ValueError("relative_tolerance must be between 0 and 1")

    issues: list[dict[str, str]] = []

    def number(key: str) -> float | None:
        if key not in result or result[key] is None:
            return None
        if isinstance(result[key], bool):
            issues.append({"code": "NON_NUMERIC_FIELD", "field": key, "message": f"{key} is not numeric."})
            return None
        try:
            value = float(result[key])
        except (TypeError, ValueError):
            issues.append({"code": "NON_NUMERIC_FIELD", "field": key, "message": f"{key} is not numeric."})
            return None
        if not math.isfinite(value):
            issues.append({"code": "NON_FINITE_FIELD", "field": key, "message": f"{key} must be finite."})
            return None
        return value

    capacity = number("pv_capacity_kw")
    if capacity is None:
        capacity = number("capacity_kw")
    annual = number("annual_kwh")
    specific_yield = number("specific_yield_kwh_per_kwp_year")
    if capacity is not None and capacity < 0:
        issues.append({
            "code": "NEGATIVE_CAPACITY",
            "field": "pv_capacity_kw" if "pv_capacity_kw" in result else "capacity_kw",
            "message": "PV capacity cannot be negative.",
        })
    elif capacity == 0:
        issues.append({
            "code": "INVALID_CAPACITY",
            "field": "pv_capacity_kw" if "pv_capacity_kw" in result else "capacity_kw",
            "message": "PV capacity must be positive.",
        })
    if annual is not None and annual < 0:
        issues.append({"code": "NEGATIVE_PRODUCTION", "field": "annual_kwh", "message": "Annual production cannot be negative."})
    if specific_yield is not None and specific_yield <= 0:
        issues.append({"code": "INVALID_SPECIFIC_YIELD", "field": "specific_yield_kwh_per_kwp_year", "message": "Specific yield must be positive."})
    if capacity is not None and specific_yield is not None and annual is not None and capacity >= 0 and specific_yield > 0:
        expected = capacity * specific_yield
        allowed = max(abs(expected) * tolerance, 1.0)
        if abs(annual - expected) > allowed:
            issues.append({
                "code": "PRODUCTION_MISMATCH",
                "field": "annual_kwh",
                "message": f"Annual production {annual:g} differs from capacity × specific yield ({expected:g}) beyond tolerance.",
            })

    capex = number("capex_try")
    savings = number("annual_savings_try")
    payback = number("simple_payback_years")
    if payback is None:
        payback = number("roi_years")
    if capex is not None and savings is not None and payback is not None:
        if capex <= 0 or savings <= 0:
            issues.append({"code": "INVALID_FINANCE_INPUT", "field": "capex_try", "message": "Capex and annual savings must be positive to validate payback."})
        else:
            expected_payback = capex / savings
            allowed = max(abs(expected_payback) * tolerance, 0.01)
            if abs(payback - expected_payback) > allowed:
                issues.append({
                    "code": "PAYBACK_MISMATCH",
                    "field": "simple_payback_years",
                    "message": f"Reported payback {payback:g} differs from capex / annual savings ({expected_payback:g}) beyond tolerance.",
                })

    if result.get("error"):
        issues.append({"code": "UPSTREAM_ERROR", "field": "error", "message": str(result["error"])})

    return {
        "valid": len(issues) == 0,
        "issue_count": len(issues),
        "issues": issues,
        "checked_fields": [
            key for key in (
                "pv_capacity_kw", "capacity_kw", "annual_kwh",
                "specific_yield_kwh_per_kwp_year", "capex_try",
                "annual_savings_try", "simple_payback_years", "roi_years",
            ) if key in result
        ],
        "auto_corrected": False,
        "note": "Checks detect inconsistencies; they do not replace engineering review or silently modify results.",
    }
