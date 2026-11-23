"""Transparent first-pass rooftop PV sizing.

This is a preliminary screening tool, not a construction design or bankable yield
simulation. Roof usable area, product specs, yield and finance inputs are explicit.
"""
from __future__ import annotations

import math
from typing import Any

from core.database.loader import get_panel, get_inverter
from core.utils.converter import co2_savings, calculate_roi
from core.utils.logger import log_info
from core.validation.engineering_diagnostics import analyze_engineering_result


class SolarEngine:
    def __init__(self):
        pass

    @staticmethod
    def _positive(name: str, value: float, *, allow_zero: bool = False) -> float:
        if isinstance(value, bool):
            raise ValueError(f"{name} must be a finite {'non-negative' if allow_zero else 'positive'} number")
        try:
            number = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{name} must be a finite {'non-negative' if allow_zero else 'positive'} number") from exc
        if not math.isfinite(number) or (number < 0 if allow_zero else number <= 0):
            raise ValueError(f"{name} must be a finite {'non-negative' if allow_zero else 'positive'} number")
        return number

    def calculate_ges(
        self,
        location: str,
        roof_area_m2: float,
        daily_consumption_kwh: float,
        panel_code: str = "PAN-CW-M12-132TNBR-TOPCON",
        inverter_code: str = "INV-HUA-100-M2",
        *,
        usable_roof_fraction: float = 0.75,
        panel_area_m2: float = 2.6,
        specific_yield_kwh_per_kwp_year: float = 1400.0,
        capex_try: float | None = None,
        annual_savings_try: float | None = None,
        emissions_factor_kg_per_kwh: float | None = None,
    ) -> dict[str, Any]:
        if not isinstance(location, str) or not location.strip():
            raise ValueError("location must be a non-empty string")
        roof = self._positive("roof_area_m2", roof_area_m2)
        daily_use = self._positive("daily_consumption_kwh", daily_consumption_kwh)
        usable_fraction = self._positive("usable_roof_fraction", usable_roof_fraction)
        if usable_fraction > 1:
            raise ValueError("usable_roof_fraction must be <= 1")
        panel_area = self._positive("panel_area_m2", panel_area_m2)
        yield_value = self._positive("specific_yield_kwh_per_kwp_year", specific_yield_kwh_per_kwp_year)
        if (capex_try is None) != (annual_savings_try is None):
            raise ValueError("capex_try and annual_savings_try must be supplied together")

        panel = get_panel(panel_code)
        inverter = get_inverter(inverter_code)
        if not panel or not inverter:
            return {"error": "Product not found", "warnings": ["Check product codes in the technical catalog."]}
        try:
            panel_power_w = self._positive("panel.power_w", panel["power_w"])
            inverter_power_kw = self._positive("inverter.power_kw", inverter.get("power_kw", inverter.get("power_w", 0) / 1000))
        except (KeyError, AttributeError, TypeError, ValueError) as exc:
            return {"error": "Product specification missing or invalid", "details": str(exc)}

        usable_area = roof * usable_fraction
        panel_count = math.floor(usable_area / panel_area)
        if panel_count < 1:
            result = {
                "location": location.strip(),
                "roof_area_m2": roof,
                "usable_roof_area_m2": round(usable_area, 2),
                "daily_consumption_kwh": daily_use,
                "capacity_kw": 0.0,
                "num_panels": 0,
                "annual_kwh": 0,
                "specific_yield_kwh_per_kwp_year": yield_value,
                "warnings": ["Usable roof area is insufficient for one assumed panel."],
                "bom": {"panels": 0, "inverter": 0, "mc4": 0, "dc_cable_m": 0},
            }
            analysis = analyze_engineering_result(result)
            result["validation"] = analysis["validation"]
            result["diagnostics"] = analysis["diagnostics"]
            result["warnings"].append(
                "A zero-capacity result is invalid for a PV installation; increase usable roof area or review the design."
            )
            return result

        capacity_kwp = panel_count * panel_power_w / 1000
        annual_kwh = capacity_kwp * yield_value
        dc_ac_ratio = capacity_kwp / inverter_power_kw
        warnings = [
            "Preliminary estimate only: no site-specific weather, shading, tilt, azimuth, temperature, clipping, or electrical design model was run.",
            f"Usable roof area assumed at {usable_fraction:.0%}; confirm setbacks, access paths, fire lanes, and structural constraints by survey.",
            "Panel count and cable lengths are conceptual; BOM must be verified by an engineer after site survey.",
        ]
        if yield_value == 1400:
            warnings.append("1,400 kWh/kWp/year is a generic placeholder, not a verified yield for this site.")
        if dc_ac_ratio > 1.5:
            warnings.append("DC/AC ratio exceeds 1.5; review inverter sizing, clipping and manufacturer limits.")
        if annual_kwh > daily_use * 365 * 2:
            warnings.append("Estimated annual generation exceeds twice the stated annual consumption; review sizing and export rules.")

        result: dict[str, Any] = {
            "location": location.strip(),
            "roof_area_m2": roof,
            "usable_roof_area_m2": round(usable_area, 2),
            "daily_consumption_kwh": daily_use,
            "capacity_kw": round(capacity_kwp, 3),
            "num_panels": panel_count,
            "inverter_power_kw": round(inverter_power_kw, 3),
            "dc_ac_ratio": round(dc_ac_ratio, 3),
            "annual_kwh": round(annual_kwh),
            "specific_yield_kwh_per_kwp_year": yield_value,
            "co2_tons_saved": None,
            "investment_try": None,
            "roi": None,
            "warnings": warnings,
            "bom": self.generate_basic_bom(panel_count, capacity_kwp),
        }
        if emissions_factor_kg_per_kwh is not None:
            factor = self._positive("emissions_factor_kg_per_kwh", emissions_factor_kg_per_kwh, allow_zero=True)
            result["co2_tons_saved"] = round(co2_savings(annual_kwh, factor), 3)
        else:
            warnings.append("CO2 estimate omitted because no validated emissions factor was supplied.")

        if capex_try is not None and annual_savings_try is not None:
            capex = self._positive("capex_try", capex_try)
            savings = self._positive("annual_savings_try", annual_savings_try)
            finance = calculate_roi(capex, savings)
            result["investment_try"] = round(capex, 2)
            result["capex_try"] = round(capex, 2)
            result["annual_savings_try"] = round(savings, 2)
            result["simple_payback_years"] = finance["payback_years"]
            result["roi"] = finance
        analysis = analyze_engineering_result(result)
        result["validation"] = analysis["validation"]
        result["diagnostics"] = analysis["diagnostics"]
        if not result["validation"]["valid"]:
            result["warnings"].append("Post-calculation validation found inconsistencies; engineering review is required.")
        log_info(f"Preliminary GES calculation completed for {location.strip()}")
        return result

    @staticmethod
    def generate_basic_bom(num_panels: int, capacity_kw: float) -> dict[str, Any]:
        if isinstance(num_panels, bool) or not isinstance(num_panels, int) or num_panels < 0:
            raise ValueError("num_panels must be a non-negative integer")
        capacity = SolarEngine._positive("capacity_kw", capacity_kw, allow_zero=True)
        return {
            "panels": num_panels,
            "inverter": 1 if num_panels else 0,
            "mc4": num_panels * 4,
            "dc_cable_m": round(capacity * 50 * 1.1, 1),
            "notes": "Conceptual BOM only; cable route and connector count require engineering survey.",
        }


if __name__ == "__main__":
    engine = SolarEngine()
    print(engine.calculate_ges("İzmir", 200, 150))
