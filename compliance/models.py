"""VITA Engine compliance domain models.

These models deliberately keep regulatory conclusions explainable and auditable.
They do not replace a formal legal review.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Literal

AssessmentStatus = Literal[
    "COMPLIANT", "NON_COMPLIANT", "NOT_IN_SCOPE", "UNKNOWN", "NEEDS_EXPERT_REVIEW"
]


@dataclass(frozen=True)
class EnergyConsumption:
    source: str
    quantity: float
    unit: str
    period: str
    facility_id: str = ""
    evidence_ids: tuple[str, ...] = ()
    data_quality: Literal["measured", "invoiced", "estimated", "missing"] = "invoiced"
    lower_heating_value_mj_per_unit: float | None = None
    note: str = ""

    def __post_init__(self) -> None:
        if (
            isinstance(self.quantity, bool)
            or not isinstance(self.quantity, (int, float))
            or not math.isfinite(float(self.quantity))
            or self.quantity < 0
        ):
            raise ValueError("Enerji tüketimi sonlu ve negatif olmayan bir sayı olmalıdır.")
        if not all(isinstance(value, str) and value.strip() for value in (self.source, self.unit, self.period)):
            raise ValueError("Enerji kaynağı, birim ve dönem zorunludur.")
        if self.lower_heating_value_mj_per_unit is not None and (
            isinstance(self.lower_heating_value_mj_per_unit, bool)
            or not isinstance(self.lower_heating_value_mj_per_unit, (int, float))
            or not math.isfinite(float(self.lower_heating_value_mj_per_unit))
            or self.lower_heating_value_mj_per_unit <= 0
        ):
            raise ValueError("Alt ısıl değer sonlu ve pozitif bir sayı olmalıdır.")


@dataclass(frozen=True)
class CompanyProfile:
    company_id: str
    name: str
    facility_type: Literal["industrial", "public_building", "commercial_building", "power_plant", "osb", "other"]
    annual_floor_area_m2: float | None = None
    installed_power_mw: float | None = None
    active_business_count: int | None = None
    annual_emissions_tco2e: float | None = None
    emissions_capacity_tco2e: float | None = None
    energy: tuple[EnergyConsumption, ...] = ()

    def __post_init__(self) -> None:
        if not self.company_id.strip() or not self.name.strip():
            raise ValueError("Firma kimliği ve adı zorunludur.")
        for field_name, value in (
            ("annual_floor_area_m2", self.annual_floor_area_m2),
            ("installed_power_mw", self.installed_power_mw),
            ("annual_emissions_tco2e", self.annual_emissions_tco2e),
            ("emissions_capacity_tco2e", self.emissions_capacity_tco2e),
        ):
            if value is not None and (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(float(value))
                or value < 0
            ):
                raise ValueError(f"{field_name} sonlu ve negatif olmayan bir sayı olmalıdır.")
        if self.active_business_count is not None and (
            isinstance(self.active_business_count, bool)
            or not isinstance(self.active_business_count, int)
            or self.active_business_count < 0
        ):
            raise ValueError("İşletme sayısı negatif olmayan bir tam sayı olmalıdır.")


@dataclass(frozen=True)
class TepResult:
    source: str
    quantity: float
    unit: str
    tep: float
    factor: float
    factor_unit: str
    factor_source: str
    factor_version: str
    data_quality: str
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class RuleResult:
    rule_id: str
    title: str
    status: AssessmentStatus
    reason: str
    measured_value: float | None
    threshold: float | None
    unit: str | None
    source_url: str
    article_reference: str
    rule_version: str
    evidence_required: bool = True
    evidence_ids: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class RoadmapAction:
    action_id: str
    title: str
    priority: Literal["P0", "P1", "P2"]
    reason: str
    owner: str
    target_days: int
    expected_impact: str
    dependencies: tuple[str, ...] = ()


@dataclass
class AssessmentReport:
    company_id: str
    reporting_period: str
    total_tep: float
    tep_results: list[TepResult] = field(default_factory=list)
    rule_results: list[RuleResult] = field(default_factory=list)
    roadmap: list[RoadmapAction] = field(default_factory=list)
    calculation_run_id: str = ""
    generated_at: str = field(default_factory=lambda: date.today().isoformat())

    @property
    def has_unknowns(self) -> bool:
        return any(item.status in {"UNKNOWN", "NEEDS_EXPERT_REVIEW"} for item in self.rule_results)

    def to_dict(self) -> dict[str, Any]:
        return {
            "company_id": self.company_id,
            "reporting_period": self.reporting_period,
            "total_tep": self.total_tep,
            "tep_results": [item.__dict__ for item in self.tep_results],
            "rule_results": [item.__dict__ for item in self.rule_results],
            "roadmap": [item.__dict__ for item in self.roadmap],
            "calculation_run_id": self.calculation_run_id,
            "generated_at": self.generated_at,
        }
