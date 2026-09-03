"""Emission calculations with explicit factor provenance."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from .models import EnergyConsumption


@dataclass(frozen=True)
class EmissionFactor:
    source: str
    unit: str
    factor_tco2e_per_unit: float
    year: int
    scope: str
    source_url: str
    status: str = "review_required"


class EmissionEngine:
    def __init__(self, factors: Mapping[tuple[str, str, int], EmissionFactor] | None = None) -> None:
        self.factors = dict(factors or default_emission_factors())

    def calculate_scope_1(self, item: EnergyConsumption, year: int) -> float:
        factor = self._get(item.source, item.unit, year, "Scope 1")
        return round(item.quantity * factor.factor_tco2e_per_unit, 6)

    def calculate_scope_2_electricity(self, item: EnergyConsumption, year: int, connection: str = "distribution") -> float:
        if item.source.lower() not in {"electricity", "elektrik"} or item.unit.lower() != "kwh":
            raise ValueError("Kapsam 2 elektrik hesabı için kaynak=elektrik ve birim=kWh olmalıdır.")
        key_source = f"electricity_{connection.lower()}"
        factor = self._get(key_source, "kwh", year, "Scope 2")
        return round(item.quantity * factor.factor_tco2e_per_unit, 6)

    def _get(self, source: str, unit: str, year: int, scope: str) -> EmissionFactor:
        factor = self.factors.get((source.lower(), unit.lower(), year))
        if factor is None:
            raise ValueError(f"{year} yılı {scope} için {source}/{unit} emisyon faktörü katalogda yok.")
        return factor


def default_emission_factors() -> dict[tuple[str, str, int], EmissionFactor]:
    url = "https://enerji.gov.tr/evced-cevre-ve-iklim-elektrik-uretim-tuketim-emisyon-faktorleri"
    return {
        ("electricity_distribution", "kwh", 2025): EmissionFactor("electricity_distribution", "kWh", 0.000469, 2025, "Scope 2", url, "official_published"),
        ("electricity_transmission", "kwh", 2025): EmissionFactor("electricity_transmission", "kWh", 0.000436, 2025, "Scope 2", url, "official_published"),
    }
