"""Lightweight GES screening entry point with explicit assumptions."""
from __future__ import annotations
from core.utils.converter import finite_number

def calculate_ges(pv_capacity_kw: float, location: str = "Izmir", *,
                  specific_yield_kwh_per_kwp_year: float = 1400) -> dict:
    """Estimate annual energy; do not fabricate investment cost, savings or payback."""
    if not isinstance(location, str) or not location.strip():
        raise ValueError("location must be a non-empty string")
    capacity = finite_number("pv_capacity_kw", pv_capacity_kw, strict=True)
    specific_yield = finite_number("specific_yield_kwh_per_kwp_year", specific_yield_kwh_per_kwp_year, strict=True)
    return {"status": "PRELIMINARY_ESTIMATE", "location": location.strip(), "pv_capacity_kw": capacity,
            "specific_yield_kwh_per_kwp_year": specific_yield, "annual_kwh": round(capacity * specific_yield),
            "roi_years": None, "warnings": [
                "Specific yield is a generic input assumption, not a location-specific PVGIS/PVsyst result.",
                "Payback is omitted because capex, self-consumption, tariff and operating costs were not supplied.",
                "Not a construction-ready design or bankable production forecast."]}

if __name__ == "__main__":
    print(calculate_ges(100))
