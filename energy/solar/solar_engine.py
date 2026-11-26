"""Preliminary rooftop PV screening; not a construction-ready design."""
from __future__ import annotations
import math
from core.database.loader import get_panel, get_inverter
from core.utils.converter import calculate_roi, co2_savings, finite_number
from core.utils.logger import log_info
from core.database.manager import db

DEFAULT_PANEL_CODE = "PAN-CW-M12-132TNBR-TOPCON"
DEFAULT_INVERTER_CODE = "INV-HUA-100-M2"

class SolarEngine:
    def __init__(self):
        self.db = db

    def calculate_ges(self, location: str, roof_area_m2: float, daily_consumption_kwh: float,
                      panel_code: str = DEFAULT_PANEL_CODE, inverter_code: str = DEFAULT_INVERTER_CODE, *,
                      specific_yield_kwh_per_kwp_year: float = 1450, panel_area_m2: float = 2.6,
                      capex_try_per_kw: float | None = None,
                      electricity_price_try_per_kwh: float | None = None,
                      co2_factor_kg_per_kwh: float | None = None) -> dict:
        """Return a transparent preliminary estimate without fabricated finance defaults."""
        if not isinstance(location, str) or not location.strip():
            raise ValueError("location must be a non-empty string")
        roof_area = finite_number("roof_area_m2", roof_area_m2, strict=True)
        daily_consumption = finite_number("daily_consumption_kwh", daily_consumption_kwh)
        panel_area = finite_number("panel_area_m2", panel_area_m2, strict=True)
        specific_yield = finite_number("specific_yield_kwh_per_kwp_year", specific_yield_kwh_per_kwp_year, strict=True)
        capex_rate = None if capex_try_per_kw is None else finite_number("capex_try_per_kw", capex_try_per_kw, strict=True)
        tariff = None if electricity_price_try_per_kwh is None else finite_number("electricity_price_try_per_kwh", electricity_price_try_per_kwh)
        emission_factor = None if co2_factor_kg_per_kwh is None else finite_number("co2_factor_kg_per_kwh", co2_factor_kg_per_kwh)

        panel, inverter = get_panel(panel_code), get_inverter(inverter_code)
        if not panel or not inverter:
            raise ValueError(f"Product not found: panel={panel_code!r}, inverter={inverter_code!r}")
        if not panel.get("power_w") or not inverter.get("power_kw"):
            raise ValueError("Selected catalog products lack required power specifications")
        if panel.get("active") is False or inverter.get("active") is False:
            raise ValueError("Inactive catalog products cannot be selected")

        panel_power_kw = finite_number("panel.power_w", panel["power_w"], strict=True) / 1000
        inverter_power_kw = finite_number("inverter.power_kw", inverter["power_kw"], strict=True)
        num_panels = math.floor(roof_area / panel_area)
        if num_panels < 1:
            raise ValueError("Available roof area is insufficient for one assumed panel")
        total_capacity_kw = num_panels * panel_power_kw
        annual_production_kwh = total_capacity_kw * specific_yield
        annual_consumption_kwh = daily_consumption * 365
        estimated_self_consumed_kwh = min(annual_production_kwh, annual_consumption_kwh)
        warnings = [
            "Preliminary screening only: orientation, shading, setbacks, structure, string sizing and grid/export limits are not modelled.",
            "Specific yield is an input assumption; use a site-specific PVGIS/PVsyst or equivalent assessment before a commercial offer.",
            "BOM quantities are indicative and require engineering survey and reviewed design."
        ]
        if total_capacity_kw > inverter_power_kw:
            warnings.append("PV DC capacity exceeds nominal inverter AC power; verify DC/AC ratio, clipping and manufacturer limits.")
        if capex_rate is None:
            warnings.append("Capex was not supplied; investment and payback are omitted.")
        if tariff is None:
            warnings.append("Electricity tariff was not supplied; monetary savings and payback are omitted.")
        if emission_factor is None:
            warnings.append("CO2 factor was not supplied; CO2 savings are omitted.")
        if daily_consumption == 0:
            warnings.append("Daily consumption is zero; self-consumption savings are zero under this simplified model.")

        investment = round(total_capacity_kw * capex_rate, 2) if capex_rate is not None else None
        annual_savings = round(estimated_self_consumed_kwh * tariff, 2) if tariff is not None else None
        roi = calculate_roi(investment, annual_savings) if investment is not None and annual_savings is not None else None
        co2 = co2_savings(annual_production_kwh, emission_factor) if emission_factor is not None else None
        return {
            "status": "PRELIMINARY_ESTIMATE", "location": location.strip(),
            "panel_code": panel_code, "inverter_code": inverter_code,
            "capacity_kw": round(total_capacity_kw, 3), "inverter_power_kw": round(inverter_power_kw, 3),
            "num_panels": num_panels, "annual_kwh": round(annual_production_kwh),
            "specific_yield_kwh_per_kwp_year": specific_yield,
            "annual_consumption_kwh": round(annual_consumption_kwh),
            "estimated_self_consumed_kwh": round(estimated_self_consumed_kwh),
            "co2_tons_saved": round(co2, 3) if co2 is not None else None,
            "investment_try": investment, "annual_savings_try": annual_savings, "roi": roi,
            "bom": self.generate_basic_bom(num_panels, total_capacity_kw),
            "warnings": warnings, "requires_engineering_review": True
        }

    @staticmethod
    def generate_basic_bom(num_panels: int, capacity_kw: float) -> dict:
        if isinstance(num_panels, bool) or not isinstance(num_panels, int) or num_panels < 1:
            raise ValueError("num_panels must be a positive integer")
        capacity = finite_number("capacity_kw", capacity_kw, strict=True)
        return {"panels": num_panels, "inverter": 1, "mc4_pairs_estimate": num_panels,
                "dc_cable_m_estimate": round(capacity * 50 * 1.1, 1),
                "notes": "Indicative quantities only; connector count, cable length, protection, mounting and inverter count require engineering design."}

if __name__ == "__main__":
    print(SolarEngine().calculate_ges("İzmir", 200, 150))
