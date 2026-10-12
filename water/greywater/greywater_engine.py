"""Preliminary greywater recovery screening; not a treatment-system design."""
from __future__ import annotations
from core.utils.converter import calculate_roi, finite_number
from core.utils.logger import log_info

class GreywaterEngine:
    def calculate(self, building_type: str = "Otel", personnel: int = 100, daily_consumption_l: float = 150):
        if not isinstance(building_type, str) or not building_type.strip():
            raise ValueError("building_type must be a non-empty string")
        people = finite_number("personnel", personnel)
        if not people.is_integer():
            raise ValueError("personnel must be a whole number")
        daily_litres = finite_number("daily_consumption_l", daily_consumption_l)
        greywater_ratio = 0.65  # generic recoverable fraction; site-specific validation required
        daily_grey_m3 = (people * daily_litres * greywater_ratio) / 1000
        annual = daily_grey_m3 * 365
        tank_volume = round(daily_grey_m3 * 2)
        investment = tank_volume * 1500 + 35000
        roi = calculate_roi(investment, annual * 12)
        warnings = ["65% recovery ratio and TRY cost/savings are generic assumptions; water-quality testing and site design are required."]
        if people == 0 or daily_litres == 0:
            warnings.append("Zero occupancy or consumption gives zero estimated recovery; payback is undefined.")
        result = {"status": "PRELIMINARY_ESTIMATE", "building_type": building_type.strip(),
                  "personnel": int(people), "daily_consumption_l": daily_litres,
                  "daily_grey_m3": round(daily_grey_m3, 2), "annual_m3": round(annual),
                  "tank_m3": tank_volume, "investment_try": round(investment), "roi": roi,
                  "warnings": warnings}
        log_info(f"Greywater calculation for {building_type}")
        return result
