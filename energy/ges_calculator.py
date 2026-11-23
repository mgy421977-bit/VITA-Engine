"""Transparent, validated first-pass PV production estimate.

This module is not a bankable yield simulation. The default specific yield is a
clearly disclosed placeholder; use site-specific PVGIS/PVsyst results for design.
"""
from __future__ import annotations

import math
from typing import Any

from core.validation.engineering_diagnostics import analyze_engineering_result


DEFAULT_SPECIFIC_YIELD_KWH_PER_KWP_YEAR = 1400.0


def _positive_finite(name: str, value: float) -> float:
    """Return a finite positive float or raise a useful ValueError."""
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a finite positive number")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a finite positive number") from exc
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{name} must be a finite positive number")
    return number


def calculate_ges(
    pv_capacity_kw: float,
    location: str = "Izmir",
    specific_yield_kwh_per_kwp_year: float = DEFAULT_SPECIFIC_YIELD_KWH_PER_KWP_YEAR,
    capex_try: float | None = None,
    annual_savings_try: float | None = None,
) -> dict[str, Any]:
    """Estimate annual PV energy and, when supplied, simple payback.

    Args:
        pv_capacity_kw: Installed DC capacity in kWp (positive).
        location: Human-readable site label; this function does not fetch weather.
        specific_yield_kwh_per_kwp_year: Explicit assumed or externally modelled
            annual yield in kWh/kWp/year. Defaults to a generic 1,400 placeholder.
        capex_try: Total project investment in TRY. Optional.
        annual_savings_try: Estimated annual bill savings in TRY. Optional.
            Must be supplied together with capex_try; this is not inferred from
            energy production because tariffs and self-consumption are unknown.

    Returns:
        A result with production, disclosed assumptions, warnings, and optional
        simple-payback estimate. It does not calculate IRR or NPV.
    """
    capacity = _positive_finite("pv_capacity_kw", pv_capacity_kw)
    specific_yield = _positive_finite(
        "specific_yield_kwh_per_kwp_year", specific_yield_kwh_per_kwp_year
    )
    if not isinstance(location, str) or not location.strip():
        raise ValueError("location must be a non-empty string")

    if (capex_try is None) != (annual_savings_try is None):
        raise ValueError("capex_try and annual_savings_try must be supplied together")

    annual_kwh = capacity * specific_yield
    warnings = [
        "Indicative estimate only; no site weather, shading, tilt, azimuth, "
        "temperature, clipping, or system-loss model was run."
    ]
    if specific_yield == DEFAULT_SPECIFIC_YIELD_KWH_PER_KWP_YEAR:
        warnings.append(
            "The 1,400 kWh/kWp/year value is a generic placeholder, not a "
            "verified yield for the supplied location."
        )

    result: dict[str, Any] = {
        "location": location.strip(),
        "pv_capacity_kw": round(capacity, 3),
        "annual_kwh": round(annual_kwh),
        "specific_yield_kwh_per_kwp_year": specific_yield,
        "simple_payback_years": None,
        "roi_years": None,  # compatibility alias; None unless finance inputs exist
        "assumptions": {
            "specific_yield_source": (
                "generic_placeholder"
                if specific_yield == DEFAULT_SPECIFIC_YIELD_KWH_PER_KWP_YEAR
                else "caller_supplied"
            ),
            "financial_inputs_supplied": capex_try is not None,
        },
        "warnings": warnings,
    }

    if capex_try is not None and annual_savings_try is not None:
        capex = _positive_finite("capex_try", capex_try)
        savings = _positive_finite("annual_savings_try", annual_savings_try)
        payback = capex / savings
        result["capex_try"] = round(capex, 2)
        result["annual_savings_try"] = round(savings, 2)
        result["simple_payback_years"] = round(payback, 2)
        result["roi_years"] = round(payback, 2)
        result["warnings"].append(
            "Simple payback only; financing, degradation, O&M, replacement, "
            "tariff escalation, tax, and discount rate are excluded."
        )

    analysis = analyze_engineering_result(result)
    result["validation"] = analysis["validation"]
    result["diagnostics"] = analysis["diagnostics"]
    if not result["validation"]["valid"]:
        result["warnings"].append(
            "Post-calculation validation found inconsistencies; engineering review is required."
        )
    return result


if __name__ == "__main__":
    print(calculate_ges(100, location="İzmir"))
