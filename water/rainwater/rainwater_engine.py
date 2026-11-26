"""Preliminary rainwater harvesting screening; site validation remains required."""
from __future__ import annotations
import math
from core.utils.converter import calculate_roi, finite_number
from core.utils.logger import log_info

class RainwaterEngine:
    def calculate(self, city: str = "Izmir", roof_area: float = 1000, roof_type: str = "Metal", usage: str = "Irrigation"):
        if not isinstance(city, str) or not city.strip():
            raise ValueError("city must be a non-empty string")
        if not isinstance(usage, str) or not usage.strip():
            raise ValueError("usage must be a non-empty string")
        roof_area = finite_number("roof_area", roof_area, strict=True)
        rainfall_by_city = {"Izmir": 0.65, "Istanbul": 0.85, "Ankara": 0.45}
        runoff_by_type = {"Metal": 0.9, "Concrete": 0.8, "Tile": 0.75}
        warnings = []
        if city not in rainfall_by_city:
            warnings.append("City rainfall is not in the built-in sample table; generic 0.6 m³/m²/year placeholder used.")
        if roof_type not in runoff_by_type:
            warnings.append("Roof type is not in the built-in table; generic runoff coefficient 0.85 used.")
        rainfall = rainfall_by_city.get(city, 0.6)
        runoff_coeff = runoff_by_type.get(roof_type, 0.85)
        annual_harvest_m3 = roof_area * rainfall * runoff_coeff
        daily_avg = annual_harvest_m3 / 365
        tank_volume = math.ceil(daily_avg * 3)
        bom = self.generate_bom(tank_volume)
        investment = tank_volume * 1200 + 45000
        roi = calculate_roi(investment, annual_harvest_m3 * 15)
        result = {
            "status": "PRELIMINARY_ESTIMATE", "city": city.strip(), "roof_area_m2": roof_area,
            "annual_harvest_m3": round(annual_harvest_m3, 1), "daily_avg_m3": round(daily_avg, 2),
            "recommended_tank_m3": tank_volume, "bom": bom, "investment_try": round(investment),
            "roi": roi, "warnings": warnings,
            "notes": "Generic rainfall/runoff assumptions and rough cost/savings; site survey and local price validation required."
        }
        log_info(f"Rainwater calculation completed for {city}")
        return result

    @staticmethod
    def generate_bom(tank_volume: int):
        if isinstance(tank_volume, bool) or not isinstance(tank_volume, int) or tank_volume < 0:
            raise ValueError("tank_volume must be a non-negative integer")
        return {"tank": tank_volume, "pump": 1, "filter": 1,
                "pipes_m": round(tank_volume * 15 * 1.1, 1), "valves": 4}

if __name__ == "__main__":
    print(RainwaterEngine().calculate("Izmir", 1200, "Metal", "Irrigation"))
