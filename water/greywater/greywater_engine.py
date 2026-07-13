# Grey Water Engine

from water.core.water_manager import water_manager
from core.utils.converter import calculate_roi
from core.utils.logger import log_info

class GreywaterEngine:
    def calculate(self, building_type: str = "Otel", personnel: int = 100, daily_consumption_l: int = 150):
        greywater_ratio = 0.65  # approx recoverable
        daily_grey_m3 = (personnel * daily_consumption_l * greywater_ratio) / 1000
        annual = daily_grey_m3 * 365

        tank_volume = round(daily_grey_m3 * 2)
        investment = tank_volume * 1500 + 35000
        roi = calculate_roi(investment, annual * 12)

        result = {
            "daily_grey_m3": round(daily_grey_m3, 2),
            "annual_m3": round(annual),
            "tank_m3": tank_volume,
            "investment_try": round(investment),
            "roi": roi,
            "efficiency_score": 82,
            "notes": "Gri su geri kazanım oranı %65 varsayılmıştır."
        }
        log_info(f"Greywater calculation for {building_type}")
        return result