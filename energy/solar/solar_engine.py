# VITA Solar Engine v1.0

from core.database.loader import get_panel, get_inverter
from core.utils.converter import calculate_roi, co2_savings
from core.utils.logger import log_info
from core.database.manager import db
import math

class SolarEngine:
    def __init__(self):
        self.db = db

    def calculate_ges(self, location: str, roof_area_m2: float, daily_consumption_kwh: float, panel_code: str = "PAN-ACS-620-001", inverter_code: str = "INV-HUA-100-001"):
        panel = get_panel(panel_code)
        inverter = get_inverter(inverter_code)

        if not panel or not inverter:
            return {"error": "Product not found"}

        # Basic calculations
        panel_power_kw = panel['power_w'] / 1000
        num_panels = math.floor(roof_area_m2 / 2.6)  # approx 2.6m2 per panel
        total_capacity_kw = num_panels * panel_power_kw

        # Production estimate (Izmir avg ~1400-1600 kWh/kWp/year)
        annual_production_kwh = total_capacity_kw * 1450
        co2 = co2_savings(annual_production_kwh)

        # ROI stub
        investment = total_capacity_kw * 12000  # rough TRY/kW
        roi = calculate_roi(investment, annual_production_kwh * 1.5)  # rough savings

        bom = self.generate_basic_bom(num_panels, total_capacity_kw)

        result = {
            "location": location,
            "capacity_kw": round(total_capacity_kw, 2),
            "num_panels": num_panels,
            "annual_kwh": round(annual_production_kwh),
            "co2_tons_saved": round(co2, 2),
            "investment_try": round(investment),
            "roi": roi,
            "bom": bom
        }
        log_info(f"GES Calculation completed for {location}")
        return result

    def generate_basic_bom(self, num_panels: int, capacity_kw: float):
        """Basic BOM with VITA rules"""
        return {
            "panels": num_panels,
            "inverter": 1,
            "mc4": num_panels * 4,
            "dc_cable_m": round(capacity_kw * 50 * 1.1, 1),  # +10% margin
            "notes": "DC/AC kablo +10% montaj payı uygulanmıştır. Keşif sonrası revizyon gerekebilir."
        }

if __name__ == "__main__":
    engine = SolarEngine()
    result = engine.calculate_ges("İzmir", 200, 150)
    print(result)