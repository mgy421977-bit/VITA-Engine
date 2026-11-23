"""Transparent BESS energy and backup-duration screening calculator.

This module estimates energy available for a specified load. It does not perform
battery dispatch optimization, grid-code checks, degradation modelling, or a
manufacturer-specific electrical design.
"""
from __future__ import annotations

import math
from typing import Any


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


def calculate_bess(
    nominal_energy_kwh: float,
    continuous_power_kw: float,
    load_power_kw: float,
    *,
    depth_of_discharge: float = 0.9,
    discharge_efficiency: float = 0.95,
) -> dict[str, Any]:
    """Calculate usable energy and idealized runtime for a constant load.

    depth_of_discharge and discharge_efficiency are fractions in (0, 1].
    """
    energy = _positive("nominal_energy_kwh", nominal_energy_kwh)
    power = _positive("continuous_power_kw", continuous_power_kw)
    load = _positive("load_power_kw", load_power_kw)
    dod = _positive("depth_of_discharge", depth_of_discharge)
    efficiency = _positive("discharge_efficiency", discharge_efficiency)
    if dod > 1:
        raise ValueError("depth_of_discharge must be <= 1")
    if efficiency > 1:
        raise ValueError("discharge_efficiency must be <= 1")

    usable = energy * dod * efficiency
    warnings = [
        "Idealized constant-load estimate; excludes auxiliary consumption, temperature effects, aging, reserve policy, and inverter conversion losses beyond the supplied efficiency.",
        "Confirm continuous/peak power, voltage, current, BMS limits, and warranty constraints against the selected manufacturer's datasheet.",
    ]
    if load > power:
        warnings.append("Requested load exceeds continuous BESS power; this runtime estimate is not feasible without a verified overload capability.")

    return {
        "nominal_energy_kwh": round(energy, 3),
        "usable_energy_kwh": round(usable, 3),
        "continuous_power_kw": round(power, 3),
        "load_power_kw": round(load, 3),
        "depth_of_discharge": dod,
        "discharge_efficiency": efficiency,
        "ideal_runtime_hours": round(usable / load, 3),
        "c_rate_at_continuous_power": round(power / energy, 3),
        "power_feasible": load <= power,
        "warnings": warnings,
    }


if __name__ == "__main__":
    print(calculate_bess(100, 50, 20))
