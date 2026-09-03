"""Auditable TEP calculation engine.

The engine supports direct energy units and source-specific lower-heating-value
inputs. Regulatory coefficients must be reviewed and versioned in the catalog.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from .models import EnergyConsumption, TepResult

TOE_MJ = 41_868.0  # 1 tonne of oil equivalent, engineering conversion basis.


@dataclass(frozen=True)
class TepFactor:
    source: str
    unit: str
    factor: float
    factor_unit: str
    source_url: str
    version: str
    status: str = "review_required"


class TepEngine:
    def __init__(self, factors: Mapping[tuple[str, str], TepFactor] | None = None) -> None:
        self.factors = dict(factors or default_factors())

    def calculate(self, item: EnergyConsumption) -> TepResult:
        key = (item.source.lower(), item.unit.lower())
        factor = self.factors.get(key)
        warnings: list[str] = []
        if factor is None:
            if item.lower_heating_value_mj_per_unit is None:
                raise ValueError(
                    f"{item.source}/{item.unit} için doğrulanmış katsayı veya alt ısıl değer girilmelidir."
                )
            tep = item.quantity * item.lower_heating_value_mj_per_unit / TOE_MJ
            factor_value = item.lower_heating_value_mj_per_unit / TOE_MJ
            factor_source = "Kullanıcı tarafından sağlanan alt ısıl değer; uzman doğrulaması gerekli"
            factor_unit = f"TEP/{item.unit}"
            version = "user-input"
            warnings.append("Kaynak katsayısı katalogda yok; alt ısıl değer kullanıcı girdisidir.")
        else:
            tep = item.quantity * factor.factor
            factor_value = factor.factor
            factor_source = factor.source_url
            factor_unit = factor.factor_unit
            version = factor.version
            if factor.status != "verified_official":
                warnings.append("Katsayı teknik dönüşüm temelidir; resmi/kurumsal katsayıyla doğrulanmalıdır.")
        if item.data_quality in {"estimated", "missing"}:
            warnings.append("Tüketim tahmini veya eksik veri içeriyor; sonuç kesin uyum hesabı olarak kullanılmamalıdır.")
        return TepResult(
            source=item.source,
            quantity=item.quantity,
            unit=item.unit,
            tep=round(tep, 6),
            factor=factor_value,
            factor_unit=factor_unit,
            factor_source=factor_source,
            factor_version=version,
            data_quality=item.data_quality,
            warnings=tuple(warnings),
        )

    def calculate_total(self, items: tuple[EnergyConsumption, ...] | list[EnergyConsumption]) -> tuple[float, list[TepResult]]:
        results = [self.calculate(item) for item in items]
        return round(sum(result.tep for result in results), 6), results


def default_factors() -> dict[tuple[str, str], TepFactor]:
    """Safe engineering defaults; replace/review via the official factor catalog.

    Electricity uses 3.6 MJ/kWh divided by 41,868 MJ/TEP. Natural gas is not
    assigned a volume factor because gas quality and reference conditions vary.
    """
    return {
        ("electricity", "kwh"): TepFactor(
            "electricity", "kWh", 3.6 / TOE_MJ, "TEP/kWh",
            "https://enerji.gov.tr/bilgi-merkezi-enerji-verimliligi-olcme-degerlendirme",
            "engineering-2026-01", "review_required"
        ),
        ("elektrik", "kwh"): TepFactor(
            "elektrik", "kWh", 3.6 / TOE_MJ, "TEP/kWh",
            "https://enerji.gov.tr/bilgi-merkezi-enerji-verimliligi-olcme-degerlendirme",
            "engineering-2026-01", "review_required"
        ),
    }
