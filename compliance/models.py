"""VITA Engine compliance domain models.

These models deliberately keep regulatory conclusions explainable and auditable.
They do not replace a formal legal review.
"""
from __future__ import annotations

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
        if self.quantity < 0:
            raise ValueError("Enerji tüketimi negatif olamaz.")
        if not self.source.strip() or not self.unit.strip() or not self.period.strip():
            raise ValueError("Enerji kaynağı, birim ve dönem zorunludur.")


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
        for value in (self.annual_floor_area_m2, self.installed_power_mw, self.annual_emissions_tco2e, self.emissions_capacity_tco2e):
            if value is not None and value < 0:
                raise ValueError("Sayısal firma değerleri negatif olamaz.")
        if self.active_business_count is not None and self.active_business_count < 0:
            raise ValueError("İşletme sayısı negatif olamaz.")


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
