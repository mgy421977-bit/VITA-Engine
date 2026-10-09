"""Small engineering and finance helpers with explicit input validation."""
from __future__ import annotations

import math


def _finite_number(name: str, value: float, *, allow_zero: bool = True) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not math.isfinite(number) or (number < 0 if allow_zero else number <= 0):
        qualifier = "non-negative" if allow_zero else "positive"
        raise ValueError(f"{name} must be finite and {qualifier}")
    return number


def kw_to_mw(kw: float) -> float:
    return _finite_number("kw", kw) / 1000


def m2_to_ha(m2: float) -> float:
    return _finite_number("m2", m2) / 10000


def co2_savings(kwh: float, factor_kg_per_kwh: float = 0.5) -> float:
    """Estimate avoided emissions in tonnes using an explicitly supplied factor.

    The default 0.5 kg/kWh is only a placeholder and is not country/year-specific.
    """
    energy = _finite_number("kwh", kwh)
    factor = _finite_number("factor_kg_per_kwh", factor_kg_per_kwh)
    return energy * factor / 1000


def calculate_roi(investment: float, annual_savings: float, years: int = 10) -> dict:
    """Calculate simple payback and undiscounted cumulative ROI.

    This is not IRR/NPV and excludes degradation, financing, O&M, tax, and tariff
    changes. Inputs must be positive; years must be a positive integer.
    """
    capex = _finite_number("investment", investment, allow_zero=False)
    savings = _finite_number("annual_savings", annual_savings, allow_zero=False)
    if isinstance(years, bool) or not isinstance(years, int) or years <= 0:
        raise ValueError("years must be a positive integer")
    roi = (savings * years / capex) * 100
    payback = capex / savings
    return {
        "roi_percent": round(roi, 2),
        "payback_years": round(payback, 2),
        "method": "simple_undiscounted",
        "warnings": [
            "Excludes financing, O&M, degradation, replacements, tax, tariff changes, and discounting."
        ],
    }


if __name__ == "__main__":
    print(calculate_roi(500000, 120000))
