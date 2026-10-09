"""Rule-based diagnostic explanations for engineering validation issues.

This module explains known validation codes and suggests checks for an engineer.
It does not modify results, prove the root cause, or autonomously repair a design.
"""
from __future__ import annotations

from typing import Any

from core.validation.engineering_checks import validate_engineering_result


_DIAGNOSTICS: dict[str, tuple[str, str]] = {
    "NON_NUMERIC_FIELD": (
        "A value expected to be numeric could not be parsed.",
        "Check the input source, units, decimal separator, and field mapping; then rerun validation.",
    ),
    "NON_FINITE_FIELD": (
        "A numeric field contains NaN or infinity, so it cannot be used reliably.",
        "Trace the upstream calculation for division by zero, overflow, or invalid input; do not replace the value silently.",
    ),
    "NEGATIVE_CAPACITY": (
        "PV capacity is negative, which is not physically meaningful for installed capacity.",
        "Check sign conventions, unit conversions, and the source capacity value against the system design.",
    ),
    "INVALID_CAPACITY": (
        "PV capacity is zero; the result does not represent an installed PV system.",
        "Check whether the roof can fit a panel and whether panel count, panel power, and area assumptions are correct.",
    ),
    "NEGATIVE_PRODUCTION": (
        "Annual energy production is negative, which is not a valid gross-generation estimate.",
        "Check sign conventions and the upstream production formula; keep export/import energy separate from gross generation.",
    ),
    "INVALID_SPECIFIC_YIELD": (
        "Specific yield is zero or negative.",
        "Verify the yield input and units (kWh/kWp/year); use a documented site-specific model where available.",
    ),
    "PRODUCTION_MISMATCH": (
        "Reported annual production does not agree with capacity multiplied by specific yield within the configured tolerance.",
        "Check capacity units (kW vs kWp), yield units, rounding, and whether the two values use the same assumptions.",
    ),
    "INVALID_FINANCE_INPUT": (
        "Capex or annual savings is not positive, so simple payback cannot be validated.",
        "Verify project cost and annual savings inputs and currency/period; do not infer savings from generation alone.",
    ),
    "PAYBACK_MISMATCH": (
        "Reported simple payback differs from capex divided by annual savings beyond tolerance.",
        "Recalculate capex / annual savings and verify both inputs use the same currency and annual period.",
    ),
    "UPSTREAM_ERROR": (
        "An upstream calculation reported an error.",
        "Resolve the upstream error first, then rerun the calculation and validation.",
    ),
}


def analyze_engineering_result(result: dict[str, Any]) -> dict[str, Any]:
    """Run validation then explain each issue without mutating the original result."""
    validation = validate_engineering_result(result)
    return {
        "validation": validation,
        "diagnostics": diagnose_engineering_result(validation),
    }


def diagnose_engineering_result(validation: dict[str, Any]) -> dict[str, Any]:
    """Turn validation issue codes into transparent, non-mutating diagnostic hints."""
    if not isinstance(validation, dict):
        raise ValueError("validation must be a dictionary")
    raw_issues = validation.get("issues", [])
    if not isinstance(raw_issues, list):
        raise ValueError("validation issues must be a list")

    diagnoses: list[dict[str, str]] = []
    for issue in raw_issues:
        if not isinstance(issue, dict):
            diagnoses.append({
                "code": "MALFORMED_ISSUE",
                "field": "unknown",
                "likely_cause": "The validation issue record is malformed.",
                "recommended_check": "Inspect the validator output structure before using this diagnostic.",
            })
            continue
        code = str(issue.get("code", "UNKNOWN_ISSUE"))
        cause, action = _DIAGNOSTICS.get(
            code,
            (
                "No rule-based explanation is registered for this issue code.",
                "Inspect the original validation message and request engineering review; do not apply an automatic correction.",
            ),
        )
        diagnoses.append({
            "code": code,
            "field": str(issue.get("field", "unknown")),
            "likely_cause": cause,
            "recommended_check": action,
        })

    return {
        "diagnosis_count": len(diagnoses),
        "diagnoses": diagnoses,
        "method": "deterministic_rule_mapping",
        "root_cause_confirmed": False,
        "auto_corrected": False,
        "requires_engineering_review": bool(diagnoses),
        "note": "These are likely causes and checks, not proof of root cause or an engineering approval.",
    }
