"""Small engineering and finance helpers with strict input validation."""
from __future__ import annotations
import math
from typing import Any

def finite_number(name: str, value: Any, *, minimum: float = 0.0, strict: bool = False) -> float:
    """Convert to a finite number and enforce a non-negative (or positive) boundary."""
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a finite number")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite")
    invalid = number <= minimum if strict else number < minimum
    if invalid:
        qualifier = "greater than" if strict else "at least"
        raise ValueError(f"{name} must be {qualifier} {minimum}")
    return number

def kw_to_mw(kw: float) -> float:
    return finite_number("kw", kw) / 1000

def m2_to_ha(m2: float) -> float:
    return finite_number("m2", m2) / 10000

def co2_savings(kwh: float, factor_kg_per_kwh: float = 0.5) -> float:
    """Estimate avoided emissions in tonnes; the default is a generic placeholder."""
    energy = finite_number("kwh", kwh)
    factor = finite_number("factor_kg_per_kwh", factor_kg_per_kwh)
    return energy * factor / 1000

def calculate_roi(investment: float, annual_savings: float, years: int = 10) -> dict:
    """Simple payback and undiscounted cumulative ROI, not IRR/NPV."""
    capex = finite_number("investment", investment, strict=True)
    savings = finite_number("annual_savings", annual_savings)
    if isinstance(years, bool) or not isinstance(years, int) or years <= 0:
        raise ValueError("years must be a positive integer")
    roi = (savings * years / capex) * 100
    payback = capex / savings if savings > 0 else None
    warnings = ["Excludes financing, O&M, degradation, replacements, tax, tariff changes and discounting."]
    if savings == 0:
        warnings.append("Annual savings are zero; payback period is undefined.")
    return {"roi_percent": round(roi, 2), "payback_years": round(payback, 2) if payback is not None else None,
            "method": "simple_undiscounted", "warnings": warnings}

if __name__ == "__main__":
    print(calculate_roi(500000, 120000))
