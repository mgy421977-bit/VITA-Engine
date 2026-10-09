"""Human-reviewed repair proposals for engineering validation findings.

Proposals are advisory only: this module never edits calculation inputs/results,
executes a repair, or represents a candidate as physically validated.
"""
from __future__ import annotations

from typing import Any

from core.validation.engineering_diagnostics import analyze_engineering_result


_REPAIR_OPTIONS: dict[str, tuple[dict[str, str], ...]] = {
    "NON_NUMERIC_FIELD": (
        {"action": "verify_source_value", "description": "Check the original value, decimal separator, units, and field mapping.", "risk": "low", "verification": "Re-enter only a source-confirmed value and rerun validation."},
        {"action": "reject_invalid_input", "description": "Keep the calculation blocked until a valid source value is available.", "risk": "low", "verification": "Confirm the result remains blocked and the issue is recorded."},
    ),
    "NON_FINITE_FIELD": (
        {"action": "trace_upstream_formula", "description": "Inspect the upstream formula for division by zero, overflow, or invalid operands.", "risk": "medium", "verification": "Recalculate from verified inputs and confirm all outputs are finite."},
        {"action": "reject_invalid_input", "description": "Do not substitute zero or another value without engineering justification.", "risk": "low", "verification": "Confirm the invalid result is blocked from downstream use."},
    ),
    "NEGATIVE_CAPACITY": (
        {"action": "verify_sign_and_units", "description": "Check the source capacity, sign convention, and kW/kWp conversion.", "risk": "medium", "verification": "Compare the corrected candidate with equipment datasheets and the single-line design."},
        {"action": "request_engineering_review", "description": "Escalate the capacity field for review instead of changing it automatically.", "risk": "low", "verification": "Record the reviewer decision and rerun all checks."},
    ),
    "INVALID_CAPACITY": (
        {"action": "review_roof_and_panel_layout", "description": "Review usable roof area, setbacks, panel dimensions, and panel count.", "risk": "medium", "verification": "Check the candidate layout against a site survey and structural/access constraints."},
        {"action": "evaluate_alternative_layout", "description": "Ask an engineer to evaluate a different module or layout; do not assume a smaller panel fits.", "risk": "medium", "verification": "Verify product datasheet dimensions, clearances, and updated string design."},
    ),
    "NEGATIVE_PRODUCTION": (
        {"action": "verify_generation_formula", "description": "Review sign conventions and separate gross generation from import/export flows.", "risk": "medium", "verification": "Recompute from verified capacity, yield, and loss assumptions."},
        {"action": "request_engineering_review", "description": "Hold the estimate until the production formula and input meaning are confirmed.", "risk": "low", "verification": "Document the approved interpretation and rerun validation."},
    ),
    "INVALID_SPECIFIC_YIELD": (
        {"action": "obtain_documented_site_yield", "description": "Use a documented site-specific yield assumption or a reviewed PVGIS/PVsyst study.", "risk": "medium", "verification": "Check location, orientation, shading, system losses, units, and model date."},
        {"action": "block_unverified_estimate", "description": "Do not replace the value with a generic yield silently.", "risk": "low", "verification": "Confirm downstream financial estimates remain unavailable until yield is approved."},
    ),
    "PRODUCTION_MISMATCH": (
        {"action": "reconcile_capacity_yield_units", "description": "Reconcile kW/kWp, kWh/kWp/year, rounding, and shared assumptions.", "risk": "medium", "verification": "Recalculate annual production from approved capacity and yield, then rerun validation."},
        {"action": "review_independent_model", "description": "Compare against a documented independent production model and investigate the discrepancy.", "risk": "medium", "verification": "Record model inputs and explain any remaining variance before approval."},
    ),
    "INVALID_FINANCE_INPUT": (
        {"action": "verify_financial_basis", "description": "Confirm capex and annual savings are positive, use the same currency basis, and cover one year.", "risk": "medium", "verification": "Trace costs to a quote and savings to a documented tariff/self-consumption model."},
        {"action": "withhold_payback", "description": "Withhold simple payback rather than infer savings from generation alone.", "risk": "low", "verification": "Confirm no payback is shown until both inputs are reviewed."},
    ),
    "PAYBACK_MISMATCH": (
        {"action": "recalculate_simple_payback", "description": "Compare the reported figure with capex divided by annual savings using approved inputs.", "risk": "medium", "verification": "Recompute and check rounding, currency, and annual-period consistency."},
        {"action": "audit_financial_inputs", "description": "Audit capex and savings sources before accepting a recalculated value.", "risk": "medium", "verification": "Attach the cost basis and savings calculation to the reviewed result."},
    ),
    "UPSTREAM_ERROR": (
        {"action": "resolve_upstream_error", "description": "Inspect the upstream error and its source before attempting a downstream recalculation.", "risk": "medium", "verification": "Confirm the upstream issue is resolved and rerun the complete validation pipeline."},
    ),
}


def propose_engineering_repairs(result: dict[str, Any]) -> dict[str, Any]:
    """Return candidate repair actions for human review; never apply any action."""
    analysis = analyze_engineering_result(result)
    validation = analysis["validation"]
    diagnostics = analysis["diagnostics"]
    proposals: list[dict[str, Any]] = []
    for diagnosis in diagnostics["diagnoses"]:
        code = diagnosis["code"]
        options = _REPAIR_OPTIONS.get(code)
        if options is None:
            options = ({
                "action": "request_engineering_review",
                "description": "No repair playbook is registered for this issue; inspect source evidence and define a reviewed plan.",
                "risk": "unknown",
                "verification": "Have a qualified reviewer approve a test plan and rerun validation.",
            },)
        proposals.append({
            "issue_code": code,
            "field": diagnosis["field"],
            "likely_cause": diagnosis["likely_cause"],
            "options": [dict(option) for option in options],
            "selection_status": "awaiting_human_approval",
            "approved_action": None,
            "applied": False,
        })
    return {
        "validation": validation,
        "diagnostics": diagnostics,
        "proposal_count": len(proposals),
        "proposals": proposals,
        "workflow_status": "awaiting_human_review" if proposals else "no_repair_needed",
        "human_approval_required": bool(proposals),
        "auto_repair_enabled": False,
        "source_result_modified": False,
        "note": "Options are candidate actions, not confirmed fixes. Select and approve an action explicitly, then submit a reviewed candidate result for revalidation. No action is executed here.",
    }
