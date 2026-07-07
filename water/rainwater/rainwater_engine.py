# Rainwater Harvesting Engine

from water.core.water_manager import water_manager
from core.utils.converter import calculate_roi
from core.utils.logger import log_info
import math

class RainwaterEngine:
    def calculate(self, city: str = "Izmir", roof_area: float = 1000, roof_type: str = "Metal", usage: str = "Irrigation"):
        # Rainfall data stub (m³/m²/year)
        rainfall = {"Izmir": 0.65, "Istanbul": 0.85, "Ankara": 0.45}.get(city, 0.6)
        runoff_coeff = {"Metal": 0.9, "Concrete": 0.8, "Tile": 0.75}.get(roof_type, 0.85)

        annual_harvest_m3 = roof_area * rainfall * runoff_coeff
        daily_avg = annual_harvest_m3 / 365
        tank_volume = math.ceil(daily_avg * 3)  # 3 days storage

        bom = self.generate_bom(tank_volume)
        investment = tank_volume * 1200 + 45000  # rough TRY
        roi = calculate_roi(investment, annual_harvest_m3 * 15)  # rough savings

        result = {
            "city": city,
            "annual_harvest_m3": round(annual_harvest_m3, 1),
            "daily_avg_m3": round(daily_avg, 2),
            "recommended_tank_m3": tank_volume,
            "bom": bom,
            "investment_try": round(investment),
            "roi": roi,
            "notes": "%10 boru payı + keşif sonrası altyapı revizyonu uygulanmıştır."
        }
        log_info(f"Rainwater calculation completed for {city}")
        return result

    def generate_bom(self, tank_volume: int):
        return {
            "tank": tank_volume,
            "pump": 1,
            "filter": 1,
            "pipes_m": round(tank_volume * 15 * 1.1, 1),  # +10%
            "valves": 4
        }

if __name__ == "__main__":
    engine = RainwaterEngine()
    result = engine.calculate("Izmir", 1200, "Metal", "Irrigation")
    print(result)